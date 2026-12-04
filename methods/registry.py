"""One place to create watermarking methods, used by the benchmark runner and the demo.

    from methods.registry import load_method, METHODS
    m = load_method("audiowmark", strength=15)
    xw = m.embed(x, message)
    prob, bits = m.detect(xw)

`strength` currently maps to audiowmark's --strength option. AudioSeal and WavMark
are loaded with their own defaults until their wrappers implement a strength argument.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

METHODS = ("audioseal", "audiowmark", "wavmark")


@dataclass
class Method:
    """A watermarking method with a common interface.

    embed(x, message) -> watermarked x (same length, 44.1 kHz)
    detect(y) -> (detect_prob or None, decoded bits or None)
    """

    label: str
    embed: Callable[[np.ndarray, np.ndarray], np.ndarray]
    detect: Callable[[np.ndarray], tuple[float | None, np.ndarray | None]]
    device: str = "-"


def strength_suffix(strength: float | None) -> str:
    return "" if strength is None else f"@s{strength:g}"


def _build(cls, strength: float | None, *args):
    """Build a wrapper, passing strength only when the wrapper supports it."""
    if strength is None:
        return cls(*args)

    try:
        return cls(*args, strength=strength)
    except TypeError as exc:
        raise ValueError(
            f"{cls.__name__} does not support a custom strength yet. "
            "Use the method's default strength, or implement strength in that wrapper first."
        ) from exc


def load_method(
    name: str,
    device: str | None = None,
    detect_speed: bool = False,
    strength: float | None = None,
) -> Method:
    """Create a method. Imports are done here, so each method needs only its own packages."""
    if name not in METHODS:
        raise ValueError(f"unknown method {name!r}, choose from {METHODS}")

    if detect_speed and name != "audiowmark":
        raise ValueError("--detect-speed works only with --method audiowmark")

    # At the moment only audiowmark exposes a configurable embedding strength.
    # Neural wrappers are instantiated with their defaults, so unfinished work
    # by the AudioSeal/WavMark contributors does not block the other methods.
    if strength is not None and name != "audiowmark":
        raise ValueError(
            f"Custom strength is currently supported only for audiowmark, not {name}. "
            "Run this method with its default settings."
        )

    suffix = strength_suffix(strength) if name == "audiowmark" else ""

    if name == "audioseal":
        from methods.audioseal_method import AudioSealWatermarker

        m = _build(AudioSealWatermarker, None, device)
        return Method(f"audioseal{suffix}", m.embed, m.detect, m.device)

    if name == "audiowmark":
        from methods.audiowmark_method import AudiowmarkWatermarker

        m = AudiowmarkWatermarker(strength=strength)
        extra = ("--detect-speed",) if detect_speed else ()
        label = "audiowmark+detect-speed" if detect_speed else "audiowmark"
        return Method(f"{label}{suffix}", m.embed, lambda y: (None, m.detect(y, extra=extra)))

    from methods.wavmark_method import WavMarkWatermarker

    m = _build(WavMarkWatermarker, None, device)
    return Method(f"wavmark{suffix}", m.embed, lambda y: (None, m.detect(y)), m.device)
