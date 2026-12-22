"""開發容器的冒煙測試：確認系統工具與 Python 版本符合預期。"""

import shutil
import subprocess
import sys

import pytest

import dizi_score


def test_package_imports():
    assert dizi_score.__doc__


def test_python_is_3_11():
    assert sys.version_info[:2] == (3, 11)


@pytest.mark.parametrize("tool", ["ffmpeg", "lilypond"])
def test_system_tool_available(tool):
    assert shutil.which(tool), f"{tool} 不在 PATH 上；請在開發容器內執行測試"


@pytest.mark.skipif(shutil.which("nvidia-smi") is None, reason="沒有 NVIDIA GPU")
def test_gpu_visible():
    result = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True)
    assert result.returncode == 0 and "GPU" in result.stdout
