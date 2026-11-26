# State

## Protocol v2 Phase 1 progress (2026-11-26)

- **E7S-20261126-v2-smoke** (EXECUTED, ANALYZED). 3/3 completed with the expected answers and 0 tool events. The precheck found the binary, version, and login unchanged. The freeze equals `E6/freeze-g0.json`.
- **E7-20261126-construction** (EXECUTED, ANALYZED). 30/30 stages were VALID on attempt a1:
  - 0 DESIGN_INVALID, 0 retries, 0 timeouts, 0 tool events;
  - 30 distinct threads;
  - 16 harnesses saved unedited in `artifacts/harnesses_v2/`;
  - freeze `53ab6755…`.
- **E8-20261126-validation100** (EXECUTED, ANALYZED). 1,140/1,140 generations COMPLETED and evaluated (plan `904fd10c…`, freeze `d03f8261…`, valid at completion).
  - **G1 pause.** The run paused at G1 after 100 attempts. **G1 decision** (user, 2026-11-26; `E8/g1_decision.json`): the user chose not to calibrate against the usage meter and to continue as planned. No fallback was applied. The run resumed with the same ID from the cache.
  - Retries, timeouts, tool events, unresolved evaluations, and stragglers: all 0.
  - `integrity.json` passed: raw re-hash, 1,140 distinct verifier directories, the ledger matches one to one, materials are unchanged, the 40 M0 bytecode files are unchanged, and the freeze is valid.
  - Scores: PASS 385, SEMANTIC_FAIL 720, SCHEMA_FAIL 29, SYNTAX_FAIL 6.
  - Tokens, all known: input 11,450,958 (cached 7,944,704), output 471,023, reasoning 225,838.
- **E9-20261126-compression** (EXECUTED, ANALYZED).
  - The source was selected mechanically: Meta r03 (34/100; r02 32, r01 28), 353 words, limit 176.
  - 1/1 stage VALID on a1 with 0 DESIGN_INVALID; the output has 155 words (ratio 0.439).
  - Saved unedited as `artifacts/harnesses_v2/meta-compressed.json` (`4b434de3…`). Freeze `eb9f7eb3…`.
- **E9V-20261126-compression-validation100** (EXECUTED, ANALYZED). 100/100 completed with 0 retries, timeouts, tool events, or unresolved evaluations; integrity passed; freeze `10fa77b9…`. Result: 29/100, a retention of −5 pp against the source's 34/100.
- **E8A-20261126-validation-analysis** (ANALYZED, 0 calls).
  - Variance: S2_Meta 14.25 pp², S2_Refine 28.67 pp², V_gen 2.00 pp², **sigma_h 4.41 pp** (preregistered descriptive interval [1.95, 7.42]).
  - **Decision: Option A.** 18 units (Manual, Meta r01-r08, Refine r01-r08, meta-compressed) on `option_A`: 150 IDs, `75462915…`, 2,700 generations.
  - The proposed configuration is in `E8A/test_configuration_proposed.json`. It is **not frozen**.
  - The supplementary S2/V_gen intervals were requested at G1 and are not preregistered.
- **Ledger.** The v2 ledger is 1,274/4,500 (E7S 3, E7 30, E8 1,140, E9 1, E9V 100). Option A would add 2,700 attempts plus any retries, giving about 3,974.
- **Phase 1 totals.** 1,274 attempts. Tokens: input 12,817,897 (cached 8,747,136), output 533,466, reasoning 251,290; none missing.
- **Known issue (not fixed; awaiting the user).** 80/81 tests pass. `test_raw_store.ExportFromMovedStore` fails with "Duplicate result identity".
  - Cause: the v1 P1 exporter `scripts/export_review_bundle.py` indexes every `result.json` under `artifacts/experiments` by `task_id` alone. E7S reuses the E0 smoke task IDs `smoke-01..03` by design, with the exact E0 prompts.
  - Impact: the v1 review-bundle exporter only. No v2 run uses it, and v2 cache and ledger identities include the experiment ID.
  - The fix would edit a file that is inside the E7S-E9V freezes, so it was deferred to the user.
- **Gate.** Stopped at **G2**. No held-out content was opened, and no test call was made. Waiting for approval before the test freeze and held-out extraction.

