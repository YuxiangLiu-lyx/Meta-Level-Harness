# E14R-20261203-direct8: Direct with 8 harnesses vs Manual on test150

**Status.** IMPLEMENTED, TESTED, EXECUTED, ANALYZED. EXPLORATORY supplement, post hoc.

- **Frozen before any call.** The predictions, the plan, and the analysis code were frozen before any E14 call ([E14 preregistration](../E14-20261203-direct8/preregistration.md)). E14R reruns them unchanged ([E14R preregistration](preregistration.md); freeze `92ce9c30…`, 201 files).
- **Not committed, not pushed.** This report stops at **G11**.

## Summary

- **Design.** The eight unchanged Refine r01-r08 drafts serve as Direct r01-r08. They were evaluated with Manual in one batch on test150: 9 × 150 = 1,350 generations.
- **P1 is supported.** Mean Direct success minus same-batch Manual success is **−6.58 pp**, 95% interval **[−12.33, −1.25]**.
- **The Direct mean.** Success 30.75%, overdeny 43.83%, overgrant 46.08%.
- **Manual in this batch.** Success 37.33%, overdeny 34.67%, overgrant 48.67%.
- **P2 (description only).** Direct − Manual here is −6.58. The other contrasts:
  - Meta − Manual (E10): −7.17.
  - Refine − Manual (E10): −9.50.
  - E12's Direct r01-r03 − Manual: −6.67.

  Every cross-batch difference interval contains 0.
- **The "only when" subset S (37 scenarios).** The success gap is concentrated there:
  - Direct − Manual on S: −21.96 [−37.84, −7.43].
  - Direct − Manual on the rest R: −1.55 [−6.53, +3.32].
  - The overdeny gap shows the same pattern.
- **429 rate limits.** 12 attempts hit a 429. Each was retried once after a 10-minute wait, and every retry completed. No task needed a second retry, and no stop condition occurred.

## The run

- **Evaluation batch.** 2026-12-04, 03:34:50 to 10:58:54 UTC (2026-12-03 22:34 to 2026-12-04 05:58 US Eastern). Total time was 7 h 24 min:
  - about 4 h 41 min of model attempts (16,832.6 s monotonic);
  - 2 h of 429 waits (12 × 10 min);
  - 39 min of host sleep, described below.
- **Fourth complete evaluation on test150.** test150 was also used by E10, E11, and E12, and the over-denial hypotheses came from it. The aborted E14 also scored 5 entries on it; they are discarded and not analyzed.
- **Smoke call.** `E14RS-20261203-smoke` ran first and COMPLETED ("CONNECTED"), with no 429 and no tool event.
- **Runner.** The run used `scripts/launch_v2.sh` with `run_policies_v2.py` (pid 37236), and ended in state `completed`.

| Item | Value |
| --- | ---: |
| Planned / scored generations | 1,350 / 1,350 |
| Model attempts | 1,365 |
| First attempts COMPLETED | 1,335 |
| 429 rate-limit attempts (USAGE_LIMIT, 429 text only) | 12 |
| 429 retries (`a1-rl1`), all COMPLETED | 12 |
| Second or later 429 retries | 0 |
| Timeouts (180 s) | 3 |
| Infrastructure retries (`a1-retry-1`), all COMPLETED | 3 |
| Tool events | 0 |
| Unresolved evaluations | 0 |
| v2 ledger | 10,760 → 12,125 (cap 12,400) |

- **The 429s.**
  - **When.** All 12 fell between 07:13 and 09:34 UTC: 9 roughly every 11 minutes from 07:13 to 08:41, then 3 more from 09:08 to 09:34.
  - **Message.** Every one had the same error, "exceeded retry limit, last status: 429 Too Many Requests", with no final response, no tool event, and no quota or authentication wording.
  - **Units.** r01 2, r03 2, r07 2, r08 2, r04 1, r05 1, r06 1, Manual 1.
  - **Record.** Every failed attempt stays on disk and in the ledger; `rate_limit_waits.jsonl` lists each wait.
  - **Selection.** A 429 attempt has no output, so a retry cannot select on a result.
