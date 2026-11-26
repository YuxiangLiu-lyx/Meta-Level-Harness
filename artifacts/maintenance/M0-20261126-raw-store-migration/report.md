# M0-20261126-raw-store-migration: raw-store location move verification

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. Maintenance check only: 0 model calls, 0 solver runs, 0 network access, 0 held-out content reads. No saved record, frozen snapshot, or raw-store byte was modified. The model task ledger remains 110/120.

## Research question

Did moving the external raw evidence store from `/Users/liuyuxiang/Documents/USA/599/harness_experiment_raw` to `/Users/liuyuxiang/developer/harness_experiment_raw` preserve every byte that saved records attest? Do the evidence readers behave the same afterwards?

## Hypothesis

The move was a same-volume rename. The expected result is that every recorded hash matches except the 61 historical solver-log gaps that P1 already documented, and that the readers reproduce the P1 outputs exactly.

## Setup and controlled variables

- The user moved the directory manually and reported that the old location no longer exists. The move date was not recorded. Filesystem metadata shows an inode change time of 2026-11-13 03:51:42 EST on the new top-level directory and on `codex/`, on the same volume (`/dev/disk2s5`). This is consistent with a rename at that time, but it is not authoritative. The discrepancy was discovered on 2026-11-26.
- Historical records keep their original absolute paths unchanged. `src/harness_lab/raw_store.py` maps a recorded path under the former root (the `raw_root` in `configs/runtime.json`, v1.1) to the same relative path under the current root (`configs/runtime_v2.json`). Paths outside both roots are rejected.
- `configs/runtime_v2.json` differs from `configs/runtime.json` only in `protocol` (`v2`) and `raw_root`. The pinned Codex CLI binary path is unchanged. `configs/runtime.json` is unchanged.
- Verification code: `scripts/verify_raw_store.py`, Python 3.13.7, run on 2026-11-26 at 07:53:48 UTC.
- Held-out boundary: the single file under `raise/data/splits/v2/heldout` was counted by name only, and its bytes were not read. The upstream archive `cedarforge-scenarios.tar.gz` was hashed as a file, as `scripts/prepare_data.py` did originally. It was not opened.

## Execution status

The verification was completed once into `verification/`. Two earlier development runs went to a temporary directory and produced identical inventories and counts. The only code change between them was classifying the two never-written timeout outputs described below.

## Results

Raw-store inventory: 1930 files. 1929 were hashed (231,434,839 bytes; 0 symlinks), and 1 held-out file was counted only. No file in the store had been modified since this check began.

Hash claims collected from saved records (`verification/claims.jsonl`):

| Source of recorded hash | Claims | Match | Known P1 gap | Missing | Other mismatch |
| --- | ---: | ---: | ---: | ---: | ---: |
| Experiment `result.json` raw_sha256 (110 model attempts) | 437 | 437 | 0 | 0 | 0 |
| Experiment `score.json` check raw_sha256 (E1 18, E2 20, E4 80 scores) | 817 | 756 | 61 | 0 | 0 |
| `data/manifest.json` scenario files (40 scenarios) | 468 | 468 | 0 | 0 | 0 |
| `data/manifest.json` upstream archive + split manifest | 2 | 2 | 0 | 0 | 0 |
| `configs/verifier.json` download archives | 2 | 2 | 0 | 0 | 0 |
| Recorded path/sha256 pairs (E0 prompt audit) | 1 | 1 | 0 | 0 | 0 |
| P1 review-bundle manifest, external/upstream entries | 1204 | 1204 | 0 | 0 | 0 |
| **Total** | **2931** | **2870** | **61** | **0** | **0** |

