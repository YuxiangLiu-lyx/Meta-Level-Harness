# State

## Current state: the experiment phase has ended (G9 decision, 2026-11-30)

**G9 decision** (user, 2026-11-30).

1. Commit and push all E13-related files, without held-out content, after one more held-out scan before the commit.
2. Then run the P2 zero-call analyses that respond to the midterm review (six items, received 2026-11-30 during item 1). Outputs go to `artifacts/posthoc/P2-reviewer-responses/` and are not committed until the user has reviewed them.
3. **The experiment phase has ended.** No further model call will be made.

**Carried out (item 1).**
- **The scan.** The working-tree held-out scan was run on the final files before the commit (`E13/heldout_scan_worktree-g9-r4.json`; `-r3` was run before the last wording change to this section). It uses the same extra sources as the earlier G9 scans: E12 and E13 outputs and the 225 E13 scenarios.
- **Scenario IDs.** The committed E13 run records name E13 scenario IDs, as the E10-E12 records name test IDs. They are IDs only: every held-out ID is already in the committed `data/manifest.json`, and the scan's identifier fingerprints exclude scenario-ID tokens by design.
- **Pushed.** Commit `538cbe2c6fa44d465782a4dd00ee2b327d66c5ff` was pushed to origin (`a65b614..538cbe2`, 2026-12-01T00:59Z). The full-history scan after the commit (`E13/heldout_scan_history-g9.json`, not yet committed) found the same 4 known paths as at G8, and no commit-message match.

