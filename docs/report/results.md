# Results

All numbers are shares of the 80 test tracks (10 per genre, FMA-small). "Message read" means
at least 14 of 16 bits of the shared message `a5c3` are decoded correctly. For AudioSeal we
also report "watermark found", its own detector with probability > 0.5. With 80 tracks one
track is 1.25 percentage points; with 10 tracks per genre it is 10 points. All tables can be
recomputed from the CSV files listed under each one.

## 1. Main benchmark: 34 conditions, default strength

The full per-attack table is in the README ("Comparison of the three methods") and in
`results/summary/comparison.md` with 95% Wilson intervals. The short version:

| | audiowmark | WavMark | AudioSeal: message read | AudioSeal: watermark found |
|---|---|---|---|---|
| no attack | 1.00 | 0.95 | 0.64 | 1.00 |
| MP3 / AAC 32 kbps | 1.00 / 1.00 | 0.44 / 0.51 | 0.59 / 0.50 | 1.00 / 1.00 |
| Gaussian noise 10 dB | 0.80 | 0.01 | 0.18 | 0.96 |
| EnCodec 24 kbps | 0.00 | 0.00 | 0.39 | 0.99 |
| speed 0.9x / 1.1x | 0.00 | 0.85 / 0.84 | 0.00 | 0.00 |
| time stretch (all rates) | 0.00 | 0.90 to 0.95 | 0.05 to 0.40 | 0.00 |
| pitch shift ±1, ±2 st | 0.00 | 0.00 | 0.00 | 0.00 |
| unwatermarked control | 0.00 | 0.00 | 0.00 | 0.00 |
| mean embedding SNR, dB | 31.0 | 37.3 | 25.5 | 25.5 |

No method produced a false positive on the 80 unwatermarked tracks.

## 2. Small pitch steps

Pitch shift of ±1 semitone removed every watermark, so we tested smaller steps to find where
each method stops working.

| Pitch step (semitones) | -0.5 | -0.25 | -0.1 | +0.1 | +0.25 | +0.5 |
|---|---|---|---|---|---|---|
| audiowmark | 0.00 | 0.01 | 0.43 | 0.34 | 0.01 | 0.00 |
| WavMark | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| AudioSeal: message read | 0.00 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 |
| AudioSeal: watermark found | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

Files: `results/audiowmark_tolerance.csv`, `results/wavmark_extra_attacks.csv`,
`results/audioseal_pitchfine.csv`.

- A tenth of a semitone (about 0.6% in frequency) is enough to remove the WavMark and
  AudioSeal watermarks completely, including AudioSeal's detector. AudioSeal's mean bit
  accuracy is 0.45 to 0.53 at every step, that is, chance.
- audiowmark is the only method that partly survives ±0.1 semitone (0.43 / 0.34) and loses
  the message from ±0.25 semitone on.

## 3. Embedding strength: robustness vs audio quality

Each method runs at its own default strength, and the defaults give different embedding SNR
(25.5 to 37.3 dB). To compare at equal quality we varied the strength:
audiowmark `--strength` 5 / 10 / 15 / 20, AudioSeal watermark scale 0.25 / 0.5 / 1 / 2,
WavMark residual scale 0.5 / 1 / 2 / 4.
In the CSV files the method name carries the strength, e.g. `audioseal@s0.5`.

![Robustness vs embedding SNR](../../plots/final/robustness_vs_snr.png)

Message read, AudioSeal (`results/audioseal_strength_s*.csv`; scale 1 is the main run):

| Scale | Mean SNR, dB | none | MP3 32 kbps | noise 20 dB | noise 10 dB | low-pass 3 kHz |
|---|---|---|---|---|---|---|
| 0.25 | 37.5 | 0.05 | 0.05 | 0.01 | 0.00 | 0.03 |
| 0.5 | 31.5 | 0.16 | 0.15 | 0.06 | 0.03 | 0.15 |
| 1 (default) | 25.5 | 0.64 | 0.59 | 0.33 | 0.18 | 0.64 |
| 2 | 19.5 | 0.86 | 0.84 | 0.71 | 0.46 | 0.86 |

AudioSeal detector ("watermark found") at the same scales, no attack: 0.09 / 0.99 / 1.00 /
1.00; under noise 10 dB: 0.00 / 0.73 / 0.96 / 0.96.

Message read, audiowmark (`results/audiowmark_strength.csv`):

| Strength | Mean SNR, dB | none | MP3 32 kbps | noise 20 dB | noise 10 dB | low-pass 3 kHz |
|---|---|---|---|---|---|---|
| 5 | 36.7 | 0.96 | 0.54 | 0.76 | 0.19 | 0.96 |
| 10 (default) | 31.0 | 1.00 | 1.00 | 0.98 | 0.80 | 1.00 |
| 15 | 27.5 | 1.00 | 1.00 | 0.98 | 0.94 | 1.00 |
| 20 | 25.1 | 1.00 | 1.00 | 0.99 | 0.96 | 1.00 |

- At equal SNR audiowmark reads the message far more often than AudioSeal. At about 31 dB
  audiowmark reads it in 1.00 of tracks with no attack, AudioSeal in 0.16. Even at 19.5 dB,
  about 6 dB louder than audiowmark's strongest setting, AudioSeal reads it in only 0.86.
