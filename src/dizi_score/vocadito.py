"""vocadito：公開清唱資料集（CC BY 4.0），作為評分用的參考譜。

https://zenodo.org/records/5578807
40 段無伴奏清唱，每段有兩位標記者的音符標記。資料不進版控，以下載函式取得：

    python -m dizi_score.vocadito            # 下載並解壓到 data/eval/vocadito/

標記檔格式（Annotations/README.txt）：每列「開始秒數, 音高 Hz, 長度秒數」，沒有標題列。
"""

from __future__ import annotations

import csv
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

from dizi_score.note_events import NoteEvent, hz_to_midi

URL = "https://zenodo.org/api/records/5578807/files/vocadito.zip/content"
MD5 = "dea40fd18f14d899643c4ba221b33a46"
DEFAULT_ROOT = Path("data/eval/vocadito")

TRACKS = tuple(range(1, 41))

# 調參用片段：依歌手分組，避免同一位歌手同時出現在調參與評分兩組。
# 規則：歌手編號排序後每 5 位取 1 位（S1、S6、S11、S16、S21、S26），取其全部片段。
# 兩段中文（Mandarin，35、36，歌手 S28）都在評分組。
TUNING_TRACKS = (1, 3, 7, 8, 9, 14, 16, 21, 26, 28, 33)
EVALUATION_TRACKS = tuple(t for t in TRACKS if t not in TUNING_TRACKS)


def download(root: Path = DEFAULT_ROOT) -> Path:
    """下載 vocadito 並驗證 MD5，解壓到 root。已下載過就直接使用現有的壓縮檔。"""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    archive = root / "vocadito.zip"
    if not archive.is_file() or _md5(archive) != MD5:
        partial = archive.with_suffix(".zip.part")
        urllib.request.urlretrieve(URL, partial)
        if _md5(partial) != MD5:
            partial.unlink()
            raise RuntimeError("vocadito.zip 的 MD5 不符，下載內容可能損壞或已被更換")
        partial.replace(archive)
    _safe_extract(archive, root)
    return root


def audio_path(track: int, root: Path = DEFAULT_ROOT) -> Path:
    """某段片段的清唱音檔。"""
    return Path(root) / "Audio" / f"vocadito_{track}.wav"


def annotation_path(track: int, annotator: int, root: Path = DEFAULT_ROOT) -> Path:
    """某段片段、某位標記者（1 或 2）的音符標記檔。"""
    return Path(root) / "Annotations" / "Notes" / f"vocadito_{track}_notesA{annotator}.csv"


def annotator_name(annotator: int) -> str:
    return f"標記者 {annotator}"


def load_note_events(path: Path) -> list[NoteEvent]:
    """讀取一份 vocadito 音符標記，轉成音符事件（音高轉為 MIDI 音高編號）。

    人工標記偶有前後音重疊（例如片段 5、9、20、21、30、37），照原樣保留。
    """
    with Path(path).open(newline="") as f:
        return [
            NoteEvent(float(onset), float(onset) + float(duration), hz_to_midi(float(hz)))
            for onset, hz, duration in csv.reader(f)
        ]


def _md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_extract(archive: Path, root: Path) -> None:
    """解壓前檢查每個路徑都落在 root 之內，避免壓縮檔寫到資料夾外。

    略過 macOS 產生的 __MACOSX/ 資料夾。
    """
    root = root.resolve()
    with zipfile.ZipFile(archive) as zf:
        names = [n for n in zf.namelist() if not n.startswith("__MACOSX/")]
        for name in names:
            target = (root / name).resolve()
            if root != target and root not in target.parents:
                raise RuntimeError(f"壓縮檔內含不安全的路徑：{name}")
        zf.extractall(root, members=names)


if __name__ == "__main__":
    print(download(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT))