- There are 1798 distinct (path, hash) pairs across 1737 distinct paths. 1737 pairs match, and 61 are the P1 gaps.
- All 61 P1-listed gaps were found with exactly the available bytes that P1 recorded. Excluding them, every recorded hash matches and no recorded file is missing.
- Verifier binaries: the verifier version was recomputed from the current `verifier.py`, `configs/verifier.json`, and the moved Cedar/CVC5 binaries. It equals the version recorded in all 118 experiment scores (`f9d67ee8...`). The binary hashes themselves were never stored separately.
- Pinned Codex CLI binary: its SHA-256 equals the E0 record (`9b47aa34...`). It is outside the raw store and was hashed only, never executed.
- Path sweep: 593 distinct former-root paths appear in repository text records. 591 exist under the new root. The 2 absent paths are requested `final.txt` outputs of the two preserved timeouts (`E3-20261110-meta-harness`, `E4-20261110-validation-refine-17`). Their saved results say TIMEOUT with no final response and no `final.txt` hash, so these files were never written. This is a historical absence, not a migration loss. 0 paths are unexplained.
- Repository side: the P1 original-evidence preservation record has 575/575 matches, the P1 analysis manifest 1563/1563, and the P1 review-bundle manifest 1529/1529.
- 192 store files carry no recorded hash:
  - 67 upstream clone files (only the commit was recorded).
  - 45 extracted dependency files (the two binaries are covered indirectly by the verifier version).
  - 40 `__pycache__/verification_plan.cpython-313.pyc` files that evaluation wrote into scenario directories.
  - 38 `validate.json` files outside P1's E4 export.
  - `codex-config.md` and `codex-exec.md`.

  Their bytes are now baselined in `verification/inventory.jsonl`.

Reader behavior (`script_checks.json`, Python 3.13.7):

- `audit_evidence.py` and `review_offline.py audit` produce output identical to the saved P1 `analysis/evidence_audit.json`: INCOMPLETE, exit code 2, because of the 61 gaps, as designed. They read only the in-repository package and are unchanged.
- `review_offline.py analyze` produces six outputs byte-identical to the saved P1 analysis. It is unchanged.
- `export_review_bundle.py` initially failed silently. Before the change, with the former root absent, it exited 0 with 1204 files missing, which is an incomplete package. After the read-path change, it exports a tree byte-identical to the P1 review bundle: 1530 files, `diff -r` clean, the same manifest hash `79b08f90...`, 0 missing, 61 gaps.
- Tests: 24/24 pass (19 earlier plus 5 new in `tests/test_raw_store.py`).

## Error analysis

The move invalidated absolute paths in three places that current code reads:

- `task_ledger.jsonl`/`result.json` `raw_directory`
- `score.json` `raw_directory`
- `data/manifest.json` `scenario_directory`

The configs also contain stale absolute paths: `configs/runtime.json` `raw_root` and the `configs/verifier.json` Cedar/CVC5 paths. Only the exporter was affected among the requested readers. A run with the system `python3` 3.9.6 differed from P1 only in the recorded `python_version` metadata of `bootstrap.json`. That is an interpreter difference, not a data difference.

## Interpretation

The move preserved every attested byte. It also preserved the earlier P1-era state: all 1204 bytes exported on 2026-11-11 are unchanged. The 61 historical gaps predate the move and are unchanged. They remain an INCOMPLETE historical audit, as before.

## Limitations

- Files without any recorded hash can only be baselined now, not verified historically.
- The move date is inferred from filesystem metadata.
- Binary integrity is inferred through the recorded verifier-version digest, not from separately stored binary hashes.
- `verifier.py` was taken from the current working tree. Its equality with the frozen version is implied by the matching digest.

## Next action

Protocol v2 work must read external paths through `raw_store.py` or a v2 data manifest. It must not rewrite v1 records. It also needs:

- a v2 verifier config with the moved binary paths (a new verifier version);
- immutable per-attempt verifier directories;
- no bytecode written into raw scenario directories.

## Reproduction

```bash
python3.13 scripts/verify_raw_store.py --output /new/dir          # exit 0 when all claims match except the 61 P1 gaps
PYTHONPATH=src python3.13 -m unittest discover -s tests
python3.13 scripts/export_review_bundle.py --output /new/pkg && diff -r artifacts/posthoc/P1-20261111-midreport/review_bundle /new/pkg
```

Output hashes (SHA-256):

- `verification/verification.json`: bb6f0fcf4c459ae73376ff997f4cff2cd4ab2b411a1b6cbca7e584c899449402
- `verification/claims.jsonl`: b59559f7968e5da9db71cc32b51f6cb4bcd3386bfecfcecdc070115b2d5719b5
- `verification/inventory.jsonl`: 5eef22054ac825052488b31072252843cc9204b459f7f4e5b1882dfccd71e930
