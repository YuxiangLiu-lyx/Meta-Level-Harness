# E14-20261203-direct8: preregistration (exploratory supplement)

**Status.** EXPLORATORY. The user requested E14 on 2026-12-03, after E13 and the G9 decision, so it is post hoc. The predictions, the plan, and the analysis code are frozen in `freeze.json` before any E14 model call. The machine-readable version is `preregistration.json`. Earlier results do not change.

**Purpose.** Meta and Refine each have 8 harnesses on test150; Direct has 3. E14 gives Direct 8 harnesses and evaluates them next to Manual in one batch.

**Gates.** Stop at **G10** after the freeze. No model call before the user approves. After the run, the integrity check, and the analysis, report and stop at **G11**. Nothing is committed.

## 1. Direct harnesses

- **Source.** Every Refine harness starts with a draft stage whose prompt is the Direct prompt. E14 uses the eight saved drafts, unchanged, as Direct r01-r08 (`e14-draft-r01` … `e14-draft-r08`):
  - r01: the refine-draft stage of `E3-20261110-construction` (Refine r01 is the E3 harness, as are Meta r01 and Direct r01);
  - r02-r08: the refine-draft stages of `E7-20261126-construction`.
- **Identity check.** `scripts/e14_drafts_v2.py` passed before anything was written (`zero_call/draft_identity.json`). For every draft:
  - the prompt is byte-identical to the three saved Direct prompts (E3 `direct`, E7 `direct-r02`, `direct-r03`) and to the prompt rebuilt from the current packet (sha256 `12517183…`);
  - the packet bytes equal those in the E3 and E7 snapshots (sha256 `f4dc079b…`), and the prompt's `design_packet` equals the packet;
  - the stage instruction is the Direct instruction (`f3abb419…`), with no previous artifact; the output schema is Direct's;
  - the runtime equals that of the Direct stage in the same construction batch;
  - the stage was recorded VALID, completed with no tool event, and its raw files re-hash;
  - the output is a valid harness of at most 500 words;
  - the matching Refine revision received exactly this draft.
- **Saving.** Each draft is the parsed final response, written with the same function E7 used. Nobody edited, selected, or filtered them: all eight are used.
- **Words.** r01 381, r02 361, r03 390, r04 358, r05 381, r06 365, r07 393, r08 364.
- **Known before the run.** E12 (4a) found the "only when is not a grant" principle in all 8 drafts.
- **Not used.** The Direct-stage harnesses `direct-r01` … `direct-r03`. E12 evaluated them on test150; P2 shows them as a reference row.

## 2. Evaluation

- **Units.** `e14-draft-r01` … `e14-draft-r08` and `manual` (`5c5f32c9…`), generation run g1.
- **Scenarios.** test150 (`option_A`, ids_sha256 `7546291504af…`), the scenarios of E10-E12. Public inputs `data/test_option_A.jsonl`, manifest `data/manifest_test_v2.json`; the plan records both hashes.
- **Order.** One batch, scenario-major: scenarios shuffled with order seed **2026120314**, units rotated left by scenario position. 9 × 150 = **1,350** generations. `plan.json`, plan_sha256 `264fd926…`.
- **Plan check.** The verification-plan executability scan passed on all 150 scenarios: 0 failures, 0 warnings (`plan_executability_scan.json`).
- **Runtime and rules.** As in E10-E13: Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit, one infrastructure retry, verifier v2. Every output is new, because the cache key includes the experiment ID.

## 3. Outcomes

Per scenario and unit: success (PASS), confirmed overdeny, and confirmed overgrant, as in E11-E13. Denominators are the 150 planned scenarios. A missing or unresolved outcome stops the analysis. "Direct" is the mean of the 8 per-harness rates.

## 4. Predictions

| ID | Claim | Interval | Verdict |
| --- | --- | --- | --- |
| **P1** | mean(Direct) − same-batch Manual, success < 0 | two-level bootstrap, E10 procedure | E11 rule |
| **P2** | (Direct − Manual) in E14 is close to (Meta − Manual) and (Refine − Manual) in E10 | anchored bootstrap across batches | none: description only |

