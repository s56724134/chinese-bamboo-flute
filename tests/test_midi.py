from fractions import Fraction

import pretty_midi
import pytest

from dizi_score.midi import write_midi
from dizi_score.score import Note, Score


def make_score(notes, **overrides):
    kwargs = dict(dizi_key="G", tongyin=2, time_signature=(4, 4), bpm=120, notes=tuple(notes))
    kwargs.update(overrides)
    return Score(**kwargs)


def read_back(score, tmp_path):
    path = write_midi(score, tmp_path / "score.mid")
    return pretty_midi.PrettyMIDI(str(path))


def test_note_pitch_and_seconds_follow_bpm(tmp_path):
    # BPM 120：一拍 0.5 秒
    midi = read_back(make_score([Note(72, 0, 1)]), tmp_path)
    [note] = midi.instruments[0].notes
    assert note.pitch == 72
    assert note.start == pytest.approx(0.0, abs=1e-3)
    assert note.end == pytest.approx(0.5, abs=1e-3)


def test_single_track_with_flute_program(tmp_path):
    midi = read_back(make_score([Note(72, 0, 1)]), tmp_path)
    assert len(midi.instruments) == 1
    assert pretty_midi.program_to_instrument_name(midi.instruments[0].program) == "Flute"


def test_fractional_beats_convert_to_seconds(tmp_path):
    # BPM 90：一拍 2/3 秒。附點四分、八分、跨小節的長音
    notes = [Note(72, 0, Fraction(3, 2)), Note(74, Fraction(3, 2), Fraction(1, 2)), Note(76, 3, 3)]
    midi = read_back(make_score(notes, bpm=90), tmp_path)
    got = [(n.pitch, n.start, n.end) for n in midi.instruments[0].notes]
    expected = [(72, 0.0, 1.0), (74, 1.0, 4 / 3), (76, 2.0, 4.0)]
    assert [p for p, _, _ in got] == [p for p, _, _ in expected]
    for (_, start, end), (_, want_start, want_end) in zip(got, expected):
        assert start == pytest.approx(want_start, abs=1e-3)
        assert end == pytest.approx(want_end, abs=1e-3)


def test_tempo_is_stored_in_the_file(tmp_path):
    midi = read_back(make_score([Note(72, 0, 1)], bpm=87.5), tmp_path)
    _, tempi = midi.get_tempo_changes()
    assert tempi[0] == pytest.approx(87.5, abs=0.01)


def test_empty_score_writes_a_midi_file_without_notes(tmp_path):
    midi = read_back(make_score([]), tmp_path)  # 讀得回來，代表檔案有效
    assert [n for inst in midi.instruments for n in inst.notes] == []


@pytest.mark.parametrize("time_signature", [(2, 4), (3, 4), (4, 4)])
def test_time_signature_is_stored_in_the_file(tmp_path, time_signature):
    midi = read_back(make_score([Note(72, 0, 1)], time_signature=time_signature), tmp_path)
    [ts] = midi.time_signature_changes
    assert (ts.numerator, ts.denominator, ts.time) == (*time_signature, 0)


def test_repeated_same_pitch_notes_stay_separate(tmp_path):
    # 同音高首尾相接時，前一個音的結束不可吃掉後一個音的開始
    notes = [Note(72, 0, 1), Note(72, 1, 1), Note(72, 2, Fraction(1, 4))]
    midi = read_back(make_score(notes), tmp_path)
    got = [t for n in midi.instruments[0].notes for t in (n.start, n.end)]
    assert got == pytest.approx([0.0, 0.5, 0.5, 1.0, 1.0, 1.125], abs=1e-3)
