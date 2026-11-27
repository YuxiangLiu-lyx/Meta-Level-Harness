# E11-20261127-mechanism: preregistration

**Status.** EXPLORATORY. The hypotheses are post hoc: they were formed after the E10 results were seen. This document is frozen with the run (`freeze.json`) before the first E11 model call. Preregistered E10 results are not changed. Every E11 report must carry this label.

## Hypothesis (post hoc)

A strong model writing instructions for itself adds constraints, not knowledge. In this access-control task, those self-added constraints skew toward restriction and cause overdeny.

## Fixed setup

- **Runtime and verifier.** The same runtime as E10 (`configs/runtime_v2.json`): Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit, and the v1.1 single infrastructure retry. Verifier v2 (`20dd4039…`), public instructions, Python 3.13.7.
- **Scenarios.** The same 150 `option_A` test IDs (ids_sha256 `7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe`); the plan's scenario set was checked against this list. The other 225 held-out scenarios stay closed.
- **One run.** All 12 units run with generation run g1 inside E11, interleaved in one scenario-major run: order seed 2026112611, with units rotated by scenario position.
  - Plan `plan.json`: 1,800 entries, plan_sha256 `70e9f727…`.
- **Stop rules.** The same as E10: authentication failure, quota limit, any tool event, an infrastructure failure surviving its single retry, an incomplete earlier attempt, a verifier exception, more than 2% unresolved, the attempt cap (6,500, a disclosed amendment), any freeze-check failure, or any need to change a frozen instruction.
- **Rule freeze.** `scripts/e11_rules_v2.py` was frozen in `freeze-rule.json` (`ceb30531…`, script sha256 `b33398e4…`, rule sha256 in `rules/rule_outputs.json`) before it was run on any harness text. Its outputs are in `rules/rule_outputs.json`.
- **Controls match E10.** The five unmodified control harnesses have the same file hashes as in E10. Their model inputs are byte-identical to E10's on all 150 scenarios (`zero_call/prompt_identity.json`).

## Units

| Unit | Condition | Source | Words |
| --- | --- | --- | ---: |
| `e11-null` | E11-NH | no instruction blocks, no checklist; requirements, then schema (protocol v2.1 null harness) | 0 |
| `manual` | E11-TP control (re-run) | `configs/manual.json`, unmodified | 106 |
| `e11-manual-tp-conservative` | E11-TP | Manual plus one block with the 5 top-ranked conservative sentences | 186 |
| `e11-manual-tp-neutral` | E11-TP | Manual plus one length-matched block of neutral sentences | 180 |
| `meta-r05`, `meta-r07`, `refine-r04`, `refine-r08` | E11-RM controls (re-run) | unmodified | 339, 356, 409, 444 |
| `e11-meta-r05-rm`, `e11-meta-r07-rm`, `e11-refine-r04-rm`, `e11-refine-r08-rm` | E11-RM | conservative sentences deleted by script | 277, 317, 332, 387 |

Each unit has 150 generations, so 1,800 in total. The selection, deletions, and blocks are listed in `g4_report.md` and `rules/rule_outputs.json`.

## Outcomes

These are per scenario, over all 150 planned scenarios:

- **Success.** PASS.
- **Overdeny.** At least one confirmed overdeny counterexample.
- **Overgrant.** At least one confirmed overgrant counterexample.

Failure gates (syntax, schema/type, semantic) and success by tier are reported descriptively. A missing or unresolved outcome stops the analysis.

## Predictions (directional; frozen)

All contrasts are in percentage points of the 150 scenarios. "Auto mean" is the mean over the 16 automatic harnesses (Meta and Refine r01-r08) of their **E10** rates.

- **P1 (NH).** Both components are required.
  1. Success: `e11-null` (E11) − auto mean (E10) > 0. The user's prediction is "≥"; it is tested with the interval rule below.
  2. Overdeny: `e11-null` − auto mean < 0.

  Also reported, without a prediction:
  - the ordering of `e11-null`, the Manual re-run, and the auto mean by success;
  - the intervals for `e11-null` − Manual re-run, and Manual re-run − auto mean.
- **P2 (RM).** For each selected harness h, Δ = `e11-h-rm` − `h` (same-run control), with two components:
  - overdeny Δ < 0;
  - success Δ > 0.

  The pooled contrast (the mean of the four Δ) is the headline; each harness is also reported. The overgrant Δ is reported without a direction.
- **P3a (TP).** `e11-manual-tp-conservative` − Manual re-run, with two components:
  - overdeny > 0;
  - success < 0.
- **P3b (TP, specificity).** "Manual+neutral changes success and overdeny less than Manual+conservative" is operationalized as `e11-manual-tp-conservative` − `e11-manual-tp-neutral`, with two components:
  - overdeny > 0;
  - success < 0.

  The neutral − Manual re-run contrasts and the absolute changes are reported descriptively.

## Analysis (frozen code: `scripts/analyze_e11_v2.py`)

- **Bootstrap.** A paired scenario bootstrap with harnesses fixed: 100,000 replicates, seed **20261127**, Python `random.Random`.
  - One common scenario resample per replicate is applied to every unit, in both E10 and E11.
  - Intervals are 95% percentile intervals with type-7 quantiles.
- **Verdict per component.**
  - **Supported:** the interval lies entirely on the predicted side of 0.
  - **Not supported:** the interval lies entirely on the opposite side.
  - **Inconclusive:** otherwise.
- **Verdict per prediction.**
  - **Supported:** every component is supported.
  - **Not supported:** any component is not supported.
  - **Inconclusive:** otherwise.

  Every point estimate and interval is reported.
- **Generation-noise reference.** For each of the 5 re-run controls (Manual and the 4 RM controls), the analysis reports:
  - E11 − E10 for success, overdeny, and overgrant, with the same bootstrap;
  - status agreement counts;
  - the mean absolute difference across the 5 controls.

  Intervention effects are read against this scale.
- **Multiplicity.** No adjustment. E11 is exploratory.
- **Run with.** `analyze_e11_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output <new dir>`, after `check_batch_integrity_v2.py` passes.

## Known limitations recorded before any call

- **Time gap in P1.** P1 compares an E11 unit with E10 harnesses run about a day earlier. The same-run Manual re-run and the noise reference allow a check.
- **The null harness is not "no input".** The NH model input still contains a `harness` object with empty lists.
- **The transplant block is one rule family.** All 5 of its sentences state that "only when" is a necessary condition and not a grant. The ranking was driven by the second key, because every exact-normalized frequency was 1.
- **The classifier is imperfect.** The research engineer's audit of its outputs is in `g4_report.md`. It found possible false positives, including one deleted sentence in `refine-r04` that mainly asks for a permit path, and many possible false negatives (grant-limiting sentences in other wording) that remain in the ablated harnesses. The audit is a reading, not a rule, and nothing was changed because of it. Per-harness RM results are always reported.
- **The rule writer had seen some harness text.** The research engineer had read some harness sentences during E10P.

## Deviations

Any deviation from this document is recorded with its reason before analysis, in the report.
