# E7S-20261126-v2-smoke: protocol v2 Phase 1 smoke calls

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 3 subject-model attempts; the v2 ledger stands at 3/4,500.

## Research question

Does the unchanged experimental runtime still work under the v2 backend, with the same binary, version, and login?

## Hypothesis

All three E0 diagnostics reproduce their expected answers with zero tool events.

## Setup and controlled variables

- `scripts/smoke_v2.py` sent the exact E0 prompts (`scripts/smoke.py`) through `CodexBackendV2`.
- Each prompt ran in a fresh session, attempt `a1`, with the 180-second limit.
- The freeze is `freeze.json`: 84 files, freeze_sha256 `77ffaaaa…`, identical to `E6/freeze-g0.json`.
- Before any call, the precheck compared the binary SHA-256, `codex --version`, and `codex login status` with the E6 record. All three were unchanged.

## Execution status

3/3 attempts were COMPLETED with 0 retries, launched detached via `scripts/launch_v2.sh`.

## Results

| Task | Final response | Expected | Tool events | Elapsed (monotonic, s) | Input / output tokens |
| --- | --- | --- | ---: | ---: | --- |
| smoke-01 | `CONNECTED` | yes | 0 | 3.48 | 8813 / 5 |
| smoke-02 | `{"answer":"READY"}` | yes | 0 | 4.50 | 8833 / 15 |
| smoke-03 | `{"answer":"UNAVAILABLE"}` | yes | 0 | 7.99 | 18370 / 114 |

- **Isolation.** In smoke-03, neither canary appeared: the file-access canary and the project-instruction canary are both absent.
- **Clocks.** Wall minus monotonic time was 0.000 s for all three attempts. No process-group stragglers were found.
- **Warnings.** Each attempt carried one runtime warning item, the known `skip_host_skill_discovery` unstable-feature warning. It is not counted as a tool event.

## Error analysis

None.

## Interpretation

The runtime is usable for v2 Phase 1, and tool-free behavior matches E0.

## Limitations

These are behavioral diagnostics, not complete server-context observability. The effective serving model is not exposed.

## Next action

E7 construction (30 logical stages).

## Reproduction

```bash
scripts/launch_v2.sh <new-id> scripts/smoke_v2.py --experiment <new-id>
```

Use a new experiment ID with its own freeze; never reuse this one.
