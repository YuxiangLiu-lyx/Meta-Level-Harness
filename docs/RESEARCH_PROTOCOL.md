# Research protocol

## Reader's guide

This guide was added on 2026-12-01 (M4). It is not part of any frozen protocol text.

This file is the study protocol, written as the study went. Each section was added before the work it governs. It is kept unchanged as a record, including its amendments and later corrections. Read it in order:

- **First round (v1/v1.1, E0–E5).** From "Question and hypothesis" through "P1 post-hoc analysis".
- **Protocol v2 (from 2026-11-26).** "Protocol v2" and its subsections. They cover data, test samples, construction repeats, compression, evaluation, the runner, the preregistered analysis, gates, and stop conditions. After them come the gate decisions G0–G3, in date order.
- **Follow-up experiments.** E11 (mechanism), E12 (design-packet note 1), E13 (confirmatory), the verification-plan executability rule added after E13, and the E14 supplement with its rerun E14R and the 429 rate-limit amendment.

Terms used throughout:

- **Gate (G0–G11).** A point where the user approved the next step before any model call.
- **Freeze.** A JSON list of file hashes, plus a snapshot zip, taken before a run.
- **S and R.** S is the set of scenarios selected by the frozen E11 subset rule; R is the rest.
- **Overgrant and overdeny.** Semantic failures with a confirmed counterexample in that direction.

Results are in [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md) and the reports it links. The current status is in [STATE.md](STATE.md).

The retired development instructions and v2 task brief are available at their original paths inside the experiment snapshots. M6 (2026-12-15) removed the working copies; the protocol text below is unchanged.

---

Protocol: `v1` (generation/evaluation implementation frozen for E2). User-facing date: 2026-11-10, America/New_York.

## Question and hypothesis

Does generating harness-design guidance before a harness improve scenario-level Cedar correctness relative to directly revising a harness under the same fixed Codex runtime? The directional exploratory hypothesis is Meta > Refine. One harness per automatic method and 20 validation scenarios cannot establish general superiority or statistical significance.

## Methods

- Manual: fixed baseline instructions/checklist prepared in the AI-assisted research setup; zero experimental model design stages. Independent human-only authorship is not established (P1 provenance clarification).
- Direct: one stage produces one harness.
- Meta: one stage produces guidance, then a fresh session produces a harness from that guidance.
- Refine: one stage produces a harness, then a fresh session revises it.

There are five logical automatic design stages. All receive the identical frozen packet containing selected development inputs and Manual development error summaries, without reference policies or verification plans. No evaluation or new feedback occurs between stages.

## Data and isolation

Inspect Aizhouym/raise and record its commit and release structure. Preserve upstream held-out data without evaluation. Select design20 and validation20 from non-held-out data by deterministic template/near-duplicate grouping; record IDs, seed, hashes, and reconstruction limitations. Reference policies and verification plans are accessible only to preparation and evaluation code.

Each generation input contains only complete requirements, complete schema, final harness, and fixed public instructions. Each input occurs once. Fresh independent working directories and sessions must exclude research instructions, memory, skills, MCP, search, answers, and feedback. Read-only mode alone is insufficient. Check actual event logs; retain violations and exclude contaminated results from any claimed tool-free main comparison. Unremovable runtime instructions are a fixed background.

## Runtime and budget

Use one officially supported subprocess backend with existing subscription authentication. Requested/effective model, runtime version, effort, exposed parameters, tools, date, and usage must be recorded. Unexposed temperature, seed, token limits, reasoning tokens, or internal request counts are null, not zero. Execute serially. Plan: 20 Manual development generations + 80 validation generations + 5 design tasks; total at most 120 logical model tasks including smoke tests and diagnostics. No retries for incorrect answers. Initially zero wrapper network retries; runtime retries must be logged. Stop on authentication or subscription limits.

Harness JSON allows static instruction blocks, an input order containing requirements/schema exactly once, and an optional checklist. Editable instruction text and Meta guidance are each at most 500 whitespace-delimited words. No executable code, retrieval, extra calls, or repair loops. Meta and Refine have equal per-stage settings and configurable wall-clock budgets; actual usage is reported separately. Parse JSON exactly or unwrap one entire JSON code fence deterministically; no model repair.

## Evaluation

Primary success requires syntax, schema validity, and all nonempty semantic checks. Report syntax/schema rates, confirmed overgrant/overdeny, usage, latency, truncation, violations, and infrastructure failures separately. Verifier crashes, timeouts, and unknown outcomes are unresolved evaluation states, not semantic failures. Reevaluate saved policies after verifier repairs without generation. Check-level rates are diagnostic only.

Report Meta-Refine both_pass, meta_only, refine_only, both_fail, success counts/denominators, and percentage-point difference. Preserve unsuccessful and unresolved cases. Do not inspect final test data or claim broad/general/significant gains.

## Freezes and evidence

Cache keys include task identity, repeat identity, complete input, harness, runtime settings, and protocol. Scoring keys also include verifier and evaluation-material versions. Freeze code and inputs before formal execution; do not edit code used by a running batch. New result-affecting versions invalidate incompatible prior evidence. Experiments use unique directories and deliver English reports with Research Question, Hypothesis, Setup and Controlled Variables, Execution Status, Results, Error Analysis, Interpretation, Limitations, Next Action, and Reproduction.

## Verified implementation details (before validation)

The runtime is the official extension CLI 0.162.0-alpha.17.2. Requested model gpt-6.1-sol and medium reasoning are fixed for construction and policy execution. Per-task wall-clock budget is 180 seconds, with zero wrapper retries. No supported hard output-token cap, temperature, or seed is claimed. CLI features explicitly disable shell/unified execution, apps/plugins, hooks, memories, multi-agent capabilities, browser/computer/image tools, skill search, goals, sleep, and unbounded connection retries; search is disabled and MCP config is empty. Host skill discovery is skipped using an experimentally supported flag. Credentials remain in the user's existing official login store. Each model task runs in a fresh temporary directory with --no-daemon, --ignore-user-config, --ignore-rules, --ephemeral, and project_doc_max_bytes=0. Full prompt/debug and event evidence is retained externally. Residual fixed runtime developer/system instructions are not described as a bare-model prompt.

