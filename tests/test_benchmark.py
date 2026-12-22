import subprocess
import sys

from dizi_score import vocadito


def test_human_ceiling_command_writes_report(tmp_path):
    # 兩位標記者完全一致的假資料：人類上限應為滿分
    root = tmp_path / "vocadito"
    for track in vocadito.EVALUATION_TRACKS:
        for annotator in (1, 2):
            path = vocadito.annotation_path(track, annotator, root)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("0.5,440.0,0.25\n1.0,220.0,0.5\n")

    subprocess.run(
        [sys.executable, "-m", "dizi_score.benchmark", "human-ceiling", "--root", str(root)],
        cwd=tmp_path,
        check=True,
    )

    summary = [line for line in (tmp_path / "output/reports/human-ceiling.md").read_text().splitlines()
               if line.startswith("| mean")]
    assert summary == ["| mean | 標記者 2 | 標記者 1 | 1.0 | 1.0 | 1.0 | 1.0 |  |"]
