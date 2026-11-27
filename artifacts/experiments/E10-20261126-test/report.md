# E10-20261126-test: held-out test, Meta versus Refine (protocol v2 Phase 2)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 2,706 subject-model attempts (2,700 generations plus 6 infrastructure retries). The v2 ledger went from 1,274 to 3,980 rows. The analysis is in `artifacts/experiments/E10A-20261127-test-analysis/`. Post-hoc analyses requested at G3 are in `artifacts/experiments/E10P-20261127-test-posthoc/` and are labelled post hoc there.

## Research question

Under the same fixed Codex runtime, does generating harness-design guidance before writing a harness (Meta) give higher scenario-level Cedar correctness on held-out scenarios than directly drafting and revising a harness (Refine), when each method is represented by eight independently constructed harnesses?

## Hypothesis

Meta > Refine (directional, exploratory; protocol v2). The primary statistic and its interval were preregistered before any held-out content was opened: the Meta minus Refine difference of mean per-harness success, with a two-level percentile bootstrap. An interval containing zero is not evidence of equivalence.

## Setup and controlled variables

- **Design (Option A, preregistered rule; approved at G2, `g2_decision.json`).**
  - 18 units, each with generation run g1:
    - Manual;
    - Meta r01-r08;
    - Refine r01-r08;
    - the compressed Meta harness (`meta-compressed`, from E9).
  - The 150 `option_A` test IDs (ids_sha256 `7546291504af…`), 2,700 planned generations.
  - The configuration equals `E8A/test_configuration_proposed.json`.
- **Two freezes.**
  - **Configuration freeze.** `freeze-config.json` (110 files, `7ae3598b…`) was created before any held-out extraction. The full test suite ran first and passed 87/87 (`freeze-config-tests.log`). Two of its files (`scripts/freeze_v2.py`, `scripts/check_batch_integrity_v2.py`) were changed afterwards, before the run freeze. So the configuration freeze is verified against its snapshot: `scripts/check_freeze_snapshot.py` reports snapshot OK.
  - **Run freeze.** `freeze.json` (117 files, `e6ae94ae…`) was created after the plan, also after a full test-suite pass (87/87, `freeze-tests.log`). It was checked before every call, still checks against the working tree, and matches its snapshot.
- **Held-out extraction (`data_preparation.json`).**
  - Only the 150 chosen held-out scenario directories were extracted, into the raw-store directory `selected_scenarios_test_v2/`; 2,383 archive members in total. Other held-out IDs extracted or opened: 0.
  - Answer-free public inputs (requirements and schema only) are in `data/test_option_A.jsonl` (`443e916c…`). Material hashes are in `data/manifest_test_v2.json` (`6d1b5313…`).
  - The plan records both hashes, and the runner refuses to run if they change.
  - Reference policies and verification plans were read only by evaluation code. They were never in any model input.
- **Upstream bytecode.** The upstream archive ships 375 `.pyc` files. The 150 that came with the selected directories were recorded before any evaluation, all byte-identical to the archive (`pre_existing_upstream_bytecode.json`). They are not evaluation materials: the v2 verifier compiles plans from source and never reads bytecode.
- **Plan and order.**
  - `plan.json`, plan_sha256 `6271a8ca…`, order seed 2026112610.
  - Scenario-major order, with harness units rotated by scenario position.
  - Public instructions sha256 `e45c383a…`.
- **Runtime.**
  - Official Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit.
  - A fresh tool-free session per generation, with the v1.1 single infrastructure retry.
  - The runtime is unchanged from E8/E9V.
- **Verifier.** v2, version `20dd4039…` (the same as E8 and E9V), with one immutable raw directory per evaluation.
- **Harnesses.** Every harness is the unedited output of the frozen construction or compression procedure (E3/E3R, E7, E9), except the Manual baseline. No harness was edited, selected, or filtered after the freezes.

## Execution status

- **Run.** One segment, 2026-11-27 04:21:54 to 13:47:34 UTC (about 9 h 26 min wall time). It ran detached and was never restarted.
- **Completion.** 2,700/2,700 generations COMPLETED, and 2,700/2,700 evaluations resolved.
- **Timeouts.** 6 attempts (0.22%) hit the 180 s limit. Each was retried once under the v1.1 rule and completed:
  - meta-r01 on recruiting-submitFeedback-T1-002;
  - meta-r02 on research_instruments-operateInstrument-T3-058;
  - meta-r05 on expense_reimbursement-disburseReimbursement-T3-023;
  - refine-r04 on lab_result_release-releaseResult-T2-023;
  - refine-r08 on recruiting-submitFeedback-T3-037;
  - manual on research_instruments-disposeSample-T2-001.
