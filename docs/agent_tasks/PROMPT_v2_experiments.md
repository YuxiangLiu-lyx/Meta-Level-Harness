# Task: protocol v2 experiments for the final report

You are continuing an existing research repository as its research engineer. First read `CLAUDE.md`, `AGENTS.md`, `README.md`, `docs/STATE.md`, `docs/RESEARCH_PROTOCOL.md`, `docs/EXPERIMENT_LOG.md`, `artifacts/posthoc/P1-20261111-midreport/report.md`, and `reports/midterm/main.tex`. Then inspect `src/harness_lab/`, `scripts/build_harnesses.py`, `scripts/run_policies.py`, `scripts/prepare_data.py`, and `tests/`. If anything below conflicts with what the repository actually contains, stop and ask me before acting.

Talk to me in Chinese. Write everything in the repository in English.

## Context

- Study: four ways to construct a reusable static harness for translating natural-language access requirements plus a Cedar schema into a Cedar policy. Manual (fixed baseline), Direct (1 stage), Meta (guidance, then harness), Refine (draft, then direct revision). Primary comparison: Meta vs Refine. Subject model: `gpt-6.1-sol`, medium effort, via the official Codex CLI subprocess and the existing ChatGPT subscription.
- Midterm result (protocol v1/v1.1, one harness per method, validation20): Manual 12/20, Direct 10/20, Meta 9/20, Refine 11/20; Meta minus Refine -10 pp, paired bootstrap 95% [-30, +10].
- Instructor feedback on the proposal: (1) iterating with GPT-6 may cost money, so iterate cheaply and evaluate once on a final system; (2) keep a validation set for tuning before freezing a test evaluation; (3) 20/40 examples are too few to separate methods unless run-to-run variance is very small.
- Our response: measured API-equivalent cost is about $0.016 per call, and the subscription adds no marginal cost; the binding limit is harness-level (construction) variance, so we build more harnesses per method, enlarge validation to 100, measure generation noise, and evaluate on the published held-out split only after a freeze.
- Deadlines: poster PDF Dec 4, poster session Dec 10, final report Dec 17 (no late submission).

## Already done (step 0, 2026-11-26)

- Baseline commit `be9c225` ("Add midterm R2 baseline before protocol v2"), not pushed.
- Raw store migration verified in `artifacts/maintenance/M0-20261126-raw-store-migration/` (2870 hash matches, 61 known P1 gaps, 0 missing, 0 other mismatches); `configs/runtime_v2.json` created with only `protocol` and `raw_root` changed; `export_review_bundle.py` path handling fixed; 24/24 tests pass. These step-0 changes are not yet committed; commit them first as "Record raw store migration (M0)" before starting item 1 below. Do not push.
- Open items folded into Phase 0 below: `data/manifest.json` and `configs/verifier.json` still contain the old path; evaluation writes `__pycache__` into raw scenario directories; system `python3` is 3.9.6 while the original environment is 3.13.

## Budget

Protocol v2 cap: 4,500 actual subject-model attempts in total (all phases, all retries, all smoke tests). Planned: Phase 1 about 1,270; Phase 2 about 2,700-3,000. Update the cap in `AGENTS.md` and the v2 protocol. Record per-attempt tokens and elapsed time exactly as v1.1 does.

## Phase 0 - infrastructure and preregistration (zero model calls)

Create experiment `E6-<date>-v2-infra`. Implement, test, and document:

