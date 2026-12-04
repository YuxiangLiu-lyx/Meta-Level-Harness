# Current status (2026-12-04)

## Summary

- **E14R is finished and analyzed; G11 decided (2026-12-04).**
  - **What E14 is.** A supplement requested on 2026-12-03: Direct with 8 harnesses (the unchanged Refine r01-r08 drafts) and Manual on test150, 1,350 generations.
  - **E14 was aborted.** Its first run stopped after 55 seconds on a "429 Too Many Requests", and the author aborted it. Its 5 scored entries are discarded unanalyzed ([E14 report](../artifacts/experiments/E14-20261203-direct8/report.md)).
  - **E14R.** It reran the same frozen plan, predictions, and analysis from the start (freeze `92ce9c30…`), under a disclosed amendment that retries a 429 up to 4 times after 10-40 minute waits.
  - **The run.** 2026-12-04, 03:34-10:58 UTC. All 1,350 entries were scored, and the integrity check passed.
    - 12 attempts hit a 429, and each was cleared by its first 10-minute retry.
    - 3 attempts timed out (one while the host slept), and each was recovered by the standard infrastructure retry.
    - 0 tool events.
  - **Results.** Direct mean success 30.75% and same-batch Manual 37.33%.
    - **P1 supported.** Direct − Manual −6.58 pp [−12.33, −1.25].
    - **The subset.** The gap is on the "only when" subset S (−21.96 pp) rather than on R (−1.55 pp).
  - **Reports.** The [E14R report](../artifacts/experiments/E14R-20261203-direct8/report.md) and the [E14RA analysis](../artifacts/experiments/E14RA-20261204-direct8-analysis/report.md).
  - **G11 decisions.**
    - The E14 and E14R held-out files were archived to the raw store and verified.
    - A post hoc, cross-batch supplement compares each draft (E14R) with the Refine revision built from it (E10). Pooled draft − revision success is +3.58 pp [+0.25, +7.50]; with each batch's Manual as anchor, +2.92 [−2.00, +8.17]. Pairs r05, r06, and r08 differ most on S.
    - Everything was committed locally on branch `cleanup`. Nothing is pushed.
- **Earlier experiments are finished.** Before E14, the last model calls were the E13 confirmatory run (2026-11-29). The experiment phase had ended on 2026-11-30; E14 is the author's new decision. The last model call is the final E14R entry (2026-12-04, 10:58 UTC).
- **Model attempts used.** First round: 110 of 120 (`artifacts/task_ledger.jsonl`). Protocol v2: 12,125 of 12,400 after E14R (`artifacts/task_ledger_v2.jsonl`): 10,753 before E14, plus 6 for E14, 1 smoke call, and 1,365 for E14R. The cap rose from 11,000 to 12,200 for E14 and to 12,400 for E14R (both disclosed in the protocol).
- **Last pushed commit.** `538cbe2`, the E13 run and analysis.

## Committed locally, not pushed (branch `cleanup`)

Two local commits are not pushed: `fbba07f` (P2, M4, and the E14 preparation) and the G11 commit that holds this page.

- **P2 reviewer-response analyses.** These are in `artifacts/posthoc/P2-reviewer-responses/`, `scripts/posthoc_reviewer_p2_v2.py`, and `tests/test_v2_posthoc_p2.py`. They are post hoc, made no model calls, and await the author's review. The summary is in [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md).
- **The full-history held-out scan after the E13 push.** File: `artifacts/experiments/E13-20261128-confirm/heldout_scan_history-g9.json`. It found the same 4 known paths as before and no commit-message matches.
- **M4 repository cleanup.** It is on branch `cleanup`; see [its report](../artifacts/maintenance/M4-cleanup/report.md).
- **E14 abort, E14R, and E14RA (the G11 commit).** `aborted.json`, `report.md`, the run files, and `excluded_from_git.json` in the E14 folder; the E14R folder (preparation, run files, report, and `excluded_from_git.json`); the E14RS smoke folder; the E14RA analysis folder with its supplement; `scripts/smoke_e14r_v2.py`, `scripts/posthoc_e14_pairs_v2.py`, `tests/test_v2_rate_limit.py`, and `tests/test_v2_e14_pairs.py`. Changed: `src/harness_lab/backend_v2.py` (429 retry), `scripts/run_policies_v2.py`, `scripts/check_batch_integrity_v2.py`, `scripts/freeze_v2.py`, `configs/runtime_v2.json` (rule and cap), four test files, the protocol, and `.gitignore`.
- **E14 preparation (in `fbba07f`).** Made on the same working tree, after M4. New files: the E14 folder, `artifacts/harnesses_v2/e14-draft-r01..r08.json`, `scripts/e14_drafts_v2.py`, `scripts/analyze_e14_v2.py`, and `tests/test_v2_e14.py`. Changed files: `src/harness_lab/construction_v2.py` (E14 harness IDs), `scripts/freeze_v2.py` (E14 seeds and one experiment file), `configs/runtime_v2.json` (cap), `tests/test_v2_env.py` (cap), `docs/RESEARCH_PROTOCOL.md` (E14 section), and `.gitignore` (E14 held-out files).

## Where things are

- **Results and reports.** [README](../README.md) and [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md).
- **Protocol, amendments, and approval decisions.** [RESEARCH_PROTOCOL.md](RESEARCH_PROTOCOL.md).
- **Step-by-step history of this page up to 2026-12-01.** [archive/STATE-history-to-2026-12-01.md](archive/STATE-history-to-2026-12-01.md). It is kept verbatim and covers every gate decision, freeze, commit, history rewrite, and scan.