- **No stop condition occurred.** 0 tool events, 0 authentication or quota failures, 0 infrastructure failures surviving a retry, 0 unresolved evaluations, 0 verifier exceptions, 0 process-group stragglers.
- **Integrity (`integrity.json`, `scripts/check_batch_integrity_v2.py`, read-only).** Passed:
  - all raw model and verifier files re-hash to their recorded SHA-256;
  - 2,700 distinct verifier directories;
  - 2,706 ledger rows match the attempts one to one;
  - evaluation materials are unchanged for all 150 scenarios;
  - the raw scenario directories hold exactly the 40 M0 bytecode files plus the 150 recorded upstream files;
  - one verifier version in all scores;
  - the freeze is valid.
- **Timing.** Monotonic elapsed time totals 33,580.8 s; the maximum is 180.03 s (the timeouts). The largest |wall − monotonic| is 0.127 s.
- **Tokens.** Known for 2,700 of 2,706 attempts; the 6 timed-out attempts have unknown usage, which is not counted as zero.
  - input 27,116,754 (cached 19,756,032);
  - output 1,018,189;
  - reasoning output 506,751.
- **Interim export.** The preliminary export planned for 2026-12-03 (`analyze_v2.py interim`) was not run, because E10 completed on 2026-11-27. The final analysis supersedes it, as specified at G2.
- **Held-out content kept out of git (G3 decision, `g3_decision.json`).** Three paths stay in the working tree, where the runner, the integrity check, and the analysis read them, but are listed in `.gitignore`. Each was copied byte for byte (not moved) to the external raw store under `<raw_root>/repo_excluded_v2/<same path>`, with raw_root `/Users/liuyuxiang/developer/harness_experiment_raw` (`configs/runtime_v2.json`). Every file was re-hashed after copying.

  | Path | Content | Files | Bytes | SHA-256 (file) or tree SHA-256 (directory) |
  | --- | --- | ---: | ---: | --- |
  | `data/test_option_A.jsonl` | answer-free public inputs of the 150 test scenarios | 1 | 390,123 | file `443e916c10277b6f4912954714e5b1fff2a7e9333000f594f8728599be940608` |
  | `artifacts/experiments/E10-20261126-test/tasks/` | per-attempt input (full prompt), command, and result (final policy) for 2,706 attempts | 8,118 | 35,540,666 | tree `98c27373055c0db8f669778206ea585646e11b1784e80e43334e529335fedead` |
  | `artifacts/experiments/E10-20261126-test/snapshot.zip` | run-freeze snapshot; it contains `data/test_option_A.jsonl` byte for byte, so it is excluded as well | 1 | 645,442 | file `cf541eb1c97a235c25cdb489837f956dcb60050ff788f4e9132f68a3605b55e4` |

  - **ID list.** The 150 test IDs have ids_sha256 `7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe`. This is the same as the preregistered `option_A` sample in `data/test_samples_v2.json`; the IDs in `data/test_option_A.jsonl` are that list, in the same order.
  - **Per-file records.** Every file hash and size, and the tree-hash rule, are in `excluded_from_git.json` (tasks and inputs) and `excluded_from_git-snapshot.json` (snapshot). Both are committed.
  - **Verification.** `scripts/archive_excluded_v2.py verify --record <record>` re-hashes the repository copy and the external copy against the record; both passed on 2026-11-27.
  - **Committed and checked.** The scores (`scores/`, verdicts and check names only) and `snapshot-config.zip` are committed. A scan of every committed file found no complete held-out requirement sentence. The E10P qualitative analysis quotes short requirement fragments and policy fragments for 6 scenarios.
  - **Verifying from a clone.** Outside this machine, `freeze.json` can be checked against its snapshot only with the external copy.

## Results

All denominators include every planned scenario (n = 150 per harness).

**Primary analysis (preregistered; `E10A/results.json`).**

| Statistic | Estimate | 95% interval |
| --- | ---: | --- |
| Meta minus Refine, mean per-harness success | **+2.33 pp** | **[−1.00, +6.00] pp** |

