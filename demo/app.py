"""Interactive demo: Upload -> Embed -> Attack -> Detect -> Results.

    pip install -r requirements-demo.txt
    python -m demo.app          # from the repo root, then open http://127.0.0.1:7860

Uses the same method wrappers and attack list as the benchmark. Each method needs its own
packages (AudioSeal: requirements-audioseal.txt, audiowmark: external executable,
WavMark: its package); a method that is not installed shows an error.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import torch

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
import gradio as gr
import numpy as np
from attacks import all_attacks
from demo import benchmark_data as bd
from demo import results_tab
from scripts.common import MESSAGE, SR, bit_accuracy, is_detected, load_audio, snr_db
from scripts.run_benchmark import METHODS, load_method

MAX_SECONDS = 30
ATTACK_LIST = all_attacks()
ATTACKS = {(a if p == "-" else f"{a} {p}"): fn for a, p, fn in ATTACK_LIST}
ATTACK_KEYS = {(a if p == "-" else f"{a} {p}"): (a, p) for a, p, _ in ATTACK_LIST}
MIN_SECONDS = 5
AUDIO_EXT = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}

BURGUNDY = gr.themes.Color(
    c50="#fbf3f3", c100="#f5e1e1", c200="#ebc2c2", c300="#db9595", c400="#c35f5f",
    c500="#a33636", c600="#8b1d1d", c700="#741818", c800="#5e1515", c900="#4a1212",
    c950="#2c0909",
)
THEME = gr.themes.Default(primary_hue=BURGUNDY, neutral_hue="gray").set(
    body_background_fill="white",
    button_primary_background_fill="*primary_600",
    button_primary_background_fill_hover="*primary_700",
    button_primary_text_color="white",
)
CSS = "h1, h2 { color: #8b1d1d !important; }"
FORCE_LIGHT = """() => { const u = new URL(location.href);
  if (u.searchParams.get('__theme') !== 'light') {
    u.searchParams.set('__theme', 'light'); location.replace(u.href); } }"""


@lru_cache(maxsize=None)
def _load(name: str, strength: float | None, detect_speed: bool):
    return load_method(name, strength=strength, detect_speed=detect_speed)


def _method_strength(name: str, strength):
    """Only audiowmark currently supports a user-selected strength."""
    if name != "audiowmark" or strength in (None, ""):
        return None
    return float(strength)


def get_method(name: str, strength=None, detect_speed: bool = False):
    """Load each method configuration once per session."""
    strength_for_method = _method_strength(name, strength)
    try:
        return _load(
            name,
            strength_for_method,
            bool(detect_speed) and name == "audiowmark",
        )
    except Exception as exc:
        raise gr.Error(f"Cannot load {name}: {exc}") from exc


def parse_message(s: str) -> np.ndarray:
    s = s.strip()
    if len(s) != 16 or set(s) - {"0", "1"}:
        raise gr.Error("The message must be exactly 16 characters, each 0 or 1.")
    return np.array([int(c) for c in s], dtype=np.int64)


def play(x: np.ndarray) -> tuple[int, np.ndarray]:
    return SR, np.clip(x, -1.0, 1.0)


def on_upload(path: str | None):
    empty = (None, None, None, "none", None)
    if path is None:
        return (*empty, "")
    if Path(path).suffix.lower() not in AUDIO_EXT:
        raise gr.Error(f"Unsupported file type. Use one of: {', '.join(sorted(AUDIO_EXT))}.")
    try:
        full = load_audio(path)
    except Exception as exc:
        raise gr.Error(f"Cannot read this audio file: {exc}") from exc
    x = full[: MAX_SECONDS * SR]
    info = f"Loaded {len(x) / SR:.1f} s, mono {SR} Hz."
    if len(full) > len(x):
        info += f" The track is {len(full) / SR:.0f} s long, only the first {MAX_SECONDS} s are used."
    if len(x) < MIN_SECONDS * SR:
        info += f" **Warning:** under {MIN_SECONDS} s, the message may not fit and detection can fail."
    return x, None, None, "none", None, info


def on_embed(method: str, strength, message: str, x: np.ndarray | None, wavmark_strength):
    if x is None:
        raise gr.Error("Upload a track first.")
    model = get_method(method, strength)
    # Use exactly the same residual scaling as scripts/run_wavmark_strength.py.
    y_default = model.embed(x, parse_message(message))
    if method == "wavmark":
        scale = float(wavmark_strength)
        if scale not in (0.5, 1.0, 1.5):
            raise gr.Error("WavMark strength must be 0.5, 1.0 or 1.5.")
        x64 = np.asarray(x, dtype=np.float64)
        residual = np.asarray(y_default, dtype=np.float64) - x64
        y = np.clip(x64 + scale * residual, -1.0, 1.0).astype(np.float32)
    else:
        y = y_default
    snr = snr_db(x, y)
    info = f"**{method}**: SNR original vs watermarked = **{snr:.1f} dB**"
    if method == "wavmark":
        info += f"\n\nWavMark residual strength scale: **{scale:.1f}x** (1.0 = default)."
    elif method != "audiowmark" and strength not in (None, ""):
        info += "\n\n*Custom strength is not available for this method.*"
    return y, y, play(y), info, "none", snr


def on_attack(name: str, y: np.ndarray | None):
    if y is None:
        raise gr.Error("Embed a watermark first.")
    z = ATTACKS[name](y)
    return z, play(z), name


def on_detect(method, strength, detect_speed, message, z, attack_name, snr, history):
    print(">>> DETECT BUTTON CLICKED", flush=True)

    if z is None:
        raise gr.Error("Embed a watermark first.")

    print(">>> LOADING MODEL", flush=True)
    model = get_method(method, strength, detect_speed)
    print(">>> MODEL LOADED", flush=True)

    import time

    print(">>> AUDIO SHAPE:", z.shape, flush=True)
    print(">>> AUDIO DTYPE:", z.dtype, flush=True)
    print(">>> AUDIO DURATION:", len(z) / SR, "seconds", flush=True)

    start = time.perf_counter()
    print(">>> STARTING WAVMARK DETECT", flush=True)

    prob, bits = model.detect(z)

    print(">>> DETECT FINISHED", flush=True)
    print(">>> TIME:", time.perf_counter() - start, "seconds", flush=True)
    print(">>> WAVMARK DETECT FINISHED", flush=True)
    print("Bits:", bits, flush=True)
    lines = [f"**{model.label}**"]
    row = {
        "method": model.label,
        "attack": attack_name or "none",
        "SNR dB": None if snr is None else round(float(snr), 1),
        "correct bits": 8,
        "message read": "no",
        "detector p": None if prob is None else round(float(prob), 2),
    }
    if prob is not None:
        lines.append(f"- detector probability: **{prob:.2f}** (watermark found if > 0.5)")
    if bits is None:
        lines.append("- no message found")
    else:
        acc = bit_accuracy(bits, parse_message(message))
        read = is_detected(acc)
        row["correct bits"] = round(acc * 16)
        row["message read"] = "yes" if read else "no"
        lines += [
            f"- decoded bits: `{''.join(map(str, bits))}`",
            f"- correct bits: **{round(acc * 16)} / 16**",
            f"- message read (at least 14/16): **{'yes' if read else 'no'}**",
        ]
    attack, params = ATTACK_KEYS.get(attack_name or "none", ("none", "-"))
    strength_is_active = method == "audiowmark" and strength not in (None, "")
    custom = strength_is_active or (method == "audiowmark" and bool(detect_speed))
    lines += ["", bd.hint_markdown(method, attack, params, custom_settings=custom)]
    history = [*(history or []), row]
    print(">>> SENDING RESULT TO GRADIO", flush=True)
    return "\n".join(lines), history, results_tab.history_df(history)


def on_detect_with_status(*args):
    """Show feedback immediately; run the existing detection without altering it."""
    yield (
        "⏳ **Detecting watermark…** WavMark can take several minutes on CPU. "
        "Keep this tab open.",
        gr.skip(), gr.skip(), gr.skip(),
    )
    try:
        result = on_detect(*args)
    except Exception:
        yield ("❌ **Detection failed.** Check the terminal for details.",
               gr.skip(), gr.skip(), gr.skip())
        raise
    yield ("✅ **Detection completed.**", *result)


with gr.Blocks(title="Music Watermark Benchmark") as demo:
    gr.Markdown("# Music Watermark Benchmark: demo")
    gr.Markdown(
        "*Embedding strength: audiowmark has its own strength setting; "
        "WavMark supports residual scaling (0.5x, 1.0x, 1.5x). "
        "AudioSeal uses its default settings.*"
    )
    x_state, y_state, z_state = gr.State(), gr.State(), gr.State()
    attack_state, snr_state = gr.State("none"), gr.State()
    history_state = gr.State([])
    with gr.Row():
        method = gr.Dropdown(list(METHODS), value="audiowmark", label="Method")
        message = gr.Textbox(MESSAGE, label="16-bit message", max_lines=1)
        strength = gr.Number(
            value=10,
            label="audiowmark embedding strength (default = 10)",
            precision=None,
        )
        wavmark_strength = gr.Dropdown(
            choices=[0.5, 1.0, 1.5], value=1.0,
            label="WavMark embedding strength (residual scale)",
            info="0.5 = weaker, 1.0 = default, 1.5 = stronger. Re-embed after changing.",
            visible=False,
        )
        detect_speed = gr.Checkbox(False, label="audiowmark --detect-speed")
    method.change(
        lambda selected: (
            gr.update(visible=selected == "wavmark"),
            gr.update(visible=selected == "audiowmark"),
            gr.update(visible=selected == "audiowmark"),
        ),
        inputs=method, outputs=[wavmark_strength, strength, detect_speed],
    )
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
        detect_progress = gr.Markdown()
        detect_info = gr.Markdown()

    with gr.Tab("5. Results"):
        history_table = results_tab.build()

    upload.change(
        on_upload,
        upload,
        [x_state, y_state, z_state, attack_state, snr_state, upload_info],
    )
    embed_btn.click(
        on_embed,
        [method, strength, message, x_state, wavmark_strength],
        [y_state, z_state, wm_audio, embed_info, attack, snr_state],
    ).then(lambda: "none", None, attack_state)
    attack_btn.click(on_attack, [attack, y_state], [z_state, attacked_audio, attack_state])
    detect_btn.click(
        on_detect_with_status,
        [method, strength, detect_speed, message, z_state, attack_state, snr_state, history_state],
        [detect_progress, detect_info, history_state, history_table],
    )


if __name__ == "__main__":
    demo.queue().launch(theme=THEME, css=CSS, js=FORCE_LIGHT, show_error=True)
