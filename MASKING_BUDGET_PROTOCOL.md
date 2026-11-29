# Masking-budget sensitivity protocol

Fixed 29 November 2026 before executing this supplementary analysis. This is a post-hoc analysis of previously inspected study data, not preregistration or new independent evidence.

Question: does averaging the four primary masking budgets conceal budget-specific changes in the TreeSHAP-minus-LIME comparison?

Inputs: the frozen `outputs/recent2025` run manifest, all 24 explanation-context fidelity CSVs, and primary paired-comparison CSV. No detectors or explanations are refitted and no records are selected anew. All four budgets (1, 3, 5 and 10), two datasets, two tasks, two models and three explanation model seeds are retained, including weak or negative results: 96 contrasts.

For each context and budget, match the two explainers on record and connection key, compute the paired probability-drop difference, then average records within connection. Each represented connection receives equal weight. Replay the original four-budget mean and group count against the frozen primary output before reporting any new result.

Report each budget-specific mean, median, positive/negative/tied group counts, a pointwise percentile 95% interval from 2,000 connection bootstrap resamples with seed 20261129, and an exact two-sided sign test excluding absolute differences at most 1e-12. Holm adjustment is applied once across the 96 sign tests. The test concerns non-tied direction frequency, not the mean. No pooled significance claim combines budgets or model seeds. No conclusion is based on selecting the best budget. A table will show all eight dataset/task/model contexts and mean ranges across the three seeds for every budget; corrected sign results are reported separately.

Dependence within campaigns or sources can remain across connections. Diagnostic record selection and one frozen split restrict inference. Budgets are absolute feature counts: 10 features means 10/69 of GeNIS predictors and 10/13 of Gotham predictors. Scores are not comparable as matched fractions of feature removal across datasets. This replay does not establish physical validity of masked traffic, human usefulness, or external explanation fidelity.

Save portable input hashes, the runner/protocol hashes, all 96 results and connection-level values, and a machine-readable scope statement. Verification must independently reconstruct the budget summaries from the frozen fidelity records and reject changed inputs or outputs. Preserve frozen primary artifacts.
