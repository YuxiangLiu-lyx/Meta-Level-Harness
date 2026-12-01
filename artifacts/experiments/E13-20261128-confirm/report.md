# E13-20261128-confirm: do harnesses built without design-packet note 1 beat full-packet harnesses on never-opened scenarios? (CONFIRMATORY)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.**

- **Label.** CONFIRMATORY. C1-C5 were preregistered in `preregistration.md` and `.json`, amended once at G8 (`preregistration_g8_amendment.md`). Both were frozen in `freeze-g8.json` before the first E13 model call and before any of the 225 scenarios was opened.
- **Public timestamp.** The preregistration, the freezes, and `g8_decision.json` were committed as **`a65b614a47dba7cef652546925ee82d152163ccc`** at 2026-11-29T04:42:20Z and pushed to origin at 04:43:00Z (remote-tracking reflog). The first E13 model call started at 04:43:14.9Z, and the scenarios were extracted at 04:46:44Z.
- **One deviation (E13-D1).** One scenario was excluded because its published verification plan cannot be executed. The user decided this before any C1-C4 result was computed. See "Deviation E13-D1" below.
- **Calls.** There were 3,165 subject-model attempts:
  - 12 construction attempts;
  - 3,153 evaluation attempts: 3,150 generations plus 3 retries after timeouts.

  The v2 ledger went from 7,588 to 10,753 rows, under the cap of 11,000.
- **Analysis.** In `artifacts/experiments/E13A-20261128-confirm-analysis/`:
  - `principle/results.json` (C5);
  - `confirm-g9/results.json` (C1-C4, the S225 sensitivity, and the G9 descriptive table).
- **Gate.** Stopped at G9.

## Summary

| Prediction | Statistic | Estimate | 95% interval | Verdict |
| --- | --- | ---: | --- | --- |
| C1 | success, mean(n) − mean(f), pp | +8.11 | [+3.87, +12.87] | **supported** |
| C2 | confirmed overdeny, mean(n) − mean(f), pp | −15.92 | [−22.62, −9.60] | **supported** |
| C3 | success effect on S minus on R, pp (S +16.67, R +5.52) | +11.14 | [+2.02, +21.87] | **supported** |
| C4 | Manual+conservative − Manual: overdeny / success, pp | +20.09 / −11.61 | [+13.84, +26.34] / [−16.52, −6.70] | **supported** (both components) |
| C5 | harnesses stating the principle: n 5/6 against f 6/6 | −0.167 | Newcombe [−0.564, +0.247] (description only) | **inconclusive** |

How these were computed:

- **Scenarios.** C1-C4 use 224 scenarios (S = 52, R = 172), under deviation E13-D1.
- **C1-C3.** Two-level bootstraps: the harnesses are resampled within each method, then the scenarios. C3 resamples within S and within R.
- **C4.** A paired scenario bootstrap.
- **Settings.** 100,000 replicates, seed 2026112821.
- **Verdicts.** The preregistered E11 interval rule.
- **C5.** Under the G8 table, with 6/6 f, 4-5 n is inconclusive.

In short:

- **Note 1 lowers success and raises overdeny (C1, C2).** Built in the same batch from the same stage instruction, the harnesses without note 1 have higher success and much lower overdeny than the full-packet harnesses, on scenarios no one had opened before.
- **The effect is concentrated on the E11 subset (C3).** The subset rule was frozen in E11 and applied unchanged.
- **The E11 conservative block hurts Manual (C4).** Adding it to Manual raises overdeny and lowers success.
- **The principle sentence is not clearly the carrier (C5).** C5 is inconclusive: 5 of the 6 harnesses without note 1 still state the "only when is not a grant" principle, against 3 of 8 in E12. So the drop in overdeny came even though most n harnesses still contain the principle sentence that the frozen rule detects.
- **The sensitivity analysis gives the same signs.** It keeps all 225 scenarios and counts the excluded scenario as a failure for every unit. Every success statistic has the same sign, and its interval stays on the same side of 0.

## Research question

E12 (exploratory) found that harnesses built without note 1 of the design packet:

- state the principle less often;
- behave much more like Manual than the full-packet Direct harnesses, mostly on the E11 subset S.

E12 had three weaknesses:

- **Reused scenarios.** It reused the 150 test scenarios on which the hypothesis and the subset had been formed.
- **Construction runs.** Its comparators were built in earlier construction runs.
- **Harness variation.** Its intervals fixed the harnesses.

