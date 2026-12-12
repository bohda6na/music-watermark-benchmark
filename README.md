# Robust Music Watermarking: Extended Benchmark

A benchmark that checks whether audio watermarks survive realistic transformations of **music**, across genres. Semester project, course "Artificial Intelligence", Ukrainian Catholic University (2026). Built from [`ucu-ai-course/project-template`](https://github.com/ucu-ai-course/project-template).

## Team

| Name | GitHub | Role |
|---|---|---|
| Iryna Svyrydenko | [@irasvyrydenko](https://github.com/irasvyrydenko) | AudioSeal, compression attacks, demo app, review of RAW-Bench |
| Lili Alania | [@LiliAlania](https://github.com/LiliAlania) | WavMark, noise and filtering attacks, review of AudioMarkBench |
| Bohdana Zubrytska | [@bohda6na](https://github.com/bohda6na) | audiowmark, time and dynamics attacks, metrics and thresholds, extended experiments and statistics, tests and CI, review of classical methods |

Mentor: Olesia Omelchuk.

## Problem and motivation

Audio watermarking embeds an inaudible identifier into a signal. It is used to label AI-generated music and to protect creators' rights. Most existing methods were designed and evaluated on speech, and their robustness is usually measured in lab conditions rather than under transformations a real track meets (streaming compression, tempo changes, noise). Existing benchmarks (RAW-Bench, AudioMarkBench) cover this only partly, and none focuses on music across genres. This project builds a music-focused benchmark and compares several watermarking methods under identical attacks.

## Data

FMA-small: 8,000 tracks, 30 s each, 8 balanced genres. Source: https://github.com/mdeff/fma. Test subset: the first 10 tracks (by sorted `track_id`) of each genre, 80 tracks in total (`data/selected_80.csv`). Audio is not stored in this repository (size and per-track licences). Licences, preprocessing and download instructions: [`data/README.md`](data/README.md).

## Approach

```mermaid
flowchart LR
    A["FMA-small"] --> B["select 80 tracks"]
    B --> C["WAV mono 44.1 kHz"]
    C --> D["embed 16-bit message"]
    D --> E["attacks"]
    E --> F["detect"]
    F --> G["results/*.csv"]
    G --> H["method x attack x genre"]
```

All methods embed the same 16-bit message (`a5c3`) and are attacked with the same parameters.

| Method | Type | Main benchmark | Extended experiments |
|---|---|---|---|
| audiowmark | classical, frequency-domain patchwork | 80 tracks x 34 conditions | strength sweep, `--detect-speed`, fine pitch and tolerance, combined attacks, overwrite, noise seeds, false positives under attack, identity checks |
| AudioSeal | neural | 80 tracks x 34 conditions | - |
| WavMark | neural | 80 tracks x 34 conditions | residual-scaling sweep (no attack), fine pitch, combined attacks, overwrite |

| Attack group | Attacks and parameters | Code |
|---|---|---|
| Time and dynamics | speed 0.9 / 0.95 / 1.05 / 1.1x, time stretch (same rates), pitch shift ±1 / ±2 semitones, gain ±6 dB, crop to 50% | `attacks/time_dynamics.py` |
| Compression | MP3 and AAC at 128 / 64 / 32 kbps, EnCodec (neural codec) at 24 / 12 / 6 / 3 / 1.5 kbps | `attacks/compression.py` |
| Noise and filtering | Gaussian noise (30 / 20 / 10 dB SNR), low-pass 3 kHz, high-pass 300 Hz, reverb (5 echoes, 50 ms, decay 0.4) | `attacks/noise_filtering.py` |
| Combined (extended) | MP3 64 + noise 20 dB, pitch +0.5 st + MP3 128, stretch 1.05x + noise 30 dB, low-pass 3 kHz + AAC 64; overwrite with a second message `5a3c` | `attacks/combined.py` |

Main benchmark: 1 no-attack row + 1 unwatermarked control + 32 attack variants = 34 rows per track, 2720 rows per method.

Metrics: robustness is the share of tracks where the message is still read (bit accuracy at least 14/16). Audio quality is the SNR between the original and the watermarked track. All rates are reported with 95% Wilson intervals where they are compared. Details: [`docs/metrics.md`](docs/metrics.md).

## Results: comparison of the three methods

All three methods are run on the same 80 tracks and the same 34 conditions. Message read = at least 14 of 16 bits correct, share of 80 tracks. AudioSeal also has its own detector ("watermark found"). Table with 95% intervals: [`results/summary/comparison.md`](results/summary/comparison.md). Per-method tables and genre breakdowns: [`results/README.md`](results/README.md). Plots: [`plots/midterm/`](plots/midterm/).

| Attack | Parameters | audiowmark | WavMark | AudioSeal: message read | AudioSeal: watermark found |
|---|---|---|---|---|---|
| none | - | 1.00 | 0.95 | 0.64 | 1.00 |
| MP3 | 128 / 64 / 32 kbps | 1.00 / 1.00 / 1.00 | 0.95 / 0.91 / 0.44 | 0.63 / 0.60 / 0.59 | 1.00 / 1.00 / 1.00 |
| AAC | 128 / 64 / 32 kbps | 1.00 / 1.00 / 1.00 | 0.95 / 0.90 / 0.51 | 0.61 / 0.65 / 0.50 | 1.00 / 1.00 / 1.00 |
| EnCodec | 24 / 12 / 6 / 3 / 1.5 kbps | 0.00 for all | 0.00 for all | 0.39 / 0.28 / 0.01 / 0.00 / 0.00 | 0.99 / 0.99 / 0.30 / 0.16 / 0.03 |
| speed | 0.9x / 0.95x / 1.05x / 1.1x | 0.00 for all | 0.85 / 0.00 / 0.00 / 0.84 | 0.00 for all | 0.00 / 0.00 / 0.00 / 0.01 |
| time stretch | 0.9x / 0.95x / 1.05x / 1.1x | 0.00 for all | 0.91 / 0.95 / 0.91 / 0.90 | 0.05 / 0.08 / 0.40 / 0.29 | 0.00 for all |
| pitch shift | -2, -1, +1, +2 semitones | 0.00 for all | 0.00 for all | 0.00 for all | 0.00 for all |
| gain | -6 / +6 dB | 1.00 / 1.00 | 0.95 / 0.89 | 0.60 / 0.59 | 1.00 / 1.00 |
| crop | keep first 50% | 1.00 | 0.95 | 0.84 | 1.00 |
| Gaussian noise | SNR 30 / 20 / 10 dB | 1.00 / 0.98 / 0.80 | 0.94 / 0.78 / 0.01 | 0.43 / 0.33 / 0.18 | 1.00 / 1.00 / 0.96 |
| low-pass | 3 kHz | 1.00 | 0.85 | 0.64 | 1.00 |
| high-pass | 300 Hz | 1.00 | 0.95 | 0.70 | 1.00 |
| reverb | 5 echoes, 50 ms, decay 0.4 | 1.00 | 0.83 | 0.64 | 1.00 |
| unwatermarked track (control) | - | 0.00 | 0.00 | 0.00 | 0.00 |
| SNR after embedding, mean (dB) | - | 31.0 | 37.3 | 25.5 | 25.5 |

- **Pitch shift is the only attack that no method survives at any setting**, for both AudioSeal outputs too. The extended experiments show the limit is far below 1 semitone (see below).
- **Only WavMark survives time stretch (0.90-0.95) and speed 0.9x / 1.1x (0.85 / 0.84).** The same WavMark gives 0.00 at speed 0.95x and 1.05x. We do not know why and did not investigate. audiowmark and AudioSeal read nothing under speed and time stretch (AudioSeal's message is partly read under time stretch, up to 0.40, but its detector never fires).
- **EnCodec removes the watermark of audiowmark and WavMark at every bitrate, even 24 kbps.** AudioSeal's message survives only at 24 and 12 kbps (0.39 / 0.28), and its detector still fires in 99% of tracks there and in 3-30% at 6 kbps and below. We did not test why neural codec resynthesis removes the audiowmark and WavMark marks.
- **audiowmark** survives MP3 and AAC, filters, reverb, gain, crop and noise down to 20 dB (0.98); at 10 dB it keeps 0.80. **WavMark** is more sensitive to strong compression (MP3 32 kbps 0.44, AAC 32 kbps 0.51) and to noise at 10 dB (0.01). **AudioSeal's detector** is robust to everything except time, pitch and strong EnCodec, but the 16-bit message is read in only 64% of tracks even without an attack (AudioSeal was trained on speech).
- **No false positives**: no method reads the message on the 80 unwatermarked tracks; for audiowmark this also holds after five attacks (0 of 400, see below).
- **The methods run at different audio quality** (embedding SNR 37.3 / 31.0 / 25.5 dB), so this table alone does not say which method is more robust. The strength sweep below compares audiowmark at the SNR of the other two methods.
- AudioSeal's detector and the 14/16 message criterion answer different questions: compare the "message read" columns across methods and use the last column only for "is this track watermarked?".
- With 10 tracks per genre, genre differences are preliminary (one track is 10 percentage points). The method x attack x genre table is in `results/method_attack_genre_pivot.csv`.

## Results: extended experiments

audiowmark experiments are in notebooks 02-09, WavMark experiments in `scripts/run_wavmark_strength.py` and `scripts/run_wavmark_extra_attacks.py`, AudioSeal experiments and the WavMark strength runs under attacks in `scripts/run_benchmark.py` (`--strength`, `--pitch-fine`, `--combined`, `--overwrite`; files `results/audioseal_*.csv`). Results section of the report with all tables: [`docs/report/results.md`](docs/report/results.md). All on the same 80 tracks unless stated otherwise. Intervals are 95% Wilson intervals.

### Robustness at equal audio quality (strength sweep)

audiowmark `--strength` 5 / 10 (default) / 15 / 20, 80 tracks, 5 conditions (`results/audiowmark_strength_summary.csv`, plot `plots/final/audiowmark_robustness_vs_snr.png`).

| Strength | Mean embedding SNR (dB) | none | low-pass 3 kHz | MP3 32 kbps | noise 20 dB | noise 10 dB |
|---|---|---|---|---|---|---|
| 5 | 36.7 | 0.96 [0.90-0.99] | 0.96 [0.90-0.99] | 0.54 [0.43-0.64] | 0.76 [0.66-0.84] | 0.19 [0.12-0.29] |
| 10 (default) | 31.0 | 1.00 [0.95-1.00] | 1.00 [0.95-1.00] | 1.00 [0.95-1.00] | 0.98 [0.91-0.99] | 0.80 [0.70-0.87] |
| 15 | 27.5 | 1.00 [0.95-1.00] | 1.00 [0.95-1.00] | 1.00 [0.95-1.00] | 0.98 [0.91-0.99] | 0.94 [0.86-0.97] |
| 20 | 25.1 | 1.00 [0.95-1.00] | 1.00 [0.95-1.00] | 1.00 [0.95-1.00] | 0.99 [0.93-1.00] | 0.96 [0.90-0.99] |

- A stronger watermark (lower SNR) is more robust: at 10 dB noise detection grows from 0.19 to 0.96 as the SNR falls from 36.7 to 25.1 dB.
- **At WavMark's quality** (strength 5, 36.7 dB vs WavMark's 37.3 dB) audiowmark still reads more under 10 dB noise (0.19 [0.12-0.29] vs 0.01 [0.00-0.07]); under MP3 32 kbps the difference is no longer clear (0.54 [0.43-0.64] vs 0.44 [0.33-0.55]).
- **At AudioSeal's quality** (strength 20, 25.1 dB vs 25.5 dB) audiowmark reads the message under 10 dB noise in 0.96 of tracks, AudioSeal in 0.18 (its detector: 0.96).
- This matches mean SNR, not each track's SNR, and covers only these 5 conditions.

AudioSeal: the watermark is scaled by 0.25 / 0.5 / 1 (default) / 2 before it is added (`results/audioseal_strength_s*.csv`, method name e.g. `audioseal@s0.5`; scale 1 is the main run). Message read:

| Scale | Mean embedding SNR (dB) | none | low-pass 3 kHz | MP3 32 kbps | noise 20 dB | noise 10 dB |
|---|---|---|---|---|---|---|
| 0.25 | 37.5 | 0.05 [0.02-0.12] | 0.03 [0.01-0.09] | 0.05 [0.02-0.12] | 0.01 [0.00-0.07] | 0.00 [0.00-0.05] |
| 0.5 | 31.5 | 0.16 [0.10-0.26] | 0.15 [0.09-0.24] | 0.15 [0.09-0.24] | 0.06 [0.03-0.14] | 0.03 [0.01-0.09] |
| 1 (default) | 25.5 | 0.64 [0.53-0.73] | 0.64 [0.53-0.73] | 0.59 [0.48-0.69] | 0.33 [0.23-0.43] | 0.18 [0.11-0.27] |
| 2 | 19.5 | 0.86 [0.77-0.92] | 0.86 [0.77-0.92] | 0.84 [0.74-0.90] | 0.71 [0.61-0.80] | 0.46 [0.36-0.57] |

- At about 31 dB audiowmark (strength 10) reads the message with no attack in 1.00 of tracks, AudioSeal (scale 0.5) in 0.16. Even at 19.5 dB, about 6 dB stronger than audiowmark's strongest setting, AudioSeal reads it in 0.86.
- AudioSeal's detector needs much less than its message: with no attack it finds the mark in 0.09 / 0.99 / 1.00 / 1.00 of tracks at scale 0.25 / 0.5 / 1 / 2, under noise 10 dB in 0.00 / 0.73 / 0.96 / 0.96.

WavMark: the residual is scaled by 0.5 / 1 (default) / 2 / 4 (`results/wavmark_strength_s*.csv`, method `wavmark@s0.5` etc., same `run_benchmark.py` path as the main run; scale 1 is the main run). Message read:

| Scale | Mean embedding SNR (dB) | none | low-pass 3 kHz | MP3 32 kbps | noise 20 dB | noise 10 dB |
|---|---|---|---|---|---|---|
| 0.5 | 43.3 | 0.91 [0.83-0.96] | 0.53 [0.42-0.63] | 0.10 [0.05-0.19] | 0.05 [0.02-0.12] | 0.00 [0.00-0.05] |
| 1 (default) | 37.3 | 0.95 [0.88-0.98] | 0.85 [0.76-0.91] | 0.44 [0.33-0.55] | 0.78 [0.67-0.85] | 0.01 [0.00-0.07] |
| 2 | 31.3 | 0.95 [0.88-0.98] | 0.90 [0.81-0.95] | 0.54 [0.43-0.64] | 0.84 [0.74-0.90] | 0.03 [0.01-0.09] |
| 4 | 25.3 | 0.74 [0.63-0.82] | 0.66 [0.55-0.76] | 0.26 [0.18-0.37] | 0.29 [0.20-0.39] | 0.03 [0.01-0.09] |

- From 0.5 to 2 a stronger mark helps against low-pass, MP3 and 20 dB noise, but not against 10 dB noise (0.03 even at 31.3 dB).
- **Scale 4 is worse than scale 2 in every condition** (no attack 0.74 vs 0.95, MP3 0.54 to 0.26, noise 20 dB 0.84 to 0.29). With no attack the decoder finds no mark at all in 16 of 80 tracks (3 at scale 2). A likely reason is that the 4x residual is outside what the decoder was trained on; we did not test this directly. WavMark works best around 31-37 dB, and its robustness cannot be raised by strength.
- At about 31 dB audiowmark (strength 10) is ahead of WavMark (scale 2) under MP3 32 kbps (1.00 vs 0.54) and noise 10 dB (0.80 vs 0.03); at about 25 dB (audiowmark 20, AudioSeal 1, WavMark 4) audiowmark is ahead of both in every condition. No false positives at any scale (0 of 80).

![Robustness vs embedding SNR, three methods](plots/final/robustness_vs_snr.png)

All three methods on one plot (`python -m scripts.plot_robustness_vs_snr`, table `results/summary/robustness_vs_snr.csv`), one point per strength.
- Older WavMark residual scaling 0.5 / 1.0 / 1.5 (no attack only, `results/wavmark_strength_sweep.csv`): message read 0.85 / 0.93 / 0.93 at mean SNR 35.4 / 32.5 / 30.5 dB. This script uses its own processing path (its SNR at scale 1.0 is 32.5 dB vs 37.3 dB in the main run), so compare these numbers only with each other.

### Fine pitch shift and tolerance

`results/audiowmark_tolerance_raw.csv`, `results/wavmark_extra_attacks.csv`, `results/audioseal_pitchfine.csv`, plot `plots/final/audiowmark_tolerance.png`. audiowmark plain: pitch on 80 tracks, speed and stretch on 10 tracks. audiowmark with `--detect-speed`: 5 tracks, so those numbers are indicative only.

| Change | audiowmark (n) | audiowmark + `--detect-speed` (5 tracks) | WavMark (80) | AudioSeal (80) |
|---|---|---|---|---|
| pitch -0.5 / -0.25 / -0.1 semitones | 0.00 / 0.01 / 0.43 (80) | 0.0 / 0.0 / 1.0 | 0.00 for all | 0.00 / 0.00 / 0.01 |
| pitch +0.1 / +0.25 / +0.5 semitones | 0.34 / 0.01 / 0.00 (80) | 0.4 / 0.0 / 0.0 | 0.00 for all | 0.00 for all |
| speed 0.97 / 0.98 / 0.99 / 1.01 / 1.02 / 1.03x | 0.00 for all (10) | 1.0 for all | - | - |
| time stretch 0.97 to 1.03x (not 1.00) | 0.00 for all (10) | 0.0 for all | - | - |

- The tolerance is very small. For audiowmark a pitch change of 0.1 semitone already loses the message in more than half of the tracks, and 0.25 semitone in 79 of 80. WavMark loses it at 0.1 semitone in all 80 tracks, AudioSeal in 79 of 80 (-0.1) and 80 of 80 (+0.1), and AudioSeal's detector fires in none of the 480 fine-pitch cases (mean bit accuracy 0.45-0.53, chance). The ±1 semitone in the main benchmark is far beyond both limits.
- A speed or time-stretch change of 1% is enough to lose the audiowmark message.
- **`--detect-speed`** compensates speed changes: 1.00 at all four benchmark speeds (0.9x, 0.95x, 1.05x, 1.1x) on all 80 tracks, with no false positives on the 80 unwatermarked tracks (`results/results_audiowmark_detect_speed.csv`, notebook 03). It does not help for time stretch, and for pitch only at 0.1 semitone. It is kept out of the main comparison because AudioSeal and WavMark have no equivalent.

### Combined attacks

Four chains from `attacks/combined.py`, 80 tracks (`results/audiowmark_combined.csv`, `results/wavmark_extra_attacks.csv`, `results/audioseal_combo.csv`, plot `plots/final/audiowmark_combined.png`).

| Chain | audiowmark | WavMark | AudioSeal: message read | AudioSeal: watermark found |
|---|---|---|---|---|
| low-pass 3 kHz, then AAC 64 kbps | 1.00 [0.95-1.00] | 0.74 [0.63-0.82] | 0.64 [0.53-0.73] | 1.00 [0.95-1.00] |
| MP3 64 kbps, then noise 20 dB | 0.97 [0.91-0.99] | 0.16 [0.10-0.26] | 0.33 [0.23-0.43] | 1.00 [0.95-1.00] |
| time stretch 1.05x, then noise 30 dB | 0.00 [0.00-0.05] | 0.84 [0.74-0.90] | 0.21 [0.14-0.31] | 0.00 [0.00-0.05] |
| pitch +0.5 semitone, then MP3 128 kbps | 0.00 [0.00-0.05] | 0.00 [0.00-0.05] | 0.00 [0.00-0.05] | 0.00 [0.00-0.05] |

- audiowmark keeps its single-attack behaviour in chains: compression plus filtering or noise is survived, anything with a time or pitch change is not.
- For WavMark the chains are harder than each attack alone: MP3 64 kbps alone 0.91 and noise 20 dB alone 0.78, but the chain gives 0.16. Time stretch with noise is still survived (0.84).
- AudioSeal gives the same rates as for the harder single attack (for example 0.33 for MP3 64 kbps + noise 20 dB, noise 20 dB alone 0.33); its detector fires on both compression chains in every track and on neither chain with a time or pitch change.

### Overwrite with a second message

The watermarked track is watermarked again with a second message `5a3c` by the same method (`results/audiowmark_overwrite.csv`, `results/wavmark_extra_attacks.csv`, `results/audioseal_combo.csv`, plots `plots/final/audiowmark_overwrite*.png`).

| | audiowmark | WavMark | AudioSeal |
|---|---|---|---|
| original message before overwrite | 1.00 [0.95-1.00] | - | - |
| original message after overwrite | 0.45 [0.35-0.56] | 0.00 [0.00-0.05] | 0.00 [0.00-0.05] |
| second message after overwrite | 0.55 [0.44-0.65] | 0.94 [0.86-0.97] | 0.21 [0.14-0.31] |
| AudioSeal detector after overwrite | - | - | 1.00 [0.95-1.00] |

- audiowmark: in every track exactly one of the two messages is read (36 the original, 44 the second, never both, never none). By genre the original survives in 1 to 6 of 10 tracks (`results/audiowmark_overwrite_genres.csv`); with 10 tracks per genre this is not a genre effect we can claim.
- WavMark: the second message replaces the first in 75 of 80 tracks; the original is never read.
- AudioSeal: the original message is never read and the second only in 17 of 80 tracks (mean 4 and 12 of 16 bits), but the detector fires in every track: it shows that some mark is present, not whose.
- `5a3c` is the bitwise complement of `a5c3`, so the two bit accuracies of one decode always sum to 1. This is the hardest case for the original message.
- So for all three methods a second embedding can remove or replace the first mark, which matters for provenance use.

### Noise follow-up (audiowmark)

The main run uses one noise seed (42). Notebook 06 repeats noise at 20 and 10 dB with seeds 1-5 on all 80 tracks (`results/audiowmark_noise_seeds.csv`).

- At 10 dB the seeds give 59 to 65 of 80 tracks (main run: 64). 56 tracks read the message with every seed, 11 with none, 13 depend on the seed.
- At 20 dB the same two tracks (615 and 1482) fail with every seed.
- Tracks with a weaker watermark fail more: Spearman correlation between embedding SNR and the number of seeds read at 10 dB is -0.72; the 11 tracks that never read it have mean embedding SNR 37.0 dB, the 56 that always read it 29.2 dB. Together with the strength sweep (a stronger embedding raises detection at 10 dB from 0.80 to 0.96) this points to embedding strength as the main factor.
- Of the track features we checked (RMS, spectral centroid, spectral flatness), only the spectral centroid correlates with the result (0.40). Several correlations were tested, so this is an observation, not a finding. Genre means differ (Electronic 2.6 of 5 seeds, Experimental 4.5), but with 10 tracks per genre this is preliminary.

### Sanity checks (audiowmark)

- **Identity attacks** (`results/audiowmark_identity.csv`, 10 tracks): speed 1.0x, stretch 1.0x, pitch 0, gain 0 dB and no attack all read the message in 10 of 10 tracks, so the attack code alone does not damage the mark.
- **False positives under attack** (`results/audiowmark_false_positives.csv`): unwatermarked tracks after MP3 32 kbps, speed 0.9x, pitch +1 st, time stretch 1.05x and noise 10 dB; the decoder found no message in any of the 400 cases.

### Plots

`plots/midterm/`: comparison of the three methods, heatmap, per-method attack plots, genres, noise, unwatermarked controls.
`plots/final/`: `robustness_vs_snr.png` (three methods), `audiowmark_robustness_vs_snr.png`, `audiowmark_strength.png`, `audiowmark_tolerance.png`, `audiowmark_combined.png`, `audiowmark_overwrite.png`, `audiowmark_overwrite_genres.png`.

## Limitations

- 80 tracks (10 per genre, the first by `track_id`, not random), 30-s clips, source files already mp3 decoded to WAV. Genre-level conclusions are preliminary.
- One message; the main tables use each method's default strength, so the methods are not at equal audio quality. The strength sweeps cover all three methods on the same 5 conditions, with 4 strengths per method.
- SNR measures how much the signal changed, not how audible the change is. We ran no listening tests.
- Some extended audiowmark experiments use fewer tracks: identity and speed/stretch tolerance 10 tracks, `--detect-speed` tolerance 5 tracks.
- EnCodec was run with one model (24 kHz); no other neural codec was tested.

## What did not work and open questions

- **Pitch shift breaks every method we tested**, already at 0.1 semitone for WavMark and AudioSeal and 0.25 semitone for audiowmark. `--detect-speed` does not fix it. We did not find a setup where any method survives a pitch shift of 1 semitone, and we did not build our own approach for it (optional in the proposal).
- **EnCodec removes the audiowmark and WavMark marks at every bitrate**, even 24 kbps. We did not find out why.
- **AudioSeal reads the 16-bit message in only 64% of tracks with no attack**, while its own detector finds the watermark in 100%. We do not know why crop to 50% reads the message more often (0.84) than no attack.
- **WavMark behaves unevenly under speed:** 0.85 at 0.9x, 0.00 at 0.95x and 1.05x, 0.84 at 1.1x. Not investigated.
- **WavMark was slow and needed several runs.** The free Colab GPU quota ran out, so runs were split between team members and run on CPU. The WavMark wrapper changed along the way (the watermark residual is now added to the original, so content above 8 kHz is kept); the CSV in the repository is from the final version.
- **Result formats drifted between team members** (for example `0.9` instead of `0.9x`, `bit_acc = 0.0` instead of an empty value), and each of us first had a separate run script. We fixed this with `scripts/fix_audiowmark_labels.py` and the shared `run_benchmark.py`, but the fixes came late.
- **Setup is fragile.** audiowmark must be built from source and is tested only on Linux (Colab). The audiowmark EnCodec run took about 80 s per track on a Colab CPU, `--detect-speed` about 35 s per track, AudioSeal on CPU about 36 s per track.
- **Results lived in two places.** The extended audiowmark experiments ran in Colab with results on Google Drive and were synced to GitHub by hand (notebook 07), which is why the README lagged behind the results for a while.

## Quick start

audiowmark must be installed separately (https://github.com/swesterfeld/audiowmark, GPL, used as an external program). The pipeline was tested on Linux (Google Colab).

```bash
git clone https://github.com/bohda6na/music-watermark-benchmark.git
cd music-watermark-benchmark
pip install -r requirements.txt          # + requirements-audioseal.txt or requirements-wavmark.txt
```

1. **Get the audio.** Notebook [`notebooks/01_setup_data_fixes.ipynb`](notebooks/01_setup_data_fixes.ipynb) (Colab) downloads FMA-small and converts the 80 selected tracks to mono 44.1 kHz WAV. Any folder with `000002.wav` or `2.wav` style names works as `--wav-dir`; `--fma-dir <fma_small>` decodes the original mp3 files instead.
2. **Run the main benchmark**, one command per method. All methods share the same loop and attack list (`attacks.all_attacks()`); each run is resumable and writes `results/results_<method>.csv`:

```bash
python -m scripts.run_benchmark --method audiowmark --wav-dir <wav-folder> --neural   # --neural adds EnCodec
python -m scripts.run_benchmark --method audioseal  --wav-dir <wav-folder> --neural
python -m scripts.run_benchmark --method wavmark    --wav-dir <wav-folder> --neural
```

Add `--limit 2` for a quick test.

3. **Compare the methods** (needs only the CSV files, no audio). This reads every `results/results_*.csv` and writes `results/summary/comparison.md`, `by_attack.csv` and `by_genre.csv`:

```bash
python -m scripts.compare_methods
python scripts/summarize_results.py results/results_audiowmark.csv    # checks of one file; or: make reproduce
```

4. **Extended experiments.** audiowmark: notebooks 02-09 in Colab, in this order: 01-06, then 08 and 09, then 07 (summary, Wilson intervals, genre tables, file checks). Every notebook saves after each track and continues where it stopped. WavMark:

```bash
python scripts/run_wavmark_strength.py --limit 80 --seconds 30
python -m scripts.run_wavmark_extra_attacks --limit 80 --seconds 30 --attacks pitch,combined,overwrite
```

AudioSeal (about 50 min on a laptop GPU for all of them):

```bash
python -m scripts.run_benchmark --method audioseal --wav-dir <wav-folder> --no-negative --attacks pitch --pitch-fine \
    --params=-0.5st --params=-0.25st --params=-0.1st --params +0.1st +0.25st +0.5st --out results/audioseal_pitchfine.csv
python -m scripts.run_benchmark --method audioseal --wav-dir <wav-folder> --no-negative \
    --attacks combo --combined --overwrite --out results/audioseal_combo.csv
python -m scripts.run_benchmark --method audioseal --wav-dir <wav-folder> --strength 0.5 \
    --attacks none mp3 gaussian_noise lowpass --params - 32kbps snr_db=20 snr_db=10 cutoff=3000   # -> results/audioseal_strength_s0.5.csv
python -m scripts.plot_robustness_vs_snr     # plots/final/robustness_vs_snr.png
```

5. **Interactive demo** (Upload, Embed, Attack, Detect, Results) on any track, with the same wrappers and attacks as the benchmark:

```bash
pip install -r requirements-demo.txt
python -m demo.app    # http://127.0.0.1:7860
```

AudioSeal details: [`docs/audioseal.md`](docs/audioseal.md). It runs on an NVIDIA GPU automatically if the CUDA build of torch is installed (see `requirements-audioseal.txt`): about 6 s per track on an RTX 4060 Laptop, about 36 s on CPU.

| Notebook | What it does | Output |
|---|---|---|
| 01_setup_data_fixes | Colab setup, audiowmark build, FMA download and WAV conversion, config and tests | WAV files on Drive |
| 02_speed_rerun | Reruns audiowmark speed rows with the current `resample_poly` code | `results_audiowmark.csv` (speed rows) |
| 03_detect_speed | `--detect-speed` at all four speeds + control, 80 tracks | `results_audiowmark_detect_speed.csv` |
| 04_identity_tolerance | Identity attacks; fine pitch, speed and stretch tolerance | `audiowmark_identity.csv`, `audiowmark_tolerance*.csv` |
| 05_strength_sweep | `--strength` 5 / 10 / 15 / 20 under 5 conditions | `audiowmark_strength*.csv` |
| 06_noise_genres_fp | Noise seeds, embedding SNR and track features, genres, false positives under attack | `audiowmark_noise_seeds.csv`, `audiowmark_track_features.csv`, `audiowmark_false_positives.csv` |
| 07_summary | Wilson intervals, method x attack x genre table, row-count checks, plots | `audiowmark_wilson.csv`, `method_attack_genre*.csv`, `plots/final/` |
| 08_combined_attacks | Four attack chains | `audiowmark_combined.csv` |
| 09_overwrite_test | Second message on top of the first | `audiowmark_overwrite*.csv` |

## Development

```bash
pip install -r requirements-dev.txt
flake8 .          # style check, settings in setup.cfg
pytest -q tests   # 65 tests: metrics and threshold, shared helpers, compression, time/dynamics, noise/filtering attacks, demo helpers
```

CI (`.github/workflows/test.yml`) runs flake8 and pytest on every push to `main` and on every pull request. `.github/workflows/lint.yml` additionally runs `black --check` and `isort --check`. The tests use synthetic signals and do not need audio files or the watermarking models.

## Repository structure

```
.
├── attacks/          # compression, time_dynamics, noise_filtering, combined; all_attacks() in __init__.py
├── methods/          # wrappers for audiowmark, AudioSeal, WavMark; registry.py (load_method)
├── scripts/          # run_benchmark.py (all methods), compare_methods.py, summarize_results.py,
│                     # WavMark extra experiments, common.py (message, SNR, bit accuracy)
├── demo/             # Gradio demo: app.py, results_tab.py, benchmark_data.py
├── notebooks/        # 01-09: setup and extended audiowmark experiments (Colab)
├── tests/            # pytest: metrics, shared helpers, attacks, demo
├── data/             # selected_80.csv and data card (audio is not committed)
├── results/          # CSV results, summary/ (comparison tables); described in results/README.md
├── plots/            # midterm/ (three-method comparison), final/ (extended experiments)
├── docs/             # report/results.md (results section), metrics, classical methods review, AudioSeal notes, proposal, poster, slides
├── config/           # default.yaml: dataset, message, threshold, attack parameters
└── .github/workflows # test.yml (flake8 + pytest), lint.yml (black, isort)
```

## Reproducibility

- One fixed 16-bit message for all methods (`MESSAGE` in `scripts/common.py`, `a5c3`); the overwrite experiments use a second message `5a3c` (`attacks/combined.py`).
- Detection criterion: bit accuracy at least 14/16 (see `docs/metrics.md`); a random match has probability 0.21%.
- The track selection is deterministic (first 10 tracks per genre by `track_id`), so every team member uses the same 80 tracks.
- Main result files are CSV with the columns `method, attack, params, genre, track_id, detected, snr, bit_acc, detect_prob`. Extended experiments have their own files (`audiowmark_*.csv`, `wavmark_*.csv`, `audioseal_*.csv`) and are deliberately not named `results_*.csv`, so `compare_methods.py` does not treat them as a method.
- All audiowmark speed rows come from the current `resample_poly` code (rerun in notebook 02; the numbers did not change).
- Gaussian noise uses seed 42 in the main run; notebook 06 repeats it with seeds 1-5.
- Rates and intervals in this README can be recomputed from the CSV files without audio (`scripts/compare_methods.py`, notebook 07).

## AI usage

| Tool | Used for | How the result was checked |
|---|---|---|
| Claude | Review of the repository state, finding leftovers from the project template, rewriting the README and fixing `requirements.txt`, `pyproject.toml`, `scripts/summarize_results.py` | Read the diff; ran `scripts/summarize_results.py` on `results/results_audiowmark.csv` and compared with the tables |
| Claude | Drafting the audiowmark notebooks, the time and dynamics attack code, the compression runs for audiowmark and the resumable run scripts | Ran everything in Google Colab on all 80 tracks; checked each CSV (rows per track, duplicates, identical SNR per track, control rows); identity attacks must read the message |
| Claude | Reading the shared pipeline, checking teammates' CSV files for completeness and format | Teammates' files were checked against the shared column format and the expected number of rows per track |
| Claude | AudioSeal strength option, `scripts/plot_robustness_vs_snr.py`, tests for compression and `scripts/common.py`, the AudioSeal extended runs, a draft of `docs/report/results.md` | One-track smoke run before the 80-track runs; every new CSV checked for 80 tracks and no errors; plot numbers compared with the main table; report numbers recomputed from the CSV files; flake8 and pytest pass |
| Claude | Updating this README, `results/README.md` and the docs after the extended experiments | Every number recomputed with pandas from the CSV files in `results/` and compared with the output of notebook 07 |

## Contribution statement

| Member | Contribution | Responsible for |
|---|---|---|
| Iryna Svyrydenko | 33.3% | AudioSeal wrapper and runs, compression attacks, demo app, RAW-Bench review, shared helpers (`scripts/common.py`) |
| Lili Alania | 33.3% | WavMark wrapper, runs and extra experiments, noise and filtering attacks, AudioMarkBench review |
| Bohdana Zubrytska | 33.3% | audiowmark, time and dynamics attacks, metrics and thresholds, extended audiowmark experiments (notebooks 01-09), statistical analysis, tests and CI, classical methods review, data card, repository structure, this README |

All members agree with this distribution.

## License and citation

| | License | Notes |
|---|---|---|
| Code (this repo) | MIT, see [`LICENSE`](LICENSE) | Free to reuse |
| Data | FMA metadata CC BY 4.0; audio under licences chosen by each artist | Not MIT. Non-commercial research use, no redistribution. See [`data/README.md`](data/README.md) |
| audiowmark | GPL | Run as an external program, its code is not included |
| Text / poster / slides | CC BY 4.0 (recommended) | |

Dataset: M. Defferrard et al., "FMA: A Dataset For Music Analysis", ISMIR 2017.

## Acknowledgments

Built from [`ucu-ai-course/project-template`](https://github.com/ucu-ai-course/project-template). Thanks to the course instructors and our mentor.