Use the upstream commit 206962d130d2c69d5e15f8103fa0953345cc7690 and its published split assignments. Do not read the heldout.jsonl content. A preparation-only pass reads split metadata, unions non-held-out scenarios sharing a family or normalized schema+gold signature, shuffles the 139 components using seed 20261110, and chooses one scenario per first 40 groups. First 20 form design20 and next 20 validation20. Only those scenario directories are extracted. This is an experimental grouped subset of a published split, not the paper's original evaluation subset.

Cedar 4.14.1 experimental and CVC5 1.4.2 are pinned with archive/binary hashes. The strict evaluation adapter reuses original plans without changing their semantics; only explicit proofs/counterexamples resolve a query. Empty/unknown checks and solver failures are unresolved. Compliance with published plans may differ from a reasonable reading of underspecified requirements. This limitation was identified in E1, before model validation results.

The E2 pilot uses the first five frozen design scenarios. Its outputs are reused with the same task identities for the 20-scenario baseline. Automatic methods use an identical packet with three fixed representative inputs (the first three design scenarios), the Manual harness, aggregate Manual errors, and at most three concise manually reviewed explanations. The packet contains no reference policies, raw counterexamples, or verification plans. Direct and Refine draft stages use identical construction instructions but independent fresh sessions. All five design stages use the same model, effort, and wall-clock limit. No intermediate candidate is evaluated. E4 rotates the method order by scenario while remaining fully serial.

## v1.1 infrastructure amendment, after E3 and before any validation

The v1 Meta final-harness attempt timed out after 180 seconds with no final response. Initial E3 is reported separately as 4/5 completed, not relabeled successful. The original user request permits uniform bounded network retries; the investigator initially chose zero. v1.1 changes only recovery handling: at most one additional fresh-session attempt for a timeout or recognized transport failure with no final response. No retry for authentication, quota, completed invalid output, syntax/schema/semantic failure, or protocol violation. Each attempt retains its own ID and consumes the 120-task ledger budget. Each attempt keeps the same 180-second wall limit, model, effort, tools, and complete input. Missing usage remains unknown. No claim of equal actual compute is made.

This is a disclosed post-freeze procedural amendment, not preregistered behavior. No validation outcomes were observed before it. Valid v1 development/construction artifacts remain usable as frozen inputs because their contents and generation settings are unchanged; their original protocol provenance is retained. E2 v1 development performance and E4 v1.1 validation performance are separate tables, not pooled. All 80 E4 generation tasks use v1.1, and no completed policy is regenerated. Existing v1 freezes remain archived and must be checked against their own snapshots, not modified working files. The v1.1 retry rule cannot retroactively make the original E3 attempt complete.

## Observed timing limitation and analysis revision

During E4, the first Refine attempt for validation position 18 timed out without a response. The subprocess timeout setting was 180 seconds, but time.time-based elapsed recording was 1165.7377 seconds. The cause is not established by the logs; host suspension, scheduling delay, and clock behavior are possibilities, not findings. Do not claim a strict observed wall-clock cap or interpret wall latency as inference compute. Preserve the actual number and null token usage. Its only retry used exactly the same input and completed successfully.

Analysis a2 fixes a prose-only vacuous-pass bug: a schema failure with zero semantic checks must say that semantic checks were not run. All original a1 reports and the generating script are archived; model outputs, actual score statuses, denominators, and paired results are unchanged. No extra model calls or policy resampling occurred for this correction.

## P1 post-hoc analysis and evidence export (2026-11-11)

P1 uses the completed 80 E4 results and preserves all main scores, policies, frozen snapshots, and a1/a2. All four Meta-Refine disagreements are audited from raw responses and verifier logs. A 95% paired percentile bootstrap resamples 20 scenario pairs, with 100000 repetitions, Python random.Random/randrange, seed 20261111, and linear-interpolated quantiles. This is post-hoc and conditional on the saved harnesses/outputs; it omits construction randomness and does not establish equivalence. All type failures remain in the primary denominator.

The portable review interface distinguishes saved-result recomputation from raw-evidence audit. Only allowlisted original events, final responses, relevant diagnostics, verifier outputs/materials, and source records are exported. Relative paths drive all reads; absolute strings inside preserved payloads are inert provenance. No raw text is translated or rewritten. Missing evidence returns INCOMPLETE/UNKNOWN, not a successful zero-tool audit. The expanded audit reveals 61 historical solver-log hash mismatches from reused verifier directories; available later logs are not substitutes for earlier byte-identical records. This is disclosed as a provenance gap without modifying the old experiments. Future verifier fixes must use a new version and separate runs; no rerun is performed in P1.

## Protocol v2 (preregistered in Phase 0 / E6-20261126-v2-infra; approved at gate G0 on 2026-11-26 with the amendments below)

Protocol v2 is a new, separately versioned protocol for the final report. v1/v1.1 evidence is never relabeled, re-scored, or pooled with v2. The v1/v1.1 modules `backend.py`, `protocol.py`, and `verifier.py` are byte-unchanged. v2 code lives in new modules (`*_v2.py`) and reuses their pure helpers. As a result, the old freezes, the P1 re-export, and the M0 verifier-version check stay reproducible.

### Development agent and environment

- **Development agent.** The development agent (research engineer) changed from Codex to Claude Code on 2026-11-26. The experimental subject runtime is unchanged:
  - the same official CLI binary (0.162.0-alpha.17.2; SHA-256 equal to E0);
  - requested `gpt-6.1-sol` at medium effort;
  - the same flags, disabled features, and 180-second task timeout;
  - the existing ChatGPT login.

  These are recorded in `E6/environment.json`.
- **Interpreter.** `/opt/homebrew/bin/python3.13` (3.13.7) is the v2 interpreter for every script and test (`configs/environment_v2.json`). Every v2 entry point refuses to run under any other interpreter. The system `python3` is 3.9.6.
- **No bytecode.** All runs use `PYTHONDONTWRITEBYTECODE=1`, `-B`, and `PYTHONPATH=src` (`scripts/launch_v2.sh`). Long batches run detached under `nohup caffeinate -i`.

### Budget

The protocol v2 cap is **4,500 actual subject-model attempts in total** (amended to **6,500** for E11 on 2026-11-27; see "E11 exploratory mechanism experiment" below). It covers all phases, smoke tests, infrastructure retries, and DESIGN_INVALID replacements. Attempts are counted from `artifacts/task_ledger_v2.jsonl` (`max_attempts` in `configs/runtime_v2.json`); the v1 ledger (110/120) is separate.

Planned attempts:

