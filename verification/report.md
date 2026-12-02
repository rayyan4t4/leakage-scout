# Leakage Audit — sample.csv

Target column: `default`

## Dataset at a glance

- Rows: 300
- Columns: 8 (7 features + target)

Target balance:

- `0`: 188 rows (62.7%)
- `1`: 112 rows (37.3%)

Missing values by column:

- `customer_id`: 0.0% missing
- `age`: 0.0% missing
- `income`: 0.0% missing
- `income_copy`: 0.0% missing
- `years_employed`: 0.0% missing
- `credit_score`: 0.0% missing
- `approved_limit`: 0.0% missing
- `default`: 0.0% missing

## Findings (ranked, most serious first)

### 1. [HIGH] 'approved_limit' is almost perfectly correlated with the target (r = 0.999)

|correlation| = 0.999, above the 0.9 high-risk line.

**Why it matters:** A feature that tracks the target this closely usually knows the answer in advance — for example a column that is only filled in after the outcome is decided. A model trained on it looks brilliant offline and fails on new data where that column does not exist yet.

**What to do:** Investigate where this column comes from and when it is recorded. If it is only known after the outcome, remove it before training — and say so in your report. Do not drop it silently.

### 2. [CHECK] 'income_copy' is an exact duplicate of 'income'

Every value in the two columns is identical.

**Why it matters:** Duplicate columns add no information, double-count one signal, and often mean a copy-paste error in how the dataset was built.

**What to do:** Keep one of 'income' / 'income_copy' and remove the other before training — and note the removal in your report.

### 3. [CHECK] 'customer_id' looks like an ID column (every value is unique)

300 values, all different.

**Why it matters:** An ID identifies a row; it is not a pattern a model can learn from. Left in, it can let the model memorise rows instead of learning, and it often encodes row order or signup order.

**What to do:** Remove ID-like columns from the features before training. Keep them only as a row reference outside the model.

## Honesty note

A high correlation is a flag, not proof of leakage. Some features are legitimately strong predictors. Leakage means the feature would not be available at prediction time, or was recorded after — or from — the outcome. Only someone who knows how the data was collected can make that final call. This report tells you where to look and what to ask; it does not decide for you.

No column was dropped or changed by this audit. Any removal is your decision, and it should be written down in your project report.