## Held-out content kept out of git

These files stay on disk for the runner and the analyses, but are listed in `.gitignore`:

- the held-out inputs and manifests;
- the E10–E14R task records and score files;
- the snapshots that contain held-out inputs;
- the subset evidence.

Each record below lists file hashes and a verified copy in the external raw store. Check a record with `scripts/archive_excluded_v2.py verify --record <record>`.

- `artifacts/experiments/E10-20261126-test/excluded_from_git.json` and `excluded_from_git-snapshot.json`
- `artifacts/maintenance/M3-20261128-prepush-sanitization/excluded_from_git.json`
- `artifacts/experiments/E11-20261127-mechanism/excluded_from_git.json` and `excluded_from_git-scores.json`
- `artifacts/experiments/E12-20261128-hnote1/excluded_from_git.json`
- `artifacts/experiments/E13-20261128-confirm/excluded_from_git.json`
- `artifacts/experiments/E14-20261203-direct8/excluded_from_git.json` and `artifacts/experiments/E14R-20261203-direct8/excluded_from_git.json`

## Freezes and the working tree

A freeze lists files with their SHA-256, and the snapshot zip next to it holds those files. To reproduce a run, use its snapshot. `scripts/check_freeze_snapshot.py --all-v2` verifies every v2 freeze against its snapshot. Earlier disclosed edits had already made the older freezes differ from the working tree.

The M4 cleanup (2026-12-01) changed or moved the files listed below. Every freeze that lists one of them now differs from the working tree on that file. This is expected. The M4 report shows that no analysis output changed.

- **Documents.** `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/EXPERIMENT_LOG.md`, `docs/RESEARCH_PROTOCOL.md`, and `docs/STATE.md`.
- **`src/harness_lab/`** (docstrings and comments, plus one unused import in `runner_v2.py`). Files: `analysis_v2.py`, `backend_v2.py`, `construction_v2.py`, `env_v2.py`, `harness_v21.py`, `raw_store.py`, and `runner_v2.py`.
- **`scripts/`** (docstrings and comments, plus unused imports in five files). Files:
  - analyses: `analyze_e11_posthoc_v2.py`, `analyze_e11_subset_v2.py`, `analyze_e11_v2.py`, `analyze_e12_v2.py`, `analyze_e13_g9_v2.py`, `analyze_e13_v2.py`, `analyze_v2.py`, `design_precision_v2.py`, `drift_check_v2.py`, `e11_zero_call_v2.py`, `harness_content_v2.py`, `posthoc_test_v2.py`, `test_supplement_v2.py`, and `variance_intervals_v2.py`;
  - harness construction: `build_e12_harnesses_v2.py`, `build_e13_harnesses_v2.py`, `build_harness_repeats.py`, `compress_harness_v2.py`, and `e12_packet_v2.py`;
  - run, freeze, and integrity tooling: `check_batch_integrity_v2.py`, `check_freeze_snapshot.py`, `freeze_v2.py`, `reconcile_construction_ledger_v2.py`, `reconcile_e13_g9_v2.py`, `run_e13_v2.py`, `run_policies_v2.py`, and `sanity_v2.py`;
  - data preparation: `e13_ids_v2.py`, `e13_subset_v2.py`, `prepare_e13_v2.py`, `prepare_test_v2.py`, `prepare_validation80.py`, and `record_upstream_bytecode_v2.py`;
  - held-out and raw-store tooling: `archive_excluded_v2.py`, `prepush_cleanup_v2.py`, `sanitize_heldout_v2.py`, `scan_heldout_v2.py`, `scan_plan_executability_v2.py`, `scan_worktree_heldout_v2.py`, and `verify_raw_store.py`.
- **Moved to `scripts/archive/` without changes.** `build_harnesses.py`, `continue_independent_design.py`, `prepare_test_samples.py`, `record_environment_v2.py`, `sanity.py`, `smoke.py`, and `smoke_v2.py`.
- **`tests/`** (docstrings and comments, plus unused imports in three files). Files: `test_v2_e11.py`, `test_v2_e11_posthoc.py`, `test_v2_e11_subset.py`, `test_v2_e12.py`, `test_v2_e12_design.py`, `test_v2_e12_variant.py`, `test_v2_e13_g9.py`, `test_v2_env.py`, `test_v2_freeze_tools.py`, `test_v2_plan_scan.py`, `test_v2_posthoc_tools.py`, `test_v2_prepush_cleanup.py`, `test_v2_runner.py`, `test_v2_sanitize.py`, `test_v2_scan_heldout.py`, and `test_v2_verifier.py`.

23 of the 26 freeze files list at least one of these paths.

## Open items

- **After G11.** Whether to push the local commits and whether to take any further step. The poster is unchanged, by instruction.
- **P2 and M4.** The author reviews them and decides whether to commit.
- **The M4 held-out scan.** It found 2 matches of one generic Cedar 6-gram in the E1 control line that `scripts/archive/sanity.py` and `scripts/sanity_v2.py` have contained since 2026-11-11. M4 did not add them, and they await the author's decision. See the M4 report.
- **Known evidence gap.** 61 first-round solver-log hashes are unavailable ([P1](../artifacts/posthoc/P1-20261111-midreport/report.md)). This cannot be repaired.
- **The submitted midterm PDF** is `midway_report.pdf`. `reports/midterm/main.pdf` is a different build.
