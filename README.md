# Meta-Level Harness Design for Natural-Language Rule Translation

This repository implements a small exploratory comparison of editable static task harness construction under a fixed Codex runtime. Natural-language access requirements plus a Cedar schema are translated into one Cedar policy per scenario. The primary comparison is Meta (guidance then harness) versus Refine (harness then direct revision); Manual and Direct are controls. This is a Codex-runtime experiment, not a bare-model experiment.

## Current status

**Protocol v2 (test complete, 2026-11-27; the exploratory E11 and E12 follow-ups are complete; the confirmatory E13 is complete, 2026-11-29; the experiment phase ended at the G9 decision, 2026-11-30, with no further model calls).** Phase 0 infrastructure and preregistration ([E6](artifacts/experiments/E6-20261126-v2-infra/report.md)) are complete with zero model calls. They were approved at gate G0 on 2026-11-26. Phase 1 is complete (1,274 v2 attempts). It covers:

- construction repeats, in [E7](artifacts/experiments/E7-20261126-construction/report.md);
- validation100, in [E8](artifacts/experiments/E8-20261126-validation100/report.md);
- compression, in [E9](artifacts/experiments/E9-20261126-compression/report.md).

The preregistered rule chose Option A (sigma_h 4.41 pp), which the user approved at G2. Phase 2, the held-out test [E10](artifacts/experiments/E10-20261126-test/report.md), is complete: 18 units on 150 held-out scenarios, with 2,700 generations and 2,706 attempts.

- **Primary result.** Meta minus Refine mean per-harness success is **+2.33 pp**, with a preregistered 95% two-level bootstrap interval of **[−1.00, +6.00] pp**. Meta averaged 29.5% and Refine 27.2%, with 8 harnesses each.
- **Interpretation.** The interval contains zero. So the directional hypothesis Meta > Refine is not supported, and the result is not evidence of equivalence.
- **Manual baseline.** Manual reached 36.7%, above every automatic harness.

The analysis is in [E10A](artifacts/experiments/E10A-20261127-test-analysis/report.md); post-hoc analyses requested at G3 are in [E10P](artifacts/experiments/E10P-20261127-test-posthoc/report.md). Held-out test inputs, E10 task records, and the E10 run-freeze snapshot are kept out of git, with verified external copies; see the [E10 report](artifacts/experiments/E10-20261126-test/report.md).

**E11 mechanism experiment (EXPLORATORY; post hoc hypotheses; complete 2026-11-27; stopped at gate G5).** [E11](artifacts/experiments/E11-20261127-mechanism/report.md) asks whether the conservative sentences the model added to its own harnesses cause overdeny. It ran 1,800 generations on the same 150 test scenarios: no harness (NH), script removal of conservative sentences (RM), and a transplant into Manual (TP). The predictions were preregistered before any E11 call.

- **RM.** Pooled, removal lowered overdeny by 10.0 pp [−14.8, −5.3] and raised success by 6.0 pp [+2.3, +10.0] (supported).
- **TP.** The conservative block raised Manual's overdeny by 13.3 pp and lowered success by 6.7 pp. A length-matched neutral block did not (P3a and P3b supported).
- **NH.** It matched Manual. Against the automatic mean, its success gain was inconclusive (+3.7 pp [−3.0, +10.4]).
- **Subset.** All four mechanism predictions (M1-M4) were supported: the effects concentrate in 37 scenarios selected by a requirement-text rule frozen before the run. On the other 113 scenarios, the automatic harnesses and Manual are close.

The analysis is in [E11A](artifacts/experiments/E11A-20261127-mechanism-analysis/report.md).

**After G5-G9 (2026-11-28 to 2026-11-29).**

- **[M2](artifacts/maintenance/M2-20261128-heldout-sanitization/report.md).** Held-out fragments were removed from the E11 zero-call results, and the unpushed history was rewritten. All history was then scanned for held-out content.
- **[M3](artifacts/maintenance/M3-20261128-prepush-sanitization/report.md)** handled the remaining M2 findings at G6. E10 score files and the test manifest are kept out of git with verified raw copies; three texts were sanitized; the unpushed history was rewritten again. The history scan now finds only the known overlap in pushed, pre-extraction history. Nothing has been pushed.
- **[E11P](artifacts/experiments/E11P-20261128-mechanism-posthoc/report.md)** holds three post hoc checks:
  - M1-M4 stay supported without the seen cases;
  - an extended subset shows the same concentration;
  - conservative noise-inclusive intervals change only P3a, to inconclusive.
