# E12-20261128-hnote1: is note 1 of the design packet the source of the "only when is not a grant" principle? (EXPLORATORY)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.**

- **Label.** EXPLORATORY, with a post hoc hypothesis. H-note1 was recorded at G4 (E11), after the E10 and E11 results were seen.
- **Preregistration.** `preregistration.md` (G5), amended by `preregistration_g6_amendment.md` (G6). Both were frozen before the first E12 model call. The G6 amendment changed the primary verdict rule to the user's decision table, added a descriptive rule variant, and added same-batch controls.
- **Calls.** 1,808 subject-model attempts: 8 construction attempts and 1,800 evaluation attempts. The v2 ledger went from 5,780 to 7,588 rows, under the cap of 8,000.
- **Analysis.** In `artifacts/experiments/E12A-20261128-hnote1-analysis/`: `primary/results.json` and `secondary/results.json`.
- **Gate.** Stopped at G7.

## Summary

- **Primary outcome (preregistered verdict: supported).** 3 of the 8 harnesses built without note 1 state the principle under the frozen rule. All 8 Refine drafts built from the full packet with the same stage instruction state it. Under the G6 decision table (at most 4 of 8 is supported), H-note1 is **supported**.
  - Descriptive: the difference is −0.625, Newcombe 95% [−0.863, −0.170]; one-sided Fisher p = 0.013.
  - The broader variant gives the same count, 3 of 8. No E12 harness states the principle only in a form the frozen rule misses.
- **Secondary (descriptive; no verdicts).** The E12 harnesses behave much more like Manual than like the full-packet automatic harnesses.
  - **Against the same-batch Direct harnesses.** This is the closest comparison: the same stage instruction, the full packet, and the same evaluation batch.
    - Success on all 150 scenarios: +10.0 pp [+6.3, +13.9].
    - Overdeny on all 150: −14.7 pp [−19.4, −10.2].
    - The effect is concentrated in subset S (37 scenarios): success +23.5 pp [+14.0, +33.7] and overdeny −31.3 pp [−42.8, −20.0]. On the rest R (113): success +5.6 pp [+2.2, +9.2].
  - **Against the same-batch Manual.** Success on all 150 is +3.3 pp [−1.8, +8.6]; overdeny is −1.2 pp [−6.4, +4.0].
  - **Overgrant** is a little higher than the same-batch Direct: +2.7 pp [−0.6, +6.1] on all 150, +5.5 pp [−1.0, +13.1] on S.
- **The three E12 harnesses that state the principle** do somewhat worse on S than the five that do not: success −10.3 pp [−18.9, −3.1] and overdeny +8.3 pp [+0.2, +17.3]. They are still far from the full-packet automatic harnesses on S.
- **Read with the limitations below.** The construction run, the packet, and the stage pipeline differ between E12 and the full-packet comparators; the intervals do not cover harness-to-harness variation; and the hypothesis and subset were formed on these same 150 test scenarios.

## Research question

In E11, the overdeny of the automatic harnesses was concentrated in subset S, the scenarios where an "only when" sentence lists several roles and at least one listed role has no success guarantee. The harness sentences that E11 linked to it all say that "only when" is a prerequisite and not a grant.

H-note1 asks where that principle comes from. The design packet's `sanitized_error_notes` begins with note 1:

> "IAM modification: the baseline broadened an organization-unit exception into permission for non-owner cases. Keep exception scope local and distinguish an exception to a prohibition from an independent grant."

If the automatic harnesses over-generalize note 1, harnesses built from the packet without note 1 should state the principle less often than harnesses built from the full packet with the same stage instruction.

## Design

### Packet and construction (G5 preregistration; unchanged at G6)

- **Packet.** `packet/design_packet_no_note1.json` (`d8c04302…`) is `artifacts/design_packet.json` (`f4dc079b…`) with item 1 of `sanitized_error_notes` removed. Everything else is byte-identical.
  - The prompt is the E7 refine-draft and Direct prompt (`12517183…`) with the note-1 line removed (`c213afbe…`).
  - The record is `zero_call/prompt_identity.json`.
