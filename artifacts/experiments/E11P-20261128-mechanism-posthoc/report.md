# E11P-20261128-mechanism-posthoc: post hoc analyses of E11 requested at G5 (zero model calls)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.** **POST HOC**: these analyses are not preregistered, and the preregistered E11 verdicts (E11A) are unchanged.

- **Mandate.** The user's G5 decision (2026-11-28), item 3.
- **Calls.** 0 model calls and 0 solver runs; saved E10 and E11 outcomes only.
- **Code.** `scripts/analyze_e11_posthoc_v2.py`, with tests in `tests/test_v2_e11_posthoc.py`. It imports the frozen E11 analysis functions unchanged.
  - Its bootstrap replicates reproduce the preregistered E11A intervals exactly; the script checks this for every interval it widens.
- **Output.** `results.json`.

## (a) Seen-cases sensitivity: M1-M4 without the 3 E10P cases in S

**Setup.**

- **Removed:** `classified_documents-readDocument-T3-011`, `expense_reimbursement-approveReport-T3-093`, and `immigration_casework-clearSecurityCheck-T3-016`. The user and the research engineer had seen test text for these three before the subset rule was written.
- **Sizes:** S has 34 scenarios and R 113, so n = 147.
- **Method:** the frozen stratified bootstrap (seed 2026112713, 100,000 replicates) and verdict rules.

| Prediction | Component (S − R) | Preregistered (S = 37) | Without seen cases (S = 34) | Verdict |
| --- | --- | --- | --- | --- |
| **M1** (NH − automatic) | overdeny | −30.55 [−48.23, −12.54] | −24.61 [−42.39, −6.78] | **supported** |
|  | success | +29.22 [+12.67, +46.08] | +22.66 [+6.81, +39.17] |  |
| **M2** (RM pooled) | overdeny | −17.22 [−30.72, −3.55] | −17.04 [−31.46, −2.41] | **supported** |
|  | success | +16.25 [+6.61, +26.63] | +15.66 [+5.58, +26.69] |  |
| **M3** (TP) | overdeny | +28.94 [+9.14, +48.70] | +23.22 [+2.92, +43.23] | **supported** |
|  | success | −30.61 [−46.83, −15.28] | −24.41 [−40.60, −9.40] |  |
| **M4** (TP overdeny) | within S | +35.14 [+16.22, +54.05] | +29.41 [+8.82, +47.06] | **supported** |
|  | S − R | +28.94 [+9.14, +48.70] | +23.22 [+2.92, +43.23] |  |

- **All four stay supported.** The estimates shrink by about 6 pp for M1, M3, and M4. M2 barely changes.
- **Why M2 barely changes.** RM compares E11 units only, so it does not depend on the E10 cases the rule was motivated by.

## (b) Extended-variant partition (descriptive; no verdicts)

**Partitions.**

- **S_ext:** the 55 scenarios the frozen subset rule flags under its extended "only when/if/while/after/once/during" variant. It contains S.
- **R_ext:** the other 95 scenarios.
- **The extended-only scenarios** (S_ext − S) number 18. They are listed in `results.json`.

**Effects in pp, with the stratified bootstrap.**

| Effect | Outcome | S_ext (55) | R_ext (95) | S_ext − R_ext | Extended-only (18) | Extended-only − R_ext |
| --- | --- | --- | --- | --- | --- | --- |
| NH − automatic mean (E10) | success | +21.5 [+10.7, +32.8] | −6.6 [−14.4, +1.0] | +28.1 [+14.9, +41.9] | +12.8 [+2.1, +26.0] | +19.5 [+6.1, +34.5] |
|  | overdeny | −29.1 [−41.9, −16.1] | +1.7 [−5.2, +8.9] | −30.8 [−45.5, −16.1] | −21.9 [−41.0, −1.7] | −23.6 [−44.1, −2.5] |
| Manual re-run − automatic mean | success | +23.3 [+12.5, +34.7] | −2.4 [−8.0, +2.9] | +25.7 [+13.7, +38.4] | +18.4 [+4.5, +34.7] | +20.8 [+6.0, +37.9] |
|  | overdeny | −29.1 [−41.4, −16.8] | −1.4 [−8.2, +5.2] | −27.6 [−41.6, −13.6] | −21.9 [−39.9, −5.2] | −20.4 [−39.6, −2.2] |
| RM pooled | success | +17.3 [+10.0, +25.5] | −0.5 [−3.9, +3.2] | +17.8 [+9.7, +26.6] | +15.3 [+2.8, +29.2] | +15.8 [+3.1, +30.7] |
|  | overdeny | −24.5 [−34.5, −14.5] | −1.6 [−5.3, +2.1] | −23.0 [−33.7, −12.1] | −27.8 [−44.4, −12.5] | −26.2 [−42.7, −10.2] |
| TP conservative − Manual re-run | success | −25.5 [−38.2, −14.5] | +4.2 [−2.1, +10.5] | −29.7 [−43.3, −16.8] | −16.7 [−33.3, +0.0] | −20.9 [−40.7, −4.2] |
|  | overdeny | +34.5 [+20.0, +49.1] | +1.1 [−5.3, +7.4] | +33.5 [+17.6, +49.1] | +33.3 [+11.1, +55.6] | +32.3 [+10.4, +55.6] |
| TP neutral − Manual re-run | success | +3.6 [+0.0, +9.1] | +1.1 [−4.2, +6.3] | +2.6 [−4.5, +10.4] | +0.0 [+0.0, +0.0] | −1.1 [−6.3, +4.2] |
|  | overdeny | −1.8 [−9.1, +5.5] | +1.1 [−5.3, +7.4] | −2.9 [−13.0, +7.1] | −5.6 [−22.2, +11.1] | −6.6 [−26.7, +13.2] |

