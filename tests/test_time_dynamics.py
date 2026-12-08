import numpy as np
import pytest

from attacks.time_dynamics import (
    PITCH_FINE,
    PITCH_SEMITONES,
    crop,
    gain,
    pitch_fine_attacks,
    pitch_label,
    speed,
    time_dynamics_attacks,
)
from scripts.common import SR


@pytest.fixture
def sine():
    t = np.arange(SR) / SR  # 1 second
    return (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)


def test_speed_identity(sine):
    assert np.allclose(speed(sine, 1.0), sine)


def test_speed_changes_length_as_expected(sine):
    n = len(sine)
    assert abs(len(speed(sine, 0.9)) - n / 0.9) < 3  # slower -> longer
    assert abs(len(speed(sine, 1.1)) - n / 1.1) < 3  # faster -> shorter
    assert speed(sine, 0.9).dtype == np.float32


def test_gain_clips_to_unit_range(sine):
    loud = np.full(100, 0.9, dtype=np.float32)
    assert gain(loud, 6).max() == 1.0
    assert gain(-loud, 6).min() == -1.0
    assert gain(sine, 6).dtype == np.float32


def test_gain_minus_6db_halves_amplitude(sine):
    assert gain(sine, -6).max() == pytest.approx(sine.max() * 10 ** (-6 / 20), rel=1e-4)


def test_crop_keeps_first_part(sine):
    y = crop(sine, 0.5)
    assert len(y) == len(sine) // 2
    assert np.array_equal(y, sine[: len(y)])


def test_pitch_labels_are_stable():
    assert pitch_label(-2) == "-2st"
    assert pitch_label(1) == "+1st"
    assert pitch_label(0.25) == "+0.25st"
    assert pitch_label(-0.1) == "-0.1st"


def test_attack_list_has_unique_keys_and_fine_does_not_repeat_coarse():
    keys = [(a, p) for a, p, _ in time_dynamics_attacks() + pitch_fine_attacks()]
    assert len(keys) == len(set(keys))
    assert not set(PITCH_FINE) & set(PITCH_SEMITONES)


def test_attacks_return_float32(sine):
    # speed, gain and crop only: the others need librosa and are slower
    for attack, params, fn in time_dynamics_attacks():
        if attack in ("speed", "gain", "crop"):
            assert fn(sine).dtype == np.float32, (attack, params)


def test_pitch_zero_and_time_stretch_one_keep_signal_close(sine):
    pytest.importorskip("librosa")
    from attacks.time_dynamics import pitch_shift, time_stretch

    for y in (pitch_shift(sine, 0.0), time_stretch(sine, 1.0)):
        n = min(len(y), len(sine))
        assert abs(len(y) - len(sine)) <= 2048
        assert np.corrcoef(y[:n], sine[:n])[0, 1] > 0.95


def test_pitch_shift_keeps_length_and_time_stretch_changes_it(sine):
    pytest.importorskip("librosa")
    from attacks.time_dynamics import pitch_shift, time_stretch

    assert len(pitch_shift(sine, 0.5)) == len(sine)
    assert abs(len(time_stretch(sine, 1.1)) - len(sine) / 1.1) < 2048