| Phase | Item | Attempts |
| --- | --- | ---: |
| Phase 1 | Smoke | 3 |
| Phase 1 | E7 construction | 30 |
| Phase 1 | E8 validation | 1,140 |
| Phase 1 | E9 compression (1 call + 100 evaluations) | 101 |
| Phase 1 | Subtotal | about 1,274 |
| Phase 2 | Option A: 18 harnesses × 150 IDs | 2,700 |
| Phase 2 | Option B: 8 harnesses × 375 IDs | 3,000 |

Per-attempt tokens and elapsed time are recorded as in v1.1. Unknown usage stays null.

### Data (item 7)

- **Grouping.** `scripts/prepare_validation80.py` reproduces the original grouping and shuffled order of 139 groups (seed 20261110). It asserts exact re-derivation of design20 and validation20 IDs, public input bytes, and material hashes.
- **validation80.** Shuffled groups 41-120 contribute one scenario each, drawn by continuing the same `random.Random(20261110)` stream after the original 40 choices.
- **validation100** = validation20 + validation80.
- **Disjointness.** All splits are disjoint from each other and from the 375 held-out IDs. Each family group is used once.
- **Extraction.** The 80 scenarios are extracted to a new raw-store directory, `selected_scenarios_v2/`. The v2 data-location record is `data/manifest_v2.json`, with paths relative to raw_root. `data/manifest.json` and the existing splits are untouched.
- **Known limitation.** The published held-out split excludes shared signatures, not shared families. 264 of 375 held-out IDs share a family with validation100, and 59 share one with design20. This is reported as a property of the published split.

### Test samples (item 8; IDs only)

`data/test_samples_v2.json` defines the samples from the held-out IDs only:

- **Option B:** all 375 held-out IDs.
- **Option A:** 150 IDs, stratified proportionally by domain (the ID prefix) with seed 20261126.
  - Quotas are floor(150 n_d / 375) with exact fractions. The remaining units go to the largest remainders, with ties broken by a seeded shuffle of domain names. IDs are then drawn with `rng.sample` per domain.
- **G1 fallback:** a nested 120-ID stratified subsample of Option A, using the same seed.

No held-out content is extracted or opened before G2.

### Construction repeats (items 4-5)

- **Procedure.** `scripts/build_harness_repeats.py` reuses the E3 procedure byte for byte: the same common block, stage instructions, output schemas, and design packet bytes. Each stage runs in a fresh session with no evaluation between stages. Before any call, `construction_v2.verify_against_e3()` asserts equality with the E3 snapshot and reconstructs all five saved E3 prompts and the E3R prompt.
- **Repeat identity.** The repeat ID (`r01`-`r08`) is part of the task identity, cache key, ledger key, and raw path, never of the prompt. The existing E3/E3R harnesses are `r01`.
- **E7 scope.** Meta r02-r08, Refine r02-r08, and Direct r02-r03: 30 logical stages, ordered repeat-major with method order rotated by repeat.
- **Failure rule.** A completed output that is invalid JSON, violates the harness schema, or exceeds the word limit is `DESIGN_INVALID`. It is kept and replaced once by a fresh attempt `a2`.
  - At most one replacement is allowed per stage.
  - Timeouts and transport failures without a final response get the v1.1 single same-input retry per attempt.
  - If a stage fails twice, that repeat yields no harness, its dependent stage is not run, and no substitute repeat is drawn.
  - Every failure and the replacement rate are reported.

### Compression (item 6; wording approved verbatim at G0)

- **Call.** A single compression call (E9, `scripts/compress_harness_v2.py`). The model receives the common block, the design packet, and the selected Meta harness (`allowed_previous_artifact`). It must return a harness with at most floor(0.5 × input editable words) words, in the same schema.
- **Instruction.** `construction_v2.COMPRESSION_INSTRUCTION`, approved verbatim at G0 (sha256 `5cb87500…`). The reviewed text is in `E6/compression_instruction_DRAFT.md`.
- **Source selection (amended at G0).** The source is selected only among Meta r01-r03: the one with the highest validation100 success (E8, generation run g1). Ties go to fewer schema/type failures, then the lower repeat number. The source is therefore in both test options.
- **Evaluation.** The compressed harness is evaluated on validation100 (E9V, 100 calls) and in the test set. Retention (success difference and word ratio relative to the source) is reported on both.

### Evaluation evidence (items 1b, 1c, 2)

- **v2 verifier.** `configs/verifier_v2.json` points to the migrated Cedar/CVC5 binaries, with their hashes recorded. It uses the same commands, timeouts, and outcome rules as v1, which defines a new verifier version. The E1 controls were re-run under it as E6S, with 18/18 matching E1.
- **Log isolation.** Every evaluation writes to `raw_root/verifier_v2/<experiment>/<task>/<attempt>/`. Identity is in the score cache key, and an existing directory is never overwritten. This fixes the root cause of the 61 overwritten P1 logs.
- **No writes into scenario directories.** Verification plans are compiled from source, with no bytecode read or written. Scenario directories are hash-checked unchanged after every evaluation. The 40 pre-existing `.pyc` files are listed in M0 and kept.

### Runtime and timing (item 3)

- **Clock.** `elapsed_seconds` uses `time.monotonic()`. Wall-clock start/end and their difference are separate fields.
- **Process cleanup.** The whole process group gets SIGTERM at the limit, then SIGKILL after 5 seconds. Stragglers are killed after a normal exit.
- **Caveat.** On macOS the monotonic clock does not advance during host sleep, so the limit is measured in awake time. Wall time minus monotonic time is recorded as an observation only.

### Runner (item 9)

- **Order.** `scripts/run_policies_v2.py` executes a preregistered `plan.json` in scenario-major order. Scenarios follow a fixed random permutation (`random.Random(order_seed).shuffle` of the sorted IDs). Each scenario's harness units are rotated left by its position.
- **Order seeds.** E8 2026112608, E9 2026112609, E10 2026112610. The unit lists are in `E6/preregistered_specs/`.
- **Resume.** Runs resume from the identity-checked cache.
- **Progress and status.** Progress goes to `progress.jsonl` and `run_state.json`; `scripts/status.py` prints counts, failures, tokens, and ledger use.
- **G1 pause.** `--max-new-attempts 100` implements the G1 pause.

### Analysis (item 10; `scripts/analyze_v2.py`)

