"""WavMark extra attacks: fine pitch shifts, shared combined attacks, overwrite.

Copy this file into scripts/run_wavmark_extra_attacks.py and run from the repository root.
The script does not modify existing result files. It resumes successful experiments
using (track_id, clip duration, attack, params, strength_scale) keys.

Usage:
  python -m scripts.run_wavmark_extra_attacks --limit 1 --seconds 10
  python -m scripts.run_wavmark_extra_attacks --limit 80 --seconds 30
  python -m scripts.run_wavmark_extra_attacks --limit 80 --seconds 30 \
      --attacks pitch,combined,overwrite

Combined cases are imported directly from attacks.combined.combined_attacks(),
so the protocol matches the other methods. Overwrite uses
attacks.combined.overwrite() and its shared OVERWRITE_MESSAGE.
"""
from __future__ import annotations

import argparse
import csv
import math
import time
from pathlib import Path

import numpy as np
import torch

# Fix excessive PyTorch threading overhead on some CPU configurations.
torch.set_num_threads(1)
try:
    torch.set_num_interop_threads(1)
except RuntimeError:
    pass

from methods.wavmark_method import WavMarkWatermarker
from scripts.common import (
    MESSAGE, SR, bit_accuracy, bits_from_str, find_track,
    is_detected, load_audio, read_selection, snr_db,
)

PITCH_STEPS = (-0.5, -0.25, -0.1, 0.1, 0.25, 0.5)
COLUMNS = [
    'method', 'attack', 'params', 'genre', 'track_id', 'detected',
    'snr', 'bit_acc', 'detect_prob',
    'duration_seconds', 'strength_scale', 'correct_bits',
    'original_message_acc', 'original_message_detected',
    'new_message_acc', 'new_message_detected',
    'attack_snr', 'embed_seconds', 'attack_seconds', 'decode_seconds',
    'error',
]


