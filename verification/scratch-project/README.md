# Project

## Dataset

- File: `data/sample.csv`
- Target column: `default`
- Rows / columns: fill in after loading the data
- Where the data came from: fill in — who collected it, when, and how

## Leakage sanity check

Before training any model, run `notebooks/leakage_sanity_check.ipynb` (or the
`leakage-scout` audit) on the dataset and record the findings here:

- HIGH flags:
- CHECK flags and the decision made for each:
- Columns removed before training, and why:

No column is dropped silently. Every removal is listed above with its reason.

## Layout

- `data/` — dataset files (not committed by default; see `.gitignore`)
- `src/` — project code
- `notebooks/` — exploration and the leakage sanity check

## Honesty note

A high correlation is a flag, not proof of leakage. Leakage means a column
would not be available at prediction time, or was recorded after — or from —
the outcome. That judgement needs a human who knows how the data was collected.
