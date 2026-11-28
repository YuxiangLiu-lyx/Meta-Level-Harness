# M2-20261128-heldout-sanitization: remove held-out fragments from history and scan all history (zero model calls)

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.**

- **Scope.** Maintenance only: 0 model calls and 0 solver runs.
- **Mandate.** The user's G5 decision (2026-11-28), item 2. In order:
  1. back up the repository;
  2. move the original `E11/zero_call/results.json` to the raw store, with a hash record;
  3. replace it in git by a sanitized version;
  4. rewrite the unpushed history non-interactively;
  5. scan every tracked file in all history for held-out content, and report.
- **Push.** Nothing was pushed. The user confirms before any push.

## 1. Backup

- **File.** `harness_experiment_raw/repo_backups_v2/harness_experiment-all-20261128T062835Z.bundle`, created with `git bundle create … --all` before any rewrite.
  - sha256 `e64da30423c89279ff7985f95c2abb1707adf8e78eb041c733c83da0cc9ec0e0`; 11,294,373 bytes.
- **Refs.** `refs/heads/main` = `65ed51b8b6ca…` (the pre-rewrite checkpoint) and `refs/remotes/origin/main` = `d71f6060b659…`.
- **Check.** `git bundle verify` reported a complete history.
- **Contents.** The bundle holds the original fragments by design. It stays in the raw store, outside git.

## 2. Sanitization of `E11/zero_call/results.json`

- **Tool.** `scripts/sanitize_heldout_v2.py apply --kind e11_zero_call`, tested in `tests/test_v2_sanitize.py`. The record is `zero_call_record.json`.
- **Original.** sha256 `94e6b5f0…`, 80,303 bytes, git blob `f9382204…`.
  - This is the hash listed for the file in `E11/freeze.json`, `freeze-subset-rule.json`, and `freeze-g4a.json`.
  - It was copied byte for byte to `harness_experiment_raw/repo_excluded_v2/artifacts/experiments/E11-20261127-mechanism/zero_call/results.json` and re-hash verified. The repository copy was then overwritten by the sanitized version.
- **Sanitized version.** sha256 `23e370a0…`, 39,378 bytes, git blob `e39dafa4…`. It holds only:
  - scenario IDs, harness names, labels, and rule pattern IDs;
  - counts and statuses;
  - SHA-256 hashes.
- **What was removed.**
  - **Part b denied requests:** check name, principal, principal entity, and context. Each is replaced by a per-row count and a per-case `case_sha256`.
  - **Part b harness sentence texts.** Each is replaced by `text_sha256`. These texts are harness text, not held-out content, but they are removed to follow "IDs, counts, and hashes only".
  - **Kept:** part a, which holds counts and correlations only.
- **Hashing.** Only whole objects are hashed, never single short fragments, so no hash can be reversed by guessing a role or attribute name.
- **Fail closed.** The sanitizer stops on any key it does not know.
- **Verification.** `sanitize_heldout_v2.py verify --record artifacts/maintenance/M2-20261128-heldout-sanitization/zero_call_record.json` passed. It re-hashes both copies and rebuilds the sanitized file from the external original byte for byte.

### History rewrite

- **Rewrite.** Commit `65ed51b` was the only commit that contained the file. At that point it was HEAD, so it was rewritten non-interactively:
  - `git add <file>` then `git commit --amend -F <message>`;
  - the original message was kept, with a history note added.
- **Result.** `65ed51b` became **`229264f`**. Their trees differ only in this file.
- **Check.** No commit reachable from any ref contains the original blob:
  - `git rev-list --all --objects` finds 0 objects equal to `f9382204…`;
  - the only reachable commit with that path is `229264f`, at blob `e39dafa4…`.
- **What remains locally.** The old commit object `65ed51b` is still referenced by the local reflog (`HEAD@{1}`). It is not reachable from any branch or remote-tracking ref, so a push does not send it.
  - It can be removed with `git reflog expire --expire=now --all && git gc --prune=now`. That was not done, because it was not requested; the bundle keeps a copy either way.