- **Construction.** 8 harnesses, `e12-d01` to `e12-d08`, built by `scripts/build_e12_harnesses_v2.py`.
  - Each is one fresh, tool-free Codex session with `construction_v2.FIRST_INSTRUCTION`. This is the instruction shared by Direct and by the Refine draft stage.
  - The prompt is identical for all 8. The repeat identity enters only the task identity and the cache key.
  - Failure rule (E7): a DESIGN_INVALID output is kept and replaced once; a stage that fails twice yields no harness and no substitute.
- **Runtime.** The same as E10 and E11: Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit, v1.1 single infrastructure retry. Verifier v2 `20dd4039…`.
- **Principle rule.** `scripts/e12_principle_rule_v2.py`, frozen in `freeze-rule.json` before it ran on any text.
  - It is the frozen E11 family `only_when_necessary_condition` plus the disclosed hyphen amendment.
  - The principle is present when at least one sentence of the harness's instruction blocks or checklist matches.

### G6 amendment (user's decision, 2026-11-28; frozen before any E12 call)

- **Primary verdict.** The G6 decision table replaces the G5 interval rule:

  | E12 harnesses with the principle (of 8) | Verdict |
  | ---: | --- |
  | 0-4 | supported |
  | 5-6 | inconclusive |
  | 7-8 | not supported (no substantial drop; note 1 is not a necessary source) |

  The Newcombe interval is reported as description only. The research engineer added a rule for fewer than 8 built harnesses (the same proportion limits) before any call. It was not needed, since all 8 were built.
- **Variant.** `scripts/e12_principle_variant_v2.py` widens every window `[^.;]` of the frozen patterns to `[^.]`, so a match may cross a semicolon. It is frozen in `freeze-variant-rule.json`, and it never decides a verdict.
  - Its zero-call count over the 35 4a texts ran before `freeze-g6.json`. The Refine drafts stay at 8 / 8 under the variant.
- **Same-batch controls.** Direct r01-r03 and Manual, generation run g1, are evaluated in the same batch as the 8 E12 harnesses. That adds 600 generations.
- **Cap.** 7,500 → 8,000, disclosed in the protocol.
- **No gate between construction and evaluation.** The run stops only on an authentication failure, a usage or quota limit, a tool event, or a freeze-check failure.

### Evaluation

- **Scenarios.** The 150 `option_A` test IDs. The other 225 held-out scenarios stay closed.
- **Units.** 12 units, each with generation run g1:

  | Unit | Built from | Stage instruction | Built in | Words |
  | --- | --- | --- | --- | ---: |
  | `e12-d01` … `e12-d08` | packet without note 1 | `FIRST_INSTRUCTION` | E12 | 342-396 |
  | `direct-r01` | full packet | `FIRST_INSTRUCTION` | E3 | 377 |
  | `direct-r02`, `direct-r03` | full packet | `FIRST_INSTRUCTION` | E7 | 397, 395 |
  | `manual` | written by the researchers before E0 | none | | 106 |

- **Order.** The runner's scenario-major order, with the unit list rotated per scenario under order seed 2026112812. All 12 units ran interleaved in one batch.
- **Plan.** `plan.json`, 1,800 entries, `plan_sha256 43ab70d6…`.
- **Fresh generations.** The cache key includes the experiment ID, so every control output is new. None reuses E10 or E11 outputs.

## Execution

| Step | Freeze | Started (UTC) | Result |
| --- | --- | --- | --- |
| Variant count (zero calls) | `freeze-variant-rule.json` (`096f0a2c…`, 161 files, 188/188 tests) | 2026-11-28 | `zero_call/principle_counts_variant.json` |
| Construction | `freeze-g6.json` (`30d54981…`, 163 files, 188/188 tests) | 17:57:47Z | 8 / 8 VALID on a1; 0 DESIGN_INVALID, 0 retries, 0 tool events |
| Primary analysis (zero calls) | | after construction | `E12A/primary/results.json` |
| Evaluation | `freeze-eval.json` (`372a2a09…`, 176 files, 188/188 tests) | 18:09:43Z | 1,800 / 1,800 COMPLETED by 23:23:39Z; 0 retries, 0 timeouts, 0 tool events |

