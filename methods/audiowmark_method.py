"""audiowmark wrapper (https://github.com/swesterfeld/audiowmark), classical frequency-domain patchwork (close to spread spectrum).

audiowmark is a command-line tool, so every call goes through a temporary 16-bit WAV file.
We use its short-message mode (`--short 16`) to embed the shared 16-bit message.

The executable is resolved in this order:
1. AUDIOWMARK_PATH environment variable (full path to executable, or a folder containing it);
2. executable available on PATH;
3. common locations inside the repository: root, bin/, tools/, audiowmark/.

Example PowerShell configuration:
    $env:AUDIOWMARK_PATH = "D:\\path\\to\\audiowmark.exe"

`strength` is audiowmark's `--strength` (its default is 10). With strength=None the flag is
not passed, preserving the default behavior.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from scripts.common import SR, to_mono


def _resolve_executable() -> str | None:
    """Find audiowmark.exe/audiowmark without requiring a global PATH edit."""
    configured = os.environ.get("AUDIOWMARK_PATH")
    names = ("audiowmark.exe", "audiowmark")

    if configured:
        configured_path = Path(configured).expanduser()
        if configured_path.is_file():
            return str(configured_path.resolve())
        if configured_path.is_dir():
            for name in names:
                candidate = configured_path / name
                if candidate.is_file():
                    return str(candidate.resolve())

    for name in names:
        found = shutil.which(name)
        if found:
            return found

    repo_root = Path(__file__).resolve().parents[1]
    candidates = [
        repo_root / "audiowmark.exe",
        repo_root / "audiowmark",
        repo_root / "bin" / "audiowmark.exe",
        repo_root / "bin" / "audiowmark",
        repo_root / "tools" / "audiowmark.exe",
        repo_root / "tools" / "audiowmark",
        repo_root / "audiowmark" / "audiowmark.exe",
        repo_root / "audiowmark" / "audiowmark",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.resolve())

    return None


class AudiowmarkWatermarker:
    name = "audiowmark"

    def __init__(self, strength: float | None = None) -> None:
        self.executable = _resolve_executable()
        if self.executable is None:
            raise RuntimeError(
                "audiowmark executable was not found. Set AUDIOWMARK_PATH to the full "
                "path of audiowmark.exe (or to the folder containing it), add its folder "
                "to PATH, or place it in the repository root/bin/tools folder."
            )
        if strength is not None and strength <= 0:
            raise ValueError("strength must be positive")
        self.strength = strength

    @staticmethod
    def _to_hex(message: np.ndarray) -> str:
        bits = "".join(str(int(b)) for b in message)
        return f"{int(bits, 2):0{len(bits) // 4}x}"

    def embed(self, x: np.ndarray, message: np.ndarray, sr: int = SR) -> np.ndarray:
        """Return the watermarked signal at the input sample rate."""
        cmd = [self.executable, "add", "--short", str(len(message))]
        if self.strength is not None:
            cmd += ["--strength", f"{self.strength:g}"]

        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "in.wav", Path(tmp) / "out.wav"
            sf.write(src, np.clip(x, -1.0, 1.0), sr, subtype="PCM_16")
            subprocess.run(
                [*cmd, str(src), str(dst), self._to_hex(message)],
                check=True,
                capture_output=True,
            )
            xw, _ = sf.read(dst, dtype="float32")
        return to_mono(xw).astype(np.float32)

    def detect(
        self,
        y: np.ndarray,
        sr: int = SR,
        nbits: int = 16,
        extra: tuple = (),
    ):
        """Return decoded bits, or None if no watermark was found."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "in.wav"
            sf.write(path, np.clip(y, -1.0, 1.0), sr, subtype="PCM_16")
            result = subprocess.run(
                [self.executable, "get", "--short", str(nbits), *extra, str(path)],
                capture_output=True,
                text=True,
            )

        output = result.stdout or ""
        match = re.search(r"^pattern\s+\S+\s+([0-9a-f]+)", output, re.M)
        if not match:
            return None
        bits = bin(int(match.group(1), 16))[2:].zfill(nbits)
        return np.array([int(bit) for bit in bits], dtype=np.int64)
