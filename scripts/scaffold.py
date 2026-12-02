#!/usr/bin/env python3
import argparse
import json
import os
import sys

MIT = """MIT License

Copyright (c) <year> <copyright holders>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

GITIGNORE = """__pycache__/
*.py[cod]
.venv/
venv/
.ipynb_checkpoints/
data/*.csv
data/*.xlsx
data/*.parquet
!data/.gitkeep
.DS_Store
"""

NOTEBOOK_CODE_LOAD = """import pandas as pd

CSV_PATH = "../data/<your-dataset.csv>"
TARGET = "<target-column>"

df = pd.read_csv(CSV_PATH)
print(df.shape)
df.head()"""

NOTEBOOK_CODE_CHECKS = """flags = []

target = df[TARGET]
features = [c for c in df.columns if c != TARGET]

if target.dtype.kind in "biufc":
    for c in features:
        if df[c].dtype.kind in "biufc":
            r = df[c].corr(target)
            if abs(r) > 0.9:
                flags.append(f"HIGH: '{c}' correlation with target is {r:.3f} — likely leakage")
            elif abs(r) > 0.7:
                flags.append(f"CHECK: '{c}' correlation with target is {r:.3f} — confirm it exists at prediction time")

seen = {}
for c in features:
    key = tuple(df[c].astype(str))
    if key in seen:
        flags.append(f"CHECK: '{c}' exactly duplicates '{seen[key]}'")
    seen[key] = c

dup_rows = int(df.duplicated().sum())
if dup_rows:
    flags.append(f"CHECK: {dup_rows} duplicate rows — they can straddle the train/test split")

for c in features:
    vals = df[c].dropna()
    id_shaped = df[c].dtype == object or "id" in c.lower().split("_") or "uuid" in c.lower().split("_")
    if len(vals) > 1 and vals.nunique() == len(vals) and id_shaped:
        flags.append(f"CHECK: '{c}' looks like an ID column (all values unique) — remove from features")
    if vals.nunique() <= 1:
        flags.append(f"INFO: '{c}' is constant — no signal")
    miss = df[c].isna().mean() * 100
    if miss >= 20:
        flags.append(f"CHECK: '{c}' is {miss:.1f}% missing — check whether missingness tracks the target")

print("Target balance:")
print(target.value_counts(normalize=True).round(3))"""

NOTEBOOK_CODE_VERDICT = """if flags:
    print("FINDINGS:")
    for f in flags:
        print(" -", f)
else:
    print("No flags from these checks.")

print()
print("Verdict: a flag is not proof of leakage. Leakage means the column would")
print("not exist at prediction time, or was recorded after the outcome.")
print("Decide column by column, and write the decision down — never drop silently.")"""


def notebook_json(dataset, target):
    load_code = NOTEBOOK_CODE_LOAD.replace("<your-dataset.csv>", dataset).replace("<target-column>", target)

    def md(src):
        return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)}

    def code(src):
        return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": src.splitlines(True)}

    nb = {
        "cells": [
            md("# Leakage Sanity Check\n\nRun this before training anything. It checks the dataset for the most common leakage traps and prints a plain-language verdict.\n"),
            code(load_code),
            md("## Checks\n\nCorrelation with the target, duplicate columns, duplicate rows, ID-like columns, constant columns, heavy missingness, and target balance.\n"),
            code(NOTEBOOK_CODE_CHECKS),
            md("## Verdict\n"),
            code(NOTEBOOK_CODE_VERDICT),
        ],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "version": "3"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    return json.dumps(nb, indent=1)


def main():
    ap = argparse.ArgumentParser(description="Scaffold a beginner ML project repo with a leakage sanity check built in.")
    ap.add_argument("project_dir")
    ap.add_argument("--dataset", default="<your-dataset.csv>")
    ap.add_argument("--target", default="<target-column>")
    args = ap.parse_args()

    root = args.project_dir
    if os.path.exists(root) and os.listdir(root):
        print(f"ERROR: {root} already exists and is not empty. Pick a new folder so nothing is overwritten.")
        return 1

    for sub in ("data", "src", "notebooks"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)

    readme = f"""# Project

## Dataset

- File: `data/{args.dataset}`
- Target column: `{args.target}`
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
"""
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)
    with open(os.path.join(root, "LICENSE"), "w", encoding="utf-8") as f:
        f.write(MIT)
    with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write(GITIGNORE)
    for sub in ("data", "src", "notebooks"):
        with open(os.path.join(root, sub, ".gitkeep"), "w", encoding="utf-8") as f:
            f.write("")
    with open(os.path.join(root, "notebooks", "leakage_sanity_check.ipynb"), "w", encoding="utf-8") as f:
        f.write(notebook_json(args.dataset, args.target))

    print(f"Scaffolded project in {root}/")
    print("  README.md  LICENSE  .gitignore")
    print("  data/  src/  notebooks/leakage_sanity_check.ipynb")
    print(f"  Dataset placeholder: data/{args.dataset}   Target placeholder: {args.target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