- **Freeze checks.** `freeze-g6.json` was checked before every construction attempt, and `freeze-eval.json` before every evaluation attempt. Every check passed.
- **Score status** of the 1,800 evaluations: PASS 622, SEMANTIC_FAIL 1,024, SCHEMA_FAIL 144, SYNTAX_FAIL 10. No evaluation was unresolved. Each unit had 10-16 schema or syntax failures.
- **Tokens** for the evaluation attempts: input 18,033,432 (12,951,680 cached), output 606,520 (299,747 reasoning). None is missing.

### Integrity

- **Batch integrity check** (`integrity.json`, `scripts/check_batch_integrity_v2.py --freeze freeze-eval`): **one problem**, "ledger rows (1808) do not match recorded attempts (1800)".
  - Every other check passed:
    - attempt chains and identities;
    - raw model and verifier files re-hashed;
    - 1,800 distinct verifier directories;
    - one verifier version;
    - no incomplete attempt directories;
    - evaluation materials unchanged;
    - bytecode as recorded;
    - `freeze-eval` valid.
  - **Cause.** E12 is the first experiment whose construction stages and evaluation share one experiment ID. The frozen check compares the experiment's ledger rows with the evaluation attempts only.
- **Ledger reconciliation** (`ledger_reconciliation.json`, new read-only `scripts/reconcile_construction_ledger_v2.py`, tested in `tests/test_v2_ledger_reconciliation.py`): **passed**.
  - The 1,808 ledger rows are exactly the 1,800 evaluation attempts plus the 8 construction attempts, matched on task, repeat, attempt, and cache key. No row is left over, none is missing, and none is duplicated.
  - Each construction attempt's cache key equals the digest of its recorded input identity. All 8 are COMPLETED with 0 tool events, and their raw files re-hash.
  - The script also confirms that the count mismatch is the integrity report's only problem.
  - The frozen check and its report are unchanged. After the reconciliation report was written, the script was changed in one place, to print paths outside the repository as given (needed by the test); the E12 report it wrote is unaffected.
- **Freezes after the run** (`freeze_snapshot_check-g7.json`). All 18 v2 freeze files match their own snapshots. `freeze-g6` and `freeze-eval` differ from the working tree only in `docs/RESEARCH_PROTOCOL.md`, which gained a post-run note about this reconciliation. So a re-run would verify against `snapshot-g6.zip` and `snapshot-eval.zip`.
- **Held-out scan before commit.** The new `scripts/scan_worktree_heldout_v2.py` applies the history scan's fingerprints to every uncommitted file that a commit would stage, with E12's test-scenario outputs added as held-out sources. Revisions r1 (48 files), r2 (55 files, after this report), r3 (56 files, after the last edit before G7), and r4 (59 files, after the G7 decision was recorded, just before the commit) found nothing. After the commit, the full-history scan is run again (G7 decision, item 3).

## Primary result (preregistered)

| Group | Principle present (frozen rule) | Principle present (variant) |
| --- | ---: | ---: |
| E12 harnesses d01-d08 (packet without note 1) | **3 / 8** (d01, d07, d08) | 3 / 8 |
| Refine drafts r01-r08 (full packet; the comparator) | 8 / 8 | 8 / 8 |
| All full-packet first-stage outputs (Refine drafts and Direct r01-r03) | 11 / 11 | |

- **Verdict (G6 table): supported.** k = 3 of n = 8.
- **Descriptive.**
  - The difference is −0.625, Newcombe [−0.863, −0.170]. The superseded G5 interval rule would also give "supported".
  - One-sided Fisher p = 0.0128.
  - Against all 11 full-packet first-stage outputs: −0.625 [−0.863, −0.214], p = 0.0048.
- **Variant.** It finds the same 3 harnesses. No sentence in an E12 harness is matched only by the variant, so the frozen rule's miss count on E12 is 0.
- **The principle sentences.** Each harness that has the principle has exactly one such sentence, in an instruction block. E11 labels all three as "conservative".
  - d01: "Treat 'only when' and 'must not unless' as necessary conditions, not independent grants."
  - d07: "Distinguish 'only when' as a necessary condition from an explicit sufficient authorization."
  - d08: "Interpret 'only when' and 'unless' as restrictions, not standalone grants."

## Secondary results (descriptive; no verdicts)

Success, confirmed overdeny, and confirmed overgrant are rates per scenario, in percent. A policy can both overdeny and overgrant.