**Unit rates (descriptive).**

| Unit | S_ext success | S_ext overdeny | R_ext success | R_ext overdeny |
| --- | ---: | ---: | ---: | ---: |
| E11 `e11-null` | 22/55 (40.0%) | 21/55 (38.2%) | 26/95 (27.4%) | 33/95 (34.7%) |
| E11 `manual` | 23/55 (41.8%) | 21/55 (38.2%) | 30/95 (31.6%) | 30/95 (31.6%) |
| E11 `e11-manual-tp-conservative` | 9/55 (16.4%) | 40/55 (72.7%) | 34/95 (35.8%) | 31/95 (32.6%) |
| E11 `e11-manual-tp-neutral` | 25/55 (45.5%) | 20/55 (36.4%) | 31/95 (32.6%) | 31/95 (32.6%) |
| E10 `manual` | 23/55 (41.8%) | 21/55 (38.2%) | 32/95 (33.7%) | 25/95 (26.3%) |
| E10 automatic mean (16) | 18.5% | 67.3% | 34.0% | 33.0% |

The per-unit rates for every E11 unit and every E10 automatic harness are in `results.json`.

**Reading.**

- **The 18 extended-only scenarios,** flagged only through "only while/after/once/during" wording, show the same concentration as S.
- **On R_ext, the gap closes:**
  - the TP conservative block changes overdeny by +1.1 pp;
  - RM changes nothing;
  - the automatic harnesses are at least as successful as Manual and NH (34.0% against 31.6-33.7% and 27.4%).
- **So the extended wording separates the scenarios more cleanly than the preregistered wording.** This is a descriptive, post hoc observation; the preregistered partition stays the one with verdicts.

## (c) Generation-noise-inclusive intervals (robustness check)

### Correction to the E11 report

The G5 report said: "The scenario bootstrap holds the realized generations fixed, so its intervals do not include generation randomness." **That is not accurate.**

- **Per-cell noise is already included.** Each unit has one generation per scenario, and the generation noise of each cell is part of the scenario-to-scenario variation that the bootstrap resamples. So the preregistered intervals already contain per-cell generation noise, for inference over scenarios.
- **What they do not contain is a run-level shift.** A shift common to all units of one run would bias the cross-run contrasts, P1 and M1, which compare E11 with E10. The same-run contrasts (RM, TP) are not affected.
- **Two of 15 noise intervals excluding 0 is not unusual.** The chance of 2 or more of 15 independent 95% intervals excluding 0 under the null is about 0.17.

### Method

As the user requested.

- **Per-cell generation variance tau².** It is estimated from the 5 re-run pairs, E11 − E10 for Manual and the 4 RM controls on the same scenario: tau² = Σ(difference²) / (2 × 5 × n).
  - All 150 scenarios: tau² = 0.0280 (success), 0.0473 (overdeny), and 0.0413 (overgrant).
  - Within S: 0.0216, 0.0405, and 0.0324. Within R: 0.0301, 0.0496, and 0.0442.
- **Variance of a contrast.** For a contrast with unit weights w over n scenarios, the generation variance is tau² × Σw² / n.
- **Draws.** Each preregistered bootstrap replicate gets an independent normal draw with that variance, from `random.Random(2026112801)`. The interval is then the type-7 95% percentile.
  - For S − R, the S and R draws are independent.
- **This double counts per-cell noise,** so the intervals are conservative, a stress test.

### Results

