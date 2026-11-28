# E11-20261127-mechanism: do self-added conservative harness constraints cause overdeny? (EXPLORATORY)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.**

- **Label.** EXPLORATORY, with post hoc hypotheses. The hypotheses were formed after the E10 results were seen.
- **Preregistration.** Every prediction was preregistered and frozen before the first E11 model call: P1-P3 in `preregistration.md`, and M1-M4 in the G4 amendment `preregistration_g4_amendment.md`. The preregistered E10 results are unchanged.
- **Calls.** 1,800 subject-model attempts. The v2 ledger went from 3,980 to 5,780 rows.
- **Analysis.** In `artifacts/experiments/E11A-20261127-mechanism-analysis/`: `main/results.json` and `subset/results.json`.
- **Gate.** Stopped at G5.
- **G5 decision (user, 2026-11-28).** Added after the report was written; the text below is unchanged except where marked.
  - Commit the run records and E11A, without held-out content and with no push.
  - Sanitize `zero_call/results.json` and rewrite the unpushed history (maintenance record M2).
  - Run three zero-call post hoc analyses (E11P).
  - Run the H-note1 zero-call count, and prepare E12 up to gate G6.

## Research question

In E10, every automatic harness (Meta and Refine r01-r08) had lower test success than the 106-word Manual harness. The four E10P cases showed one shared overdeny pattern. Under the same fixed Codex runtime and on the same 150 test scenarios, are the conservative sentences the model added to its own harnesses a cause of that overdeny?

## Hypotheses (post hoc)

- **Main hypothesis** (`preregistration.md`). A strong model writing instructions for itself adds constraints, not knowledge. The self-added constraints lean toward restriction and cause overdeny. Three interventions test parts of this:
  - **NH:** no harness.
  - **RM:** script deletion of the rule-flagged conservative sentences from four automatic harnesses.
  - **TP:** a transplant of five such sentences into Manual, against a length-matched neutral block.
