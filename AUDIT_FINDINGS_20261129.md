# Audit findings, 29 November 2026

The manuscript and final report were revised on 30 November 2026. See [the resolution and remaining limitations](AUDIT_RESOLUTION_20261130.md). This file preserves the findings about the historical manuscript; its verifier reads that version from Git history.

This audit reviewed the journal manuscript (`output/pdf/xai_ids_traffic_sources_and_feature_masking.pdf`) against the code and committed artifacts at commit `ed9d49d`. The existing verifiers pass: `verify_research_closeout.py` checks 231 extension hash references, and all 55 unit tests pass. Those checks confirm that the artifacts are internally consistent. The findings below concern what the artifacts show and how the manuscript describes them.

## How to verify

From the repository root, run:

```
python verify_audit_claims_20261129.py
```

The script uses the Python standard library only. It does not need raw datasets, fitted models, or the pinned environment. Each check prints the numbers it uses and reports PASS or FAIL. The script exits with status 0 when every claim reproduces.

| Check | Claim | Artifacts read |
|---|---|---|
| 1a | Raw GeNIS files are about 10.6% benign (326,929 rows) | `outputs/recent2025/run_manifest.json` |
| 1b | Training-scale samples are 0.02–0.12% benign in every fold | `outputs/training_scale/metrics.csv` |
| 1c | At least 99% of rows purged in the capped source holdout are benign | `outputs/source_holdout_20261108/folds/GeNIS2025_fold*/split_audit.json` |
| 1d | In uncapped scenario 6, all 6,856 key-matched exclusions are benign | `outputs/extended_validation_20261108/uncapped_GeNIS2025/GeNIS2025_6.json` |
| 2 | Scenarios 3–5 differ by at most 10 rows; scenarios 3 and 4 have equal attack counts | run manifest, training-scale metrics |
| 3 | The manuscript cites snapshot `dc61046`, which lacks the Table XVII data | `paper/journal/main.tex`, git history |
| 4 | Each explanation cohort contains 0–2 misclassified records out of 100 | `outputs/recent2025/fidelity.csv` |

## Findings

### 1. The GeNIS FlowID purge removes benign traffic almost exclusively (checks 1a–1d)

Each GeNIS scenario file contains about 40,500 benign rows. The purge removes training rows whose FlowID occurs in the held-out file, and it removes almost only benign rows. This suggests that benign background FlowIDs recur across scenario files.

- **Training-size study (manuscript §VI.J).** After the purge, the 10,000-, 40,000- and 160,000-row samples contain 2–155 benign rows in every fold, not only in scenario 4. In fold 1, Random Forest flags 40,466, 40,428 and 40,426 of 40,474 benign rows at 10,000, 40,000 and 160,000 training rows, respectively. In fold 2, it flags 41,886 of 41,936 benign rows at all three sizes. Inverse-frequency weighting becomes large when benign examples are scarce; Random Forest uses balanced-subsample weights, which vary with each tree bootstrap. The experiment compares training sizes conditional on a severely benign-depleted eligible pool. Uniform sampling preserves that eligible pool’s class mix in expectation, not the original unpurged source distribution. The phrase “raw class mix is preserved in expectation” should identify the post-purge population explicitly. These artifacts show imbalance and limited scope, but do not separately identify its causal effect on model failures.
- **Capped source holdout (§VI.H).** Between 99.18% and 100% of the approximately 4,000 purged rows per fold are benign. As a result, each fold keeps about 54% of the available training benign rows.
- **Uncapped scoring (§VI.I).** In scenario 6, the connection-key exclusion removes 6,856 benign rows and no attack rows.

The manuscript reports the low benign training counts for scenario 4, but does not report the corresponding counts across all folds or the label composition of the purged rows.

Possible remedies:

- Report the number of benign rows after the purge for each fold.
- Evaluate a separately specified class-stratified sample after the purge if enough independent benign groups remain. Any revised group key needs validation against connection leakage; do not weaken grouping solely to improve scores.
- Otherwise, limit the training-size conclusion to a nearly benign-free training pool.

### 2. Scenarios 3–5 may be near-replicates (check 2)

Scenarios 3, 4 and 5 contain 828,896, 828,886 and 828,888 rows. Scenarios 3 and 4 have identical attack counts (788,426). When one of these scenarios is held out, the training data contains the other two, which may share generation mechanisms closely. This could inflate the Random Forest results for folds 3–5, which are about 0.9995. Raw-record comparison requires the GeNIS archive and was not performed in this audit.

### 3. The reproducibility snapshot is out of date (check 3)

Manuscript §VIII cites commit `dc61046` as the frozen evidence snapshot. The budget-specific study (Table XVII, §VI.M, and the abstract sentence about eight negative means) was added in `ed9d49d`. That evidence is therefore absent from the cited snapshot.

### 4. Diagnostic cohorts have sparse coverage of misclassified records (check 4)

The manuscript states that selection "prioritizes available misclassification types" and that the cohort is "intentionally diagnostic". The cohorts contain 0–2 misclassified records out of 100. The Gotham multiclass cohorts contain one error each, although those models misclassify hundreds of test records; for example, Mirai C&C has 358 records and zero recall. For multiclass tasks, `explanation_indices` (`src/xai_ids/benchmark.py:265-269`) ensures at least one misclassified record if errors exist and the initial stratified selection contains none; it does not guarantee coverage of all error types. The observed counts support a warning about sparse error coverage, not a proof that a purposefully selected cohort cannot be called diagnostic. Binary selection explicitly covers available true/predicted-class combinations. The manuscript should distinguish these two policies.

### 5. Minor items (not scripted)

- The 24/24 significance count covers eight dataset/task/model settings with three model seeds each. These share a fixed split and are not 24 independent datasets; the manuscript already acknowledges this dependence and does not pool the seeds into one test.
- The "All" row in Table VIII comes from a refit with reordered columns, not from the primary model. For Gotham multiclass XGBoost, it reports 0.8674 compared with 0.8659 for the primary model.
- The one-sided direction is inherited from the earlier CIC/UNSW study. It can be specified before the recent experiment without being prospectively preregistered or hypothesis-naive. Report the earlier exploratory history; the inheritance alone does not invalidate the directional test.
- Reference diacritics: write Bahşi and Nõmm in [17], and Berríos in [19].

## Items that reproduced without discrepancy

- Holm adjustment uses the full 24- and 48-test families (`holm_adjusted_p_all_contexts`).
- The eight negative budget-specific means (two at k=1 and six at k=10), including the three intervals below zero.
- The Table XIV means and ranges, the training-size means and paired changes, the positive predictive values and false-alert counts, the majority-baseline F1 values, the Table IV support totals, and the uncapped total of 37,941,390 records.
- Seven dataset and less-standard DOIs resolve to the cited title, authors and venue.

## Merge review scope

The numerical checks were rerun and cross-checked against the training sampler and explanation-selection implementation. All 55 unit tests and the research closeout verifier pass. The verifier below checks explicit context coverage as well as the observed numbers. Equal scenario sizes remain a hypothesis-generating observation, not proof of duplicate records or leakage; no raw-record comparison was performed for this review. The seven DOI-resolution observations above are retained from the original audit and were not refreshed online during merge review. Stored reference metadata supports the listed diacritics. This PR records findings only; it does not fix the manuscript, change grouping, rebalance training, or refit models.
