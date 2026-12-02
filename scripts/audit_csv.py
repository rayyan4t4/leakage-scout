#!/usr/bin/env python3
import argparse
import csv
import math
import os
import sys
from collections import Counter


def to_num(v):
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    s = str(v).strip()
    if s == "" or s.lower() in ("nan", "none", "null", "na"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def is_missing(v):
    return to_num(v) is None and (v is None or str(v).strip() == "" or str(v).strip().lower() in ("nan", "none", "null", "na"))


def load(path):
    try:
        import pandas as pd
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        names = [str(c) for c in df.columns]
        cols = {c: df[c].tolist() for c in names}
        return names, cols
    except ImportError:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            names = reader.fieldnames or []
            cols = {c: [] for c in names}
            for row in reader:
                for c in names:
                    cols[c].append(row.get(c, ""))
        return names, cols


def pearson(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pairs) < 3:
        return None
    n = len(pairs)
    mx = sum(p[0] for p in pairs) / n
    my = sum(p[1] for p in pairs) / n
    num = sum((p[0] - mx) * (p[1] - my) for p in pairs)
    dx = math.sqrt(sum((p[0] - mx) ** 2 for p in pairs))
    dy = math.sqrt(sum((p[1] - my) ** 2 for p in pairs))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def main():
    ap = argparse.ArgumentParser(description="Beginner data-leakage audit for a CSV dataset.")
    ap.add_argument("csv_path")
    ap.add_argument("--target", required=True)
    ap.add_argument("--out", default="report.md")
    args = ap.parse_args()

    if not os.path.exists(args.csv_path):
        print(f"ERROR: file not found: {args.csv_path}")
        return 1
    names, cols = load(args.csv_path)
    if args.target not in cols:
        print(f"ERROR: target column '{args.target}' not in CSV. Columns: {', '.join(names)}")
        return 1

    n_rows = len(cols[args.target])
    features = [c for c in names if c != args.target]
    target_raw = cols[args.target]
    target_num = [to_num(v) for v in target_raw]
    present = [(num, raw) for num, raw in zip(target_num, target_raw) if not is_missing(raw)]
    target_numeric = bool(present) and all(num is not None for num, _ in present)

    findings = []

    def add(sev, title, detail, why, what, strength=0.0):
        findings.append({"sev": sev, "title": title, "detail": detail, "why": why, "what": what, "strength": strength})

    corr_results = {}
    if target_numeric:
        for c in features:
            nums = [to_num(v) for v in cols[c]]
            if sum(1 for v in nums if v is not None) < 3:
                continue
            if all(v is None for v in nums):
                continue
            r = pearson(nums, target_num)
            if r is None:
                continue
            corr_results[c] = r
            a = abs(r)
            if a > 0.9:
                add("HIGH", f"'{c}' is almost perfectly correlated with the target (r = {r:.3f})",
                    f"|correlation| = {a:.3f}, above the 0.9 high-risk line.",
                    "A feature that tracks the target this closely usually knows the answer in advance — for example a column that is only filled in after the outcome is decided. A model trained on it looks brilliant offline and fails on new data where that column does not exist yet.",
                    "Investigate where this column comes from and when it is recorded. If it is only known after the outcome, remove it before training — and say so in your report. Do not drop it silently.",
                    strength=a)
            elif a > 0.7:
                add("CHECK", f"'{c}' is strongly correlated with the target (r = {r:.3f})",
                    f"|correlation| = {a:.3f}, above the 0.7 check line.",
                    "Strong correlation can be a genuine signal, but it can also be leakage in disguise — a proxy that is recorded at the same time as, or after, the outcome.",
                    "Ask: would I know this value at the moment I need to make a prediction? If not, treat it as leakage and remove it before training.",
                    strength=a)

    seen = {}
    for c in features:
        key = tuple("" if is_missing(v) else str(v).strip() for v in cols[c])
        if key in seen:
            add("CHECK", f"'{c}' is an exact duplicate of '{seen[key]}'",
                "Every value in the two columns is identical.",
                "Duplicate columns add no information, double-count one signal, and often mean a copy-paste error in how the dataset was built.",
                f"Keep one of '{seen[key]}' / '{c}' and remove the other before training — and note the removal in your report.",
                strength=0.5)
        else:
            seen[key] = c

    target_key = tuple("" if is_missing(v) else str(v).strip() for v in target_raw)
    for c in features:
        key = tuple("" if is_missing(v) else str(v).strip() for v in cols[c])
        if key == target_key:
            add("HIGH", f"'{c}' is identical to the target column",
                "Every value matches the target exactly.",
                "This is the target copied under another name — pure leakage. Any model using it is just reading the answer.",
                "Remove this column before training and flag it clearly in your report.",
                strength=1.0)

    row_keys = [tuple("" if is_missing(cols[c][i]) else str(cols[c][i]).strip() for c in names) for i in range(n_rows)]
    dup_rows = n_rows - len(set(row_keys))
    if dup_rows > 0:
        add("CHECK" if dup_rows / max(n_rows, 1) > 0.01 else "INFO",
            f"{dup_rows} duplicate row(s) found",
            f"{dup_rows} of {n_rows} rows are exact copies of another row.",
            "Duplicate rows can appear in both the train and test sets, which inflates test scores and hides leakage between the split.",
            "Drop exact duplicate rows before splitting, or split first and check that no row appears on both sides.",
            strength=min(dup_rows / max(n_rows, 1), 0.5))

    missing_pct = {}
    for c in names:
        miss = sum(1 for v in cols[c] if is_missing(v))
        missing_pct[c] = (100.0 * miss / n_rows) if n_rows else 0.0

    for c in features:
        vals = [v for v in cols[c] if not is_missing(v)]
        uniq = set(str(v).strip() for v in vals)
        numeric_col = bool(vals) and all(to_num(v) is not None for v in vals)
        name_tokens = [t for t in "".join(ch if ch.isalnum() else " " for ch in c.lower()).split()]
        id_shaped = (not numeric_col) or ("id" in name_tokens) or ("uuid" in name_tokens)
        if len(vals) > 1 and len(uniq) == len(vals) and id_shaped:
            add("CHECK", f"'{c}' looks like an ID column (every value is unique)",
                f"{len(vals)} values, all different.",
                "An ID identifies a row; it is not a pattern a model can learn from. Left in, it can let the model memorise rows instead of learning, and it often encodes row order or signup order.",
                "Remove ID-like columns from the features before training. Keep them only as a row reference outside the model.",
                strength=0.4)
        if len(uniq) <= 1 and len(vals) > 0:
            add("INFO", f"'{c}' is a constant column",
                "It has only one distinct value.",
                "A constant column carries no signal. It is harmless but useless, and it can hint that the dataset was filtered in a way worth understanding.",
                "You can remove it before training — note it in your report rather than dropping it silently.",
                strength=0.1)
        if missing_pct[c] >= 20:
            add("CHECK", f"'{c}' is missing {missing_pct[c]:.1f}% of its values",
                f"{missing_pct[c]:.1f}% missing, above the 20% line.",
                "Heavy missingness can itself leak information: a value may only be recorded when the outcome goes a certain way, so 'missing' becomes a hidden copy of the target.",
                "Check whether missingness lines up with the target before imputing. Report how you handled it.",
                strength=missing_pct[c] / 200.0)

    balance = Counter("" if is_missing(v) else str(v).strip() for v in target_raw)
    balance_lines = []
    minority_share = 1.0
    for label, count in balance.most_common():
        share = count / n_rows if n_rows else 0
        minority_share = min(minority_share, share)
        balance_lines.append(f"- `{label}`: {count} rows ({share * 100:.1f}%)")
    if len(balance) >= 2 and minority_share < 0.10:
        add("CHECK", f"Target '{args.target}' is heavily imbalanced (smallest class {minority_share * 100:.1f}%)",
            "The smallest class is under 10% of the rows.",
            "With a rare target, a model can score high accuracy by always predicting the majority class, and leakage is harder to spot because few positive examples drive the metrics.",
            "Use stratified splits and report per-class metrics (precision/recall), not accuracy alone.",
            strength=0.3)

    order = {"HIGH": 0, "CHECK": 1, "INFO": 2}
    findings.sort(key=lambda f: (order[f["sev"]], -f["strength"]))

    lines = []
    lines.append(f"# Leakage Audit — {os.path.basename(args.csv_path)}")
    lines.append("")
    lines.append(f"Target column: `{args.target}`")
    lines.append("")
    lines.append("## Dataset at a glance")
    lines.append("")
    lines.append(f"- Rows: {n_rows}")
    lines.append(f"- Columns: {len(names)} ({len(features)} features + target)")
    lines.append("")
    lines.append("Target balance:")
    lines.append("")
    lines.extend(balance_lines)
    lines.append("")
    lines.append("Missing values by column:")
    lines.append("")
    for c in names:
        lines.append(f"- `{c}`: {missing_pct[c]:.1f}% missing")
    lines.append("")
    lines.append("## Findings (ranked, most serious first)")
    lines.append("")
    if not findings:
        lines.append("No issues flagged by these checks. That is a good sign — it is not a guarantee. Leakage can also hide in how and when a column was recorded, which no automated check can see.")
    for i, f in enumerate(findings, 1):
        lines.append(f"### {i}. [{f['sev']}] {f['title']}")
        lines.append("")
        lines.append(f["detail"])
        lines.append("")
        lines.append(f"**Why it matters:** {f['why']}")
        lines.append("")
        lines.append(f"**What to do:** {f['what']}")
        lines.append("")
    lines.append("## Honesty note")
    lines.append("")
    lines.append("A high correlation is a flag, not proof of leakage. Some features are legitimately strong predictors. Leakage means the feature would not be available at prediction time, or was recorded after — or from — the outcome. Only someone who knows how the data was collected can make that final call. This report tells you where to look and what to ask; it does not decide for you.")
    lines.append("")
    lines.append("No column was dropped or changed by this audit. Any removal is your decision, and it should be written down in your project report.")
    lines.append("")

    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    highs = sum(1 for f in findings if f["sev"] == "HIGH")
    checks = sum(1 for f in findings if f["sev"] == "CHECK")
    infos = sum(1 for f in findings if f["sev"] == "INFO")
    print(f"Audited {args.csv_path}: {n_rows} rows, {len(names)} columns, target '{args.target}'")
    print(f"Findings: {highs} HIGH, {checks} CHECK, {infos} INFO")
    for i, f in enumerate(findings, 1):
        print(f"  {i}. [{f['sev']}] {f['title']}")
    if highs:
        print("VERDICT: HIGH-risk leakage flags found — investigate before training anything.")
    elif checks:
        print("VERDICT: No HIGH flags, but CHECK items need a human decision before training.")
    else:
        print("VERDICT: No leakage flags from these checks. Still confirm each column would exist at prediction time.")
    print(f"Full report written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