E13 asks the same questions on the 225 held-out scenarios that had never been opened. It builds both groups in one batch and resamples harnesses in the primary intervals. It also tests the E11 finding that the conservative block raises overdeny when added to Manual (C4).

## Design

All of the following was preregistered and frozen before any call.

### Data

- **The 225 scenarios.** Every held-out ID in `data/manifest.json` minus test150 (`data/unused225_ids_v2.json`; ids_sha256 `d68604bd…`). They span 44 domains and tiers T1-T8.
- **Extraction.** `scripts/prepare_e13_v2.py` extracted them after the G8 approval and the run-freeze check, at 2026-11-29T04:46:44Z.
- **Public inputs and manifest.** `data/e13_unused225.jsonl` and `data/manifest_e13_v2.json`. Both are in `.gitignore`.
- **Hashes only in git.** The committed files hold the ID hashes only.

### Construction

- **Harnesses.** 12 stages in one batch, in ABBA order (`f01 n01 n02 f02 f03 n03 n04 f04 f05 n05 n06 f06`):
  - `e13-f01..f06` from the full design packet;
  - `e13-n01..n06` from the packet without note 1.
- **Stage instruction.** All use the Direct/refine-draft stage instruction.
- **Failure rule.** The E7 failure rule is unchanged.

### Evaluation

- **Units.** 14 units × 225 scenarios = 3,150 generations, in one interleaved, scenario-major batch (order seed 2026112820; plan `73ef6600…`):
  - the 12 built harnesses;
  - Manual;
  - `e11-manual-tp-conservative` (Manual plus the frozen E11 conservative block).
- **Evaluation freeze.** `freeze-eval.json`.

### Subset

- **The rule.** The frozen E11 subset rule, unchanged (`scripts/e13_subset_v2.py` checks its frozen hash).
- **Its result on the 225.** S = 53, R = 172. Of the 225, 117 have an "only when/if" sentence; the extended descriptive variant would give 80. The rule read only requirement text.

### Outcomes

Per scenario and unit:

- success (PASS);
- confirmed overdeny;
- confirmed overgrant.

### Predictions

C1-C5 as in the summary table, with these settings:

- **Bootstrap.** 100,000 replicates; seed 2026112821; type-7 percentile intervals.
- **Verdicts (C1-C4).** Supported if the interval lies entirely on the predicted side of 0; not supported if it lies entirely on the other side; inconclusive otherwise.
- **C4.** Combined from its two components: supported only if both are supported.
- **C5.** Verdict from the E12 table thresholds relative to f, with the G8 floor rule.

### Stops

Every preregistered stop was active, including "A missing or unresolved outcome stops the analysis".

## Execution

### Construction

- **When and under which freeze.** Launched 2026-11-29T04:43:14Z under `freeze-g8.json` (`0735b548…`).
- **Outcome.** All 12 harnesses were VALID on the first attempt:
  - 12 attempts;
  - 0 DESIGN_INVALID;
  - 0 retries;
  - 0 tool events.

### C5

C5 was computed after construction and before extraction. See E13A.

### Evaluation

- **When and under which freeze.** 2026-11-29T04:47:19Z to 14:39:51Z (9 h 52 min), under `freeze-eval.json` (`538b88b9…`, 199 files, 217 tests OK with 1 skip).
- **Outcome.**
  - 3,150 of 3,150 generations completed;
  - 3 first attempts timed out (in `e13-n01`, `e13-n03`, and `e13-n06`), and each was retried once and completed;
  - 0 tool events;
  - 0 incomplete attempts.
- **Score status.**

  | Status | Count |
  | --- | ---: |
  | PASS | 911 |
  | SEMANTIC_FAIL | 2,037 |
  | SCHEMA_FAIL | 174 |
  | SYNTAX_FAIL | 14 |
  | EVALUATION_UNRESOLVED | 14 |

  The 14 unresolved scores are 0.44% of the planned evaluations, below the 2% batch stop, so the batch was not stopped.
- **Tokens.** Known subtotal over the evaluation attempts. The 3 timed-out attempts have no token counts.

  | Token type | Count |
  | --- | ---: |
  | Input | 31,476,394 |
  | Cached input | 23,343,232 |
  | Output | 1,154,759 |
  | Reasoning output | 578,584 |

### Integrity and the stop

`integrity.json` (`check_batch_integrity_v2.py --freeze freeze-eval`) reported two kinds of problem, and the pipeline stopped at the integrity step as designed.

