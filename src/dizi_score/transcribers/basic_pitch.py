"""Basic Pitch（Spotify）：直接輸出音符的多聲部辨識模型，作為不需切音的對照組。"""

from __future__ import annotations

import csv
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")  # 隱藏 TensorFlow 的大量啟動訊息

from basic_pitch import ICASSP_2022_MODEL_PATH  # noqa: E402
from basic_pitch.inference import Model, predict  # noqa: E402

from dizi_score.note_events import NoteEvent  # noqa: E402
from dizi_score.transcription import Candidate, keep_main_voice  # noqa: E402


class BasicPitchTranscriber:
    """使用 Basic Pitch 的預設門檻（onset 0.5、frame 0.3、最短音約 127 ms）。

    多聲部輸出以 keep_main_voice 整理成單一聲部；Basic Pitch 每個音的 amplitude
    是模型在該音期間的平均輸出值，當作信心值使用（不是音量）。
    """

    name = "Basic Pitch"

    def __init__(self) -> None:
        self._model = Model(ICASSP_2022_MODEL_PATH)

    def transcribe(self, audio_path: Path, diagnostics_dir: Path | None = None) -> list[NoteEvent]:
        _, _, note_events = predict(str(audio_path), self._model)
        candidates = [
            Candidate(NoteEvent(float(start), float(end), float(pitch)), float(confidence))
            for start, end, pitch, confidence, _ in note_events
        ]
        if diagnostics_dir is not None:
            _write_candidates(candidates, Path(diagnostics_dir) / f"{Path(audio_path).stem}.raw.csv")
        return keep_main_voice(candidates)


def _write_candidates(candidates: list[Candidate], path: Path) -> None:
    """Basic Pitch 原本的多聲部輸出（整理成單一聲部之前）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("onset", "offset", "pitch", "confidence"))
        for event, confidence in sorted(candidates, key=lambda c: c.event.onset):
            writer.writerow((round(event.onset, 4), round(event.offset, 4), event.pitch, round(confidence, 4)))