**Carried out (item 2; not committed, awaiting the user's review).**
- **Where.** `artifacts/posthoc/P2-reviewer-responses/`: `report.md`, `example.md`, and `analysis/results.json`. Made by `scripts/posthoc_reviewer_p2_v2.py`; tests in `tests/test_v2_posthoc_p2.py` (full suite 254 OK, 1 skip). POST HOC; 0 model calls.
- **1. Overlap.** On validation20 (E4), Manual and Refine r01 share 9 passes, with 3 Manual-only and 2 Refine-only. On test150, Manual agrees with the automatic harnesses on 80-87% of scenarios (kappa 0.54-0.72); in 18 scenarios Manual passes and at least 9 of 16 automatic harnesses fail.
- **2. Common failures.** Every unit fails 49/100 validation100 and 81/150 test150 scenarios. Their failing cells are mostly semantic.
- **3. Flips.** Under verified identical inputs, test150 reruns against E10 give pass→fail 11.4% [6.7, 17.0], fail→pass 4.0% [1.9, 6.5], and discordant 6.2% [4.0, 8.8].
- **4. Cost.** Construction costs about 11k input tokens per stage, under 1.5% of input per use at 150 uses. The Codex CLI fixed prompt is about 8.9k tokens per call.
- **5. Example.** `escrow_disbursement-chain2-T4-015` with `meta-r01` (confirmed overdeny: escrow managers never granted).
- **6. Runtime dependence.** Documented in the report.
- **The commit.** It is the commit that adds this section; its hash is reported to the user and recorded in the next commit.
- **Kept out of git.** Ignored held-out content stays out, as recorded in `E13/excluded_from_git.json`.

## G9 report (E13 complete, 2026-11-29)

**E13 (CONFIRMATORY): EXECUTED, ANALYZED.** Report: `E13/report.md`; analyses: `E13A/report.md`. The public timestamp of the preregistration is commit `a65b614a47dba7cef652546925ee82d152163ccc`: committed 2026-11-29T04:42:20Z, pushed 04:43:00Z, first E13 call 04:43:14.9Z.

- **Construction.** 12/12 VALID on a1: 0 DESIGN_INVALID, 0 retries, 0 tool events.
- **C5: inconclusive.** n 5/6 against f 6/6; Newcombe [−0.564, +0.247] (description only).
- **Evaluation.**
  - 2026-11-29T04:47:19Z to 14:39:51Z under `freeze-eval` (`538b88b9…`).
  - 3,150/3,150 completed; 3 timeouts retried once and completed; 0 tool events.
  - Ledger 7,588 → 10,753 (cap 11,000). No model call is running.
- **Integrity stop and deviation E13-D1.**
  - **The stop.** `E13/integrity.json` found 14 EVALUATION_UNRESOLVED scores, all for `policy_underwriting-chain2-T3-011`. The cause: the upstream plan's check 0 has an empty action and resource type, which Cedar rejects for every candidate (`E13/stop_unresolved_diagnosis.json`). The pipeline stopped there as preregistered.
  - **The decision.** Before any C1-C4 result, the user excluded that scenario (`E13/g9_deviation.json`). C1-C4 use 224 scenarios (S = 52, R = 172), with an S225 sensitivity analysis, success only.
  - **The new scripts.** `scripts/reconcile_e13_g9_v2.py` and `scripts/analyze_e13_g9_v2.py`, frozen in `E13/freeze-analysis-g9.json` (`097388cd…`, 202 files, 231 tests OK with 1 skip). The reconciliation passed (`E13/ledger_reconciliation-g9.json`).
- **C1-C4: all supported** (`E13A/confirm-g9/results.json`).
  - **C1.** Success n − f +8.11 [+3.87, +12.87].
  - **C2.** Overdeny −15.92 [−22.62, −9.60].
  - **C3.** S − R +11.14 [+2.02, +21.87].
  - **C4.** Manual+conservative − Manual: overdeny +20.09 [+13.84, +26.34]; success −11.61 [−16.52, −6.70].
  - **S225 sensitivity.** The same side of 0 throughout: C1 +8.07, C3 +10.83 [+1.80, +21.26], C4 success −11.56.
- **G9 descriptive table.**
  - Principle presence pooled over E12 and E13: n 8/14, f 14/14.
  - E13 n overdeny on S: with the principle (5) 36.15%, without (n04) 25.0%. Most of the gap comes from n06.
- **Protocol rule (G9 item 4).** Added to `docs/RESEARCH_PROTOCOL.md` after the analysis was computed. From E14 on, `scripts/scan_plan_executability_v2.py` must pass after extraction and before evaluation (tests in `tests/test_v2_plan_scan.py`). The scan finds 0 failures on the earlier 270 v2 scenarios, and exactly the excluded scenario in E13 (`E13/plan_executability_scan-retrospective.json`). The full suite now has 240 tests OK with 1 skip.
- **Kept out of git** (`E13/excluded_from_git.json`, verified raw copies):
  - the 4 snapshots;
  - `tasks/` (9,495 files) and `scores/` (3,150 files);
  - the subset evidence;
  - `data/e13_unused225.jsonl`, `data/manifest_e13_v2.json`, and `data/unused225_ids_v2.json`.
- **Not done.** No commit, no push.

## G8 decision carried out (2026-11-28)

**G8 decision** (user, 2026-11-28; `E13/g8_decision.json`). Approved; all six readings confirmed. One C5 addition: if p_f <= 2/6, C5 is inconclusive (no room for a drop), applied after the empty-group check and before the thresholds (`E13/preregistration_g8_amendment.md`). The run freeze is `E13/freeze-g8.json` (`0735b548…`, 176 files, 217 tests OK with 1 skip, cap 11,000), which supersedes `E13/freeze.json` (no call under it). The committed files hold ID hashes only: `data/unused225_ids_v2.json` is in `.gitignore`, and the ID list was removed from `E13/preregistration.json`. Before the run, the preregistration was committed and pushed as the public timestamp: **`a65b614a47dba7cef652546925ee82d152163ccc`** (2026-11-29T04:42:20Z; `cf42928..a65b614`). Pre-commit checks: no E13 ID in any committed file; working-tree held-out scan `E13/heldout_scan_worktree-g8.json` 0 findings; full-history scan after the commit (`E13/heldout_scan_history-g8.json`) the same 4 known paths as at G7, 0 commit-message matches. The pipeline was launched 2026-11-29T04:43:14Z (pid 61543, log `E13/runner-20261129T044314Z.log`; state `E13/pipeline_state.json`). Do not edit any file listed in `freeze-g8.json` (or, later, `freeze-eval.json`) while it runs.

## E13 preparation (G8 report)

**E13 (confirmatory; G7 decision item 4).** Preregistration `E13/preregistration.md` and `.json`; run freeze `E13/freeze.json` (`d51a6031…`, 173 files, 215/215 tests, cap 11,000, HEAD `cf42928`). No E13 call has been made, and none of the 225 scenarios has been opened.

- **Data.** 225 unused held-out IDs (`data/unused225_ids_v2.json`, ids_sha256 `d68604bd…`): manifest held-out IDs minus test150. Extraction (`scripts/prepare_e13_v2.py`) requires the freeze and the G8 approval (`E13/g8_decision.json`).
- **Construction.** 12 stages, ABBA order, `e13-f01..f06` (full packet, prompt `12517183…`) and `e13-n01..n06` (no note 1, prompt `c213afbe…`); E7 failure rule.
- **Evaluation.** 14 units × 225 = 3,150 (order seed 2026112820; plan `73ef6600…` if all built): f, n, Manual, `e11-manual-tp-conservative`.
- **Predictions.** C1-C4 (two-level, stratified two-level, and paired scenario bootstraps; seed 2026112821; E11 verdict rule) and C5 (principle presence; E12 table thresholds relative to f).
- **Cap** 8,000 → 11,000 (disclosed). Ledger 7,588; E13 plans 3,162 attempts.
- **After approval.** `scripts/launch_v2.sh E13-20261128-confirm scripts/run_e13_v2.py --experiment E13-20261128-confirm` runs everything to the analysis without a stop; then G9.

## G7 decision carried out (2026-11-28)

**G7 decision** (user, 2026-11-28; `E12/g7_decision.json`).

- **1. Commit** all E12-related files, without the ignored held-out-derived content.
- **2. The two-word role name** in `E11/preregistration_g4_amendment.md` stays unchanged. The M3 report records the decision: known; a generic job title; below the fingerprint threshold; assessed and kept; history not rewritten.
- **3. Scan and push (done).** Commit `cf42928` holds all E12 files. The full-history scan after it (`E12/heldout_scan_history-g7.json`) found the same 4 known paths as the M3 confirmation scan (pushed, pre-extraction P1 overlap) and no commit-message match; the only change is that the new commit also contains those already-pushed blobs. Pushed to origin: `d71f606..cf42928` (`cf429287a50357098b504266018a71433ce62adc`).
- **4. Prepare E13 (done; see above).** Stopped at G8.

## G6 decision carried out (2026-11-28)

**G6 decision** (user, 2026-11-28; recorded in `E12/g6_decision.json`). The order is item 6, then item 5, then the E12 amendment (items 1-3), freeze, and run (item 4).

- **6. Commit first (done).** E11P, the E11 report correction, the E12 preparation, and the doc updates were committed as `6ed13f1` (now `75274ef` after M3), with no push.
- **5. Pre-push cleanup (done; M3,** `artifacts/maintenance/M3-20261128-prepush-sanitization/`).
  - **Backup.** A new git bundle in the raw store (`448e9d0f…`, refs main `6ed13f1`, origin/main `d71f606`).
  - **Kept out of git.** `E10/scores/` (2,700 files) and `data/manifest_test_v2.json` were copied to the raw store and verified, and are listed in `.gitignore`. The repository copies stay in place, byte-identical, because the runner and analyses read them. The record (`M3/excluded_from_git.json`) holds hashes and counts only.
  - **Sanitized.** The E10P report (section (f)), `E11/g4_report.md` (section 6(b) table), and `tests/test_v2_e11_subset.py` (now a fictional fixture). The originals are in the raw store (`M3/text_replacements.json`).
  - **History.** The unpushed commits were rewritten non-interactively (`scripts/prepush_cleanup_v2.py`): `79a50d3`→`9620e35`, `229264f`→`120362d`, `288d4b0`→`dab42a9`, `c6e72a5`→`55a5ae9`, `6ed13f1`→`75274ef`. The five earlier unpushed commits keep their IDs. None of the 2,704 removed blobs is reachable from any ref. The reflog is not pruned.
  - **History scan after the rewrite.** 4 paths, down from 2,497: only the known P1 review-bundle overlap in pushed, pre-extraction history. No finding after the test extraction.
  - **Freezes that M3 makes unverifiable against the working tree.** All 15 v2 freezes still match their own snapshots, so each remains verifiable with `scripts/check_freeze_snapshot.py`.

    | Freeze | Differs because of M3 | Already differed before M3 |
    | --- | --- | ---: |
    | `E11/freeze-g4a.json` (E11 run freeze) | `E11/g4_report.md`, `tests/test_v2_e11_subset.py` | 6 files |
    | `E11/freeze-subset-rule.json` | `tests/test_v2_e11_subset.py` | 7 files |
    | `E12/freeze-rule.json` | `tests/test_v2_e11_subset.py` | 5 files |
    | `E12/freeze.json` (G6 run freeze; never used for a call) | `tests/test_v2_e11_subset.py` | 0 files |

    The other 11 v2 freezes already differed from the working tree through earlier disclosed changes; M3 adds nothing to them. The kept-out manifest is byte-identical on disk, so no freeze changes on this machine; in a fresh clone the seven freezes that list it would verify only against their snapshots.
- **1-4. E12 amendment (done before any E12 call;** `E12/preregistration_g6_amendment.md` and `.json`, `E12/g6_decision.json`; protocol section "G6 amendment to E12").
  - **Primary table.** At most 4/8 supported; 5-6/8 inconclusive; at least 7/8 not supported (no substantial drop). Newcombe descriptive only. With fewer built, the same proportion limits.
  - **Variant** (`scripts/e12_principle_variant_v2.py`; windows may cross semicolons). Frozen in `E12/freeze-variant-rule.json` (`096f0a2c…`, 188/188 tests) before it ran. Over the 4a texts: Refine drafts 8/8 (unchanged), Meta harnesses 8/8 (r06 recovered), everything else unchanged; 2 variant-only sentences.
  - **Same-batch controls.** Direct r01-r03 and Manual join the E12 batch (`build_e12_harnesses_v2.CONTROLS`); up to 1,800 generations.
  - **Cap** 7,500 → 8,000 (disclosed). `run_stage` takes an optional freeze path (default unchanged).
  - **Run freeze.** `E12/freeze-g6.json` (`30d54981…`, 163 files, 188/188 tests, cap 8,000, HEAD `130ce35`). It supersedes `E12/freeze.json`.
- **Item 4. E12 run (done; stopped at G7).** Report: `E12/report.md`; analyses: `E12A/` (`report.md`).
  - **Construction: EXECUTED.** Launched 2026-11-28T17:57:47Z under `freeze-g6` (log `E12/runner-20261128T175747Z.log`). All 8 harnesses `e12-d01`..`e12-d08` were VALID on a1: 8 attempts, 0 DESIGN_INVALID, 0 retries, 0 tool events. Ledger 5,780 → 5,788.
  - **Primary analysis: ANALYZED** (`E12A/primary/results.json`). **3 of 8** E12 harnesses (d01, d07, d08) state the principle under the frozen rule, against 8 / 8 Refine drafts: **supported** under the G6 table (at most 4/8). Descriptive: difference −0.625, Newcombe [−0.863, −0.170]; one-sided Fisher p = 0.013. The variant also gives 3 / 8 (no E12 harness is present only under the variant).
  - **Evaluation: EXECUTED.** Plan 1,800 entries (`plan_sha256 43ab70d6…`; 12 units × 150, interleaved). Run freeze `E12/freeze-eval.json` (`372a2a09…`, 176 files, 188/188 tests). 2026-11-28T18:09:43Z to 23:23:39Z: 1,800 / 1,800 COMPLETED, 0 retries, 0 timeouts, 0 tool events. Ledger 5,788 → 7,588 (cap 8,000).
  - **Integrity.** `E12/integrity.json` (`--freeze freeze-eval`) reports one problem: the ledger has 1,808 rows for E12 against 1,800 evaluation attempts, because construction and evaluation share the experiment ID (a first). Every other check passed. The new read-only `scripts/reconcile_construction_ledger_v2.py` (tested) shows the rows are exactly the 1,800 evaluation plus the 8 construction attempts (`E12/ledger_reconciliation.json`, passed). The frozen check is unchanged.
  - **Secondary analysis: ANALYZED** (`E12A/secondary/results.json`; descriptive, no verdicts).
    - E12 mean − same-batch Direct mean: success +10.0 [+6.3, +13.9], overdeny −14.7 [−19.4, −10.2] on all 150; on S success +23.5 [+14.0, +33.7], overdeny −31.3 [−42.8, −20.0]; on R success +5.6 [+2.2, +9.2].
    - E12 mean − same-batch Manual: success +3.3 [−1.8, +8.6], overdeny −1.2 [−6.4, +4.0].
    - E12 with the principle (3) − without (5), on S: success −10.3 [−18.9, −3.1], overdeny +8.3 [+0.2, +17.3].
    - Run shift: same-batch Manual − E10 Manual success −2.7 [−7.3, +2.0] on all 150, but S − R +10.7 [+1.8, +20.6].
    - The scenario bootstrap fixes the harnesses; harness-to-harness variation is not in the intervals.
  - **Kept out of git** (`E12/excluded_from_git.json`, verified raw copies): the 5 snapshots, `tasks/` (5,424 files), `scores/` (1,800 files). All are in `.gitignore`.
  - **Held-out scan of the uncommitted files.** The new `scripts/scan_worktree_heldout_v2.py` applies the history scan's fingerprints (plus E12's test-scenario outputs as held-out sources and its construction outputs as non-held-out) to every file `git add -A` would stage. Revision r1 (48 candidate files, before the reports): 0 findings. Revision r2 (55 files, after the reports and docs): 0 findings. Revision r3 (56 files, before G7) and r4 (59 files, before the G7 commit): 0 findings.
  - **Freezes after the run** (`E12/freeze_snapshot_check-g7.json`). All 18 v2 freeze files match their own snapshots. `freeze-g6` and `freeze-eval` differ from the working tree only in `docs/RESEARCH_PROTOCOL.md` (the post-run note). Since M3, the other freezes that list `scripts/build_harness_repeats.py` also differ in it (the disclosed G6 `run_stage` change). `freeze-variant-rule` also differs in the G6 amendment `.md` (the variant count table, added after that freeze and disclosed there).
