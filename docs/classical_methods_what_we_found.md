<!-- Replace the section "## What we found" in docs/classical_methods.md with this text.
     Cells marked [TBD] must be filled from the new CSV files before committing. -->

## What we found

Main run (80 tracks, 34 conditions, default strength). audiowmark survives gain, crop,
MP3/AAC, low-pass, high-pass and reverb (1.00), Gaussian noise at 30 dB (1.00) and 20 dB
(0.98); at 10 dB it loses 16 of 80 tracks (0.80). It fails on speed, time stretch and pitch
shift (0.00) and on the EnCodec neural codec at every bitrate (0.00). These failures are
what the desynchronisation argument above predicts for time and pitch; for EnCodec this is
an observation, we did not test the cause.

Re-synchronisation (`--detect-speed`), the one feature of audiowmark that the other two
methods do not have:

| Attack | Without the option | With `--detect-speed` | Tracks |
|---|---|---|---|
| speed 0.9x / 1.1x | 0.00 | 1.00 (no bit errors) | 80 |
| speed 0.95x / 1.05x | 0.00 | [TBD] | [TBD] |
| time stretch | 0.00 | [TBD] | [TBD] |
| pitch shift | 0.00 | [TBD] | [TBD] |
| unwatermarked control | 0.00 | 0.00 | 80 |

Tolerance / finer steps: [TBD: one sentence per experiment, with the CSV name, for example
the smallest pitch shift (in semitones) at which the message is lost, and the strength
setting at which detection changes].

The option is kept out of the main comparison because AudioSeal and WavMark have nothing
equivalent. Details and file names: `results/README.md`.
