import numpy as np
import pytest

from dizi_score.note_events import midi_to_hz
from dizi_score.segmentation import F0Curve, SegmentationParams, segment

HOP = 0.01  # 每 10 ms 一個點


def curve(*pieces):
    """依序串接 (秒數, MIDI 音高或 None=無聲) 片段，做成 f0 曲線。"""
    pitches = []
    for seconds, pitch in pieces:
        pitches += [pitch] * round(seconds / HOP)
    frequencies = np.array([np.nan if p is None else midi_to_hz(p) for p in pitches])
    return F0Curve(np.arange(len(pitches)) * HOP, frequencies)


def event_fields(events, *fields):
    return [getattr(e, f) for e in events for f in fields]


def test_steady_pitches_become_note_events():
    events = segment(curve((0.5, 60), (0.5, 62)))
    assert event_fields(events, "onset", "offset") == pytest.approx([0.0, 0.5, 0.5, 1.0])
    assert [e.pitch for e in events] == pytest.approx([60, 62])


def test_overall_sharp_singing_still_lands_on_the_right_semitones():
    # 整體偏高 30 cents，加上 ±25 cents 的抖音：不扣偏移的話會在 60 與 61 之間來回跳
    t = np.arange(100) * HOP
    vibrato = 0.25 * np.sin(2 * np.pi * 5 * t)
    pitches = np.concatenate([60.3 + vibrato, 62.3 + vibrato])
    events = segment(F0Curve(np.arange(200) * HOP, midi_to_hz(pitches)))
    assert [e.pitch for e in events] == pytest.approx([60.3, 62.3], abs=0.05)


def test_40_ms_noise_does_not_split_a_long_note():
    events = segment(curve((0.3, 60), (0.04, 67), (0.3, 60)))
    assert event_fields(events, "onset", "offset", "pitch") == pytest.approx([0.0, 0.64, 60])


def test_unvoiced_gap_separates_two_notes_of_the_same_pitch():
    events = segment(curve((0.3, 60), (0.1, None), (0.3, 60)))
    assert event_fields(events, "onset", "offset") == pytest.approx([0.0, 0.3, 0.4, 0.7])


def test_isolated_blip_shorter_than_minimum_is_dropped():
    events = segment(curve((0.3, 60), (0.1, None), (0.04, 64), (0.1, None), (0.3, 62)))
    assert [round(e.pitch) for e in events] == [60, 62]


def test_minimum_length_is_a_parameter():
    params = SegmentationParams(min_note_seconds=0.03)
    events = segment(curve((0.3, 60), (0.1, None), (0.04, 64), (0.1, None), (0.3, 62)), params)
    assert [round(e.pitch) for e in events] == [60, 64, 62]


def test_silence_gives_no_note_events():
    assert segment(curve((0.5, None))) == []