def save_row(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    newly_created = not path.exists() or path.stat().st_size == 0
    if not newly_created:
        with path.open(newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)
        if header != COLUMNS:
            raise ValueError(f'Output schema mismatch in {path}; please use another --out path')
    with path.open('a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if newly_created:
            writer.writeheader()
        writer.writerow(row)
        f.flush()


def completed_keys(path: Path) -> set[tuple[str, str, str, str, str]]:
    if not path.exists():
        return set()
    with path.open(newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        if set(COLUMNS) - set(reader.fieldnames or []):
            raise ValueError('Existing CSV has an incompatible format; choose a new --out')
        return {
            (r['track_id'], r['duration_seconds'], r['attack'], r['params'], r['strength_scale'])
            for r in reader if not r.get('error')
        }


def cases(groups):
    if 'pitch' in groups:
        for step in PITCH_STEPS:
            yield ('pitch_fine', f'{step:+g}st', step)
    if 'combined' in groups:
        from attacks.combined import combined_attacks
        for name, label, fn in combined_attacks():
            yield (name, label, fn)
    if 'overwrite' in groups:
        from attacks.combined import OVERWRITE_MESSAGE_HEX
        yield ('overwrite', f'second_message_{OVERWRITE_MESSAGE_HEX}', None)


def apply_attack(name, parameter, y, model, original_message):
    if name == 'pitch_fine':
        from attacks.time_dynamics import pitch_shift
        return pitch_shift(y, semitones=parameter, sr=SR).astype(np.float32)
    if name == 'combo':
        return parameter(y).astype(np.float32)
    if name == 'overwrite':
        from attacks.combined import overwrite
        return overwrite(y, lambda audio, msg: model.embed(audio, msg, sr=SR)).astype(np.float32)
    raise ValueError(f'Unknown attack {name}')


def evaluate(decoded, old_message, new_message=None):
    if decoded is None:
        return None, None, 0, None, None
    decoded = np.asarray(decoded, dtype=np.int64).reshape(-1)
    if len(decoded) != 16:
        raise ValueError(f'Expected 16 decoded bits, got {len(decoded)}')
    old_acc = float(bit_accuracy(decoded, old_message))
    new_acc = float(bit_accuracy(decoded, new_message)) if new_message is not None else None
    return old_acc, new_acc, int(is_detected(old_acc)), (
        int(is_detected(new_acc)) if new_acc is not None else None
    ), int(np.sum(decoded == old_message))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=1)
    parser.add_argument('--seconds', type=int, default=10)
    parser.add_argument('--fma-dir', type=Path, default=Path('fma_small'))
    parser.add_argument('--out', type=Path, default=Path('results/wavmark_extra_attacks.csv'))
    parser.add_argument('--attacks', default='pitch,combined,overwrite')
    parser.add_argument('--strength-scale', type=float, default=1.0,
                        help='Scale WavMark residual before attacks; 1.0 = unmodified baseline')
    args = parser.parse_args()
    groups = {v.strip() for v in args.attacks.split(',') if v.strip()}
    if not groups or groups - {'pitch', 'combined', 'overwrite'}:
        parser.error('--attacks must contain pitch,combined,overwrite')
    if args.limit < 1 or args.seconds < 5 or not 0 < args.strength_scale <= 2:
        parser.error('Use --limit >=1, --seconds >=5 and 0 < --strength-scale <=2')
    if args.out.resolve() == Path('results/results_wavmark.csv').resolve():
        parser.error('Do not overwrite original results/results_wavmark.csv')

    requested = list(cases(groups))
    from attacks.combined import OVERWRITE_MESSAGE
    new_msg = bits_from_str(OVERWRITE_MESSAGE)
    done = completed_keys(args.out)
    tracks = read_selection()[:args.limit]
    old_msg = bits_from_str(MESSAGE)
    print(f'Device: {"cuda" if torch.cuda.is_available() else "cpu"}; '
          f'tracks: {len(tracks)}; seconds: {args.seconds}; cases: {len(requested)}', flush=True)
    model = WavMarkWatermarker()
    for index, (track_id, genre) in enumerate(tracks, 1):
        pending = [(name, label, value) for name, label, value in requested
                   if (str(track_id), str(args.seconds), name, label,
                       str(args.strength_scale)) not in done]
        if not pending:
            print(f'[{index}/{len(tracks)}] {track_id}: already complete', flush=True)
            continue
        x = load_audio(find_track(track_id, None, args.fma_dir), sr=SR)[:args.seconds * SR]
        if len(x) < 5 * SR:
            print(f'[{index}/{len(tracks)}] {track_id}: too short', flush=True)
            continue
        embed_start = time.perf_counter()
        y_base = model.embed(x, old_msg, sr=SR)
        embed_seconds = time.perf_counter() - embed_start
        residual = y_base.astype(np.float64) - x.astype(np.float64)
        y = np.clip(x.astype(np.float64) + args.strength_scale * residual, -1, 1).astype(np.float32)
        quality_snr = float(snr_db(x, y))

        for name, label, parameter in pending:
            row = {col: '' for col in COLUMNS}
            row.update(method='wavmark', attack=name, params=label,
                       genre=genre, track_id=track_id, duration_seconds=args.seconds,
                       strength_scale=args.strength_scale,
                       snr=round(quality_snr, 4), embed_seconds=round(embed_seconds, 3))
            try:
                attack_start = time.perf_counter()
                z = apply_attack(name, parameter, y, model, old_msg)
                row['attack_seconds'] = round(time.perf_counter() - attack_start, 3)
                # Only compute same-length attack SNR (not the embedding SNR).
                if len(z) == len(y):
                    value = float(snr_db(y, z))
                    row['attack_snr'] = round(value, 4) if math.isfinite(value) else ''
                decode_start = time.perf_counter()
                decoded = model.detect(z, sr=SR)
                row['decode_seconds'] = round(time.perf_counter() - decode_start, 3)
                old_acc, new_acc, old_found, new_found, correct = evaluate(
                    decoded, old_msg, new_msg if name == 'overwrite' else None
                )
                row['bit_acc'] = round(old_acc, 6) if old_acc is not None else ''
                row['correct_bits'] = correct if correct is not None else ''
                row['detected'] = old_found
                row['original_message_acc'] = row['bit_acc']
                row['original_message_detected'] = old_found
                if name == 'overwrite':
                    row['new_message_acc'] = round(new_acc, 6) if new_acc is not None else ''
                    row['new_message_detected'] = new_found if new_found is not None else 0
                save_row(args.out, row)
                done.add((str(track_id), str(args.seconds), name, label, str(args.strength_scale)))
                print(f'[{index}/{len(tracks)}] {track_id} {name} {label}: '
                      f'old={correct if correct is not None else "missing"}/16 '
                      f'old_found={old_found} new_found={row["new_message_detected"] or "-"} '
                      f'decode={row["decode_seconds"]}s', flush=True)
            except Exception as exc:
                row['error'] = f'{type(exc).__name__}: {exc}'
                save_row(args.out, row)
                print(
                    f'[{index}/{len(tracks)}] {track_id} {name} {label}: ERROR {row["error"]}',
                    flush=True,
                )
    print('CSV:', args.out, flush=True)


if __name__ == '__main__':
    main()
