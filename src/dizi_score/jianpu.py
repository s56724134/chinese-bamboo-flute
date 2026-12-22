"""簡譜渲染：樂譜 → jianpu-ly 文字 → LilyPond PDF。

支援樂譜可表示的所有內容：任意音高（高低八度點、升降記號），以及十六分音符
格線上的任意時值。音符間的空隙與最後一個小節補上對齊拍點的休止符；跨小節或
沒有單一寫法的時值依拍點拆開，並以連音線相連。
"""

from __future__ import annotations

import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Callable, Iterable, NamedTuple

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

# 時值（拍）→ jianpu-ly 寫法範本，{} 填入音高字。
# q 為八分音符（一條減時線），s 為十六分音符（兩條減時線），. 為附點，- 為增時線。
_DURATION_FORMS = {
    Fraction(4): "{} - - -",
    Fraction(3): "{} - -",
    Fraction(2): "{} -",
    Fraction(1): "{}",
    Fraction(1, 2): "q{}",
    Fraction(1, 4): "s{}",
    Fraction(3, 2): "{}.",
    Fraction(3, 4): "q{}.",
}

# 休止符時值（拍）→ jianpu-ly 寫法。多拍的休止寫成每拍一個 0（簡譜慣例，不用增時線）。
_REST_WORDS = {Fraction(1): "0", Fraction(1, 2): "q0", Fraction(1, 4): "s0"}


class RenderError(RuntimeError):
    """jianpu-ly 或 LilyPond 執行失敗。"""


def _middle_one_pitch(score: Score, middle_octave: int) -> int:
    """中音區 1 的實際音高（MIDI 音高編號）。"""
    return 12 * (middle_octave + 1) + score.score_key_pitch_class


def _note_word(pitch: int, duration: Fraction, score: Score, middle_octave: int) -> str:
    octave, offset = divmod(pitch - _middle_one_pitch(score, middle_octave), 12)
    degree = _DEGREE_BY_OFFSET[offset]
    dots = "'" * octave if octave > 0 else "," * -octave
    return _DURATION_FORMS[duration].format(f"{degree}{dots}")


class _Token(NamedTuple):
    """jianpu-ly 文字中的一個字（音符或休止符），以及它結束在第幾拍。"""

    end: Fraction
    text: str


def _note_fits(position: Fraction, length: Fraction) -> bool:
    """一拍以上的音從拍點開始；不到一拍的音不跨過拍點（例如 s1 q1.、q1 q1）。"""
    if length >= 1:
        return position % 1 == 0
    return position % 1 + length <= 1


def _rest_fits(position: Fraction, length: Fraction) -> bool:
    """休止符從自己長度的倍數開始，例如從第 1.5 拍起寫成 q0 0 0，而不是 0 0 q0。"""
    return position % length == 0


def _split(
    start: Fraction, end: Fraction, lengths: Iterable[Fraction], fits: Callable[[Fraction, Fraction], bool]
) -> list[Fraction]:
    """把 start～end 拆成幾段時值：每次選符合 fits、且不超過 end 的最長時值。

    lengths 必須包含 1/4 拍，樂譜的時間又都落在 1/4 拍的格線上，所以一定拆得完。
    """
    lengths = sorted(lengths, reverse=True)
    pieces = []
    position = start
    while position < end:
        piece = next(n for n in lengths if position + n <= end and fits(position, n))
        pieces.append(piece)
        position += piece
    return pieces


def _next_bar_line(position: Fraction, bar_length: int) -> Fraction:
    """position 之後（不含 position 本身）的第一條小節線。"""
    return (position // bar_length + 1) * bar_length


def _note_tokens(note: Note, score: Score, middle_octave: int) -> list[_Token]:
    """把一個音在小節線切開，再拆成寫得出來的幾段；除了最後一段，每段後面加連音線 ~。

    在小節內有單一寫法的時值（例如 1.、3 - -）不拆，保留切分音的寫法（例如 q1 2 q3）；
    其餘依 _note_fits 拆開，例如 1¼ 拍寫成 1 ~ s1。
    """
    pieces = []
    start = note.onset
    while start < note.end:
        bar_end = min(note.end, _next_bar_line(start, score.beats_per_bar))
        if bar_end - start in _DURATION_FORMS:
            pieces.append(bar_end - start)
        else:
            pieces += _split(start, bar_end, _DURATION_FORMS, _note_fits)
        start = bar_end

    tokens = []
    position = note.onset
    for i, length in enumerate(pieces):
        position += length
        word = _note_word(note.pitch, length, score, middle_octave)
        tokens.append(_Token(position, word if i == len(pieces) - 1 else f"{word} ~"))
    return tokens


def _rest_tokens(start: Fraction, end: Fraction) -> list[_Token]:
    """把 start～end 的休止拆成 0（一拍）、q0（半拍）、s0（四分之一拍）。"""
    tokens = []
    position = start
    for length in _split(start, end, _REST_WORDS, _rest_fits):
        position += length
        tokens.append(_Token(position, _REST_WORDS[length]))
    return tokens


def to_jianpu_ly(score: Score, middle_octave: int = DEFAULT_MIDDLE_OCTAVE) -> str:
    """把樂譜轉成 jianpu-ly 的輸入文字。小節線以 "|" 明確標出。"""
    bar_length = score.beats_per_bar
    tokens: list[_Token] = []  # 依時間順序排列的音符與休止符
    position = Fraction(0)
    for note in score.notes:
        tokens += _rest_tokens(position, note.onset)
        tokens += _note_tokens(note, score, middle_octave)
        position = note.end
    # 最後一個小節補滿休止符；沒有音符的樂譜也至少有一個小節。
    if position % bar_length != 0 or not tokens:
        tokens += _rest_tokens(position, _next_bar_line(position, bar_length))

    bars: list[str] = []
    current: list[str] = []
    for token in tokens:
        current.append(token.text)
        if token.end % bar_length == 0:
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
