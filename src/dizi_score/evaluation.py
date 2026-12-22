"""評分：比較參考譜與辨識結果兩份音符事件清單。

第 1 層：只比對音高序列、不看時間（編輯距離），最快看出音有沒有聽對。
第 2 層：mir_eval note F-measure，onset 容許 ±50 ms、音高容許 ±50 cents、不計 offset。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import mir_eval
import numpy as np

from dizi_score.note_events import NoteEvent

ONSET_TOLERANCE_SECONDS = 0.05
PITCH_TOLERANCE_CENTS = 50.0


@dataclass(frozen=True)
class Scores:
    sequence_similarity: float  # 第 1 層：1 − 正規化編輯距離
    precision: float  # 第 2 層
    recall: float
    f_measure: float


def evaluate(reference: Sequence[NoteEvent], estimate: Sequence[NoteEvent]) -> Scores:
    precision, recall, f_measure = _note_f_measure(reference, estimate)
    return Scores(_sequence_similarity(reference, estimate), precision, recall, f_measure)


def _same_pitch(a: NoteEvent, b: NoteEvent) -> bool:
    return abs(a.pitch - b.pitch) * 100 <= PITCH_TOLERANCE_CENTS


def _sequence_similarity(reference: Sequence[NoteEvent], estimate: Sequence[NoteEvent]) -> float:
    """以編輯距離對齊兩個音高序列，回傳 1 − 距離 / 較長序列的長度。"""
    longest = max(len(reference), len(estimate))
    if longest == 0:
        return 1.0
    # previous[j]：reference 前 i−1 個音與 estimate 前 j 個音的編輯距離
    previous = list(range(len(estimate) + 1))
    for i, ref_note in enumerate(reference, start=1):
        current = [i]
        for j, est_note in enumerate(estimate, start=1):
            substitution = previous[j - 1] + (0 if _same_pitch(ref_note, est_note) else 1)
            current.append(min(previous[j] + 1, current[j - 1] + 1, substitution))
        previous = current
    return 1 - previous[-1] / longest


def _note_f_measure(
    reference: Sequence[NoteEvent], estimate: Sequence[NoteEvent]
) -> tuple[float, float, float]:
    def arrays(notes: Sequence[NoteEvent]) -> tuple[np.ndarray, np.ndarray]:
        intervals = np.array([[n.onset, n.offset] for n in notes]).reshape(-1, 2)
        pitches = np.array([n.frequency for n in notes])
        return intervals, pitches

    ref_intervals, ref_pitches = arrays(reference)
    est_intervals, est_pitches = arrays(estimate)
    precision, recall, f_measure, _ = mir_eval.transcription.precision_recall_f1_overlap(
        ref_intervals,
        ref_pitches,
        est_intervals,
        est_pitches,
        onset_tolerance=ONSET_TOLERANCE_SECONDS,
        pitch_tolerance=PITCH_TOLERANCE_CENTS,
        offset_ratio=None,
    )
    return float(precision), float(recall), float(f_measure)
