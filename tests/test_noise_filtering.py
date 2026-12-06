"""Fast regression tests for the project's registered noise/filtering attacks.

Run from repository root:
    python -m pytest tests/test_noise_filtering.py -v

Validates attacks, not WavMark watermark recovery.
"""

import numpy as np
import pytest

from attacks.noise_filtering import gaussian_noise, noise_filtering_attacks
from scripts.common import SR, snr_db


def _tone(frequency_hz: float, seconds: float = 0.5) -> np.ndarray:
    t = np.arange(round(SR * seconds), dtype=np.float64) / SR
    return (0.25 * np.sin(2 * np.pi * frequency_hz * t)).astype(np.float32)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)))


def _attack(name: str, params: str):
    matches = [fn for attack, label, fn in noise_filtering_attacks()
               if attack == name and label == params]
    assert len(matches) == 1, f"Missing or duplicate attack: {name} {params}"
    return matches[0]


@pytest.mark.parametrize('target_db', [10, 20, 30])
def test_gaussian_noise_reaches_target_snr(target_db):
    x = _tone(440)
    y = gaussian_noise(x, target_db, seed=2026)
    assert y.shape == x.shape
    assert y.dtype == np.float32
    assert np.all(np.isfinite(y))
    assert abs(snr_db(x, y) - target_db) < 0.25


def test_gaussian_noise_is_reproducible_and_does_not_mutate_input():
    x = _tone(440)
    original = x.copy()
    a = gaussian_noise(x, 20, seed=42)
    b = gaussian_noise(x, 20, seed=42)
    np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(x, original)


def test_gaussian_noise_silence_stays_silent():
    x = np.zeros(4096, dtype=np.float32)
    y = gaussian_noise(x, 20, seed=42)
    np.testing.assert_array_equal(y, x)


@pytest.mark.parametrize('name,params', [
    ('lowpass', 'cutoff=3000'),
    ('highpass', 'cutoff=300'),
])
def test_filter_keeps_length_and_finite_samples(name, params):
    x = _tone(440)
    original = x.copy()
    y = _attack(name, params)(x)
    assert y.shape == x.shape
    assert y.dtype == np.float32
    assert np.all(np.isfinite(y))
    np.testing.assert_array_equal(x, original)


def test_lowpass_keeps_low_frequencies_and_reduces_high_frequencies():
    filt = _attack('lowpass', 'cutoff=3000')
    low = _tone(440)
    high = _tone(10_000)
    assert _rms(filt(low)) / _rms(low) > 0.80
    assert _rms(filt(high)) / _rms(high) < 0.20


def test_highpass_reduces_low_frequencies_and_keeps_high_frequencies():
    filt = _attack('highpass', 'cutoff=300')
    low = _tone(30)
    high = _tone(5000)
    assert _rms(filt(low)) / _rms(low) < 0.20
    assert _rms(filt(high)) / _rms(high) > 0.80


def test_noise_filter_registry_has_expected_shared_cases():
    attacks = noise_filtering_attacks()
    actual = {(name, params) for name, params, _ in attacks}
    expected = {
        ('gaussian_noise', 'snr_db=30'),
        ('gaussian_noise', 'snr_db=20'),
        ('gaussian_noise', 'snr_db=10'),
        ('lowpass', 'cutoff=3000'),
        ('highpass', 'cutoff=300'),
        ('reverberation', 'decay=0.4,delay_ms=50,repeats=5'),
    }
    assert actual == expected
    assert len(actual) == len(attacks)


def test_all_shared_noise_filter_attacks_on_short_audio():
    x = _tone(440, seconds=0.25)
    for name, label, fn in noise_filtering_attacks():
        y = fn(x)
        assert y.shape == x.shape, (name, label)
        assert y.dtype == np.float32, (name, label)
        assert np.all(np.isfinite(y)), (name, label)


def test_reverberation_keeps_length_and_does_not_mutate_input():
    x = _tone(440)
    original = x.copy()
    y = _attack('reverberation', 'decay=0.4,delay_ms=50,repeats=5')(x)
    assert y.shape == x.shape
    assert y.dtype == np.float32
    assert np.all(np.isfinite(y))
    np.testing.assert_array_equal(x, original)


def test_lower_noise_snr_produces_larger_distortion():
    x = _tone(440)
    noisy_10 = gaussian_noise(x, 10, seed=2026)
    noisy_30 = gaussian_noise(x, 30, seed=2026)
    assert _rms(noisy_10 - x) > _rms(noisy_30 - x)
