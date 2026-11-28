# E11A-20261127-mechanism-analysis: E11 preregistered analyses (zero model calls)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.** EXPLORATORY, with post hoc hypotheses. The analysis used saved E10 and E11 results only, with 0 model calls and 0 solver runs.

The results are written up in `artifacts/experiments/E11-20261127-mechanism/report.md`.

The files in this directory:

- **`main/results.json`.** Output of `scripts/analyze_e11_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test`, as preregistered in `E11/preregistration.md`.
  - **Bootstrap.** Paired scenario bootstrap, 100,000 replicates, seed 20261127.
  - **Verdicts.**
    - P1 is inconclusive.
    - P2 pooled is supported. Per harness, P2 is supported for meta-r07 and refine-r08, and inconclusive for meta-r05 and refine-r04.
    - P3a and P3b are supported.
  - **Also included:** all contrasts, the generation-noise reference, re-run agreement, and the unit tables.
- **`subset/results.json`.** Output of `scripts/analyze_e11_subset_v2.py` with the same arguments, as preregistered in `E11/preregistration_g4_amendment.md`.
  - **Bootstrap.** Stratified paired bootstrap over subset S (37) and rest R (113), 100,000 replicates, seed 2026112713.
  - **Verdicts.** M1, M2, M3, and M4 are all supported.
  - **Also included:** every effect within S, within R, and as S − R, plus per-unit rates for all E11 units, E10 Manual, and the 16 E10 automatic harnesses.

Each script refuses an existing output directory, so the two outputs are in separate subdirectories.
