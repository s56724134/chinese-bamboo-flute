"""在調參用片段（vocadito.TUNING_TRACKS）上掃切音參數，找出最佳值（ticket 09）。

    python poc/tune_segmentation.py

f0 曲線每段只算一次，再對每組參數切音、對兩位標記者評分取平均。
只看調參用片段；評分用片段完全不碰，避免過度擬合。
"""

from __future__ import annotations

import itertools
from statistics import mean

from dizi_score import vocadito
from dizi_score.evaluation import evaluate
from dizi_score.segmentation import SegmentationParams, segment
from dizi_score.transcribers.pyin import PyinTranscriber

MIN_NOTE_SECONDS = (0.03, 0.045, 0.06, 0.08, 0.1, 0.12, 0.15, 0.2)
CORRECT_TUNING = (True, False)


def main() -> None:
    transcriber = PyinTranscriber()
    curves = {t: transcriber.f0_curve(vocadito.audio_path(t)) for t in vocadito.TUNING_TRACKS}
    references = {
        (t, a): vocadito.load_note_events(vocadito.annotation_path(t, a))
        for t in vocadito.TUNING_TRACKS
        for a in (1, 2)
    }
    print("min_note_seconds | correct_tuning | sequence_similarity | f_measure")
    for seconds, tuning in itertools.product(MIN_NOTE_SECONDS, CORRECT_TUNING):
        params = SegmentationParams(min_note_seconds=seconds, correct_tuning=tuning)
        scores = [evaluate(ref, segment(curves[t], params)) for (t, _), ref in references.items()]
        similarity = mean(s.sequence_similarity for s in scores)
        f_measure = mean(s.f_measure for s in scores)
        print(f"{seconds:>16} | {tuning!s:>14} | {similarity:>19.4f} | {f_measure:.4f}")


if __name__ == "__main__":
    main()