- **[E12](artifacts/experiments/E12-20261128-hnote1/report.md)** (EXPLORATORY; post hoc hypothesis) tests whether the "only when is not a grant" principle comes from design-packet note 1. Eight harnesses were built from the packet without that note and evaluated with Direct r01-r03 and Manual in one interleaved batch (1,808 attempts).
  - **Primary (preregistered, G6 decision table): supported.** 3 of 8 harnesses state the principle, against 8 of 8 Refine drafts built from the full packet with the same stage instruction.
  - **Secondary (descriptive).** Against the same-batch Direct harnesses, success is +10.0 pp [+6.3, +13.9] and overdeny −14.7 pp [−19.4, −10.2], mostly on the E11 subset. Against the same-batch Manual, success is +3.3 pp [−1.8, +8.6]. The analysis is in [E12A](artifacts/experiments/E12A-20261128-hnote1-analysis/report.md).
- **[E13](artifacts/experiments/E13-20261128-confirm/report.md)** (CONFIRMATORY) tests the E12 and E11 findings on the 225 held-out scenarios that had never been opened: 6 full-packet against 6 no-note-1 harnesses built in one batch, plus Manual with and without the E11 conservative block, in one interleaved batch of 3,150 generations. Everything was preregistered and frozen, and committed and pushed as a public timestamp (`a65b614`), before any E13 call and before the scenarios were opened (G8).
  - **Deviation E13-D1.** One scenario is excluded because its upstream verification plan cannot be executed (an empty action and resource type), as the user decided before any C1-C4 result. C1-C4 use 224 scenarios.
  - **C1-C4: all supported.** Success n − f is +8.11 pp [+3.87, +12.87]; overdeny n − f is −15.92 pp [−22.62, −9.60]; the success effect is larger on the E11 subset (S − R +11.14 pp [+2.02, +21.87]). Adding the conservative block to Manual raises overdeny by +20.09 pp and lowers success by −11.61 pp.
  - **C5 (principle presence): inconclusive.** 5 of 6 n harnesses still state the principle, against 6 of 6 f. A sensitivity analysis keeping all 225 scenarios leaves every success statistic on the same side of 0. The analysis is in [E13A](artifacts/experiments/E13A-20261128-confirm-analysis/report.md).

