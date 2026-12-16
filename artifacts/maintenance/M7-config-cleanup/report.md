# M7: environment config cleanup (2026-12-15)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. Maintenance; 0 model calls and 0 solver runs.

Removed the `development_agent` field from `configs/environment_v2.json`. No code reads it: `src/harness_lab/env_v2.py` uses only `python.path` and `python.version`. Every other key and value is unchanged (checked by parsing both versions).

| File | SHA-256 before | SHA-256 after |
| --- | --- | --- |
| `configs/environment_v2.json` | `f5e0aa38d534388ef94755b0c77a4fc59b227ec8cf85c725a9c00b7ad8a470f8` | `df58dd637df3866bd445ecdb624d253505d9a96e499b04e8a742793b957438f2` |

The previous version is in commit `d784271` and in every v2 snapshot. An empty, untracked `docs/agent_tasks/` folder left over from M6 was also removed. The experiment log and current status were updated.

## Verification

- **Changed paths.** Only `configs/environment_v2.json`, `docs/EXPERIMENT_LOG.md`, `docs/STATE.md`, and this folder. No freeze file, snapshot, experiment or analysis artifact, raw-store record, data file, code file, or test changed. `docs/RESEARCH_PROTOCOL.md`, including its frozen protocol text, is unchanged.
- **Freezes.** `scripts/check_freeze_snapshot.py --all-v2`: all 24 v2 freezes match their snapshots.
- **Working-tree drift.** All 24 v2 freezes list `configs/environment_v2.json` at the hash before M7, so the working copy now differs from them. This is the same kind of drift that M4–M6 caused for `AGENTS.md`, the protocol, and the scripts. The snapshots keep the frozen version.
- **Tests.** The full suite passed: 295 tests, 1 skipped. `git diff --check` passes.
- **Held-out scan.** [`heldout_scan_worktree.json`](heldout_scan_worktree.json), run with the same extra held-out sources as M5 (the E13 manifest and the E12, E13, E14, and E14R outputs). It scanned 5 candidate files and found 0 matches. The five files are the four above and the untracked Study 3 draft, which is not committed. The scan ran before the final wording of this report and of the Git entries in the log and status; those later edits add only commit IDs, hashes, counts, and status words. The evidence file is in the raw store at `maintenance_v2/M7-config-cleanup/heldout_scan_worktree-evidence.json` (SHA-256 `4d81bec7bdc93fe93da9475c67a38aa3e14e5f5657c41c7464b9172a2d107406`).

Repeat the checks from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B -m unittest discover -s tests
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/check_freeze_snapshot.py --all-v2
git diff --check
```

Limits: older freezes list the previous config hash. Reproduce experiments from their snapshots.

## Git

At the author's request (2026-12-15), M7 was committed on branch `cleanup` and the branch was pushed to `origin` without force. `main` was not changed and stays at `538cbe2`, the commit the submitted report links to. History is not rewritten, because frozen records cite existing commit IDs.

Next action: none required. Whether to merge `cleanup` into `main` is the author's decision.