- **Later commit.** The E11 run-record commit (`288d4b0`) was made after the rewrite, so its tree has the sanitized blob.
- **The M2 commit itself was amended once.** No other commit came between.
  - **Why.** Its first version (`8110d07`, local reflog only) quoted the subset test fixture sentence in this report. A confirmation scan after the commit flagged it (3 requirement 8-grams).
  - **Fix.** The quote was replaced by a pointer, the commit was amended, and the confirmation scan was run again (section 3).

### Freezes

- `E11/freeze.json`, `freeze-subset-rule.json`, and `freeze-g4a.json` list the original hash. **Their working-tree check now fails on this one file.** A cache re-run of E11, or a new `check_batch_integrity_v2.py` run, would stop at the freeze check.
- All four E11 freezes still verify against their own snapshots. `scripts/check_freeze_snapshot.py` gives `all_snapshots_match: true` (`freeze_snapshot_check.json`).
  - **For `freeze-g4a`,** the only working-tree difference is `zero_call/results.json`.
  - **The snapshots** hold the original file. They are kept out of git, with verified raw-store copies (`E11/excluded_from_git.json`).
- The saved E11 integrity report (`E11/integrity.json`, which passed) was written before the sanitization.

### Also kept out of git at the G5 decision

`E11/scores/` (1,800 files) was not committed: every score file names the held-out verification-plan checks. It was copied to the raw store; the record is `E11/excluded_from_git-scores.json`. See section 3 for the E10 score files, which are already in history.

## 3. History-wide held-out scan

**Tool.** `scripts/scan_heldout_v2.py`, tested in `tests/test_v2_scan_heldout.py`.

- **What it scans.** Every blob reachable from every ref: 11 commits, 9,684 blobs, 3 commits pushed to `origin/main`. It also scans every commit message.
- **What it scans for.** Fingerprints from the 150 opened test scenarios, of eight kinds:
  - requirement text;
  - schema text;
  - reference-policy text;
  - verification-plan text;
  - check names;
  - E10 and E11 counterexamples;
  - E10 and E11 model-generated test policies;
  - distinctive identifiers.
- **Exclusions.** Every feature that also occurs in any non-held-out source is dropped. The non-held-out sources are the design and validation scenarios and their materials, and every saved v1 and v2 non-test model and verifier output.
- **Not covered.** The 225 unused held-out scenarios stay closed. They were not read, so they are not fingerprinted.
- **What is written where.**
  - The repository report holds paths, commits, kinds, and counts, with no matched text.
  - The matched features are in the raw store: `harness_experiment_raw/maintenance_v2/M2-20261128-heldout-sanitization/heldout_scan_evidence-r3.json`, sha256 `8f668b4c…`.

**Revisions.** All are kept; **r3 is authoritative**.

- **`heldout_scan.json` (r1).** Exclusions per kind only. It gave 3,796 paths, mostly design and validation materials overlapping test text across kinds.
- **`heldout_scan-r2.json` (r2).** Pooled exclusions across kinds, plus the v1 raw outputs. It gave 2,531 paths. Two problems remained:
  - escaped and unescaped JSON copies did not give the same features;
  - the pre-extraction flag was too strict.
- **`heldout_scan-r3.json` (r3).** Both problems fixed. **2,497 paths.**

### Results (r3)

**Committed after the test extraction (all in unpushed commits):**

| Path | Kinds (distinct features) | Test scenarios | Commits |
| --- | --- | ---: | --- |
| `artifacts/experiments/E10-20261126-test/scores/*/score.json` (2,489 of 2,700 files) | check names (each also counted as an identifier) | ≤ 2 per file | `79a50d3`, `229264f`, `288d4b0` |
| `data/manifest_test_v2.json` | 1,153 check names (the reference file names in `files`) | 150 | same |
| `artifacts/experiments/E10P-20261127-test-posthoc/report.md` | 13 requirement 8-grams, 5 verification-plan 6-grams, 3 check names | 7 | same |
| `artifacts/experiments/E11-20261127-mechanism/g4_report.md` | 4 verification-plan 6-grams (section 6(b), the denied-request descriptions) | 2 | `229264f`, `288d4b0` |
| `tests/test_v2_e11_subset.py` | 3 requirement 8-grams (one fixture sentence) | 1 | `229264f`, `288d4b0` |

