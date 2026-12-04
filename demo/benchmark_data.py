"""Benchmark numbers for the demo: reads results/summary/*.csv (made by scripts.compare_methods).

No audio and no model is needed here, so it is easy to test. All shares are "message read":
at least 14 of 16 bits correct, over the benchmark tracks (80 tracks, 10 per genre).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

SUMMARY_DIR = Path(__file__).resolve().parents[1] / "results" / "summary"


def base_method(label: str) -> str:
    """'audiowmark@s15' -> 'audiowmark', 'audiowmark+detect-speed' -> 'audiowmark'."""
    return label.split("@")[0].split("+")[0]


@lru_cache(maxsize=None)
def _read(name: str) -> pd.DataFrame:
    path = SUMMARY_DIR / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype={"params": str}, keep_default_na=False)


def by_attack() -> pd.DataFrame:
    return _read("by_attack.csv")


def by_genre() -> pd.DataFrame:
    return _read("by_genre.csv")


def lookup(method: str, attack: str, params: str):
    """One row of by_attack.csv for (method, attack, params), or None if it was not measured."""
    d = by_attack()
    if d.empty:
        return None
    r = d[(d.method == base_method(method)) & (d.attack == attack) & (d.params == params)]
    return None if r.empty else r.iloc[0]


def hint_markdown(method: str, attack: str, params: str, custom_settings: bool = False) -> str:
    """One sentence: what the benchmark measured for this method and attack."""
    r = lookup(method, attack, params)
    name = attack if params == "-" else f"{attack} {params}"
    if r is None:
        return f"_The benchmark has no numbers for **{base_method(method)}** under **{name}**._"
    text = (
        f"On the {int(r.n)} benchmark tracks, **{base_method(method)}** read the message in "
        f"**{r.message_read:.2f}** of tracks [95% interval {r.ci_low:.2f}-{r.ci_high:.2f}] "
        f"under **{name}**."
    )
    if custom_settings:
        text += " (Benchmark numbers are for the default settings, not for yours.)"
    return text


def genre_table(method: str) -> pd.DataFrame:
    """Rows = attack + params, columns = genres and 'all' (message read, share of tracks)."""
    g, a = by_genre(), by_attack()
    if g.empty or a.empty:
        return pd.DataFrame()
    m = base_method(method)
    g = g[(g.method == m) & (g.attack != "unwatermarked")]
    t = g.pivot_table(index=["attack", "params"], columns="genre", values="message_read", sort=False)
    t = t.reindex(columns=sorted(t.columns))
    allg = a[(a.method == m) & (a.attack != "unwatermarked")].set_index(["attack", "params"])
    t["all"] = allg["message_read"].reindex(t.index)
    t.index = [x if p == "-" else f"{x} {p}" for x, p in t.index]
    return t.round(2)


def comparison_table() -> pd.DataFrame:
    """Rows = attack + params, columns = methods, cells '0.64 [0.53-0.73]'."""
    a = by_attack()
    if a.empty:
        return pd.DataFrame()
    a = a[a.attack != "unwatermarked"]
    a = a.assign(
        cell=[
            f"{m:.2f} [{lo:.2f}-{hi:.2f}]"
            for m, lo, hi in zip(a.message_read, a.ci_low, a.ci_high)
        ]
    )
    t = a.pivot_table(index=["attack", "params"], columns="method", values="cell", aggfunc="first", sort=False)
    t.index = [x if p == "-" else f"{x} {p}" for x, p in t.index]
    return t.fillna("-")
