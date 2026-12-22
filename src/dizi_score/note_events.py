"""音符事件（Note Event）：以秒為單位的一個音，辨識結果與參考譜的共同格式。

音符事件還沒對齊拍點，因此還不是樂譜（見 GLOSSARY.md）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class NoteEvent:
    """onset、offset 為秒；pitch 為浮點 MIDI 音高編號（容許參考譜帶有 cents 偏差）。"""

    onset: float
    offset: float
    pitch: float

    def __post_init__(self) -> None:
        if self.offset <= self.onset:
            raise ValueError(f"音符事件的結束時間必須晚於開始時間：{self.onset}～{self.offset}")

    @property
    def frequency(self) -> float:
        """音高的頻率（Hz）。"""
        return midi_to_hz(self.pitch)


def hz_to_midi(frequency: float) -> float:
    return 69 + 12 * math.log2(frequency / 440)


def midi_to_hz(pitch: float) -> float:
    return 440 * 2 ** ((pitch - 69) / 12)