- **Per-harness success.** Per-harness success is computed on validation100 with all planned scenarios in the denominator. Missing or unresolved outcomes block the analysis instead of being dropped.
- **Harness variance.** S2_m is the sample variance (n - 1) of the r01-r04 success rates from generation run g1, for m = Meta and Refine.
- **Generation noise.** V_gen is the mean over the Meta r01 and Refine r01 harnesses of (rate_g1 - rate_g2)^2 / 2.
- **Harness-level SD.** sigma_h = 100 × sqrt(max(0, mean(S2_Meta, S2_Refine) - V_gen)) pp. A scenario-bootstrap interval is reported for description only: 10,000 replicates, seed 20261126, with one common scenario resample across all units.
- **Decision rule.** If the sigma_h point estimate is ≥ 4 pp, use Option A: Meta and Refine r01-r08, plus Manual and the compressed harness, on the 150 IDs. Otherwise use Option B: Meta and Refine r01-r03, plus Manual and the compressed harness, on all 375 IDs.
- **Primary test analysis.** The Meta minus Refine difference of mean per-harness success, with a two-level percentile bootstrap. Each replicate resamples harnesses within each method, then one common scenario resample is applied to all harnesses. The bootstrap uses 100,000 replicates, seed 20261126, and type-7 quantiles.
- **Secondary analyses.**
  - Per-harness rates.
  - Syntax, type, and semantic failure gates.
  - Confirmed overgrant and overdeny.
  - Success by tier (from the ID).
  - Design and execution tokens.
  - Compression retention on validation100 and on the test set: the success difference and word ratio relative to the source harness.
  - Construction failure rate per method (DESIGN_INVALID attempts, failed stages, and repeats without a harness), reported as a method result (G0).
  - Results by family exposure (preregistered at G0, zero calls). Each test scenario's family is classed as in design20, in validation100, or unseen; design20 and validation100 families are disjoint. The report states that the upstream published split isolates held-out scenarios only by normalized structural signature, not by family.

### Gates

| Gate | When | What happens |
| --- | --- | --- |
| G0 | End of Phase 0 | No model calls before user approval |
| G1 | After the first 100 E8 calls | Pause; the user checks the usage meter and decides to continue, slow down, or apply the fallback order |
| G2 | After the validation analysis | The test configuration is frozen only after approval; only then are the chosen held-out scenarios extracted |
| G3 | After the test analysis | Report and stop |

### Stop conditions (any time)

Stop model calls, record the state, and ask the user on any of the following:

- authentication failure or usage/quota limit;
- any tool event in a subject session;
- an infrastructure failure surviving its single retry;
- an incomplete earlier attempt;
- a verifier exception, or unresolved evaluations above 2% of the batch's planned evaluations;
- the attempt cap;
- any freeze-check failure;
- any need to change a frozen instruction;
- a failed verification-plan executability scan (rule adopted after E13; see below).

### G0 decisions (2026-11-26)

The user approved Phase 0 at gate G0. The decisions are recorded in `E6/g0_decisions.json`:

1. The compression instruction is frozen verbatim.
2. The compression source is restricted to Meta r01-r03. Retention is reported on validation100 and on the test set. No calls are added.
3. A zero-call secondary analysis by family exposure is added.
4. Three preregistration choices are confirmed:
   - validation80 continues the original RNG stream;
   - two invalid attempts mean the repeat has no harness and no substitute, and the construction failure rate is reported as a method result;
   - batches stop when unresolved evaluations exceed 2% of planned, and immediately on a verifier exception.

The E9/E10 specs are superseded by `E9-g0.json` and `E10-g0.json`. Evaluation of the compressed harness is the separate experiment E9V (order seed 2026112609). The pre-G0 freeze (`E6/freeze.json`) is retained unchanged. The amended state is frozen as `E6/freeze-g0.json`, and Phase 1 experiments have their own freezes.

### G1 decision (2026-11-26)

The user chose not to calibrate against the usage meter and to continue as planned (`E8/g1_decision.json`). No fallback was applied.

### Freeze process rule (adopted at G2, 2026-11-26)

Before every freeze, the full test suite runs with the pinned interpreter. `scripts/freeze_v2.py` enforces this: it runs `python -m unittest discover -s tests` and refuses to freeze on any failure or error. The output is saved as `<freeze name>-tests.log` next to the freeze, and the freeze metadata records the result, the test count, and the output hash.

The rule was adopted after E7S. E7S reused the E0 smoke task IDs, which broke the v1 P1 exporter's task-ID-only index, and no full test run before the E8 or E9 freezes caught it. The exporter now indexes only the attempts recorded in the P1 ledger (task ID plus cache key). See maintenance record M1.

Because that fix and the Phase 2 additions changed frozen files, the earlier v2 freezes (E6 `freeze-g0`, E7S, E7, E8, E9, E9V) no longer check against the working tree. They are verified against their own snapshot zips with `scripts/check_freeze_snapshot.py`.

### G2 decision and Phase 2 procedure (2026-11-26)

- **Approval.** The user approved Option A at G2 (`E10/g2_decision.json`): 18 units (Manual, Meta r01-r08, Refine r01-r08, meta-compressed; generation run g1) on the 150 `option_A` IDs (ids_sha256 `7546291504af…`), 2,700 generations, order seed 2026112610. These equal `E8A/test_configuration_proposed.json`.
- **Two freezes.** The approved configuration is frozen first, as `E10/freeze-config.json`. Only then does `scripts/prepare_test_v2.py` extract the 150 chosen held-out scenario directories, into the new raw-store directory `selected_scenarios_test_v2/`.
  - The script checks the configuration freeze, the G2 approval, the ID hash, the units, the harness hashes, and the upstream archive and split hashes.
  - It refuses to select any other held-out scenario.
  - It writes the answer-free public inputs to `data/test_option_A.jsonl` and the material hashes to a separate manifest, `data/manifest_test_v2.json`.

  The run freeze, `E10/freeze.json`, follows the plan.
- **Runner data sources.** The E10 spec names its data manifest and public-input file. `run_policies_v2.py` records their hashes in the plan and refuses to run if they changed. E8/E9V behaviour is unchanged.
- **Interim export.** A preliminary export is due on 2026-12-03 if E10 is still running. It uses `analyze_v2.py interim`: read-only, it never stops the run. It includes only scenarios where every planned unit has a resolved score, and it is labelled PRELIMINARY. If E10 has completed, the final analysis supersedes it.
- **Decision robustness note (post hoc; not part of the preregistered analysis).** The preregistered descriptive sigma_h interval [1.95, 7.42] pp spans the 4 pp threshold, and the rule uses the point estimate. A post-hoc approximate variance comparison of the two designs uses validation100 components; see `E8A/supplementary_design_precision/`. It indicates that Option A has about the same precision as Option B when sigma_h ≈ 0 and better precision for sigma_h > 0. So, under that approximation, the A/B choice is not sensitive to where sigma_h lies within its interval.
- **Supplementary zero-call analyses during E10** (written to `E8/supplementary/`; existing results unchanged):
  - (a) a drift check of Manual, Meta r01, and Refine r01 on validation20 against E4, plus validation20 and validation80 subset rates;
  - (b) an exploratory, non-preregistered description of harness content versus error types for the 16 automatic harnesses.

