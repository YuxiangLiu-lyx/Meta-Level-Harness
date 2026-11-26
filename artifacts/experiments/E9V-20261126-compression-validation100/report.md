# E9V-20261126-compression-validation100: validation100 evaluation of the compressed Meta harness

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 100 subject-model attempts.

The full write-up (research question, setup, results, error analysis, interpretation, limitations, reproduction) is in the E9 report: `artifacts/experiments/E9-20261126-compression/report.md`.

The files in this directory:

- `spec.json`: copied from `E6/preregistered_specs/E9-g0.json#E9V`, with order seed 2026112609.
- `plan.json`: 100 generations, plan_sha256 `a6fd6fd0…`.
- `freeze.json` and `snapshot.zip`: 105 files, freeze_sha256 `10fa77b9…`.
- `tasks/`, `scores/`, `progress.jsonl`, `run_state.json`, `summary.json`, and the runner log.
- `integrity.json`: the integrity check passed.

The result: 29/100 PASS, 0 syntax, 2 schema/type, and 69 semantic failures, with 48 overgrant and 52 overdeny scenarios. There were 0 retries, timeouts, tool events, or unresolved evaluations.