Phase 1 infrastructure includes the v2 runtime/verifier configs, per-attempt immutable evidence, validation100, and preregistered held-out test-ID samples (IDs only). The protocol is in the v2 section of [docs/RESEARCH_PROTOCOL.md](docs/RESEARCH_PROTOCOL.md). v2 runs use `/opt/homebrew/bin/python3.13 -B` with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src` (`scripts/launch_v2.sh` for detached batches; `scripts/status.py` for monitoring). The development agent changed from Codex to Claude Code on 2026-11-26; the experimental runtime is unchanged. v1/v1.1 results below are unchanged and are not pooled with v2.

The [midterm progress report](reports/midterm/README.md) was revised on 2026-11-12 in response to peer feedback. The [anonymous ACL PDF](reports/midterm/main.pdf) contains 4 body pages, 1 reference page, and a 104-word abstract. It adds a concrete task example, a mechanism hypothesis, actual saved instruction excerpts, pinned CedarForge data provenance, and a staged experiment plan with budgets. Compilation, rendering, anonymity checks, and fresh saved-result recomputation pass; [verification](reports/midterm/verification.json) and the internal evidence map record their scope. AI-assisted drafting follows the student's confirmation of updated course rules. Final author review and manual OpenReview submission remain. The prior report is published at commit d71f606; this R2 revision is local and has not been committed or pushed.

The latest analysis is [P1 offline post-hoc analysis and mid-report preparation](artifacts/posthoc/P1-20261111-midreport/report.md), dated 2026-11-11. It preserves E0-E5 and a1/a2, adds four raw-evidence case audits, a paired bootstrap interval of [-30, +10] percentage points for Meta minus Refine, and a portable review package. Nineteen tests pass. Saved-result recomputation is COMPLETE; expanded historical raw-evidence audit is INCOMPLETE because 61 earlier solver-log hashes across nine outputs no longer match available files. This previously uncovered gap is disclosed without changing scores. Start with the P1 report for current evidence limitations.

E0-E5 are IMPLEMENTED, TESTED, EXECUTED, and ANALYZED, including the failed initial E3 attempt, disclosed v1.1 recovery, and corrected analysis a2. Completed 100/100 final policy outputs, five logical design stages, and three smoke diagnostics. Actual task attempts: 110/120, including two preserved missing-response timeouts and their single retries. No observed tool execution; no unresolved final evaluation; all 375 held-out scenarios remain unopened and unevaluated.

| Method | Validation success | Rate |
| --- | --- | --- |
| Manual | 12/20 | 60% |
| Direct | 10/20 | 50% |
| Meta | 9/20 | 45% |
| Refine | 11/20 | 55% |

Meta-Refine: both pass 8, Meta only 1, Refine only 3, both fail 8; difference -10 percentage points. This sample does not support Meta superiority and cannot establish a general ranking. E2 Manual development performance was 10/20 and is reported separately.

Start with [E5 evidence report](artifacts/experiments/E5-20261110-evidence/report.md), [E4 full comparison](artifacts/experiments/E4-20261110-validation/report.md), and [paired case analysis](artifacts/experiments/E5-20261110-evidence/case_analysis.md). Detailed tables include performance, design usage, paired outcomes, all task attempts, and verifier controls. Read docs/STATE.md and docs/EXPERIMENT_LOG.md before resuming.

Important limitations: Meta construction and Refine validation each had one timeout with unknown token usage. A retry-policy amendment was disclosed before validation. The Refine timeout recorded 1165.7 wall seconds despite a configured 180-second subprocess timeout; its cause is unknown. Use known token subtotals and do not interpret wall latency as compute. Analysis a1 contained an empty-check-list display bug; a2 corrects the report without changing predictions or scores, preserving a1 under artifacts/analysis_revisions/a1.

## Minimal architecture

- src/harness_lab/backend.py: subprocess-only official Codex CLI, isolated fresh tasks, identity-aware cache, bounded infrastructure recovery, external raw evidence.
- src/harness_lab/protocol.py: static JSON harness validation, exact input allowlist, deterministic parsing, freeze checks, pairing.
- src/harness_lab/verifier.py: actual Cedar validate and SymCC/CVC5 checks using original RAISE plans; unknown/timeouts remain unresolved.
- scripts/: small preparation, execution, analysis, and evidence-audit entry points.
- data/: answer-free selected inputs and hashes/IDs; references stay in the external evidence directory.
- artifacts/experiments/: immutable attempts, configs, snapshots, scores, tables, and reports.

## Audited environment

Python 3.13.7 on Apple Silicon macOS. The PATH npm Codex launcher is broken; configs/runtime.json points to the working executable bundled with the official VS Code extension (0.162.0-alpha.17.2). Existing ChatGPT login is verified using codex login status. Requested model is gpt-6.1-sol, medium effort. Effective serving model, temperature, random seed, hard output-token cap, and internal request count are not exposed and are not invented. No API key, API-credit purchase, local language model, or training dependencies are used.

Cedar CLI 4.14.1 experimental build and CVC5 1.4.2 are official pinned ARM downloads with recorded hashes. scripts/install_verifier.py installs only these evaluation binaries outside this repository. The Python implementation uses the standard library.

## Data provenance and held-out boundary

Upstream: https://github.com/Aizhouym/raise at commit 206962d130d2c69d5e15f8103fa0953345cc7690. Published split metadata contains 375 held-out, 1,039 RL, and 4,386 SFT scenarios. Held-out content is not extracted, read, or evaluated. Preparation unions non-held-out family and structural-signature groups, shuffles 139 groups with seed 20261110, and samples one scenario from each of 40 groups. First 20 are design20; next 20 are validation20. These are new experimental subsets of published assignments, not a claim to reproduce a paper's exact evaluation set. data/manifest.json records complete IDs and hashes.

## Reproduce analysis without model calls

Run from a new clone with Python 3.10+; no Codex/solver installation, authentication, or external raw directory is needed for these commands. Choose new output paths:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 scripts/review_offline.py analyze artifacts/posthoc/P1-20261111-midreport/review_bundle --output /tmp/new-review-metrics
PYTHONPATH=src python3 scripts/audit_evidence.py
python3 scripts/validate_review_bundle.py artifacts/posthoc/P1-20261111-midreport/review_bundle --output /tmp/new-portability-check.json
```

