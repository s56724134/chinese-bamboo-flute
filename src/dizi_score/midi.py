"""樂譜 → MIDI。與簡譜共用同一份樂譜，確保音高與節奏一致。"""

from __future__ import annotations

from pathlib import Path

import pretty_midi

from dizi_score.score import Score

# General MIDI 沒有笛子音色，暫時以長笛示範；第 6 步改用笛子 SoundFont。
FLUTE_PROGRAM = pretty_midi.instrument_name_to_program("Flute")

# 樂譜不記錄力度，所有音使用同一個中等偏強的力度（MIDI 範圍 1～127）。
VELOCITY = 100


def write_midi(score: Score, midi_path: Path) -> Path:
    """把樂譜寫成 MIDI 檔：拍依 BPM 換算成秒，音高照實際音高寫入。"""
    midi_path = Path(midi_path)
    midi_path.parent.mkdir(parents=True, exist_ok=True)
    seconds_per_beat = 60 / score.bpm
    midi = pretty_midi.PrettyMIDI(initial_tempo=score.bpm)
    beats, unit = score.time_signature
    midi.time_signature_changes.append(pretty_midi.TimeSignature(beats, unit, 0.0))
    instrument = pretty_midi.Instrument(program=FLUTE_PROGRAM, name="Dizi")
    for note in score.notes:
        instrument.notes.append(
            pretty_midi.Note(
                velocity=VELOCITY,
                pitch=note.pitch,
                start=float(note.onset) * seconds_per_beat,
                end=float(note.end) * seconds_per_beat,
            )
        )
    midi.instruments.append(instrument)
    midi.write(str(midi_path))
    return midi_path
