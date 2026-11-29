# Research closeout and remaining work

Audit resolution, 30 November 2026: [the resolution record](AUDIT_RESOLUTION_20261130.md) documents the corrections to the journal paper and final report. All fold-level benign counts, purge composition, explanation error coverage and exact raw scenario comparisons are retained in `outputs/audit_resolution_20261130/`. Training-size conclusions are explicitly conditional on benign-depleted pools. No regrouped, rebalanced or independently retrained detector is claimed. The updated evidence snapshot is `fdc2039d16a389a205ec4d17da8db1e5ac69e474`.


Updated 30 November 2026. The documented research and current editorial/reference checks are complete within their stated scopes. Author and submission details are reserved for the final step at the user’s request.

Closeout revision, 29 November 2026: the journal draft includes the post-hoc masking-budget replay defined in `MASKING_BUDGET_PROTOCOL.md`. All 96 contrasts and connection-level differences are retained under `outputs/masking_budget_20261129/`; 88 means are positive and eight are negative. The negative means all occur in Gotham binary contexts. Holm-adjusted direction tests favor TreeSHAP in 79 contrasts and LIME in none; direction tests and mean intervals address different questions. The abstract and conclusion now distinguish four-budget averages from individual budgets. This is reuse of frozen evidence, not independent replication. The source-reading scope is unchanged; citation-context records explicitly document the abstract-only fingerprint changes.

The review applied the Statistician and Research Synthesist workflows from [agency-agents](https://github.com/msitarzewski/agency-agents/tree/8ae6164602c95ca78828b148b9052460ee426885). These are review instructions, not scientific evidence or additional independent researchers. Existing local manuscript and analysis changes were preserved and checked.

Editorial revision, 16 November 2026: the journal paper now states three research questions covering explanation sensitivity, source and training-size transfer, and independent-capture diagnostics. The abstract quantifies masking sensitivity and PDMFC false-alarm rates. A TCP-only comparison table derives error counts from the frozen OCPP and PDMFC results, and the reproducibility section links the public evidence snapshot at commit `dc61046`. The revised PDF is 11 pages. No new experiments or broader validation claims were added.

Reference and writing revision, 23 November 2026: all 39 journal citations were checked for coverage/order and reviewed against their sources with access limits recorded. The bibliography now includes 24 DOI references and 15 non-DOI entries. Published-version metadata, source links, the E-XAI statistical comparison and the OpenXAI title variant were addressed. The prose was revised for clarity while retaining accurate AI-assistance disclosure. Local 12-word overlap screening found no matches against 33 available reference PDFs; this is not commercial similarity or AI-detector clearance. See [the current audit](RECENT_REFERENCE_VALIDATION.md).

## Completed research

- Official GeNIS 2025 and Gotham 2025 data preparation, connection-group separation, training-only preprocessing, and coverage reporting. GeNIS archive and member checks and Gotham member checks retain their separate scopes. The complete Gotham archive checksum remains unverified. See [dataset provenance](RECENT_DATASET_PROVENANCE.md).
- The primary analysis contains 40 predictive fits, 24 paired explanation comparisons, 48 random-control comparisons, and eight extended audit contexts. The [literature review](LITERATURE_REVIEW_20261107.md) records 20 additional full-text reviews and the resulting design choices.
- The source-holdout replay covers 64 detector fits and 64 matched explanation comparisons. See [the methods and results](PUBLICATION_EXTENSION_20261108.md) and [the saved numerical replay](outputs/source_holdout_20261108/saved_results_replay.json).
- Fixed source-held-out models scored 37,941,390 eligible records without applying a test-time class cap. A separate EV-charging capture supplied 4,415 flows for reduced-feature binary transfer. See [extended validation](EXTENDED_VALIDATION_RESULTS.md).
- A protocol-only baseline and a TCP-only diagnostic exposed a shortcut in the EV-charging capture. Both protocol-and-port tree models falsely flagged 161 of 162 benign TCP flows. The [journal audit](Q1_JOURNAL_READINESS.md) records the baseline and prevalence sensitivity results.
- The [training-size experiment](TRAINING_SCALE_PROTOCOL.md) tests 10,000, 40,000, and 160,000 training rows on the same complete GeNIS source holdouts. The journal draft reports the paired changes, and [fold-level results](outputs/training_scale/metrics.csv) retain both missed attacks and false alarms.
- The [independent TCP check](INDEPENDENT_TCP_PROTOCOL.md) reproduces the OCPP false-alarm problem on PDMFC v1. The two protocol-and-port trees falsely flag 11,882 and 11,834 of 12,006 benign TCP flows. Both also flag all 52 benign flows in the exact mixed-label port-pair subset. See [all error counts](outputs/independent_tcp/metrics.csv).

## Research package

- [Journal-format manuscript](output/pdf/xai_ids_traffic_sources_and_feature_masking.pdf) and [editable LaTeX](paper/journal/main.tex)
- Only the current journal PDF is distributed; superseded PDFs and the anonymous review ZIP have been removed. Older editable sources have also been removed from the current checkout; Git history preserves them.
- [Index of protocols, results, and rerun instructions](SUPPLEMENTARY_INDEX.md)
- Run `python -m unittest discover -s tests` and `python verify_research_closeout.py` for the local checks. The latter replays frozen evidence from a clean checkout without raw data or fitted models. With the official GeNIS and Gotham inputs present, `--verify-raw` also rehashes the consumed source files. The verification is an internal replay of recorded evidence. It does not establish independent retraining of all experiments.

## Future evidence for broader claims

- The two external captures support a binary diagnostic for the reduced-feature models. Additional independently repeated captures would be needed to estimate broader cross-network performance. The study measures explanation fidelity on GeNIS and Gotham under specified replacement rules. External explanation fidelity remains untested.
- A human-analyst study would be needed to measure decisions and usability. Live drift and workload measurements would be needed to assess deployment.

## If publication is resumed

Research supervisor: Rifat Ahmed Hassan, Lecturer, Department of Electrical and Computer Engineering, North South University, Dhaka, Bangladesh. The user identified him as supervisor; his designation and affiliation were verified against his [official profile](https://ece.northsouth.edu/people/mr-rifat-ahmed-hassan/) on 16 November 2026. He is credited in the journal paper's acknowledgments. This records supervision and does not establish coauthorship or author approval.

Confirm each author's affiliation, contributions and approval, plus the corresponding author, funding and conflicts. Confirm the chosen venue's requirements and decide how to archive the code and evidence with the coauthors. The current journal manuscript is available for review.