- **The timeouts.** Each was followed by the standard v1.1 infrastructure retry.
  - `e14-draft-r07 … pharmacy_dispensing-dispenseMedication-T3-016` (03:38 UTC): the host slept. Wall time was 2,535.7 s against 180.0 s monotonic (wall − monotonic 2,355.7 s). The power log shows a wake from sleep at 04:19:59 UTC (23:19:59 US Eastern), on battery, with the lid. `caffeinate -i` does not prevent lid or battery sleep.
  - `e14-draft-r02 … policy_underwriting-approveException-T3-053` (05:46 UTC): an ordinary 180 s timeout (wall − monotonic 0.0 s).
  - `e14-draft-r01 … iam_access-modifyResource-T4-003` (10:01 UTC): an ordinary 180 s timeout (wall − monotonic 0.0 s).
- **Tokens (known).**
  - Input 13,511,024 (cached 9,341,824).
  - Output 478,898 (reasoning 233,870).
  - Missing for the 15 attempts without a final response.

## Integrity check

`scripts/check_batch_integrity_v2.py --experiment E14R-20261203-direct8` **passed** with no problems.

- **Freeze and materials.** The freeze was valid at the check (`92ce9c30…`, 201 files), and no material changed.
- **Verifier.** One verifier version (`20dd4039…`), with 1,350 distinct verifier directories.
- **Attempts.** 0 incomplete attempt directories. Every attempt chain follows the rules:
  - a 429 retry only after a 429 rate-limit attempt;
  - an infrastructure retry only after a timeout;
  - no gaps;
  - every final status COMPLETED.
- **Ledger.** 1,365 rows for this experiment, equal to the attempts on disk.
- **Score statuses.** PASS 425, SEMANTIC_FAIL 836, SCHEMA_FAIL 85, SYNTAX_FAIL 4.

## Analysis

- **Command.** `scripts/analyze_e14_v2.py --experiment E14R-20261203-direct8 --output artifacts/experiments/E14RA-20261204-direct8-analysis/`
- **Code and settings.** The script is unchanged since the E14 freeze (sha256 `443373b7…`). 100,000 replicates, seed 2026120315, type-7 95% percentile intervals.
- **Output.** `results.json` (`63999a1a…`).
- **Labels.** The frozen code labels this batch "E14", but every row comes from E14R.

All values are percentages or percentage points (pp). Denominators are the 150 planned scenarios.

### P1 (verdict)

| Statistic | Estimate | 95% interval | Verdict |
| --- | ---: | --- | --- |
| mean(Direct) − Manual, success | **−6.58** | [−12.33, −1.25] | **supported** |

The interval lies entirely below 0, so P1 is supported under the E11 rule.

The same procedure on the other outcomes, descriptive only:

| Statistic | Estimate | 95% interval |
| --- | ---: | --- |
| mean(Direct) − Manual, overdeny | +9.17 | [+1.92, +16.92] |
| mean(Direct) − Manual, overgrant | −2.58 | [−7.83, +2.75] |

### Per harness (descriptive)

Columns:

- **Success**, **Overdeny**, **Overgrant**: rates over the 150 scenarios, in %.
- **PASS**: the number of scenarios scored PASS.
- **Δ success** and **Δ overdeny**: harness − Manual in pp, with 95% intervals from a paired scenario bootstrap.