## Protocol v2 Phase 0 (E6-20261126-v2-infra): G0 approved 2026-11-26; Phase 1 starting

**Status.** IMPLEMENTED, TESTED, and ANALYZED. Only zero-call preparation steps were EXECUTED: 0 subject-model calls; the v2 ledger has not been created (0/4,500); the v1 ledger is 110/120. No held-out content was extracted or opened. The task prompt is at `docs/agent_tasks/PROMPT_v2_experiments.md`; it was moved from the repository root unchanged (sha256 `ee37279a…`) and is committed at the user's request.

**Done.**

- **Environment.** The development agent changed to Claude Code. The runtime is recorded unchanged: binary hash and version equal E0, and login is "Logged in using ChatGPT". Python 3.13.7 is pinned. `configs/runtime_v2.json` now has `max_attempts` 4,500 and the ledger `artifacts/task_ledger_v2.jsonl`.
- **Verifier.** `configs/verifier_v2.json` defines a new verifier version. E6S re-ran the E1 controls: 18/18, identical to E1.
- **Code.** v2 modules were added; the v1 modules are byte-unchanged.
  - Per-attempt immutable verifier logs.
  - Bytecode-free plan loading, plus a scenario-directory unchanged check.
  - Monotonic timeout with process-group kill.
  - E3-identical construction repeats (all E3/E3R prompts reproduced byte for byte) with the DESIGN_INVALID rule.
- **validation80.** IDs sha256 `29eebe60…`; validation100 `56fff9b2…`. Extracted to `selected_scenarios_v2/`.
- **Test-ID samples.** Option A 150 `75462915…`, the fallback 120 `ca529cbc…`, Option B 375 `489e93a6…`.
- **Runner and analysis.** The runner, status, launcher, and analysis are in place, with preregistered specs and seeds.
- **Docs.** Protocol v2 section added. AGENTS cap updated.
- **Freeze.** 78 files, `3b212424…`.
- **Tests.** 77/77 pass.

**G0 decisions (user, 2026-11-26; `E6/g0_decisions.json`).**

1. The compression instruction is frozen verbatim (sha256 `5cb87500…`).
2. The compression source is restricted to Meta r01-r03 (amended preregistration). Retention is reported on validation100 and on the test set.
3. A zero-call secondary analysis by family exposure (design20 / validation100 / unseen) is added. The report must state that the upstream split isolates only by structural signature.
4. Three choices are confirmed:
   - validation80 continues the original RNG stream;
   - two invalid attempts mean no harness and no substitute, with construction failure reported as a method result;
   - batches stop at more than 2% unresolved evaluations, and immediately on a verifier exception.
5. `CLAUDE.md`, the Phase 0 changes, and the moved task prompt are committed. The root PDF copy is git-ignored. Nothing is pushed.

Implemented for G0:

- `compress_harness_v2.py` (E9);
- E9V as a separate evaluation experiment;
- `E9-g0.json` and `E10-g0.json` (the old specs are kept);
- per-method construction failure metrics;
- the family-exposure and test-set retention analysis;
- a generic `freeze_v2.py` for Phase 1;
- 81 tests passing.

The pre-G0 freeze `E6/freeze.json` (`3b212424…`) is retained. Its protocol and code files have since been amended, so it no longer checks against the working tree, as expected. The amended freeze is `E6/freeze-g0.json` (84 files, freeze_sha256 `77ffaaaad3a48f83a0c8a47067a2daef61e288708cfe512f027ef4806f9feb44`).

**Next.** Phase 1, serially, each with its own experiment ID and freeze:

1. smoke (3 calls);
2. E7 construction (30 stages);
3. E8 validation100, pausing at G1 after the 100th E8 call.

## Phase 0 step 0: baseline commit and raw-store move (2026-11-26)

