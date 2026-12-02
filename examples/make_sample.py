#!/usr/bin/env python3
import csv
import random
import sys

random.seed(42)

out = sys.argv[1] if len(sys.argv) > 1 else "sample.csv"
rows = []
for i in range(300):
    age = random.randint(21, 65)
    income = random.randint(20000, 150000)
    years_employed = round(random.uniform(0, 30), 1)
    credit_score = random.randint(350, 850)
    default = 1 if random.random() < 0.30 else 0
    if credit_score < 500:
        default = 1 if random.random() < 0.6 else default
    approved_limit = default * 1000 + random.gauss(0, 25)
    rows.append({
        "customer_id": f"CUST-{10000 + i}",
        "age": age,
        "income": income,
        "income_copy": income,
        "years_employed": years_employed,
        "credit_score": credit_score,
        "approved_limit": round(approved_limit, 2),
        "default": default,
    })

fields = ["customer_id", "age", "income", "income_copy", "years_employed", "credit_score", "approved_limit", "default"]
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} rows to {out}")
print("Planted on purpose: 'approved_limit' leaks the target, 'customer_id' is an ID column, 'income_copy' duplicates 'income'.")
