# Contributing

How our team of three works in this repository. The goal is that everyone's work is
visible in the commit history, as the course methodology requires.

## Branches

- `main` always works: a fresh clone must run `python -m scripts.compare_methods`
  (needs only the CSV files) and `make reproduce`.
- Work happens on branches: `feat/<name>` (new code), `fix/<name>` (bug fixes),
  `exp/<name>` (experiments that may not work out), `docs/<name>` (text only).
- No direct pushes to `main`.

## Pull requests

Every change to `main` goes through a PR with at least one review from a teammate.
Review is how the others learn what a change does well enough to maintain it. A PR that
adds or changes a results CSV must also say which command produced it (see "Results files").

## Commits

Conventional Commits: `feat:`, `fix:`, `docs:`, `exp:`, `refactor:`, `test:`, `chore:`.
The body explains *why*, not *what*. For `exp:` commits put the result in the body:

```
exp: audiowmark pitch shift in 0.25-semitone steps

Detection falls from 1.00 at 0 st to 0.00 by <value> st on 80 tracks.
File: results/results_audiowmark_pitch_fine.csv
```

| Before | After |
|---|---|
| `update` | `fix: skip rows already in the CSV when resuming a run` |
| `fix bug` | `fix: write empty bit_acc (not 0.0) when WavMark finds no message` |
| `final version` | `docs: update results/README.md with the new runs` |

## Results files

- One CSV per method and experiment, columns `method, attack, params, genre, track_id,
  detected, snr, bit_acc, detect_prob` (see `docs/metrics.md`).
- Use the shared labels (`0.9x`, `-1st`, `+6dB`, `keep50%`, `-`) and an empty `bit_acc`
  when no message is decoded. `scripts/fix_audiowmark_labels.py` exists because this
  drifted once.
- Produce results only with `scripts/run_benchmark.py` so every method gets the same
  attacks. A new attack goes into `attacks/` and `attacks.all_attacks()`.
- After adding a CSV, rerun `python -m scripts.compare_methods` and update
  `results/README.md`.

## Authorship and AI use

- Commits are made by a human under their own name, and that person must be able to
  explain every line. "The AI wrote it" is not an explanation.
- Add an `Assisted-by: CLaude trailer when an AI tool produced a substantial part of a
  change; do not use Gemini for tools. 
- Every tool and use goes into the "AI usage" table in the root README, with how the
  output was checked.
- Contribution should be even across the semester, not fixed in the last week.

## Rhythm

- Plan with GitHub Issues, milestones matching the course dates (midterm 26 Oct,
  poster PDF 10 Dec, final defense). Experiment issues: hypothesis, setup, result, conclusion.

## Access

The instructors and the mentor are collaborators on the repository.
