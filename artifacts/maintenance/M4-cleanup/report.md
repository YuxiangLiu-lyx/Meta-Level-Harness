# M4: repository cleanup (2026-12-01)

**Status.** IMPLEMENTED, TESTED, EXECUTED, ANALYZED. This is maintenance: 0 model calls, 0 solver runs on new inputs, no held-out content opened.

**Where.** Branch `cleanup`, made from `538cbe2`. Not committed.

**Goal.** Make the repository easier for a human reader without changing the scientific record. Every number, result, decision, deviation, and limitation that existed before must still be findable.

## Rules followed

- **Untouched.** Nothing under these paths was edited or deleted:
  - `artifacts/experiments/`, `artifacts/analysis_revisions/`, `artifacts/posthoc/`, and the existing `artifacts/maintenance/` reports;
  - freezes, snapshots, ledgers, `data/`, `configs/`, and the external raw store.
- **P2 files.** The pending P2 files were left exactly as they were.
- **The protocol.** The frozen sections of `docs/RESEARCH_PROTOCOL.md` are unchanged. A reader's guide was added above them.
- **Byte-identical code.** Code whose bytes matter was kept byte-identical. The reasons:
  - `src/harness_lab/verifier.py` and `verifier_v2.py` hash their own source into the verifier version.
  - `src/harness_lab/backend.py`, `protocol.py`, `verifier.py`, and `__init__.py` are byte-identical to the v1 freezes, and `freeze_v2.py` records them as unchanged v1 modules.
  - The frozen rules (`scripts/e11_rules_v2.py`, `e11_subset_rule_v2.py`, `e12_principle_rule_v2.py`, `e12_principle_variant_v2.py`) either check their own hash against a freeze, or are pinned by `e13_subset_v2.py` and the E13 analysis.
  - `scripts/review_offline.py` is copied byte for byte into the P1 review bundle by `export_review_bundle.py`.
  - The other first-round and P1 scripts (`analyze.py`, `prepare_data.py`, `run_policies.py`, `evidence_package.py`, and the P1 tools) are byte-identical to their snapshots.

## Part A: code

### Usage map

The code was classified with three static checks:

- a Python `ast` map of imports and attribute uses across `scripts/`, `src/`, and `tests/`;
- a full-text search for every top-level name;
- a search for every `scripts/<name>.py` path in docs, reports, configs, shell scripts, and freeze manifests.

Results:

- **used:** imported by a needed script or test, or a documented entry point;
- **archival:** only needed to re-run a finished experiment, and present in that experiment's snapshot;
- **dead:** reachable from nothing.

No module, script, function, class, or module-level constant was dead: every top-level definition is referenced somewhere. The dead items were unused imports only.

### Deleted (dead)

| Item | File | Why it is dead |
| --- | --- | --- |
| `import statistics` | `scripts/analyze_e11_posthoc_v2.py` | Name never used in the module and not accessed through the module by any importer |
| `import math` | `scripts/analyze_e11_v2.py` | Same |
| `from pathlib import Path` | `scripts/build_e12_harnesses_v2.py` | Same |
| `from pathlib import Path` | `scripts/build_harness_repeats.py` | Same |
| `from pathlib import Path` | `scripts/e12_packet_v2.py` | Same |
| `import json` | `src/harness_lab/runner_v2.py` | Same |
| `import json` | `tests/test_v2_prepush_cleanup.py` | Same |
| `set_mode` in `from v2_fakes import …` | `tests/test_v2_runner.py` | Same |
| `import shutil` | `tests/test_v2_verifier.py` | Same |

No test was deleted, because no tested code was deleted.

### Moved (archival)

Seven scripts moved to `scripts/archive/` with `git mv`. Each one meets all of these conditions:

- no script or test imports it or calls it by path;
- it has no `__file__`-relative paths, no imports of sibling scripts, and no self-path strings, so moving it changes nothing about how it runs;
- it is byte-identical to its copy in the experiment snapshots (E3, E6, E7S, and every later snapshot);
- `docs/RESEARCH_PROTOCOL.md` does not cite it.

`scripts/archive/README.md` has one line for each script.

| Script | Ran for | Classification |
| --- | --- | --- |
| `smoke.py` | E0 diagnostics (calls the model) | archival |
| `sanity.py` | E1 verifier controls | archival |
| `build_harnesses.py` | E3 design stages (calls the model) | archival |
| `continue_independent_design.py` | E3 Refine stages after the Meta timeout (calls the model) | archival |
| `prepare_test_samples.py` | E6 test-sample preregistration (IDs only) | archival |
| `record_environment_v2.py` | E6 runtime record | archival |
| `smoke_v2.py` | E7S smoke calls (calls the model) | archival |

Some archival scripts were not moved, each for a stated reason:

