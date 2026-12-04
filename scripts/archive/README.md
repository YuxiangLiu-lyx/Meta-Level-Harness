# Archived scripts

These scripts each ran once for a finished experiment. No remaining script or test imports them, and none can run again without a new experiment ID. They were moved here from `scripts/` on 2026-12-01 (M4) and are byte-identical to the copies in the experiment snapshots. Reports and freezes written earlier cite them at their old path, `scripts/<name>.py`.

- `smoke.py`: E0 connectivity and isolation diagnostics (calls the model).
- `sanity.py`: E1 verifier controls (references, mutants, parse and schema errors).
- `build_harnesses.py`: E3 design stages (calls the model).
- `continue_independent_design.py`: E3 Refine stages after the Meta timeout (calls the model).
- `prepare_test_samples.py`: E6 preregistration of the held-out test samples (IDs only).
- `record_environment_v2.py`: E6 record of the runtime and interpreter.
- `smoke_v2.py`: E7S smoke calls with the E0 prompts (calls the model).

To run one as it originally ran, unzip the experiment's snapshot into a clean checkout.