- **Method means.** Meta 29.50% (mean of 8 harnesses), Refine 27.17% (mean of 8).
- **Bootstrap.**
  - Two-level percentile bootstrap: harnesses resampled within each method, then one common scenario resample for all harnesses.
  - 100,000 replicates, seed 20261126, Python `random.Random`, type-7 quantiles.
- **The interval contains zero.**

**Per-harness test success** (secondary, preregistered; counts out of 150):

| Harness | Pass | Success | Syntax fail | Schema/type fail | Semantic fail | Overgrant | Overdeny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Manual | 55 | 36.7% | 0 | 8 | 87 | 76 | 46 |
| Meta r01 | 41 | 27.3% | 0 | 14 | 95 | 63 | 71 |
| Meta r02 | 37 | 24.7% | 0 | 9 | 104 | 66 | 84 |
| Meta r03 | 50 | 33.3% | 1 | 10 | 89 | 66 | 61 |
| Meta r04 | 50 | 33.3% | 0 | 11 | 89 | 72 | 59 |
| Meta r05 | 39 | 26.0% | 0 | 11 | 100 | 69 | 73 |
| Meta r06 | 48 | 32.0% | 2 | 11 | 89 | 67 | 56 |
| Meta r07 | 43 | 28.7% | 2 | 15 | 90 | 64 | 60 |
| Meta r08 | 46 | 30.7% | 1 | 10 | 93 | 64 | 64 |
| Refine r01 | 43 | 28.7% | 0 | 6 | 101 | 73 | 69 |
| Refine r02 | 41 | 27.3% | 0 | 13 | 96 | 66 | 68 |
| Refine r03 | 38 | 25.3% | 0 | 14 | 98 | 62 | 74 |
| Refine r04 | 38 | 25.3% | 0 | 16 | 96 | 61 | 72 |
| Refine r05 | 39 | 26.0% | 0 | 17 | 94 | 57 | 69 |
| Refine r06 | 44 | 29.3% | 0 | 8 | 98 | 70 | 69 |
| Refine r07 | 40 | 26.7% | 0 | 11 | 99 | 65 | 72 |
| Refine r08 | 43 | 28.7% | 0 | 11 | 96 | 65 | 73 |
| Meta compressed | 40 | 26.7% | 0 | 10 | 100 | 71 | 77 |

- **Overgrant and overdeny.** These count scenarios with at least one confirmed counterexample of that kind; one scenario can have both.
- **Output validity.** There were no OUTPUT_INVALID outputs.

**Method summaries** (descriptive; means over 8 harnesses per method, counts out of 150):

| Method | Pass (range) | Syntax fail | Schema/type fail | Semantic fail | Overgrant | Overdeny |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Meta | 44.25 (37-50) | 0.75 | 11.38 | 93.63 | 66.38 | 66.00 |
| Refine | 40.75 (38-44) | 0 | 12.00 | 97.25 | 64.88 | 70.75 |
| Manual (single harness) | 55 | 0 | 8 | 87 | 76 | 46 |

**Success by tier** (secondary, preregistered; pass counts; tier from the scenario ID; method rows are means over 8 harnesses):

| Unit | T1 (n=5) | T2 (32) | T3 (76) | T4 (23) | T5 (9) | T6 (3) | T7 (1) | T8 (1) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Manual | 2 | 19 | 29 | 5 | 0 | 0 | 0 | 0 |
| Meta mean | 2.00 | 16.25 | 21.88 | 3.13 | 1.00 | 0 | 0 | 0 |
| Refine mean | 2.00 | 14.75 | 20.75 | 2.88 | 0.38 | 0 | 0 | 0 |
| Meta compressed | 2 | 14 | 21 | 2 | 1 | 0 | 0 | 0 |

Per-harness tier counts are in `E10A/results.json`. No unit passed any T6-T8 scenario.

**By family exposure** (secondary, preregistered at G0, descriptive, no interval):

| Test scenarios whose family is in | n | Manual | Meta mean | Refine mean | Meta − Refine |
| --- | ---: | ---: | ---: | ---: | ---: |
| design20 | 24 | 37.5% | 33.85% | 27.60% | +6.25 pp |
| validation100 | 108 | 38.0% | 29.86% | 28.12% | +1.74 pp |
| neither (unseen) | 18 | 27.8% | 21.53% | 20.83% | +0.69 pp |

- **Disjoint sources.** design20 and validation100 families are disjoint by construction.
- **Split caveat.** The upstream published split isolates held-out scenarios only by normalized structural signature, not by family.

