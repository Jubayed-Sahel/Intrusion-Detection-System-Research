# Resolution of the November methodology audit

The journal paper and CSE498R final report now describe the frozen experiments with the qualifications established by the audit. No primary predictions, explanation rankings, group definitions or training-size results were replaced. This revision uses the audit's reporting remedy; it does not claim to fix detector generalization through retraining.

The supplementary evidence is frozen at commit `fdc2039d16a389a205ec4d17da8db1e5ac69e474`, including the earlier budget study and `outputs/audit_resolution_20261130/`. Both documents cite that snapshot in place of `dc61046`.

## Training and purge composition

All eight folds now report benign counts at 10,000, 40,000 and 160,000 training rows. Counts range from 2 to 155, or 0.02–0.12 percent. The capped purge table records total removals, the benign removal percentage and retained versus available benign training rows. Between 99.18 and 100 percent of those removals are benign. The expanded scenario 6 description explicitly identifies the exclusion of 6,856 benign rows and no attacks.

The text now says uniform sampling preserves the **post-purge eligible pool** distribution in expectation. Training-size comparisons are conditional on those benign-depleted pools and do not separately identify causal effects of source change, imbalance or training size. The original FlowID exclusion is retained to avoid weakening leakage controls. A new stratified training experiment would require a separately specified design and sufficient independent benign groups.

## Scenario overlap

`run_scenario_overlap.py` scanned every CSV record in scenarios 3–5 from the archive whose SHA-256 matches the frozen training-size input. It computed SHA-256 fingerprints of canonical column-ordered arrays of CSV field strings. Complete records include all fields; a second comparison uses candidate predictors under the declared exclusions, before fold-local constant removal.

Each pair shares 40,259 complete records, about 4.9 percent of each file. The multiset intersections for candidate-predictor records are 40,266, 40,268 and 40,264 for pairs 3/4, 3/5 and 4/5, respectively. File-size similarity therefore does not establish near-total exact duplication. Exact field-string differences also do not establish independently generated traffic, and numeric-tolerance/approximate matching remains outside this check. These cross-source counts are not residual train/test leakage measurements after FlowID purging.

The saved JSON includes the archive, runner and predictor-exclusion-source hashes, column identities, class totals, unique-record counts and pairwise intersections. It contains no raw records. `run_audit_resolution.py --verify` replays the portable reporting tables and checks this record's provenance; rerunning `run_scenario_overlap.py` is required to independently recompute the raw-record intersections.

## Explanation population and remaining reporting issues

All 24 explanation cohorts now report explained errors alongside full-test error counts. Each cohort has 100 records and 0–2 errors; Gotham multiclass cohorts each explain one error although full-test errors range from 773 to 857. Test-error counts are reconstructed from recorded full-precision accuracy and test size and checked against the available confusion matrices. Binary selection covers available true/predicted combinations. Multiclass selection only inserts an error when errors exist and the initial stratified selection has none. The paper no longer describes this as comprehensive prioritization of multiclass error types.

The 24 comparisons are described as eight dataset/task/model settings with three seeds, not independent datasets. The one-sided direction is identified as inherited from earlier CIC/UNSW work rather than prospectively preregistered. The All-feature ablation is explicitly a separate importance-order refit; the legacy Gotham multiclass XGBoost F1 values 0.8674 and 0.8659 belong to different fits. Reference names now preserve Bahşi, Nõmm and Berríos.

## Verification and report maintenance

Run `python verify_audit_resolution.py`, `python verify_research_closeout.py` and the unit suite in the pinned environment. The original `verify_audit_claims_20261129.py` now evaluates the outdated-snapshot finding against the historically audited manuscript at `ed9d49d`; the current resolution verifier rejects that obsolete citation. Git history must be available, so CI uses a full checkout.

The final report remains `output/report/CSE498R_Final_Report.docx`. Its template and builder are retained under `tools/final_report/`. Contents, figure and table lists are static and must be regenerated and rechecked after editing. The submission details and unsigned student, supervisor and chairman signature blocks are retained. The original document template is preserved separately from the filled report.
