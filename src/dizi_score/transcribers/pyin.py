"""pYIN（librosa）：機率式 YIN 估出 f0 曲線，再交給共用的切音模組。"""

from __future__ import annotations

from pathlib import Path

import librosa

from dizi_score.note_events import NoteEvent
from dizi_score.segmentation import F0Curve, SegmentationParams, segment, write_f0_curve

SAMPLE_RATE = 22050
HOP_LENGTH = 256  # 約 11.6 ms 一個點
FMIN_HZ = librosa.note_to_hz("C2")  # 人聲音域下限，留些餘裕
FMAX_HZ = librosa.note_to_hz("C6")


class PyinTranscriber:
    name = "pYIN"

    def __init__(self, params: SegmentationParams = SegmentationParams()) -> None:
        self.params = params

    def f0_curve(self, audio_path: Path) -> F0Curve:
        y, sr = librosa.load(audio_path, sr=SAMPLE_RATE, mono=True)
        f0, _, _ = librosa.pyin(y, fmin=FMIN_HZ, fmax=FMAX_HZ, sr=sr, hop_length=HOP_LENGTH)
        times = librosa.times_like(f0, sr=sr, hop_length=HOP_LENGTH)
        return F0Curve(times, f0)

    def transcribe(self, audio_path: Path, diagnostics_dir: Path | None = None) -> list[NoteEvent]:
        curve = self.f0_curve(audio_path)
        if diagnostics_dir is not None:
            write_f0_curve(curve, Path(diagnostics_dir) / f"{Path(audio_path).stem}.f0.csv")
        return segment(curve, self.params)

