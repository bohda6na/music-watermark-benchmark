import numpy as np
from scipy.stats import binom

from attacks.time_dynamics import crop, gain, pitch_shift, speed, time_stretch
from scripts.common import MESSAGE, bit_accuracy, bits_from_str, is_detected, snr_db

SR = 44100
T = np.arange(SR) / SR
TONE = (0.5 * np.sin(2 * np.pi * 440 * T)).astype(np.float32)


def test_threshold_boundary():
    assert is_detected(14 / 16)
    assert is_detected(1.0)
    assert not is_detected(13 / 16)


def test_snr_identical_is_inf():
    assert snr_db(TONE, TONE) == float("inf")


def test_snr_known_value():
    x = np.ones(1000, dtype=np.float32)
    assert abs(snr_db(x, x + 0.1) - 20.0) < 1e-3


def test_message_bits():
    m = bits_from_str(MESSAGE)
    assert len(m) == 16
    assert bit_accuracy(m, m) == 1.0


def test_false_positive_probability():
    assert abs(binom.sf(13, 16, 0.5) - 137 / 65536) < 1e-9


def test_speed_length_and_identity():
    assert abs(len(speed(TONE, 0.9)) - SR / 0.9) < 5
    assert abs(len(speed(TONE, 1.1)) - SR / 1.1) < 5
    assert len(speed(TONE, 1.0)) == SR


def test_time_stretch_length():
    assert abs(len(time_stretch(TONE, 1.1)) - SR / 1.1) < 2048


def test_pitch_shift_keeps_length():
    assert len(pitch_shift(TONE, 2)) == SR
    assert len(pitch_shift(TONE, 0)) == SR


def test_gain_clips_and_scales():
    x = np.full(100, 0.9, dtype=np.float32)
    assert gain(x, 6).max() <= 1.0
    assert abs(gain(x, -6)[0] - 0.9 * 10 ** (-6 / 20)) < 1e-6


def test_crop_half():
    assert len(crop(np.zeros(1000, dtype=np.float32), 0.5)) == 500
