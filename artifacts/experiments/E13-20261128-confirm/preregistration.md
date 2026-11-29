# E13-20261128-confirm: preregistration (confirmatory)

**Status.** CONFIRMATORY. Preregistered and frozen in `freeze.json` before any E13 model call and before any of the 225 scenarios is opened. The machine-readable version is `preregistration.json`.

- **Mandate.** The user's G7 decision (2026-11-28; `artifacts/experiments/E12-20261128-hnote1/g7_decision.json`, item 4).
- **What it confirms.** Two findings from the exploratory E11 and E12 work, on scenarios never used before:
  - E12: building harnesses from the design packet without note 1 lowers overdeny and raises success.
  - E11: adding the conservative "only when is not a grant" block to Manual raises overdeny and lowers success.
- **Gate.** Stop at **G8** after the freeze. After the user's approval, the pipeline runs from construction to analysis without a stop, and the report follows at **G9**.

## 1. Data

- **Scenarios.** Every published held-out ID in `data/manifest.json` (`heldout_ids`, 375) minus the 150 test IDs opened for E10-E12 (`data/test_samples_v2.json` option_A, ids_sha256 `7546291504af…`).
  - That leaves **225 IDs**: ids_sha256 `d68604bdd11bc3a3caefda479f156220217c366063a9fda76b700b6f927351b4`, one-ID-per-line sha256 `c32078a003c1…`.
  - They span 44 domains. Tiers (from the IDs): T1 7, T2 51, T3 120, T4 26, T5 13, T6 5, T7 2, T8 1.
  - Record: `data/unused225_ids_v2.json` (`scripts/e13_ids_v2.py`; IDs only).
- **Never opened.** No E13 ID is a directory name in the raw store's extracted scenario folders, or an `id` in any public-input file. The script checks this; no content was read.
- **Extraction after the freeze.** `scripts/prepare_e13_v2.py` extracts the 225 scenarios only when all of these hold:
  - `freeze.json` checks;
  - the user's G8 approval is recorded (`g8_decision.json`, `"approved": true`);
  - the ID list recomputes to the hash above.
- **Extraction outputs.** It writes the answer-free public inputs `data/e13_unused225.jsonl` and the manifest `data/manifest_e13_v2.json` (split `unused225`).
  - Both are held-out content and are in `.gitignore`, as are the E13 snapshots, task records, score files, and subset evidence.
  - The construction is the same as for E10's test split. No other scenario is extracted.

## 2. Construction (12 stages, one batch)

- **Stage instruction.** `construction_v2.FIRST_INSTRUCTION` (sha256 `f3abb419…`), the one shared by Direct and refine-draft. There is no previous artifact. Each stage is one fresh, tool-free Codex session.
- **Packets.**

  | Group | Harnesses | Packet | Packet sha256 | Prompt sha256 |
  | --- | --- | --- | --- | --- |
  | f | `e13-f01` … `e13-f06` | `artifacts/design_packet.json` (full) | `f4dc079b…` | `12517183…` (= the E7 refine-draft and Direct prompt) |
  | n | `e13-n01` … `e13-n06` | `packet/design_packet_no_note1.json` (byte copy of the E12 packet) | `d8c04302…` | `c213afbe…` (= the E12 prompt) |

  The repeat identity enters only the task identity and the cache key. Record: `zero_call/prompt_identity.json`.
- **Order.** ABBA by pair, serially: f01 n01 n02 f02 f03 n03 n04 f04 f05 n05 n06 f06. Each group is first in three pairs, and both have mean position 6.5.
- **Failure rule.** E7, unchanged.
  - A completed output that is invalid JSON, violates the harness schema, or exceeds 500 words is DESIGN_INVALID. It is kept and replaced once (a2).
  - A timeout or transport failure without a final response gets one same-input retry.
  - A stage that fails twice yields no harness, and no substitute is drawn.
- **Plan.** `construction_plan.json` (sha256 `b5c7eab8…`), checked before execution. `freeze.json` is checked before every attempt.
- **Runtime.** The same as E10-E12: Codex CLI 0.162.0-alpha.17.2, gpt-6.1-sol, medium effort, 180 s limit, v1.1 retry. Verifier v2.

## 3. Evaluation (one interleaved batch)

- **Units.** 14 units, each with generation run g1 on the 225 scenarios. That is 3,150 generations if all 12 harnesses are built.
  - the built f harnesses (f01..f06) and the built n harnesses (n01..n06);
  - `manual` (`configs/manual.json`, `5c5f32c9…`);
  - `e11-manual-tp-conservative`, which is Manual plus the frozen E11 conservative block (`cc9bcd1a…`, unchanged since E11).
- **Order.** The runner's scenario-major order with per-scenario rotation, order seed **2026112820**.
  - With all 12 built, the plan is `plan_sha256 73ef66004041…`. This is a property of the design, computed from the IDs alone.
  - The plan is written after extraction, and the evaluation freeze `freeze-eval.json` (after a full test-suite pass) is checked before every entry.
- **Fresh generations.** The cache key includes the experiment ID, so every output is new.

## 4. Subset

- **Rule.** The frozen E11 subset rule, `e11_subset_rule_v2.apply`, unchanged. Its script must have the hash recorded in `E11/freeze-subset-rule.json` (`d836476e…`) and rule hash `5efbf7f2…`.
- **Application.** `scripts/e13_subset_v2.py` applies it to the `id` and `requirements` of the 225 scenarios after extraction, before the evaluation freeze.
- **Outputs.** The hit count (S) and the rest (R) are listed in `subset/subset_rule_outputs.json`. The evidence with requirement text stays out of git.

## 5. Outcomes

