# Results

All numbers come from the CSV files in this folder. Setup common to all runs: 80 tracks
of FMA-small (10 per genre), mono 44.1 kHz WAV, one fixed 16-bit message (`a5c3`), default
embedding strength unless a file says otherwise. A message counts as **detected** if bit
accuracy >= 14/16 (0.875); see `docs/metrics.md`.

Columns: `method, attack, params, genre, track_id, detected, snr, bit_acc, detect_prob`.
`detect_prob` is filled only for AudioSeal; `bit_acc` is empty when no message was decoded.

## Files

Main runs (34 rows per track = 2720 rows each; no attack, control, 32 attack variants):

| File | Method |
|---|---|
| `results_audiowmark.csv` | audiowmark |
| `results_audioseal.csv` | AudioSeal |
| `results_wavmark.csv` | WavMark |

Extra runs:

| File | What it is | Rows |
|---|---|---|
| `results_audiowmark_detect_speed.csv` | audiowmark with `--detect-speed`, speed 0.9x / 1.1x + control | 240 |
| `audioseal_pitchfine.csv` | AudioSeal, pitch ±0.1 / 0.25 / 0.5 semitones (attack `pitch`) | 480 |
| `audioseal_combo.csv` | AudioSeal, 4 chains (attack `combo`) + `overwrite` / `overwrite_second` | 480 |
| `audioseal_strength_s0.25.csv`, `_s0.5.csv`, `_s2.csv` | AudioSeal at watermark scale 0.25 / 0.5 / 2 (method `audioseal@s0.5` etc.), 5 conditions + control | 480 each |
| `wavmark_strength_s0.5.csv`, `_s2.csv`, `_s4.csv` | WavMark at residual scale 0.5 / 2 / 4 (method `wavmark@s0.5` etc.), 5 conditions + control | 480 each |
| [TBD: the 12 new CSV files, one row each: name, method, experiment, rows] | | |

Summaries (generated, do not edit by hand): `summary/comparison.md`, `summary/by_attack.csv`,
`summary/by_genre.csv`. Regenerate with `python -m scripts.compare_methods`
(it skips `*detect_speed*` unless passed explicitly; check that it also handles the new files).
Checks of one file: `python scripts/summarize_results.py results/<file>.csv`.

## Main results

Three-method table with 95% intervals: [`summary/comparison.md`](summary/comparison.md).
Short version (share of 80 tracks with the message read):

| Attack | audiowmark | WavMark | AudioSeal (message) | AudioSeal (detector) |
|---|---|---|---|---|
| none | 1.00 | 0.95 | 0.64 | 1.00 |
| MP3 / AAC 128 / 64 kbps | 1.00 | 0.90-0.95 | 0.60-0.65 | 1.00 |
| MP3 / AAC 32 kbps | 1.00 | 0.44 / 0.51 | 0.59 / 0.50 | 1.00 |
| EnCodec 24 / 12 kbps | 0.00 | 0.00 | 0.39 / 0.28 | 0.99 |
| EnCodec 6 kbps and below | 0.00 | 0.00 | 0.00-0.01 | 0.03-0.30 |
| speed 0.9x / 1.1x | 0.00 | 0.85 / 0.84 | 0.00 | 0.00-0.01 |
| speed 0.95x / 1.05x | 0.00 | 0.00 | 0.00 | 0.00 |
| time stretch | 0.00 | 0.90-0.95 | 0.05-0.40 | 0.00 |
| pitch shift (+-1, +-2 st) | 0.00 | 0.00 | 0.00 | 0.00 |
| gain +-6 dB, crop 50% | 1.00 | 0.89-0.95 | 0.59-0.84 | 1.00 |
| Gaussian noise 30 / 20 / 10 dB | 1.00 / 0.98 / 0.80 | 0.94 / 0.78 / 0.01 | 0.43 / 0.33 / 0.18 | 1.00 / 1.00 / 0.96 |
| low-pass 3 kHz / high-pass 300 Hz / reverb | 1.00 | 0.85 / 0.95 / 0.83 | 0.64 / 0.70 / 0.64 | 1.00 |
| unwatermarked control | 0.00 | 0.00 | 0.00 | 0.00 |

Mean SNR after embedding: audiowmark 31.0 dB (25.5-51.0), WavMark 37.3 dB, AudioSeal 25.5 dB
(19.7-39.3). The methods run at their default strength, so these numbers are not at equal
quality. SNR is not perceived quality; there were no listening tests.

### audiowmark notes

- Gaussian noise is the only attack with rates between 0 and 1. At 10 dB, 16 of 80 tracks
  lose the message, in all of them with no message found. Tracks that read at 10 dB, out of 10
  per genre: Electronic 6, Folk 6, Instrumental 8, Pop 8, Experimental 9, Hip-Hop 9,
  International 9, Rock 9. With 10 tracks per genre this does not show that genre matters.
