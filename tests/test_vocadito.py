import csv
from pathlib import Path

import pytest

from dizi_score.vocadito import TUNING_TRACKS, load_note_events


def test_note_csv_becomes_note_events(tmp_path):
    # vocadito 格式：開始秒數, 音高 Hz, 長度秒數（沒有標題列）
    path = tmp_path / "vocadito_1_notesA1.csv"
    path.write_text("0.5,440.0,0.25\n1.0,220.0,0.5\n")
    notes = load_note_events(path)
    assert [(n.onset, n.offset) for n in notes] == [(0.5, 0.75), (1.0, 1.5)]
    assert [n.pitch for n in notes] == pytest.approx([69.0, 57.0])  # A4、A3


METADATA = Path("data/eval/vocadito/vocadito_metadata.csv")


@pytest.mark.skipif(not METADATA.is_file(), reason="需要先下載 vocadito")
def test_tuning_tracks_follow_the_singer_rule():
    # 規則：歌手編號排序後每 5 位取 1 位，取其全部片段；同一位歌手不跨兩組
    with METADATA.open(newline="") as f:
        rows = list(csv.DictReader(f))
    singers = sorted({r["singer_id"] for r in rows}, key=lambda s: int(s[1:]))
    tuning_singers = set(singers[::5])
    expected = tuple(sorted(int(r["track_id"]) for r in rows if r["singer_id"] in tuning_singers))
    assert TUNING_TRACKS == expected
