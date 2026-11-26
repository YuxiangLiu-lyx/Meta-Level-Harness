# E8-20261126-validation100: per-harness validation100 success, harness variance, generation noise (protocol v2 Phase 1)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 1,140 subject-model attempts (100 before the G1 pause, 1,040 after). The v2 ledger went from 33 to 1,173 of 4,500 during E8.

## Research question

How much does validation100 success vary between independently constructed harnesses of the same method (Meta, Refine), beyond the noise from regenerating policies with the same harness? Which test design (Option A or B) does the preregistered rule select?

## Hypothesis

No directional hypothesis is tested on validation data. The study hypothesis (Meta > Refine, exploratory) is tested only on the held-out test set (E10). E8 estimates sigma_h, the harness-level standard deviation, and applies the preregistered decision rule: use Option A if the sigma_h point estimate is ≥ 4 pp, otherwise Option B.

## Setup and controlled variables

- **Plan.** `plan.json`: 1,140 generations, plan_sha256 `904fd10c…`, built from the preregistered `E6/preregistered_specs/E8.json` (`spec.json`).
  - 11 units on all 100 validation100 scenarios: Manual, Meta r01-r04, Refine r01-r04 (generation run g1), plus Meta r01 and Refine r01 again with an independent generation-run ID g2.
  - Direct r02-r03 on validation20.
- **Order.** Scenario-major with order seed 2026112608. Harness units are rotated by scenario position.
- **Freeze.** `freeze.json`: 102 files, freeze_sha256 `d03f8261…`. It was checked before every call and still checked at completion.
- **Runtime.** Unchanged official Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit, a fresh tool-free session per generation, and the v1.1 single infrastructure retry.
- **Verifier.** The v2 verifier (version `20dd4039…`) with one immutable raw directory per evaluation.
- **Inputs.** Each generation input contains only the scenario requirements, the schema, the harness, and the fixed public instructions. Reference policies and verification plans were never in any model input.
- **Separation from earlier results.** E4 outputs are historical and are not pooled.

## Execution status

- **Run segments.**
  - Segment 1 (2026-11-26 14:07-14:28 UTC) stopped at the G1 pause after 100 new attempts, as designed.
  - **G1 decision (user, `g1_decision.json`).** The user chose not to calibrate against the usage meter and to continue as planned. No fallback was applied.
  - Segment 2 (18:15-21:45 UTC) resumed with the same ID, reused the 100 cached entries from the identity-checked cache, and ran 1,040 new attempts.
- **Completion.** 1,140/1,140 generations COMPLETED, and 1,140/1,140 evaluations resolved.
- **Clean run.** 0 infrastructure retries, 0 timeouts, 0 tool events, 0 unresolved evaluations, and 0 process-group stragglers. No stop condition occurred.
- **Integrity (`integrity.json`, `scripts/check_batch_integrity_v2.py`, read-only).** Passed:
  - every raw model file and raw verifier file re-hashes to its recorded SHA-256;
  - 1,140 distinct verifier directories;
  - the 1,140 ledger rows match the attempts one to one;
  - evaluation materials are unchanged for all 100 scenarios;
  - the raw scenario directories still hold exactly the 40 pre-existing bytecode files listed in M0;
  - the freeze is valid.
- **Timing.** Monotonic elapsed time totals 13,741.6 s; the maximum is 34.1 s. The largest |wall − monotonic| is 0.057 s. Wall time was about 1,260 s + 12,636 s.
- **Tokens (all 1,140 known).** Input 11,450,958 (cached 7,944,704), output 471,023, reasoning output 225,838.

## Results

The analysis is preregistered: `scripts/analyze_v2.py validation`, written to `artifacts/experiments/E8A-20261126-validation-analysis/`. Every planned scenario is in each denominator.

**Per-harness validation100 success** (Direct: validation20):

| Harness | Run | n | Pass | Success | Syntax fail | Schema/type fail | Semantic fail | Overgrant | Overdeny |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Manual | g1 | 100 | 45 | 45% | 0 | 1 | 54 | 47 | 30 |
| Meta r01 | g1 | 100 | 28 | 28% | 0 | 6 | 66 | 44 | 53 |
| Meta r02 | g1 | 100 | 32 | 32% | 2 | 0 | 66 | 44 | 56 |
| Meta r03 | g1 | 100 | 34 | 34% | 1 | 4 | 61 | 46 | 38 |
| Meta r04 | g1 | 100 | 37 | 37% | 0 | 3 | 60 | 46 | 38 |
| Meta r01 | g2 | 100 | 30 | 30% | 0 | 2 | 68 | 48 | 55 |
| Refine r01 | g1 | 100 | 37 | 37% | 0 | 2 | 61 | 48 | 45 |
| Refine r02 | g1 | 100 | 34 | 34% | 2 | 1 | 63 | 52 | 45 |
| Refine r03 | g1 | 100 | 26 | 26% | 0 | 4 | 70 | 49 | 55 |
| Refine r04 | g1 | 100 | 27 | 27% | 0 | 3 | 70 | 49 | 57 |
| Refine r01 | g2 | 100 | 35 | 35% | 1 | 2 | 62 | 48 | 47 |
| Direct r02 | g1 | 20 | 10 | 50% | 0 | 0 | 10 | 9 | 8 |
| Direct r03 | g1 | 20 | 10 | 50% | 0 | 1 | 9 | 8 | 8 |