- **Baseline commit.** The R2 midterm working tree was committed locally as `be9c225`, "Add midterm R2 baseline before protocol v2". It includes `reports/midterm/revisions/`, `harness_design_proposal.pdf`, and `midway_report.pdf`. It was not pushed. `harness_design_proposal.pdf` carries a non-anonymous Author metadata field. `midway_report.pdf` differs in bytes from `reports/midterm/main.pdf`.
- **Submitted midterm PDF (identified 2026-11-26).** The user downloaded the actually submitted PDF from OpenReview to a local downloads folder; it was not copied into the repository. Its SHA-256 is `ea7ee61cb0646774b3f3c28df5797a7be9c484a120b18671603ae1a971def5cc` (135,459 bytes).
  - This is identical to `midway_report.pdf`, so **`midway_report.pdf` is the submitted version**.
  - `reports/midterm/main.pdf` (`f30368248f3dc838affc338966be0b4e4c9691f271860a044bd515e6dd0987fc`, 126,039 bytes) is **not** the submitted file.
  - The repository has no record of how the submitted PDF was produced. Treat `reports/midterm/main.tex` as the R2 source, not as a verified source of the submitted PDF.
- **Raw store moved.** The user manually moved the external raw store from `/Users/liuyuxiang/Documents/USA/599/harness_experiment_raw` to `/Users/liuyuxiang/developer/harness_experiment_raw`. The old location no longer exists. The move date was not recorded. The **inferred** date, from the filesystem inode change time, is 2026-11-13 03:51 EST; the user confirmed they do not remember the date. The move was discovered and verified on 2026-11-26.
- **Configs and code.** `configs/runtime.json` and all historical records are unchanged and keep their original absolute paths. The new `configs/runtime_v2.json` differs from `configs/runtime.json` only in `protocol` (v2) and `raw_root` (new path); the pinned CLI binary is the same. Its other v1.1 values are carried over unchanged until the v2 freeze. `src/harness_lab/raw_store.py` maps recorded former-root paths to the current root at read time.
- **Verification (M0).** M0 is IMPLEMENTED, TESTED, EXECUTED, and ANALYZED at `artifacts/maintenance/M0-20261126-raw-store-migration`.
  - Store contents: 1930 files; 1929 hashed and 1 held-out file counted by name only.
  - Hash claims: 2931 recorded claims; 2870 match, 61 are exactly the P1 known gaps, 0 missing, 0 other mismatches.
  - Binaries: the verifier version recomputed from the moved Cedar/CVC5 binaries equals all 118 recorded scores. The CLI binary hash equals the E0 record.
  - Path sweep: 593 recorded former-root paths; 2 are absent. Both are `final.txt` outputs of the two preserved timeouts and were never written.
  - Repository side: 575/575 preservation entries, 1563/1563 P1 analysis entries, and 1529/1529 bundle entries match.
- **Readers.** `audit_evidence.py` and `review_offline.py` read only the in-repository package. They are unchanged, and their outputs are identical to the saved P1 outputs. `export_review_bundle.py` was changed only in how it reads paths. Before the change it exited 0 with 1204 files missing. Now it reproduces the P1 review bundle byte for byte (1530 files).
- **Tests.** 24/24 pass under Python 3.13.7. The system `python3` is 3.9.6; use `/opt/homebrew/bin/python3.13` to match the recorded environment.
- **Not done.** No model call, solver run, held-out read, or record modification occurred.
- **Resolved in Phase 0 (E6).** The open items from step 0 are handled: `data/manifest.json` and `configs/verifier.json` still name the former root, and `configs/verifier_v2.json` plus `data/manifest_v2.json` were added instead; v2 evaluation no longer writes `__pycache__`.
- **Committed.** Step 0 was committed as `86f5d85` ("Record raw store migration (M0)"); it was not pushed.

## Midterm editorial revision R2 (2026-11-12)

R2 is IMPLEMENTED, TESTED, EXECUTED, and ANALYZED as a writing/typesetting and offline verification task only. The report now has 4 body pages plus 1 reference page and retains its 104-word abstract. It adds the student's concrete token-expiry example, a proposed mechanism without claiming a preregistered prediction, saved harness/guidance excerpts with exact source hashes, CedarForge release provenance, and staged future experiments with nominal call budgets and completion criteria. Internal E0-E5/a1/a2 labels and repeated result counts were removed from the paper; detailed history remains in the evidence map and original records.

The official course sources were read. The public webpage permits copyediting but excludes AI-generated reports; the student subsequently explicitly confirmed that the rules had changed to allow AI to complete this report. R2 follows that updated instruction and records the source of the update without claiming independent confirmation from the webpage. The final manuscript contains no student-writing placeholders and is ready for final author review, not automatically submitted.