1. **Provenance note and environment pin.** Record in docs that the development agent changed from Codex to Claude Code on 2026-11-26 while the experimental runtime (binary, model, effort, flags, timeout) is unchanged. Print and record `codex --version` from the configured binary and `codex login status`; do not change them. Pin `/opt/homebrew/bin/python3.13` as the v2 interpreter for every script and test, and record its version in the v2 freeze.
1b. **v2 verifier configuration.** Create `configs/verifier_v2.json` (and, if needed, a v2 data-location record) pointing to the migrated raw store, leaving `configs/verifier.json` and `data/manifest.json` untouched. This defines a new verifier version for v2; v1 scores are never re-labelled with it. Before Phase 1, re-run the E1 verifier sanity controls (5 references, 10 mutants, 3 syntax/schema controls; no model calls) under the v2 verifier into a new experiment directory and confirm 18/18.
1c. **No bytecode in evidence.** Run all evaluation with `PYTHONDONTWRITEBYTECODE=1` (and `-B` where Python is invoked directly) so nothing is written into raw scenario directories. Add a test that evaluation leaves scenario directories byte-identical. Do not delete the 40 existing `.pyc` files; list them in the M0 record as pre-existing artefacts.
2. **Verifier log isolation.** Fix the root cause of the 61 overwritten solver logs: every evaluation writes into an immutable per-attempt directory keyed by experiment ID, task identity, and attempt ID; refuse to overwrite. Add a test showing that two identical policies from different tasks keep separate logs. Do not touch old experiment directories.
3. **Timeout clock.** Record elapsed time with `time.monotonic()` (keep wall-clock start/end timestamps as separate fields). Ensure the whole process group is killed at the limit. Add a test with a fake binary that sleeps past the limit.
4. **Construction repeats.** Write `scripts/build_harness_repeats.py` that reuses the E3 construction procedure exactly: same common block, same stage instructions, same design packet bytes, same schemas, fresh sessions, no evaluation between stages. Assert byte-equality of the packet and every instruction string against the E3 frozen snapshot. Repeat identity (`r01`...`r08`) must be part of the task identity and cache key so each repeat is a fresh session; existing E3/E3R harnesses are `r01`. Add a test that two repeat IDs never share a cache entry.
5. **Construction failure rule (preregister).** A completed construction output that is invalid JSON, violates the harness schema, or exceeds 500 words is recorded as `DESIGN_INVALID`, kept, and replaced by one fresh attempt with a new attempt ID; at most one replacement per stage. Timeouts and transport failures follow the v1.1 rule. Report every failure and the replacement rate.
6. **Compression stage (draft only, I approve the wording at G0).** Draft one fixed instruction for a single compression call: the model receives the common block, the design packet, and the selected Meta harness, and returns a harness whose editable words are at most 50% of the input harness's editable words, same schema. Do not freeze it until I approve.
7. **Validation expansion.** Write `scripts/prepare_validation80.py`. Reproduce the original grouping and shuffled group order (seed 20261110) and assert it re-derives the existing design20 and validation20 selections exactly. Then take shuffled groups 41-120 (one scenario per group, deterministic choice with a recorded seed) as `validation80`. `validation100 = validation20 + validation80`. Assert disjointness from design20, validation20, and held-out. Never overwrite existing splits.
8. **Test sample (preregister both options now, using IDs only).** Option B = all 375 held-out IDs. Option A = 150 held-out IDs sampled stratified by domain (domain is the ID prefix), seed 20261126. Save both ID lists and their hashes. Do not extract or open any held-out content.
9. **Runner.** Extend `run_policies.py` (or add `run_policies_v2.py`) to accept a list of harness IDs, run in a preregistered scenario-major order (for each scenario in a fixed random permutation, run every harness in a rotated order), resume from cache, stop on quota/auth failure, write `progress.jsonl`, and provide `scripts/status.py` that prints completed/planned counts, failures, and tokens. Runs are launched detached with `nohup caffeinate -i`.
10. **Variance analysis (preregister).** Write `scripts/analyze_v2.py` with tests on simulated data:
    - Per-harness success on validation100. For Meta and Refine separately, `S2_m` = sample variance of the per-harness success rates of r01-r04.
    - Generation noise: for r01 of Meta and Refine, which are run twice on validation100, `V_gen` = mean over the two harnesses of `(rate_run1 - rate_run2)^2 / 2`.
    - `sigma_h = sqrt(max(0, mean(S2_Meta, S2_Refine) - V_gen))` in percentage points, with a scenario-bootstrap interval reported for description only.
    - **Decision rule:** if the point estimate `sigma_h >= 4 pp`, use test Option A (r01-r08 for Meta and Refine, plus Manual and the compressed harness, on the 150-ID sample); otherwise Option B (r01-r03 for Meta and Refine, plus Manual and the compressed harness, on all 375).
    - Primary test analysis: Meta minus Refine success difference with a two-level bootstrap (resample harnesses within method, then scenarios, applied consistently across harnesses), 100,000 replicates, fixed seed. Secondary: per-harness rates, syntax/type/semantic failure gates, overgrant/overdeny, success by tier (from the ID), design and execution tokens, compression retention.
