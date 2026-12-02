"""Interactive demo: Upload -> Embed -> Attack -> Detect -> Results.

    pip install -r requirements-demo.txt
    python -m demo.app          # from the repo root, then open http://127.0.0.1:7860

Uses the same method wrappers (`scripts.run_benchmark.load_method`) and the same attack
list (`attacks.all_attacks`) as the benchmark, so the demo shows exactly what was measured.
Each method needs its own packages (AudioSeal: requirements-audioseal.txt, audiowmark: the
external program, WavMark: its package); a method that is not installed shows an error.
"""

from __future__ import annotations

from functools import lru_cache

import gradio as gr
import numpy as np

from attacks import all_attacks
from scripts.common import MESSAGE, SR, bit_accuracy, is_detected, load_audio, snr_db
from scripts.run_benchmark import METHODS, load_method

MAX_SECONDS = 30  # FMA clips are 30 s; longer uploads are cut so embedding stays fast
ATTACKS = {(a if p == "-" else f"{a} {p}"): fn for a, p, fn in all_attacks()}

BURGUNDY = gr.themes.Color(
    c50="#fbf3f3", c100="#f5e1e1", c200="#ebc2c2", c300="#db9595", c400="#c35f5f",
    c500="#a33636", c600="#8b1d1d", c700="#741818", c800="#5e1515", c900="#4a1212",
    c950="#2c0909",
)  # fmt: skip
THEME = gr.themes.Default(primary_hue=BURGUNDY, neutral_hue="gray").set(
    body_background_fill="white",
    button_primary_background_fill="*primary_600",
    button_primary_background_fill_hover="*primary_700",
    button_primary_text_color="white",
)
CSS = "h1, h2 { color: #8b1d1d !important; }"
# always open in light mode, so the page stays white even if the OS uses a dark theme
FORCE_LIGHT = """() => { const u = new URL(location.href);
  if (u.searchParams.get('__theme') !== 'light') {
    u.searchParams.set('__theme', 'light'); location.replace(u.href); } }"""


@lru_cache(maxsize=None)
def get_method(name: str):
    """Load each model once per session."""
    return load_method(name)


def parse_message(s: str) -> np.ndarray:
    s = s.strip()
    if len(s) != 16 or set(s) - {"0", "1"}:
        raise gr.Error("The message must be exactly 16 characters, each 0 or 1.")
    return np.array([int(c) for c in s], dtype=np.int64)


def play(x: np.ndarray) -> tuple[int, np.ndarray]:
    return SR, np.clip(x, -1.0, 1.0)


def on_upload(path: str | None):
    # a new track clears the old watermarked/attacked signal, so Detect cannot check the previous one
    if path is None:
        return None, None, None, ""
    x = load_audio(path)[: MAX_SECONDS * SR]
    return x, None, None, f"Loaded {len(x) / SR:.1f} s, mono {SR} Hz."


def on_embed(method: str, message: str, x: np.ndarray | None):
    if x is None:
        raise gr.Error("Upload a track first.")
    y = get_method(method).embed(x, parse_message(message))
    info = f"**{method}**: SNR original vs watermarked = **{snr_db(x, y):.1f} dB**"
    # the attacked signal starts as the watermarked one, so Detect works without an attack
    return y, y, play(y), info, "none"


def on_attack(name: str, y: np.ndarray | None):
    if y is None:
        raise gr.Error("Embed a watermark first.")
    z = ATTACKS[name](y)
    return z, play(z)


def on_detect(method: str, message: str, z: np.ndarray | None):
    if z is None:
        raise gr.Error("Embed a watermark first.")
    prob, bits = get_method(method).detect(z)
    lines = [f"**{method}**"]
    if prob is not None:
        lines.append(f"- detector probability: **{prob:.2f}** (watermark found if > 0.5)")
    if bits is None:
        lines.append("- no message found")
    else:
        acc = bit_accuracy(bits, parse_message(message))
        lines += [
            f"- decoded bits: `{''.join(map(str, bits))}`",
            f"- correct bits: **{round(acc * 16)} / 16**",
            f"- message read (at least 14/16): **{'yes' if is_detected(acc) else 'no'}**",
        ]
    return "\n".join(lines)


with gr.Blocks(title="Music Watermark Benchmark") as demo:
    gr.Markdown("# Music Watermark Benchmark: demo")
    x_state, y_state, z_state = gr.State(), gr.State(), gr.State()  # original, watermarked, attacked

    with gr.Row():
        method = gr.Dropdown(list(METHODS), value="audioseal", label="Method")
        message = gr.Textbox(MESSAGE, label="16-bit message", max_lines=1)

    with gr.Tab("1. Upload"):
        upload = gr.Audio(type="filepath", label=f"Track (first {MAX_SECONDS} s are used)")
        upload_info = gr.Markdown()

    with gr.Tab("2. Embed"):
        embed_btn = gr.Button("Embed watermark", variant="primary")
        embed_info = gr.Markdown()
        wm_audio = gr.Audio(label="Watermarked", interactive=False)

    with gr.Tab("3. Attack"):
        attack = gr.Dropdown(list(ATTACKS), value="none", label="Attack")
        attack_btn = gr.Button("Apply attack", variant="primary")
        attacked_audio = gr.Audio(label="Attacked", interactive=False)

    with gr.Tab("4. Detect"):
        detect_btn = gr.Button("Detect", variant="primary")
        detect_info = gr.Markdown()

    with gr.Tab("5. Results"):
        gr.Markdown("Benchmark results (method x attack x genre) will be shown here.")

    upload.change(on_upload, upload, [x_state, y_state, z_state, upload_info])
    embed_btn.click(
        on_embed, [method, message, x_state], [y_state, z_state, wm_audio, embed_info, attack]
    )
    attack_btn.click(on_attack, [attack, y_state], [z_state, attacked_audio])
    detect_btn.click(on_detect, [method, message, z_state], detect_info)


if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS, js=FORCE_LIGHT, show_error=True)
