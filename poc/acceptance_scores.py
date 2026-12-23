"""產出 ticket 06 目視驗收用的簡譜 PDF，存到 output/acceptance/。

    python poc/acceptance_scores.py
"""

from __future__ import annotations

import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import librosa

from dizi_score.jianpu import render_pdf
from dizi_score.score import Note, Score

OUT = Path("output/acceptance")


def melody(*items: tuple[str | None, float]) -> tuple[Note, ...]:
    """依序串接 (音名或 None=休止, 拍數)。"""
    notes, position = [], Fraction(0)
    for name, beats in items:
        beats = Fraction(beats)
        if name is not None:
            notes.append(Note(int(librosa.note_to_midi(name)), position, beats))
        position += beats
    return tuple(notes)


def g_dizi(tongyin: int, time_signature: tuple[int, int], *items) -> Score:
    return Score("G", tongyin, time_signature, 80, melody(*items))


SCORES = {
    # 1. 4/4 綜合測試譜（G 調梆笛，筒音作 2，1=C）
    "01-test-4-4": g_dizi(
        2, (4, 4),
        ("C5", 1), ("D5", 1), ("E5", 1), ("F5", 1),  # 中音區：不加點
        ("G5", 1), ("A5", 1), ("B5", 1), ("C6", 1),  # C6 = 高音 1
        ("A4", 1), ("B4", 1), ("D6", 1), (None, 1),  # 低音 6 7、高音 2、四分休止
        ("C5", .5), ("D5", .5), ("E5", .5), ("F5", .5), ("G5", .25), ("A5", .25), ("G5", .25), ("F5", .25), ("E5", 1),  # 八分、十六分
        ("E5", 1.5), ("D5", .5), ("C5", .75), ("D5", .25), ("E5", 1),  # 附點四分、附點八分
        ("C5", .5), (None, .5), ("D5", .25), (None, .25), ("E5", .5), (None, 1), ("G5", 1),  # 各種休止符
        ("C5", 1), ("D5", 1), ("E5", 4), ("F#5", 1), ("A#5", 1),  # 跨小節連音線、升 4、降 7
        ("G5", 4),  # 全音符
    ),
    # 2. 3/4
    "02-test-3-4": g_dizi(
        2, (3, 4),
        ("G5", 1), ("E5", 1), ("D5", 1),
        ("C5", 1.5), ("D5", .5), ("E5", 1),
        ("G5", 3),
    ),
    # 3. 2/4
    "03-test-2-4": g_dizi(
        2, (2, 4),
        ("C5", .5), ("D5", .5), ("E5", 1),
        ("E5", .25), ("D5", .25), ("C5", .25), ("D5", .25), ("E5", .5), (None, .5),
        ("C5", 2),
    ),
    # 4、5. 同一支 G 調梆笛、從筒音 D5 吹到 D6：筒音作 2 與筒音作 5 的寫法
    "04-tongyin-2": g_dizi(
        2, (4, 4),
        ("D5", 1), ("E5", 1), ("F5", 1), ("G5", 1), ("A5", 1), ("B5", 1), ("C6", 1), ("D6", 1),
    ),
    "05-tongyin-5": g_dizi(
        5, (4, 4),
        ("D5", 1), ("E5", 1), ("F#5", 1), ("G5", 1), ("A5", 1), ("B5", 1), ("C6", 1), ("D6", 1),
    ),
    # 6. 切分音：目前的寫法（從半拍開始、有單一寫法的音不拆）
    "06-syncopation-current": g_dizi(
        2, (4, 4),
        ("C5", .5), ("D5", 1), ("E5", .5), ("F5", 2),
        ("C5", .5), ("D5", 2), ("E5", 1.5),
    ),
}

# 7. 切分音的另一種寫法：依拍點拆開、加連音線（手寫 jianpu-ly 文字，與 06 同一段旋律）
SYNCOPATION_TIED = "1=C\n4/4\n4=80\nq1 q2 ~ q2 q3 4 - | q1 q2 ~ 2 ~ q2 q3 ~ 3 |\n"


def render_text(text: str, pdf_path: Path) -> None:
    pdf_path = pdf_path.resolve()
    stem = pdf_path.with_suffix("")
    stem.with_suffix(".txt").write_text(text, encoding="utf-8")
    ly = subprocess.run(
        [sys.executable, "-m", "jianpu_ly", str(stem.with_suffix(".txt"))], capture_output=True, text=True, check=True
    ).stdout
    stem.with_suffix(".ly").write_text(ly, encoding="utf-8")
    subprocess.run(["lilypond", "-s", "-o", str(stem), str(stem.with_suffix(".ly"))], check=True)
    stem.with_suffix(".midi").unlink(missing_ok=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, score in SCORES.items():
        render_pdf(score, OUT / f"{name}.pdf")
        print(name, (OUT / f"{name}.txt").read_text(encoding="utf-8").splitlines()[-1])
    render_text(SYNCOPATION_TIED, OUT / "07-syncopation-tied.pdf")
    print("07-syncopation-tied", SYNCOPATION_TIED.splitlines()[-1])


if __name__ == "__main__":
    main()