| Unit | Words | PASS | Success | Overdeny | Overgrant | Δ success [95%] | Δ overdeny [95%] |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| e14-draft-r01 (E3) | 381 | 38 | 25.33 | 53.33 | 52.00 | −12.00 [−18.00, −6.00] | +18.67 [+11.33, +26.67] |
| e14-draft-r02 (E7) | 361 | 44 | 29.33 | 40.67 | 47.33 | −8.00 [−14.67, −2.00] | +6.00 [−1.33, +13.33] |
| e14-draft-r03 (E7) | 390 | 45 | 30.00 | 46.00 | 44.67 | −7.33 [−13.33, −1.33] | +11.33 [+4.00, +18.67] |
| e14-draft-r04 (E7) | 358 | 42 | 28.00 | 46.67 | 42.67 | −9.33 [−15.33, −3.33] | +12.00 [+4.00, +20.00] |
| e14-draft-r05 (E7) | 381 | 54 | 36.00 | 34.00 | 44.00 | −1.33 [−6.00, +3.33] | −0.67 [−6.67, +5.33] |
| e14-draft-r06 (E7) | 365 | 53 | 35.33 | 36.67 | 47.33 | −2.00 [−7.33, +3.33] | +2.00 [−4.67, +8.67] |
| e14-draft-r07 (E7) | 393 | 42 | 28.00 | 51.33 | 46.00 | −9.33 [−15.33, −3.33] | +16.67 [+9.33, +24.00] |
| e14-draft-r08 (E7) | 364 | 51 | 34.00 | 42.00 | 44.67 | −3.33 [−8.67, +2.00] | +7.33 [+1.33, +13.33] |
| **Direct mean** | | | **30.75** | **43.83** | **46.08** | | |
| **Manual** | | 56 | **37.33** | **34.67** | **48.67** | | |

- **Spread.** Direct success ranges from 25.33 (r01) to 36.00 (r05).
- **Below Manual.** All eight Direct harnesses are below Manual on success. For five of them, the interval lies entirely below 0.
- **The principle.** All eight state the "only when" principle (E12 rule).

### P2 (description only, cross-batch)

- **Anchors.** Each contrast is anchored on the Manual unit of its own batch.
- **Not same-batch.** E10 (2026-11-26) and E12 (2026-11-28) are different batches from E14R (2026-12-04), so these comparisons are not same-batch.
- **Resampling.** The anchored bootstrap resamples differently from P1, so the E14R row's interval can differ slightly from P1's in the last digit.

| Contrast | Success | Overdeny | Overgrant |
| --- | --- | --- | --- |
| Direct − Manual (E14R, 8 harnesses) | −6.58 [−12.33, −1.25] | +9.17 [+1.92, +16.83] | −2.58 [−7.83, +2.67] |
| Meta − Manual (E10, 8) | −7.17 [−13.42, −1.08] | +13.33 [+6.00, +21.17] | −6.42 [−11.67, −1.42] |
| Refine − Manual (E10, 8) | −9.50 [−15.58, −3.58] | +16.50 [+9.50, +23.58] | −7.42 [−13.33, −1.75] |
| Direct r01-r03 − Manual (E12, 3; reference) | −6.67 [−14.67, +1.33] | +13.56 [+1.33, +25.11] | −5.56 [−12.00, +0.44] |
| E14R contrast − Meta contrast | +0.58 [−4.92, +6.17] | −4.17 [−12.67, +4.08] | +3.83 [−0.92, +8.92] |
| E14R contrast − Refine contrast | +2.92 [−2.08, +8.25] | −7.33 [−14.92, 0.00] | +4.83 [−0.25, +10.17] |
| E14R contrast − E12 Direct contrast | +0.08 [−7.25, +7.03] | −4.39 [−15.92, +8.06] | +2.97 [−3.11, +9.22] |

**Group means for reference.** These come from `E10A-20261127-test-analysis/per_harness.csv`.

- **Meta r01-r08 (E10).** Success 29.50, overdeny 44.00, overgrant 44.25.
- **Refine r01-r08 (E10).** Success 27.17, overdeny 47.17, overgrant 43.25.

P2 has no threshold and no verdict. Every success difference interval contains 0, and so does every overdeny and overgrant difference interval. The E14R − Refine overdeny interval ends exactly at 0.00.

### Manual across batches (descriptive)

| Batch | Success | Overdeny | Overgrant |
| --- | ---: | ---: | ---: |
| E10 | 36.67 | 30.67 | 50.67 |
| E11 | 35.33 | 34.00 | 49.33 |
| E12 | 34.00 | 32.67 | 49.33 |
| E14R | 37.33 | 34.67 | 48.67 |
| E14R − E10 [95%] | +0.67 [−2.67, +4.00] | +4.00 [−0.67, +8.67] | −2.00 [−6.00, +2.00] |

