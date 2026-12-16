# M6: documentation cleanup (2026-12-15)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. Documentation maintenance; 0 model calls and 0 solver runs.

Removed the redundant `CLAUDE.md` rules and the completed v2 task brief at `docs/agent_tasks/PROMPT_v2_experiments.md`, including their optional entries in `scripts/freeze_v2.py`. The reference-access and generated-output restrictions were retained in `AGENTS.md`.

The README no longer repeats development-tool credits. Midterm documentation no longer contains stale submission instructions or drafting-permission commentary; the factual writing-policy record remains. One non-rendered comment was removed from `main.tex`. The experiment log's retry note was shortened without changing the approval chronology. README, protocol reader's guide, and current status were updated.

Historical copies of the removed files remain available:

| File | Source | SHA-256 before removal |
| --- | --- | --- |
| `CLAUDE.md` | Commit `346bef0`, same path | `330c230f2e6e0b7c85524a3225b5cc2ed5790f8cc03f5ed158c40e852a2812ba` |
| `docs/agent_tasks/PROMPT_v2_experiments.md` | `artifacts/experiments/E6-20261126-v2-infra/snapshot-g0.zip`, same entry path | `ee37279aed9de24a3f066d8992fc59a63e7a274c43131997835861d8b31811bc` |

Verification:

- Five existing freeze-tool tests passed; relative links in all eight edited or new Markdown files resolve, and `git diff --check` passes.
- Compared 7,800 existing tracked and nonignored files with their start-of-task hashes: only the 12 intended paths changed. Of 7,660 files under `artifacts/`, `data/`, `configs/`, `src/`, `tests/`, and `docs/v3/`, 7,659 are unchanged; commit preparation removed one trailing space in M5's `tools/compare.py` (AST unchanged). Existing M5 code changes and the Study 3 draft are preserved.
- Frozen protocol text is byte-identical. `main.tex` differs only by its first comment line; saved PDFs are unchanged.
- The freeze-script AST differs only by the two removed optional paths. All current freeze input paths exist. Historical copies of both removed files match the hashes above.

Repeat the focused checks from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B -m unittest discover -s tests -p 'test_v2_freeze_tools.py'
python3 -B artifacts/maintenance/M4-cleanup/tools/linkcheck.py README.md AGENTS.md docs/STATE.md docs/EXPERIMENT_LOG.md docs/RESEARCH_PROTOCOL.md reports/midterm/README.md reports/midterm/course_requirements.md artifacts/maintenance/M6-doc-cleanup/report.md
git diff --check
```

Limits: old freezes still describe the original working files. The midterm verification record's hashes for `README.md`, `course_requirements.md`, and `main.tex` differ after these edits. Reproduce experiments from their snapshots. Historical experiment reports, frozen protocol sections, and archived verification records are unchanged.

M5 and M6 are included in the local cleanup commit requested on 2026-12-15. The Study 3 draft remains untracked.

Next action: decide whether to push branch `cleanup`. No new experiment is needed.
