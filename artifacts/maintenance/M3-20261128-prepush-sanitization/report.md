# M3-20261128-prepush-sanitization: remove the remaining held-out content from unpushed history (zero model calls)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.**

- **Scope.** Maintenance only: 0 model calls and 0 solver runs.
- **Mandate.** The user's G6 decision (2026-11-28), item 5. The M2 history scan (`artifacts/maintenance/M2-20261128-heldout-sanitization/`, r3) found held-out content in unpushed commits; the user chose for each finding:
  - **E10 score files and `data/manifest_test_v2.json` (check names).** Move them to the raw store; keep only hashes and counts in the repository.
  - **E10P report and `g4_report.md` (requirement sentences and close paraphrases).** Replace them with abstract descriptions of role categories and sentence structure, referring to scenarios by ID.
  - **The subset-rule test fixture.** Replace it with obviously fictional text.
  - **History.** Back up with a git bundle first. Rewrite the unpushed history so that no commit contains any of the above. Then scan all history again and report.
  - **Reflog.** No need to prune it.
- **Order.** Item 6 of the same decision: the E11P and E12 preparation were committed first (`6ed13f1`, now `75274ef`), then this cleanup was done, before any E12 freeze or call.
- **Push.** Nothing was pushed.

## 1. Backup

- **Bundle.** `harness_experiment_raw/repo_backups_v2/harness_experiment-all-20261128T174441Z.bundle`, made with `git bundle create … --all` before any change.
  - sha256 `448e9d0f5f91672b174ba3b1c6a0e1cecad258c1570ebd6c41e73cbfe2cae7a7`; 12,237,235 bytes.
  - Refs: `refs/heads/main` = `6ed13f1104382e205b11a11e2f90cc72e910230c` and `refs/remotes/origin/main` = `d71f6060b659b6f4ee953ef4560bdfd1a87ebda8`.
  - `git bundle verify` reported a complete history.
- **Holds the originals by design.** The bundle stays in the raw store, outside git. The M2 bundle (`e64da304…`) is kept as well.

## 2. Files kept out of git (record `excluded_from_git.json`)

Both were copied byte for byte to `harness_experiment_raw/repo_excluded_v2/<same path>` with `scripts/archive_excluded_v2.py copy`, and re-hash verified. The repository copies stay in place, ignored by git, because the runner, the integrity check, and the analyses read them; they are byte-identical to the frozen versions.

| Path | Files | Bytes | Tree sha256 |
| --- | ---: | ---: | --- |
| `artifacts/experiments/E10-20261126-test/scores/` | 2,700 | 9,240,171 | `31388e46a222…` |
| `data/manifest_test_v2.json` | 1 | 336,205 | `8e1255811484…` (file sha256 `6d1b531325ea…`) |

- **The manifest.** It has 150 records with 1,783 file entries: 1,183 reference files, whose names are the check names, and 150 each of `candidate.cedar`, `intent.md`, `schema.cedarschema`, and `verification_plan.py`. Its git blob was `cae86282…`.
- **The record** lists every file with its sha256 and size. It holds no check names: the score files are named by task ID.
- **`.gitignore`** lists both paths, with a pointer to the record.

## 3. Texts replaced by sanitized versions (record `text_replacements.json`)

`scripts/prepush_cleanup_v2.py replace-text` copied each original byte for byte to the raw store (`repo_excluded_v2/<same path>`), re-hashed the copy, and then wrote the sanitized version over the repository file. Each file had exactly one version in history.

| Path | Original blob | Sanitized blob | What changed |
| --- | --- | --- | --- |
| `artifacts/experiments/E10P-20261127-test-posthoc/report.md` | `afb70088…` | `861a738e…` | Section (f): the case table, the four case descriptions, and the two extra cases |
| `artifacts/experiments/E11-20261127-mechanism/g4_report.md` | `efa52b2f…` | `5e43fec3…` | The section 6(b) table of denied requests |
| `tests/test_v2_e11_subset.py` | `b79a0be3…` | `c7e0cd6d…` | The fixture and the role examples |