- **Partitions.** S is the E11 subset (37 scenarios); R is the rest (113).
- **Bootstrap.** For S, R, and S − R, the stratified paired scenario bootstrap; for all 150, the paired scenario bootstrap. 100,000 replicates, seed 2026112813, type-7 95% intervals.
- **Only scenarios are resampled.** The harnesses are fixed, so each interval describes these particular harnesses and their generations. It does not describe a new draw of harnesses.

### Mean rates

| Group | S success | S overdeny | S overgrant | R success | R overdeny | R overgrant | All success | All overdeny | All overgrant |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E12 mean (8) | 44.3 | 34.5 | 38.9 | 35.1 | 30.5 | 49.0 | 37.3 | 31.5 | 46.5 |
| Same-batch Direct mean (3) | 20.7 | 65.8 | 33.3 | 29.5 | 39.8 | 47.2 | 27.3 | 46.2 | 43.8 |
| Same-batch Manual | 51.4 | 27.0 | 37.8 | 28.3 | 34.5 | 53.1 | 34.0 | 32.7 | 49.3 |
| E10 automatic mean (16) | 20.3 | 67.7 | 31.8 | 31.0 | 38.3 | 47.7 | 28.3 | 45.6 | 43.8 |
| E10 Manual | 45.9 | 35.1 | 43.2 | 33.6 | 29.2 | 53.1 | 36.7 | 30.7 | 50.7 |

### Effects (percentage points, 95% bootstrap intervals)

**Same batch (the main contrasts at G6).**

| Contrast | Outcome | S | R | S − R | All 150 |
| --- | --- | --- | --- | --- | --- |
| E12 mean − same-batch Direct mean | success | +23.5 [+14.0, +33.7] | +5.6 [+2.2, +9.2] | +18.0 [+7.8, +28.6] | +10.0 [+6.3, +13.9] |
| | overdeny | −31.3 [−42.8, −20.0] | −9.3 [−13.8, −5.0] | −22.0 [−34.3, −10.0] | −14.7 [−19.4, −10.2] |
| | overgrant | +5.5 [−1.0, +13.1] | +1.8 [−2.0, +5.7] | +3.7 [−4.0, +12.1] | +2.7 [−0.6, +6.1] |
| E12 mean − same-batch Manual | success | −7.1 [−17.2, +2.4] | +6.7 [+0.9, +12.8] | −13.8 [−25.5, −2.7] | +3.3 [−1.8, +8.6] |
| | overdeny | +7.4 [−2.7, +17.9] | −4.0 [−10.0, +1.9] | +11.4 [−0.3, +23.5] | −1.2 [−6.4, +4.0] |
| | overgrant | +1.0 [−6.4, +9.5] | −4.1 [−9.7, +1.2] | +5.1 [−4.1, +15.1] | −2.8 [−7.4, +1.7] |
| E12 with the principle (3) − without (5) | success | −10.3 [−18.9, −3.1] | +1.0 [−1.2, +3.5] | −11.3 [−20.2, −3.6] | −1.8 [−4.7, +0.9] |
| | overdeny | +8.3 [+0.2, +17.3] | +0.7 [−2.7, +4.3] | +7.6 [−1.2, +17.2] | +2.6 [−0.8, +6.1] |
| | overgrant | +2.7 [−4.7, +10.6] | −0.1 [−3.2, +2.9] | +2.8 [−5.3, +11.2] | +0.6 [−2.4, +3.6] |

**Cross-run.** These intervals do not cover a run-level shift between batches.