New checks cover compilation, rendering all five pages, anonymity, exact quotations and final-response hashes, prospective budget arithmetic, and a fresh temporary-directory saved-result recomputation using the verified remote clone. Performance remains 12/20, 10/20, 9/20, 11/20; pairs remain 8/1/3/8; the conditional bootstrap interval remains [-30,+10] pp. The earlier 19-test, portability, and historical-audit records are explicitly reused because no experiment implementation or evidence changed. Historical audit remains INCOMPLETE with 61 missing original semantic-log hashes across nine outputs. No new model call, solver run, sample selection, held-out read, policy change, or historical-file modification occurred.

R2 source records and new checks are under `reports/midterm/revisions/R2-20261112/`. The earlier verification is preserved there, and the earlier report is recoverable from commit d71f6060b659b6f4ee953ef4560bdfd1a87ebda8. The proposed minimum repeat study costs 130 new calls; optional development stages total 370, with a proposed 400-attempt cap. These estimates require a new protocol/allocation and do not alter the first-round 120 cap. Held-out evaluation remains separately gated. This revision is local: no commit, remote push, or OpenReview upload. The next action is final report review and manual submission; future experimental calls remain outside this turn's scope.

## Repository publication scope (2026-11-12)

At the user's request to ensure all completed results are on GitHub, the midterm PDF, LaTeX source, bibliography, abstract, evidence map, and verification records are included alongside the existing E0-E5, a1/a2, and P1 deliverables. The original experiment and P1 manifests are checked without modifying their bytes. Only regenerable LaTeX build intermediates, page previews, and Python caches are excluded from version control. The portable evidence bundle is included; the separate original raw store is not uploaded wholesale. The 61 documented unavailable historical solver-log hashes remain an evidence gap, not a publication omission. No new experiment or OpenReview submission is part of repository publication. The report's November 11 verification record describes its preparation-time actions and is preserved unchanged.

## Midterm report rewritten to supplied requirements (2026-11-11)

The completed English progress-report manuscript is at `reports/midterm/main.tex`, with bibliography, compiled anonymous PDF, plain-text abstract, internal claim map, and verification record. It uses the unchanged official ACL `review` style, has 3 body pages plus 1 reference page, and a 104-word abstract. The student supplied the course requirements: 2-4 body pages excluding references, abstract below 250 words, anonymous review-format PDF, November 12 deadline without a specific time, and one group uploader on OpenReview. These are recorded in `reports/midterm/course_requirements.md`. No separate AI-writing policy was supplied; the README discloses AI assistance without inventing a student-only writing rule.

Compilation, page rendering, reference resolution, explicit-identifier/metadata inspection, and numerical/source hash checks passed for this new manuscript. One underfull line and one underfull column warning remain, visually inspected without clipping. The same-day 19-test, recomputation, and portability results from the preceding preparation are reused and labeled as such; no implementation changed. Current P1 and E4 metrics agree with that recomputation. All 1,563 P1 manifest entries and 575 original-preservation entries remain unchanged; all four discordances retain their original key evidence. The full historical audit remains INCOMPLETE with 61 unavailable original semantic-log hashes across nine results. No new experiment, solver execution, sample selection, held-out read, git commit, remote push, or OpenReview upload occurred. Final student review and manual submission remain.

## Latest post-hoc analysis (2026-11-11)

P1 is IMPLEMENTED, TESTED, EXECUTED, and ANALYZED offline at artifacts/posthoc/P1-20261111-midreport. It adds no model calls, solver runs, policy edits, sample selection, or held-out reads. Main results remain 12/20, 10/20, 9/20, 11/20; pair counts remain 8/1/3/8. Post-hoc paired bootstrap (100000 scenario resamples, seed 20261111) gives -10 pp with 95% percentile interval [-30,+10] pp, conditional on the saved harnesses/outputs. All four discordant cases were audited from raw evidence: three Meta type failures versus one Refine semantic failure.

Nineteen tests pass. The portable package recomputes metrics and all 110 attempts without original host paths, and its behavior was tested with all raw files removed from a temporary copy. Layer 1 is COMPLETE. Expanded historical evidence audit is INCOMPLETE: 61 original solver-log hashes across nine earlier outputs in seven shared directories are unavailable. All available solver outputs agree with saved outcomes; 477/538 historical check hashes match, and 71/80 scores retain all recorded check-log hashes. All four discordant cases are unaffected. All 110 model-event files are available with recorded hashes. The old auditor did not check solver hashes; its historical reports remain unchanged. Aggregate audit tool events are null/UNKNOWN when incomplete. Do not infer a complete evidence audit from zero observed events in available streams.