**Compression retention** (secondary, preregistered):

| Set | Source (Meta r03) | Compressed | Difference | Word ratio |
| --- | ---: | ---: | ---: | ---: |
| validation100 (E9V) | 34% | 29% | −5.0 pp | 155/353 = 0.439 |
| test (E10) | 33.3% (50/150) | 26.7% (40/150) | −6.67 pp | 0.439 |

**Design and execution tokens** (secondary, preregistered; `E10A/supplementary_tokens_and_spread/`, `scripts/test_supplement_v2.py`):

| Method | Design attempts | Design input (cached) | Design output (reasoning) | Test attempts | Test input known (cached) | Test output known (reasoning) |
| --- | ---: | --- | --- | ---: | --- | --- |
| Meta (r01-r08) | 17 | 181,805 (7,680) | 9,360 (1,247) | 1,203 | 12,022,167 (8,722,560) | 425,350 (217,738) |
| Refine (r01-r08) | 16 | 182,168 (30,720) | 11,557 (2,565) | 1,202 | 12,120,267 (8,798,080) | 480,118 (233,502) |

- **Missing design tokens.** Meta's 17 design attempts include the E3 r01 Meta-harness timeout, whose usage is unknown (1 attempt missing). All Refine design attempts are known.
- **Missing test tokens.** 3 Meta and 2 Refine test attempts are timeouts with unknown usage.
- **Compression call (E9).** One attempt: input 11,694 (cached 7,680), output 482, reasoning 215.
- **Manual.** Manual is manually authored and has no design tokens.

**Construction failures** (method result, from E7 and E3/E3R): 0 DESIGN_INVALID outputs over 35 logical stages for r01-r08 and Direct, and 0 repeats without a harness. The only failure was the historical E3 Meta-harness timeout, recovered in E3R.

## Error analysis

- **No execution errors.** There were no protocol or verifier errors. The 6 timeouts were infrastructure events handled by the preregistered single retry.
- **Failures are mostly semantic.** 1,714 of the 1,925 non-passing outputs are semantic failures, 205 schema/type failures, and 6 syntax failures.
  - All 6 syntax failures came from Meta harnesses (r03, r06, r07, r08).
  - Schema/type failures are similar across methods: means 11.4 for Meta and 12.0 for Refine.
- **Error direction.** Every automatic harness has more confirmed-overdeny scenarios (56-84) than Manual (46), as on validation100. Overgrant counts (57-73) are below Manual's 76; on validation100 they were similar to Manual's. Refine harnesses average about 4.8 more overdeny scenarios than Meta harnesses. No failure category was re-adjudicated.

## Interpretation

- **Primary result.** On the 150 held-out scenarios, Meta harnesses averaged 2.3 pp higher success than Refine harnesses. The preregistered 95% interval, [−1.0, +6.0] pp, includes zero. This test therefore does not support the directional hypothesis Meta > Refine at the preregistered level. Because the interval contains zero, it is also not evidence that the methods are equivalent. The interval excludes differences above +6.0 pp or below −1.0 pp at the 95% level, conditional on this runtime, harness sample, and test set.
- **Harness variance.**
  - The Meta harnesses spread from 24.7% to 33.3%; the Refine harnesses spread from 25.3% to 29.3%.
  - A post-hoc, descriptive check (not preregistered, `E10A/supplementary_tokens_and_spread/`) gives the following between-harness variances on the test set (r01-r08, sample variance):
    - S2_Meta = 11.1 pp²;
    - S2_Refine = 2.5 pp²;
    - sqrt(mean) = 2.6 pp.
  - With one generation run per harness, generation noise cannot be removed, so 2.6 pp describes the harness-level SD from above.
  - It lies inside the validation sigma_h interval [1.95, 7.42] pp and below the 4 pp threshold.
  - A post-hoc approximation requested at G3 rescales the validation V_gen to 150 scenarios and subtracts it (`E10P`, assumptions stated there). It gives sigma_h ≈ 2.34 pp combined: Meta 3.13 pp, Refine 1.08 pp.
  - The validation-based selection of Option A was made on the point estimate as preregistered and is not revisited.
