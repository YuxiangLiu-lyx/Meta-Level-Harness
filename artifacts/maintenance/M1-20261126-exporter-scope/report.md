# M1-20261126-exporter-scope: P1 exporter index restricted to P1 ledger attempts

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. Maintenance only: 0 model calls, 0 solver runs. No experiment record, score, freeze, snapshot, or raw file was changed.

## Research question

Why did `test_raw_store.ExportFromMovedStore` fail after E7S? What is the smallest fix that keeps the P1 review package byte-identical?

## Hypothesis

The failure comes from the exporter's index rule, not from any change in P1 evidence.

## Setup and controlled variables

- **Failure.** `scripts/export_review_bundle.py` (the v1 P1 exporter) indexed every `result.json` under `artifacts/experiments` by `task_id` alone. It raised "Duplicate result identity" on any repeated ID.
- **Cause.** E7S-20261126-v2-smoke reuses the E0 smoke task IDs `smoke-01..03` by design, with the exact E0 prompts. So E0 and E7S both contain `smoke-0N/result.json`.
- **Exposure.** The test first failed once E7S existed. It was found before the E9 call, because no full test run happened before the E7, E8, or E9 freezes. It affected only the v1 review-bundle exporter. No v2 run uses that exporter, and v2 cache and ledger identities include the experiment ID.
- **Fix (user decision at G2).** The exporter now indexes only the attempts recorded in the P1 ledger `artifacts/task_ledger.jsonl`, matched by task ID plus cache key. v2 attempts have different cache keys because their keys include the v2 identity, so they are excluded. Duplicate detection among P1 attempts is kept.
- **Process rule (user decision at G2).** The full test suite now runs before every freeze. `scripts/freeze_v2.py` enforces this and refuses to freeze on any failure. The rule is in the v2 protocol section of `docs/RESEARCH_PROTOCOL.md`.

## Execution status

- **Before the fix.** `freezes_before_fix.json` records the state.
  - All 7 v2 freezes matched their snapshot zips.
  - E6 `freeze-g0`, E7S, E7, E8, E9, and E9V also matched the working tree.
  - The pre-G0 E6 freeze already differed, as recorded at G0.
- **The fix.** One edit to `scripts/export_review_bundle.py` (8 lines).
- **After the fix.** `full_tests_after_fix.log` holds the full suite output: 87/87 OK, including the restored `test_export_from_moved_store_reproduces_p1_package_bytes`. That test re-exports the P1 package from the moved raw store and compares every file byte for byte. `freezes_after_fix.json` records the freeze state afterwards.

## Results

All 7 v2 freezes still match their own snapshot zips (`scripts/check_freeze_snapshot.py --all-v2`). The following freezes no longer match the working tree, by design:

| Freeze | Snapshot | Working-tree files changed since the freeze |
| --- | --- | --- |
| E6 `freeze-g0` | OK | protocol, analyze_v2, export_review_bundle, freeze_v2, run_policies_v2, test_v2_runner |
| E7S, E7, E8 `freeze` | OK | same six files |
| E9, E9V `freeze` | OK | the same six files plus check_batch_integrity_v2 |

These edits are the G2 Phase 2 additions made together with the fix:

- the test-split data sources in the runner;
- the interim export mode;
- the freeze test rule;
- the protocol text.

Each completed experiment's evidence was produced under its own frozen file set, which is preserved in its snapshot.

## Error analysis

The root cause was an identity assumption, that task IDs are globally unique across experiments. It held in v1 but not after v2 reused the smoke IDs. The P1 ledger plus cache key is the correct identity for P1 evidence.

## Interpretation

P1 evidence and the P1 package are unchanged. From now on, **the E6 `freeze-g0`, E7S, E7, E8, E9, and E9V freezes are verified against their own snapshots**:

```bash
/opt/homebrew/bin/python3.13 -B scripts/check_freeze_snapshot.py --all-v2
```

Do not verify them against the working tree.

## Limitations

The integrity records written at completion (`E8/integrity.json`, `E9V/integrity.json`) checked each freeze against the working tree at that time. Re-running `check_batch_integrity_v2.py` on E8 or E9V now reports a working-tree freeze difference, which is expected. The snapshot check is the authoritative verification.

## Next action

Freeze the E10 test configuration. The freeze tool runs the full test suite first.

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B -m unittest discover -s tests
/opt/homebrew/bin/python3.13 -B scripts/check_freeze_snapshot.py --all-v2 --output <new file>
```
