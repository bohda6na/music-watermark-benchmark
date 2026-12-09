"""Run one watermarking method on the 80 selected tracks under all attacks -> CSV.

Same loop for every method: load track -> embed the shared 16-bit message -> SNR ->
apply each attack -> detect -> one CSV row per (track, attack, params):

    method, attack, params, genre, track_id, detected, snr, bit_acc, detect_prob

- `snr` is original vs watermarked (before the attack);
- `detected` = bit_acc >= 14/16; if the method finds no message, detected=0 and bit_acc is empty;
- `detect_prob` is the method's own detector output (AudioSeal only, empty for the others);
- attack "unwatermarked" runs detection on the original track (false-positive check);
- attacks come from `attacks.all_attacks()`, so every method gets the same ones;
- `--strength N` sets the embedding strength; the method label becomes e.g. audiowmark@s15;
- `--overwrite` embeds a second message (attacks/combined.py) into the watermarked track and
  writes two rows: `overwrite` (is the ORIGINAL message still read?) and `overwrite_second`
  (is the NEW message read?).

The script appends to the CSV and skips rows that already exist, so it can be resumed.

    python -m scripts.run_benchmark --method audioseal --wav-dir data/wav
    python -m scripts.run_benchmark --method audioseal --wav-dir data/wav --neural  # + EnCodec
    python -m scripts.run_benchmark --method wavmark --wav-dir data/wav --limit 2   # quick test
    python -m scripts.run_benchmark --method audiowmark --wav-dir data/wav --detect-speed \\
        --attacks speed --params 0.9x 1.1x --out results/results_audiowmark_detect_speed.csv
    python -m scripts.run_benchmark --method audioseal --wav-dir data/wav --no-negative \\
        --attacks pitch --pitch-fine --params=-0.5st --params=-0.25st --params=-0.1st \\
        --params +0.1st +0.25st +0.5st --out results/audioseal_pitchfine.csv
    python -m scripts.run_benchmark --method audiowmark --wav-dir data/wav \\
        --attacks combo --combined --overwrite --out results/audiowmark_combo.csv
    python -m scripts.run_benchmark --method audiowmark --wav-dir data/wav --strength 15 \\
        --attacks none mp3 gaussian_noise pitch --out results/audiowmark_strength_s15.csv
    python -m scripts.run_benchmark --method audioseal --wav-dir data/wav --strength 0.5  # @s0.5

Default output: results/results_<method>.csv, with --strength results/<method>_strength_s<N>.csv.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

from attacks import all_attacks
from attacks.combined import OVERWRITE_MESSAGE, overwrite
from methods.registry import METHODS, load_method
from scripts.common import (
    MESSAGE,
    append_rows,
    bit_accuracy,
    bits_from_str,
    done_keys,
    find_track,
    is_detected,
    load_audio,
    read_selection,
    snr_db,
    write_wav,
)

OVERWRITE_ROWS = (("overwrite", "-"), ("overwrite_second", "-"))


def make_row(method, attack, params, genre, tid, snr, prob, bits, message) -> dict:
    acc = None if bits is None else bit_accuracy(bits, message)
    return {
        "method": method,
        "attack": attack,
        "params": params,
        "genre": genre,
        "track_id": tid,
        "detected": int(acc is not None and is_detected(acc)),
        "snr": round(snr, 3),
        "bit_acc": "" if acc is None else round(acc, 4),
        "detect_prob": "" if prob is None else round(float(prob), 4),
    }


def default_out(method: str, strength: float | None) -> Path:
    # strength runs are not results_*.csv, so compare_methods does not mix them into the method
    if strength is None:
        return Path(f"results/results_{method}.csv")
    return Path(f"results/{method}_strength_s{strength:g}.csv")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--method", required=True, choices=METHODS)
    p.add_argument("--wav-dir", type=Path, help="folder with mono 44.1 kHz WAVs (000002.wav)")
    p.add_argument("--fma-dir", type=Path, help="fma_small folder with the original mp3 files")
    p.add_argument("--out", type=Path, help="CSV file (default: results/results_<method>.csv)")
    p.add_argument("--neural", action="store_true", help="also run the EnCodec attack")
    p.add_argument("--pitch-fine", action="store_true", help="add small pitch steps")
    p.add_argument("--combined", action="store_true", help="add combined attacks (combo)")
    p.add_argument("--overwrite", action="store_true", help="add the overwrite attack")
    p.add_argument("--strength", type=float, help="embedding strength of the method")
    p.add_argument("--detect-speed", action="store_true", help="audiowmark --detect-speed")
    p.add_argument("--attacks", nargs="*", help="run only these attack names (e.g. speed)")
    # extend: params starting with "-" need the --params=-0.5st form, which can be repeated
    p.add_argument(
        "--params", nargs="*", action="extend", help="run only these params (e.g. 0.9x 1.1x)"
    )
    p.add_argument(
        "--no-negative", action="store_true", help="skip the 'unwatermarked' control row"
    )
    p.add_argument("--save-wm-dir", type=Path, help="optionally save watermarked WAVs here")
    p.add_argument("--limit", type=int, help="only the first N tracks (for a quick test)")
    p.add_argument("--device", default=None, help="cpu or cuda (neural methods)")
    args = p.parse_args(argv)
    if not args.wav_dir and not args.fma_dir:
        p.error("give --wav-dir or --fma-dir")

    attacks = all_attacks(
        include_neural=args.neural, pitch_fine=args.pitch_fine, combined=args.combined
    )
    if args.attacks:
        attacks = [a for a in attacks if a[0] in args.attacks]
    if args.params:
        attacks = [a for a in attacks if a[1] in args.params]

    model = load_method(args.method, args.device, args.detect_speed, args.strength)
    out = args.out or default_out(args.method, args.strength)
    tracks = read_selection()[: args.limit]
    message = bits_from_str(MESSAGE)
    other_message = bits_from_str(OVERWRITE_MESSAGE)
    done = done_keys(out)
    if args.save_wm_dir:
        args.save_wm_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"method={model.label}  device={model.device}  tracks={len(tracks)}  "
        f"attacks={len(attacks)}  overwrite={args.overwrite}  out={out}"
    )

    for i, (tid, genre) in enumerate(tracks, 1):
        todo = [a for a in attacks if (str(tid), a[0], a[1]) not in done]
        need_negative = not args.no_negative and (str(tid), "unwatermarked", "-") not in done
        need_over = args.overwrite and any(
            (str(tid), a, p_) not in done for a, p_ in OVERWRITE_ROWS
        )
        if not todo and not need_negative and not need_over:
            continue

        t0 = time.time()
        x = load_audio(find_track(tid, args.wav_dir, args.fma_dir))
        xw = model.embed(x, message)
        snr = snr_db(x, xw)
        if args.save_wm_dir:
            write_wav(args.save_wm_dir / f"{tid:06d}_{args.method}.wav", xw)

        def row(attack: str, params: str, y: np.ndarray, msg: np.ndarray = message) -> dict:
            prob, bits = model.detect(y)
            return make_row(model.label, attack, params, genre, tid, snr, prob, bits, msg)

        rows = []
        if need_negative:
            rows.append(row("unwatermarked", "-", x))
        for attack, params, fn in todo:
            # attacks get the clipped signal, exactly what would be saved to a file
            rows.append(row(attack, params, fn(xw.clip(-1, 1))))
        if need_over:
            y = overwrite(xw, model.embed, other_message)
            rows.append(row("overwrite", "-", y))  # is the original message still read?
            rows.append(row("overwrite_second", "-", y, other_message))  # is the new one read?
        append_rows(out, rows)

        summary = " ".join(f"{r['attack']}/{r['params']}={r['detected']}" for r in rows)
        elapsed = time.time() - t0
        print(f"[{i}/{len(tracks)}] {tid} {genre} snr={snr:.1f}dB {elapsed:.1f}s  {summary}")

    print(f"done -> {out}")


if __name__ == "__main__":
    main()