1. **14 unresolved scores, all for `policy_underwriting-chain2-T3-011`, one per unit.**
   - **Cause.** Check 0 (always-denies-liveness) of the scenario's published verification plan has an empty action (`Action::""`) and an empty resource type. The pinned Cedar CLI rejects the command before analysis (`Invalid --resource-type ''`, return code 1), whatever the candidate policy.
   - **Not a later change.** The plan file matches its manifest hash, so this is an upstream defect, not a change after extraction.
   - **Only this scenario.** A zero-call scan of all 225 plans found no other such check (`stop_unresolved_diagnosis.json`).
2. **The ledger-row count.** The ledger has 3,165 rows for E13 against 3,153 evaluation attempts, because the construction attempts share the experiment ID, as in E12.

**What was and was not run.**

- **Not run.** The preregistered reconciliation and C1-C4 steps did not run. No method-level result was computed before the user decided.
- **Run.** At the stop, the research engineer computed only:
  - the zero-call plan scan;
  - the ledger row split (12 construction and 3,153 evaluation rows).

**Reconciliation after the decision** (`ledger_reconciliation-g9.json`, passed; `scripts/reconcile_e13_g9_v2.py`, frozen in `freeze-analysis-g9.json`). It checks that:

- the integrity problems are exactly the 14 excluded units and the construction count mismatch;
- each excluded score is unresolved only on check 0, with the raw Cedar rejection re-hashed;
- the plan's check 0 has the empty fields;
- the ledger rows are exactly 3,153 evaluation and 12 construction attempts, with 0 unmatched, 0 duplicated, and 0 construction tool events.

### Deviation E13-D1

The user decided this on 2026-11-29 before the G9 report and before any C1-C4 result (`g9_deviation.json`).

**The exclusion.**

- **Scope.** `policy_underwriting-chain2-T3-011` is excluded from every evaluation-based analysis. C1-C4 and every descriptive contrast use 224 scenarios: S = 52 and R = 172.
- **Basis.** The upstream verification plan cannot be executed. This does not depend on method or results.

**The S225 sensitivity analysis**, fixed in advance and descriptive only.

- **Rule.** All 225 scenarios are kept, and the 14 units of the excluded scenario count as not successful.
- **Scope.** Success only. The unresolved check is an overdeny-type check, so overdeny on that scenario cannot be determined.
- **Effect.** The scenario has the same outcome in every unit, so it adds 0 to every sum of paired differences. Each mean success difference therefore equals the primary estimate times 224/225 (on S, 52/53). The absolute success rates change only through the denominator. The analysis script checks these identities.

**Implementation.**

- **New scripts only.**
  - `scripts/analyze_e13_g9_v2.py`. Its `core` is a line-by-line copy of the frozen `analyze_e13_v2.confirm` body taking indicator rows as input. With nothing excluded, a test shows it equals the frozen function.
  - `scripts/reconcile_e13_g9_v2.py`.

  Both pin `g9_deviation.json` by SHA-256. No file listed in `freeze-g8.json` or `freeze-eval.json` was changed before the analysis, and both freezes still checked when it ran.
- **Analysis freeze.** `freeze-analysis-g9.json` (`097388cd…`, 202 files), made after the full test suite passed (231 tests OK, 1 skip).
- **Protocol rule.** After the analysis, a process rule was added to the v2 protocol: from E14 on, a zero-call verification-plan executability scan must pass after extraction and before evaluation (`scripts/scan_plan_executability_v2.py`). The scan finds no failure on the earlier v2 data (120 design and validation scenarios, test150), and finds exactly this scenario in E13 (`plan_executability_scan-retrospective.json`).

## Results (confirmatory; 224 scenarios)

### Mean rates (percent)

| Group | Success | Overdeny | Overgrant |
| --- | ---: | ---: | ---: |
| n (6 harnesses without note 1), mean | 32.81 | 29.84 | 52.31 |
| f (6 full-packet harnesses), mean | 24.70 | 45.76 | 49.93 |
| Manual | 36.61 | 29.02 | 50.89 |
| Manual + conservative block | 25.00 | 49.11 | 47.32 |

### Per-unit rates (percent; descriptive)