11. **Protocol v2 document and freeze.** Add a v2 section to `docs/RESEARCH_PROTOCOL.md` containing items 2-10, the cap, the gate list, and the stop conditions. Create `freeze.json` and `snapshot.zip` for v2.

All existing tests plus the new ones must pass.

**Gate G0 - stop and wait.** Report to me in Chinese: what changed, test results, the compression instruction draft, the validation80 and test-sample hashes, and the v2 protocol diff. No model calls before my approval.

## Phase 1 - construction and validation (after G0 approval)

Run in this order, each as its own experiment ID with its own freeze, all detached and serial:

1. **Smoke (3 calls):** confirm the runtime still works and the binary/version/login are unchanged.
2. **E7 construction:** Meta r02-r08, Refine r02-r08, Direct r02-r03, using `build_harness_repeats.py`. About 30 calls. Save every harness; do not read them for quality judgments.
3. **E8 validation100:** fresh runs of Manual, Meta r01-r04, Refine r01-r04 on all 100 validation scenarios (900 calls); a second independent generation run of Meta r01 and Refine r01 on validation100 with a new repeat-generation ID (200 calls); Direct r02-r03 on validation20 (40 calls). E4 outputs remain historical and are not pooled.
   - **Gate G1 (quota calibration):** after the first 100 E8 calls, pause the batch and tell me the counts; I will check the Codex usage meter and tell you whether to continue, slow down, or shrink per the fallback order (drop the Refine generation repeat, then shrink Option A to 120 IDs, then drop the compressed harness from the test).
4. **E9 compression:** select the Meta harness among r01-r04 with the highest validation100 success (ties: fewer schema/type failures, then lower repeat number); one compression call with the approved instruction; evaluate the compressed harness on validation100 (100 calls).
5. Run `analyze_v2.py`, compute `sigma_h`, apply the decision rule, and list the exact frozen test harness set and test ID list.

**Gate G2 - stop and wait.** Report in Chinese: per-harness validation table, `sigma_h` with its components, the decision, construction failure counts, total calls and tokens. Freeze the test configuration only after my approval. Then, and only then, extract the chosen held-out scenarios.

## Phase 2 - test evaluation (after G2 approval)

- `E10` test run with the frozen harness set on the frozen test IDs, scenario-major order, detached, resumable.
- On Dec 3, without stopping the run, export an interim analysis of all completed scenarios (every harness complete for each included scenario), labelled preliminary, for the poster.
- When complete, run the full v2 analysis and write `artifacts/experiments/E10-.../report.md` with the standard sections (Research Question, Hypothesis, Setup and Controlled Variables, Execution Status, Results, Error Analysis, Interpretation, Limitations, Next Action, Reproduction). Update README, STATE, EXPERIMENT_LOG.

**Gate G3 - stop and report.** Summarize in Chinese the main result, its interval, the variance decomposition, and anything unexpected. Do not start writing the final paper until I ask.

## Stop conditions at any time

Authentication failure, usage/quota limit, any tool event in a subject session, verifier crash rate above 2% of a batch, any freeze-check failure, or any need to change a frozen instruction: stop model calls, record the state, and ask me.
