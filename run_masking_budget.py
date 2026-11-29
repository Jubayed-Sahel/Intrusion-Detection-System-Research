"""Exploratory budget-specific replay; preserves all frozen primary results."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from run_explanation_robustness import group_differences, holm

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs/masking_budget_20261129"
KEYS = ["dataset", "task", "model", "model_seed"]
SEED = 20261129


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(values, seed=SEED):
    values = np.asarray(values, dtype=float)
    if len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("At least two finite connection differences required")
    positive = int(np.sum(values > 1e-12))
    negative = int(np.sum(values < -1e-12))
    rng = np.random.default_rng(seed)
    means = values[rng.integers(0, len(values), size=(2000, len(values)))].mean(axis=1)
    low, high = np.quantile(means, [.025, .975])
    return dict(n_groups=len(values), mean_difference=float(values.mean()),
                median_difference=float(np.median(values)), ci_low=float(low), ci_high=float(high),
                positive_groups=positive, negative_groups=negative,
                tied_groups=len(values) - positive - negative,
                sign_two_sided_p=float(binomtest(positive, positive + negative, .5).pvalue)
                if positive + negative else 1.)


def reconstruct(root=ROOT):
    results = root / "outputs/recent2025"
    manifest = json.loads((results / "run_manifest.json").read_text())
    primary = pd.read_csv(results / "paired_comparisons.csv", float_precision="round_trip")
    config = manifest["config"]
    expected = {(d, t, m, s) for d in config["datasets"] for t in ("binary", "multiclass")
                for m in config["models"] for s in config["explanation_model_seeds"]}
    if primary.duplicated(KEYS).any() or set(primary[KEYS].itertuples(index=False, name=None)) != expected:
        raise ValueError("Incomplete or duplicate primary contexts")
    if config["evaluation"]["fidelity_k"] != [1, 3, 5, 10]:
        raise ValueError("Unexpected masking budgets")
    inputs = {}
    for name in ("run_masking_budget.py", "MASKING_BUDGET_PROTOCOL.md", "run_explanation_robustness.py",
                 "outputs/recent2025/run_manifest.json", "outputs/recent2025/paired_comparisons.csv"):
        inputs[name] = sha(root / name)
    rows, groups = [], []
    for context in primary.sort_values(KEYS).itertuples(index=False):
        identity = {key: getattr(context, key) for key in KEYS}
        relative = "outputs/recent2025/contexts/" + "_".join(str(identity[k]) for k in KEYS) + "/fidelity.csv"
        path = root / relative
        inputs[relative] = sha(path)
        frame = pd.read_csv(path, float_precision="round_trip")
        if any(set(frame[key]) != {value} for key, value in identity.items()):
            raise ValueError(f"Context identity mismatch: {relative}")
        primary_values = group_differences(frame, [1, 3, 5, 10])
        if len(primary_values) != context.n_pairs or not np.isclose(
                primary_values.mean(), context.mean_difference_shap_minus_lime, rtol=0, atol=1e-12):
            raise ValueError(f"Primary endpoint mismatch: {relative}")
        for k in [1, 3, 5, 10]:
            values = group_differences(frame[frame.k.eq(k)], [k]).sort_index()
            if set(values.index) != set(primary_values.index):
                raise ValueError("Budget comparison changed its connection cohort")
            rows.append({**identity, "k": k, **summarize(values)})
            groups.extend({**identity, "k": k, "connection_group": key, "difference": value}
                          for key, value in values.items())
    table = pd.DataFrame(rows)
    table["sign_holm_p_96"] = holm(table.sign_two_sided_p)
    return table, pd.DataFrame(groups), inputs


def summary(table):
    def counts(frame):
        return dict(contrasts=len(frame), positive_means=int(frame.mean_difference.gt(1e-12).sum()),
                    negative_means=int(frame.mean_difference.lt(-1e-12).sum()),
                    positive_pointwise_lower_bounds=int(frame.ci_low.gt(0).sum()),
                    corrected_positive_signs=int(((frame.sign_holm_p_96 < .05) &
                                                 (frame.positive_groups > frame.negative_groups)).sum()),
                    corrected_negative_signs=int(((frame.sign_holm_p_96 < .05) &
                                                 (frame.negative_groups > frame.positive_groups)).sum()))
    return dict(overall=counts(table), by_budget={str(k): counts(t) for k, t in table.groupby("k")})


def verify(root=ROOT):
    directory = root / "outputs/masking_budget_20261129"
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for relative, digest in manifest["inputs"].items():
        if sha(root / relative) != digest:
            raise ValueError(f"Budget-study input changed: {relative}")
    for relative, digest in manifest["outputs"].items():
        if sha(directory / relative) != digest:
            raise ValueError(f"Budget-study output changed: {relative}")
    actual, groups, inputs = reconstruct(root)
    if inputs != manifest["inputs"]:
        raise ValueError("Budget-study input coverage differs")
    for name, expected in (("contrasts.csv", actual), ("group_differences.csv", groups)):
        saved = pd.read_csv(directory / name, float_precision="round_trip")
        pd.testing.assert_frame_equal(saved, expected, check_exact=False, rtol=0, atol=1e-12)
    if summary(actual) != manifest["summary"]:
        raise ValueError("Budget-study summary differs")
    return actual


def manuscript_latex(root=ROOT):
    table = verify(root)
    lines = [r"\begin{table}[!t]\centering",
             r"\caption{Budget-specific TreeSHAP-minus-LIME mean ranges across three seeds}",
             r"\label{tab:budget-specific}",
             r"\footnotesize\setlength{\tabcolsep}{2pt}\renewcommand{\arraystretch}{1.10}",
             r"\begin{tabular}{p{.28\columnwidth}*{4}{>{\centering\arraybackslash}p{\dimexpr .18\columnwidth-5pt\relax}}}\toprule",
             r"\textbf{Context} & \textbf{k=1} & \textbf{k=3} & \textbf{k=5} & \textbf{k=10} \\\midrule"]
    for (dataset, task, model), frame in table.groupby(["dataset", "task", "model"]):
        label = f"{dataset.replace('2025', '')} {'Bin' if task == 'binary' else 'Multi'} " + (
            "RF" if model == "random_forest" else "XGB")
        cells = []
        for k in [1, 3, 5, 10]:
            values = frame[frame.k.eq(k)].mean_difference
            cells.append(f"[{values.min():.3f}, {values.max():.3f}]")
        lines.append(label + " & " + " & ".join(cells) + r" \\")
    lines.extend([r"\bottomrule\end{tabular}\end{table}"])
    counts = summary(table)
    positive = counts["overall"]["positive_means"]
    signs = ", ".join(str(counts["by_budget"][str(k)]["corrected_positive_signs"]) for k in [1, 3, 5, 10])
    paragraph = (
        "A post-hoc budget-specific replay separates the four deletion budgets while keeping the "
        "same explained records, fitted models and connection weighting. "
        f"Table~\\ref{{tab:budget-specific}} retains all 96 contrasts; {positive}/96 means are positive. "
        "Exact two-sided sign tests, adjusted together over 96 contrasts, favor TreeSHAP in "
        f"{signs} of 24 contexts at k=1, 3, 5 and 10, respectively. "
        "The saved supplement includes each mean, pointwise 95\\% connection-bootstrap interval "
        "and sign count. The sign tests concern non-tied direction frequency, not mean magnitude. "
        "All eight negative means occur in Gotham binary contexts: two at k=1 and six at k=10. "
        "Three negative means at k=10 have pointwise intervals below zero, but no corrected sign "
        "test favors LIME. These are different inferential targets. A positive four-budget average "
        "therefore does not imply a TreeSHAP advantage at every budget. "
        "Ten removed predictors represent 10/69 of GeNIS features and 10/13 of Gotham features, "
        "so these budgets do not compare equal removal fractions across datasets. Seeds and "
        "budgets reuse data; this is sensitivity evidence on the diagnostic cohort.\n"
    )
    return "\n".join(lines), paragraph


def run():
    table, groups, inputs = reconstruct()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, frame in (("contrasts.csv", table), ("group_differences.csv", groups)):
        frame.to_csv(OUTPUT / name, index=False, lineterminator="\n")
    result = dict(date_local="2026-11-29", timezone="Asia/Dhaka", seed=SEED,
                  bootstrap_resamples=2000, sign_family_size=96, tie_tolerance=1e-12,
                  scope="Post-hoc frozen-data replay; not new data, independent replication or preregistration",
                  inputs=inputs, outputs={name: sha(OUTPUT / name)
                                         for name in ("contrasts.csv", "group_differences.csv")},
                  summary=summary(table))
    (OUTPUT / "manifest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    verify()
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        print("All 96 masking-budget contrasts reproduced from frozen fidelity records.")
    else:
        run()