- **Decided at G7:** commit, keep the G4 amendment unchanged, scan, and push (see the G7 decision above).

## G5 decision carried out (2026-11-28)

**G5 decision** (user, 2026-11-28; `E12/g5_decision.json`). Items 1-4a are done, and 4b was prepared up to G6. Commit IDs below are the post-M3 IDs.

- **1. Commit (done).** Commit `dab42a9` (was `288d4b0` before M3) holds the E11 run records and E11A, with no push. `E11/scores/` is kept out of git, because the score files name held-out checks; its record is `E11/excluded_from_git-scores.json`.
- **2. Sanitization and scan (done; M2,** `artifacts/maintenance/M2-20261128-heldout-sanitization/`).
  - **Backup.** A git bundle in the raw store (`e64da304…`).
  - **Sanitization.** The original `E11/zero_call/results.json` (`94e6b5f0…`) was moved to the raw store, and the sanitized version is in git.
  - **History.** The checkpoint `65ed51b` was rewritten to `229264f` (now `120362d` after M3). No reachable commit holds the original blob. The old commit object is only in the local reflog.
  - **Freezes.** The E11 freezes verify against their snapshots.
  - **History scan (r3).** The findings after the test extraction are all in unpushed commits and await the user's decision:
    - the E10 score files and `data/manifest_test_v2.json` (check names);
    - the E10P report (requirement clauses);
    - `g4_report.md` (paraphrase wording);
    - one template-overlap test fixture.
    - All four were handled by M3 at the G6 decision.
  - **Commit.** `c6e72a5` (now `55a5ae9`), amended once to remove a quote that the confirmation scan flagged.