### G3 decision (2026-11-27)

The user's decisions are recorded in `E10/g3_decision.json`.

- **Held-out content stays out of git.**
  - The paths: the held-out test inputs (`data/test_option_A.jsonl`), the E10 task records (`E10/tasks/`), and the E10 run-freeze snapshot, which contains the inputs.
  - They stay in the working tree for the runner, integrity check, and analysis, and are listed in `.gitignore`.
  - Byte-identical external copies are kept under `<raw_root>/repo_excluded_v2/`, with per-file hashes in `E10/excluded_from_git*.json` (`scripts/archive_excluded_v2.py`).
- **Post-hoc analyses (E10P).** The zero-call analyses added at G3 are post hoc. They do not change any preregistered result.

### E11 exploratory mechanism experiment (requested 2026-11-27; post hoc hypotheses, preregistered before any call)

**Status: EXPLORATORY.** The hypothesis was formed after seeing E10, so it is post hoc; every E11 report must say so. All rules, predictions, and analyses are frozen before the first E11 model call. Preregistered E10 results are not changed.

**Hypothesis.** A strong model writing instructions for itself adds constraints, not knowledge. In this access-control task, those self-added constraints skew toward restriction and cause overdeny.

**User authorization for harness interventions (E11 only).** The user authorized *deterministic, script-applied* interventions on existing frozen harnesses, under a rule frozen before any E11 output is seen. This is an explicit, limited exception to the rule against editing harnesses. The research engineer must still not hand-edit, paraphrase, or choose sentences by judgment after the freeze.

- **Where the rules live.** All interventions are produced by `scripts/e11_rules_v2.py`. Its rules are frozen in `E11/freeze-rule.json` before the script is run on any harness text.
- **Disclosed limitation.** The research engineer had already read some harness sentences during E10P (the success-guarantee scope sentences quoted in the E10P report). The rule writer is therefore not blind to harness content.

**Cap amendment (disclosed).** The v2 cap rises from 4,500 to 6,500 attempts (`configs/runtime_v2.json`). E11 plans about 1,800 generations, and the ledger stood at 3,980 before E11.

- **Effect on caching.** The cache identity includes the whole runtime config. A cache re-run of an earlier v2 experiment under the amended config therefore no longer matches its identity, and it stops at the freeze or cache check before any call.
- **Earlier results.** Saved results, scores, analyses, and integrity checks are unaffected. Earlier freezes are verified against their snapshots.

**Protocol v2.1 null harness.** `harness_lab/harness_v21.py` adds one case: the exact harness `{"instruction_blocks": [], "input_order": ["requirements", "schema"], "checklist": []}` (ID `e11-null`) is accepted with 0 words.

- **Model input.** It is built with the same JSON construction as `protocol.generation_input`.
- **Every other harness** goes through the unchanged v1 functions. `protocol.py` is not modified.
- **Runner.** `run_policies_v2.py` uses `generation_input_v21`. A test reproduces saved E8 prompts byte for byte.

**Fixed setup.**

- **Runtime and inputs.** The runtime, verifier v2, and public instructions are the same as in E10.
- **Scenarios.** The same 150 `option_A` test IDs (ids_sha256 `7546291504af…`). The other 225 held-out scenarios stay closed.
- **Run.** One run with all conditions interleaved, scenario-major, with order seed 2026112611.
- **Rules.** The retry, timeout, and stop rules are the same as in E10.
- **Freeze.** There is a new freeze and snapshot, and the full test suite runs before every freeze.

**Conditions.** About 1,800 generations, all with generation run g1 inside E11:

- **E11-NH.** `e11-null`, 150 generations.
- **E11-RM.** Four selected automatic harnesses are run with their conservative sentences removed (`e11-<harness>-rm`), and also unmodified as same-run controls; 600 + 600 generations.
- **E11-TP.** Manual plus a conservative block (`e11-manual-tp-conservative`), Manual plus a length-matched neutral block (`e11-manual-tp-neutral`), and an unmodified Manual re-run; 150 + 150 + 150 generations.

The classification, selection, ablation, transplant, and neutral-control rules are stated in the docstring of `scripts/e11_rules_v2.py`. Predictions P1-P3, decision rules, and the analysis plan are in `E11/preregistration.md` and `E11/preregistration.json`, which are frozen with the run.

**Gates.**

- **G4.** After the rules, selection, derived harnesses, predictions, analysis plan, cap amendment, and pre-G4 zero-call analyses: freeze, stop, and report. No model call before approval.
- **G5.** After the run and analysis: report and stop.

#### E11 G4 decision and amendment (2026-11-27; before any E11 call)

The full record is in `E11/g4_decision.json` and `E11/preregistration_g4_amendment.md`.

**Decision: option A.** The conservative-sentence rule runs as frozen. Its audit is reported as a limitation.

**Amendment (does not depend on any result).**

- **Subset rule.** `scripts/e11_subset_rule_v2.py` is a deterministic requirement-text rule that reads only the `id` and `requirements` fields of the 150 test scenarios.
  - It flags the scenarios in which one sentence contains "only when" or "only if" and an "or"-list of roles from the scenario's own "people involved" sentence, and at least one listed role is mentioned in no "must … succeed" or "must … be able to" sentence.
  - The flagged-sentence evidence contains held-out text and is not committed.
- **Subset analysis.** `scripts/analyze_e11_subset_v2.py` reports success and overdeny on the subset and on the other scenarios for every E11 unit, E10 Manual, and the 16 E10 automatic harnesses. It uses a stratified paired bootstrap: 100,000 replicates, seed 2026112713.
- **Mechanism predictions M1-M4.** The NH, RM, and TP effects are larger in the subset than in the rest. The TP conservative block raises Manual's overdeny within the subset, and by more than in the rest.
- **Freeze order.** The rule, the analysis code, and the predictions were frozen in `E11/freeze-subset-rule.json` before the rule was run on any test scenario.

