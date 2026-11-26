# E6-20261126-v2-infra: protocol v2 infrastructure and preregistration (Phase 0)

Status: IMPLEMENTED, TESTED, EXECUTED (zero-call preparation steps only), ANALYZED. Waiting for gate G0.

0 subject-model calls were made. The v2 ledger does not exist yet (0/4,500), and the v1 ledger remains at 110/120. No held-out content was extracted or opened.

## Research question

Can the v2 infrastructure deliver the following under the unchanged experimental runtime, before any model call?

- immutable per-attempt evidence;
- correct timeouts;
- exact repetition of the E3 construction procedure;
- a 100-scenario grouped validation set;
- preregistered test samples, analysis, and decision rule.

## Hypothesis

These are engineering invariants, not performance claims. The preregistered v2 study question is unchanged: Meta vs Refine harness construction, with a directional exploratory hypothesis of Meta > Refine. Phase 1 measures harness-level (construction) variance, which decides the test design.

## Setup and controlled variables

- **Development agent.** It changed from Codex to Claude Code on 2026-11-26.
- **Subject runtime (unchanged; `environment.json`).**
  - The CLI is `codex-cli 0.162.0-alpha.17.2`, and its binary SHA-256 equals E0.
  - `login status` reports "Logged in using ChatGPT".
  - Model, effort, flags, features, timeout, and retry fields are identical to v1.1.
- **Interpreter.** `/opt/homebrew/bin/python3.13` 3.13.7 is pinned, and v2 entry points refuse any other interpreter.
- **Unchanged v1 code.** The v1/v1.1 modules `backend.py`, `protocol.py`, and `verifier.py` are byte-unchanged. v2 code is in new modules:
  - `env_v2`, `backend_v2`, `verifier_v2`, `construction_v2`, `data_v2`, `runner_v2`, `analysis_v2`;
  - the scripts listed under Reproduction.

## Execution status

| Item | Status | Evidence |
| --- | --- | --- |
| 1 Provenance and environment pin | EXECUTED | `environment.json`, `configs/environment_v2.json` |
| 1b v2 verifier and E1 controls | EXECUTED: 18/18 expectations met; 18/18 statuses and all check statuses identical to E1; 0 unresolved | `configs/verifier_v2.json`, `../E6S-20261126-v2-sanity/` |
| 1c No bytecode in evidence | TESTED; the 40 pre-existing `.pyc` files are listed, unchanged | `M0/pre_existing_bytecode.json` |
| 2 Verifier log isolation | IMPLEMENTED, TESTED | `verifier_v2.py`, `tests/test_v2_verifier.py` |
| 3 Timeout clock and process group | IMPLEMENTED, TESTED (fake binaries) | `backend_v2.py`, `tests/test_v2_backend.py` |
| 4 Construction repeats | IMPLEMENTED, TESTED; all 5 E3 prompts and the E3R prompt reproduced byte for byte; E7 dry-run of 30 stages | `build_harness_repeats.py`, `construction_v2.py` |
| 5 Construction failure rule | IMPLEMENTED, TESTED | same |
| 6 Compression instruction | DRAFT only, excluded from the freeze | `compression_instruction_DRAFT.md` |
| 7 validation80 | EXECUTED | `data_preparation.json`, `data/manifest_v2.json` |
| 8 Test samples (IDs only) | EXECUTED | `data/test_samples_v2.json` |
| 9 Runner and status | IMPLEMENTED, TESTED (end to end with fake Codex/Cedar) | `run_policies_v2.py`, `status.py`, `launch_v2.sh` |
| 10 Variance analysis | IMPLEMENTED, TESTED on simulated data | `analysis_v2.py`, `analyze_v2.py` |
| 11 Protocol and freeze | EXECUTED: 78 files | `docs/RESEARCH_PROTOCOL.md` (v2 section), `freeze.json`, `snapshot.zip` |

## Results

**Tests.** 77/77 pass under the pinned interpreter: 24 earlier (one assertion updated for the v2 cap keys) and 53 new.

**validation80.**

