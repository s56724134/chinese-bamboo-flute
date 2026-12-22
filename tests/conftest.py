import numpy as np
import pytest
from scipy.io import wavfile

from dizi_score.note_events import midi_to_hz

SAMPLE_RATE = 22050


@pytest.fixture
def synthetic_melody(tmp_path):
    """合成 C4、E4、G4 三個帶泛音的音（各 0.5 秒，間隔 0.1 秒），回傳 (音檔, 預期的 (起始秒數, 音高))。"""
    tones = [(0.1, 60), (0.7, 64), (1.3, 67)]
    total = np.zeros(int(SAMPLE_RATE * 2.0))
    for onset, pitch in tones:
        frequency = midi_to_hz(pitch)
        t = np.arange(int(SAMPLE_RATE * 0.5)) / SAMPLE_RATE
        tone = sum(np.sin(2 * np.pi * frequency * k * t) / k for k in (1, 2, 3))
        envelope = np.minimum(1, np.minimum(t, t[::-1]) / 0.02)  # 20 ms 淡入淡出
        start = int(onset * SAMPLE_RATE)
        total[start : start + len(t)] += 0.3 * tone * envelope
    path = tmp_path / "melody.wav"
    wavfile.write(path, SAMPLE_RATE, (total * 32767).astype(np.int16))
    return path, tones
