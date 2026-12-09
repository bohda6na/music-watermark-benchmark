"""Robustness vs embedding SNR for all three methods (one point per embedding strength).

Inputs (only the CSV files, no audio):
- audiowmark: results/audiowmark_strength.csv (strength 5 / 10 / 15 / 20, notebook 05);
- AudioSeal, WavMark: results/results_<method>.csv (default strength) and every
  results/<method>_strength_s<strength>.csv written by
      python -m scripts.run_benchmark --method audioseal --wav-dir data/wav --strength 0.5 \\
          --attacks none mp3 gaussian_noise lowpass \\
          --params - 32kbps snr_db=20 snr_db=10 cutoff=3000

Outputs: plots/final/robustness_vs_snr.png and results/summary/robustness_vs_snr.csv.

    python -m scripts.plot_robustness_vs_snr
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RESULTS = Path("results")
CONDITIONS = [
    ("none", "-", "no attack"),
    ("mp3", "32kbps", "MP3 32 kbps"),
    ("gaussian_noise", "snr_db=20", "noise 20 dB"),
    ("gaussian_noise", "snr_db=10", "noise 10 dB"),
    ("lowpass", "cutoff=3000", "low-pass 3 kHz"),
]
# categorical slots 1-3 of the dataviz reference palette, plus a marker per method
STYLE = {
    "audiowmark": ("#257de0", "o"),
    "audioseal": ("#f47230", "s"),
    "wavmark": ("#00b894", "^"),
}
DEFAULT_STRENGTH = {"audioseal": 1.0, "wavmark": 1.0}


def load(results: Path = RESULTS) -> pd.DataFrame:
    """Rows (method, strength, track_id, snr, attack, params, detected) of all methods."""
    aw = pd.read_csv(results / "audiowmark_strength.csv").rename(columns={"read": "detected"})
    frames = [aw.assign(method="audiowmark")]
    for method, default in DEFAULT_STRENGTH.items():
        for path in sorted(results.glob(f"*{method}*.csv")):
            m = re.fullmatch(rf"results_{method}\.csv|{method}_strength_s([\d.]+)\.csv", path.name)
            if m:
                df = pd.read_csv(path)
                strength = float(m.group(1)) if m.group(1) else default
                frames.append(df.assign(method=method, strength=strength))
    df = pd.concat(frames, ignore_index=True)
    wanted = {(a, p) for a, p, _ in CONDITIONS}
    keep = [(a, p) in wanted for a, p in zip(df.attack, df.params)]
    return df[keep][["method", "strength", "track_id", "snr", "attack", "params", "detected"]]


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (method, strength, condition): mean embedding SNR, detection rate, n."""
    snr = (
        df.drop_duplicates(["method", "strength", "track_id"])
        .groupby(["method", "strength"]).snr.mean().rename("mean_snr")
    )
    rate = df.groupby(["method", "strength", "attack", "params"]).detected.agg(
        rate="mean", n="size"
    )
    return rate.reset_index().join(snr, on=["method", "strength"]).round(3)


def plot(summary: pd.DataFrame, out: Path) -> None:
    fig, axes = plt.subplots(1, len(CONDITIONS), figsize=(15, 3.4), sharey=True)
    for ax, (attack, params, title) in zip(axes, CONDITIONS):
        sub = summary[(summary.attack == attack) & (summary.params == params)]
        for method, (color, marker) in STYLE.items():
            s = sub[sub.method == method].sort_values("mean_snr")
            if s.empty:
                continue
            ax.plot(s.mean_snr, s.rate, color=color, marker=marker, lw=2, ms=7, label=method)
        ax.set_title(title, fontsize=10)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(alpha=0.2)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_xlabel("mean embedding SNR, dB")
    axes[0].set_ylabel("message read (>= 14/16 bits)")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle(
        "Robustness vs embedding SNR (one point per strength; right = weaker change)",
        fontsize=11, y=1.04,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, bbox_inches="tight")


def main() -> None:
    summary = summarize(load())
    summary.to_csv(RESULTS / "summary" / "robustness_vs_snr.csv", index=False)
    plot(summary, Path("plots/final/robustness_vs_snr.png"))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