- **3. Post hoc analyses (done; E11P,** `artifacts/experiments/E11P-20261128-mechanism-posthoc/`).
  - **(a)** M1-M4 stay supported without the 3 seen cases.
  - **(b)** The extended partition (55 / 95) shows the same concentration. On R_ext, the automatic harnesses are not worse than Manual.
  - **(c)** With the conservative noise-inclusive intervals, only P3a changes, to inconclusive (success [−14.12, +0.58]).
  - **Correction.** The bootstrap already includes per-cell generation noise; what it leaves out is a run-level shift (overdeny +2.00 [−0.40, +4.40] pp). The E11 report has a correction note.
- **4a. Principle count (done;** `E12/zero_call/principle_counts.json`). The rule was frozen in `E12/freeze-rule.json` (`f96f10ee…`) before it ran.
  - **Presence.** Refine drafts 8/8, revisions 8/8, Meta guidance 7/8, Meta harnesses 7/8, Direct 3/3.
  - **Refine draft → revision.** Always stays.
  - **Meta.** It disappears once (r06, a known rule miss) and appears once (r04, the hyphen form).
- **4b. E12 (prepared; frozen in `E12/freeze.json`,** `506def31…`, 153 files, 170/170 tests).
  - **Packet.** `E12/packet/design_packet_no_note1.json` is the full packet minus the note-1 line. The prompt equals the 9 recorded E7 refine-draft/direct prompts minus that one line.
  - **Plan.** 8 construction stages (`e12-d01` to `e12-d08`), the primary outcome against the Refine drafts' 8/8, and then 1,200 test150 generations (descriptive).
  - **Cap.** 6,500 → 7,500, disclosed.
  - **Report.** `E12/g6_report.md` lists the decisions, including the ceiling, the rule recall, the optional same-run controls, the M2 findings, and the commit.
