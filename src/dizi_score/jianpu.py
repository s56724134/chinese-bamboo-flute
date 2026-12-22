"""簡譜渲染：樂譜 → jianpu-ly 文字 → LilyPond PDF。

目前支援的範圍：任意音高（高低八度點、升降記號）；四分音符、音符從第 0 拍起
連續不間斷、每小節填滿。其他節奏記譜（其他時值、休止符、跨小節連音線）
會擲出 UnsupportedNotation，之後再逐步加入。
"""

from __future__ import annotations

import subprocess
import sys
from fractions import Fraction
from pathlib import Path

from dizi_score.score import Note, Score

# 不加點的中音區：譜調的 1 位於第幾個八度（科學音高記號，C4 = 中央 C）。
# G 調梆笛筒音作 2 時為 C5～B5，筒音 D5 寫作不加點的 2。（待使用者確認）
DEFAULT_MIDDLE_OCTAVE = 5

# 相對於 1 的半音數 → 簡譜音級（含升降記號），12 個半音都有寫法。
# 升降記號固定規則（使用者確認）：#1、#2、#4、#5 用升記號，7 降半音寫作 b7。
_DEGREE_BY_OFFSET = {
    0: "1", 1: "#1", 2: "2", 3: "#2", 4: "3", 5: "4",
    6: "#4", 7: "5", 8: "#5", 9: "6", 10: "b7", 11: "7",
}


class UnsupportedNotation(NotImplementedError):
    """樂譜含有渲染器尚未支援的記譜。"""


class RenderError(RuntimeError):
    """jianpu-ly 或 LilyPond 執行失敗。"""


def _middle_one_pitch(score: Score, middle_octave: int) -> int:
    """中音區 1 的實際音高（MIDI 音高編號）。"""
    return 12 * (middle_octave + 1) + score.score_key_pitch_class


def _note_word(note: Note, score: Score, middle_octave: int) -> str:
    octave, offset = divmod(note.pitch - _middle_one_pitch(score, middle_octave), 12)
    degree = _DEGREE_BY_OFFSET[offset]
    if note.duration != 1:
        raise UnsupportedNotation(f"時值 {note.duration} 拍（目前只支援四分音符）")
    dots = "'" * octave if octave > 0 else "," * -octave
    return f"{degree}{dots}"


def to_jianpu_ly(score: Score, middle_octave: int = DEFAULT_MIDDLE_OCTAVE) -> str:
    """把樂譜轉成 jianpu-ly 的輸入文字。小節線以 "|" 明確標出。"""
    # 先檢查每個音的記譜，再檢查空隙，讓錯誤訊息指出最具體的原因。
    words = [_note_word(note, score, middle_octave) for note in score.notes]

    expected = Fraction(0)
    for note in score.notes:
        if note.onset != expected:
            raise UnsupportedNotation(f"第 {expected} 拍是空隙（尚未支援休止符）")
        expected = note.end
    if expected % score.beats_per_bar != 0:
        raise UnsupportedNotation("最後一個小節未填滿（尚未支援休止符）")

    bars: list[str] = []
    current: list[str] = []
    for note, word in zip(score.notes, words):
        current.append(word)
        if note.end % score.beats_per_bar == 0:
            bars.append(" ".join(current))
            current = []

    beats, unit = score.time_signature
    header = [f"1={score.score_key}", f"{beats}/{unit}", f"4={round(score.bpm)}"]
    body = " | ".join(bars) + " |" if bars else ""
    return "\n".join(header + [body]) + "\n"


def render_pdf(score: Score, pdf_path: Path, middle_octave: int = DEFAULT_MIDDLE_OCTAVE) -> Path:
    """把樂譜排成 PDF。中間產物（.txt、.ly）留在 PDF 旁邊，方便除錯。"""
    # LilyPond 會切換到 -o 指定的資料夾，相對路徑會因此失效，所以一律轉成絕對路徑。
    pdf_path = Path(pdf_path).resolve()
    if pdf_path.suffix != ".pdf":
        raise ValueError(f"輸出檔名必須以 .pdf 結尾：{pdf_path}")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    stem = pdf_path.with_suffix("")
    txt_path, ly_path = stem.with_suffix(".txt"), stem.with_suffix(".ly")

    txt_path.write_text(to_jianpu_ly(score, middle_octave), encoding="utf-8")
    ly = _run([sys.executable, "-m", "jianpu_ly", str(txt_path)], "jianpu-ly")
    ly_path.write_text(ly, encoding="utf-8")
    _run(["lilypond", "-s", "-o", str(stem), str(ly_path)], "LilyPond")

    # jianpu-ly 產生的 .ly 內含 MIDI 區塊，LilyPond 會順帶輸出 MIDI。那份 MIDI 的八度
    # 不是實際音高，刪掉以免和樂譜輸出的正式 MIDI 混淆。
    stem.with_suffix(".midi").unlink(missing_ok=True)

    if not pdf_path.is_file():
        raise RenderError(f"LilyPond 沒有產出 {pdf_path}")
    return pdf_path


def _run(cmd: list[str], name: str) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RenderError(f"{name} 執行失敗（{result.returncode}）：\n{result.stderr}")
    return result.stdout
