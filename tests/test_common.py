"""Tests for the shared helpers in scripts/common.py.

    python -m pytest tests/test_common.py -v
"""

import numpy as np
import pytest
import soundfile as sf

from scripts import common as C


def test_message_is_the_shared_16_bit_a5c3():
    assert C.MESSAGE == "1010010111000011"
    assert int(C.MESSAGE, 2) == 0xA5C3
    np.testing.assert_array_equal(C.bits_from_str("101"), [1, 0, 1])
    with pytest.raises(AssertionError):
        C.bits_from_str("102")


@pytest.mark.parametrize("correct, detected", [(16, True), (14, True), (13, False), (0, False)])
def test_detection_threshold_14_of_16(correct, detected):
    msg = C.bits_from_str(C.MESSAGE)
    decoded = msg.copy()
    decoded[: 16 - correct] ^= 1
    acc = C.bit_accuracy(decoded, msg)
    assert acc == correct / 16
    assert C.is_detected(acc) is detected


def test_snr_db():
    x = np.ones(1000, dtype=np.float32)
    assert C.snr_db(x, x) == float("inf")
    assert C.snr_db(x, x * 1.1) == pytest.approx(20.0)  # noise = 0.1 of the signal
    # different lengths: compared on the common part
    assert C.snr_db(x, np.concatenate([x * 1.1, x])) == pytest.approx(20.0)


def test_fit_length_trims_and_pads():
    x = np.arange(5, dtype=np.float32)
    np.testing.assert_array_equal(C.fit_length(x, 3), [0, 1, 2])
    np.testing.assert_array_equal(C.fit_length(x, 7), [0, 1, 2, 3, 4, 0, 0])


def test_resample_and_mono():
    x = np.random.default_rng(0).standard_normal(C.SR).astype(np.float32)
    assert C.resample(x, C.SR, C.SR).dtype == np.float32
    assert len(C.resample(x, C.SR, 16000)) == 16000
    stereo = np.stack([np.ones(4), np.zeros(4)], axis=1)
    np.testing.assert_array_equal(C.to_mono(stereo), [0.5] * 4)


def test_write_wav_clips_and_load_audio_roundtrip(tmp_path):
    path = tmp_path / "a.wav"
    x = np.array([0.5, -2.0, 2.0, 0.0], dtype=np.float32)
    C.write_wav(path, x)
    np.testing.assert_allclose(C.load_audio(path), [0.5, -1.0, 1.0, 0.0])

    # stereo 16 kHz file -> mono at 44.1 kHz
    sf.write(tmp_path / "s.wav", np.zeros((16000, 2), dtype=np.float32), 16000)
    y = C.load_audio(tmp_path / "s.wav")
    assert y.ndim == 1 and len(y) == C.SR


def test_find_track(tmp_path):
    (tmp_path / "000002.wav").touch()
    assert C.find_track(2, tmp_path, None) == tmp_path / "000002.wav"
    (tmp_path / "140").mkdir()
    (tmp_path / "140" / "140001.mp3").touch()
    assert C.find_track(140001, None, tmp_path) == tmp_path / "140" / "140001.mp3"
    with pytest.raises(FileNotFoundError):
        C.find_track(5, tmp_path, tmp_path)


def test_append_rows_and_done_keys_resume(tmp_path):
    out = tmp_path / "sub" / "r.csv"
    assert C.done_keys(out) == set()
    row = dict.fromkeys(C.CSV_COLUMNS, "")
    C.append_rows(out, [{**row, "track_id": 2, "attack": "mp3", "params": "64kbps"}])
    C.append_rows(out, [{**row, "track_id": 5, "attack": "none", "params": "-"}])
    assert out.read_text().count("method,attack") == 1  # header written once
    assert C.done_keys(out) == {("2", "mp3", "64kbps"), ("5", "none", "-")}


def test_selection_is_80_tracks_10_per_genre():
    sel = C.read_selection()
    assert len(sel) == 80 and len({tid for tid, _ in sel}) == 80
    genres = [g for _, g in sel]
    assert all(genres.count(g) == 10 for g in set(genres)) and len(set(genres)) == 8
