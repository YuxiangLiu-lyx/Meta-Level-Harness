# E8A-20261126-validation-analysis: protocol v2 validation analysis (zero model calls)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 0 model calls and 0 solver runs; saved results only.

The results are written up in `artifacts/experiments/E8-20261126-validation100/report.md` (variance, decision) and `artifacts/experiments/E9-20261126-compression/report.md` (compression retention).

The files in this directory:

- **`results.json` and `per_harness.csv`.** Preregistered output of `scripts/analyze_v2.py validation --e8 E8-20261126-validation100 --e9 E9-20261126-compression --e9v E9V-20261126-compression-validation100`. It contains:
  - the per-harness table;
  - S2_Meta, S2_Refine, V_gen, sigma_h, and the preregistered sigma_h scenario-bootstrap interval (10,000 replicates, seed 20261126);
  - the decision (Option A, sigma_h = 4.41 pp ≥ 4 pp);
  - the compression source (Meta r03);
  - success by tier;
  - compression retention on validation100.
- **`supplementary_variance_intervals/variance_intervals.json`.** Descriptive intervals for S2_Meta, S2_Refine, V_gen, and mean(S2) − V_gen, from `scripts/variance_intervals_v2.py`. The user requested them at G1. They are **not preregistered** and are not used by the decision rule. They use exactly the preregistered bootstrap draws, and the script asserts that its sigma_h interval reproduces `results.json`.
- **`test_configuration_proposed.json`.** The test configuration implied by the decision, derived mechanically from `E6/preregistered_specs/E10-g0.json` and `data/test_samples_v2.json`:
  - 18 harness units with file paths and SHA-256 hashes;
  - `option_A`: 150 IDs, ids_sha256 `7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe`;
  - 2,700 planned generations, with order seed 2026112610.

  It is **PROPOSED, not frozen**. The test freeze is created only after approval at G2. No held-out content was opened.