- **The E10P report** quotes requirement clauses of the E10P qualitative cases and names three checks.
- **The `g4_report.md` matches** come from the denied-request paraphrases, which overlap the wording of two test plans.
- **The subset-rule test fixture.** Its success sentence (`tests/test_v2_e11_subset.py`, `SCENARIO`, last sentence; not quoted here, so that this report holds no matching text) shares three word 8-grams with one test scenario.
  - The fixture follows the design20 template, `document_management-editDocument-T3-006`, together with the common "… must be able to succeed" template.
  - The session record shows that test text exposure before the fixture was written was limited to the four E10P cases, which do not include this scenario.
  - So this is most likely template overlap, but its origin cannot be proven from the files.

**Committed before the test extraction (pushed; overlap, not opened test content):**

- The P1 review bundle: three `review_bundle/raw/verifier/*` files and `review_bundle.zip`. They give 5-7 generated-policy 6-grams, from one scenario family.
- These blobs predate the test extraction (G2, 2026-11-26), so they cannot hold opened test content. The matches are text shared across scenario families.

**Clean.**

- **Confirmation after the M2 commit.** A re-scan of the history including the amended M2 commit finds the same 2,497 paths, and no new path. Its evidence is in the raw store, next to the r3 evidence.
- No commit message has a match.
- No other blob matches, including `E11/zero_call/results.json`, the E11 and E11A records, and the docs.

**Partly scanned.** Three PDFs (`harness_design_proposal.pdf`, `midway_report.pdf`, and `reports/midterm/main.pdf`) were scanned through their decompressed streams only.

- All three are in pushed, pre-extraction history.
- The LaTeX sources of `reports/midterm/main.pdf` are tracked and were fully scanned.

### What the scan cannot show

- **Paraphrase.** Content restated in other words is not detected unless it keeps a word 8-gram, an identifier 6-gram, or a distinctive identifier. Examples are the case descriptions in STATE.md, EXPERIMENT_LOG.md, and E10P/E11 prose, and short role names.
- **Short fragments.** Common-word role values below the 8-gram length are also not detected.
- **The 225 closed held-out scenarios** are not covered.

## Decisions for the user (nothing changed for these)

1. **Before any push.** The unpushed history (`be9c225` through `288d4b0`) still contains:
   - check names, in the E10 score files and in `data/manifest_test_v2.json`;
   - quoted requirement clauses and check names, in the E10P report;
   - paraphrase-derived plan wording, in `g4_report.md`;
   - one template-overlap fixture sentence.

   The options per item are:
   - leave it (it is evaluation metadata);
   - sanitize the file and rewrite history the same way as here;
   - keep the file out of git with a raw-store copy.

   `g4_report.md` and the subset test are frozen files: changing them would add more freezes that verify only against their snapshots.
2. **Whether to prune the local reflog** so that the pre-rewrite commit `65ed51b` is gone from the local object store. The bundle keeps it either way.

## Reproduction

```bash
cd /Users/liuyuxiang/developer/harness_experiment
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts
PY="/opt/homebrew/bin/python3.13 -B"
git bundle verify /Users/liuyuxiang/developer/harness_experiment_raw/repo_backups_v2/harness_experiment-all-20261128T062835Z.bundle
$PY scripts/sanitize_heldout_v2.py verify --record artifacts/maintenance/M2-20261128-heldout-sanitization/zero_call_record.json
$PY scripts/check_freeze_snapshot.py --freeze artifacts/experiments/E11-20261127-mechanism/freeze-g4a.json --output <new file>
$PY scripts/scan_heldout_v2.py --output <new repo-relative JSON> --evidence <new raw-store JSON>
```