- **The two reports.**
  - **What was removed:** requirement quotes and paraphrases, role and attribute names, condition values, generated-policy fragments, and three check names.
  - **What replaced it:** role categories and condition types. Role A is the role named in the success guarantee; roles B and C are the other roles in the same or-list. Conditions are described by type, such as an attribute comparison, a request-context condition, a resource-status condition, a time window, or an assignment relation.
  - **What is unchanged:** every number, verdict, and finding. Each sanitized report carries a note saying so.
  - **Kept:** harness text and design-packet text, which are not held-out content.
- **The test.** The fixture is now a fictional "cloud tower" domain with wizards, apprentices, gargoyles, and moon clerks. The other role examples in the file (vocabulary, longest-match, and or-list tests) are fictional too. Every assertion tests the same rule behaviour, and the 16 tests pass. The generic single-word morphology examples (such as "officers" → "officer") are kept.
- **Not changed:** `E11/preregistration_g4_amendment.md` names one role, "supervisory officer", as the example of the longest-match rule. It is a frozen preregistration record, the user's decision does not list it, and the scan does not flag it. It is reported here for the user.
  - **User's decision at G7 (2026-11-28; `E12/g7_decision.json`, item 2).** Known; a generic job title; below the fingerprint threshold; assessed and kept; history not rewritten.

## 4. History rewrite (record `history_rewrite.json`)

**Tool.** `scripts/prepush_cleanup_v2.py rewrite`, tested in `tests/test_v2_prepush_cleanup.py` on temporary repositories (6 tests).

- It replays every commit in `origin/main..HEAD` onto `origin/main`. It requires linear history and refuses commits with unsupported headers, such as signatures.
- **Changes.** It removes the two kept-out paths from every tree. It replaces the three texts by their sanitized blobs where a commit holds the recorded original blob, and it stops on any other blob at those paths.
- **Metadata.** Each commit object is rebuilt from its raw bytes. Author, committer, dates, and message are kept, and a history note naming the original commit is added to each commit whose tree changed. Commits with an unchanged tree and parent keep their IDs; this is asserted.
- **Ref update.** `refs/heads/main` was moved with a compare-and-swap on the old ID, and the index was reset to the new HEAD. The working tree was not touched.
- **Dry run first.** A dry run (record `harness_experiment_raw/maintenance_v2/M3-dryrun.json`) gave the same plan.

| Old commit | New commit | Tree changed | Subject |
| --- | --- | --- | --- |
| `be9c225` | `be9c225` | no | Add midterm R2 baseline before protocol v2 |
| `86f5d85` | `86f5d85` | no | Record raw store migration (M0) |
| `33c7744` | `33c7744` | no | Phase 0 infrastructure (E6) |
| `ae4cf94` | `ae4cf94` | no | Phase 1 checkpoint at G1 |
| `65fd727` | `65fd727` | no | Phase 1 complete (G2) |
| `79a50d3` | **`9620e35`** | yes | Phase 2: E10 test, analysis, G3 post hoc |
| `229264f` | **`120362d`** | yes | E11 checkpoint at G4 |
| `288d4b0` | **`dab42a9`** | yes | E11 run and E11A (G5 checkpoint) |
| `c6e72a5` | **`55a5ae9`** | yes | M2 sanitization and scan |
| `6ed13f1` | **`75274ef`** | yes | E11P and E12 preparation (G6 checkpoint) |

- **The diff check.** Each changed commit differs from its original only in the removed paths and the three texts. Between the old and new HEAD that is 2,700 score files, the manifest, and the three texts. `git fsck` reports no problem.
- **Removed blobs.** 2,704 blob IDs: 2,700 score files, the manifest, and the three original texts. **None of them is reachable from any ref** (`git rev-list --objects --all`).
- **What remains locally.** The old commits are referenced only by the local reflog, which is not pruned, as the user decided. A push does not send them.
- **Commit IDs in earlier documents.** Earlier reports, freeze metadata (`git_head_at_freeze`), and the M2 report name the old IDs. The table above maps them. Those files are not edited.