- **Overgrant and overdeny.** These are counts of scenarios with at least one confirmed overgrant or overdeny counterexample. One scenario can have both.
- **Output validity.** There were no OUTPUT_INVALID outputs.
- **Direct r01.** The historical result is E4 (v1.1 protocol, v1 verifier): 10/20, 2 schema failures, 8 semantic failures, 7 overgrant, 6 overdeny. It is shown for reference only. It is not pooled and was not rescored.

**Variance components** (proportions in pp² = 10⁴ × proportion²):

| Quantity | Point estimate | Descriptive 95% scenario-bootstrap interval |
| --- | ---: | --- |
| S2_Meta (r01-r04, g1) | 14.25 pp² | [1.67, 57.67] pp² |
| S2_Refine (r01-r04, g1) | 28.67 pp² | [7.33, 80.92] pp² |
| V_gen (mean of (g1 − g2)²/2 over Meta r01 and Refine r01) | 2.00 pp² | [0.25, 15.25] pp² |
| mean(S2) − V_gen | 19.46 pp² (not truncated) | [3.79, 55.04] pp² |
| **sigma_h** | **4.41 pp** | **[1.95, 7.42] pp** |

- **Bootstrap.** All intervals use the same 10,000 scenario resamples: seed 20261126, one common resample across all units, type-7 quantiles.
- **Provenance.** The sigma_h interval is preregistered (`results.json`). The S2 and V_gen intervals were requested by the user at G1. They are not preregistered and do not enter the decision; they are in `E8A/supplementary_variance_intervals/` (`scripts/variance_intervals_v2.py`). That script asserts that it reproduces the preregistered sigma_h interval exactly.

**Decision (preregistered rule).** sigma_h = 4.41 pp ≥ 4 pp, so the rule selects **Option A**.

- 18 units: Manual, Meta r01-r08, Refine r01-r08, and the compressed Meta harness (E9), each with generation run g1.
- 150 test IDs: `option_A`, ids_sha256 `7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe`.
- 2,700 planned generations, with order seed 2026112610.

The proposed test configuration, with every harness file hash, is in `E8A/test_configuration_proposed.json`. It is **not frozen**; the freeze waits for approval at G2.

**Compression source (preregistered, G0 amendment).** The source is the Meta harness among r01-r03 with the highest validation100 success: r03 (34) > r02 (32) > r01 (28). No tie-break was needed. See E9.

**Success by tier** (secondary, descriptive; pass counts, with n per tier T1-T6 = 6, 17, 55, 13, 7, 2):

| Harness | T1 | T2 | T3 | T4 | T5 | T6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Manual | 5 | 12 | 22 | 6 | 0 | 0 |
| Meta r01 / r02 / r03 / r04 (g1) | 4 / 5 / 4 / 5 | 5 / 4 / 8 / 9 | 15 / 18 / 18 / 17 | 4 / 5 / 4 / 6 | 0 | 0 |
| Refine r01 / r02 / r03 / r04 (g1) | 5 / 4 / 4 / 4 | 7 / 7 / 5 / 4 | 20 / 18 / 14 / 15 | 5 / 5 / 3 / 4 | 0 | 0 |

No harness passed any T5 or T6 scenario.

## Error analysis

- **No execution errors.** There were no infrastructure, protocol, or verifier errors.
- **Failures were mostly semantic.** Semantic failures are the dominant mode: 720 of the 755 non-passing outputs. Syntax failures total 6 and schema/type failures 29. Meta r01 has the most schema/type failures (6).
- **Error direction.** On validation100, every automatic harness has more confirmed overdeny scenarios (38-57) than Manual (30). Overgrant counts are similar across all harnesses (44-52). This is descriptive only; no failure category was re-adjudicated.

## Interpretation

- **Harness variance.** The variance between independently constructed harnesses of the same method exceeds the regeneration noise: mean(S2) of 21.5 pp² against V_gen of 2.0 pp². The point estimate of sigma_h is just above the 4 pp threshold, so the preregistered rule chooses the design with more harnesses per method (Option A).
- **The interval spans the threshold.** The descriptive sigma_h interval [1.95, 7.42] pp includes values on both sides of 4 pp, so the choice between A and B is not clear-cut. As preregistered, the rule uses the point estimate only.
- **Descriptive method means.** On validation100 the r01-r04 means are Meta 32.75% and Refine 31.00%, and Manual is 45%. These are validation numbers and not the preregistered test. The between-harness spread within each method (Meta 28-37%, Refine 26-37%) is larger than this difference.

## Limitations

- Validation100 is a grouped subset of the published non-held-out split (one scenario per family group). It is not a random sample of the benchmark.
- With four harnesses per method, the S2 estimates are imprecise, and V_gen rests on two pairs.
- Sampling randomness and server behavior are unobserved, and the effective serving model is not exposed.
- Direct was run only on validation20, and its r01 result is from protocol v1.1, so the three Direct numbers are not a pooled estimate.
- The interval for sigma_h is a scenario bootstrap only. It does not resample harnesses.

## Next action

Gate G2: report and wait. After approval, freeze the E10 test configuration (Option A as listed), and only then extract the 150 selected held-out scenarios.

## Reproduction

```bash
scripts/launch_v2.sh <new-id> scripts/run_policies_v2.py --experiment <new-id>   # after --make-plan and freeze_v2.py --kind validation
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/check_batch_integrity_v2.py --experiment E8-20261126-validation100 --output <new file>
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/analyze_v2.py validation --e8 E8-20261126-validation100 --e9 E9-20261126-compression --e9v E9V-20261126-compression-validation100 --output <new dir>
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/variance_intervals_v2.py --e8 E8-20261126-validation100 --output <new dir>
```

A re-run with this experiment ID returns cached attempts and cached scores. Never delete or overwrite them.