- The two misses at 20 dB (tracks 615 and 1482) have the highest embedding SNR (51.0 and
  46.9 dB). We did not test whether the embedding strength is the cause.
- EnCodec (24 kHz model, Colab CPU, about 80 s per track) removes the message in all 80 tracks
  at every bitrate. Only one codec model was tested, so the cause is not known.
- No false positives: 0 of 80 unwatermarked tracks.

### AudioSeal notes

- The watermark itself (own detector) survives MP3, AAC, gain, crop, filters, reverb and
  EnCodec at 24 / 12 kbps in 96-100% of tracks. The 16-bit message is read in only 64% of
  tracks even with no attack, so the loss happens at embedding. Not investigated further.
- Message read with no attack by genre (10 tracks each): Electronic 0.9, Folk 0.8,
  Instrumental 0.7, Pop 0.7, Hip-Hop 0.6, International 0.6, Rock 0.5, Experimental 0.3.
- Time stretch is partly read in the message (up to 0.40) but never found by the detector,
  so it should not be read as robustness.
- The 14/16 rule is stricter than AudioSeal's own detector, so "detected" alone
  understates AudioSeal for the yes/no question.

### WavMark notes

- Only method that reads the message under time stretch and speed 0.9x / 1.1x, but 0.00 at
  speed 0.95x and 1.05x. Not investigated.
- 0.00 for pitch shift and EnCodec; weaker than audiowmark at 32 kbps and at noise 10 dB.
- 4 of 80 tracks (all Experimental: 897, 995, 997, 998) are never read, even with no attack.
- The wrapper changed during the project (the residual is added to the original); the CSV
  is from the final version.

## Extra experiments

### `--detect-speed` (audiowmark)

| Attack | Without | With | Tracks |
|---|---|---|---|
| speed 0.9x / 1.1x | 0.00 | 1.00, no bit errors | 80 |
| unwatermarked control | 0.00 | 0.00 | 80 |
| speed 0.95x / 1.05x | 0.00 | [TBD] | [TBD] |
| time stretch | 0.00 | [TBD] | [TBD] |
| pitch shift | 0.00 | [TBD] | [TBD] |

The earlier note that time stretch and pitch were tried "on one track" is replaced by the
rows above once they are filled in. The main run keeps the option off, because AudioSeal and
WavMark have no equivalent.

### [TBD] New runs (12 CSV files)

For each experiment: file, what changed (method, strength, attack steps), tracks, and the
result in one or two sentences, with the number of tracks behind it. Suggested order:
finer pitch steps, embedding strength, combined attacks, overwrite attacks.

| File | Experiment | Result |
|---|---|---|
| [TBD] | [TBD] | [TBD] |
| `audioseal_pitchfine.csv` | AudioSeal, finer pitch steps, 80 tracks | Message read 0.00-0.01 at every step, detector 0.00 in all 480 cases: 0.1 semitone already removes the mark. |
| `audioseal_strength_s*.csv` | AudioSeal, watermark scale 0.25 / 0.5 / 2 (1 = main run), 80 tracks | No attack: message read 0.05 / 0.16 / 0.64 / 0.86 at mean SNR 37.5 / 31.5 / 25.5 / 19.5 dB; detector 0.09 / 0.99 / 1.00 / 1.00. No false positives at any scale (0 of 80). |
| `wavmark_strength_s*.csv` | WavMark, residual scale 0.5 / 2 / 4 (1 = main run), 80 tracks | No attack: message read 0.91 / 0.95 / 0.95 / 0.74 at mean SNR 43.3 / 37.3 / 31.3 / 25.3 dB; MP3 32 kbps 0.10 / 0.44 / 0.54 / 0.26; noise 10 dB 0.00 / 0.01 / 0.03 / 0.03. Scale 4 is worse than 2 everywhere (decoder finds no mark in 16 of 80 tracks). No false positives at any scale. |
| `audioseal_combo.csv` | AudioSeal, combined attacks and overwrite, 80 tracks | Chains give the rate of their harder part (0.64 / 0.33 / 0.21 / 0.00). After overwrite the original message is read in 0 of 80 tracks, the second in 17, the detector fires in all 80. |

## Limitations

- 80 tracks, 10 per genre (the first by `track_id`, not random): genre conclusions are
  preliminary, one track is 10 percentage points within a genre.
- One message, default strength unless stated, one setting per filter and for reverb.
- SNR measures how much the signal changed, not how audible it is; no listening tests.
- The source files were already mp3, decoded to WAV.
- The speed rows in the main CSV files were made with `librosa.resample`; the code now uses
  `resample_poly`. Not rerun, effect not measured.
- EnCodec: one codec model (24 kHz) and the same resampling path for all methods.
- Gaussian noise uses a fixed seed (42), so every track gets the same noise pattern.
