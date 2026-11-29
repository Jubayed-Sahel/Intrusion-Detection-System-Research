"""Recompute the 2026-11-29 audit claims from committed artifacts.

Standard library only; needs no raw data, fitted models or virtual environment.
Run from the repository root:  python verify_audit_claims_20261129.py
Each check prints the numbers behind the claim and PASS when the claim holds.
See AUDIT_FINDINGS_20261129.md for interpretation.
"""
from __future__ import annotations

import csv
import json
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
failures: list[str] = []


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def rows(path: str):
    with (ROOT / path).open(newline="", encoding="utf-8") as handle:
        yield from csv.DictReader(handle)


def check(name: str, ok: bool) -> None:
    print(f"  -> {'PASS' if ok else 'FAIL'}: {name}\n")
    if not ok:
        failures.append(name)


genis = load("outputs/recent2025/run_manifest.json")["sources"]["GeNIS2025"]

# Claim 1a: raw GeNIS benign traffic is ~10% and spread over every scenario file.
raw = genis["source_label_counts"]
total_raw = sum(raw.values())
print("[1a] Raw GeNIS label counts:", raw)
print(f"     benign share of raw rows: {raw['benign'] / total_raw:.2%}")
check("raw benign share is about 10%", 0.08 < raw["benign"] / total_raw < 0.12)

# Claim 1b: after the FlowID purge, training-scale samples are almost benign-free.
print("[1b] Training-scale samples (outputs/training_scale/metrics.csv)")
print("     fold  train_rows  benign_in_train  benign_share  benign_in_heldout_file")
worst = 0.0
scale_rows = []
for row in rows("outputs/training_scale/metrics.csv"):
    if row["model"] != "random_forest":
        continue
    train = int(row["train_rows"])
    benign = train - int(row["train_attacks"])
    scale_rows.append(row)
    worst = max(worst, benign / train)
    print(f"     {row['fold']:>4}  {train:>10}  {benign:>15}  {benign / train:>11.3%}  {row['benign']:>22}")
check("every training-scale sample is <0.2% benign (raw files are ~10%)", worst < 0.002)
expected_scale = {(str(fold), str(size)) for fold in range(1, 9) for size in (10000, 40000, 160000)}
check("all 24 unique RF fold/size samples are present",
      len(scale_rows) == 24 and {(r["fold"], r["train_rows"]) for r in scale_rows} == expected_scale)
check("benign training counts range from 2 to 155",
      min(int(r["train_rows"]) - int(r["train_attacks"]) for r in scale_rows) == 2 and
      max(int(r["train_rows"]) - int(r["train_attacks"]) for r in scale_rows) == 155)
expected_false_alarms = {"1": [40466, 40428, 40426], "2": [41886, 41886, 41886]}
for fold, expected in expected_false_alarms.items():
    selected = sorted((r for r in scale_rows if r["fold"] == fold), key=lambda r: int(r["train_rows"]))
    actual = [int(r["false_alarms"]) for r in selected]
    print(f"     fold {fold} RF false alarms by increasing training size: {actual}")
    check(f"fold {fold} false-alarm counts match the audit", actual == expected)

# Claim 1c: rows purged in the capped source holdout are almost all benign.
print("[1c] Capped source holdout: sampled - test - train per label (= purged rows)")
sampled = genis["sampled_label_counts"]
lowest_share = 1.0
for fold in range(1, 9):
    audit = load(f"outputs/source_holdout_20261108/folds/GeNIS2025_fold{fold:02d}/split_audit.json")
    train, test = audit["raw_train_label_support"], audit["raw_test_label_support"]
    removed = {label: sampled[label] - train.get(label, 0) - test.get(label, 0) for label in sampled}
    assert sum(removed.values()) == audit["purged_train_rows"], fold
    share = removed["benign"] / audit["purged_train_rows"]
    lowest_share = min(lowest_share, share)
    benign_left = train.get("benign", 0)
    print(f"     fold {fold}: purged={audit['purged_train_rows']}  benign share of purged={share:.2%}  "
          f"benign kept in train={benign_left} of {sampled['benign'] - test.get('benign', 0)}  per label={removed}")
