"""評分報告：每個片段、每種方法、每位標記者一列，加上平均，存成 CSV 與 Markdown。

輸出內容只取決於輸入的評分結果（排序、四捨五入固定），重跑會得到相同檔案。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, fields
from pathlib import Path
from statistics import mean
from typing import Sequence

from dizi_score.evaluation import ONSET_TOLERANCE_SECONDS, PITCH_TOLERANCE_CENTS, Scores

_METRICS = tuple(f.name for f in fields(Scores))
_HEADER = ("track", "method", "reference", *_METRICS, "seconds")


@dataclass(frozen=True)
class TrackResult:
    """一段片段、一種方法、對一位標記者的參考譜評分的結果。"""

    track: int
    method: str  # 辨識方法，或「標記者 2」這類人類標記
    reference_annotator: str  # 參考譜出自哪位標記者
    scores: Scores
    seconds: float | None = None  # 辨識所花的時間；人類標記為 None


def write_report(results: Sequence[TrackResult], csv_path: Path, markdown_path: Path) -> None:
    rows = _rows(results)
    csv_path, markdown_path = Path(csv_path), Path(markdown_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(_HEADER)
        writer.writerows(rows)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(_markdown(rows), encoding="utf-8")


def _rows(results: Sequence[TrackResult]) -> list[tuple]:
    groups: dict[tuple[str, str], list[TrackResult]] = {}
    for result in results:
        groups.setdefault((result.method, result.reference_annotator), []).append(result)

    rows = []
    for (method, reference), group in sorted(groups.items()):
        group = sorted(group, key=lambda r: r.track)
        for r in group:
            values = [getattr(r.scores, m) for m in _METRICS]
            rows.append((r.track, method, reference, *_rounded(values), _rounded_seconds(r.seconds)))
        averages = [mean(getattr(r.scores, m) for r in group) for m in _METRICS]
        seconds = [r.seconds for r in group if r.seconds is not None]
        mean_seconds = mean(seconds) if seconds and len(seconds) == len(group) else None
        rows.append(("mean", method, reference, *_rounded(averages), _rounded_seconds(mean_seconds)))
    return rows


def _rounded(values: Sequence[float]) -> list[float]:
    return [round(v, 4) for v in values]


def _rounded_seconds(seconds: float | None) -> float | str:
    return "" if seconds is None else round(seconds, 2)


def _markdown(rows: list[tuple]) -> str:
    def table(selected: list[tuple]) -> list[str]:
        lines = ["| " + " | ".join(_HEADER) + " |", "|" + "---|" * len(_HEADER)]
        lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in selected]
        return lines

    summary = [row for row in rows if row[0] == "mean"]
    tracks = [row for row in rows if row[0] != "mean"]
    lines = [
        "# 評分報告",
        "",
        f"第 1 層 sequence_similarity：只比對音高序列（±{PITCH_TOLERANCE_CENTS:g} cents），不看時間。",
        "第 2 層 precision / recall / f_measure：mir_eval note F-measure，"
        f"onset ±{ONSET_TOLERANCE_SECONDS * 1000:g} ms、音高 ±{PITCH_TOLERANCE_CENTS:g} cents、不計 offset。",
        "reference：參考譜出自哪位標記者。seconds：每段辨識所花的秒數（不含模型載入）。",
        "",
        "## 平均",
        "",
        *table(summary),
        "",
        "## 各片段",
        "",
        *table(tracks),
        "",
    ]
    return "\n".join(lines)