| Unit | Success, all 224 | Success, S (52) | Success, R (172) | Overdeny, all | Overdeny, S | Overgrant, all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| e13-f01 | 23.2 | 11.5 | 26.7 | 48.7 | 65.4 | 50.9 |
| e13-f02 | 21.4 | 11.5 | 24.4 | 50.4 | 71.2 | 46.9 |
| e13-f03 | 24.6 | 17.3 | 26.7 | 46.4 | 63.5 | 48.7 |
| e13-f04 | 27.2 | 17.3 | 30.2 | 40.6 | 53.8 | 54.5 |
| e13-f05 | 22.8 | 13.5 | 25.6 | 49.1 | 75.0 | 50.4 |
| e13-f06 | 29.0 | 23.1 | 30.8 | 39.3 | 53.8 | 48.2 |
| e13-n01 | 33.5 | 34.6 | 33.1 | 29.0 | 30.8 | 51.8 |
| e13-n02 | 34.8 | 36.5 | 34.3 | 29.5 | 28.8 | 50.9 |
| e13-n03 | 35.7 | 36.5 | 35.5 | 25.4 | 28.8 | 53.6 |
| e13-n04 | 34.4 | 36.5 | 33.7 | 25.9 | 25.0 | 54.9 |
| e13-n05 | 30.4 | 30.8 | 30.2 | 30.4 | 36.5 | 50.9 |
| e13-n06 | 28.1 | 19.2 | 30.8 | 38.8 | 55.8 | 51.8 |
| Manual | 36.6 | 38.5 | 36.0 | 29.0 | 30.8 | 50.9 |
| Manual + conservative | 25.0 | 15.4 | 27.9 | 49.1 | 71.2 | 47.3 |

### Predictions

- **C1 (supported).**
  - Statistic: success n − f.
  - Result: +8.11 pp [+3.87, +12.87].
- **C2 (supported).**
  - Statistic: overdeny n − f.
  - Result: −15.92 pp [−22.62, −9.60].
- **C3 (supported).**
  - Statistic: the success effect n − f on S minus that on R, with each part's interval from the stratified two-level bootstrap.
  - On S: +16.67 [+7.37, +27.56].
  - On R: +5.52 [+1.65, +9.98].
  - S − R: **+11.14 [+2.02, +21.87]**.
- **C4 (supported).**
  - Statistic: Manual+conservative − Manual.
  - Overdeny: +20.09 [+13.84, +26.34] (supported).
  - Success: −11.61 [−16.52, −6.70] (supported).
- **C5 (inconclusive).**
  - Result: n 5/6 (n04 does not state the principle) against f 6/6. With p_f = 1, the G8 table gives supported at 0-3, inconclusive at 4-5, and not supported at 6.
  - Description: difference −0.167, Newcombe [−0.564, +0.247]; one-sided Fisher p = 0.5.
  - Variant: the descriptive variant also gives 6 and 5.

### Sensitivity S225 (descriptive; no verdict)

The 225 scenarios include the excluded one, counted as not successful in every unit (S = 53, R = 172). Every interval is on the same side of 0 as the primary.

| Statistic | Primary (224) | S225 |
| --- | --- | --- |
| C1: success n − f | +8.11 [+3.87, +12.87] | +8.07 [+3.85, +12.81] |
| C3: S effect | +16.67 [+7.37, +27.56] | +16.35 [+7.23, +27.04] |
| C3: R effect (unchanged) | +5.52 [+1.65, +9.98] | +5.52 [+1.65, +9.98] |
| C3: S − R | +11.14 [+2.02, +21.87] | +10.83 [+1.80, +21.26] |
| C4: success component | −11.61 [−16.52, −6.70] | −11.56 [−16.44, −6.67] |
| Group means, success (n / f) | 32.81 / 24.70 | 32.67 / 24.59 |

The script checked each identity: the C1 and C4 point estimates are the primary estimates × 224/225, the S effect is × 52/53, and the R effect is unchanged.

### Descriptive contrasts (no verdicts; percentage points, 95% intervals)

**Two-level and stratified two-level bootstraps (harnesses resampled).**

| Contrast | Estimate | 95% interval |
| --- | ---: | --- |
| Overgrant n − f, all 224 | +2.38 | [−1.04, +5.80] |
| Overgrant n − f, S | +4.49 | [−1.60, +11.54] |
| Overgrant n − f, R | +1.74 | [−2.03, +5.43] |
| Overdeny n − f, S | −29.49 | [−44.23, −15.38] |
| Overdeny n − f, R | −11.82 | [−17.83, −6.49] |
| Overdeny n − f, S − R | −17.67 | [−31.46, −5.02] |

**Paired scenario bootstrap (harnesses fixed).**

