# Leakage Scout

An agent skill that runs a complete first leakage sanity check on a CSV dataset — and hands you the deliverable, not just a list of warnings.

## The problem

Data leakage is the most common cause of models that ace offline tests and fail in production. A column that quietly contains the answer — recorded after the outcome, derived from the target, or copied from it — makes every metric look brilliant in the notebook and meaningless on new data. Beginners hit this first and spot it last, because nothing errors: the model trains fine, the score is great, and the failure only shows up after deployment.

## What you get

In one agent run, Leakage Scout produces three things:

1. **A project scaffold** — a ready repo with `README.md`, MIT `LICENSE`, `.gitignore`, `data/`, `src/`, and a `notebooks/leakage_sanity_check.ipynb` that re-runs the same checks inside the project.
2. **A leakage audit** of your CSV against a target column you name: per-feature correlation with the target (HIGH above 0.9, CHECK above 0.7), a feature identical to the target, exact duplicate columns, duplicate rows, ID-like columns, constant columns, heavy missingness, and target class balance.
3. **A mentor-ready report** (`report.md`) in plain language — ranked findings, each with *why it matters* and *what to do* — plus an agent explanation you can act on without an ML background.

Two rules are built in: **no column is ever dropped silently** (every flag is explained and every removal is the user's recorded decision), and **correlation is a flag, not proof** — leakage means the value would not exist at prediction time, and the report says so.

## How this is better than leaklint, leaklens and deepchecks

Those are good tools — for engineers. They are libraries: you install them, write code around them, and interpret programmatic output yourself.

Leakage Scout is built for the person doing this for the first time:

- **Deliverable-shaped, not library-shaped.** You finish with a repo, an audit and a written report you can hand to a mentor or attach to an assignment — not a notebook full of check objects.
- **Beginner language throughout.** Findings are explained as "this column knows the answer in advance", not as metric names you have to look up.
- **Scaffold included.** The project structure, the README section for recording leakage decisions, and the re-runnable sanity-check notebook come with it, so the check becomes a habit in the project instead of a one-off.
- **Honest by design.** It flags and explains; it never silently cleans your data, and it never calls a dataset "leakage-free" — a clean run means "no flags from these checks", stated exactly that way.

## Usage

Ask your agent to use the leakage-scout skill, or run the scripts directly:

```bash
# 1. Generate the demo dataset (planted leakage, so you can see a HIGH finding)
python3 examples/make_sample.py sample.csv

# 2. Audit it
python3 scripts/audit_csv.py sample.csv --target default
# -> prints a summary and writes report.md

# 3. Scaffold a project around your real dataset
python3 scripts/scaffold.py my-project --dataset my-data.csv --target label
```

`audit_csv.py` uses pandas when available and falls back to the Python standard library when it is not. It handles binary 0/1 targets directly.

## What the audit checks

| Check | Flag |
|---|---|
| Feature correlation with target | HIGH > 0.9, CHECK > 0.7 |
| Feature identical to the target | HIGH |
| Exact duplicate feature columns | CHECK |
| Duplicate rows | CHECK / INFO |
| ID-like column (every value unique) | CHECK |
| Missing values ≥ 20% in a column | CHECK |
| Constant column | INFO |
| Smallest target class < 10% | CHECK |

## Keywords

data leakage, machine learning, dataset audit, train test split, data science, agent skill