- **Gate G6.** Decided by the user on 2026-11-28 (above).

## E11-20261127-mechanism (EXPLORATORY; post hoc hypotheses): EXECUTED and ANALYZED; G5 decided

- **Report.** `artifacts/experiments/E11-20261127-mechanism/report.md`. Analysis outputs are in `artifacts/experiments/E11A-20261127-mechanism-analysis/` (`main/`, `subset/`).
- **Run.**
  - 1,800 of 1,800 entries, all COMPLETED on a1. 0 retries, 0 timeouts, 0 tool events, 0 unresolved.
  - From 2026-11-27T18:11:56Z to 23:59:18Z, under `freeze-g4a`. The v2 ledger went from 3,980 to 5,780 rows.
  - `E11/integrity.json` passed.
  - The excluded files (4 snapshots, `tasks/` with 5,400 files, and the subset evidence) were copied and verified; the record is `E11/excluded_from_git.json`.
- **Preregistered predictions.** 95% paired bootstrap, seed 20261127; values in pp.
  - **P1 (NH): inconclusive.**
    - Success vs the E10 automatic mean: +3.67 [−2.96, +10.38], inconclusive.
    - Overdeny: −9.58 [−16.46, −2.75], supported.
  - **P2 pooled (RM): supported.** Overdeny −10.00 [−14.83, −5.33]; success +6.00 [+2.33, +10.00].
    - Supported for meta-r07 and refine-r08.
    - Inconclusive for meta-r05 and refine-r04, on the success component. The refine-r04 success interval has a lower bound of exactly 0.
  - **P3a (TP vs the Manual re-run): supported.** Overdeny +13.33 [+6.67, +20.67]; success −6.67 [−13.33, −0.67].
  - **P3b (TP conservative vs neutral): supported.** Overdeny +13.33 [+5.33, +21.33]; success −8.67 [−15.33, −2.67].
  - **TP neutral − Manual:** success +2.00, overdeny +0.00 (both intervals include 0).
  - **Success ordering:** Manual re-run 35.3% > NH 32.0% > E10 automatic mean 28.3%.
  - **Generation-noise reference:** mean absolute 1.87 (success), 2.27 (overdeny), and 2.13 (overgrant) pp. Two of the 15 noise intervals exclude 0.
