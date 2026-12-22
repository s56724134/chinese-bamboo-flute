"""樂譜（Score）：以拍為單位的編譜結果，簡譜、MIDI 與示範音檔的共同來源。

設計見 docs/adr/0001-custom-score-model.md：
- 音符存實際音高（MIDI 音高編號）、起始拍與時值（有理數拍數）。
- 不存小節線、休止符與裝飾音；渲染時再推導。
- 譜調由笛調與筒音推算，不另外儲存。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

# 最小時間單位：1/4 拍（十六分音符）。MVP 不支援三連音。
GRID = Fraction(1, 4)

SUPPORTED_TIME_SIGNATURES = {(2, 4), (3, 4), (4, 4)}

_PITCH_CLASSES = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5,
    "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
}
# 譜調名稱的拼法：黑鍵除了 F# 以外都用降記號（笛子常見的 bB、bE 調）。
_KEY_NAMES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

# 大調音階中，各音級相對於 1 的半音數。
MAJOR_SCALE_OFFSETS = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9, 7: 11}


class ScoreError(ValueError):
    """樂譜內容不合法。"""


def pitch_class(name: str) -> int:
    try:
        return _PITCH_CLASSES[name]
    except KeyError:
        raise ScoreError(f"無法辨識的音名：{name!r}") from None


def key_name(pc: int) -> str:
    return _KEY_NAMES[pc % 12]


def _to_fraction(value: Fraction | int | str) -> Fraction:
    return value if isinstance(value, Fraction) else Fraction(value)


@dataclass(frozen=True)
class Note:
    """樂譜中的一個音。pitch 為實際音高（MIDI 音高編號，C4 = 60）。"""

    pitch: int
    onset: Fraction  # 從樂譜開頭算起的拍數
    duration: Fraction  # 拍數

    def __post_init__(self) -> None:
        object.__setattr__(self, "onset", _to_fraction(self.onset))
        object.__setattr__(self, "duration", _to_fraction(self.duration))
        if not 0 <= self.pitch <= 127:
            raise ScoreError(f"音高超出 MIDI 範圍：{self.pitch}")
        if self.onset < 0:
            raise ScoreError(f"起始拍不可為負：{self.onset}")
        if self.duration <= 0:
            raise ScoreError(f"時值必須大於 0：{self.duration}")
        for label, value in (("起始拍", self.onset), ("時值", self.duration)):
            if value % GRID != 0:
                raise ScoreError(f"{label} {value} 不在十六分音符（1/4 拍）的格線上")

    @property
    def end(self) -> Fraction:
        return self.onset + self.duration


@dataclass(frozen=True)
class Score:
    """一份樂譜。

    dizi_key：笛調，例如 "G"（G 調梆笛）。
    tongyin：筒音作幾，1～7，例如 2 表示筒音作 2。
    """

    dizi_key: str
    tongyin: int
    time_signature: tuple[int, int]
    bpm: float
    notes: tuple[Note, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        pitch_class(self.dizi_key)  # 驗證笛調名稱
        if self.tongyin not in MAJOR_SCALE_OFFSETS:
            raise ScoreError(f"筒音必須是 1～7：{self.tongyin}")
        ts = tuple(self.time_signature)
        if ts not in SUPPORTED_TIME_SIGNATURES:
            raise ScoreError(f"MVP 只支援 2/4、3/4、4/4 拍號：{ts[0]}/{ts[1]}")
        object.__setattr__(self, "time_signature", ts)
        if self.bpm <= 0:
            raise ScoreError(f"BPM 必須大於 0：{self.bpm}")
        notes = tuple(sorted(self.notes, key=lambda n: n.onset))
        for prev, nxt in zip(notes, notes[1:]):
            if nxt.onset < prev.end:
                raise ScoreError(f"音符重疊：第 {prev.onset} 拍與第 {nxt.onset} 拍的音（MVP 只處理單一聲部）")
        object.__setattr__(self, "notes", notes)

    @property
    def beats_per_bar(self) -> int:
        return self.time_signature[0]

    @property
    def score_key_pitch_class(self) -> int:
        """譜調（1 = X）的音級類別。

        依慣例，笛子以筒音作 5 時的 1 命名，所以筒音的音高是笛調上方純五度。
        筒音作 X 時，1 就在筒音下方「X 級相對於 1 的音程」處。
        例：G 調梆笛筒音為 D；筒音作 2 → 1 = C；作 5 → 1 = G；作 1 → 1 = D。
        """
        tongyin_pc = (pitch_class(self.dizi_key) + 7) % 12
        return (tongyin_pc - MAJOR_SCALE_OFFSETS[self.tongyin]) % 12

    @property
    def score_key(self) -> str:
        """譜調名稱，例如 "C" 表示 1 = C。"""
        return key_name(self.score_key_pitch_class)

    # --- JSON ---------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "dizi_key": self.dizi_key,
            "tongyin": self.tongyin,
            "time_signature": list(self.time_signature),
            "bpm": self.bpm,
            "notes": [
                {"pitch": n.pitch, "onset": str(n.onset), "duration": str(n.duration)}
                for n in self.notes
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Score:
        return cls(
            dizi_key=data["dizi_key"],
            tongyin=data["tongyin"],
            time_signature=tuple(data["time_signature"]),
            bpm=data["bpm"],
            notes=tuple(
                Note(pitch=n["pitch"], onset=Fraction(n["onset"]), duration=Fraction(n["duration"]))
                for n in data["notes"]
            ),
        )

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> Score:
        return cls.from_dict(json.loads(text))
