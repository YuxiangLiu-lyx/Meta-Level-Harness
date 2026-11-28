# E12-20261128-hnote1: preregistration

**Status.** EXPLORATORY, with a post hoc hypothesis.

- **H-note1 is post hoc.** It was recorded at G4 (E11, 2026-11-27), after the E10 and E11 results were seen. Every E12 report must say so.
- **When this was written.** After the 4a zero-call count, which is reported in `g6_report.md`. Before any E12 model call.
- **Freeze.** This document is frozen in `freeze.json` before the first E12 call.

## Hypothesis (post hoc)

**H-note1.** The automatic harnesses state that "only when" is a prerequisite and not a grant, a principle that E11 linked to overdeny. The principle may come from over-generalizing note 1 of the design packet's `sanitized_error_notes`:

> "IAM modification: the baseline broadened an organization-unit exception into permission for non-owner cases. Keep exception scope local and distinguish an exception to a prohibition from an independent grant."

If H-note1 holds, harnesses built from the packet without note 1 should state the principle less often than harnesses built from the full packet with the same stage instruction.

## Design

**Packet.** `packet/design_packet_no_note1.json` (sha256 `d8c04302…`) is `artifacts/design_packet.json` (sha256 `f4dc079b…`) with item 1 of `sanitized_error_notes` removed. Everything else is byte-identical.

- The file is one line shorter: line 49 was removed.
- The stage prompt is 218 bytes shorter: line 59 was removed.
- The full-packet prompt is identical (sha256 `12517183…`) to the 7 E7 refine-draft prompts, the 2 E7 Direct prompts, and the E3 reconstruction for refine-draft and Direct.
- The record is `zero_call/prompt_identity.json`, made by `scripts/e12_packet_v2.py`.
- `packet_policy` ("The same packet is supplied unchanged to every automatic design stage.") is kept verbatim, as specified.

**Construction.** `scripts/build_e12_harnesses_v2.py`; plan in `construction_plan.json`.

- **What is built.** 8 harnesses, `e12-d01` to `e12-d08`. Each is one fresh, tool-free Codex session with `construction_v2.FIRST_INSTRUCTION` (sha256 `f3abb419…`, the instruction shared by Direct and refine-draft) and the E12 packet.
- **Prompt.** The prompt sha256 is `c213afbe…`, identical for all 8 harnesses. The repeat identity enters only the task identity and cache key.
- **Order.** d01 to d08, serially.
- **Runtime.** The same as E10 and E11: Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s, v1.1 single infrastructure retry.
- **Failure rule (E7).** DESIGN_INVALID is kept and replaced once (a2); a stage that fails twice yields no harness, with no substitute.
- **Stops.** Authentication, usage or quota limit, any tool event, or any freeze-check failure stops construction.

**Rule.** `scripts/e12_principle_rule_v2.py`, frozen in `freeze-rule.json` (`f96f10ee…`) before it ran on any text.

- It is the frozen E11 family `only_when_necessary_condition` (4 patterns) plus the disclosed hyphen amendment (`#1h`, `#2h`).
- **Principle present:** at least one sentence of the harness (instruction blocks and checklist) matches.
- **Known miss:** the Meta r06 wording, "…limits permission; it does not independently create permission", is not matched.

## Outcomes and predictions

### Primary (preregistered; `analyze_e12_v2.py primary`, run after construction)

- **E12 proportion.** k_E12 / n_E12: the built E12 harnesses with the principle present.
- **Comparator.** k_D / n_D: the Refine drafts r01-r08 with the principle present. From the frozen 4a count this is **8 / 8**.
- **Prediction.** E12 proportion − draft proportion < 0.
- **Interval.** 95% Newcombe hybrid-score interval (method 10).
- **Verdict.**
  - Supported: the upper limit is < 0.
  - Not supported: the lower limit is > 0.
  - Inconclusive: otherwise.
  - Not estimable: n_E12 = 0.

