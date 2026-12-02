# Leakage Scout

## What this skill produces

- One complete beginner deliverable in a single run: a scaffolded project repo, a leakage audit of the dataset, and a plain-language report a student can hand to a mentor as-is.

- The audience is an ML student or intern doing a first leakage sanity check on a CSV dataset, not an experienced engineer wiring a library into a pipeline.

- Existing tools such as leaklint, leaklens and deepchecks are engineer libraries that return programmatic checks. This skill is deliverable-shaped instead: repo, audit and explanation, in beginner language.

## Step 1 — Scaffold the project repo

- Run `scripts/scaffold.py <project-dir>` before touching the data, so the audit lands inside a real project structure: `README.md`, `LICENSE`, `.gitignore`, `data/`, `src/` and `notebooks/leakage_sanity_check.ipynb`.

- Pass `--dataset <file.csv>` and `--target <column>` when they are known, so the scaffolded README names the real dataset and target instead of the placeholders.

- Never scaffold into a folder that already has content. Pick a new folder rather than overwriting the user's existing work.

- Put the dataset CSV in the new project's `data/` folder and keep the original file untouched.

## Step 2 — Run the audit on the dataset

- Run `scripts/audit_csv.py <dataset.csv> --target <column>` with the target column named explicitly by the user. Never guess the target column; ask if it is not named.

- The audit checks, in order of seriousness: per-feature correlation with the target for numeric columns (above 0.9 is HIGH, above 0.7 is CHECK), a feature identical to the target, exact duplicate feature columns, duplicate rows, ID-like columns (every value unique and identifier-shaped — text values or an ID-style name; a continuous numeric measurement being all-unique is normal and is not flagged), constant columns, missing values at or above 20 percent, and target class balance.

- The audit handles a binary 0/1 target directly; correlation against a 0/1 target is expected and valid for flagging.

- The audit writes `report.md` next to where it is run and prints a summary with a verdict line. Treat a nonzero exit or a missing report as a failed run and say what failed.

- If pandas is unavailable the script falls back to the standard library on its own; do not install packages or change the environment to make it run.

## Step 3 — Read the report and explain the findings

- Read the generated `report.md` in full before explaining anything. Explain from the report, not from memory of the run.

- Explain every HIGH and CHECK finding in plain language: what the column is, why it was flagged, and what the student should ask or do next. Use the report's own "why it matters" and "what to do" wording as the base.

- End the explanation with the ranked list: what must be investigated before training, what needs a human decision, and what is informational only.

- Offer the scaffolded `notebooks/leakage_sanity_check.ipynb` as the way to re-run the same checks inside the project later.

## Never silently drop a column

- Never remove, rename or exclude a column from the dataset, a training set or a recommendation without naming the column and the reason out loud.

- When a column looks like leakage, flag it and explain it; the decision to drop it belongs to the user, and the drop is recorded in the project README's leakage section.

- Never edit the user's original CSV. Any cleaned version is a new file with a new name, produced only when the user asks for it.

- If the user decides to keep a flagged column, record that decision and its reason the same way as a removal.

## Honesty rules

- Correlation is a flag, not proof of leakage. Say this every time a correlation finding is explained.

- Leakage has one test: would this value exist at the moment a prediction has to be made, or was it recorded after — or derived from — the outcome? A column that fails that test is leakage however innocent it looks; a strongly correlated column that passes it can be a legitimate predictor.

- A clean audit is not a guarantee. State plainly that these checks cannot see leakage hidden in how or when a column was recorded, and that the user should still walk each column through the prediction-time test.

- Never invent numbers. Every figure in the explanation comes from the generated report; if the report does not contain it, do not state it.

- Report the audit outcome plainly as HIGH flags found, CHECK items pending a decision, or no flags from these checks — never as "the dataset is clean" or "leakage-free".

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Run the audit before any train/test split work; leakage found after modelling usually means the model has to be thrown away.

- When the user has no dataset yet, run `examples/make_sample.py` to generate the planted-leakage sample dataset and audit that, so the user sees what a HIGH finding looks like before trusting the tool on real data.

- For datasets too large to open comfortably, audit a sample of the rows first and say that the findings come from a sample, with the row count named.
