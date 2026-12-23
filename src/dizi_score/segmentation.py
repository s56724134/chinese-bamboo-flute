"""切音：把 f0 曲線切成音符事件（pYIN、CREPE 等 f0 型辨識方法共用）。

純函式，不碰音檔。流程：
1. 估算整段的整體音準偏移（例如整體偏高 30 cents），並扣除
2. 逐點取最接近的半音
3. 合併連續相同的半音
4. 短於最短長度的片段丟掉；被丟掉的有聲片段兩側若是同一個半音，接回同一個音
5. 無聲處一律切斷

輸出的音高是「半音 + 整體偏移」，也就是歌者實際唱的音高中心，而不是整數半音。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np

from dizi_score.note_events import NoteEvent


@dataclass(frozen=True)
class F0Curve:
    """每個時間點（秒）的基頻（Hz）；無聲的點為 NaN。時間點須等間隔。"""

    times: np.ndarray
    frequencies: np.ndarray

    def __post_init__(self) -> None:
        if len(self.times) != len(self.frequencies):
            raise ValueError("f0 曲線的時間點與頻率數量不一致")


def write_f0_curve(curve: F0Curve, path: Path) -> None:
    """f0 曲線存成 CSV（time, frequency）；無聲的點 frequency 留空。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("time", "frequency"))
        for time, frequency in zip(curve.times, curve.frequencies):
            writer.writerow((round(float(time), 4), "" if np.isnan(frequency) else round(float(frequency), 2)))


def segment_with_diagnostics(
    curve: F0Curve, params: SegmentationParams, audio_path: Path, diagnostics_dir: Path | None
) -> list[NoteEvent]:
    """f0 型辨識方法的共同收尾：需要時把 f0 曲線存成 <音檔名>.f0.csv，再切音。"""
    if diagnostics_dir is not None:
        write_f0_curve(curve, Path(diagnostics_dir) / f"{Path(audio_path).stem}.f0.csv")
    return segment(curve, params)


@dataclass(frozen=True)
class SegmentationParams:
    # 短於此長度的片段丟掉。0.08 為在調參用片段上以 pYIN 掃描所得（0.03～0.2 秒），見 poc/tune_segmentation.py
    min_note_seconds: float = 0.08
    correct_tuning: bool = True  # 是否先扣除整體音準偏移


def segment(curve: F0Curve, params: SegmentationParams = SegmentationParams()) -> list[NoteEvent]:
    """把 f0 曲線切成依時間排序、彼此不重疊的音符事件（流程見模組說明）。"""
    voiced = np.isfinite(curve.frequencies) & (curve.frequencies > 0)
    if not voiced.any():
        return []
    hop = float(np.median(np.diff(curve.times))) if len(curve.times) > 1 else 0.0

    pitches = np.full(len(curve.frequencies), np.nan)
    pitches[voiced] = 69 + 12 * np.log2(curve.frequencies[voiced] / 440)
    offset = _tuning_offset(pitches[voiced]) if params.correct_tuning else 0.0
    semitones = np.where(voiced, np.round(pitches - offset), np.nan)

    min_frames = params.min_note_seconds / hop if hop else 0
    notes: list[_Piece] = []
    current: _Piece | None = None  # 正在累積的音；遇到無聲或不同半音才結束
    for piece in _pieces(semitones):
        if piece.semitone is None:  # 無聲：切斷
            current = None
        elif piece.end - piece.start < min_frames:  # 太短：丟掉，但不切斷前面的音
            continue
        elif current is not None and current.semitone == piece.semitone:
            # 中間只隔了被丟掉的短片段：接回同一個音
            current = notes[-1] = _Piece(current.start, piece.end, current.semitone)
        else:
            current = piece
            notes.append(piece)

    return [
        NoteEvent(float(curve.times[n.start]), float(curve.times[n.end - 1]) + hop, n.semitone + offset)
        for n in notes
    ]


class _Piece(NamedTuple):
    """f0 曲線上連續同一個半音的一段：第 start 到 end - 1 個點；無聲時 semitone 為 None。"""

    start: int
    end: int
    semitone: float | None


def _tuning_offset(pitches: np.ndarray) -> float:
    """整體音準偏移（半音，介於 -0.5 與 0.5）：各點偏離最近半音的量取圓周平均。

    用圓周平均是因為偏 +0.5 與 -0.5 其實是同一件事，直接平均會互相抵銷。
    """
    angles = 2 * np.pi * (pitches - np.round(pitches))
    return float(np.arctan2(np.sin(angles).mean(), np.cos(angles).mean()) / (2 * np.pi))


def _pieces(semitones: np.ndarray) -> list[_Piece]:
    """把逐點半音（無聲為 NaN）切成連續相同值的片段。"""
    pieces = []
    start = 0
    for i in range(1, len(semitones) + 1):
        if i == len(semitones) or not _same(semitones[i], semitones[start]):
            value = semitones[start]
            pieces.append(_Piece(start, i, None if np.isnan(value) else float(value)))
            start = i
    return pieces


def _same(a: float, b: float) -> bool:
    return (np.isnan(a) and np.isnan(b)) or a == b
