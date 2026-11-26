# Claude Code rules for this repository

Read `AGENTS.md`, `docs/STATE.md`, and `docs/RESEARCH_PROTOCOL.md` before any work. Those rules apply to you as written; where they say "Codex" as the development agent, read "development agent".

## Roles (never mix them)

- **You (Claude Code) are the research engineer.** You write code, tests, configs, analysis, and reports. You launch scripts.
- **GPT-6.1 Sol through the official Codex CLI subprocess (`src/harness_lab/backend.py`) is the experimental subject.** It is used only inside isolated, fresh, tool-free sessions started by the frozen runner.
- You must never write, edit, paraphrase, select, filter, or "fix" any harness, guidance, revision, compressed harness, or policy that enters the comparison. Every such artifact comes from the frozen construction or generation procedure.
- You must never change construction or generation instructions after a freeze, and never look at results to decide which outputs count.
- Never use an OpenAI API key, never buy credits, never switch billing paths, never read or copy credentials. Never upgrade or swap the Codex CLI binary in `configs/runtime.json`.

## Data boundary

- Held-out (`heldout`) scenario content stays closed until the user approves the test freeze (gate G2). Before that, only held-out IDs already in `data/manifest.json` may be used, e.g. to preregister a sample.
- Reference policies and verification plans are read only by preparation and evaluation code, never placed in any model input.

## Execution

- Model calls run serially. Long batches run detached (`nohup caffeinate -i ...`), are resumable, and are monitored with a status script; do not hold multi-hour runs in a foreground command.
- Stop all model calls immediately on authentication failure, usage/quota limit, or any observed tool event in a subject session; report and wait.
- Never overwrite or delete earlier experiments, freezes, snapshots, raw evidence, or analysis revisions. New work uses new experiment IDs, a new freeze, and a new snapshot.
- Stop at every gate (G0-G3) defined in the active task prompt and wait for explicit user approval before the next model call.

## Communication

- Talk to the user in Chinese. Write all repository files, code, comments, prompts, logs, reports, and commit messages in English.
- Do not commit or push unless the user asks.
- Distinguish IMPLEMENTED, TESTED, EXECUTED, ANALYZED. Never invent numbers; unknown values are null, not zero.