**Correction and hypothesis.**

- **Meta r04 is not a counterexample** (correcting `g4_report.md` section 6(b)). Meta r04 and Meta r06 state the "necessary condition is not a grant" principle in wording the frozen rule misses.
- **H-note1, recorded and not tested by E11.** The principle may come from over-generalizing design-packet note 1.

**Run freeze.**

- `E11/freeze-g4a.json` (with `snapshot-g4a.zip`) supersedes `E11/freeze.json`. The old freeze is kept unchanged, and no call was made under it.
- `run_policies_v2.py` and `check_batch_integrity_v2.py` take `--freeze NAME` (default `freeze`). E11 uses `--freeze freeze-g4a`, and the runner records the freeze name and hash in `run_state.json`.
- After the full test suite passes and the run freeze is made, the working tree is committed as a checkpoint (no push), and then the run starts.

### G5 decision (2026-11-28)

The full record is in `E12/g5_decision.json`.

1. **Commit.** The E11 run records and E11A are committed without held-out content, and nothing is pushed. `E11/scores/` is kept out of git, because each score file names the held-out verification-plan checks. It has a verified raw-store copy.
2. **Sanitization and history rewrite** (maintenance record M2).
   - The repository is backed up as a git bundle in the raw store.
   - The original `E11/zero_call/results.json` is moved to the raw store with a hash record. It is replaced in git by a version holding only IDs, labels, counts, statuses, and hashes.
   - The unpushed checkpoint commit is rewritten with `git commit --amend`, so no reachable commit holds the original.
   - All reachable history is scanned for held-out content (`scripts/scan_heldout_v2.py`). The findings are reported for the user's decision before any push.
   - The E11 freezes that list the file now verify only against their snapshots.
3. **Post hoc analyses (E11P), labelled post hoc.**
   - the seen-cases sensitivity of M1-M4;
   - the extended-variant partition (descriptive);
   - generation-noise-inclusive intervals.

   E11P also corrects one sentence of the E11 report about generation noise.

### E12 exploratory H-note1 experiment (requested at G5, 2026-11-28; post hoc hypothesis, preregistered before any call)

**Status: EXPLORATORY.** H-note1 was formed after E10 and E11. It states that the "only when is not a grant" principle in the automatic harnesses comes from over-generalizing design-packet note 1. Every E12 report must say that the hypothesis is post hoc. Earlier results are not changed.

**Intervention (user-specified, deterministic).**

- **Packet.** The design packet with item 1 of `sanitized_error_notes` removed, and everything else byte-identical (`scripts/e12_packet_v2.py`). The new packet file and the stage prompt each differ from the originals by exactly the one note-1 line (`E12/zero_call/prompt_identity.json`). The packet's own `packet_policy` sentence is kept verbatim.
- **Who builds the harnesses.** The model builds them, in fresh tool-free sessions. The research engineer writes no harness text.
- **Construction.** Eight harnesses, `e12-d01` to `e12-d08` (`scripts/build_e12_harnesses_v2.py`):
  - The stage instruction is the one shared by Direct and refine-draft.
  - The construction failure, retry, and stop rules are those of E7.
  - The repeat identity enters only the task identity and cache key.

**Rule.** The E12 principle rule (`scripts/e12_principle_rule_v2.py`) is the frozen E11 family `only_when_necessary_condition` plus one disclosed amendment: the hyphenated "necessary-condition" form that E11 missed.

- It was frozen in `E12/freeze-rule.json` before it ran on any text.
- Its zero-call count over the existing construction texts (4a) is in `E12/zero_call/principle_counts.json`.

**Outcomes.**

- **Primary (preregistered).** The proportion of built E12 harnesses that contain the principle, against the Refine drafts r01-r08 (full packet, same instruction). The analysis uses a Newcombe interval and is in `scripts/analyze_e12_v2.py`.
- **Secondary (descriptive).** The 8 harnesses on the same 150 `option_A` test IDs, scenario-major, with order seed 2026112812: 1,200 generations. Success, overdeny, and overgrant are reported on the E11 subset and on the rest, against the E10 and E11 comparators. The analysis seed is 2026112813.

**Cap amendment (disclosed).** The v2 cap rises from 6,500 to 7,500 attempts (`configs/runtime_v2.json`). The ledger stood at 5,780 before E12, and E12 plans 8 construction stages plus up to 1,200 generations. As in E11, cache re-runs of earlier v2 experiments under the amended config stop at the freeze or cache check before any call. Saved results are unaffected.

**Freezes and gates.**

- **G6.** After 4a, the packet, the prompt identity, the construction plan, the predictions, the analysis code, and the cap amendment: create `E12/freeze.json` (the construction run freeze, after a full test-suite pass), stop, and report. No model call before approval.
- **After approval.**
  1. Construction (checking `freeze.json` before every attempt).
  2. The primary analysis.
  3. The evaluation plan from the frozen template.
  4. `E12/freeze-eval.json`.
  5. The evaluation run (`run_policies_v2.py --freeze freeze-eval`).
  6. The integrity check.
  7. The secondary analysis.
  8. Stop at **G7**.
- **Stop conditions** are those of E10/E11.

#### G6 amendment to E12 (user decision, 2026-11-28; before any E12 call)

Recorded in `E12/g6_decision.json` and `E12/preregistration_g6_amendment.md` (with its `.json` version). It supersedes the parts of the G5 design it names; everything else stays as frozen at G6 in `E12/freeze.json`.

- **Primary decision table (user-specified).** With k of the 8 built E12 harnesses stating the principle under the frozen rule:
  - at most 4: **supported**;
  - 5 or 6: **inconclusive**;
  - 7 or 8: **not supported** (no substantial drop; note 1 is not a necessary source).
  - The Newcombe interval is reported as description only. With fewer than 8 built, the same proportion limits apply (k/n ≤ 1/2; k/n ≥ 7/8).
