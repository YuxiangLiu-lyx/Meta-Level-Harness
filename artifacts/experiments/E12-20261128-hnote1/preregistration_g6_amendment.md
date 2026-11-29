# E12-20261128-hnote1: G6 amendment to the preregistration

**Status.** EXPLORATORY; H-note1 is a post hoc hypothesis.

- **What this is.** The user's G6 decision (2026-11-28; `g6_decision.json`) amends the G5 preregistration (`preregistration.md`).
- **When.** Before any E12 model call. No E12 harness exists yet.
- **Freeze.** It is frozen in `freeze-g6.json`, which supersedes `freeze.json`. No call was made under `freeze.json`.
- **Scope.** Only the parts named here change. The packet, the prompt, the construction rule, the frozen principle rule, the comparator, the seeds, and the bootstrap stay as preregistered.

## 1. Primary outcome: new decision table (user-specified)

**Unchanged.**

- **Measure.** k of n built E12 harnesses state the principle under the frozen rule (`scripts/e12_principle_rule_v2.py`, `freeze-rule.json`).
- **Comparator.** The Refine drafts, 8 / 8.

**Verdict, replacing the G5 interval rule:**

| E12 harnesses with the principle (of 8) | Verdict |
| ---: | --- |
| 0-4 | **supported** |
| 5-6 | **inconclusive** |
| 7-8 | **not supported** (no substantial drop; note 1 is not a necessary source) |

- **The Newcombe interval** (method 10) is still reported, as description only. The superseded G5 interval verdict is reported too, labelled superseded.
- **Fewer than 8 built.** The same proportion limits apply: supported if k/n ≤ 1/2, not supported if k/n ≥ 7/8, otherwise inconclusive. The user gave the table for 8; this extension is the research engineer's, fixed here before any call.
  - With 7 built: k ≤ 3 supported, k = 7 not supported, k = 4-6 inconclusive.
  - With 6 built: k ≤ 3 supported, k = 6 not supported, k = 4-5 inconclusive.
  - With none built: not estimable.
- **Code.** `analyze_e12_v2.table_verdict`.

## 2. Broader descriptive variant (user-specified; never decides a verdict)

**Definition.** `scripts/e12_principle_variant_v2.py`.

- Every pattern of the frozen rule (#0-#3, #1h, #2h) gets a twin in which each window `[^.;]` becomes `[^.]`. A window may then cross a semicolon, but not a period. The twin IDs end in `s`.
- Sentence splitting is unchanged. The variant contains the frozen rule, sentence by sentence.
- **The known wordings it covers.**
  - Meta r04, hyphen: "A necessary-condition statement alone does not grant access." The frozen rule already matches this through #2h.
  - Meta r06, semicolon: "A necessary condition limits permission; it does not independently create permission." Only the variant matches this, through #2s.

**Freeze.** The variant is frozen in `freeze-variant-rule.json` before it runs on any text. Its zero-call count over the 35 4a texts is then written to `zero_call/principle_counts_variant.json`. It gives the comparator under the variant, before any E12 output.

**Reported next to the frozen rule.**

- E12 and Refine-draft presence under the variant;
- the difference, with its Newcombe interval;
- the decision table read on the variant counts, if the drafts are still 8 / 8 under the variant;
- the sentences that only the variant matches;
- the number of E12 harnesses that are present only under the variant, which is the frozen rule's miss count.

**The conclusion follows the frozen rule.**

**Variant count over the 4a texts** (zero calls). It was run once, after `freeze-variant-rule.json` (`096f0a2c…`, 161 files, 188/188 tests), and is written to `zero_call/principle_counts_variant.json`. This section was added after that run and before `freeze-g6.json`.

| Stage | Texts | Frozen rule | Variant |
| --- | ---: | ---: | ---: |
| Refine draft r01-r08 (the comparator) | 8 | 8 | **8** |
| Refine revision r01-r08 | 8 | 8 | 8 |
| Meta guidance r01-r08 | 8 | 7 | 7 |
| Meta harness r01-r08 | 8 | 7 | 8 |
| Direct r01-r03 | 3 | 3 | 3 |

- **Variant-only sentences: 2.** One is the Meta r06 harness sentence quoted above, which makes Meta r06 present. The other is in the Refine r08 draft, which is already present under the frozen rule: "A necessary condition constrains a permission; satisfying it does not independently grant access."
- **The comparator under the variant is 8 / 8**, so the decision table can be read on the variant counts as well.

## 3. Same-batch controls (user-specified)

**Units.** The evaluation batch holds:

- every built E12 harness, in d order;
- then `direct-r01`, `direct-r02`, `direct-r03`, and `manual`.

Every unit uses generation run g1, on the 150 `option_A` test IDs.

- **Interleaving.** The runner's scenario-major order rotates the unit list per scenario under the preregistered order seed 2026112812, so all 12 units run interleaved in one batch.
- **Fresh generations.** The cache key includes the experiment ID, so every control output is new. Up to 1,800 generations: 1,200 for E12 and 600 for the controls.
- **Code.** `build_e12_harnesses_v2.CONTROLS` writes the controls into `spec.json`. The script checks them against this amendment (`preregistration_g6_amendment.json`) before any call.

**Secondary contrasts (descriptive; no verdicts).** Success, confirmed overdeny, and confirmed overgrant on S (37), R (113), S − R, and all 150. The bootstrap and seed are unchanged.

- **Main (same batch):**
  - the E12 mean minus the same-batch Direct mean. This is the same stage and instruction with the full packet, so it is the closest comparison for success and overdeny;
  - the E12 mean minus the same-batch Manual.
- **Kept (cross-run):**
  - the E12 mean minus the E10 automatic mean, the E10 Refine mean, E10 Manual, E11 `e11-null`, and the E11 Manual re-run;
  - E12 with the principle minus E12 without it, when both groups are non-empty.
- **Run-shift references:** the same-batch Manual minus E10 Manual, and minus the E11 Manual re-run.

## 4. Cap and gate

- **Cap.** 7,500 → 8,000 (`configs/runtime_v2.json`; disclosed in the protocol).
  - The ledger is at 5,780. E12 plans 8 construction stages and up to 1,800 generations, which is 7,588 in all.
  - That leaves 412 attempts for retries and DESIGN_INVALID replacements.
- **Gate.** There is no stop between construction and evaluation.
  - **Sequence:** `freeze-g6.json`, then construction (`--freeze freeze-g6`), the primary analysis, the evaluation plan, `freeze-eval.json`, the evaluation run, the integrity check, the secondary analysis, and **G7**.
  - **Stop conditions** are unchanged: authentication failure, a usage or quota limit, any tool event, or a freeze-check failure. If one occurs, everything stops and is reported.

## 5. Limitations added at G6

- **The table's thresholds were chosen with the ceiling comparator known (8 / 8).** "Not supported" now means at most one harness fewer than the drafts. This is a practical-equivalence reading set by the user, not a statistical test: the Newcombe interval at 7 / 8 still includes drops of up to 0.47.
- **Same-batch Direct** has only 3 harnesses, against 8 for E12. Its mean carries more harness-level variation.
- **Remaining stage confound.** Direct r01-r03 were built in E3 and E7, with the same instruction and the full packet. E12 differs from them in the packet and in the construction run.
- **Exposure.** The research engineer has now seen the variant's definition and the two known wordings it targets. The variant count over the 4a texts is run only after its freeze.

## Deviations

None so far.