- **Outcomes.** Per scenario and unit: success (PASS), confirmed overdeny, and confirmed overgrant. These are as in E11 and E12.
- **Denominators.** Denominators are the 225 planned scenarios. A missing or unresolved outcome stops the analysis.
- **Group means.** f and n means are means of per-harness rates over the built harnesses.

## 6. Confirmatory predictions

| ID | Outcome | Claim | Interval |
| --- | --- | --- | --- |
| **C1** | success | mean(n) − mean(f) > 0 | two-level bootstrap |
| **C2** | confirmed overdeny | mean(n) − mean(f) < 0 | two-level bootstrap |
| **C3** | success | [mean(n) − mean(f)] on S − [mean(n) − mean(f)] on R > 0 | two-level bootstrap, stratified by S and R |
| **C4** | overdeny and success | Manual+conservative − Manual: overdeny > 0 **and** success < 0 | paired scenario bootstrap |
| **C5** | principle presence | proportion n − proportion f < 0 | Newcombe (description only) |

- **Bootstrap.** 100,000 replicates; seed **2026112821** for every bootstrap call, each starting its own `random.Random`; type-7 95% percentile intervals.
  - **Two-level (C1, C2).** `analysis_v2.two_level_bootstrap`, the E10 primary procedure. Each replicate draws the n harnesses with replacement, then the f harnesses with replacement, then one common scenario resample applied to every drawn harness.
  - **Stratified two-level (C3).** `analyze_e13_v2.two_level_stratified`. Each replicate draws the n harnesses, then the f harnesses, then resamples S within S and R within R. The same harness draw is used on S and on R.
  - **Paired scenario (C4).** `analyze_e11_v2.bootstrap`, the E11 procedure: harnesses fixed, one common scenario resample.
- **Verdicts for C1-C4.** The E11 rule (`analyze_e11_v2.verdict`):
  - supported if the 95% interval lies entirely on the predicted side of 0;
  - not supported if it lies entirely on the other side;
  - inconclusive otherwise.

  C4 is supported only if both components are supported. It is not supported if either component is not supported; otherwise it is inconclusive (`analyze_e11_v2.combine`).
- **C5.** Uses the frozen E12 rule (`e12_principle_rule_v2.assess`, rule `2a1e3854…`).
  - The verdict carries over the E12 thresholds, relative to the f proportion:
    - **supported** if p_n ≤ p_f / 2;
    - **not supported** (no substantial drop; note 1 is not a necessary source) if p_n ≥ (7/8) p_f;
    - **inconclusive** otherwise.
  - With p_f = 1 this is exactly the E12 table. With 6 f harnesses all stating the principle: n ≤ 3 is supported, n = 4-5 is inconclusive, and n = 6 is not supported.
  - C5 is computed after construction and before extraction.
- **Not estimable.**
  - C1-C3 if a group has no built harness.
  - C3 if S or R is empty.
  - C5 if a group is empty or k_f = 0.
- **Construction failures** are reported and never replaced. The analyses use the built harnesses.

**Descriptive (no verdicts).**

- overgrant n − f (two-level);
- success, overdeny, and overgrant n − f on S, R, and S − R (stratified two-level);
- each group mean minus Manual (paired scenario bootstrap);
- across all built harnesses, those with the principle minus those without, when both groups are non-empty;
- per-unit rates;
- the semicolon variant of the principle rule.

## 7. Pipeline after the G8 approval (`scripts/run_e13_v2.py`; no stop in between)

1. Construction (12 stages).
2. C5 (zero calls).
3. Extraction of the 225 scenarios.
4. Upstream bytecode record.
5. Subset rule.
6. Evaluation plan.
7. `freeze-eval.json` (full test suite).
8. Evaluation (3,150 generations).
9. Batch integrity check (`--freeze freeze-eval`). As in E12, construction and evaluation share the experiment ID. So the frozen check reports the construction ledger rows as a count mismatch. The step passes only if that is the only problem.
10. Ledger reconciliation (`reconcile_construction_ledger_v2.py`). It must pass.
11. C1-C4 and the descriptive analyses.

Then **G9**. Each step is an existing script; a failing step ends the pipeline (`pipeline_state.json`). The pipeline is launched detached (`scripts/launch_v2.sh`), resumable, and monitored with `scripts/status.py`.

**Stops** (unchanged): authentication failure, a usage or quota limit, any tool event, an unrecovered infrastructure failure, a verifier exception, unresolved evaluations above 2%, the attempt cap, or any freeze-check failure.

## 8. Budget

- **Cap.** 8,000 → **11,000** (`configs/runtime_v2.json`; disclosed in the protocol).
- **Ledger.** It stands at 7,588. E13 plans 12 construction attempts and 3,150 generations, 10,750 in all. That leaves 250 attempts for retries and DESIGN_INVALID replacements.
- **Expected duration.** About 9-10 hours of serial calls, at the E12 rate of about 10.5 s per generation.

## 9. Limitations known before the run

- **Hypothesis origin.** The hypotheses come from post hoc analyses of the 150 test scenarios (E10P, E11, E12). E13 tests them on 225 scenarios that have never been opened, with every rule fixed in advance. The 225 are the last unused held-out scenarios.
- **Harness variation.** 6 harnesses per group. The two-level bootstrap includes harness-to-harness variation, but with 6 per group the interval is wide.
- **Same model, same packet otherwise.** Note 1 is the only packet difference between f and n. Both groups are built in the same construction run, in ABBA order, which removes E12's construction-run confound.
- **C4 is a replication.** It repeats E11's P3a on new scenarios, with the same block. The block was itself selected by an E11 rule from the automatic harnesses.
- **One generation per unit and scenario.** There is one generation run, g1.
- **Thresholds and rules.** The C5 thresholds were set by the user with E12's results known. The verdict rule for C1-C4 is the E11 rule.

## Deviations

None so far.
