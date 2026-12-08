"""Combined attacks (chains of single attacks) and the overwrite attack.

Combined attacks have the same interface as every other attack: (attack, params, fn),
fn(x) -> attacked x. The attack name is always "combo"; `params` names the chain, e.g.
"mp3_64+noise_20" means MP3 64 kbps first, then Gaussian noise at 20 dB SNR.

Overwrite is different: it needs the method's `embed`, so it is a function, not a
(attack, params, fn) tuple. The runner calls it explicitly.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from attacks.compression import aac, mp3
from attacks.noise_filtering import gaussian_noise, lowpass_filter
from attacks.time_dynamics import pitch_shift, time_stretch
from scripts.common import bits_from_str

Attack = tuple[str, str, Callable[[np.ndarray], np.ndarray]]

# Second message for the overwrite attack, the same for every method.
OVERWRITE_MESSAGE_HEX = "5a3c"
OVERWRITE_MESSAGE = f"{int(OVERWRITE_MESSAGE_HEX, 16):016b}"  # "0101101000111100"


def combined_attacks() -> list[Attack]:
    chains: list[tuple[str, Callable[[np.ndarray], np.ndarray]]] = [
        ("mp3_64+noise_20", lambda x: gaussian_noise(mp3(x, 64), 20)),
        ("pitch0.5st+mp3_128", lambda x: mp3(pitch_shift(x, 0.5), 128)),
        ("stretch1.05x+noise_30", lambda x: gaussian_noise(time_stretch(x, 1.05), 30)),
        ("lowpass3k+aac_64", lambda x: aac(lowpass_filter(x, cutoff=3000), 64)),
    ]
    return [("combo", name, fn) for name, fn in chains]


def overwrite(
    x: np.ndarray,
    embed_fn: Callable[[np.ndarray, np.ndarray], np.ndarray],
    other_message: np.ndarray | None = None,
) -> np.ndarray:
    """Embed a SECOND message into an already watermarked signal.

    The caller then tries to read the ORIGINAL message (did it survive?) and the second one
    (does the new mark replace the old one?).
    """
    if other_message is None:
        other_message = bits_from_str(OVERWRITE_MESSAGE)
    return embed_fn(np.clip(x, -1.0, 1.0), other_message)