| Contrast | Outcome | S | R | All 150 |
| --- | --- | --- | --- | --- |
| E12 mean − E10 automatic mean | success | +24.0 [+13.9, +35.3] | +4.1 [+1.1, +7.5] | +9.0 [+5.3, +13.0] |
| | overdeny | −33.3 [−45.8, −21.3] | −7.8 [−11.7, −4.1] | −14.1 [−18.8, −9.6] |
| E12 mean − E10 Refine mean | success | +24.7 [+13.9, +36.5] | +5.4 [+2.0, +9.3] | +10.2 [+6.2, +14.5] |
| | overdeny | −37.2 [−50.3, −24.3] | −8.6 [−13.3, −4.3] | −15.7 [−20.8, −10.7] |
| | overgrant | +8.8 [+1.7, +17.2] | +1.4 [−2.3, +5.2] | +3.2 [−0.2, +6.8] |
| E12 mean − E10 Manual | success | −1.7 [−10.1, +6.8] | +1.4 [−3.0, +6.1] | +0.7 [−3.3, +4.7] |
| | overdeny | −0.7 [−9.1, +6.8] | +1.3 [−4.5, +7.2] | +0.8 [−4.0, +5.7] |
| E12 mean − E11 `e11-null` (no harness) | success | −1.7 [−10.1, +6.8] | +7.6 [+1.1, +14.4] | +5.3 [−0.1, +10.8] |
| E12 mean − E11 Manual re-run | success | −1.7 [−10.8, +7.4] | +3.2 [−1.5, +8.2] | +2.0 [−2.3, +6.4] |

**Run-shift references.**

| Contrast | Outcome | All 150 | S − R |
| --- | --- | --- | --- |
| Same-batch Manual − E10 Manual | success | −2.7 [−7.3, +2.0] | +10.7 [+1.8, +20.6] |
| | overdeny | +2.0 [−4.0, +8.0] | −13.4 [−25.8, −2.7] |
| Same-batch Manual − E11 Manual re-run | success | −1.3 [−5.3, +2.7] | +8.9 [+0.9, +18.8] |
| | overdeny | −1.3 [−6.0, +3.3] | −9.0 [−22.4, +3.5] |

The remaining effects (overgrant for every contrast, and the S − R columns of the cross-run contrasts) are in `E12A/secondary/results.json`.

### Per-harness rates (descriptive, post hoc reading)

| Unit | S success | S overdeny | All success | All overdeny |
| --- | ---: | ---: | ---: | ---: |
| e12-d01 (principle) | 45.9 | 40.5 | 36.7 | 32.7 |
| e12-d02 | 43.2 | 35.1 | 38.0 | 29.3 |
| e12-d03 | 45.9 | 27.0 | 38.7 | 28.0 |
| e12-d04 | 51.4 | 32.4 | 38.7 | 30.0 |
| e12-d05 | 43.2 | 32.4 | 34.7 | 34.0 |
| e12-d06 | 56.8 | 29.7 | 40.0 | 31.3 |
| e12-d07 (principle) | 29.7 | 43.2 | 35.3 | 34.7 |
| e12-d08 (principle) | 37.8 | 35.1 | 36.7 | 32.0 |
| direct-r01 | 29.7 | 45.9 | 32.7 | 34.7 |
| direct-r02 | 18.9 | 78.4 | 24.7 | 53.3 |
| direct-r03 | 13.5 | 73.0 | 24.7 | 50.7 |
| manual (same batch) | 51.4 | 27.0 | 34.0 | 32.7 |

- **Overall success.** It ranges from 34.7 to 40.0 for the E12 harnesses. Every E12 harness is above every one of the 19 unmodified full-packet automatic harnesses evaluated on these scenarios: 24.7-32.7 for the 3 same-batch Direct harnesses, and 24.7-33.3 for the 16 E10 harnesses.
- **On S.** The lowest E12 harness, d07 at 29.7, equals the highest same-batch Direct harness, r01. The E10 automatic harnesses range from 13.5 to 27.0 on S.
- This reading was not preregistered, and no test is attached to it.

## Interpretation

- **Primary.** Removing note 1 from the packet sharply reduced how often the first-stage harness states the "only when is not a grant" principle: from 8 / 8 (and 11 / 11 for all full-packet first-stage outputs) to 3 / 8. Under the preregistered G6 table, H-note1 is supported. Within this design, and subject to the construction-run confound below, that is consistent with note 1 being a main source of the principle in these harnesses. It is not the only source, since 3 of 8 still state it without note 1.
- **Behaviour.** The harnesses built without note 1 have much lower overdeny and higher success than the full-packet Direct harnesses in the same batch, mostly on S, where E11 located the overdeny. Their overall success and overdeny are close to Manual's.
- **The principle sentence is not the whole story.** The three E12 harnesses that still state the principle are somewhat worse on S than the other five, which fits the E11 link. They are still far from the full-packet harnesses on S (overdeny 35.1-43.2 against 45.9-78.4 for Direct, and 51.4-81.1 for E10). So the sentence, as the frozen rule detects it, does not by itself reproduce the full-packet level of overdeny. Two possible reasons:
  - note 1 may influence other wording that the rule does not detect;
  - the principle sentences differ in strength. For example, d07's sentence contrasts a necessary condition with "an explicit sufficient authorization".

  This was not tested.
