# E11-20261127-mechanism: G4 amendment to the preregistration

**Status.** EXPLORATORY, with post hoc hypotheses.

- **When it was written.** After the user's G4 decision (2026-11-27). This was before the subset rule was run on any test scenario, and before any E11 model call.
- **Freezes.** It was first frozen in `freeze-subset-rule.json`, together with the rule and the analysis code. It is frozen again in the run freeze `freeze-g4a.json`.
- **Relation to `preregistration.md`.** That document is unchanged; this one adds to it. Every prediction in `preregistration.md` stays as it was.

## 1. G4 decision (`g4_decision.json`)

- **Option A.** The conservative-sentence rule runs as frozen. The classifier audit (`g4_report.md` section 7) is reported as a limitation.
- **One amendment that does not depend on any result:** a requirement-text subset, an analysis on that subset, and mechanism predictions.
- **A correction** about Meta r04 (section 5).
- **A post hoc hypothesis**, recorded but not tested (section 6).
- **Then** a new freeze, a checkpoint commit with no push, and the run.

## 2. Subset rule (`scripts/e11_subset_rule_v2.py`)

### What it reads

The rule reads only the `id` and `requirements` fields of the 150 option_A test scenarios. It reads no schema, no model output, no evaluation result, no reference policy, and no verification plan.

### Definition

The user's definition: one sentence lists several roles joined by "or", it contains "only when" or "only if", and at least one listed role appears in no "must succeed" or "must be able to" sentence. It is implemented deterministically as follows (all matching is case-insensitive).

1. **Sentences.** The requirements are split into lines. Each line is split after ".", "!", or "?" when whitespace and an upper-case letter, a quote, or "(" follow.
2. **Roles.** The roles come from the scenario's own "The people involved are …" sentence.
   - The list ends at ", and one/a single/any/the same person …" or at ";". It is split at commas and at "and"/"or". Leading articles are removed.
   - A role is mentioned by its listed (plural) form or by a singular form, in which one word is made singular.
   - Mentions are whole words. The longer of two overlapping mentions wins: "officer" inside "supervisory officer" is a mention of "supervisory officer".
3. **Or-lists.** A group is a run of role mentions separated only by ", ", " or ", or ", or " (optionally followed by an article). The group is an or-list if it names at least 2 distinct roles and at least one separator contains "or". "A, B, and C" is not an or-list, and neither is "neither A nor B".
4. **Success sentences.** These contain "must", then "succeed" or "be able to", with at most 2 words in between, none of which is "not" or "never".
5. **Subset S.** A scenario is in S when some sentence contains "only when" or "only if" together with an or-list, and at least one role in that sentence's or-lists is mentioned in no success sentence. **Rest R** is the other planned test scenarios.

### Descriptive counts only (no analysis uses them)

- A variant that also counts "only while/after/once/during".
- The number of scenarios with no role-vocabulary sentence.
- The number of "only when/if" sentences that contain "or" but no or-list of roles.

### Outputs

- `subset/subset_rule_outputs.json`: IDs, flags, counts, and hashes, with no requirement text. It is committed.
- `subset/subset_evidence_heldout.json`: the matched sentences and roles. It contains held-out text, so it is not committed.

### Development and exposure

The rule was written from the user's definition. It was developed and checked only on the opened design20 and validation100 texts (120 scenarios).

- **Main rule on those texts.** It flags 27 of the 120. Every one of the 120 has a vocabulary sentence and a success sentence.
- **Extended variant on those texts.** It flags 54 of the 120. The extra cases come mainly from "only after" (18 sentences) and "only while" (9). The main rule keeps to the user's wording; the variant is a count only.
- **Prior exposure to test text.** The research engineer had seen the denied requests of 4 test scenarios, in E10P (f) and E11 zero-call (b). The rule was not tuned on any test text.

## 3. Partition analysis (`scripts/analyze_e11_subset_v2.py`)

### Outcomes and descriptive tables

The outcomes are the same per-scenario indicators as in `analyze_e11_v2.py`: success (PASS), confirmed overdeny, and confirmed overgrant. Rates are computed within each partition.

Descriptive tables give counts and rates on S, on R, and on all 150 scenarios. They cover every E11 unit, E10 Manual, each of the 16 E10 automatic harnesses, and the E10 automatic mean.

### Effects

The effects are the main E11 contrasts:

- `e11-null` − E10 automatic mean;
- `e11-null` − Manual re-run;
- Manual re-run − E10 automatic mean;
- the pooled RM effect (mean of the 4 ablated − same-run control contrasts), plus each RM harness separately;
- TP conservative − Manual re-run;
- TP neutral − Manual re-run;
- TP conservative − TP neutral;
- the generation-noise reference: E11 − E10 for each of the 5 re-run controls.

Each effect is estimated within S, within R, and as the difference S − R, in percentage points.

### Bootstrap

