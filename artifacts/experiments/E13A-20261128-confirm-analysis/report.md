# E13A-20261128-confirm-analysis: E13 confirmatory analyses (zero model calls)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.** CONFIRMATORY. C1-C5 were preregistered and frozen before any E13 call. The preregistration was committed and pushed as `a65b614a47dba7cef652546925ee82d152163ccc` before the first call. C1-C4 use 224 of the 225 scenarios under deviation E13-D1 (`E13/g9_deviation.json`), which the user decided before any C1-C4 result.

The analyses used saved E12 and E13 results only: 0 model calls and 0 solver runs. They are written up in `artifacts/experiments/E13-20261128-confirm/report.md`.

## `principle/results.json` (C5)

- **When it ran.** Inside the pipeline, after construction and before extraction, with:

  `scripts/analyze_e13_v2.py principle --experiment E13-20261128-confirm --output …/principle`
- **Rule.** The frozen E12 principle rule (`e12_principle_rule_v2.py`), plus the descriptive variant.
- **Result.** f 6/6, n 5/6 (`e13-n04` does not state the principle).
  - **Verdict: inconclusive.** Under the G8 table relative to p_f = 1, n = 4-5 is inconclusive.
  - **Description.** Difference −0.167, Newcombe [−0.564, +0.247]; one-sided Fisher p = 0.5. The variant also gives 6 and 5.

## `confirm-g9/results.json` (C1-C4, S225 sensitivity, G9 descriptive table)

- **When it ran.** After the integrity stop, the user's G9 decision, and the G9 reconciliation, with:

  `scripts/analyze_e13_g9_v2.py --experiment E13-20261128-confirm --principle-results …/principle/results.json --reconciliation E13/ledger_reconciliation-g9.json --output …/confirm-g9`
- **Freezes checked at start.**
  - `freeze-g8.json` (`0735b548…`);
  - `freeze-eval.json` (`538b88b9…`);
  - `freeze-analysis-g9.json` (`097388cd…`; 202 files; 231 tests OK, 1 skip).
- **Pinned inputs.**
  - `g9_deviation.json` (`9f596002…`);
  - the E13 principle results (`18358455…`);
  - the E12 primary results (`97b2f601…`).
- **Records.** The dropped records must be exactly the 14 unresolved records of `policy_underwriting-chain2-T3-011`. Any other unresolved record would still stop the analysis.
- **Primary (224 scenarios; S = 52, R = 172).**
  - **The computation.** `core` is a line-by-line copy of the frozen `analyze_e13_v2.confirm` body on indicator rows. It equals the frozen function when nothing is excluded (`tests/test_v2_e13_g9.py`).
  - **Settings.** 100,000 replicates, seed 2026112821, type-7 intervals.
  - **Results.**
    - **C1 supported.** Success n − f +8.11 [+3.87, +12.87].
    - **C2 supported.** Overdeny n − f −15.92 [−22.62, −9.60].
    - **C3 supported.** S − R +11.14 [+2.02, +21.87]; S +16.67, R +5.52.
    - **C4 supported.** Overdeny +20.09 [+13.84, +26.34]; success −11.61 [−16.52, −6.70].
- **Sensitivity S225 (descriptive).**
  - **Rule.** All 225 scenarios, with the excluded scenario counted as success 0 in every unit. Success only.
  - **Results.**
    - C1: +8.07 [+3.85, +12.81].
    - C3: S − R +10.83 [+1.80, +21.26].
    - C4 success: −11.56 [−16.44, −6.67].
  - **Identities checked.** The point estimates are the primary ones × 224/225 (S × 52/53; R unchanged).
- **G9 descriptive table.**
  - **Principle presence.** E12 n 3/8, f 8/8; E13 n 5/6, f 6/6; pooled n 8/14, f 14/14. Difference −0.429, Newcombe [−0.674, −0.124].
  - **Overdeny on S, E13 n harnesses.**
    - With the principle (5 harnesses), mean 36.15%. Per harness: n01 30.8, n02 28.8, n03 28.8, n05 36.5, n06 55.8.
    - Without (n04), 25.0%.
    - With − without: +11.15 [+3.85, +18.46]. This is a paired scenario bootstrap on S with the harnesses fixed, so it is description only.
- **Also in the file** (descriptive, as preregistered):
  - overgrant n − f;
  - n − f by partition for every outcome;
  - each group mean minus Manual;
  - with − without the principle across all built harnesses;
  - per-unit rates;
  - group mean rates.

Each analysis refuses an existing output directory. The preregistered `confirm/` output of `run_e13_v2.py` was never produced: the pipeline stopped at the integrity step before it.
