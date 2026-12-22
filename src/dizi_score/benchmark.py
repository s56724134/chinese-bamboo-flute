"""在 vocadito 上執行評分並產出報告。

    python -m dizi_score.benchmark human-ceiling   # 標記者 2 對標記者 1：人類一致程度的上限

報告寫到 output/reports/。只使用評分用片段（vocadito.EVALUATION_TRACKS）。
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dizi_score import vocadito
from dizi_score.evaluation import evaluate
from dizi_score.report import TrackResult, write_report

REPORT_DIR = Path("output/reports")


def human_ceiling(root: Path = vocadito.DEFAULT_ROOT) -> list[TrackResult]:
    """標記者 2 對標記者 1：以標記者 1 為參考譜、標記者 2 當作辨識結果評分。

    代表人類能做到的一致程度。F-measure 與第 1 層對稱；precision 與 recall 會因方向互換。
    """
    results = []
    for track in vocadito.EVALUATION_TRACKS:
        reference = vocadito.load_note_events(vocadito.annotation_path(track, 1, root))
        estimate = vocadito.load_note_events(vocadito.annotation_path(track, 2, root))
        scores = evaluate(reference, estimate)
        results.append(TrackResult(track, vocadito.annotator_name(2), vocadito.annotator_name(1), scores))
    return results


TARGETS = {"human-ceiling": human_ceiling}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", choices=sorted(TARGETS))
    parser.add_argument("--root", type=Path, default=vocadito.DEFAULT_ROOT, help="vocadito 資料夾")
    args = parser.parse_args()

    results = TARGETS[args.target](args.root)
    stem = REPORT_DIR / args.target
    write_report(results, stem.with_suffix(".csv"), stem.with_suffix(".md"))
    print(f"{stem.with_suffix('.md')}（{len(results)} 段）")


if __name__ == "__main__":
    main()