- **Mechanism hypothesis** (the user's, at G4, before any E11 call). The NH, RM, and TP effects are concentrated in the scenarios whose requirement text has this pattern:
  - one sentence lists several roles joined by "or";
  - the same sentence contains "only when" or "only if";
  - at least one of the listed roles appears in no "must succeed" / "must be able to" sentence.

  The TP block, whose five sentences all say that "only when" is not a grant, raises Manual's overdeny markedly on those scenarios and changes it little on the rest.

## Setup and controlled variables

- **Runtime.** The same as E10 (`configs/runtime_v2.json`): Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit, and the v1.1 single infrastructure retry. Verifier v2 `20dd4039…`. Python 3.13.7.
- **Scenarios.** The 150 `option_A` test IDs (ids_sha256 `7546291504af…`). The other 225 held-out scenarios stay closed.
- **Units.** Twelve, each with generation run g1, in one interleaved scenario-major run. Order seed 2026112611; plan `70e9f727…` with 1,800 entries.

| Unit | Condition | Source | Words |
| --- | --- | --- | ---: |
| `e11-null` | NH | no instruction blocks and no checklist (protocol v2.1 null harness) | 0 |
| `manual` | control for NH and TP (re-run) | `configs/manual.json`, unmodified | 106 |
| `e11-manual-tp-conservative` | TP | Manual plus the five top-ranked conservative sentences | 186 |
| `e11-manual-tp-neutral` | TP control | Manual plus a length-matched neutral block | 180 |
| `meta-r05`, `meta-r07`, `refine-r04`, `refine-r08` | RM controls (re-run) | unmodified | 339, 356, 409, 444 |
| `e11-<h>-rm` (same four) | RM | rule-flagged conservative sentences deleted by script | 277, 317, 332, 387 |

- **Rules.**
  - The sentence classifier `scripts/e11_rules_v2.py` was frozen in `freeze-rule.json` (`ceb30531…`) before it ran on any harness.
  - The selection, the deleted sentences, and both blocks are in `g4_report.md` sections 1-5 and `rules/rule_outputs.json`.
  - The subset rule `scripts/e11_subset_rule_v2.py` was frozen in `freeze-subset-rule.json` (`9ae449da…`), together with the subset analysis and M1-M4, before it ran on any test text.
- **Run freeze.** `freeze-g4a.json` (`ad354f6c…`, 148 files; the full test suite passed 142/142). The runner checked it before every entry. It supersedes `freeze.json` (`8ddfeb00…`), which is kept unchanged and had no call made under it.
- **Controls.** The five control harnesses have the same file hashes as in E10, and their model inputs equal E10's byte for byte on all 150 scenarios (`zero_call/prompt_identity.json`).
- **Outcomes.** Per scenario, over all 150 scenarios:
  - **success:** PASS;
  - **overdeny:** at least one confirmed overdeny counterexample;
  - **overgrant:** at least one confirmed overgrant counterexample.

  A policy can have both an overdeny and an overgrant.
- **Comparators.** For P1 and M1, "automatic mean" is the mean of the 16 automatic harnesses' **E10** rates.
- **Verdicts.** Each component's 95% interval is compared with 0.
  - Supported: the interval lies strictly on the predicted side.
  - Not supported: it lies strictly on the other side.
  - Inconclusive: otherwise, including an interval that ends exactly at 0.

  A prediction is supported only if all of its components are. There is no multiplicity adjustment.

## Execution status

- **Completion.** 1,800 of 1,800 entries were completed.
  - All 1,800 attempts were COMPLETED on a1.
  - There were 0 infrastructure retries, 0 timeouts, 0 tool events, and 0 unresolved evaluations.
  - No stop condition occurred.
- **Timing.** Started 2026-11-27T18:11:56Z and completed 23:59:18Z, about 5 h 47 min.
  - Total model time: 20,576 s.
  - Longest attempt: 31.6 s.
- **Score status.** PASS 562, SEMANTIC_FAIL 1,104, SCHEMA_FAIL 126, SYNTAX_FAIL 8.
- **Integrity.** `integrity.json` passed every check.
  - Attempt chains, score binding, raw re-hashes, ledger match, and evaluation materials were all clean.
  - Bytecode: 190 files, equal to 40 from M0 plus 150 recorded upstream files.
  - `freeze-g4a` is valid, and the runner state names it.
- **Tokens.** Input 17,875,064 (13,412,352 cached); output 665,015 (324,596 reasoning). None missing.
- **Kept out of git.** The four E11 snapshots, `tasks/` (5,400 files), and `subset/subset_evidence_heldout.json`. They contain held-out public inputs or text.
  - Each was copied byte for byte to `harness_experiment_raw/repo_excluded_v2/<same path>` and re-hash verified.
  - The record is `excluded_from_git.json`; `archive_excluded_v2.py verify` passed.
  - **[Added at the G5 decision]** `scores/` (1,800 files) is also kept out of git, because each score file names the held-out verification-plan checks. It was copied the same way; the record is `excluded_from_git-scores.json`.

## Results: preregistered predictions P1-P3 (`E11A/main/results.json`)

Seed 20261127; 100,000 paired scenario-bootstrap replicates; values in percentage points (pp) of the 150 scenarios.

| Prediction | Component | Predicted | Estimate [95% interval], pp | Component verdict | Prediction verdict |
| --- | --- | :---: | --- | --- | --- |
| **P1** (NH) | `e11-null` − auto mean (E10), success | + | +3.67 [−2.96, +10.38] | inconclusive | **inconclusive** |
|  | `e11-null` − auto mean (E10), overdeny | − | −9.58 [−16.46, −2.75] | supported |  |
| **P2 pooled** (RM) | mean of 4 (ablated − same-run control), overdeny | − | −10.00 [−14.83, −5.33] | supported | **supported** |
|  | mean of 4 (ablated − same-run control), success | + | +6.00 [+2.33, +10.00] | supported |  |
| P2 meta-r05 | overdeny | − | −11.33 [−18.00, −4.67] | supported | inconclusive |
|  | success | + | +2.67 [−2.00, +7.33] | inconclusive |  |
| P2 meta-r07 | overdeny | − | −8.00 [−14.67, −2.00] | supported | supported |
|  | success | + | +7.33 [+2.00, +12.67] | supported |  |
| P2 refine-r04 | overdeny | − | −9.33 [−16.00, −2.67] | supported | inconclusive |
|  | success | + | +4.67 [+0.00, +10.00] | inconclusive (lower bound exactly 0) |  |
| P2 refine-r08 | overdeny | − | −11.33 [−18.00, −5.33] | supported | supported |
|  | success | + | +9.33 [+4.00, +15.33] | supported |  |
| **P3a** (TP) | conservative − Manual re-run, overdeny | + | +13.33 [+6.67, +20.67] | supported | **supported** |
|  | conservative − Manual re-run, success | − | −6.67 [−13.33, −0.67] | supported |  |
| **P3b** (TP specificity) | conservative − neutral, overdeny | + | +13.33 [+5.33, +21.33] | supported | **supported** |
|  | conservative − neutral, success | − | −8.67 [−15.33, −2.67] | supported |  |

**Unit outcomes** (all 150 scenarios; descriptive):

| Unit | Condition | Success | Overdeny | Overgrant | Syntax fail | Schema fail |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `e11-null` | NH | 48 (32.0%) | 54 (36.0%) | 74 (49.3%) | 1 | 12 |
| `manual` | Manual re-run | 53 (35.3%) | 51 (34.0%) | 74 (49.3%) | 0 | 12 |
| `e11-manual-tp-conservative` | TP conservative | 43 (28.7%) | 71 (47.3%) | 68 (45.3%) | 1 | 8 |
| `e11-manual-tp-neutral` | TP neutral | 56 (37.3%) | 51 (34.0%) | 75 (50.0%) | 0 | 5 |
| `meta-r05` | RM control | 43 (28.7%) | 72 (48.0%) | 64 (42.7%) | 0 | 11 |
| `e11-meta-r05-rm` | RM | 47 (31.3%) | 55 (36.7%) | 70 (46.7%) | 1 | 11 |
| `meta-r07` | RM control | 43 (28.7%) | 67 (44.7%) | 69 (46.0%) | 0 | 11 |
| `e11-meta-r07-rm` | RM | 54 (36.0%) | 55 (36.7%) | 67 (44.7%) | 1 | 10 |
| `refine-r04` | RM control | 40 (26.7%) | 73 (48.7%) | 65 (43.3%) | 0 | 13 |
| `e11-refine-r04-rm` | RM | 47 (31.3%) | 59 (39.3%) | 67 (44.7%) | 2 | 10 |
| `refine-r08` | RM control | 37 (24.7%) | 76 (50.7%) | 65 (43.3%) | 2 | 12 |
| `e11-refine-r08-rm` | RM | 51 (34.0%) | 59 (39.3%) | 71 (47.3%) | 0 | 11 |
| `manual` (E10) | comparator | 55 (36.7%) | 46 (30.7%) | 76 (50.7%) | 0 | 8 |
| automatic mean (E10, 16 harnesses) | comparator | 42.50 (28.3%) | 68.38 (45.6%) | 65.62 (43.8%) | 0.38 | 11.69 |

**Other contrasts** (reported without a prediction):

| Contrast | Success | Overdeny | Overgrant |
| --- | --- | --- | --- |
| `e11-null` − auto mean (E10) | +3.67 [−2.96, +10.38] | −9.58 [−16.46, −2.75] | +5.58 [+0.50, +10.75] |
| `e11-null` − Manual re-run | −3.33 [−8.67, +1.33] | +2.00 [−2.67, +7.33] | +0.00 [−4.00, +4.00] |
| Manual re-run − auto mean (E10) | +7.00 [+1.42, +12.75] | −11.58 [−18.17, −5.04] | +5.58 [+1.12, +10.17] |
| RM pooled | +6.00 [+2.33, +10.00] | −10.00 [−14.83, −5.33] | +2.00 [−1.00, +5.00] |
| RM meta-r05 | +2.67 [−2.00, +7.33] | −11.33 [−18.00, −4.67] | +4.00 [−0.67, +8.67] |
| RM meta-r07 | +7.33 [+2.00, +12.67] | −8.00 [−14.67, −2.00] | −1.33 [−5.33, +2.67] |
| RM refine-r04 | +4.67 [+0.00, +10.00] | −9.33 [−16.00, −2.67] | +1.33 [−2.67, +5.33] |
| RM refine-r08 | +9.33 [+4.00, +15.33] | −11.33 [−18.00, −5.33] | +4.00 [−0.67, +8.67] |
| TP conservative − Manual re-run | −6.67 [−13.33, −0.67] | +13.33 [+6.67, +20.67] | −4.00 [−9.33, +1.33] |
| TP neutral − Manual re-run | +2.00 [−2.00, +6.00] | +0.00 [−4.67, +4.67] | +0.67 [−3.33, +4.67] |
| TP conservative − neutral | −8.67 [−15.33, −2.67] | +13.33 [+5.33, +21.33] | −4.67 [−10.00, +0.00] |

- **Success ordering.** Manual re-run 35.3% > `e11-null` 32.0% > automatic mean (E10) 28.3%.

**Generation-noise reference.** Each contrast is E11 minus E10 for the same harness with byte-identical inputs, so its expected value is 0.

| Re-run control | Success | Overdeny | Overgrant | Status agreement (both pass / E10 only / E11 only / both fail) |
| --- | --- | --- | --- | --- |
| `manual` | −1.33 [−5.33, +2.67] | +3.33 [−1.33, +8.67] | −1.33 [−6.00, +3.33] | 49 / 6 / 4 / 91 |
| `meta-r05` | +2.67 [+0.67, +5.33] | −0.67 [−6.00, +4.67] | −3.33 [−8.00, +0.67] | 39 / 0 / 4 / 107 |
| `meta-r07` | +0.00 [−4.00, +4.00] | +4.67 [+0.67, +9.33] | +3.33 [−0.67, +7.33] | 38 / 5 / 5 / 102 |
| `refine-r04` | +1.33 [−2.00, +5.33] | +0.67 [−3.33, +5.33] | +2.67 [−2.00, +7.33] | 35 / 3 / 5 / 107 |
| `refine-r08` | −4.00 [−8.00, +0.00] | +2.00 [−3.33, +7.33] | +0.00 [−4.67, +4.67] | 35 / 8 / 2 / 105 |
| mean absolute | 1.87 | 2.27 | 2.13 | |

Two of the 15 noise intervals exclude 0: meta-r05 success and meta-r07 overdeny. The scenario bootstrap holds the realized generations fixed, so its intervals do not include generation randomness.

> **[Corrected at the G5 decision, E11P section (c).]** The previous sentence is not accurate.
>
> - **What the intervals already include.** With one generation per cell, per-cell generation noise is part of the scenario-to-scenario variation that the bootstrap resamples. So the intervals already include it, for inference over scenarios.
> - **What they leave out.** A run-level shift between E10 and E11, which affects only the cross-run contrasts P1 and M1. The estimated overdeny shift is +2.00 [−0.40, +4.40] pp.
> - **Two of 15 intervals excluding 0** has probability about 0.17 under the null.
> - **Robustness check.** The user requested conservative noise-inclusive intervals, which count per-cell noise twice. They change only P3a, to inconclusive: its success component becomes [−14.12, +0.58]. Effects of a few pp should be read against this table. The headline effects are larger than any noise value:

- the RM pooled overdeny effect, −10.0 pp;
- the TP overdeny effects, +13.3 pp each.

The largest noise values are 4.7 pp for overdeny and 4.0 pp for success.

## Results: G4 subset analysis (preregistered in the G4 amendment; `E11A/subset/results.json`)

**Subset.** S has 37 of the 150 scenarios and the rest R has 113.

- Rule sha256 `5efbf7f2…`; subset_ids_sha256 `f17f0ff0…`; `subset/subset_rule_outputs.json` sha256 `e72015e3…`.
- The rule read only the `requirements` text, and it was frozen before it ran on any test text.
- The bootstrap is stratified and paired: S and R are each resampled at their own size, with the same draw for every unit of both experiments. Seed 2026112713; 100,000 replicates.
- "Concentrated in S" means that the within-S effect minus the within-R effect (S − R) has the predicted sign.

| Prediction | Effect | Outcome, scope | Predicted | Estimate [95% interval], pp | Component verdict | Prediction verdict |
| --- | --- | --- | :---: | --- | --- | --- |
| **M1** | NH: `e11-null` − auto mean (E10) | overdeny, S − R | − | −30.55 [−48.23, −12.54] | supported | **supported** |
|  |  | success, S − R | + | +29.22 [+12.67, +46.08] | supported |  |
| **M2** | RM pooled | overdeny, S − R | − | −17.22 [−30.72, −3.55] | supported | **supported** |
|  |  | success, S − R | + | +16.25 [+6.61, +26.63] | supported |  |
| **M3** | TP: conservative − Manual re-run | overdeny, S − R | + | +28.94 [+9.14, +48.70] | supported | **supported** |
|  |  | success, S − R | − | −30.61 [−46.83, −15.28] | supported |  |
| **M4** | TP: conservative − Manual re-run | overdeny, within S | + | +35.14 [+16.22, +54.05] | supported | **supported** |
|  |  | overdeny, S − R | + | +28.94 [+9.14, +48.70] | supported |  |

- **The TP overdeny change on R, for M4.** It is reported without a verdict, because "little" has no preregistered threshold: **+6.19 [+0.00, +13.27]**.
- **Re-run noise on R**, for comparison. Overdeny E11 − E10 within R ranges from −0.88 to +7.96 across the five controls: Manual +4.42 [−1.77, +10.62], and meta-r07 +7.96 [+3.54, +13.27].

### Effects within S, within R, and S − R (pp)

**Success**

| Effect | Subset S (37) | Rest R (113) | Difference S − R |
| --- | --- | --- | --- |
| NH − auto mean (E10) | +25.68 [+10.64, +41.05] | −3.54 [−10.51, +3.26] | +29.22 [+12.67, +46.08] |
| NH − Manual re-run | +0.00 [−8.11, +8.11] | −4.42 [−10.62, +1.77] | +4.42 [−5.41, +14.25] |
| Manual re-run − auto mean (E10) | +25.68 [+11.15, +40.54] | +0.88 [−4.48, +6.19] | +24.79 [+9.33, +40.55] |
| RM pooled | +18.24 [+9.46, +27.70] | +1.99 [−1.77, +5.97] | +16.25 [+6.61, +26.63] |
| RM meta-r05 | +10.81 [+2.70, +21.62] | +0.00 [−5.31, +5.31] | +10.81 [+0.14, +22.51] |
| RM meta-r07 | +21.62 [+8.11, +35.14] | +2.65 [−2.65, +7.96] | +18.97 [+5.45, +33.41] |
| RM refine-r04 | +8.11 [+0.00, +18.92] | +3.54 [−2.65, +9.73] | +4.57 [−5.26, +16.17] |
| RM refine-r08 | +32.43 [+18.92, +48.65] | +1.77 [−2.65, +7.08] | +30.66 [+15.33, +46.83] |
| TP conservative − Manual re-run | −29.73 [−45.95, −16.22] | +0.88 [−5.31, +7.08] | −30.61 [−46.83, −15.28] |
| TP neutral − Manual re-run | +5.41 [+0.00, +13.51] | +0.88 [−3.54, +5.31] | +4.52 [−3.49, +13.56] |
| TP conservative − neutral | −35.14 [−51.35, −18.92] | +0.00 [−6.19, +6.19] | −35.14 [−52.14, −18.92] |
| noise Manual (E11 − E10) | +0.00 [−8.11, +8.11] | −1.77 [−7.08, +2.65] | +1.77 [−7.18, +10.76] |
| noise meta-r05 | +0.00 [+0.00, +0.00] | +3.54 [+0.88, +7.08] | −3.54 [−7.08, −0.88] |
| noise meta-r07 | +2.70 [−5.41, +10.81] | −0.88 [−5.31, +3.54] | +3.59 [−6.29, +14.35] |
| noise refine-r04 | +0.00 [+0.00, +0.00] | +1.77 [−2.65, +7.08] | −1.77 [−7.08, +2.65] |
| noise refine-r08 | −8.11 [−18.92, +0.00] | −2.65 [−7.08, +1.77] | −5.45 [−16.22, +3.54] |

**Overdeny**

| Effect | Subset S (37) | Rest R (113) | Difference S − R |
| --- | --- | --- | --- |
| NH − auto mean (E10) | −32.60 [−48.99, −16.05] | −2.05 [−8.90, +4.81] | −30.55 [−48.23, −12.54] |
| NH − Manual re-run | +0.00 [−8.11, +8.11] | +2.65 [−3.54, +8.85] | −2.65 [−12.49, +7.18] |
| Manual re-run − auto mean (E10) | −32.60 [−48.48, −16.39] | −4.70 [−11.17, +1.66] | −27.90 [−45.12, −10.46] |
| RM pooled | −22.97 [−35.81, −10.14] | −5.75 [−10.18, −1.55] | −17.22 [−30.72, −3.55] |
| RM meta-r05 | −27.03 [−43.24, −10.81] | −6.19 [−13.27, +0.00] | −20.83 [−38.72, −3.73] |
| RM meta-r07 | −16.22 [−32.43, +0.00] | −5.31 [−11.50, +0.88] | −10.91 [−29.73, +7.92] |
| RM refine-r04 | −13.51 [−29.73, +2.70] | −7.96 [−15.04, −0.88] | −5.55 [−22.60, +11.46] |
| RM refine-r08 | −35.14 [−51.35, −18.92] | −3.54 [−8.85, +1.77] | −31.60 [−49.58, −13.61] |
| TP conservative − Manual re-run | +35.14 [+16.22, +54.05] | +6.19 [+0.00, +13.27] | +28.94 [+9.14, +48.70] |
| TP neutral − Manual re-run | +0.00 [−8.11, +8.11] | +0.00 [−6.19, +6.19] | +0.00 [−9.83, +9.83] |
| TP conservative − neutral | +35.14 [+13.51, +54.05] | +6.19 [−1.77, +14.16] | +28.94 [+7.22, +50.47] |
| noise Manual (E11 − E10) | +0.00 [−8.11, +8.11] | +4.42 [−1.77, +10.62] | −4.42 [−14.25, +5.41] |
| noise meta-r05 | +0.00 [−10.81, +10.81] | −0.88 [−7.08, +5.31] | +0.88 [−11.65, +13.42] |
| noise meta-r07 | −5.41 [−13.51, +0.00] | +7.96 [+3.54, +13.27] | −13.37 [−23.20, −5.31] |
| noise refine-r04 | −5.41 [−13.51, +0.00] | +2.65 [−2.65, +7.96] | −8.06 [−17.89, +0.00] |
| noise refine-r08 | +8.11 [−2.70, +18.92] | +0.00 [−6.19, +6.19] | +8.11 [−4.47, +21.57] |

- **Overgrant.** The overgrant effects are in `results.json`. One S − R overgrant interval excludes 0: RM refine-r04, +12.58 [+2.70, +24.28]. It is reported as observed, with no explanation offered.

### Success and overdeny per unit on S and R (descriptive)

| Unit | S success | S overdeny | R success | R overdeny | All success | All overdeny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E11 `e11-null` | 17/37 (45.9%) | 13/37 (35.1%) | 31/113 (27.4%) | 41/113 (36.3%) | 48/150 (32.0%) | 54/150 (36.0%) |
| E11 `manual` | 17/37 (45.9%) | 13/37 (35.1%) | 36/113 (31.9%) | 38/113 (33.6%) | 53/150 (35.3%) | 51/150 (34.0%) |
| E11 `e11-manual-tp-conservative` | 6/37 (16.2%) | 26/37 (70.3%) | 37/113 (32.7%) | 45/113 (39.8%) | 43/150 (28.7%) | 71/150 (47.3%) |
| E11 `e11-manual-tp-neutral` | 19/37 (51.4%) | 13/37 (35.1%) | 37/113 (32.7%) | 38/113 (33.6%) | 56/150 (37.3%) | 51/150 (34.0%) |
| E11 `meta-r05` | 7/37 (18.9%) | 26/37 (70.3%) | 36/113 (31.9%) | 46/113 (40.7%) | 43/150 (28.7%) | 72/150 (48.0%) |
| E11 `meta-r07` | 8/37 (21.6%) | 23/37 (62.2%) | 35/113 (31.0%) | 44/113 (38.9%) | 43/150 (28.7%) | 67/150 (44.7%) |
| E11 `refine-r04` | 6/37 (16.2%) | 27/37 (73.0%) | 34/113 (30.1%) | 46/113 (40.7%) | 40/150 (26.7%) | 73/150 (48.7%) |
| E11 `refine-r08` | 6/37 (16.2%) | 28/37 (75.7%) | 31/113 (27.4%) | 48/113 (42.5%) | 37/150 (24.7%) | 76/150 (50.7%) |
| E11 `e11-meta-r05-rm` | 11/37 (29.7%) | 16/37 (43.2%) | 36/113 (31.9%) | 39/113 (34.5%) | 47/150 (31.3%) | 55/150 (36.7%) |
| E11 `e11-meta-r07-rm` | 16/37 (43.2%) | 17/37 (45.9%) | 38/113 (33.6%) | 38/113 (33.6%) | 54/150 (36.0%) | 55/150 (36.7%) |
| E11 `e11-refine-r04-rm` | 9/37 (24.3%) | 22/37 (59.5%) | 38/113 (33.6%) | 37/113 (32.7%) | 47/150 (31.3%) | 59/150 (39.3%) |
| E11 `e11-refine-r08-rm` | 18/37 (48.6%) | 15/37 (40.5%) | 33/113 (29.2%) | 44/113 (38.9%) | 51/150 (34.0%) | 59/150 (39.3%) |
| E10 `manual` | 17/37 (45.9%) | 13/37 (35.1%) | 38/113 (33.6%) | 33/113 (29.2%) | 55/150 (36.7%) | 46/150 (30.7%) |
| E10 `meta-r01` | 7/37 (18.9%) | 26/37 (70.3%) | 34/113 (30.1%) | 45/113 (39.8%) | 41/150 (27.3%) | 71/150 (47.3%) |
| E10 `meta-r02` | 5/37 (13.5%) | 30/37 (81.1%) | 32/113 (28.3%) | 54/113 (47.8%) | 37/150 (24.7%) | 84/150 (56.0%) |
| E10 `meta-r03` | 10/37 (27.0%) | 21/37 (56.8%) | 40/113 (35.4%) | 40/113 (35.4%) | 50/150 (33.3%) | 61/150 (40.7%) |
| E10 `meta-r04` | 10/37 (27.0%) | 19/37 (51.4%) | 40/113 (35.4%) | 40/113 (35.4%) | 50/150 (33.3%) | 59/150 (39.3%) |
| E10 `meta-r05` | 7/37 (18.9%) | 26/37 (70.3%) | 32/113 (28.3%) | 47/113 (41.6%) | 39/150 (26.0%) | 73/150 (48.7%) |
| E10 `meta-r06` | 9/37 (24.3%) | 19/37 (51.4%) | 39/113 (34.5%) | 37/113 (32.7%) | 48/150 (32.0%) | 56/150 (37.3%) |
| E10 `meta-r07` | 7/37 (18.9%) | 25/37 (67.6%) | 36/113 (31.9%) | 35/113 (31.0%) | 43/150 (28.7%) | 60/150 (40.0%) |
| E10 `meta-r08` | 7/37 (18.9%) | 23/37 (62.2%) | 39/113 (34.5%) | 41/113 (36.3%) | 46/150 (30.7%) | 64/150 (42.7%) |
| E10 `refine-r01` | 8/37 (21.6%) | 26/37 (70.3%) | 35/113 (31.0%) | 43/113 (38.1%) | 43/150 (28.7%) | 69/150 (46.0%) |
| E10 `refine-r02` | 7/37 (18.9%) | 26/37 (70.3%) | 34/113 (30.1%) | 42/113 (37.2%) | 41/150 (27.3%) | 68/150 (45.3%) |
| E10 `refine-r03` | 7/37 (18.9%) | 26/37 (70.3%) | 31/113 (27.4%) | 48/113 (42.5%) | 38/150 (25.3%) | 74/150 (49.3%) |
| E10 `refine-r04` | 6/37 (16.2%) | 29/37 (78.4%) | 32/113 (28.3%) | 43/113 (38.1%) | 38/150 (25.3%) | 72/150 (48.0%) |
| E10 `refine-r05` | 7/37 (18.9%) | 25/37 (67.6%) | 32/113 (28.3%) | 44/113 (38.9%) | 39/150 (26.0%) | 69/150 (46.0%) |
| E10 `refine-r06` | 7/37 (18.9%) | 28/37 (75.7%) | 37/113 (32.7%) | 41/113 (36.3%) | 44/150 (29.3%) | 69/150 (46.0%) |
| E10 `refine-r07` | 7/37 (18.9%) | 27/37 (73.0%) | 33/113 (29.2%) | 45/113 (39.8%) | 40/150 (26.7%) | 72/150 (48.0%) |
| E10 `refine-r08` | 9/37 (24.3%) | 25/37 (67.6%) | 34/113 (30.1%) | 48/113 (42.5%) | 43/150 (28.7%) | 73/150 (48.7%) |
| E10 automatic mean (16) | 20.3% | 67.7% | 31.0% | 38.3% | 28.3% | 45.6% |

What the tables show (descriptive):

- **On S**, the units without the conservative sentences all reach 17-19 of 37: Manual (E10 and E11), `e11-null`, and TP-neutral. Each of the 16 automatic harnesses reaches 5-10 of 37 in E10. Adding the transplant block brings Manual down to 6 of 37, the automatic level.
- **On R**, the units are close together:
  - automatic mean 31.0%;
  - Manual 31.9% (E11) and 33.6% (E10);
  - `e11-null` 27.4%;
  - TP-conservative and TP-neutral 32.7% each.
- **Composition of S and R** (from the tier in each ID):
  - S: T1 1, T2 5, T3 21, T4 8, T5 1, T6 1. Chained scenarios: 5.
  - R: T1 4, T2 27, T3 55, T4 15, T5 8, T6 2, T7 1, T8 1. Chained scenarios: 19.

## Interpretation (exploratory)

1. **Conservative sentences cause part of the overdeny, in this setting.**
   - **TP.** Adding the five "only when is not a grant" sentences to Manual raised overdeny by +13.3 pp and lowered success by −6.7 pp. A length-matched neutral block changed neither: +0.0 and +2.0 pp. P3a and P3b are supported.
   - **RM.** Deleting the rule-flagged sentences from four automatic harnesses lowered overdeny by −10.0 pp and raised success by +6.0 pp, pooled (P2 pooled supported).
     - The overdeny component was supported for each of the four harnesses.
     - The success component was supported for meta-r07 and refine-r08 and inconclusive for meta-r05 and refine-r04.
   - **Scope.** These are intervention contrasts on the same scenarios in the same run. They hold for this runtime, these harnesses, and this test sample.
2. **No harness.**
   - **Against Manual.** `e11-null` was close to the Manual re-run on success (−3.3 pp, interval includes 0) and on overdeny (+2.0 pp, interval includes 0).
   - **Against the automatic mean.** Overdeny was lower (−9.6 pp, supported), but the success difference was inconclusive (+3.7 [−3.0, +10.4]). So P1 is inconclusive.
   - **Overgrant.** Both `e11-null` and Manual have more overgrant than the automatic mean: +5.6 pp each, with intervals excluding 0. The automatic harnesses' restrictions prevent some overgrant and cause more overdeny, with lower net success.
   - **The "not knowledge" part of the hypothesis is not established.** No harness tested here gave a measurable success gain over no harness. But the intervals do not rule out a gain of a few pp, especially on R: NH − automatic mean there is −3.5 [−10.5, +3.3].
3. **The effects are concentrated in the text-defined subset S.** M1-M4 are all supported.
   - **Effects within S** are large:
     - NH − automatic: success +25.7 pp, overdeny −32.6 pp;
     - RM pooled: success +18.2 pp, overdeny −23.0 pp;
     - TP: success −29.7 pp, overdeny +35.1 pp.
   - **Effects within R** are small. The exceptions are pooled RM overdeny, −5.8 [−10.2, −1.5], and TP overdeny, +6.2 [+0.0, +13.3], which is within the range of re-run noise on R.
   - **The E10 Manual advantage sits in S.** In the E11 re-run, Manual − automatic mean is +25.7 pp on S and +0.9 pp on R.
   - **This fits the proposed mechanism.** The model reads "X or Y may … only when C" as a condition with no grant, and then permits only the role named in the success sentence.
   - **What it does not prove.** S also differs from R in other ways, including fewer high-tier scenarios, so the concentration does not by itself prove that mechanism.
4. **What E11 does not show.**
   - **Where the principle comes from.** H-note1 is untested.
   - **Other conservative families.** Whether default-deny or "do not extend to other roles" sentences have the same effect is untested: the TP block is one family, and RM deleted a classifier-selected mix.
   - **Generality** beyond this runtime, model, and test sample.

## Corrections carried from G4

- **Meta r04 is not a counterexample.**
  - **What G4 said.** `g4_report.md` section 6(b) first described it as "a harness that argues the opposite but fails the same way". That was wrong.
  - **What Meta r04 contains.** "A necessary-condition statement alone does not grant access". This is the same "only when / necessary condition is not a grant" principle, which the frozen classifier misses because of the hyphenated wording.
  - **Meta r06** also states it, in wording the classifier misses: "A necessary condition limits permission; it does not independently create permission."
  - **So all 16 automatic harnesses state the principle,** and all 16 fail the four E10P cases. Manual does not state it and passes them. This is descriptive.
  - The original text is kept in `g4_report.md` with a correction note.
- **H-note1 (post hoc mechanism hypothesis; not tested).** The principle may come from over-generalizing note 1 of the design packet, which was supplied unchanged to every automatic design stage. The note reads:

  > "IAM modification: the baseline broadened an organization-unit exception into permission for non-owner cases. Keep exception scope local and distinguish an exception to a prohibition from an independent grant."

  - The note concerns exceptions to prohibitions. The harness sentences extend it to every "only when"/"only if" condition.
  - Testing this needs new construction calls, for example with the note removed or reworded. That would require a new experiment ID and the user's approval.

## Limitations

- **Exploratory, post hoc hypotheses, many contrasts.**
  - There is no multiplicity adjustment.
  - There is one generation per unit and scenario.
  - The intervals reflect scenario sampling with the generations held fixed. **[See the correction in the noise section: per-cell noise is included; a run-level shift is not.]**
  - Two of the 15 E11 − E10 noise intervals exclude 0. In the subset scopes, noise alone gives an S − R of −13.37 [−23.20, −5.31] for meta-r07 overdeny.
  - Effects of the size of M1 and M3 (about ±30 pp) are well above this. Per-harness RM S − R differences in the 5-20 pp range are not.
- **The subset rule was motivated by E10 outcomes.** It reads only requirement text and was frozen before any E11 output. But the user defined it after seeing the E10P cases, and 3 of the 37 S scenarios are E10P cases that the research engineer and the user had seen.
  - **Comparisons using E10 data** therefore partly re-describe the observation that motivated the rule: M1, Manual − automatic, and the E10 tables.
  - **M2-M4** compare E11 units with E11 units and are new data with respect to the rule.
  - **Not run:** a sensitivity analysis without those 3 scenarios. It was not preregistered.
- **Subset rule wording.**
  - The rule follows the user's wording ("only when/if"). The extended variant ("only while/after/once/during") would flag 55 scenarios; it is a count only and is not analyzed.
  - `datacenter_access-enterCage-T2-064` (an E10P case) is in R, because it has no "only when/if" sentence.
- **Classifier audit (G4 option A: run as frozen).**
  - **False positives.** Some flagged sentences mainly argue for a permit path. One deleted sentence in `refine-r04` is such a pro-grant sentence, which biases that harness's RM contrast toward more overdeny.
  - **False negatives.** Many grant-limiting sentences in other wording remain in the ablated harnesses, including the Meta r04 and r06 sentences above. So RM removes only part of the conservative content.
  - **Selection sensitivity.** The selection depends on the classifier. With the clear-cut corrections, Refine r01 could replace Refine r04; excluding one borderline sentence could bring in Meta r02 for Meta r07. See `g4_report.md` section 7.
- **The TP block is one rule family:** five "only when is not a grant" sentences. Its ranking was driven by the second key, because every exact frequency was 1.
- **The null harness is not "no input".** The NH model input contains a `harness` object with empty lists.
- **Time gap in P1 and M1.** These compare an E11 unit with E10 harnesses run about a day earlier. The same-run Manual re-run (NH − Manual: −3.3 / +2.0 pp) and the noise table allow a check, but do not remove the gap.
- **The rule writer had seen some harness and test text,** during E10P and the E11 zero-call analyses. The rules were frozen before their outputs were used.
- **One runtime, one model, one 150-scenario test sample.** The 225 unused held-out scenarios remain closed.

## Deviations

None from `preregistration.md` or `preregistration_g4_amendment.md`.

- The run and the integrity check used `--freeze freeze-g4a`, as the amendment records.
- The two analysis scripts each refuse an existing output directory, so they were written to `E11A/main/` and `E11A/subset/`.

## Next action

Stopped at gate **G5**. Nothing further is started without the user's decision. Open items for that decision:

- **Commit.** Whether to commit the E11 run records and the E11A analysis, without a push. Held-out content stays out of git, as recorded.
- **`zero_call/results.json`.** It is in checkpoint commit `65ed51b` and contains counterexample entity fragments from E10 test scenarios (role values and attribute names). This follows the G3 precedent of committing evaluation outputs. The user may prefer to remove it before any push.
- **Possible post hoc zero-call follow-ups** (not preregistered; would be labelled post hoc):
  - the subset analysis without the 3 E10P-exposed scenarios;
  - a descriptive partition by the extended variant.
- **H-note1.** Testing it needs new construction calls, a new experiment ID, and approval.

## Reproduction

```bash
cd /Users/liuyuxiang/developer/harness_experiment
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts
PY="/opt/homebrew/bin/python3.13 -B"
# Run (already executed; a re-run with this ID returns cached attempts and scores; never delete them)
scripts/launch_v2.sh E11-20261127-mechanism scripts/run_policies_v2.py --experiment E11-20261127-mechanism --freeze freeze-g4a
# Integrity (read-only; writes a new report file and refuses to overwrite)
$PY scripts/check_batch_integrity_v2.py --experiment E11-20261127-mechanism --freeze freeze-g4a --output <new file>
# Preregistered analyses (each refuses an existing output directory)
$PY scripts/analyze_e11_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output <new dir>
$PY scripts/analyze_e11_subset_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output <new dir>
# Verify the paths kept out of git against their record (repository and external copies)
$PY scripts/archive_excluded_v2.py verify --record artifacts/experiments/E11-20261127-mechanism/excluded_from_git.json
```