**Decision table** (n_D = 8, k_D = 8; a property of the design, computed before any call):

| E12 harnesses with the principle (n_E12 = 8) | Difference | 95% interval | Verdict |
| ---: | ---: | --- | --- |
| 0 | −1.000 | [−1.000, −0.541] | supported |
| 1 | −0.875 | [−0.978, −0.401] | supported |
| 2 | −0.750 | [−0.929, −0.280] | supported |
| 3 | −0.625 | [−0.863, −0.170] | supported |
| 4 | −0.500 | [−0.785, −0.068] | supported |
| 5 | −0.375 | [−0.694, +0.027] | inconclusive |
| 6 | −0.250 | [−0.591, +0.120] | inconclusive |
| 7 | −0.125 | [−0.471, +0.215] | inconclusive |
| 8 | 0.000 | [−0.324, +0.324] | inconclusive |

If fewer harnesses are built, the same rule applies with the smaller n_E12: with 7 built, at most 4 present is supported; with 6 built, at most 3.

**Also reported (descriptive).**

- the comparison against all 11 full-packet first-stage outputs (Refine drafts and Direct r01-r03, 11 / 11 present);
- a one-sided Fisher exact p-value;
- each harness's principle sentences, with pattern IDs and E11 labels.

### Secondary (descriptive; no verdicts; `analyze_e12_v2.py secondary`, run after evaluation)

**Evaluation.**

- **Plan.** Every built E12 harness, generation run g1, on the 150 `option_A` test IDs (ids_sha256 `7546291504af…`). The run is scenario-major with order seed **2026112812**, up to 1,200 generations.
- **Comparison with E10 and E11.** The runtime, verifier v2, public instructions, and stop rules are the same.
- **Plan file.** The evaluation `plan.json` is made after construction from the frozen template: `spec.json` is written by the construction script. The evaluation then gets its own run freeze, `freeze-eval.json`.

**Outcomes.** Success, confirmed overdeny, and confirmed overgrant on the E11 subset S (37), the rest R (113), and all 150.

**Comparators.**

- E10 Manual;
- the 16 E10 automatic harnesses, and their mean;
- the E10 Refine r01-r08 mean;
- E11 `e11-null`;
- the E11 Manual re-run.

**Contrasts.**

- The E12 mean minus each comparator.
- E12 with the principle minus E12 without it, if both groups are non-empty.
- **Bootstrap.** The stratified paired bootstrap for S, R, and S − R; the paired bootstrap for all 150. 100,000 replicates, seed **2026112813**, type-7 95% intervals.

## Known limitations (recorded before any call)

- **Ceiling comparator.** The Refine drafts are at 8 / 8, so "not supported" cannot occur.
  - The primary test detects only a large drop: at most 4 of 8 E12 harnesses with the principle.
  - No change, 8 / 8, is inconclusive, not evidence against H-note1 under this rule.
- **Rule recall.** The rule misses some wordings of the principle, for example the Meta r06 form. An E12 harness that states the principle only in missed wording counts as "absent". This biases the primary outcome toward supporting H-note1.
- **Single intervention.** Removing note 1 also removes the only note about exceptions and grants. A drop would show that note 1 matters, not exactly how the principle is derived from it.
- **One stage only.** E12 builds draft-stage harnesses. The E10 automatic harnesses are revised (Refine) or guidance-based (Meta), so the secondary comparisons cross both stage and run.
- **Run-level shift.** The secondary comparisons cross runs (E12 against E10 or E11). The E11 estimate of the shift is +2.00 [−0.40, +4.40] pp for overdeny.
- **Exposure.** The research engineer has seen the E11 results and the 4a output, which lists the principle sentences of all 35 construction texts. The engineer read the final harnesses earlier, at G4. The E12 harnesses do not exist yet.

## Deviations

None so far. Any deviation is recorded with its reason before the analysis.
