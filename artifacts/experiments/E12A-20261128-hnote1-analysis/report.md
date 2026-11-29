# E12A-20261128-hnote1-analysis: E12 preregistered analyses (zero model calls)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.** EXPLORATORY, with a post hoc hypothesis (H-note1). The analyses used saved E10, E11, and E12 results only: 0 model calls and 0 solver runs.

The results are written up in `artifacts/experiments/E12-20261128-hnote1/report.md`.

The files in this directory:

- **`primary/results.json`.** It was run after construction and before the evaluation plan, with this command:

  `scripts/analyze_e12_v2.py primary --experiment E12-20261128-hnote1`

  - **Preregistration.** `E12/preregistration.md`, amended by `E12/preregistration_g6_amendment.md`.
  - **Rules.** The frozen principle rule (`e12_principle_rule_v2.py`, rule sha256 `2a1e3854…`), plus the descriptive variant (`e12_principle_variant_v2.py`, variant sha256 `c7282f23…`).
  - **Result.** 3 of 8 E12 harnesses state the principle, against 8 / 8 Refine drafts. The G6-table verdict is **supported**.
  - **Descriptive.** Newcombe [−0.863, −0.170]; Fisher p = 0.0128. The variant gives 3 / 8 as well.
- **`secondary/results.json`.** It was run after the evaluation and the integrity check, with this command:

  `scripts/analyze_e12_v2.py secondary --experiment E12-20261128-hnote1 --e10 E10-20261126-test --e11 E11-20261127-mechanism --primary-results …/primary/results.json`

  - **Bootstrap.** Stratified paired scenario bootstrap on S (37), R (113), and S − R; paired bootstrap on all 150. 100,000 replicates, seed 2026112813.
  - **Contents.**
    - the same-batch contrasts against Direct r01-r03 and Manual;
    - the cross-run contrasts against E10 and E11;
    - the run-shift references;
    - E12 with the principle minus E12 without it;
    - per-unit rates.
  - **No verdicts.**

Each analysis refuses an existing output directory, so the two outputs are in separate subdirectories.