| Scripts | Reason |
| --- | --- |
| `run_policies.py`, `recover_construction.py`, `finalize_construction.py`, `evidence_package.py`, `build_posthoc_materials.py`, `compress_harness_v2.py`, `e11_zero_call_v2.py`, `variance_intervals_v2.py` | They import a sibling script, use `__file__`, or are named by path in a remaining script (`finalize_construction.py` freezes `scripts/run_policies.py`). Moving them would need code changes. |
| `sanity_v2.py` | Writes its own path into its output |
| `prepare_validation80.py` | Cited in the frozen protocol |
| `prepare_data.py` | Cited as the procedure in `data/` and in `src/harness_lab/data_v2.py` |

### Docstrings and comments

The docstrings and `#` comments of 62 Python files were rewritten: 7 in `src/`, 40 in `scripts/`, and 15 in `tests/`. Four parallel helper agents did the edits under one written brief. Removed:

- development-history narration: gate names, dates, who asked for what;
- restated preregistration text, verdict tables, and experiment results;
- restatements of the code.

Each removed specification now has a one-line pointer to the file that holds it (a preregistration, report, or protocol section). Before removing a number, decision, or deviation, each agent confirmed that it is recorded in a report, preregistration, decision file, or the protocol.

Kept:

- usage lines;
- what each script reads and writes;
- refusal behavior;
- held-out safety rules;
- the non-obvious reasons.

`analyze_e11_posthoc_v2.py` keeps its full method text, because its saved output says "see module docstring".

**Check.** `astcheck.py` (in `tools/`) parses each file before and after, removes the docstrings, and compares the syntax trees. Comments are not in the tree. All 62 rewritten files compare equal, and the other 45 Python files are byte-identical. Apart from the 9 deleted imports and the 7 moves, no code, constant, string literal, prompt, or output label changed. `scripts/launch_v2.sh` is unchanged.

One side effect: most scripts use the module docstring as their `--help` text, so `--help` output is shorter.

### Kept, with reasons (pending your decision)

| Item | Reason |
| --- | --- |
| Unused imports in `scripts/analyze.py` (`Counter`, `paired_counts`) and `scripts/prepare_data.py` (`hashlib`) | Both files are byte-identical to the first-round snapshots. Editing them breaks that equality for a cosmetic gain. |
| Unused imports in `scripts/e11_rules_v2.py` (`Path`) and `scripts/e12_principle_rule_v2.py` (`re`) | Frozen rule files. `e12_principle_rule_v2.py` checks its own hash against its freeze. |
| Unused parameter `base` of `prepare_test_v2.check_configuration` | Public helper with 5 call sites, 4 of them in tests. Removing it changes a signature in the E10 extraction code. |
| Unused parameter `path` of `scan_heldout_v2.blob_texts` | Shared by the history and worktree scanners and their tests (7 call sites). |
| Gate names in string literals, test names, and output labels (for example `superseded_g5_interval_verdict`, `test_g8_approval_required`) | Changing them changes output or test identity. |
| Held-out scan: 2 findings of one generic Cedar 6-gram (an E1 control line) in `scripts/archive/sanity.py` and `scripts/sanity_v2.py` (see Verification) | The line has been in pushed history since 2026-11-11. Hiding the finding would mean reverting the move and the docstring edit, which would only take the files out of the scan's candidate set. Accept it as a known false positive, or decide otherwise. |
| Two tests in `tests/test_v2_ledger_reconciliation.py` error in a clone that has the raw store but not the gitignored E12 records | Pre-existing; fixing it would change test logic. |
| Empty untracked directory `reports/midterm 2/` | Not in git and not created by M4. Left for you to delete or keep. |

## Part B: documents

| Document | Change |
| --- | --- |
| `README.md` | Rewritten (2,251 → 1,403 words). It has a summary, a results table with every number linked to its report, the study design, a repository map, reproduction, limitations, and AI use. |
| `docs/STATE.md` | Rewritten as a short current-status page (7,783 → about 400 words). The previous page is kept verbatim in `docs/archive/STATE-history-to-2026-12-01.md`. |
| `docs/EXPERIMENT_LOG.md` | A 10-row summary table added at the top, and an M4 row added at the end of the existing table. Every existing entry is unchanged. |
| `docs/RESEARCH_PROTOCOL.md` | A short reader's guide added above the frozen sections. The frozen text is unchanged. |
| `AGENTS.md` | Shortened (247 → 233 words). Every rule is kept, and the "experiment phase ended" decision is added. The outdated v2 cap number (6,500) is replaced by a pointer to `configs/runtime_v2.json` (11,000), whose amendments are in the protocol. |
| `CLAUDE.md` | Shortened (379 → 347 words). Every rule is kept. |
| `scripts/README.md` (new) | A map of the scripts by purpose, marking the ones that call the model. |
| `scripts/archive/README.md` (new) | One line per moved script. |

