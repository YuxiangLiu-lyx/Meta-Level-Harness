# Current status (2026-12-15)

## Summary

- **All experiments are finished.** The last model call was the final E14R entry (2026-12-04, 10:58 UTC). Make no model call without a new user decision.
- **Latest results (E14R).** Direct with 8 harnesses (the unchanged Refine r01-r08 drafts) against the same-batch Manual on test150.
  - **P1 supported.** Direct − Manual success −6.58 pp [−12.33, −1.25].
  - **The subset.** The gap is on the "only when" subset S (−21.96 pp) rather than on R (−1.55 pp).
  - **The post hoc, cross-batch supplement.** Drafts − their Refine revisions: +3.58 pp [+0.25, +7.50].
  - **Reports.** See the [E14R report](../artifacts/experiments/E14R-20261203-direct8/report.md) and the [E14RA analysis](../artifacts/experiments/E14RA-20261204-direct8-analysis/report.md).
- **Model attempts used.**
  - **First round.** 110 of 120 (`artifacts/task_ledger.jsonl`).
  - **Protocol v2.** 12,125 of 12,400 (`artifacts/task_ledger_v2.jsonl`). The cap rose from 11,000 to 12,200 for E14 and to 12,400 for E14R; both rises are disclosed in the protocol.
- **Git.**
  - **`main`.** `538cbe2`, also on `origin`. The submitted report links to this commit. History is not rewritten and `main` is not force-pushed, because frozen records cite existing commit IDs (author decision, 2026-12-15).
  - **Branch `cleanup`.** Pushed to `origin` on 2026-12-15 and not merged into `main`. On top of `538cbe2` it adds `fbba07f` (P2, M4, and the E14 preparation), `346bef0` (E14, E14R, E14RA, and the G11 decisions), `d784271` (the M5 code cleanup and M6 documentation cleanup), and the M7 commit, which removed an unused environment-config field ([M5](../artifacts/maintenance/M5-cleanup/report.md), [M6](../artifacts/maintenance/M6-doc-cleanup/report.md), [M7](../artifacts/maintenance/M7-config-cleanup/report.md)).

## Where things are

- **Results and reports.** [README](../README.md) and [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md).
- **Protocol, amendments, and approval decisions.** [RESEARCH_PROTOCOL.md](RESEARCH_PROTOCOL.md).
- **History of this page.** The step-by-step history up to 2026-12-01 is in [archive/STATE-history-to-2026-12-01.md](archive/STATE-history-to-2026-12-01.md). It is kept verbatim and covers every gate decision, freeze, commit, history rewrite, and scan. Later states are in git history.

## Held-out content kept out of git

These files stay on disk for the runner and the analyses, but are listed in `.gitignore`:

- the held-out inputs and manifests;
- the E10–E14R task records and score files;
- the snapshots that contain held-out inputs;
- the subset evidence.

Each record below lists file hashes and a verified copy in the external raw store. Check a record with `scripts/archive_excluded_v2.py verify --record <record>`. All nine records verified on 2026-12-14.

- `artifacts/experiments/E10-20261126-test/excluded_from_git.json` and `excluded_from_git-snapshot.json`
- `artifacts/maintenance/M3-20261128-prepush-sanitization/excluded_from_git.json`
- `artifacts/experiments/E11-20261127-mechanism/excluded_from_git.json` and `excluded_from_git-scores.json`
- `artifacts/experiments/E12-20261128-hnote1/excluded_from_git.json`
- `artifacts/experiments/E13-20261128-confirm/excluded_from_git.json`
- `artifacts/experiments/E14-20261203-direct8/excluded_from_git.json`
- `artifacts/experiments/E14R-20261203-direct8/excluded_from_git.json`

## Freezes and the working tree

- **What a freeze is.** A list of files with their SHA-256. The snapshot zip next to it holds those files. To reproduce a run, use its snapshot.
- **Checking freezes.** `scripts/check_freeze_snapshot.py --all-v2` verifies every v2 freeze against its snapshot.
- **Expected differences.** Later edits make older freezes differ from the working tree. M4 and M5 verified unchanged analysis outputs; M6 removed obsolete development instructions and shortened documentation. M7 removed an unused config field. The snapshots remain the reproduction source:
  - the [M4 report](../artifacts/maintenance/M4-cleanup/report.md);
  - the [M5 report](../artifacts/maintenance/M5-cleanup/report.md);
  - the [M6 report](../artifacts/maintenance/M6-doc-cleanup/report.md);
  - the [M7 report](../artifacts/maintenance/M7-config-cleanup/report.md).

## Open items

- **Merging.** Whether to merge branch `cleanup` into `main`. `main` stays at `538cbe2` until the author decides.
- **The M4 held-out scan.** It found 2 matches of one generic Cedar 6-gram in the E1 control line. `scripts/archive/sanity.py` and `scripts/sanity_v2.py` have contained that line since 2026-11-11. The matches await the author's decision (see the M4 report).
- **Known evidence gap.** 61 first-round solver-log hashes are unavailable ([P1](../artifacts/posthoc/P1-20261111-midreport/report.md)). This cannot be repaired.
- **The midterm PDF.** The submitted PDF is `midway_report.pdf`. `reports/midterm/main.pdf` is a different build.
- **Study 3 design.** The local, untracked `docs/v3/DESIGN_DRAFT.md` covers long-horizon SWE tasks with pipeline harnesses. It awaits the author's V0 decisions. Nothing is implemented, and no call has been made.
