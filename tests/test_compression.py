"""Tests for the MP3/AAC compression attacks (ffmpeg, or the imageio-ffmpeg fallback).

    python -m pytest tests/test_compression.py -v

EnCodec is not run here (needs torch + the encodec package); only its labels are checked.
"""

import numpy as np
import pytest

from attacks.compression import aac, compression_attacks, mp3
from scripts.common import SR, snr_db


def _tones(seconds: float = 1.0, *freqs: float) -> np.ndarray:
    t = np.arange(round(SR * seconds)) / SR
    return sum(0.2 * np.sin(2 * np.pi * f * t) for f in freqs).astype(np.float32)


def _band_energy(x: np.ndarray, lo: float, hi: float) -> float:
    spec = np.abs(np.fft.rfft(x)) ** 2
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    return float(spec[(freqs >= lo) & (freqs < hi)].sum())


@pytest.mark.parametrize("codec", [mp3, aac])
@pytest.mark.parametrize("kbps", [128, 64])
def test_roundtrip_keeps_length_dtype_and_alignment(codec, kbps):
    x = _tones(1.0, 440, 1500)
    y = codec(x, kbps)
    assert y.shape == x.shape
    assert y.dtype == np.float32
    assert np.all(np.isfinite(y))
    # a codec delay that is not removed would shift the tone and drop SNR to ~0 dB
    assert snr_db(x, y) > 10


def test_mp3_32kbps_removes_high_frequencies():
    x = _tones(1.0, 440, 17000)
    y = mp3(x, 32)
    assert _band_energy(y, 16000, 18000) < 0.01 * _band_energy(x, 16000, 18000)
    assert _band_energy(y, 400, 500) > 0.5 * _band_energy(x, 400, 500)


def test_does_not_mutate_input():
    x = _tones(0.5, 440)
    before = x.copy()
    mp3(x, 64)
    np.testing.assert_array_equal(x, before)


def test_attack_list_labels():
    labels = [(a, p) for a, p, _ in compression_attacks()]
    assert labels == [
        ("mp3", "128kbps"), ("mp3", "64kbps"), ("mp3", "32kbps"),
        ("aac", "128kbps"), ("aac", "64kbps"), ("aac", "32kbps"),
    ]
    neural = [p for a, p, _ in compression_attacks(include_neural=True) if a == "encodec"]
    assert neural == ["24kbps", "12kbps", "6kbps", "3kbps", "1.5kbps"]