- **P1 interval.** `analysis_v2.two_level_bootstrap`, the E10 primary procedure. Each replicate draws the 8 Direct harnesses with replacement, then Manual (a single harness), then one common scenario resample.
- **P1 verdict.** `analyze_e11_v2.verdict`: supported if the 95% interval lies entirely below 0; not supported if it lies entirely above 0; inconclusive otherwise.
- **P2.** `analyze_e14_v2.anchored_bootstrap`. Each replicate draws harnesses within each group (Direct E14, Meta E10, Refine E10, Direct r01-r03 E12), then one common scenario resample applied to both batches. Each contrast uses the Manual unit of its own batch. The output gives each contrast and the E14 contrast minus each of the others, for success, overdeny, and overgrant. There is no threshold for "close" and no verdict. E10 and E14 are different batches, a week apart.
- **Bootstrap settings.** 100,000 replicates, seed **2026120315** for every call, type-7 95% percentile intervals.

## 5. Other descriptive results (no verdicts)

- Direct − Manual for overdeny and overgrant (P1 procedure).
- The "only when" subset S and the rest R. These come from the frozen E11 subset rule's output for test150 (37 and 113 scenarios; the rule script still has its frozen hash `d836476e…`). The report gives the Direct mean and each Direct harness on S, R, and all scenarios, and Direct − Manual on S, R, and S − R (`analyze_e13_v2.two_level_stratified`).
- Per harness: rates, status counts, and each harness − Manual (paired scenario bootstrap).
- Manual across batches: its rates in E10, E11, E12, and E14, and E14 − E10 (paired scenario bootstrap).

## 6. Steps after the G10 approval

1. Record the decision in `g10_decision.json`.
2. Run `scripts/launch_v2.sh E14-20261203-direct8 scripts/run_policies_v2.py --experiment E14-20261203-direct8`. The runner checks `freeze.json` before every entry. Watch it with `scripts/status.py`.
3. `scripts/check_batch_integrity_v2.py --experiment E14-20261203-direct8`. It must pass.
4. `scripts/analyze_e14_v2.py --experiment E14-20261203-direct8 --output artifacts/experiments/E14A-<date>-direct8-analysis/`.
5. Keep held-out content out of git, as for E10-E13: snapshots, task records, and score files.
6. Report, and stop at **G11**.

**Stops**, unchanged from E10-E13: an authentication failure, a usage or quota limit, any tool event, an infrastructure failure that survives its retry, an incomplete earlier attempt, a verifier exception, unresolved evaluations above 2%, the attempt cap, or a freeze-check failure.

## 7. Budget

- **Cap.** 11,000 → **12,200** (`configs/runtime_v2.json`; disclosed in the protocol).
- **Attempts.** The ledger stands at 10,753. E14 plans 1,350 generations, so 12,103 in all, which leaves 97 attempts for infrastructure retries.
- **Duration.** About 4 hours of serial calls. E12 and E13 took 10.5 and 11.3 s per generation, verification included.

## 8. Limitations known before the run

- **Post hoc.** The request came after E10-E13. test150 has been used three times, and the over-denial hypotheses came from it.
- **Drafts as Direct.** The drafts were built inside Refine runs. Their prompt, packet, instruction, schema, and runtime equal Direct's, and each stage is a fresh session, so they are draws from the Direct procedure. They are not the Direct-stage harnesses themselves.
- **Two construction batches.** r01 comes from E3 (2026-11-10) and r02-r08 from E7 (2026-11-26), as for Meta and Refine r01-r08. The request named E7 for all eight; E7 built only r02-r08.
- **Homogeneous principle.** All 8 drafts state the "only when" principle, so E14 cannot compare Direct harnesses with and without it.
- **Cross-batch comparison.** P2 compares E14 with E10. The serving model may have changed in between. The Manual anchor absorbs part of that, and Manual E14 − E10 is reported.
- **One generation** per unit and scenario (g1).
- **Not analyzed.** The paired draft-versus-revision contrast is not part of E14.

## Deviations

None so far.
