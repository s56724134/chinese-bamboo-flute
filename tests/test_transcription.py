from pathlib import Path

import numpy as np
import pytest

from dizi_score.note_events import NoteEvent
from dizi_score.transcription import Candidate, keep_main_voice


def test_non_overlapping_note_events_are_kept_in_time_order():
    later, earlier = NoteEvent(1.0, 1.5, 64.0), NoteEvent(0.0, 0.5, 60.0)
    assert keep_main_voice([Candidate(later, 0.9), Candidate(earlier, 0.5)]) == [earlier, later]


def test_fully_covered_less_confident_event_is_dropped():
    # 例如 Basic Pitch 同時輸出的高八度泛音
    main, octave = NoteEvent(0.0, 1.0, 60.0), NoteEvent(0.1, 0.9, 72.0)
    assert keep_main_voice([Candidate(octave, 0.3), Candidate(main, 0.8)]) == [main]


def test_slightly_overlapping_less_confident_event_is_trimmed():
    # 圓滑連接時前後音重疊 0.1 秒：信心值較低的音讓出重疊的部分
    first, second = NoteEvent(0.0, 0.6, 60.0), NoteEvent(0.5, 1.0, 62.0)
    assert keep_main_voice([Candidate(first, 0.8), Candidate(second, 0.5)]) == [
        first,
        NoteEvent(0.6, 1.0, 62.0),
    ]
    assert keep_main_voice([Candidate(first, 0.5), Candidate(second, 0.8)]) == [
        NoteEvent(0.0, 0.5, 60.0),
        second,
    ]


def test_each_time_point_keeps_its_most_confident_event():
    # 長而信心低的音橫跨兩個信心高的短音：沒被佔用的每一段都保留
    long_quiet = NoteEvent(0.0, 2.0, 60.0)
    loud_a, loud_b = NoteEvent(0.2, 0.5, 64.0), NoteEvent(1.0, 1.3, 67.0)
    kept = keep_main_voice([Candidate(long_quiet, 0.3), Candidate(loud_a, 0.9), Candidate(loud_b, 0.9)])
    assert kept == [
        NoteEvent(0.0, 0.2, 60.0),
        loud_a,
        NoteEvent(0.5, 1.0, 60.0),
        loud_b,
        NoteEvent(1.3, 2.0, 60.0),
    ]


def test_leftover_shorter_than_50_ms_is_dropped():
    main, longer_octave = NoteEvent(0.0, 1.0, 60.0), NoteEvent(0.0, 1.03, 72.0)
    assert keep_main_voice([Candidate(main, 0.8), Candidate(longer_octave, 0.3)]) == [main]


def test_equal_confidence_favours_the_earlier_event():
    first, second = NoteEvent(0.0, 0.6, 60.0), NoteEvent(0.5, 1.0, 62.0)
    assert keep_main_voice([Candidate(second, 0.5), Candidate(first, 0.5)]) == [
        first,
        NoteEvent(0.6, 1.0, 62.0),
    ]


def assert_transcribes_synthetic_melody(transcriber, synthetic_melody):
    path, expected = synthetic_melody
    events = transcriber.transcribe(path)
    assert [round(e.pitch) for e in events] == [pitch for _, pitch in expected]
    assert [e.onset for e in events] == pytest.approx([onset for onset, _ in expected], abs=0.05)
    assert all(a.offset <= b.onset for a, b in zip(events, events[1:]))  # 單一聲部


@pytest.mark.slow
def test_basic_pitch_transcribes_synthetic_melody(synthetic_melody):
    from dizi_score.transcribers.basic_pitch import BasicPitchTranscriber

    assert_transcribes_synthetic_melody(BasicPitchTranscriber(), synthetic_melody)


DIZI_SMOKE_CLIP = Path("data/smoke/dizi.wav")  # 由使用者錄製（ticket 11）


@pytest.mark.slow
@pytest.mark.skipif(not DIZI_SMOKE_CLIP.is_file(), reason="尚未錄製笛子冒煙測試片段")
def test_basic_pitch_runs_on_dizi_recording():
    from dizi_score.transcribers.basic_pitch import BasicPitchTranscriber

    events = BasicPitchTranscriber().transcribe(DIZI_SMOKE_CLIP)
    assert len(events) >= 10  # 約 20 秒的旋律，至少該有十幾個音


@pytest.mark.slow
def test_pyin_transcribes_synthetic_melody(synthetic_melody):
    from dizi_score.transcribers.pyin import PyinTranscriber

    assert_transcribes_synthetic_melody(PyinTranscriber(), synthetic_melody)


@pytest.mark.slow
@pytest.mark.gpu
def test_crepe_transcribes_synthetic_melody_on_gpu(synthetic_melody):
    from dizi_score.transcribers.crepe import CrepeTranscriber

    transcriber = CrepeTranscriber()
    assert transcriber.device == "cuda"
    assert_transcribes_synthetic_melody(transcriber, synthetic_melody)


@pytest.mark.slow
def test_crepe_gives_the_same_result_every_run(synthetic_melody):
    # 報告必須能重現；torchcrepe 內建的解碼會加隨機雜訊
    from dizi_score.transcribers.crepe import CrepeTranscriber

    path, _ = synthetic_melody
    first = CrepeTranscriber().estimate(path)
    second = CrepeTranscriber().estimate(path)
    assert first.frequencies.tolist() == second.frequencies.tolist()


@pytest.mark.slow
def test_crepe_pitch_is_finer_than_its_20_cent_bins(synthetic_melody):
    # CREPE 每格 20 cents；C4 落在兩格之間，局部加權平均應把誤差壓到幾 cents 以內
    from dizi_score.note_events import hz_to_midi
    from dizi_score.transcribers.crepe import CrepeTranscriber

    path, _ = synthetic_melody
    output = CrepeTranscriber().estimate(path)
    during_c4 = (output.times > 0.2) & (output.times < 0.5)
    cents_error = 100 * (np.median([hz_to_midi(f) for f in output.frequencies[during_c4]]) - 60)
    assert abs(cents_error) < 3
