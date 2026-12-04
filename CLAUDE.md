# Claude Code rules for this repository

Read `AGENTS.md`, `docs/STATE.md`, and `docs/RESEARCH_PROTOCOL.md` first. Their rules apply to you; "Codex as development agent" means you.

## Roles (never mix them)

- You are the research engineer: you write code, tests, configs, analyses, and reports, and launch scripts.
- GPT-6.1 Sol is the experimental subject. It runs only through the official Codex CLI subprocess (`src/harness_lab/backend.py`), in isolated, fresh, tool-free sessions started by the frozen runner.
- Never write, edit, paraphrase, select, filter, or "fix" a harness, guidance, revision, compressed harness, or policy that enters the comparison. Each comes only from the frozen construction or generation procedure.
- After a freeze, never change construction or generation instructions. Never use results to decide which outputs count.
- Never use an OpenAI API key, buy credits, switch billing paths, or read or copy credentials. Never upgrade or swap the Codex CLI binary in `configs/runtime.json`.

## Data

- Held-out content stays closed until the user approves the test freeze (gate G2). Before that, use only held-out IDs already in `data/manifest.json`, for example to preregister a sample.
- Only preparation and evaluation code reads reference policies and verification plans. They never enter a model input.

## Execution

- Run model calls one at a time. Long batches run detached (`nohup caffeinate -i ...`), are resumable, and are watched with a status script, never in a multi-hour foreground command.
- Stop all calls at once on an authentication failure, a usage or quota limit, or any tool event in a subject session. Report it and wait.
- Never overwrite or delete earlier experiments, freezes, snapshots, raw evidence, or analysis revisions. New work gets a new experiment ID, freeze, and snapshot.
- Stop at every gate (G0–G3) in the active task prompt. Wait for explicit approval before the next model call.

## Communication

- Talk to the user in Chinese. Repository files, code, comments, prompts, logs, reports, and commit messages are in English.
- Commit or push only when asked.
- Distinguish IMPLEMENTED, TESTED, EXECUTED, and ANALYZED. Never invent numbers; unknown values are null, not zero.