- **Design.** A stratified paired scenario bootstrap with harnesses fixed: 100,000 replicates, seed **2026112713**, Python `random.Random`.
- **Draws.** In each replicate, |S| scenarios are drawn with replacement from S, then |R| scenarios from R. The same draw is applied to every unit of both experiments.
- **Intervals.** 95% percentile intervals, with type-7 quantiles.
- **Why stratified.** S is fixed by a text rule, so each partition keeps its own size.

### Verdicts

The verdict rules are the same as in `preregistration.md`, plus one addition:

- **Supported:** every component's interval lies on the predicted side of 0.
- **Not supported:** any component's interval lies entirely on the other side.
- **Inconclusive:** otherwise.
- **Not estimable:** S or R is empty.

There is no multiplicity adjustment, because E11 is exploratory.

## 4. Mechanism predictions (frozen)

The user's statement is that the NH, RM, and TP effects are concentrated mainly in the subset. It adds that the TP transplant block, whose sentences all say that "only when" is not a grant, markedly increases Manual's overdeny on the subset and changes it little on the other scenarios.

"Concentrated in S" means the effect per scenario is larger in S than in R, in the predicted direction. It is measured as the difference of within-partition effects (S − R). It is not a claim about the share of the total effect.

| ID | Effect | Components (all required) |
| --- | --- | --- |
| **M1** | NH: `e11-null` (E11) − E10 automatic mean | overdeny S − R < 0; success S − R > 0 |
| **M2** | RM pooled: mean over the 4 selected harnesses of (ablated − same-run control) | overdeny S − R < 0; success S − R > 0 |
| **M3** | TP: `e11-manual-tp-conservative` − Manual re-run | overdeny S − R > 0; success S − R < 0 |
| **M4** | TP: `e11-manual-tp-conservative` − Manual re-run, overdeny | overdeny within S > 0; overdeny S − R > 0 |

The following are reported without a verdict:

- **The TP overdeny change within R, for M4.** It is shown with its interval next to the generation-noise reference. "Little" has no numeric threshold.
- **Per-harness RM differences.**
- **The other effects in all three scopes.**
- **The descriptive tables.**

Machine-readable form: `preregistration_g4_amendment.json`, which mirrors `PREDICTIONS` in the analysis script.

## 5. Correction to the G4 report (Meta r04)

`g4_report.md` section 6(b) described Meta r04 as "a harness that argues the opposite but fails the same way". **That is wrong. Meta r04 is not a counterexample.** It contains "A necessary-condition statement alone does not grant access". This is the same "only when / necessary condition is not a grant" principle, which the frozen rule misses because of the hyphenated wording.

**Meta r06** (re-read for this correction; zero-call, harness text only) contains the same principle in wording the rule also misses: "A necessary condition limits permission; it does not independently create permission."

So all 16 automatic harnesses state the principle: 14 in rule-detected wording, and Meta r04 and r06 in missed wording. All 16 fail the 4 E10P cases, and Manual, which does not state it, passes them. This is consistent with the hypothesis, but it is descriptive and makes no causal claim. The original text is kept in `g4_report.md` with a correction note.

## 6. Post hoc mechanism hypothesis (recorded, not tested by E11)

**H-note1.** The "only when is not a grant" principle in the automatic harnesses may come from over-generalizing design-packet note 1. The note reads:

> "IAM modification: the baseline broadened an organization-unit exception into permission for non-owner cases. Keep exception scope local and distinguish an exception to a prohibition from an independent grant."

The note warns against turning an *exception to a prohibition* into a grant. The harness sentences extend this warning to every "only when"/"only if" condition and to necessary conditions in general. The same packet was supplied unchanged to every automatic design stage.

**What E11 can and cannot show about this.**

- **NH and TP.** NH shows behaviour with no harness, and TP shows the effect of adding the principle. Neither shows where the principle came from.
- **Possible test (not planned).** Build harnesses from the packet with note 1 removed or reworded, then count how often the principle appears.
  - That needs new construction calls, a new experiment ID, and the user's approval.

## 7. Freeze sequence

1. **`freeze-subset-rule.json`** (and `snapshot-subset-rule.zip`). Made after the full test suite passed and before the subset rule runs on any test scenario. It covers:
   - the rule;
   - the subset analysis code;
   - this amendment;
   - `g4_decision.json`;
   - the corrected `g4_report.md`.
2. **Subset rule run.** It writes `subset/`, and the IDs and count are listed.
3. **`freeze-g4a.json`** (and `snapshot-g4a.zip`). This is the run freeze, made after the full test suite passes again.
   - It supersedes `freeze.json`, which stays unchanged; no call was made under it.
   - The runner and the integrity check use `--freeze freeze-g4a`.
4. **Checkpoint commit** (no push), excluding held-out content. Then the detached E11 run starts.

## 8. Deviations

None so far. Any deviation is recorded with its reason before the analysis.
