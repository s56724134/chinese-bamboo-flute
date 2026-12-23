"""在 vocadito 上執行評分並產出報告。

    python -m dizi_score.benchmark human-ceiling   # 標記者 2 對標記者 1：人類一致程度的上限
    python -m dizi_score.benchmark basic-pitch     # Basic Pitch 對兩位標記者
    python -m dizi_score.benchmark pyin            # pYIN（f0 曲線經切音）對兩位標記者
    python -m dizi_score.benchmark crepe           # CREPE（GPU，f0 曲線經切音）對兩位標記者
    python -m dizi_score.benchmark all             # 人類上限與所有辨識方法放在同一份報告

報告寫到 output/reports/；各方法的辨識結果另存到 output/transcriptions/<方法>/，供診斷。
只使用評分用片段（vocadito.EVALUATION_TRACKS）。
"""

from __future__ import annotations

import argparse
import time
from functools import partial
from pathlib import Path
from typing import Callable

from dizi_score import vocadito
from dizi_score.evaluation import evaluate
from dizi_score.note_events import write_note_events
from dizi_score.report import TrackResult, write_report
from dizi_score.transcription import Transcriber

REPORT_DIR = Path("output/reports")
TRANSCRIPTION_DIR = Path("output/transcriptions")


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


def run_transcriber(transcriber: Transcriber, root: Path = vocadito.DEFAULT_ROOT) -> list[TrackResult]:
    """每段辨識一次並計時，再分別以兩位標記者的參考譜評分。

    計時不含模型載入；正式計時前先用第一段暖機一次，避免第一段包含初始化時間。
    計時包含把原始輸出存到 output/transcriptions/（只是寫一個小 CSV，可忽略）。
    """
    output_dir = TRANSCRIPTION_DIR / _slug(transcriber.name)
    transcriber.transcribe(vocadito.audio_path(vocadito.EVALUATION_TRACKS[0], root))  # 暖機
    results = []
    for track in vocadito.EVALUATION_TRACKS:
        audio = vocadito.audio_path(track, root)
        started = time.perf_counter()
        estimate = transcriber.transcribe(audio, diagnostics_dir=output_dir)
        seconds = time.perf_counter() - started
        write_note_events(estimate, output_dir / f"{audio.stem}.csv")
        for annotator in (1, 2):
            reference = vocadito.load_note_events(vocadito.annotation_path(track, annotator, root))
            scores = evaluate(reference, estimate)
            results.append(
                TrackResult(track, transcriber.name, vocadito.annotator_name(annotator), scores, seconds)
            )
    return results


def _basic_pitch() -> Transcriber:
    from dizi_score.transcribers.basic_pitch import BasicPitchTranscriber  # 載入 TensorFlow，較慢

    return BasicPitchTranscriber()


def _pyin() -> Transcriber:
    from dizi_score.transcribers.pyin import PyinTranscriber

    return PyinTranscriber()


def _crepe() -> Transcriber:
    from dizi_score.transcribers.crepe import CrepeTranscriber  # 載入 PyTorch，使用 GPU

    return CrepeTranscriber()


# 報告名稱 → 建立辨識方法的函式（延後匯入，跑人類上限時不必載入模型）
TRANSCRIBERS: dict[str, Callable[[], Transcriber]] = {"basic-pitch": _basic_pitch, "pyin": _pyin, "crepe": _crepe}


def _run_named(name: str, root: Path) -> list[TrackResult]:
    return run_transcriber(TRANSCRIBERS[name](), root)


def _human_ceiling_and_all_transcribers(root: Path) -> list[TrackResult]:
    results = human_ceiling(root)
    for name in TRANSCRIBERS:
        results += _run_named(name, root)
    return results


TARGETS: dict[str, Callable[[Path], list[TrackResult]]] = {
    "human-ceiling": human_ceiling,
    **{name: partial(_run_named, name) for name in TRANSCRIBERS},
    "all": _human_ceiling_and_all_transcribers,
}


def _slug(name: str) -> str:
    return name.lower().replace(" ", "-")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", choices=sorted(TARGETS))
    parser.add_argument("--root", type=Path, default=vocadito.DEFAULT_ROOT, help="vocadito 資料夾")
    args = parser.parse_args()

    results = TARGETS[args.target](args.root)
    stem = REPORT_DIR / args.target
    write_report(results, stem.with_suffix(".csv"), stem.with_suffix(".md"))
    print(f"{stem.with_suffix('.md')}（{len(results)} 列）")


if __name__ == "__main__":
    main()
