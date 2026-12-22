"""辨識方法的共同介面：音檔進，音符事件清單出。

每種方法（Basic Pitch、pYIN、CREPE，之後的 RMVPE）都實作 Transcriber，
評分工具因此能用同一套流程公平比較它們。
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple, Protocol, Sequence

from dizi_score.note_events import NoteEvent

# keep_main_voice 裁切後短於此長度的碎片會被丟掉。
MIN_PART_SECONDS = 0.05


class Transcriber(Protocol):
    name: str  # 報告中顯示的方法名稱

    def transcribe(self, audio_path: Path, diagnostics_dir: Path | None = None) -> list[NoteEvent]:
        """辨識一段單一聲部的音訊，回傳依時間排序、彼此不重疊的音符事件。

        diagnostics_dir 不為 None 時，把方法的原始輸出（例如多聲部音符、f0 曲線）
        存到這個資料夾，供分數不好時診斷是辨識還是後處理出了問題。
        """
        ...


class Candidate(NamedTuple):
    """可能和其他音重疊的音符事件，以及辨識方法給它的信心值（越大越可信）。"""

    event: NoteEvent
    confidence: float


def keep_main_voice(candidates: Sequence[Candidate]) -> list[NoteEvent]:
    """把可能重疊的音整理成單一聲部：每個時間點只保留信心值最高的音。

    從信心值最高的音開始收，之後的音只能佔用還沒被佔用的時段；一個音因此可能
    被切成幾段，短於 MIN_PART_SECONDS 的碎片丟掉（例如泛音、八度重複多出的尾巴）。
    信心值相同時，先開始的音優先。
    """
    kept: list[NoteEvent] = []
    for event, _ in sorted(candidates, key=lambda c: (-c.confidence, c.event.onset)):
        for start, end in _free_parts(event, kept):
            if end - start >= MIN_PART_SECONDS:
                kept.append(NoteEvent(start, end, event.pitch))
    return sorted(kept, key=lambda e: e.onset)


def _free_parts(event: NoteEvent, kept: Sequence[NoteEvent]) -> list[tuple[float, float]]:
    """event 的時間範圍中，沒有被 kept 佔用的區段。"""
    parts = [(event.onset, event.offset)]
    for other in kept:
        remaining = []
        for start, end in parts:
            if other.offset <= start or other.onset >= end:
                remaining.append((start, end))
                continue
            if start < other.onset:
                remaining.append((start, other.onset))
            if other.offset < end:
                remaining.append((other.offset, end))
        parts = remaining
    return parts