- **Broader descriptive variant (user-specified).** `scripts/e12_principle_variant_v2.py`: every window of the frozen rule may cross a semicolon, and the known hyphen and semicolon wordings are covered. It is frozen in `E12/freeze-variant-rule.json` before it runs on any text. It is reported next to the frozen rule to bound the rule's miss bias; the conclusion follows the frozen rule.
- **Same-batch controls (user-specified).** Direct r01-r03 and Manual each run on test150 in the E12 batch, interleaved with the E12 harnesses by the scenario-major order (seed 2026112812): 600 more generations, so up to 1,800 in the evaluation. The secondary analysis adds the E12 mean minus the same-batch Direct mean and minus the same-batch Manual, on the subset and the rest, for success and overdeny (overgrant is also reported).
- **Cap amendment (disclosed).** The v2 cap rises from 7,500 to 8,000 attempts (`configs/runtime_v2.json`). The ledger stands at 5,780; E12 plans 8 construction stages and up to 1,800 generations, 7,588 in all, which leaves 412 attempts for retries and replacements. Cache re-runs of earlier v2 experiments stop at the freeze or cache check before any call, as before.
- **Gate.** No gate between construction and evaluation. The sequence is unchanged, with the run freeze renamed:
  1. `E12/freeze-g6.json`, after a full test-suite pass; it supersedes `E12/freeze.json`, under which no call was made;
  2. construction (`build_e12_harnesses_v2.py --freeze freeze-g6`, checked before every attempt);
  3. the primary analysis;
  4. the evaluation plan from `spec.json`;
  5. `E12/freeze-eval.json`;
  6. the evaluation run (`run_policies_v2.py --freeze freeze-eval`);
  7. the integrity check;
  8. the secondary analysis;
  9. stop at **G7**.
- **Infrastructure change.** `scripts/build_harness_repeats.py` `run_stage` takes an optional freeze path; its default, `<experiment>/freeze.json`, keeps the E7 behaviour.
- **Post-run note (disclosed after the E12 run).** E12 is the first experiment whose construction and evaluation attempts share one experiment ID. The frozen integrity check (`check_batch_integrity_v2.py`) compares the experiment's ledger rows with the evaluation attempts only, so it reports the 8 construction rows as a count mismatch (`E12/integrity.json`). The frozen check is not changed. A separate read-only script, `scripts/reconcile_construction_ledger_v2.py`, confirms that this is the report's only problem and that the ledger rows are exactly the evaluation plus the construction attempts (`E12/ledger_reconciliation.json`). Before any commit, `scripts/scan_worktree_heldout_v2.py` applies the held-out history scan's fingerprints to the uncommitted files that a commit would stage.

#### E13 confirmatory experiment (G7 decision, 2026-11-28)

E13 (`artifacts/experiments/E13-20261128-confirm/`, preregistration `preregistration.md` and `.json`) is confirmatory. It is preregistered and frozen in `E13/freeze.json` before any E13 call and before any of its scenarios is opened.

