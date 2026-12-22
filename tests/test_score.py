from fractions import Fraction

import pytest

from dizi_score.score import Note, Score, ScoreError


def make_score(notes=(), **overrides):
    kwargs = dict(dizi_key="G", tongyin=2, time_signature=(4, 4), bpm=90, notes=tuple(notes))
    kwargs.update(overrides)
    return Score(**kwargs)


@pytest.mark.parametrize(
    ("dizi_key", "tongyin", "expected"),
    [
        ("G", 2, "C"),  # 使用者的設定：G 調梆笛筒音作 2 → 1 = C
        ("G", 5, "G"),
        ("G", 1, "D"),
        ("F", 2, "Bb"),
        ("D", 5, "D"),
    ],
)
def test_score_key_derived_from_dizi_key_and_tongyin(dizi_key, tongyin, expected):
    assert make_score(dizi_key=dizi_key, tongyin=tongyin).score_key == expected


def test_notes_are_sorted_by_onset():
    score = make_score([Note(64, 1, 1), Note(60, 0, 1)])
    assert [n.pitch for n in score.notes] == [60, 64]


def test_rejects_overlapping_notes():
    with pytest.raises(ScoreError, match="重疊"):
        make_score([Note(60, 0, 2), Note(62, 1, 1)])


def test_adjacent_notes_are_not_overlapping():
    make_score([Note(60, 0, 1), Note(62, 1, 1)])


@pytest.mark.parametrize(
    ("onset", "duration"),
    [(Fraction(1, 8), Fraction(1)), (Fraction(0), Fraction(1, 3)), (Fraction(0), Fraction(1, 8))],
)
def test_rejects_times_off_the_sixteenth_note_grid(onset, duration):
    with pytest.raises(ScoreError, match="格線"):
        Note(60, onset, duration)


def test_accepts_sixteenth_note_grid():
    Note(60, Fraction(3, 4), Fraction(1, 4))


@pytest.mark.parametrize("time_signature", [(6, 8), (3, 8), (5, 4)])
def test_rejects_unsupported_time_signatures(time_signature):
    with pytest.raises(ScoreError, match="拍號"):
        make_score(time_signature=time_signature)


@pytest.mark.parametrize("tongyin", [0, 8])
def test_rejects_invalid_tongyin(tongyin):
    with pytest.raises(ScoreError, match="筒音"):
        make_score(tongyin=tongyin)


def test_rejects_unknown_dizi_key():
    with pytest.raises(ScoreError, match="音名"):
        make_score(dizi_key="H")


@pytest.mark.parametrize("duration", [0, -1])
def test_rejects_non_positive_duration(duration):
    with pytest.raises(ScoreError, match="時值"):
        Note(60, 0, duration)


def test_json_round_trip():
    score = make_score(
        [Note(72, 0, Fraction(3, 2)), Note(74, Fraction(3, 2), Fraction(1, 4))],
        time_signature=(3, 4),
        bpm=87.5,
    )
    assert Score.from_json(score.to_json()) == score
