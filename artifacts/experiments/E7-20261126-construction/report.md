# E7-20261126-construction: independent construction repeats (protocol v2 Phase 1)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 30 subject-model attempts; the v2 ledger stands at 33/4,500, including 3 smoke attempts.

## Research question

Can the exact E3 construction procedure produce independent repeat harnesses for Meta (r02-r08), Refine (r02-r08), and Direct (r02-r03)?

## Hypothesis

No performance hypothesis is tested here. Construction validity is recorded as a method-level result. The study hypothesis (Meta > Refine, exploratory) is tested later on validation and test data.

## Setup and controlled variables

- **Procedure.** `scripts/build_harness_repeats.py`, with the freeze in `freeze.json` (85 files, freeze_sha256 `53ab6755…`).
- **Byte equality with E3.** Before any call, `verify_against_e3()` asserted byte equality with the E3 snapshot: packet `f4dc079b…`, all stage instructions and schemas, and all saved E3/E3R prompts reconstructed exactly.
- **Isolation.** Every stage ran in a fresh session with the same model, effort, flags, and 180-second limit, and no evaluation between stages.
- **Repeat identity.** The repeat ID was in the task identity, cache key, and raw path only, never in the prompt.
- **Order.** Repeat-major, with method order rotated by repeat (`plan.json`).

## Execution status

30/30 logical stages were VALID on the first attempt (a1):

- 0 DESIGN_INVALID outputs and 0 replacements;
- 0 infrastructure retries and 0 timeouts;
- 0 tool events;
- 30 distinct thread IDs.

16 harnesses were saved unedited to `artifacts/harnesses_v2/` (Meta r02-r08, Refine r02-r08, Direct r02-r03). They were not read for quality judgments.

## Results

| Method | Repeats planned | Harnesses built | Stage attempts | DESIGN_INVALID | Failed stages | Replacement rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Meta | 7 | 7 | 14 | 0 | 0 | 0.0 |
| Refine | 7 | 7 | 14 | 0 | 0 | 0.0 |
| Direct | 2 | 2 | 2 | 0 | 0 | 0.0 |

**Editable word counts** (descriptive only):

| Method | Output | r02 | r03 | r04 | r05 | r06 | r07 | r08 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Meta | guidance | 373 | 365 | 405 | 386 | 387 | 369 | 372 |
| Meta | harness | 394 | 353 | 394 | 339 | 405 | 356 | 354 |
| Refine | draft | 361 | 390 | 358 | 381 | 365 | 393 | 364 |
| Refine | revision | 427 | 421 | 409 | 423 | 444 | 435 | 444 |
| Direct | harness | 397 | 395 | | | | | |

For reference, the r01 harnesses from E3/E3R are Direct 377, Meta 371, and Refine 437 words.

**Usage** (30 attempts, all known):

- input tokens 340,749;
- output tokens 19,571;
- reasoning output tokens 3,485.

The longest attempt took 26.3 s (monotonic). Wall minus monotonic time was 0.000 s throughout.

## Error analysis

No construction failures occurred. Including r01 (E3/E3R), the construction failure counts so far are:

- 0 completed-but-invalid outputs over 35 logical stages;
- 1 historical infrastructure timeout (E3 Meta harness, recovered in E3R).

## Interpretation

The construction procedure is reliable under this runtime. Construction validity therefore does not differentiate the methods. Performance differences, and harness-level variance, will be measured in E8.

## Limitations

- Sampling randomness and server behavior are unobserved, and the effective serving model is unknown.
- Equal stage counts do not equalize compute. Refine revisions are longer on average than Meta harnesses; this is descriptive only.

## Next action

E8 validation100: Manual, Meta r01-r04, Refine r01-r04, the second generation run of Meta/Refine r01, and Direct r02-r03 on validation20. Pause at G1 after 100 calls.

## Reproduction

```bash
scripts/launch_v2.sh <new-id> scripts/build_harness_repeats.py --experiment <new-id>
```

Run this after `--plan` and `freeze_v2.py --experiment <new-id> --kind construction`. A re-run with the same ID returns cached attempts.