## 5. Freezes after the cleanup (`freeze_snapshot_check.json`)

`scripts/check_freeze_snapshot.py --all-v2` was run before and after the cleanup. **All 15 v2 freezes still match their own snapshots.**

The cleanup adds working-tree differences to four freezes only:

| Freeze | Files that now differ because of M3 | Already different before M3 |
| --- | --- | ---: |
| `E11/freeze-g4a.json` (the E11 run freeze) | `g4_report.md`, `tests/test_v2_e11_subset.py` | 6 |
| `E11/freeze-subset-rule.json` | `tests/test_v2_e11_subset.py` | 7 |
| `E12/freeze-rule.json` | `tests/test_v2_e11_subset.py` | 5 |
| `E12/freeze.json` (the G6 run freeze; no call was made under it) | `tests/test_v2_e11_subset.py` | 0 |

- **The other 11 v2 freezes** were already different from the working tree before M3, through earlier disclosed changes such as the cap amendments. M3 adds nothing to them.
- **The kept-out files.** They stay byte-identical on disk, so no freeze is affected on this machine. Seven freezes list `data/manifest_test_v2.json` (E10 `freeze.json`, all four E11 freezes, and both E12 freezes), and none lists a score file. A fresh clone would lack the manifest, as it already lacks `data/test_option_A.jsonl`. Those freezes would then verify only against their snapshots, together with the raw-store copies.
- **The snapshots** of E10, E11, and E12 are kept out of git and are on disk. E10 and E11 snapshots have verified raw-store copies; the E12 snapshots will be archived at the end of E12.

## 6. History scan after the rewrite (`heldout_scan.json`)

The same tool and fingerprints as M2 r3 (`scripts/scan_heldout_v2.py`): every blob reachable from every ref (13 commits, 7,025 blobs, 3 pushed commits) and every commit message. The matched features are in the raw store (`harness_experiment_raw/maintenance_v2/M3-20261128-prepush-sanitization/heldout_scan_evidence.json`).

- **4 paths have findings, down from 2,497.** All four are the known P1 review bundle paths in pushed, pre-extraction history: `review_bundle.zip` and three `review_bundle/raw/verifier/*` files, with 2-5 generated-policy 6-grams from one scenario family. As in M2, they predate the test extraction, so they cannot hold opened test content.
- **No finding after the test extraction.** None in the E10 or E11 records, the sanitized reports, the test, the docs, or any commit message.
- **Partly scanned:** the same three PDFs as in M2, all pre-extraction.
- **What the scan cannot show** is unchanged from M2: loose paraphrase, fragments shorter than the features, and the 225 closed held-out scenarios.
- **The M3 commit itself** is scanned by a confirmation scan after it is made. Its result is reported to the user and kept next to this report.

## Reproduction

```bash
cd /Users/liuyuxiang/developer/harness_experiment
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts
PY="/opt/homebrew/bin/python3.13 -B"
git bundle verify /Users/liuyuxiang/developer/harness_experiment_raw/repo_backups_v2/harness_experiment-all-20261128T174441Z.bundle
$PY scripts/archive_excluded_v2.py verify --record artifacts/maintenance/M3-20261128-prepush-sanitization/excluded_from_git.json
$PY scripts/prepush_cleanup_v2.py verify-text --record artifacts/maintenance/M3-20261128-prepush-sanitization/text_replacements.json
$PY scripts/check_freeze_snapshot.py --all-v2 --output <new file>
$PY scripts/scan_heldout_v2.py --output <new repo-relative JSON> --evidence <new raw-store JSON>
$PY -m unittest tests.test_v2_prepush_cleanup tests.test_v2_e11_subset
```