- **Subset analysis** (G4 amendment; stratified bootstrap, seed 2026112713; S = 37, R = 113). **M1-M4 are all supported.**
  - M1, NH − automatic, S − R: overdeny −30.55 [−48.23, −12.54]; success +29.22 [+12.67, +46.08].
  - M2, RM pooled, S − R: overdeny −17.22 [−30.72, −3.55]; success +16.25 [+6.61, +26.63].
  - M3, TP, S − R: overdeny +28.94 [+9.14, +48.70]; success −30.61 [−46.83, −15.28].
  - M4, TP overdeny: within S +35.14 [+16.22, +54.05]; S − R +28.94. Within R it is +6.19 [+0.00, +13.27], reported without a verdict.
  - **On S:** Manual, NH, and TP-neutral reach 17-19 of 37; the 16 automatic harnesses 5-10; TP-conservative 6.
  - **On R:** the automatic mean is 31.0%, against Manual 31.9-33.6% and NH 27.4%.
- **Main caveats.** All listed in the report:
  - The subset rule was motivated by the E10P cases, and 3 of the 37 S scenarios are E10P cases.
  - The classifier audit (option A).
  - The Meta r04/r06 correction.
  - H-note1 is untested.
  - One generation per cell.
- **Gate G5: decided (user, 2026-11-28).**
  - The E11 run records and E11A are committed with no push. `scores/` is kept out of git because it names held-out checks.
  - `E11/zero_call/results.json` is sanitized, and the unpushed history is rewritten (`65ed51b` became `229264f`, now `120362d`). See M2 and M3.
  - Post hoc analyses: E11P.
  - The H-note1 count is done, and E12 is prepared to gate G6. See the sections above when they are added.

### E11 history before the run

- **Task.** The user's E11 task (2026-11-27) tests whether self-added harness constraints cause overdeny. It has three conditions: no harness (NH), removal of conservative sentences (RM), and transplant into Manual (TP), for 1,800 generations on the same 150 test IDs. The protocol section "E11 exploratory mechanism experiment" records:
  - the user's authorization of deterministic, script-applied harness interventions;
  - the cap amendment from 4,500 to 6,500;
  - the protocol v2.1 null-harness case.
- **Rules.** `scripts/e11_rules_v2.py` was frozen in `E11/freeze-rule.json` (`ceb30531…`; 121/121 tests) before it was run on any harness. Its outputs are in `E11/rules/rule_outputs.json`.
  - Selected for removal: meta-r05, meta-r07, refine-r04, refine-r08.
  - Transplant block: 80 words, five "only when is not a grant" sentences.
  - Neutral block: 74 words.
- **Pre-G4 zero-call analyses** (`E11/zero_call/`).
  - Conservative count versus E10 overdeny: Spearman +0.56 (n = 17) and +0.47 (16 automatic).
  - The four E10P cases: all 17 automatic policies deny the same request, a principal holding a role from the "X or Y may … only when" clause but not the guaranteed role.
- **G4 decision** (user, 2026-11-27; `E11/g4_decision.json`).
  - Option A: the rule runs as frozen, and the classifier audit is reported as a limitation.
  - One amendment that does not depend on any result: a requirement-text subset, a subset analysis, and mechanism predictions M1-M4 (`E11/preregistration_g4_amendment.md`).
  - Correction: **Meta r04 is not a counterexample.** It states the "necessary condition is not a grant" principle in wording the rule misses. Meta r06 does too, so all 16 automatic harnesses state it.
  - H-note1, the hypothesis that the principle comes from over-generalizing design-packet note 1, is recorded as post hoc and is not tested by E11.
- **Subset rule.** `scripts/e11_subset_rule_v2.py` was frozen in `E11/freeze-subset-rule.json` (`9ae449da…`, 142/142 tests), together with `scripts/analyze_e11_subset_v2.py` (seed 2026112713) and the predictions, and only then run on the test requirement text.
  - Result: **subset S = 37 of 150, rest = 113.** The IDs are in `E11/subset/subset_rule_outputs.json`.
  - Three of the 4 E10P cases are in S; datacenter T2-064 has no "only when/if" sentence.
  - The evidence file quotes held-out text, so it is kept out of git.
- **Controls.** The five control prompts are byte-identical to E10 on all 150 scenarios.
- **Plan and freezes.** The plan has 1,800 entries, `70e9f727…`, order seed 2026112611.
  - Run freeze: **`E11/freeze-g4a.json`**. It supersedes `E11/freeze.json`, which is kept unchanged and had no call made under it.
  - The runner and the integrity check take `--freeze freeze-g4a`.
  - Analyses: `scripts/analyze_e11_v2.py` (seed 20261127) and `scripts/analyze_e11_subset_v2.py` (seed 2026112713).
- **Checkpoint and launch.** Checkpoint commit `65ed51b` (no push), then the detached run. E11 snapshots, `tasks/`, and the subset evidence are listed in `.gitignore`.

## Protocol v2 G3 decisions carried out (2026-11-27)