- ID hash: `29eebe604f80a2170ddb2357d8a5e0e7229de9204d9af3663867e69730720aad`
- validation100 ID hash: `56fff9b2a141b5ed9fa68f61266ba3bfdf1707e26904d8bc938f021c38c07676`
- File hashes:

  | File | SHA-256 |
  | --- | --- |
  | `data/validation80.jsonl` | `455533ba…` |
  | `data/validation100.jsonl` | `7962f42c…` |
  | `data/manifest_v2.json` | `7b8b3ab3…` |

- Composition: 80 distinct families from 42 domains. Tiers: T1 6, T2 14, T3 43, T4 9, T5 7, T6 1. Upstream splits: 51 sft, 29 rl.
- Extraction: 1,111 archive members were extracted to `selected_scenarios_v2/`.

**Test samples.**

| Sample | IDs | ID hash |
| --- | ---: | --- |
| Option A | 150 | `7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe` |
| Option A fallback | 120 | `ca529cbc5960e4d4d005742d350f4771c71d0bbb46a0ab1816a053cf2cc4dfaf` |
| Option B | 375 | `489e93a66b1ef6b31ac3218e81960707aa8d19c53be27a4d70fe4fdec80ebe0e` |

The file SHA-256 is `de525ae3e6d1c7fb8f1823b2cf5ee2e78a16cd693d4a9e6bbbe3b7942327fbaa`. Option A quotas range from 2 to 6 per domain across 44 domains.

**Freeze.** `freeze_sha256` is `3b212424a1ab6c94bf739c87bd18b0d78b4cdbba076488816bf0d8e96460b8f1`.

## Error analysis

- **Repeat identity bug.** A first version of `backend_v2` omitted the repeat ID from the ledger duplicate key and the raw path. A test caught it, and it was fixed before any use.
- **Silent exporter failure.** Before M0, the exporter exited 0 when evidence was missing (recorded in M0).
- **Historical smoke classification.** E0 smoke-01 is historically recorded as PROTOCOL_VIOLATION because of a CLI warning item. The current `summarize()`, which v2 reuses, classifies such warnings correctly, as E0's corrected `analysis.json` already does.

## Interpretation

The infrastructure needed for Phase 1 is in place. Every invariant the task names has a test: separate logs for identical policies, byte-identical scenario directories, the timeout kill, unshared repeat cache entries, and E3 byte equality.

## Limitations

1. **Held-out family overlap.** The published held-out split shares families with development data: 264/375 held-out IDs share a family with validation100, and 59 with design20, whose 3 examples were in the design packet. Signatures are disjoint.
2. **Timing in awake time.** The timeout is enforced in awake time on macOS. Host suspension shows only as wall minus monotonic time.
3. **Compression source under Option B.** If the compression source is Meta r04, Option B, which tests r01-r03, does not include the source. Test-set retention would then be unavailable unless the test set or the definition changes. This needs a G0 decision.
4. **Draws after the original 40.** validation80 continues the original RNG stream after the 40 original draws. This is a design choice disclosed here.
5. **Fake binaries in tests.** End-to-end runner tests use fake Codex/Cedar binaries. Real-runtime behavior is first exercised by the Phase 1 smoke calls.

## Next action

Gate G0: the user reviews the compression wording and the open decisions. No model call before approval. After approval:

1. freeze the approved compression text, as part of E9;
2. run smoke (3 calls) and E7 (30 stages) under new freezes;
3. run E8, pausing at G1 after 100 calls.

## Reproduction

```bash
cd <repo>; export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src; PY="/opt/homebrew/bin/python3.13 -B"
$PY -m unittest discover -s tests                      # 77 tests
$PY scripts/record_environment_v2.py                   # refuses to overwrite environment.json
$PY scripts/prepare_validation80.py                    # refuses to overwrite; asserts re-derivation
$PY scripts/prepare_test_samples.py                    # IDs only
$PY scripts/sanity_v2.py                               # E6S, 18 controls, no model calls
$PY scripts/build_harness_repeats.py --experiment E7-PREVIEW --dry-run
$PY scripts/freeze_v2.py                               # refuses to overwrite
```

The snapshot is in `snapshot.zip`. `check_freeze` against `freeze.json` must pass before any Phase 1 batch.
