# M5: repository cleanup after E14R (2026-12-14)

**Status.** IMPLEMENTED, TESTED, EXECUTED, ANALYZED. This is maintenance: 0 model calls, 0 solver runs on new inputs, and no held-out content opened.

- **Where.** Branch `cleanup`, on top of `346bef0`. Not committed.
- **Request.** The user asked on 2026-12-14 to confirm that every result is in git, and to remove logic and text that had become useless or redundant.
- **Rules.** The M4 rules apply unchanged ([M4 report](../M4-cleanup/report.md), "Rules followed"):
  - nothing under `artifacts/experiments/`, `artifacts/analysis_revisions/`, `artifacts/posthoc/`, or the earlier maintenance folders is edited or deleted;
  - the same holds for freezes, snapshots, ledgers, `data/`, `configs/`, and the raw store;
  - the frozen sections of the protocol are unchanged;
  - code whose bytes matter stays byte-identical. This covers the verifiers, the v1 modules, the frozen rules, `review_offline.py`, and the first-round and P1 scripts. Since M4 it also covers `scripts/analyze_e14_v2.py`, whose hash the E14 and E14R preregistrations pin.

## Part A: are all results in git?

Yes. Every result file is either committed or deliberately kept out of git with a verified raw-store copy.

- **Working tree.** Clean at `346bef0`: no modified or untracked files.
- **Ignored paths.** 48 ignored paths remain in the working tree.
  - **Held-out (35 paths).** All are held-out content: the inputs and manifests, the E10-E14R task records and score files, the snapshots, and the subset evidence. Each one appears in one of the nine `excluded_from_git*.json` records.
  - **Archive check.** `scripts/archive_excluded_v2.py verify` passed for all nine records on 2026-12-14. Both the repository files and the raw-store copies re-hash to the records.
  - **The other 13.** None is a result:
    - three stale `__pycache__` directories;
    - two `.DS_Store` files;
    - the midterm build and preview folders;
    - one PDF in the repository root that the author keeps there.
- **Push status.** `main` and `origin/main` are at `538cbe2`. Branch `cleanup` adds `fbba07f` and `346bef0`, neither pushed.

## Part B: code

### Usage map

These checks were repeated on the current tree. They are the M4 checks, plus a check for identical function bodies:

- **Never used.** An `ast` scan for top-level functions, classes, methods, and constants never used outside their definition, counting uses in production code and in tests separately.
- **Identical bodies.** An `ast` comparison of function bodies across modules.
- **Unused imports.** An `ast` scan for imports a module never uses.
- **Citations.** A search for every `scripts/<name>.py` in docs, reports, records, and freeze manifests.

Results:

- **No script is unused.** Every script under `scripts/` is cited by a report, a record, or a freeze manifest, as the command that produced a recorded result. None was deleted or moved.
- **One function used only by tests.** `construction_v2.compression_prompt` is called by no script. `compress_harness_v2.py` builds the same prompt itself, with `instruction_for` and `stage_prompt`.
- **One duplicated function.** `tier_of` was defined identically in `analysis_v2.py` and `data_v2.py`. The P1 review bundle also repeats several functions, but it is a frozen evidence copy and stays.
- **One unused import in a new file.** `import shutil` in `tests/test_v2_e14_pairs.py`.
- **Kept on purpose.** Unused imports remain in four byte-identical files: `analyze.py`, `prepare_data.py`, `e11_rules_v2.py`, and `e12_principle_rule_v2.py`.

### Changes

| Item | File | Change |
| --- | --- | --- |
| `compression_prompt` | `src/harness_lab/construction_v2.py` | Deleted (no script used it) |
| Its test | `tests/test_v2_construction.py` | Now checks the prompt the E9 script builds (`compress_harness_v2.instruction_for` with `stage_prompt`), with the same assertions |
| `tier_of` | `src/harness_lab/analysis_v2.py` | The copy is deleted. It is imported from `data_v2.py`, so `from harness_lab.analysis_v2 import tier_of` still works |
| `import shutil` | `tests/test_v2_e14_pairs.py` | Deleted |
| Stale bytecode | `scripts/`, `src/harness_lab/`, `tests/` `__pycache__/` (ignored) | Deleted. They were written 2026-11-10 to 11-26, before every command used `-B`, and no record names them |
| `.DS_Store` | repository root, `reports/` (ignored) | Deleted |

