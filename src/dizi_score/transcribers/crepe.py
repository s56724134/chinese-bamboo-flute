"""CREPE（torchcrepe，在 GPU 上執行）：卷積網路估出 f0 曲線，再交給共用的切音模組。

CREPE 每個點都會給 f0，另附一個 0～1 的週期性（越大越像有音高的聲音）；
週期性低於 voicing_threshold 的點視為無聲。

解碼不用 torchcrepe 內建的方法：它們換算頻率時會加隨機雜訊（dither，約 ±20 cents），
報告因此無法重現。改用原版 CREPE 的做法：Viterbi 選出每個點的音高格，
再以該格前後 4 格的機率加權平均算出音高，沒有隨機成分。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np
import torch
import torchcrepe

from dizi_score.note_events import NoteEvent
from dizi_score.segmentation import F0Curve, SegmentationParams, segment_with_diagnostics

HOP_SECONDS = 0.01
FMIN_HZ = librosa.note_to_hz("C2")  # 與 pYIN 相同的人聲音域
FMAX_HZ = librosa.note_to_hz("C6")
BATCH_SIZE = 512  # GTX 1650（4 GB）放得下
# 以下兩個預設值在調參用片段上掃描所得（poc/tune_segmentation.py crepe），與 pYIN 不同
DEFAULT_VOICING_THRESHOLD = 0.6  # 掃描 0.1～0.8
DEFAULT_SEGMENTATION = SegmentationParams(min_note_seconds=0.06)  # 掃描 0.03～0.2 秒
_CENTS_OFFSET = 1997.3794084376191  # 第 0 格的音高（cents，以 10 Hz 為 0），與 torchcrepe 相同
_LOCAL_BINS = 4  # 加權平均取選中格前後各幾格


@dataclass(frozen=True)
class CrepeOutput:
    """CREPE 的原始輸出：每個點的 f0（Hz）與週期性。"""

    times: np.ndarray
    frequencies: np.ndarray
    periodicity: np.ndarray

    def f0_curve(self, voicing_threshold: float) -> F0Curve:
        voiced = self.periodicity >= voicing_threshold
        return F0Curve(self.times, np.where(voiced, self.frequencies, np.nan))


class CrepeTranscriber:
    name = "CREPE"

    def __init__(
        self,
        params: SegmentationParams = DEFAULT_SEGMENTATION,
        voicing_threshold: float = DEFAULT_VOICING_THRESHOLD,
    ) -> None:
        self.params = params
        self.voicing_threshold = voicing_threshold
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def estimate(self, audio_path: Path) -> CrepeOutput:
        y, sr = librosa.load(audio_path, sr=torchcrepe.SAMPLE_RATE, mono=True)
        hop_length = round(HOP_SECONDS * sr)
        with torch.no_grad():
            f0, periodicity = torchcrepe.predict(
                torch.from_numpy(y)[None],
                sr,
                hop_length=hop_length,
                fmin=FMIN_HZ,
                fmax=FMAX_HZ,
                model="full",
                decoder=_viterbi_local_average,
                return_periodicity=True,
                batch_size=BATCH_SIZE,
                device=self.device,
            )
        periodicity = torchcrepe.filter.median(periodicity, 3)  # 去掉單點的週期性跳動
        f0, periodicity = f0[0].cpu().numpy(), periodicity[0].cpu().numpy()
        return CrepeOutput(np.arange(len(f0)) * hop_length / sr, f0, periodicity)

    def transcribe(self, audio_path: Path, diagnostics_dir: Path | None = None) -> list[NoteEvent]:
        curve = self.estimate(audio_path).f0_curve(self.voicing_threshold)
        return segment_with_diagnostics(curve, self.params, audio_path, diagnostics_dir)


def _viterbi_local_average(probabilities: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """probabilities：(批次, 360 格, 時間點)，模型輸出的 0～1 機率（音域外的格被設為 -inf）。

    回傳 (每點選中的格, 頻率 Hz)。
    """
    bins, _ = torchcrepe.decode.viterbi(probabilities)  # 只取路徑；它算的頻率含隨機雜訊，不用
    index = torch.arange(torchcrepe.PITCH_BINS, device=probabilities.device)[None, :, None]
    near = (index - bins[:, None, :]).abs() <= _LOCAL_BINS
    weights = torch.where(near, probabilities.clamp(min=0), 0)
    cents = (weights * (torchcrepe.CENTS_PER_BIN * index + _CENTS_OFFSET)).sum(dim=1) / weights.sum(dim=1)
    return bins, torchcrepe.convert.cents_to_frequency(cents)