- **Data.** The 225 never-opened held-out scenarios: every `heldout_ids` entry of `data/manifest.json` minus test150 (`data/unused225_ids_v2.json`, ids_sha256 `d68604bd…`). They are extracted by `scripts/prepare_e13_v2.py` only after the freeze and the user's G8 approval. The extracted public inputs, the E13 data manifest, and every E13 file holding held-out content are in `.gitignore`.
- **Construction.** 12 stages in one batch, ABBA order: `e13-f01..f06` from the full packet and `e13-n01..n06` from the packet without note 1, all with the Direct/refine-draft stage instruction (`scripts/build_e13_harnesses_v2.py`). The E7 failure rule is unchanged. `construction_v2.harness_path` registers the 12 IDs; every earlier ID maps as before.
- **Evaluation.** 14 units × 225 = 3,150 generations in one interleaved batch (order seed 2026112820): the built f and n harnesses, Manual, and `e11-manual-tp-conservative`.
- **Subset.** The frozen E11 subset rule, unchanged (`scripts/e13_subset_v2.py` checks its frozen hash).
- **Predictions.** C1 success n − f > 0; C2 overdeny n − f < 0 (two-level bootstrap, E10 procedure); C3 the C1 effect larger on the subset (stratified two-level bootstrap); C4 Manual+conservative − Manual, overdeny > 0 and success < 0 (paired scenario bootstrap); C5 principle presence n < f (Newcombe descriptive; E12 table thresholds relative to f). 100,000 replicates, seed 2026112821. C1-C4 use the E11 verdict rule.
- **Cap amendment (disclosed).** The v2 cap rises from 8,000 to 11,000 attempts. The ledger stands at 7,588; E13 plans 12 construction stages and 3,150 generations (10,750 in all), which leaves 250 attempts for retries and replacements.
- **Gates.** G8 after the freeze (no call and no extraction before the user's approval). After approval, `scripts/run_e13_v2.py` runs construction, C5, extraction, the subset rule, the evaluation freeze (`freeze-eval.json`), the evaluation, the integrity check with ledger reconciliation, and C1-C4 without a stop. Then G9.
- **Infrastructure changes.** New scripts only, plus the registry entry above, the cap, the freeze metadata (E13 seeds; `g8_decision.json` as an experiment file), and a working-tree scan option that adds an extracted manifest's materials as held-out sources.
- **G8 amendment (user, 2026-11-28; `E13/g8_decision.json`, `E13/preregistration_g8_amendment.md`).** Approved, with one C5 addition: if p_f <= 2/6, C5 is inconclusive (no room for a drop); it is applied after the not-estimable check (an empty group) and before the thresholds, so it also covers k_f = 0. The run freeze is `E13/freeze-g8.json`, which supersedes `E13/freeze.json` (no call was made under it). The committed files hold the E13 ID hashes only: the ID list (`data/unused225_ids_v2.json`) is in `.gitignore`, is reproduced by `scripts/e13_ids_v2.py` from committed files, and is checked against the preregistered `ids_sha256` by every script that reads it.
- **Deviation E13-D1 (user decision before the G9 report, 2026-11-29; `E13/g9_deviation.json`).** The integrity step stopped the pipeline: all 14 units of `policy_underwriting-chain2-T3-011` are unresolved, because check 0 (always-denies-liveness) of its published verification plan has an empty action and resource type, which the pinned Cedar CLI rejects for every candidate (`E13/stop_unresolved_diagnosis.json`). Before any C1-C4 result was computed, the user excluded that scenario from every evaluation-based analysis: C1-C4 and the descriptive contrasts use 224 scenarios (S = 52, R = 172). A sensitivity analysis fixed in advance keeps the 225 scenarios with the 14 units counted as not successful (success only; description). New scripts only (`scripts/analyze_e13_g9_v2.py`, `scripts/reconcile_e13_g9_v2.py`), frozen in `E13/freeze-analysis-g9.json` after the full test suite passed; no file listed in `freeze-g8.json` or `freeze-eval.json` was changed before the analysis was computed.

### Verification-plan executability scan (process rule adopted after E13, 2026-11-29)

From E14 on, after the scenarios of an experiment are extracted and before its evaluation freeze and any evaluation call, `scripts/scan_plan_executability_v2.py --manifest <data manifest> --output <experiment>/plan_executability_scan.json` must run and pass. It is zero-call: no model call, no solver run, no candidate policy. It loads every verification plan the way the verifier does and fails a scenario when:

- the plan file differs from the manifest hash or does not load;
- the plan has no check;
- a check type is not one the verifier runs;
- a principal type, resource type, or action is empty or malformed;
- a reference or floor policy file named by a check is missing.

Action and entity names that do not occur in the scenario's schema text are reported as warnings. A failure is a stop condition: the experiment stops before the evaluation freeze and the user decides how to handle the scenario, before any evaluation result exists. The report lists scenario IDs, check indices, check types, and problem codes only.

The rule follows deviation E13-D1, whose plan defect this scan detects. On the plans of the earlier v2 data (design20 and validation100: 120 scenarios; test150) the scan reports no failure and no warning; on the E13 plans it reports exactly `policy_underwriting-chain2-T3-011` (`tests/test_v2_plan_scan.py`).

### E14 supplementary Direct experiment (requested 2026-12-03; post hoc, frozen before any call)

E14 (`artifacts/experiments/E14-20261203-direct8/`, preregistration `preregistration.md` and `.json`) is an exploratory supplement requested by the user after E13 and the G9 decision. It gives Direct 8 harnesses, as many as Meta and Refine, and evaluates them next to a same-batch Manual anchor. Earlier results do not change.

- **Direct harnesses.** The saved refine-draft outputs of Refine r01 (E3) and r02-r08 (E7), used unchanged as `e14-draft-r01..r08`. A draft stage uses the Direct prompt. Before saving, `scripts/e14_drafts_v2.py` checked that every draft's prompt, packet, stage instruction, output schema, and same-batch runtime equal the Direct ones byte for byte (`E14/zero_call/draft_identity.json`). `construction_v2.harness_path` registers the 8 IDs; every earlier ID maps as before.
- **Evaluation.** The 8 drafts and Manual on test150, one interleaved scenario-major batch, order seed 2026120314: 9 × 150 = 1,350 generations. The verification-plan executability scan passed on all 150 scenarios before the freeze.
- **Predictions.** P1: mean Direct success − same-batch Manual < 0 (E10 two-level bootstrap; E11 verdict rule). P2: Direct − Manual (E14) next to Meta − Manual and Refine − Manual (E10), description only, labelled cross-batch. Descriptive results on the E11 subset and the rest, and per harness. Analysis `scripts/analyze_e14_v2.py`, 100,000 replicates, seed 2026120315.
- **Cap amendment (disclosed).** The v2 cap rises from 11,000 to 12,200 attempts (`configs/runtime_v2.json`). The ledger stands at 10,753; E14 plans 1,350 generations (12,103 in all), which leaves 97 attempts for infrastructure retries. Cache re-runs of earlier v2 experiments stop at the freeze or cache check before any call, as before.
- **Gates.** G10 after the freeze (`E14/freeze.json`): no call before the user's approval. After approval: the run, the integrity check, and the analysis, then G11.
- **Infrastructure changes.** New scripts only, plus the registry entry above, the cap, and the freeze metadata (E14 seeds; `plan_executability_scan.json` as an experiment file).

### E14 abort and E14R, with the 429 rate-limit amendment (user decision, 2026-12-03)

- **E14 aborted.** The E14 run started on 2026-12-04 at 03:05:57 UTC and stopped 55 seconds later on its 6th attempt. The Codex CLI reported "exceeded retry limit, last status: 429 Too Many Requests" (status USAGE_LIMIT, no tool event). 5 entries were scored, 6 attempts were made, and the ledger went from 10,753 to 10,759. The user confirmed that usage was sufficient and treated the 429 as a short-term rate limit. E14 is kept unchanged as a run stopped by a 429 (`E14/aborted.json`, `E14/report.md`). Its 5 completed entries are discarded as a whole, by rule, and are not analyzed. While diagnosing the stop, the research engineer saw the score statuses of 2 of them in the last lines of the runner log; none is used.
- **E14R.** `artifacts/experiments/E14R-20261203-direct8/` reruns E14 from the start: the same plan entries (plan_sha256 `264fd926…`), scenario order, predictions, and analysis code (`scripts/analyze_e14_v2.py`, unchanged). Only the experiment ID differs, so every output is new.
- **429 amendment (from E14R on).** The rule applies to an attempt with status USAGE_LIMIT, no final response, no tool event, "429" or "too many requests" in its errors or stderr, and no explicit quota or authentication wording. Such an attempt is a short-term infrastructure problem, not exhausted quota.
  - After 10 minutes, the runner starts one fresh attempt with the same input.
  - It does this at most 4 times per task, after waits of 10, 20, 30, and 40 minutes (`rate_limit_retry_waits_seconds` in `configs/runtime_v2.json`).
  - The retries are `a1-rl1` … `a1-rl4`, each with its own optional v1.1 infrastructure retry.
  - A 429 after the 4th retry, or an explicit quota, usage-limit, or authentication error, stops the batch under the original rules.
  - Every attempt is recorded in the ledger, and failed attempts are kept. Each wait is logged in `rate_limit_waits.jsonl`.
  - The rule is implemented in `CodexBackendV2.run_with_rate_limit_retry`, which `run_policies_v2.py` uses. Without the config key it behaves exactly as before. `check_batch_integrity_v2.py` accepts an `a1-rl<k>` attempt only after a 429 rate limit, with no gap, and reports the number of retries. Tests use a fake 429 response (`tests/test_v2_rate_limit.py`). Construction scripts are unchanged.
- **Cap amendment (disclosed).** The v2 cap rises from 12,200 to 12,400. The ledger stands at 10,759; one smoke call and 1,350 generations make 12,110, which leaves 290 attempts for retries.
- **Smoke call.** Before the run, one call with no retry (`scripts/smoke_e14r_v2.py`, experiment `E14RS-20261203-smoke`, the E0 prompt smoke-01) must complete without a tool event.
- **Steps (approved; no gate before the run).** `E14R/freeze.json` after a full test-suite pass, the smoke call, the run, the integrity check, the frozen analysis, and the report. Then G11.
