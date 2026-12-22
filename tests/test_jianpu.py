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
        ((Note(C5, 0, Fraction(1, 2)),), "時值"),
        ((Note(C5, 1, 1),), "休止符"),
        ((Note(C5, 0, 1),), "休止符"),  # 小節未填滿
    ],
)
def test_unsupported_notation_is_reported(notes, reason):
    with pytest.raises(UnsupportedNotation, match=reason):
        to_jianpu_ly(make_score(notes))


# --- 音高記譜（1 = C，中音區 C5～B5） ---------------------------------------


def jianpu_words(*pitches, **overrides):
    """把音高排成連續四分音符（4/4，用 C5 補滿小節），回傳前 len(pitches) 個簡譜字。"""
    padded = list(pitches) + [C5] * (-len(pitches) % 4)
    notes = tuple(Note(p, i, 1) for i, p in enumerate(padded))
    middle_octave = overrides.pop("middle_octave", 5)
    body = to_jianpu_ly(make_score(notes, **overrides), middle_octave).splitlines()[-1]
    return [w for w in body.split() if w != "|"][: len(pitches)]


def test_one_octave_up_gets_one_dot_above():
    assert jianpu_words(84) == ["1'"]  # C6


def test_two_octaves_up_gets_two_dots_above():
    assert jianpu_words(98) == ["2''"]  # D7


def test_one_octave_down_gets_one_dot_below():
    assert jianpu_words(67) == ["5,"]  # G4


@pytest.mark.parametrize(
    ("pitch", "expected"),
    [(73, "#1"), (75, "#2"), (78, "#4"), (80, "#5"), (82, "b7")],  # C#5 D#5 F#5 G#5 Bb5
)
def test_accidentals_follow_fixed_spelling_rule(pitch, expected):
    # 使用者確認的規則：#1、#2、#4、#5 用升記號，只有 7 降半音寫作 b7。
    assert jianpu_words(pitch) == [expected]


@pytest.mark.parametrize(("pitch", "expected"), [(90, "#4'"), (70, "b7,")])  # F#6、Bb4
def test_accidental_combines_with_octave_dots(pitch, expected):
    assert jianpu_words(pitch) == [expected]


def test_tongyin_of_g_dizi_with_tongyin_2_is_unmarked_2():
    # 預設八度基準：G 調梆笛筒音作 2，筒音 D5 寫作不加點的 2（待使用者在 06 確認）
    assert jianpu_words(74) == ["2"]


def test_middle_octave_is_an_explicit_setting():
    notes = tuple(Note(C5, i, 1) for i in range(4))
    text = to_jianpu_ly(make_score(notes), middle_octave=4)
    assert text.splitlines()[-1] == "1' 1' 1' 1' |"


def test_e4_is_low_3_with_default_middle_register():
    # 預設中音區為 C5～B5，所以 E4 低一個八度
    assert jianpu_words(64) == ["3,"]


def test_degrees_follow_a_non_c_score_key():
    # G 調梆笛筒音作 5 → 1 = G；中音區設為 G4～F#5
    assert jianpu_words(67, 71, 78, 79, tongyin=5, middle_octave=4) == ["1", "3", "7", "1'"]


@pytest.mark.skipif(shutil.which("lilypond") is None, reason="需要 LilyPond（請在開發容器內執行）")
def test_render_pdf_smoke(tmp_path):
    # 含高低八度點與升降記號，確認 jianpu-ly 與 LilyPond 都接受這些寫法
    pitches = [67, 70, 72, 74, 73, 75, 78, 80, 84, 90, 98, 72]
    score = make_score(tuple(Note(p, i, 1) for i, p in enumerate(pitches)))
    pdf = render_pdf(score, tmp_path / "score.pdf")
    assert pdf.read_bytes().startswith(b"%PDF")
    assert not (tmp_path / "score.midi").exists()


@pytest.mark.skipif(shutil.which("lilypond") is None, reason="需要 LilyPond（請在開發容器內執行）")
def test_render_pdf_accepts_relative_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    render_pdf(make_score(melody([1, 2, 3, 4])), "out/score.pdf")
    assert (tmp_path / "out" / "score.pdf").read_bytes().startswith(b"%PDF")
