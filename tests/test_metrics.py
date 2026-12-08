import numpy as np
import pytest

from scripts.common import bit_accuracy, bits_from_str, is_detected, snr_db
from scripts.compare_methods import wilson


def test_snr_identical_signals_is_inf():
    x = np.random.default_rng(0).normal(size=1000).astype(np.float32)
    assert snr_db(x, x) == float("inf")


def test_snr_known_value():
    # y = 1.1 x  ->  noise = 0.1 x  ->  noise power is 1% of signal power -> 20 dB
    x = np.random.default_rng(0).normal(size=10_000)
    assert snr_db(x, 1.1 * x) == pytest.approx(20.0, abs=1e-6)


def test_snr_uses_shorter_length():
    x = np.ones(100)
    assert snr_db(x, np.ones(80) * 1.1) == pytest.approx(20.0, abs=1e-6)


def test_bits_from_str():
    assert bits_from_str("1010").tolist() == [1, 0, 1, 0]
    with pytest.raises(AssertionError):
        bits_from_str("10a1")


def test_bit_accuracy():
    msg = bits_from_str("1010101010101010")
    assert bit_accuracy(msg, msg) == 1.0
    assert bit_accuracy(1 - msg, msg) == 0.0
    flipped = msg.copy()
    flipped[:4] = 1 - flipped[:4]
    assert bit_accuracy(flipped, msg) == 0.75


def test_is_detected_threshold_is_14_of_16():
    assert is_detected(14 / 16)
    assert is_detected(1.0)
    assert not is_detected(13 / 16)
    assert not is_detected(0.5)


def test_wilson_edges_match_documented_values():
    lo, hi = wilson(10, 10)
    assert lo == pytest.approx(0.7225, abs=1e-3) and hi == 1.0
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-3)


def test_wilson_contains_the_share_and_is_ordered():
    lo, hi = wilson(7, 10)
    assert 0 <= lo < 0.7 < hi <= 1
    assert all(np.isnan(v) for v in wilson(0, 0))