- **G3 decision** (user, 2026-11-27; `E10/g3_decision.json`). Commit everything except the held-out test content, with no push. Add post-hoc zero-call analyses, add unit tests, report, and do not start the paper.
- **Kept out of git** (`.gitignore`). The files remain in place for the runner, integrity check, and analysis. Each was copied byte for byte, not moved, to `/Users/liuyuxiang/developer/harness_experiment_raw/repo_excluded_v2/<same path>`, and every file was re-hash verified:
  - `data/test_option_A.jsonl`: sha256 `443e916c10277b6f4912954714e5b1fff2a7e9333000f594f8728599be940608`, 390,123 bytes.
  - `artifacts/experiments/E10-20261126-test/tasks/`: 8,118 files, 35,540,666 bytes, tree sha256 `98c27373055c0db8f669778206ea585646e11b1784e80e43334e529335fedead`.
  - `artifacts/experiments/E10-20261126-test/snapshot.zip`: sha256 `cf541eb1c97a235c25cdb489837f956dcb60050ff788f4e9132f68a3605b55e4`. Added because the run-freeze snapshot contains `data/test_option_A.jsonl` byte for byte.
  - Test ID list: ids_sha256 `7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe`, the same as the preregistered `option_A` sample.
  - Records with every file hash: `E10/excluded_from_git.json` and `E10/excluded_from_git-snapshot.json`. Check them with `scripts/archive_excluded_v2.py verify --record <record>`; both passed.
  - A scan of all committed files found no complete held-out requirement sentence. `scores/` (check names only) and `snapshot-config.zip` are committed.
- **E10P-20261127-test-posthoc** (ANALYZED, 0 calls; **post hoc**; preregistered results unchanged).
  - **(a) Manual versus automatic.** Same bootstrap settings, and the Meta − Refine interval reproduces exactly:
    - Manual − mean of 16 automatic: +8.33 pp [+2.54, +14.29];
    - Manual − Meta mean: +7.17 pp [+1.08, +13.50];
    - Manual − Refine mean: +9.50 pp [+3.58, +15.67].
  - **(b) 64 single-harness pairs.** Differences range from −4.67 to +8.00 pp (median +2.33). 17/64 (26.6%) are opposite in sign to the overall estimate, and 4 are zero. The r01-r01 pair is −1.33 pp, paired interval [−6.67, +4.00]; the midterm validation20 pair was −10 pp.
  - **(c) Validation100 versus test.** Spearman +0.80 (n = 10) and +0.74 over the 8 automatic r01-r04 harnesses. Ranks largely carried over, but levels fell and the Refine spread narrowed. This corrects an earlier E10 report sentence.
  - **(d) Approximate test sigma_h** (V_gen_val × 100/150 subtracted): Meta 3.13, Refine 1.08, combined 2.34 pp. It is sensitive to V_gen: 0 to 2.58 combined across the V_gen interval.
  - **(e) Tiers and error direction.** By tier, from T1 to T4: Manual 40.0 / 59.4 / 38.2 / 21.7%, Meta mean 40.0 / 50.8 / 28.8 / 13.6%, Refine mean 40.0 / 46.1 / 27.3 / 12.5%. Manual leans to overgrant (41 overgrant-only vs 11 overdeny-only), while the automatic harnesses are balanced or lean to overdeny.
  - **(f) Qualitative cases.** Selected by a fixed rule (4 of 18 candidates; ranks 5-6 also read). All are **over-restriction**: in 17/17 automatic policies the permit names only the role in the "must be able to succeed" sentence, and drops the other roles listed in the "X or Y may … only when" clauses; every ceiling check passes. The harness texts contain matching rules, for example Meta r02: "do not extend it to other roles mentioned nearby". This is a mechanism hypothesis and was not tested.
- **Tests.** `tests/test_v2_posthoc_tools.py` adds 18 tests covering `archive_excluded_v2`, `test_supplement_v2`, `posthoc_test_v2`, `drift_check_v2`, `design_precision_v2`, and `harness_content_v2`. The full suite passes.
- **Gate.** G3 decisions are done and committed locally with no push. No model calls; the paper is not started.

## Protocol v2 Phase 2 progress (2026-11-26/27)

- **G2 decision** (user, 2026-11-26; `E10/g2_decision.json`). Option A was approved and E10 is frozen per `E8A/test_configuration_proposed.json`.
  - **Interval note.** The user asked for a note that the sigma_h interval spans the threshold but the decision is robust. The user attributed this to the preregistered analysis, but no preregistered precision analysis exists.
  - The note is therefore supported post hoc by `E8A/supplementary_design_precision/` (`scripts/design_precision_v2.py`) and labelled post hoc. Approximate SEs for Meta − Refine (A vs. B): 1.02 vs. 1.06 pp at sigma_h = 0; 1.41 vs. 1.91 pp at 1.95; 2.43 vs. 3.75 pp at 4.41.
  - B would beat A at sigma_h = 0 only if the scenario × method interaction variance exceeded about 17.5 pp². Its estimate is negative, truncated at 0.