- **Decision robustness note (post hoc; not preregistered).** The preregistered descriptive sigma_h interval spanned the 4 pp threshold. A post-hoc approximate design-precision comparison (`E8A/supplementary_design_precision/`) indicates that Option A has about the same precision as Option B when sigma_h ≈ 0 (SE 1.02 vs 1.06 pp) and better precision when sigma_h > 0. At the test-set descriptive value of about 2.6 pp, the approximation still favours A. This note is post hoc. It is not part of the preregistered analysis and did not influence the decision or the test.
- **Manual baseline.** The manually authored Manual harness (36.7%) scored higher than every automatic harness (maximum 33.3%), as on validation100. This is descriptive; Manual is a single harness and not part of the primary contrast. A post-hoc two-level bootstrap requested at G3 gives Manual minus the 16-harness automatic mean = +8.33 pp [+2.54, +14.29] (`E10P`).
- **Validation to test (descriptive; corrected at G3).** Harness ranks largely carried over, but levels fell and the Refine spread narrowed.
  - The post-hoc Spearman correlation is +0.74 over the 8 automatic r01-r04 harnesses (`E10P`).
  - Within each method, the two best r01-r04 harnesses on validation100 were also the two best on the test.
  - Every harness scored lower on the test. Refine r01-r04 went from 26-37% to 25.3-28.7%; Meta r01-r04 went from 28-37% to 24.7-33.3%.
  - The first version of this report said the best validation harnesses "did not stay ahead". That was wrong about ranks; only the margins shrank.
- **Family exposure.** The Meta − Refine difference is largest on test scenarios whose family appeared in the design20 packet (+6.25 pp, n = 24) and smallest on unseen families (+0.69 pp, n = 18). These subgroups are small and have no interval, so this is descriptive only.
- **Compression.** Compressing Meta r03 to 44% of its words cost 6.7 pp on the test (5.0 pp on validation100). Both are single comparisons of one harness pair without an interval.

## Limitations

- **Small samples.** There are eight harnesses per method. The test set is 150 scenarios (Option A) rather than 375.
- **Construction randomness.** It is sampled only through repeats under one runtime and one model.
- **Unobserved serving.** Sampling randomness and server behavior are unobserved, and the effective serving model is not exposed.
- **Generation noise on the test.** Each harness was run once on the test (g1 only), so generation noise is not separately estimable there.
- **Held-out split.** It is isolated from design and validation scenarios by structural signature, not by family; 132 of 150 test scenarios share a family with design20 or validation100.
- **Tiers.** The tier distribution is concentrated in T2-T4 (131 of 150). T5-T8 have 14 scenarios in total, too few for tier-level conclusions.
- **Manual baseline.** Manual is a single, manually authored harness, fixed since protocol v1 (E2). It is not a random draw from any construction procedure.
- **Verifier scope.** Results are conditional on the v2 verifier's verification plans. No outcome was re-adjudicated.

## Next action

Gate G3 was reported. The user's G3 decisions (`g3_decision.json`) were carried out: the held-out paths were kept out of git with verified external copies, the post-hoc analyses are in E10P, unit tests were added, and the commit was made with no push. Paper writing waits for the user's separate instructions.

## Reproduction

```bash
# Run (already executed; a re-run with this ID returns cached attempts and scores; never delete them)
scripts/launch_v2.sh E10-20261126-test scripts/run_policies_v2.py --experiment E10-20261126-test
# Integrity (read-only)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/check_batch_integrity_v2.py --experiment E10-20261126-test --output <new file>
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/check_freeze_snapshot.py --freeze artifacts/experiments/E10-20261126-test/freeze-config.json --freeze artifacts/experiments/E10-20261126-test/freeze.json
# Preregistered analysis
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/analyze_v2.py test --e10 E10-20261126-test --e9 E9-20261126-compression --output <new dir>
# Tokens (preregistered secondary) and post-hoc spread
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/test_supplement_v2.py --e10 E10-20261126-test --e10a E10A-20261127-test-analysis --output <new dir>
# Exploratory harness content (not preregistered)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/harness_content_v2.py --outcomes E10-20261126-test --output <new dir>
# Post-hoc analyses requested at G3
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/posthoc_test_v2.py --e10 E10-20261126-test --e10a E10A-20261127-test-analysis --e8a E8A-20261126-validation-analysis --output <new dir>
# Verify the paths kept out of git against their records (repository and external copies)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/archive_excluded_v2.py verify --record artifacts/experiments/E10-20261126-test/excluded_from_git.json
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/archive_excluded_v2.py verify --record artifacts/experiments/E10-20261126-test/excluded_from_git-snapshot.json
```