| Contrast | Success | Overdeny | Overgrant |
| --- | --- | --- | --- |
| n mean − Manual | −3.79 [−6.92, −0.74] | +0.82 [−3.05, +4.54] | +1.41 [−1.79, +4.69] |
| f mean − Manual | −11.90 [−16.44, −7.59] | +16.74 [+11.16, +22.32] | −0.97 [−4.61, +2.75] |
| Built harnesses with the principle (11) − without (1, n04) | −6.13 [−9.33, −2.96] | +12.99 [+8.73, +17.25] | −4.14 [−7.26, −1.14] |

The last row compares 6 f and 5 n harnesses against the single n04, so it mixes the packet effect with the principle split.

### G9 descriptive table (requested in the G9 decision; no verdicts)

**Principle presence under the frozen E12 rule.**

| Experiment | n (without note 1) | f (full packet) |
| --- | --- | --- |
| E12 | 3/8 (e12-d01..d08) | 8/8 (refine-draft comparison group, built before E12) |
| E13 | 5/6 (e13-n01..n06) | 6/6 (e13-f01..f06, same batch as n) |
| Pooled | **8/14** (57.1%) | **14/14** (100%) |

Pooled difference: −0.429, Newcombe 95% [−0.674, −0.124]. This is description only. The pooling is post hoc, and the E12 f group comes from an earlier construction run.

**Confirmed overdeny on S (52 scenarios) of the E13 n harnesses, by principle.**

| Harness | Principle | Overdeny on S (%) |
| --- | --- | ---: |
| e13-n01 | yes | 30.8 |
| e13-n02 | yes | 28.8 |
| e13-n03 | yes | 28.8 |
| e13-n05 | yes | 36.5 |
| e13-n06 | yes | 55.8 |
| e13-n04 | no | 25.0 |
| Mean, with the principle (5) | | 36.15 |
| Without (1) | | 25.00 |

- **Difference.** With − without: +11.15 pp [+3.85, +18.46]. This is a paired scenario bootstrap on S with the harnesses fixed, so harness variation is not in the interval.
- **Where the difference comes from.** "Without" is a single harness. Most of the difference comes from n06: the other four harnesses with the principle are 28.8-36.5, against 25.0 for n04.

## Interpretation

- **Note 1 drives overdeny.** On scenarios that played no part in forming the hypothesis or the subset, removing note 1 from the design packet raises success and lowers overdeny, and the effect is concentrated on the subset the E11 rule picks out. Both groups were built in one batch with the same stage instruction, and the intervals resample harnesses. This confirms the E12 behavioural finding, and it removes E12's construction-run confound and its fixed-harness intervals.
- **The conservative block's effect replicates.** Adding the E11 conservative block to Manual raises overdeny by about 20 pp and lowers success by about 12 pp on new scenarios (C4). Its S rates (overdeny 71.2, success 15.4) look like the full-packet harnesses.
- **Mechanism: the principle sentence is not enough.** In E13, 5 of 6 harnesses built without note 1 still state the principle, yet as a group they behave close to Manual: overdeny +0.8 [−3.1, +4.5] and success −3.8 [−6.9, −0.7] against Manual. So the presence of the principle sentence, as the frozen rule detects it, does not by itself carry the full-packet overdeny. The pooled table (8/14 against 14/14) still shows that note 1 makes the sentence more frequent. Within the n group, the one harness without the sentence has the lowest overdeny on S, but the contrast rests on one harness, and n06 accounts for most of it. Two explanations fit and were not tested:
  - note 1 changes other parts of the harness;
  - the sentences differ in strength.
- **The n harnesses do not exceed Manual.** On success they are still slightly below Manual. The full-packet harnesses are about 12 pp below.

## Limitations

- **One subject, one benchmark, one generation.** GPT-6.1 Sol through the Codex CLI, on CedarForge-derived scenarios, with one generation per unit and scenario. The results may not transfer to other models, tasks, or harness designs.
- **Few harnesses per group.** C1-C3 resample 6 harnesses per group. Percentile intervals with so few harnesses may under-cover the harness-to-harness spread. C4 and the paired descriptive contrasts fix the harnesses; Manual and the conservative variant are single fixed artifacts.
- **No multiplicity adjustment.** None was preregistered across C1-C4. All four intervals exclude 0; C3's lower bound (+2.0) is the closest.
- **Deviation E13-D1.** One of the 225 scenarios is excluded. The decision was made before any C1-C4 result. The sensitivity analysis keeps every success statistic on the same side of 0, and the C3 lower bound becomes +1.8.
- **What the subset is.** S is defined by a frozen requirement-text rule formed post hoc in E11 on test150. Here it was applied unchanged to new scenarios, so C3 tests that rule out of sample. What S stands for is limited by the rule's text patterns.
- **The mechanism is not identified.** The f and n packets differ only in note 1, but removing it may change more than the principle sentence. C5 is inconclusive, and the principle split within E13 has one harness on one side.
- **Strict scoring.** Success is measured against the published verification plans, and absolute success rates are low (21-37%). The upstream plans can contain defects: the plan scan found 1 unexecutable plan in E13 and 0 in the 270 earlier v2 scenarios.
- **Retries.** 3 evaluation attempts timed out and were retried once, as the protocol allows. The retried outputs are used.
- **Post hoc pooling.** The G9 descriptive table was requested at G9. That was before C1-C4 were computed, but after C5 was known. It is descriptive and post hoc.