check(">=99% of purged rows are benign in every fold", lowest_share >= 0.99)

# Claim 1d: uncapped key-match exclusion in scenario 6 removes only benign rows.
uncapped = load("outputs/extended_validation_20261108/uncapped_GeNIS2025/GeNIS2025_6.json")
coverage = uncapped["coverage"][0]
result = next(r for r in uncapped["results"] if r["task"] == "binary")
scale6 = next(r for r in rows("outputs/training_scale/metrics.csv") if r["fold"] == "6")
raw_attacks, raw_benign = int(scale6["attacks"]), int(scale6["benign"])
print(f"[1d] Scenario 6 raw: {raw_attacks} attacks, {raw_benign} benign; "
      f"group_excluded={coverage['group_excluded']}; eligible: {result['attacks']} attacks, {result['benign']} benign")
check("all excluded scenario-6 rows are benign",
      result["attacks"] == raw_attacks and raw_benign - result["benign"] == coverage["group_excluded"])

# Claim 2: scenarios 3, 4 and 5 are near-identical in size and attack count.
print("[2] GeNIS scenario files (rows, attacks)")
attacks = {int(r["fold"]): int(r["attacks"]) for r in rows("outputs/training_scale/metrics.csv")}
for index, member in enumerate(genis["source_files"], start=1):
    print(f"     scenario {index}: rows={member['parsed_rows']:>7}  attacks={attacks[index]:>7}")
sizes = [genis["source_files"][i]["parsed_rows"] for i in (2, 3, 4)]
check("scenarios 3-5 differ by <=10 rows and 3/4 share an attack count",
      max(sizes) - min(sizes) <= 10 and attacks[3] == attacks[4])

# Claim 3 concerns the manuscript audited at ed9d49d, not its later corrections.
tex = subprocess.check_output(
    ['git', 'show', 'ed9d49d:paper/journal/main.tex'], cwd=ROOT,
).decode('utf-8')
snapshot_available = subprocess.run(
    ["git", "rev-parse", "--verify", "dc61046^{commit}"], cwd=ROOT, capture_output=True,
).returncode == 0
check("cited snapshot commit is available for inspection", snapshot_available)
present = subprocess.run(
    ["git", "cat-file", "-e", "dc61046:outputs/masking_budget_20261129/contrasts.csv"],
    cwd=ROOT, capture_output=True,
).returncode == 0
print(f"[3] Historical ed9d49d main.tex cites dc61046: {'dc61046' in tex}; Table XVII data present at dc61046: {present}")
check("manuscript cites a snapshot that lacks the Table XVII evidence",
      snapshot_available and "dc61046" in tex and not present)

# Claim 4: explanation cohorts contain almost no misclassified records.
print("[4] Misclassified records per 100-record TreeSHAP explanation cohort")
seen, errors, cohort_sizes = set(), defaultdict(int), defaultdict(int)
for row in rows("outputs/recent2025/fidelity.csv"):
    if row["explainer"] != "TreeSHAP":
        continue
    key = (row["dataset"], row["task"], row["model"], row["model_seed"])
    record = (*key, row["explanation_id"])
    if record in seen:
        continue
    seen.add(record)
    cohort_sizes[key] += 1
    errors[key] += row["correct"] == "0"
for key, count in sorted(errors.items()):
    print(f"     {' '.join(key)}: {count}")
check("no cohort has more than 2 misclassified records", max(errors.values()) <= 2)
expected_contexts = {(dataset, task, model, seed)
                     for dataset in ("GeNIS2025", "Gotham2025")
                     for task in ("binary", "multiclass")
                     for model in ("random_forest", "xgboost")
                     for seed in ("42", "52", "62")}
check("all 24 explanation contexts contain exactly 100 unique records",
      set(cohort_sizes) == expected_contexts and all(n == 100 for n in cohort_sizes.values()))

print(f"{len(failures)} claim(s) failed" if failures else "All audit claims reproduced.")
raise SystemExit(1 if failures else 0)
