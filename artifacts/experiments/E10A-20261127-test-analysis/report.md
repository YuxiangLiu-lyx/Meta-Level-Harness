# E10A-20261127-test-analysis: protocol v2 test analysis (zero model calls)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 0 model calls and 0 solver runs; saved E10 results only.

The results are written up in `artifacts/experiments/E10-20261126-test/report.md`.

The files in this directory:

- **`results.json` and `per_harness.csv`.** Preregistered output of `scripts/analyze_v2.py test --e10 E10-20261126-test --e9 E9-20261126-compression`. It contains:
  - the primary Meta minus Refine difference: +2.33 pp, 95% two-level bootstrap interval [−1.00, +6.00] pp, 100,000 replicates, seed 20261126;
  - per-harness rates and failure gates;
  - confirmed overgrant and overdeny;
  - success by tier;
  - results by family exposure;
  - test-set compression retention.
- **`supplementary_tokens_and_spread/results.json`.** Output of `scripts/test_supplement_v2.py`. It holds two parts with different status:
  - **Design and execution tokens per method.** A preregistered secondary analysis. `analyze_v2.py test` does not aggregate design tokens, so this script does, from the saved E3R, E7, and E9 attempt records. Unknown counts are reported as missing, not zero.
  - **Between-harness spread of test success within each method.** **Post hoc, descriptive, not preregistered.** S2_Meta 11.1 pp², S2_Refine 2.5 pp², sqrt(mean) 2.6 pp, for r01-r08. Generation noise is not separable on the test, so this is not a sigma_h estimate.
- **`supplementary_harness_content/`.** The **exploratory, non-preregistered** S2 harness-content description, re-run on test outcomes (n = 16). It has its own `report.md`.
