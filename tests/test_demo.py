"""Tests for the demo: benchmark lookups (CSV only) and the Detect callback with a fake method."""

import numpy as np
import pytest

from demo import benchmark_data as bd

GENRES = {
    "Electronic", "Experimental", "Folk", "Hip-Hop", "Instrumental",
    "International", "Pop", "Rock",
}  # fmt: skip


def test_base_method_strips_suffixes():
    assert bd.base_method("audiowmark@s15") == "audiowmark"
    assert bd.base_method("audiowmark+detect-speed") == "audiowmark"
    assert bd.base_method("wavmark") == "wavmark"


def test_lookup_known_and_unknown():
    r = bd.lookup("audiowmark", "none", "-")
    assert r is not None and r.message_read == pytest.approx(1.0)
    assert bd.lookup("audiowmark", "no_such_attack", "-") is None
    assert "no numbers" in bd.hint_markdown("audiowmark", "no_such_attack", "-")


def test_genre_table_has_all_genres_and_total():
    t = bd.genre_table("audiowmark")
    assert GENRES <= set(t.columns) and "all" in t.columns
    assert t.to_numpy(dtype=float).max() <= 1.0


def test_comparison_table_has_three_methods():
    t = bd.comparison_table()
    assert {"audioseal", "audiowmark", "wavmark"} <= set(t.columns)


def test_on_detect_adds_history_row(monkeypatch):
    pytest.importorskip("gradio")
    from demo import app

    class Fake:
        label = "fake"

        def detect(self, y):
            return 0.9, np.array([int(c) for c in app.MESSAGE])

    monkeypatch.setattr(app, "get_method", lambda *a, **k: Fake())
    z = np.zeros(100, dtype=np.float32)
    text, hist, table = app.on_detect(
        "audiowmark", None, False, app.MESSAGE, z, "mp3 64kbps", 30.0, []
    )
    assert "16 / 16" in text and "benchmark tracks" in text
    assert hist[0]["message read"] == "yes" and len(table) == 1