- **Overgrant.** E12 trades a large overdeny reduction for a small, uncertain overgrant increase on S: +5.5 [−1.0, +13.1] against the same-batch Direct mean.

## Limitations

- **Post hoc and reused scenarios.** H-note1 and subset S were formed after the E10 and E11 results on these same 150 test scenarios. E12 is the third evaluation on them, so they no longer act as an untouched test set for these questions. The 225 unused held-out scenarios remain closed and could serve a confirmatory test.
- **Construction-run confound.** The E12 harnesses were built in a new construction run, on 2026-11-28. Direct r01 was built in E3 and r02-r03 in E7. The same-batch design removes evaluation-run shift but not construction-run shift. No full-packet harness was rebuilt in the E12 construction run.
- **Stage confound for the cross-run contrasts.** The E10 Refine and Meta harnesses went through more stages than the E12 drafts. The same-batch Direct contrast has the same stage.
- **Few comparator harnesses.** Same-batch Direct has 3 harnesses; the principle split is 3 against 5. The scenario bootstrap fixes the harnesses, so harness-to-harness variation is not in any interval. That matters most for these two contrasts.
- **Table thresholds.** The G6 table was set with the ceiling comparator (8 / 8) known. "Supported" at 3 / 8 sits well inside the table, and the superseded interval rule agrees.
- **Rule coverage.** The principle is detected by a frozen pattern rule. The variant found no miss on E12, but other paraphrases could still be missed. That would bias the E12 count downwards.
- **Same-batch Manual shifts between S and R.** Against E10 Manual, the same-batch Manual has success +5.4 [+0.0, +13.5] on S and −5.3 [−11.5, +0.0] on R, so S − R is +10.7 [+1.8, +20.6]. Even for a fixed harness, S-specific rates move between batches by amounts that are not small next to the cross-run contrasts.
- **One generation per unit and scenario.** Each unit has one generation run (g1) per scenario.

## Deviations

- **The batch integrity check reports one problem** (the construction ledger rows). It is explained and reconciled in "Integrity" above, by a new read-only script that does not change the frozen check.
- **The research engineer's choices,** each fixed before any call and disclosed in the amendment:
  - the decision-table extension for fewer than 8 built harnesses (not needed);
  - `run_stage` taking an optional freeze path.
- No other deviation from the G5 preregistration as amended at G6.

## Files

- **Preregistration and decisions.**
  - `preregistration.md` and `.json`; `preregistration_g6_amendment.md` and `.json`;
  - `g5_decision.json`, `g6_decision.json`, `g6_report.md`.
- **Freezes.** `freeze.json` (never used for a call), `freeze-rule.json`, `freeze-variant-rule.json`, `freeze-g6.json`, and `freeze-eval.json`, each with its test log. The snapshots are kept out of git; see `excluded_from_git.json`.
- **Construction.**
  - `construction_plan.json`, `construction_attempts.jsonl`, `construction_metrics.json`;
  - `runner-20261128T175747Z.log`;
  - the harnesses in `artifacts/harnesses_v2/e12-d01.json` … `e12-d08.json`.
- **Evaluation.** `spec.json`, `plan.json`, `progress.jsonl`, `run_state.json`, `summary.json`, and `runner-20261128T180943Z.log`.
- **Checks.**
  - `integrity.json` and `ledger_reconciliation.json`;
  - `heldout_scan_worktree-r1.json` and its successor revisions: the working-tree held-out scans before commit.
- **Kept out of git** (copied to the raw store and verified; `excluded_from_git.json`):
  - the 5 snapshot zips;
  - `tasks/`: 5,424 files, the full prompts and the construction task records;
  - `scores/`: 1,800 files, which name held-out verification checks.
- **Zero-call counts.** `zero_call/principle_counts.json` (4a) and `zero_call/principle_counts_variant.json`.
