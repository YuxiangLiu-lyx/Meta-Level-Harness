# E12-20261128-hnote1: G6 report (4a zero-call count, packet, design, and decisions)

**Status.**

- **Done:** 4a was EXECUTED and ANALYZED (zero calls). The E12 packet, prompt identity, construction plan, preregistration, and analysis code are IMPLEMENTED and TESTED.
- **Not done:** no E12 model call has been made. The run freeze `freeze.json` is made after this report. The next model call needs the user's approval at G6.
- **Label.** H-note1 is a post hoc hypothesis, and E12 is EXPLORATORY.

## 1. 4a: the principle in the existing construction texts (`zero_call/principle_counts.json`)

**Rule.** `scripts/e12_principle_rule_v2.py`, frozen in `freeze-rule.json` (`f96f10ee…`, 141 files, 161/161 tests) before it ran on any text.

- It is the frozen E11 family `only_when_necessary_condition` plus the hyphen twins `#1h` and `#2h`.
- A text "has the principle" when at least one sentence matches.

**Presence by stage.**

| Stage | Texts | Principle present (amended rule) | Present (E11 rule only) | Principle sentences |
| --- | ---: | ---: | ---: | ---: |
| Refine draft r01-r08 | 8 | **8** | 8 | 10 |
| Refine revision r01-r08 | 8 | **8** | 8 | 10 |
| Meta guidance r01-r08 | 8 | **7** | 7 | 7 |
| Meta harness r01-r08 | 8 | **7** | 6 | 8 |
| Direct r01-r03 | 3 | **3** | 3 | 5 |

**Transitions.**

| Pair | Stays | Disappears | Appears | Stays absent |
| --- | ---: | ---: | ---: | ---: |
| Refine draft → revision (8) | 8 | 0 | 0 | 0 |
| Meta guidance → harness (8) | 6 | 1 (r06) | 1 (r04) | 0 |

**What the counts show.**

- **The principle is already present at the first stage that sees the packet.** All 8 Refine drafts and all 3 Direct harnesses have it, and so do 7 of 8 Meta guidance texts. That is 11 of 11 full-packet first-stage harness outputs.
  - Revision never removes or adds it.
  - Meta guidance → harness keeps it in 6 of 8 pairs.
- **The two Meta changes.**
  - **Meta r06 "disappears" only under the rule.** Its harness states the principle in the known-missed wording ("A necessary condition limits permission; it does not independently create permission.").
  - **Meta r04 "appears" for real.** Its guidance has no principle sentence, and its harness has the hyphenated sentence ("A necessary-condition statement alone does not grant access."), which only the amended rule matches.
- **The sentences are restated, not copied.**
  - Across the 16 pairs, only 1 principle sentence is carried over verbatim (refine-r04). In the other pairs the principle reappears in new wording.
  - Most principle sentences carry the E11 label "conservative". One Direct sentence is "mixed" (a counter pattern also matches), and the Meta r04 hyphen sentence is "other".
- **What the counts cannot show.** They are consistent with H-note1, but also with a model prior or other parts of the packet. Only the E12 intervention can separate these.

## 2. The E12 packet and prompt (`zero_call/prompt_identity.json`, by `scripts/e12_packet_v2.py`)

- **Packet.** `packet/design_packet_no_note1.json`, sha256 `d8c04302…`, 53 lines. It is `artifacts/design_packet.json` (`f4dc079b…`, 54 lines) with line 49, the note-1 line, removed.
  - The other two notes, `packet_policy`, the Manual harness, the representative inputs, and the statistics are unchanged.
- **Prompt.** The Direct/refine-draft stage prompt built from the full packet (sha256 `12517183…`) equals all 9 recorded E7 refine-draft and Direct prompts and the E3 reconstruction.
  - The E12 prompt (sha256 `c213afbe…`, 10,216 bytes) is that prompt with exactly line 59 (218 bytes) removed.
  - The note text occurs nowhere in it.