The audit intentionally returns exit code 2 and INCOMPLETE for the 61 documented historical solver-log gaps. It does not report a complete zero-tool audit when evidence is incomplete: aggregate tool events are null and audit status is UNKNOWN. All 110 original model-attempt streams are available, and all 80 currently available solver decisions agree with the saved scores. [The evidence index](artifacts/posthoc/P1-20261111-midreport/materials/evidence_index.md) distinguishes these facts. Metric recomputation remains available even if the raw directory is removed from a copy of the package.

The [standalone review package](artifacts/posthoc/P1-20261111-midreport/review_bundle/README.md) includes its own `review.py`, relative path index, and byte/hash manifest. It exports only the required model events/final responses/diagnostics, saved E4 verifier outputs, selected verification materials, and source records. Original raw bytes remain unchanged; local paths inside logs are inert provenance. The package is portable but is not an anonymous supplement. The original external store was moved on the same volume from /Users/liuyuxiang/Documents/USA/599/harness_experiment_raw (the path recorded in historical records and configs/runtime.json) to /Users/liuyuxiang/developer/harness_experiment_raw (configs/runtime_v2.json). The move was byte-verified in [M0](artifacts/maintenance/M0-20261126-raw-store-migration/report.md). The store is needed only to export again with `python3 scripts/export_review_bundle.py --output /new/package/path` (optionally `--raw-root`), not for review. Preserve it and never translate or rewrite originals.

Mid-report materials include [tables](artifacts/posthoc/P1-20261111-midreport/materials/tables.md), [two body cases](artifacts/posthoc/P1-20261111-midreport/materials/main_text_cases.md), [limitations](artifacts/posthoc/P1-20261111-midreport/materials/limitations_and_deviations.md), [an anonymous ACL-style outline](artifacts/posthoc/P1-20261111-midreport/materials/acl_midreport_outline.md), and [verified references](artifacts/posthoc/P1-20261111-midreport/materials/references.md). Manual is a fixed baseline prepared in an AI-assisted setup, not verified independent human authorship.

## Reproduce execution

Every formal experiment contains freeze.json and snapshot.zip. Use that experiment's snapshot in a separate checkout to reproduce its original code/config, especially v1 E2/E3 versus v1.1 E3R/E4. Current files intentionally fail old freeze checks; do not erase old freezes or silently pool old and new protocol outputs.

On a fresh installation, clone the exact upstream revision into the configured external directory, set the official CLI path and raw_root in a new runtime config, run python3 scripts/install_verifier.py, and run PYTHONPATH=src python3 scripts/prepare_data.py. Preparation refuses to overwrite existing splits. Verify ChatGPT subscription login with the official CLI. Credentials are never read or copied by this project. The supplied installer is specific to the audited Apple Silicon environment.

The frozen E4 invocation is:

```bash
PYTHONPATH=src python3 scripts/run_policies.py --experiment E4-20261110-validation --split validation20 --methods Manual Direct Meta Refine
```

With existing evidence and matching freeze, this reuses cached task identities. An independent stochastic repeat requires a new experiment ID, new freeze/snapshot, and a separate ledger/budget; do not reuse an old identity as a new sample. Generation is not guaranteed bit-for-bit reproducible. Model tasks run serially with at most 120 actual attempts in this round. v1.1 permits one additional fresh attempt only for a recognized transport failure or timeout with no final response, not for authentication/quota failures or wrong answers. Per-attempt wall limit is 180 seconds. No final-test command is provided.

## Evidence and interpretation

The experiment reports distinguish IMPLEMENTED, TESTED, EXECUTED, and ANALYZED. All failures, deviations, and unknown usage are retained. A scenario pass requires parse, schema validity, and every nonempty semantic check. Published plans can impose relationships omitted from the natural-language text, so plan compliance is not a complete measure of semantic fidelity. Twenty pairs and one design repeat cannot establish statistical significance or general superiority. Meta's timed-out design attempt adds unknown token cost, which is not recorded as zero.
