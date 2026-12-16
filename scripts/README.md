# Scripts

Run every script from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/<name>.py --help
```

Scripts marked **(calls)** call the model through the Codex CLI. The experiment phase is over, so they are kept only as a record. Every other script makes no model calls. Output paths must be new: scripts refuse to overwrite.

## Analyses (no model calls)

| Script | Produces |
| --- | --- |
| `analyze_v2.py` | E8A (validation) and E10A (test), the preregistered analyses |
| `variance_intervals_v2.py`, `design_precision_v2.py` | E8A supplementary notes |
| `drift_check_v2.py`, `harness_content_v2.py` | E8 supplementary S1 and S2; `harness_content_v2.py` also feeds E10A |
| `test_supplement_v2.py` | E10A tokens and spread |
| `posthoc_test_v2.py` | E10P (post hoc) |
| `e11_zero_call_v2.py` | E11 zero-call analyses before the run |
| `analyze_e11_v2.py`, `analyze_e11_subset_v2.py` | E11A main and subset analyses |
| `analyze_e11_posthoc_v2.py` | E11P (post hoc) |
| `analyze_e12_v2.py` | E12A primary and secondary |
| `analyze_e13_v2.py`, `analyze_e13_g9_v2.py` | E13A: the principle count (C5), and C1–C4 under deviation E13-D1 |
| `analyze_e14_v2.py` | E14RA: the frozen E14 analysis, applied to E14R |
| `posthoc_e14_pairs_v2.py` | E14RA supplement: each Direct draft against the Refine revision built from it (post hoc) |
| `posthoc_reviewer_p2_v2.py` | P2 (post hoc) |
| `review_offline.py`, `validate_review_bundle.py`, `audit_evidence.py` | P1 review package: metrics, portability check, evidence audit |
| `analyze.py`, `evidence_package.py`, `build_posthoc_materials.py` | First-round tables (E4/E5) and P1 writing material |

## Frozen rules (no model calls)

These ran exactly as frozen. Leave them byte-identical: some check their own hash.

| Script | Rule |
| --- | --- |
| `e11_rules_v2.py` | Classifies conservative harness sentences; builds the removal and transplant variants |
| `e11_subset_rule_v2.py` | Requirement-text subset S |
| `e12_principle_rule_v2.py`, `e12_principle_variant_v2.py` | Does a text state the "only when is not a grant" principle |
| `e13_subset_v2.py` | Applies the E11 subset rule to the E13 scenarios |

## Running experiments

| Script | Role |
| --- | --- |
| `run_policies_v2.py` | Serial, resumable policy-generation batch with stop rules **(calls)** |
| `launch_v2.sh` | Starts a script detached, with a log |
| `status.py` | Progress of a running or finished experiment |
| `run_e13_v2.py` | The E13 pipeline from construction to analysis **(calls)** |
| `build_harness_repeats.py` | E7 construction repeats with the exact E3 procedure **(calls)** |
| `compress_harness_v2.py` | E9 compression **(calls)** |
| `e12_packet_v2.py`, `build_e12_harnesses_v2.py` | E12 design packet without note 1; E12 construction **(calls)** |
| `build_e13_harnesses_v2.py` | E13 construction **(calls)** |
| `e14_drafts_v2.py` | Checks the eight Refine drafts against the Direct procedure and saves them as the E14 Direct harnesses |
| `smoke_e14r_v2.py` | The single smoke call before E14R **(calls)** |
| `freeze_v2.py` | Writes a freeze and snapshot after the full test suite passes |
| `check_freeze_snapshot.py` | Verifies freezes against their snapshots |
| `check_batch_integrity_v2.py` | Post-run integrity check |
| `reconcile_construction_ledger_v2.py`, `reconcile_e13_g9_v2.py` | Ledger reconciliation for E12 and E13 |
| `run_policies.py`, `recover_construction.py`, `finalize_construction.py` | First-round batch, E3 recovery, and the E4 freeze **(calls)** |

## Data preparation

| Script | Role |
| --- | --- |
| `prepare_data.py` | First-round grouped splits (design20, validation20) |
| `prepare_validation80.py` | Extends the grouped selection to validation100 |
| `prepare_test_v2.py` | Extracts the 150 test scenarios after approval |
| `e13_ids_v2.py`, `prepare_e13_v2.py` | IDs and extraction of the 225 E13 scenarios |
| `record_upstream_bytecode_v2.py` | Records bytecode shipped in the upstream archive |
| `install_verifier.py` | Downloads the pinned Cedar and CVC5 binaries |
| `sanity_v2.py` | Re-runs the E1 verifier controls under the v2 verifier (E6S) |
| `verify_raw_store.py` | Verifies the external raw store after its move (M0) |

## Held-out hygiene

| Script | Role |
| --- | --- |
| `scan_heldout_v2.py` | Scans all git history for held-out content |
| `scan_worktree_heldout_v2.py` | Scans uncommitted files the same way |
| `scan_plan_executability_v2.py` | Checks that verification plans can run, before evaluation |
| `archive_excluded_v2.py` | Copies kept-out-of-git files to the raw store and verifies them |
| `sanitize_heldout_v2.py`, `prepush_cleanup_v2.py` | The M2 and M3 sanitization and history rewrite |

## `archive/`

One-shot scripts that are no longer used by any script or test are in [archive/](archive/README.md).