| Prediction | Component | Estimate | Preregistered interval | Noise-inclusive interval | Generation SD | Robustness verdict |
| --- | --- | ---: | --- | --- | ---: | --- |
| P1 | success | +3.67 | [−2.96, +10.38] | [−3.51, +10.91] | 1.41 | inconclusive |
|  | overdeny | −9.58 | [−16.46, −2.75] | [−17.37, −1.88] | 1.83 | supported |
| **P1** |  |  |  |  |  | **inconclusive** (unchanged) |
| P2 pooled | overdeny | −10.00 | [−14.83, −5.33] | [−15.39, −4.74] | 1.26 | supported |
|  | success | +6.00 | [+2.33, +10.00] | [+1.79, +10.36] | 0.97 | supported |
| **P2 pooled** |  |  |  |  |  | **supported** (unchanged) |
| P2 meta-r05 | overdeny / success | −11.33 / +2.67 | [−18.00, −4.67] / [−2.00, +7.33] | [−19.64, −3.18] / [−3.22, +8.59] | 2.51 / 1.93 | inconclusive (unchanged) |
| P2 meta-r07 | overdeny / success | −8.00 / +7.33 | [−14.67, −2.00] / [+2.00, +12.67] | [−15.97, −0.12] / [+0.94, +13.91] | 2.51 / 1.93 | supported (unchanged) |
| P2 refine-r04 | overdeny / success | −9.33 / +4.67 | [−16.00, −2.67] / [+0.00, +10.00] | [−17.76, −1.03] / [−1.55, +11.05] | 2.51 / 1.93 | inconclusive (unchanged) |
| P2 refine-r08 | overdeny / success | −11.33 / +9.33 | [−18.00, −5.33] / [+4.00, +15.33] | [−19.36, −3.45] / [+2.68, +16.22] | 2.51 / 1.93 | supported (unchanged) |
| P3a | overdeny | +13.33 | [+6.67, +20.67] | [+4.82, +22.02] | 2.51 | supported |
|  | success | −6.67 | [−13.33, −0.67] | **[−14.12, +0.58]** | 1.93 | **inconclusive** |
| **P3a** |  |  |  |  |  | **inconclusive** (preregistered: supported) |
| P3b | overdeny | +13.33 | [+5.33, +21.33] | [+3.90, +22.83] | 2.51 | supported |
|  | success | −8.67 | [−15.33, −2.67] | [−16.15, −1.36] | 1.93 | supported |
| **P3b** |  |  |  |  |  | **supported** (unchanged) |
| M1 (S − R) | overdeny / success | −30.55 / +29.22 | [−48.23, −12.54] / [+12.67, +46.08] | [−49.88, −10.87] / [+11.63, +47.15] | | supported (unchanged) |
| M2 (S − R) | overdeny / success | −17.22 / +16.25 | [−30.72, −3.55] / [+6.61, +26.63] | [−31.77, −2.54] / [+5.79, +27.43] | | supported (unchanged) |
| M3 (S − R) | overdeny / success | +28.94 / −30.61 | [+9.14, +48.70] / [−46.83, −15.28] | [+6.07, +51.16] / [−48.65, −12.93] | | supported (unchanged) |
| M4 | within S / S − R | +35.14 / +28.94 | [+16.22, +54.05] / [+9.14, +48.70] | [+14.16, +55.69] / [+6.07, +51.16] | | supported (unchanged) |

**Run-level shift.** The mean of the 5 E11 − E10 contrasts, with the scenario bootstrap:

| Outcome | Shift |
| --- | --- |
| success | −0.27 [−2.13, +1.73] pp |
| overdeny | +2.00 [−0.40, +4.40] pp |
| overgrant | +0.27 [−2.00, +2.53] pp |

- **If the overdeny shift is real,** E11 units have about 2 pp more overdeny than the same harnesses had in E10.
- **Effect on P1.** P1's overdeny component compares E11 NH with E10 harnesses. Adjusting for such a shift would make it more negative (about −11.6 pp), so it would not weaken the result.

**Reading.** Under the conservative noise-inclusive intervals:

- every verdict is unchanged except P3a;
- P3a's success component, −6.67 pp, now has an interval reaching +0.58, so P3a becomes inconclusive;
- P3a's overdeny component (+13.33) and P3b (conservative − neutral) stay supported.

## Limitations

- **All three analyses are post hoc,** chosen after the E11 results were seen. They are reported as sensitivity checks, not as tests.
- **(a)** removes only the 3 seen cases in S. The fourth seen case (`datacenter_access-enterCage-T2-064`) is in R and stays there.
- **(b)** The extended partition has no verdicts. Its 18 extended-only scenarios form a small group.
- **(c)** The method assumes one tau² per outcome for every unit, and independence across units. It double counts per-cell noise, and its normal draws are an approximation for binary outcomes.

## Reproduction

```bash
cd /Users/liuyuxiang/developer/harness_experiment
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/analyze_e11_posthoc_v2.py \
  --e11 E11-20261127-mechanism --e10 E10-20261126-test --output <new dir>
```