### The "only when" subset S and the rest R (descriptive)

- **Partition.** It comes from the frozen E11 subset rule's output for test150: S has 37 scenarios and R has 113.
- **Method.** `analyze_e13_v2.two_level_stratified`.

| Direct − Manual | S | R | S − R |
| --- | --- | --- | --- |
| Success | −21.96 [−37.84, −7.43] | −1.55 [−6.53, +3.32] | −20.41 [−36.68, −5.06] |
| Overdeny | +29.73 [+12.84, +47.97] | +2.43 [−4.31, +9.40] | +27.30 [+9.88, +45.43] |
| Overgrant | −2.70 [−14.86, +9.46] | −2.54 [−8.19, +3.21] | −0.16 [−13.52, +13.39] |

| Rates (%) | S success | S overdeny | R success | R overdeny |
| --- | ---: | ---: | ---: | ---: |
| Direct mean | 26.69 | 62.16 | 32.08 | 37.83 |
| Manual | 48.65 | 32.43 | 33.63 | 35.40 |
| r01 | 16.22 | 78.38 | 28.32 | 45.13 |
| r02 | 18.92 | 64.86 | 32.74 | 32.74 |
| r03 | 18.92 | 72.97 | 33.63 | 37.17 |
| r04 | 18.92 | 72.97 | 30.97 | 38.05 |
| r05 | 51.35 | 32.43 | 30.97 | 34.51 |
| r06 | 35.14 | 48.65 | 35.40 | 32.74 |
| r07 | 16.22 | 75.68 | 31.86 | 43.36 |
| r08 | 37.84 | 51.35 | 32.74 | 38.94 |

- **On R,** the Direct harnesses are close to Manual: success 28.32-35.40 against Manual's 33.63.
- **On S,** they vary widely, from 16.22 to 51.35. r05 is the only harness above Manual on S.

## Limitations

The limitations in the E14 preregistration apply unchanged:

- **Post hoc.** test150 has now had four complete evaluations, and the hypotheses came from it.
- **Drafts as Direct.** The Direct harnesses are drafts from Refine runs: they are draws from the Direct procedure, not the Direct-stage harnesses.
- **Two construction batches.** r01 comes from E3 and r02-r08 from E7.
- **Homogeneous principle.** All eight harnesses state the principle.
- **Cross-batch.** P2 compares batches run days apart.
- **One generation** per unit and scenario.

Specific to this run:

- **429 retries.** The rule was added after E14 stopped, before any E14R call. It never needed more than the first 10-minute retry.
- **Host sleep.** One timeout came from the host sleeping. The standard infrastructure retry recovered it.

## Deviations

None from the E14R preregistration.

## Disclosure

At each progress check, the research engineer saw the score statuses of the last few entries in the runner log tail. Nothing depended on them. The analysis ran once, unchanged, after the integrity check passed.

## Files

- **In this folder.** `run_state.json`, `progress.jsonl`, `rate_limit_waits.jsonl`, `runner-20261204T033450Z.log`, `summary.json`, and `freeze.json`.
- **Kept out of git.** `tasks/`, `scores/`, and `snapshot.zip` (`.gitignore`). After G11 they were copied to the raw store and verified, as for E10-E13.
  - The record is `excluded_from_git.json`: 1 + 4,095 + 1,350 files.
  - The same was done for E14's three paths (`../E14-20261203-direct8/excluded_from_git.json`).
- **Analysis.** [`../E14RA-20261204-direct8-analysis/`](../E14RA-20261204-direct8-analysis/report.md). Its supplement compares each draft with the Refine revision built from it; this is post hoc, cross-batch, and requested at G11.

## G11 decision (user, 2026-12-04)

1. Archive the E14 and E14R tasks, scores, and snapshots to the raw store and verify them. Done; both records verify.
2. Add a zero-call, post hoc, cross-batch comparison of each draft with the revision built from it. Done; see the E14RA supplement.
3. Run a held-out scan, then commit everything locally. Do not push.