- AudioSeal's message needs a much stronger watermark than its detector. At scale 0.5
  (31.5 dB) the detector still finds the mark in 0.99 of tracks while the message is read in
  0.16. Below that (scale 0.25, 37.5 dB) the detector fails too (0.09).
- At about 37 dB WavMark (default, 0.95 with no attack) is close to audiowmark at strength 5
  (0.96), but under MP3 32 kbps (0.44 vs 0.54) and noise 10 dB (0.01 vs 0.19) it is weaker.
- WavMark at scale 0.5 / 1 / 2 (`results/wavmark_strength_s*.csv`, mean SNR 43.3 / 37.3 /
  31.3 dB) reads the message with no attack in 0.91 / 0.95 / 0.95 of tracks, under low-pass
  in 0.53 / 0.85 / 0.90, MP3 32 kbps 0.10 / 0.44 / 0.54, noise 20 dB 0.05 / 0.78 / 0.84 and
  noise 10 dB 0.00 / 0.01 / 0.03. A stronger mark helps against everything except 10 dB
  noise. At about 31 dB audiowmark (strength 10) is still ahead under MP3 (1.00 vs 0.54) and
  noise 10 dB (0.80 vs 0.03). No false positives at any scale.
- WavMark at scale 4 (25.3 dB) is worse than at scale 2 in every condition: no attack 0.74,
  low-pass 0.66, MP3 0.26, noise 20 dB 0.29, noise 10 dB 0.03. With no attack the decoder
  finds no mark in 16 of 80 tracks (3 at scale 2). A likely reason is that the 4x residual
  is outside the decoder's training distribution; we did not test this directly. At about
  25 dB audiowmark (strength 20) is ahead of both AudioSeal (scale 1) and WavMark (scale 4)
  in every condition.
- Raising the strength helps audiowmark and AudioSeal against noise (WavMark only up to scale 2), but it does not help against time
  or pitch changes: those attacks were not part of the sweep because every method was at
  0.00 there at default strength (sections 1 and 2).

## 4. Combined attacks

Chains of two realistic transformations (attack name `combo`).

| Chain | audiowmark | WavMark | AudioSeal: message read | AudioSeal: watermark found |
|---|---|---|---|---|
| low-pass 3 kHz, then AAC 64 kbps | 1.00 | 0.74 | 0.64 | 1.00 |
| MP3 64 kbps, then noise 20 dB | 0.98 | 0.16 | 0.33 | 1.00 |
| time stretch 1.05x, then noise 30 dB | 0.00 | 0.84 | 0.21 | 0.00 |
| pitch +0.5 st, then MP3 128 kbps | 0.00 | 0.00 | 0.00 | 0.00 |

Files: `results/audiowmark_combined.csv`, `results/wavmark_extra_attacks.csv`,
`results/audioseal_combo.csv`.

- Each chain behaves like its harder part. Whatever survives the single attacks also
  survives the chain, and any chain with a pitch shift removes every watermark.
- For WavMark the chain is worse than its parts. MP3 64 kbps alone gives 0.91 and noise
  20 dB alone 0.78, but together 0.16.

## 5. Overwrite attack

An attacker embeds a second message (`5a3c`) with the same method into an already
watermarked track. We then decode once and check both messages.

| | audiowmark | WavMark | AudioSeal |
|---|---|---|---|
| original message still read | 0.45 | 0.00 | 0.00 |
| second message read | 0.55 | 0.94 | 0.21 |
| AudioSeal detector fires | - | - | 1.00 |

Files: `results/audiowmark_overwrite.csv`, `results/wavmark_extra_attacks.csv`,
`results/audioseal_combo.csv` (attacks `overwrite` and `overwrite_second`).

- None of the methods protects the original message from being overwritten by the same
  method. WavMark and AudioSeal lose it in every track; audiowmark keeps it in 45%.
- For AudioSeal neither message is read in most tracks (mean 4 of 16 original bits, 12 of 16
  second bits), but the detector still fires in every track. So AudioSeal can show that some
  mark is present, but not whose.
- The second message is the bitwise complement of the first (`a5c3` xor `5a3c` = `ffff`),
  so for every track the two bit accuracies sum to 1. This is the hardest case for the
  original message; a random second message would leave some bits unchanged.

## 6. Limitations of these results

- 80 tracks, the first 10 per genre by `track_id`, not a random sample. Source files are
  already MP3, decoded to WAV.
- SNR is not perceived quality, and there were no listening tests. "Equal SNR" in section 3
  means equal signal change, not equally audible.
- The WavMark extra attacks (pitch steps, chains, overwrite) and the no-attack strength
  sweep (`wavmark_strength_sweep.csv`) were run with a separate script on 30-second clips decoded from the FMA MP3 files, not through
  `run_benchmark.py`. Its no-attack result (0.93 at scale 1) differs from the main run (0.95),
  so small differences between the WavMark rows here and the main table should not be
  interpreted.
- One message per experiment (two for overwrite), and the strength sweep covers five
  conditions, not all 34.