Not changed: the midterm `reports/midterm/build/` and `preview*/` folders (ignored local renders), and the PDF in the repository root.

## Part C: documents

| File | Change |
| --- | --- |
| `docs/STATE.md` | Rewritten as the current status only, 84 → 57 lines. Removed: the per-commit file lists (in git and the E14R report); the M4 changed-file list (in the M4 report); the stale "awaits review" and "decide whether to commit" items for P2 and M4, which are committed; the E14R run details (in the E14R report). Kept: the summary, ledger counts, push status, held-out records, the freeze note, and the open items |
| `docs/EXPERIMENT_LOG.md` | The P1, M0, and E6 narrative sections repeated their reports and are replaced by links. Every number in them was checked to be in the report folder. P1 gained a row in the entries table. The first-round paragraph that sat under the entries table moved into the first-round section |
| `README.md` | Added the E14R result row. The repository map now says E0–E14R and M0–M5 |
| `scripts/README.md` | Added the four E14 scripts |
| `docs/RESEARCH_PROTOCOL.md` | Reader's guide only (not frozen text): mentions E14 and E14R, and gates G0–G11 |

**Freezes that list a changed file.** `docs/RESEARCH_PROTOCOL.md` is in the E14 and E14R freezes, and `analysis_v2.py`, `construction_v2.py`, and `tests/test_v2_construction.py` are in older freezes. Each such freeze now differs from the working tree on that file. This is expected, as after M4. The snapshots are unchanged.

## Verification

- **Before and after.** `tools/run_all.sh` ran the full test suite and 25 offline analysis entry points twice: once on the clean tree at `346bef0`, and once after the code changes. The entry points cover E8A, E10A, E10P, E11A, E11P, E12A, E13A, P1, P2, E14RA, and its supplement. `tools/compare.py` wrote `before_after_comparison.json`, with `all_identical: true`:
  - 26 runs with the same exit codes, stdout, and last stderr line;
  - 30 output files, all byte-identical;
  - 295 tests, OK (1 skipped), in both runs.
- **Non-zero exits.** Three runs exit non-zero, identically before and after, and exactly as in M4:
  - the E13A command (1) stops at its freeze check, because `AGENTS.md` changed after G9;
  - `review_offline.py audit` and `audit_evidence.py` (2) report the 61 known P1 hash gaps.
- **The baseline matches the committed results.**
  - **Byte-identical (16 files).** The re-run outputs equal the committed files byte for byte for E8A (results and per-harness table), E10A (results, per-harness table, tokens and spread, and harness content), E10P, E11A (main and subset), E11P, E12A (primary and secondary), E13A (principle), E14RA, its supplement, and P2.
  - **E13A confirm-g9.** It is equal except for the `freezes_checked` field. The M4 driver calls the analysis function directly and skips the freeze checks.
- **Code structure.** An `ast` comparison of each changed code file with its `346bef0` version:
  - `analysis_v2.py` lost `tier_of` and gained one import;
  - `construction_v2.py` lost `compression_prompt`;
  - in `tests/test_v2_construction.py`, only `test_compression_limit_is_half_of_input_words` and the imports changed;
  - in `tests/test_v2_e14_pairs.py`, one import was removed.

  No other function or class changed. `compression_prompt` is no longer named anywhere in the repository.
- **Not touched.** The byte-identical set is unchanged, including `scripts/analyze_e14_v2.py` (`443373b7…`, which a test asserts).
- **Documents.** Every relative link in the edited documents resolves (M4 `linkcheck.py`).
- **Held-out scan.** `heldout_scan_worktree.json`, run with the E12, E13, E14, and E14R outputs as extra held-out sources, as at G11. It scanned 15 candidate files and found 0 matches. Its evidence file is in the raw store under `maintenance_v2/M5-cleanup/`.
- **Timing.** The documents were edited while the before-run was in progress. No analysis or test reads them: only the freeze checks list them, and those checks fail the same way before and after.

## Tools

`tools/`:

- `run_all.sh`, `compare.py`, and `drivers.py` are the M4 tools with these changes:
  - `run_all.sh` also runs the E14RA analysis and its supplement;
  - `compare.py` takes its two roots and its output path as arguments;
  - `drivers.py` has the same code, with one note added to its docstring.
- The before and after outputs were written to a temporary directory. Only the comparison, `before_after_comparison.json`, is kept.
