"""在調參用片段（vocadito.TUNING_TRACKS）上掃切音參數，找出最佳值（tickets 09、10）。

    python poc/tune_segmentation.py pyin    # 最短長度 × 是否扣除整體音準偏移
    python poc/tune_segmentation.py crepe   # 最短長度 × 有聲門檻（週期性）

f0 曲線每段只算一次（CREPE 為含週期性的原始輸出），再對每組參數切音、對兩位標記者評分取平均。
只看調參用片段；評分用片段完全不碰，避免過度擬合。
"""

from __future__ import annotations

import argparse
import itertools
from statistics import mean
from typing import Callable

from dizi_score import vocadito
from dizi_score.evaluation import evaluate
from dizi_score.segmentation import F0Curve, SegmentationParams, segment

MIN_NOTE_SECONDS = (0.03, 0.045, 0.06, 0.08, 0.1, 0.12, 0.15, 0.2)


def pyin_settings() -> tuple[dict[int, object], list[tuple[str, Callable]]]:
    from dizi_score.transcribers.pyin import PyinTranscriber

    transcriber = PyinTranscriber()
    curves = {t: transcriber.f0_curve(vocadito.audio_path(t)) for t in vocadito.TUNING_TRACKS}
    settings = []
    for seconds, tuning in itertools.product(MIN_NOTE_SECONDS, (True, False)):
        params = SegmentationParams(min_note_seconds=seconds, correct_tuning=tuning)
        settings.append((f"min_note_seconds={seconds} correct_tuning={tuning}", _segmenter(lambda c: c, params)))
    return curves, settings


def crepe_settings() -> tuple[dict[int, object], list[tuple[str, Callable]]]:
    from dizi_score.transcribers.crepe import CrepeTranscriber

    transcriber = CrepeTranscriber()
    outputs = {t: transcriber.estimate(vocadito.audio_path(t)) for t in vocadito.TUNING_TRACKS}
    settings = []
    for seconds, threshold in itertools.product(MIN_NOTE_SECONDS, (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)):
        params = SegmentationParams(min_note_seconds=seconds)
        to_curve = lambda output, threshold=threshold: output.f0_curve(threshold)  # noqa: E731
        settings.append((f"min_note_seconds={seconds} voicing_threshold={threshold}", _segmenter(to_curve, params)))
    return outputs, settings


def _segmenter(to_curve: Callable[[object], F0Curve], params: SegmentationParams) -> Callable:
    return lambda raw: segment(to_curve(raw), params)


METHODS = {"pyin": pyin_settings, "crepe": crepe_settings}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("method", choices=sorted(METHODS))
    args = parser.parse_args()

    raws, settings = METHODS[args.method]()
    references = {
        (t, a): vocadito.load_note_events(vocadito.annotation_path(t, a))
        for t in vocadito.TUNING_TRACKS
        for a in (1, 2)
    }
    print("setting | sequence_similarity | f_measure")
    for label, run in settings:
        estimates = {t: run(raw) for t, raw in raws.items()}
        scores = [evaluate(ref, estimates[t]) for (t, _), ref in references.items()]
        print(f"{label} | {mean(s.sequence_similarity for s in scores):.4f} | {mean(s.f_measure for s in scores):.4f}")


if __name__ == "__main__":
    main()
