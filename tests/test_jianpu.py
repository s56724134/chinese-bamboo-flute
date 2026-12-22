import shutil
from fractions import Fraction

import pytest

from dizi_score.jianpu import UnsupportedNotation, render_pdf, to_jianpu_ly
from dizi_score.score import MAJOR_SCALE_OFFSETS, Note, Score

C5 = 72  # G 調梆笛筒音作 2（1 = C）時，中音區的 1


def melody(degrees, start=C5, beat=Fraction(1)):
    """依簡譜音級（中音區、無升降）建立連續的四分音符。"""
    return tuple(
        Note(start + MAJOR_SCALE_OFFSETS[d], i * beat, beat) for i, d in enumerate(degrees)
    )


def make_score(notes, **overrides):
    kwargs = dict(dizi_key="G", tongyin=2, time_signature=(4, 4), bpm=90, notes=notes)
    kwargs.update(overrides)
    return Score(**kwargs)


def test_simple_melody_in_4_4():
    score = make_score(melody([1, 2, 3, 4, 5, 5, 6, 5]))
    assert to_jianpu_ly(score) == "1=C\n4/4\n4=90\n1 2 3 4 | 5 5 6 5 |\n"


def test_bars_follow_3_4_time_signature():
    score = make_score(melody([1, 2, 3, 4, 5, 6]), time_signature=(3, 4), bpm=72)
    assert to_jianpu_ly(score) == "1=C\n3/4\n4=72\n1 2 3 | 4 5 6 |\n"


def test_score_key_comes_from_tongyin():
    # G 調梆笛筒音作 5 → 1 = G；中音區的 1 為 G5
    score = make_score(melody([1, 3, 5, 1], start=79), tongyin=5)
    assert to_jianpu_ly(score).startswith("1=G\n")


def test_bpm_is_rounded():
    score = make_score(melody([1, 2, 3, 4]), bpm=87.6)
    assert "\n4=88\n" in to_jianpu_ly(score)


@pytest.mark.parametrize(
    ("notes", "reason"),
    [
        ((Note(C5 + 12, 0, 1),), "八度"),
        ((Note(C5 - 1, 0, 1),), "八度"),
        ((Note(C5 + 1, 0, 1),), "升降"),
        ((Note(C5, 0, Fraction(1, 2)),), "時值"),
        ((Note(C5, 1, 1),), "休止符"),
        ((Note(C5, 0, 1),), "休止符"),  # 小節未填滿
    ],
)
def test_unsupported_notation_is_reported(notes, reason):
    with pytest.raises(UnsupportedNotation, match=reason):
        to_jianpu_ly(make_score(notes))


@pytest.mark.skipif(shutil.which("lilypond") is None, reason="需要 LilyPond（請在開發容器內執行）")
def test_render_pdf_smoke(tmp_path):
    pdf = render_pdf(make_score(melody([1, 2, 3, 4, 5, 5, 6, 5])), tmp_path / "score.pdf")
    assert pdf.read_bytes().startswith(b"%PDF")
    assert not (tmp_path / "score.midi").exists()


@pytest.mark.skipif(shutil.which("lilypond") is None, reason="需要 LilyPond（請在開發容器內執行）")
def test_render_pdf_accepts_relative_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    render_pdf(make_score(melody([1, 2, 3, 4])), "out/score.pdf")
    assert (tmp_path / "out" / "score.pdf").read_bytes().startswith(b"%PDF")
