"""WavMark residual-scaling experiment (0.5, 1.0, 1.5).

Run from the music-watermark-benchmark repository root:
    python scripts/run_wavmark_strength.py --limit 1 --seconds 10
    python scripts/run_wavmark_strength.py --limit 80 --seconds 30

Does NOT modify the WavMark wrapper or existing benchmark results.
One model embedding per track, then three scaled versions and three decodes.
Results append to a dedicated CSV and completed (track_id, seconds, scale) rows
are skipped on subsequent runs. For rigor, compare these data only to experiments
with matching clip/resample/duration settings.
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import numpy as np
import torch

# Avoid excessive intra-op/inter-op threading on some CPU/Gradio setups.
# Must be set before any PyTorch model work and only once per process.
torch.set_num_threads(1)
torch.set_num_interop_threads(1)

from methods.wavmark_method import WavMarkWatermarker
from scripts.common import (
    MESSAGE, SR, bit_accuracy, bits_from_str, find_track,
    is_detected, load_audio, read_selection, snr_db,
)

SCALES = (0.5, 1.0, 1.5)
COLUMNS = [
    "method", "attack", "params", "genre", "track_id", "detected",
    "snr", "bit_acc", "detect_prob", "strength_scale", "duration_seconds",
    "peak_before_clip", "clipped_fraction", "embed_seconds", "decode_seconds",
]


def completed_keys(path: Path) -> set[tuple[str, str, str]]:
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = {"track_id", "duration_seconds", "strength_scale"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Existing output has incompatible columns: {sorted(missing)}")
        return {
            (r["track_id"], r["duration_seconds"], r["strength_scale"])
            for r in reader
        }


def save_row(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            writer.writeheader()
        writer.writerow(row)
        f.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, default=1, help="Number of selected tracks (default: one smoke test)"
    )
    parser.add_argument(
        "--seconds", type=int, default=10, help="Audio duration, 10 for smoke test, 30 for final"
    )
    parser.add_argument("--fma-dir", type=Path, default=Path("fma_small"))
    parser.add_argument("--out", type=Path, default=Path("results/wavmark_strength_sweep.csv"))
    args = parser.parse_args()
    if args.limit < 1 or args.seconds < 5:
        parser.error("--limit must be >= 1 and --seconds >= 5")
    if args.out.resolve() == Path("results/results_wavmark.csv").resolve():
        parser.error("Do not overwrite results/results_wavmark.csv")

    tracks = read_selection()[: args.limit]
    done = completed_keys(args.out)
    msg = bits_from_str(MESSAGE)
    print(f"Device: {'cuda' if torch.cuda.is_available() else 'cpu'}; tracks: {len(tracks)}; "
          f"duration: {args.seconds}s; scales: {SCALES}", flush=True)
    model = WavMarkWatermarker()

    for index, (track_id, genre) in enumerate(tracks, 1):
        pending = [s for s in SCALES if (str(track_id), str(args.seconds), str(s)) not in done]
        if not pending:
            print(f"[{index}/{len(tracks)}] {track_id}: already complete", flush=True)
            continue
        track = find_track(track_id, None, args.fma_dir)
        x = load_audio(track, sr=SR)[: args.seconds * SR]
        if len(x) < 5 * SR:
            print(f"[{index}] {track_id}: too short, skipping", flush=True)
            continue
        embed_start = time.perf_counter()
        y_default = model.embed(x, msg, sr=SR)
        embed_time = time.perf_counter() - embed_start
        residual = y_default.astype(np.float64) - x.astype(np.float64)

        for scale in pending:
            y_raw = x.astype(np.float64) + scale * residual
            peak = float(np.max(np.abs(y_raw)))
            clipped_fraction = float(np.mean(np.abs(y_raw) > 1.0))
            # Use the actual bounded audio signal for both SNR and decoding.
            y = np.clip(y_raw, -1.0, 1.0).astype(np.float32)
            measured_snr = snr_db(x, y)
            decode_start = time.perf_counter()
            decoded = model.detect(y, sr=SR)
            decode_time = time.perf_counter() - decode_start
            acc = bit_accuracy(decoded, msg) if decoded is not None else None
            detected = int(is_detected(acc)) if acc is not None else 0
            row = {
                "method": "wavmark", "attack": "none", "params": f"strength_scale={scale}",
                "genre": genre, "track_id": track_id, "detected": detected,
                "snr": round(measured_snr, 4),
                "bit_acc": round(acc, 4) if acc is not None else "",
                "detect_prob": "", "strength_scale": scale,
                "duration_seconds": args.seconds,
                "peak_before_clip": round(peak, 6),
                "clipped_fraction": round(clipped_fraction, 8),
                "embed_seconds": round(embed_time, 2),
                "decode_seconds": round(decode_time, 2),
            }
            save_row(args.out, row)
            done.add((str(track_id), str(args.seconds), str(scale)))
            bits = "missing" if acc is None else f"{int(round(acc * 16))}/16"
            print(f"[{index}/{len(tracks)}] track={track_id} scale={scale} "
                  f"SNR={measured_snr:.2f}dB bits={bits} detected={detected} "
                  f"clipped={100 * clipped_fraction:.3f}% "
                  f"decode={decode_time:.1f}s", flush=True)
    print(f"Saved/resumed: {args.out}", flush=True)


if __name__ == "__main__":
    main()