- **What stays inconsistent.** `packet_policy` still says the same packet goes to every automatic design stage, which is no longer true across experiments. It is kept verbatim because the user specified "everything else byte-identical".

## 3. E12 design (frozen in `preregistration.md` and `preregistration.json`)

- **Construction.** 8 calls, `e12-d01` to `e12-d08` (`scripts/build_e12_harnesses_v2.py`; `construction_plan.json`). The failure, retry, and stop rules are those of E7.
- **Primary outcome.** The proportion of E12 harnesses with the principle, against the Refine drafts (8 / 8). Newcombe 95% interval; supported if the upper limit is < 0.
- **Secondary outcome.** 1,200 generations on test150 (order seed 2026112812). Success, overdeny, and overgrant on S, R, and all 150, against the E10 and E11 comparators (seed 2026112813). Descriptive.
- **Cap.** 6,500 → 7,500 (`configs/runtime_v2.json`; disclosed in the protocol). The ledger is at 5,780.
- **Sequence after approval.**
  1. Construction.
  2. Primary analysis.
  3. Evaluation `plan.json` from the frozen template.
  4. `freeze-eval.json`.
  5. Evaluation run (detached).
  6. Integrity check.
  7. Secondary analysis.
  8. **G7**.

**Decision table for the primary outcome** (8 built):

| E12 harnesses with the principle | Verdict |
| --- | --- |
| at most 4 of 8 | supported |
| 5 to 8 of 8 | inconclusive ("not supported" cannot occur) |

## 4. Limitations for the decision

- **Ceiling.** The draft rate is 8 / 8, so the primary rule can only say "supported" (a drop of at least 4 of 8) or "inconclusive". An unchanged 8 / 8 would be inconclusive under the rule, even though it would argue against a strong note-1 effect.
- **Recall.** The rule misses some wordings, such as the Meta r06 form. An E12 harness that states the principle only in a missed wording counts as absent, which biases the outcome toward "supported".
- **Cross-run and cross-stage secondary comparisons.** No test150 evaluation exists for any draft-stage harness built from the full packet. The secondary contrasts therefore compare E12 drafts with E10 revised or Meta harnesses, and with E11 units, across runs. The E11 estimate of the overdeny run shift is +2.0 pp.

## 5. Decisions for the user at G6

1. **Approve E12 as frozen, or amend it before any call.** If amended, every change gets a new freeze.
2. **Gate between construction and evaluation.** The default is no gate, because the evaluation is fully pre-specified. Alternatively, stop after construction and the primary analysis (8 calls), before the 1,200 evaluation calls.
3. **Optional additions** (each would be preregistered and frozen before any call):
   - **(a) A no-large-drop reading for the ceiling case.** For example, "the interval excludes a drop of 0.5 or more"; the threshold is the user's choice.
   - **(b) A broader descriptive principle variant,** to bound the recall bias. For example, let pattern #2's window cross a semicolon, which would catch the Meta r06 form. It would be reported next to the frozen rule, with no verdict.
   - **(c) Same-run full-packet controls on test150,** for the secondary outcome.
     - Option one: Direct r01-r03, the same stage and instruction with the full packet, for 450 generations. The ledger would then plan 5,780 + 8 + 1,200 + 450 = 7,438, which leaves little room under 7,500 for retries; the cap might need to be 8,000.
     - Option two: a Manual re-run, for 150 generations.
4. **M2 findings before any push** (see `artifacts/maintenance/M2-20261128-heldout-sanitization/report.md`):
   - the E10 score files and `data/manifest_test_v2.json` name held-out checks;
   - the E10P report quotes requirement clauses;
   - `g4_report.md` has paraphrase-derived plan wording;
   - one subset-test fixture overlaps a test scenario by template;
   - whether to prune the local reflog of the pre-rewrite commit.
5. **Commit.** E11P, the E11 report correction, the E12 preparation, and the protocol and doc updates are not committed. Commit them as a checkpoint, with no push?
