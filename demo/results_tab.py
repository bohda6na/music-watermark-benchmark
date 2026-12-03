"""Results tab of the demo: benchmark tables / heatmap and the history of your own detections.

    with gr.Tab("5. Results"):
        history_table = results_tab.build()
    ...
    detect_btn.click(on_detect, [...], [detect_info, history_state, history_table])
"""

from __future__ import annotations

import gradio as gr
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from demo import benchmark_data as bd  # noqa: E402
from methods.registry import METHODS  # noqa: E402

HISTORY_COLUMNS = ["method", "attack", "SNR dB", "correct bits", "message read", "detector p"]


def history_df(history: list[dict] | None) -> pd.DataFrame:
    return pd.DataFrame(history or [], columns=HISTORY_COLUMNS)


def genre_table_view(method: str) -> pd.DataFrame:
    t = bd.genre_table(method)
    return t.reset_index(names="attack") if not t.empty else t


def genre_heatmap(method: str):
    t = bd.genre_table(method)
    fig, ax = plt.subplots(figsize=(7, max(4.0, 0.28 * max(len(t), 1) + 1.5)))
    if t.empty:
        ax.text(0.5, 0.5, "results/summary/by_genre.csv not found", ha="center")
        ax.axis("off")
        return fig
    im = ax.imshow(t.to_numpy(dtype=float), vmin=0, vmax=1, cmap="YlOrRd_r", aspect="auto")
    ax.set_xticks(range(len(t.columns)), t.columns, rotation=40, ha="right", fontsize=8)
    ax.set_yticks(range(len(t)), t.index, fontsize=7)
    ax.set_title(f"{bd.base_method(method)}: message read by genre (10 tracks per genre)")
    fig.colorbar(im, ax=ax, label="share of tracks")
    fig.tight_layout()
    return fig


def comparison_view() -> pd.DataFrame:
    t = bd.comparison_table()
    return t.reset_index(names="attack") if not t.empty else t


def build() -> gr.Dataframe:
    """Create the content of the Results tab. Returns the history table (filled by Detect)."""
    gr.Markdown(
        "### Your detections\nEvery click on **Detect** adds a row. "
        "'Message read' means at least 14 of 16 bits are correct."
    )
    history_table = gr.Dataframe(history_df(None), interactive=False, label="This session")

    gr.Markdown(
        "### Benchmark: method x attack x genre\n"
        "Share of the benchmark tracks where the message was read "
        "(10 tracks per genre, 80 in total, so one track moves a value by 0.1)."
    )
    method = gr.Dropdown(list(METHODS), value="audiowmark", label="Method")
    genre_df = gr.Dataframe(genre_table_view("audiowmark"), interactive=False, max_height=420)
    heat = gr.Plot(genre_heatmap("audiowmark"))
    method.change(genre_table_view, method, genre_df)
    method.change(genre_heatmap, method, heat)

    gr.Markdown("### Methods side by side (all genres, 95% interval)")
    gr.Dataframe(comparison_view(), interactive=False, max_height=420)
    return history_table


__all__ = ["build", "history_df", "HISTORY_COLUMNS"]