These documents existed only outside `scripts/` and `docs/` and were not changed: `reports/midterm/README.md` and the README inside the P1 review bundle.

## Verification

Before any change, the full test suite and every offline analysis entry point ran into `/tmp/cleanup-before/`. After the cleanup they ran again, with the same commands (`tools/run_all.sh`), into `/tmp/cleanup-after/`. `tools/compare.py` compared the two runs; the result is in `before_after_comparison.json`.

### The runs

There were 24 runs: the test suite and 23 analysis entry points. The analyses were:

- **E8A:** the main analysis, variance intervals, and design precision;
- **E8 supplementary:** S1 drift and S2 harness content;
- **E10A:** the main analysis, tokens and spread, and harness content;
- **E10P;**
- **E11A:** the main and subset analyses;
- **E11P;**
- **E12:** the principle counts (main and variant);
- **E12A:** primary and secondary;
- **E13A:** the principle analysis, the G9 command, and the G9 core;
- **P1:** the review-package metrics, the audit, the portability check, and the evidence audit;
- **P2.**

Three of these cannot run on the current working tree through their own command line:

- **The E12 principle counts.** `e12_principle_rule_v2.py` and the variant script check freezes that already differed from the working tree before M4.
- **The E13 analysis under deviation E13-D1.** Its command checks `freeze-g8`, `freeze-eval`, and `freeze-analysis-g9`. These already failed before M4, on `docs/RESEARCH_PROTOCOL.md` (the rule added after G9).

For these, `tools/drivers.py` calls the same analysis functions (`count`, `run`) directly. The E13 command was also run as-is and fails at the freeze check, before and after.

### Results

**Tests.**

| | Before | After |
| --- | --- | --- |
| Result | 254 tests, OK (1 skipped) | 254 tests, OK (1 skipped) |

The same 254 test IDs have the same status. Two descriptions printed by `-v` differ, because those test docstrings were edited.

**Exit codes.** They are identical in every run. Every analysis exits 0, with three exceptions that are the same before and after:

- the E13 G9 command exits 1 at the freeze check;
- the P1 review-package audit and the evidence audit exit 2, the documented "INCOMPLETE" status for the 61 historical solver-log hashes.

**Output files.** All 28 output files are byte-identical before and after. No key sorting or path normalization was needed. Standard output is identical in all 23 analysis runs.

**The E13 G9 command.** Its error line differs only in which changed frozen file the freeze check reaches first: `docs/RESEARCH_PROTOCOL.md` before, `AGENTS.md` after. Its analysis core is byte-identical before and after.

**The baseline matches the committed results.** The before-run outputs equal the committed results, excluding the freeze and metadata fields the drivers omit. That covers:

- E8A, its two supplements, and E10A with its two supplements;
- E10P, E11A (main and subset), and E11P;
- E12A (primary and secondary), the E12 principle counts (main and variant), and E13A (principle and confirm-g9);
- P2 (`analysis/results.json`).

**Freezes.** `scripts/check_freeze_snapshot.py --all-v2`:

| | Before | After |
| --- | --- | --- |
| v2 freezes that match their own snapshot | 22 of 22 | 22 of 22 |
| v2 freezes that match the working tree | 0 of 22 | 0 of 22 |

The snapshot fields are identical before and after. Of all 26 freeze files with a file list, 23 list at least one M4-changed path. The list is in `docs/STATE.md`.

**Code changes (`tools/astcheck.py`).**

- 62 files differ only in docstrings or comments.
- The other 45 files are unchanged.
- From the pre-cleanup tree, the only other code differences are the 9 deleted import lines and the 7 moved files. The moved files are byte-identical.

**Untouched files.** Byte-identical: the verifiers, the v1 modules, the frozen rules, `review_offline.py`, `export_review_bundle.py`, `analyze.py`, `prepare_data.py`, and the P2 files.

**Findability (`tools/findability.py`).** This check covers every number token of two or more digits removed from:

- `README.md`, `docs/STATE.md`, `docs/EXPERIMENT_LOG.md`, `AGENTS.md`, and `CLAUDE.md`;
- any rewritten docstring or comment.

Every such number still occurs in the working tree, with one exception. `14.8` was the old README's rounded E11 bound. The new README and the E11 report give it as −14.83.

**Links (`tools/linkcheck.py`).** Every relative link resolves in the 10 new or edited Markdown files.

**Fresh-clone simulation (`tools/freshcopy.sh`).** The tracked files and the untracked, not-ignored files were copied to `/tmp/cleanup-freshcopy`, without the gitignored held-out files.