Manual is a fixed baseline prepared in this AI-assisted research workflow; human-only authorship is not established. P1 contains provenance notes, limitations, tables, body-case notes, an evidence index, a 2-4 page outline, and verified bibliography. It is writing material, not a final manuscript. The raw package is portable but not an anonymous supplement.

## Completed

The first E0-E5 research loop is IMPLEMENTED, TESTED, EXECUTED, and ANALYZED. E0 completed 3/3 diagnostics. E1 completed 18/18 controls: 5 references pass, 10 semantic mutants detected, 3 syntax/schema errors correctly classified. E2 has 20/20 final policies and 10/20 passes. E3 initial has 4/5 successful stages and one missing-response Meta timeout; E3R recovered the final Meta artifact in one same-input attempt. E4 completed all 80/80 final policies. E5 contains tables, paired cases, usage accounting, provenance, and reports. Eleven focused tests pass.

## Current configuration and latest valid results

Requested model gpt-6.1-sol, medium effort; effective server model unknown. Official extension Codex CLI 0.162.0-alpha.17.2, existing ChatGPT login. Cedar 4.14.1 experimental and CVC5 1.4.2. Design20/validation20 seed 20261110; published upstream commit 206962d130d2c69d5e15f8103fa0953345cc7690. Held-out preserved: 375, content opened: no, evaluated: 0.

Protocol v1 development/construction evidence and v1.1 validation evidence are separately labeled. v1.1 allows at most one fresh-session retry for a timeout/recognized transport failure with no final answer, under the original user's bounded-network-retry authorization. Completed answers are never repaired or retried. The amendment preceded validation. The optional preference reply had not arrived when the amendment was made; no approval was inferred from silence. After E0-E5 delivery, the user explicitly confirmed uniform recovery of infrastructure failures with no final response, at most once, with original failures retained and the amendment disclosed. This later confirmation is recorded in docs/EXPERIMENT_LOG.md and does not change execution chronology or preregistration status.

Validation: Manual 12/20, Direct 10/20, Meta 9/20, Refine 11/20. Meta-Refine: both_pass=8, meta_only=1, refine_only=3, both_fail=8, difference=-10 percentage points. All 20 pairs resolved. There were 110 actual task attempts of a 120 maximum, 108 completed attempts, 110 distinct sessions, two preserved timeouts, zero observed tool events, and zero unresolved final evaluations. The 100 final policies required 101 generation attempts; five logical design stages required six attempts; connectivity required three attempts.

Canonical analysis is a2 in artifacts/experiments/E5-20261110-evidence and E4/report.md. Original a1 is retained under artifacts/analysis_revisions/a1. a2 corrects a case-summary error that called empty checks after schema failure passing; all policy scores and success counts are unchanged.

## Blockers and limitations

No blocker for writing an exploratory mid report with the disclosed limitations. Complete historical solver-log verification is blocked by the 61 unavailable original hashes identified in P1; do not reconstruct them or replace them with new runs. This small sample does not establish general superiority or statistical significance. Some natural-language requirements omit relationships enforced by reference plans. Runtime system context and actual internal request counts are not fully observable. Meta design and Refine validation token totals are unknown because failed attempts omitted usage; known subtotals are retained. Refine's timeout recorded 1165.7377 wall seconds despite a configured 180-second timeout; cause unknown. Do not treat measured wall latency as compute or claim strict wall-budget enforcement.

## Next concrete actions

No further model calls are needed for this round. Review the compiled midterm report and follow the supplied OpenReview handoff requirements. For future experiments, first prevent verifier-log overwrites with immutable per-attempt directories; then prioritize independent repeated harness construction, expanded grouped validation, shared Cedar type/operator guidance as a controlled diagnostic, and held-out evaluation after the final freeze. Preregister retry/timing behavior, address the timeout-clock discrepancy, and adjudicate specification/plan ambiguities without changing these scores. Use new experiment IDs and freezes. Keep final held-out closed until development decisions are fixed. Do not overwrite any initial failed attempt, frozen snapshot, or prior analysis revision.
