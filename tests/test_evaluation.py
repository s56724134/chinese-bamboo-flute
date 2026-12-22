import pytest

from dizi_score.evaluation import evaluate
from dizi_score.note_events import NoteEvent

# 參考譜：C4 D4 E4，各 0.5 秒
REFERENCE = [NoteEvent(0.0, 0.5, 60.0), NoteEvent(0.5, 1.0, 62.0), NoteEvent(1.0, 1.5, 64.0)]


def test_identical_note_events_score_perfectly():
    scores = evaluate(REFERENCE, REFERENCE)
    assert scores.sequence_similarity == 1.0
    assert (scores.precision, scores.recall, scores.f_measure) == (1.0, 1.0, 1.0)


def shifted(events, seconds=0.0, cents=0.0):
    return [NoteEvent(e.onset + seconds, e.offset + seconds, e.pitch + cents / 100) for e in events]


@pytest.mark.parametrize(("seconds", "expected_f"), [(0.04, 1.0), (0.06, 0.0)])
def test_onset_tolerance_is_50_ms(seconds, expected_f):
    scores = evaluate(REFERENCE, shifted(REFERENCE, seconds=seconds))
    assert scores.f_measure == expected_f
    assert scores.sequence_similarity == 1.0  # 第 1 層不看時間


@pytest.mark.parametrize(("cents", "expected"), [(40, 1.0), (60, 0.0)])
def test_pitch_tolerance_is_50_cents_in_both_layers(cents, expected):
    scores = evaluate(REFERENCE, shifted(REFERENCE, cents=cents))
    assert scores.f_measure == expected
    assert scores.sequence_similarity == expected


def test_missing_note():
    scores = evaluate(REFERENCE, [REFERENCE[0], REFERENCE[2]])
    assert scores.sequence_similarity == pytest.approx(2 / 3)
    assert (scores.precision, scores.recall) == pytest.approx((1.0, 2 / 3))
    assert scores.f_measure == pytest.approx(0.8)


def test_extra_note():
    extra = REFERENCE + [NoteEvent(1.5, 2.0, 65.0)]
    scores = evaluate(REFERENCE, extra)
    assert scores.sequence_similarity == pytest.approx(0.75)
    assert (scores.precision, scores.recall) == pytest.approx((0.75, 1.0))
    assert scores.f_measure == pytest.approx(6 / 7)


def test_nothing_detected_scores_zero():
    scores = evaluate(REFERENCE, [])
    assert (scores.sequence_similarity, scores.precision, scores.recall, scores.f_measure) == (0, 0, 0, 0)