- **README commands.** The README's E8A command reproduces the committed E8A `results.json` exactly. The P1 metrics command exits 0.
- **Tests without the raw store.** With `raw_root` pointed at a missing directory, 254 tests ran: 12 skipped, 2 failed. The two failures are the `test_raw_store` checks of the configured `raw_root` value, so the simulation's own edit causes them.
- **Tests on this machine.** With the real configuration, the raw store is present but the ignored files are missing. Two tests in `tests/test_v2_ledger_reconciliation.py` then error, because they read E12 records that are kept out of git. They skip only when the raw store is missing. This test file is not changed by M4, and the behavior predates it.

**Held-out scan.** `scripts/scan_worktree_heldout_v2.py` ran over every file that `git add -A` would stage, with the same extra sources as the G9 scans. Evidence for each run is in the raw store, `maintenance_v2/M4-cleanup/`.

| Run | Report | Candidate files | Findings |
| --- | --- | --- | --- |
| First run | `heldout_scan_worktree.json` | 101 | 3 |
| Second run | `heldout_scan_worktree-r2.json` | 102 | 2 |
| Final run, after the last correction to this report (the diff-stat counts) | `heldout_scan_worktree-r3.json` | 103 | 2 |

**Two findings come from one line.** In both runs, two findings are the same identifier 6-gram of generic Cedar syntax. It is a `permit` for any action and resource by a principal of entity type `User`, and that 6-gram is what the scan matched. The line is the E1 schema-error control policy, which reads an undeclared attribute. It appears in:

- `scripts/archive/sanity.py`, moved and byte-identical;
- `scripts/sanity_v2.py`, where the code line is unchanged.

Facts about the line:

- **Origin.** It was written for E1 and has been in pushed history since `8c3011a` (2026-11-11), before any held-out scenario was opened.
- **Why earlier scans missed it.** The history scans fingerprint only the 150 test scenarios, and they never flagged it. The earlier worktree scans also use the E13 scenarios as a source, but these two files were not candidates then. So the matching reference policy is among the 225 E13 scenarios.
- **What it is.** A chance match of common syntax, not held-out content. M4 did not add it.

It is listed under the pending decisions above.

**The third finding in the first run** was this report: a draft had quoted that line. The quote was replaced by the description above before the final run.

**Secret scan (`tools/secretscan.py`).** It covered every changed or new file, 101 files, matching on:

- API-key formats, GitHub, AWS, and Slack tokens, private keys, bearer tokens, and JWTs;
- password, secret, and token assignments;
- e-mail addresses and `auth.json`.

It found 5 hits, none of them a secret. Report: `secret_scan.json`.

- **3 hits** are the fictional git identity `t@example.invalid` in test fixtures: twice in `tests/test_v2_prepush_cleanup.py` and once in `tests/test_v2_scan_heldout.py`.
- **2 hits** are this report's own description of the scan.

**git diff --stat (tracked files).**

| Changes | Files | Insertions | Deletions |
| --- | --- | --- | --- |
| All tracked changes | 76 | 646 | 1,731 |
| The 7 moved scripts (366 lines), shown as deletions; their content is now untracked under `scripts/archive/` | 7 | 0 | 366 |
| `src/`, `scripts/`, and `tests/`, without the moves | 63 | 474 | 833 |
| Documents | 6 | 172 | 532 |

The new untracked files are:

- the 7 moved scripts;
- `scripts/README.md` and `scripts/archive/README.md`;
- `docs/archive/STATE-history-to-2026-12-01.md`;
- this directory.

## Size before and after

| Measure | Before | After |
| --- | ---: | ---: |
| Python files in `scripts/`, `src/`, `tests/` (including `scripts/archive/`) | 107 | 107 |
| Python files directly in `scripts/` | 65 | 58 (+7 in `scripts/archive/`) |
| Python lines | 15,567 | 15,208 |
| Docstring lines | 1,492 | 1,144 |
| `#` comment lines | 99 | 96 |
| `README.md` words | 2,251 | 1,421 |
| `docs/STATE.md` words | 7,783 | 555 (old page kept verbatim in `docs/archive/`) |
| `AGENTS.md` words | 247 | 233 |
| `CLAUDE.md` words | 379 | 347 |
| `docs/EXPERIMENT_LOG.md` words | 2,982 | 3,382 (summary table and M4 row added) |
| `docs/RESEARCH_PROTOCOL.md` words | 6,852 | 7,063 (reader's guide added) |
| Reader-facing guide documents | 6 (README, STATE, AGENTS, CLAUDE, LOG, PROTOCOL) | 8 (adds `scripts/README.md`, `scripts/archive/README.md`) |

The four top-level reader pages (README, STATE, AGENTS, CLAUDE) went from 10,660 to 2,556 words.

## Reproducing these checks

The check scripts are in `tools/`. `run_all.sh <new dir>` runs the test suite and every offline analysis entry point. `compare.py` compares two such directories. The other tools are the static checks described above. They read the repository in place and write only to the directory you give them.
