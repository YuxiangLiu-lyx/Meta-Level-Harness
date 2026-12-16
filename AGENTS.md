# Repository rules

- Read this file and `docs/STATE.md` before resuming work.
- Talk to the user in Chinese. Write everything in the repository in English.
- The experiment phase ended on 2026-11-30. Make no model call without a new user decision.
- Use the Codex subscription only through the official local CLI. Never extract credentials, switch billing paths, or train a model.
- Subject sessions get no development context, tools, references, verifier feedback, history, repair, or best-of-N.
- Only preparation and evaluation code may read reference policies and verification plans.
- Never edit or select generated harnesses, guidance, revisions, or policies outside the frozen procedure.
- Keep held-out data closed until the user opens it. Split by template and near-duplicate groups before looking at performance.
- Freeze prompts, settings, data, and code before each formal batch. Version every change. Never pool incompatible protocols.
- Run calls one at a time, within the caps:
  - v1: 120, in `artifacts/task_ledger.jsonl`.
  - v2: `max_attempts` in `configs/runtime_v2.json`, in `artifacts/task_ledger_v2.jsonl`. Amendments are disclosed in the protocol.
- Stop calls on an authentication or usage-limit failure.
- Keep raw evidence unchanged. Store non-English third-party evidence outside the repository, with its path and SHA-256.
- Keep every attempt and every violation. Never invent results, overwrite experiments, report only favorable runs, or retry semantic failures.
- Every experiment reports counts, analysis, limitations, reproduction, and a next action, including experiments that failed. Label each IMPLEMENTED, TESTED, EXECUTED, or ANALYZED.
- Work in small steps, and keep the README, protocol, experiment log, and state up to date.