## Deviations

- **E13-D1.** The exclusion of `policy_underwriting-chain2-T3-011` and the S225 sensitivity analysis, as above. The preregistration said a missing or unresolved outcome stops the analysis. The analysis stopped, and the user decided the handling before any result.
- **The preregistered reconciliation and C1-C4 steps of `run_e13_v2.py` did not run.**
  - They were replaced by `scripts/reconcile_e13_g9_v2.py` and `scripts/analyze_e13_g9_v2.py`.
  - The replacements are new scripts, frozen in `freeze-analysis-g9.json`, which was not preregistered.
  - The C1-C4 estimators, seed, replicates, and verdict rules are unchanged. `core` equals the frozen function when nothing is excluded (`tests/test_v2_e13_g9.py`).
- **Protocol rule.** The executability-scan rule was added to `docs/RESEARCH_PROTOCOL.md` after the analysis. It applies from E14 on. It changes a file listed in the E13 freezes, so those freezes now verify against their snapshots.
- **The ledger count mismatch is not a deviation.** It was handled by the reconciliation the G8 decision approved (item 6), extended to the excluded units.
- No other deviation from the preregistration as amended at G8.

## Files

- **Preregistration and decisions.**
  - `preregistration.md` and `.json`; `preregistration_g8_amendment.md`;
  - `g8_decision.json`;
  - `g9_deviation.json` (E13-D1).
- **Freezes.** Each has its test log; the snapshots are kept out of git.
  - `freeze.json` (superseded at G8; no call under it);
  - `freeze-g8.json` (run);
  - `freeze-eval.json` (evaluation);
  - `freeze-analysis-g9.json` (analysis under E13-D1).
- **Construction.**
  - `construction_plan.json`, `construction_attempts.jsonl`, `construction_metrics.json`;
  - `packet/` and `zero_call/`;
  - the harnesses `artifacts/harnesses_v2/e13-f01.json` … `e13-n06.json`.
- **Data and subset.**
  - `data_preparation.json`;
  - `pre_existing_upstream_bytecode.json`;
  - `subset/subset_rule_outputs.json` (IDs and counts only).
- **Evaluation.**
  - `spec.json`, `plan.json`, `progress.jsonl`, `run_state.json`, `summary.json`;
  - `pipeline_state.json`;
  - `runner-20261129T044314Z.log`.
- **Checks.**
  - `integrity.json`;
  - `stop_unresolved_diagnosis.json`;
  - `ledger_reconciliation-g9.json`;
  - `plan_executability_scan-retrospective.json`;
  - `freeze_snapshot_check-g9.json`: all four E13 freezes match their snapshots. `freeze-g8`, `freeze-eval`, and
    `freeze-analysis-g9` differ from the working tree only in `docs/RESEARCH_PROTOCOL.md` (the post-analysis rule);
    the superseded `freeze.json` also differs in the G8 amendment changes;
  - the held-out scans `heldout_scan_worktree-g8.json`, `heldout_scan_history-g8.json`, `heldout_scan_worktree-g9.json`
    (49 candidate files, 0 findings), `heldout_scan_worktree-g9-r2.json` (after the last edits), and
    `heldout_scan_worktree-g9-r3.json` and `heldout_scan_worktree-g9-r4.json` (the G9 decision's scans before the
    commit; r4 is the scan of the final files).
- **Kept out of git** (copied to the raw store and verified; `excluded_from_git.json`):
  - the 4 snapshots;
  - `tasks/` (9,495 files) and `scores/` (3,150 files);
  - `subset/subset_evidence_heldout.json`;
  - `data/e13_unused225.jsonl`, `data/manifest_e13_v2.json`, and `data/unused225_ids_v2.json`.