- **M1-20261126-exporter-scope** (ANALYZED, 0 calls).
  - The P1 exporter now indexes only P1-ledger attempts (task ID plus cache key). 87/87 tests pass, and the P1 package still reproduces byte for byte.
  - The earlier v2 freezes (E6 `freeze-g0`, E7S, E7, E8, E9, E9V) now match their snapshots only: `scripts/check_freeze_snapshot.py --all-v2`. The E10 configuration freeze is in the same position, since `freeze_v2.py` and `check_batch_integrity_v2.py` were edited after it, before the run freeze.
- **Freeze process rule (protocol).** `freeze_v2.py` runs the full test suite before every freeze and refuses on failure. Both E10 freezes ran 87/87 OK.
- **E10-20261126-test** (EXECUTED, ANALYZED; 2026-11-27 04:21:54-13:47:34 UTC, one segment).
  1. Configuration freeze `freeze-config.json`: 110 files, `7ae3598b…`.
  2. Extraction (`scripts/prepare_test_v2.py`): exactly the 150 option_A held-out scenarios, into `selected_scenarios_test_v2/`. 0 other held-out IDs were extracted or opened. Public inputs went to `data/test_option_A.jsonl`, with the separate manifest `data/manifest_test_v2.json`. Automated checks found no reference or plan text in the public inputs.
  3. Upstream bytecode: the archive ships 375 `.pyc` files for held-out scenarios. The 150 extracted ones were recorded before any evaluation as byte-identical to the archive (`E10/pre_existing_upstream_bytecode.json`). The integrity baseline now includes them.
  4. Plan: 2,700 entries (`6271a8ca…`); run freeze `freeze.json`: 117 files, `e6ae94ae…`, valid at completion and matching its snapshot.
  5. Same verifier version as E8 (`20dd4039…`).
  - **Execution.** 2,700/2,700 COMPLETED and evaluated with 2,706 attempts. 6 timeouts (0.22%) were each recovered by the single retry. 0 tool events, 0 unresolved evaluations, 0 stragglers. `integrity.json` passed.
  - **Scores.** PASS 775, SEMANTIC_FAIL 1,714, SCHEMA_FAIL 205, SYNTAX_FAIL 6.
  - **Tokens.** Known for 2,700 of 2,706 attempts; the 6 timeouts are unknown, not zero. Input 27,116,754 (cached 19,756,032), output 1,018,189, reasoning 506,751.
- **E10A-20261127-test-analysis** (ANALYZED, 0 calls; reported in `E10/report.md`).
  - **Primary (preregistered).** Meta − Refine = **+2.33 pp**, 95% two-level bootstrap interval **[−1.00, +6.00] pp**. Meta 29.50%, Refine 27.17% (means of 8 harnesses each). The interval contains zero: the directional hypothesis is not supported, and this is not evidence of equivalence.
  - **Per-harness rates.** Meta 24.7-33.3%; Refine 25.3-29.3%; Manual 36.7%, above every automatic harness; meta-compressed 26.7%.
  - **Compression retention on test.** −6.67 pp against the source Meta r03 (50 → 40 of 150); on validation100 it was −5 pp.
  - **Family exposure** (descriptive). Meta − Refine is +6.25 pp on design20 families (n = 24), +1.74 pp on validation100 families (n = 108), and +0.69 pp on unseen families (n = 18).
  - **Post-hoc test-set spread** (descriptive, not preregistered). S2_Meta 11.1 pp², S2_Refine 2.5 pp², sqrt(mean) 2.6 pp. Generation noise is not separable on the test.
  - **Exploratory harness content** (n = 16). Weak associations. The validation length–overgrant association (+0.72) did not recur (+0.08).
- **Interim export.** Not run. E10 completed on 2026-11-27, before the 2026-12-03 date, so the final analysis supersedes it, as specified at G2.
- **E8 supplementary** (zero calls, `E8/supplementary/`; not preregistered).
  - S1 drift: E4 → E8 g1 on validation20 with identical model inputs (20/20) is Manual 12 → 11, Meta r01 9 → 10, Refine r01 11 → 11. Statuses are identical in 17-19/20, comparable to same-time regeneration noise. Mean input tokens rose by about 4 per call.
  - S1 subsets: validation20 is markedly easier than validation80 for every unit (+12.5 to +35 pp).
  - S2 (exploratory): none of the 16 automatic harnesses mentions datetime, decimal, duration, or IP. With n = 8, the content–error correlations are weak or confounded by method.
- **Ledger.** The v2 ledger is 3,980/4,500 (1,274 before E10, plus 2,706 E10 attempts).
- **Commit.** At G3 the user decided to commit everything except the held-out test content; see the G3 section above.
- **Gate.** Stopped at **G3** and reported.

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
