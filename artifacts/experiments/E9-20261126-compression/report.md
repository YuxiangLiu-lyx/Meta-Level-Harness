# E9-20261126-compression: one compression call for the best Meta harness, with validation100 retention (protocol v2 Phase 1)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED.

- E9 used 1 subject-model attempt.
- Its evaluation, E9V-20261126-compression-validation100, used 100 attempts.
- The v2 ledger went from 1,173 to 1,274 of 4,500.

## Research question

Can the approved compression instruction halve the best Meta harness's editable text in one call? How much validation100 success does the compressed harness retain?

## Hypothesis

No directional hypothesis. Retention (the success difference and word ratio relative to the source) is reported as a secondary result on validation100 here, and later on the test set.

## Setup and controlled variables

- **Source selection (preregistered, amended at G0).** The source is the Meta harness among r01-r03 with the highest validation100 success in E8 (generation run g1). Ties go to fewer schema/type failures, then the lower repeat number. The task prompt's original wording said r01-r04; the user restricted it to r01-r03 at G0 so that the source appears in both test options.
  - `plan.json` selected the source mechanically from complete E8 results: **Meta r03** (34/100). The other candidates were r02 (32/100) and r01 (28/100), so no tie-break was needed.
- **Source harness.** `artifacts/harnesses_v2/meta-r03.json` (sha256 `f59e52e0…`), 353 editable words. The limit is floor(0.5 × 353) = 176 words.
- **Instruction.** `construction_v2.COMPRESSION_INSTRUCTION`, approved verbatim at G0 (sha256 `5cb87500…`).
- **Prompt.** The E3 common block and design packet, plus the source as `allowed_previous_artifact`. The prompt sha256 `00395c63…` was checked at execution against the plan. `verify_against_e3()` passed before the call.
- **Rules.** The DESIGN_INVALID rule (at most one replacement) and the v1.1 single infrastructure retry.
- **Freezes.**
  - E9 `freeze.json`: 103 files, freeze_sha256 `eb9f7eb3…`.
  - E9V `freeze.json`: 105 files, freeze_sha256 `10fa77b9…`.
- **E9V plan.** The spec was copied from `E6/preregistered_specs/E9-g0.json#E9V`, with order seed 2026112609. The plan has 100 generations (plan_sha256 `a6fd6fd0…`) over the same validation100 IDs as E8, and uses the same runtime, verifier version `20dd4039…`, and public instructions as E8.

## Execution status

- **E9.** 1/1 logical stage VALID on attempt a1:
  - 0 DESIGN_INVALID outputs, 0 replacements, 0 retries, 0 tool events;
  - 13.2 s elapsed (monotonic);
  - tokens: input 11,694 (cached 7,680), output 482, reasoning 215.
  - The compressed harness was saved unedited as `artifacts/harnesses_v2/meta-compressed.json` (sha256 `4b434de3…`). It was not read for quality judgments.
- **E9V.** 100/100 generations COMPLETED and 100/100 evaluations resolved, about 21 minutes of wall time:
  - 0 retries, 0 timeouts, 0 tool events, 0 unresolved evaluations;
  - maximum elapsed 31.1 s;
  - tokens: input 978,480 (cached 740,096), output 42,256, reasoning 21,697, all known.
  - The integrity check passed (`E9V/integrity.json`): raw files re-hash correctly, there are 100 distinct verifier directories, the ledger matches one to one, materials are unchanged, no new bytecode was written, and the freeze is valid.

## Results

`compression_record.json`, and `E8A-20261126-validation-analysis/results.json` → `compression`:

| Harness | Editable words | Word ratio | validation100 pass | Success | Syntax fail | Schema/type fail | Semantic fail | Overgrant | Overdeny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Meta r03 (source, E8) | 353 | 1.000 | 34 | 34% | 1 | 4 | 61 | 46 | 38 |
| Meta compressed (E9V) | 155 | 0.439 | 29 | 29% | 0 | 2 | 69 | 48 | 52 |

**Retention on validation100:** a success difference of −5 pp (29% − 34%), with a word ratio of 0.439. Retention on the test set will be reported after E10.

## Error analysis

- **No errors.** The compression call and its evaluation had no construction, infrastructure, protocol, or verifier errors.
- **Failure shift.** The compressed harness has fewer syntax/schema failures than the source (2 vs. 5) but more semantic failures (69 vs. 61). It also has more scenarios with confirmed overdeny (52 vs. 38). This is descriptive only.

## Interpretation

- **Compression worked.** The approved instruction produced a valid harness at 44% of the source length on the first attempt.
- **Retention is not conclusive.** On validation100 the compressed harness scored 5 pp below its source. This difference has no interval and comes from a single compression and a single generation run. It is about the size of the estimated harness-level SD (sigma_h 4.41 pp). It lies within the range of the uncompressed Meta harnesses (28-37%). So it is not evidence that compression preserves or loses performance.

## Limitations

- There is one compression call from one source, and one generation run of the compressed harness.
- The source was chosen as the best of three on the same validation100 scenarios used to measure retention. So the source's 34% may be optimistic (selection on the evaluation set), which would bias the measured retention downward.
- Sampling randomness and server behavior are unobserved, and the effective serving model is not exposed.

## Next action

The compressed harness is included in both test options. With the Option A decision (E8), it is evaluated on the 150 test IDs after G2 approval.

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/compress_harness_v2.py --experiment <new-id> --e8 E8-20261126-validation100 --plan
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/freeze_v2.py --experiment <new-id> --kind compression
scripts/launch_v2.sh <new-id> scripts/compress_harness_v2.py --experiment <new-id>
# E9V: spec from E6/preregistered_specs/E9-g0.json#E9V, then run_policies_v2.py --make-plan, freeze_v2.py --kind validation, launch_v2.sh
```

A re-run with this experiment ID returns the cached attempt. If an existing compressed harness differs, the script refuses to overwrite it.
