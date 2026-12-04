# E14R-20261203-direct8: preregistration (rerun of E14)

**Status.** EXPLORATORY supplement, post hoc. E14R reruns the frozen E14 preregistration from the start, after E14 stopped on a 429 rate limit ([E14 report](../E14-20261203-direct8/report.md)). The machine-readable version is `preregistration.json`.

## What is the same as E14

Everything in the [E14 preregistration](../E14-20261203-direct8/preregistration.md) (sha256 `56475e20…`) applies unchanged:

- the Direct harnesses `e14-draft-r01` … `e14-draft-r08` and Manual;
- test150, 9 × 150 = 1,350 generations, order seed 2026120314;
- the plan: `plan.json` has exactly the E14 entries (plan_sha256 `264fd926…`);
- outcomes, predictions P1 (verdict) and P2 (description only), and the descriptive results;
- the analysis script `scripts/analyze_e14_v2.py`, unchanged since the E14 freeze (`443373b7…`); 100,000 replicates, seed 2026120315;
- the limitations.

`zero_call/draft_identity.json` is a byte copy of the E14 record. The verification-plan executability scan passed again on all 150 scenarios.

## What differs

- **Experiment ID.** E14R-20261203-direct8. Every output is new, because the cache key includes the experiment ID.
- **E14 is discarded.** E14's 5 completed entries are discarded as a whole, by rule, and are not analyzed.
- **429 retry rule** (protocol amendment, from E14R on). The rule applies to an attempt with status USAGE_LIMIT, no final response, no tool event, "429" or "too many requests" in its errors or stderr, and no explicit quota or authentication wording.
  - After 10 minutes, the runner starts one fresh attempt with the same input.
  - It repeats this at most 4 times per task, after waits of 10, 20, 30, and 40 minutes.
  - The retries are `a1-rl1` … `a1-rl4`. Each has its own optional v1.1 infrastructure retry.
  - A 429 after the 4th retry, or an explicit quota, usage-limit, or authentication error, stops the batch as before.
  - Every attempt is recorded in the ledger, and no failed attempt is deleted.
- **Cap.** 12,200 → **12,400**. The ledger stands at 10,759. The smoke call and 1,350 generations make 12,110, which leaves 290 attempts for retries.
- **Smoke call.** One call (`E14RS-20261203-smoke`, the E0 prompt smoke-01) runs before the batch, with no retry. The batch starts only if the call completes without a tool event.

## Steps (approved by the user on 2026-12-03; no gate before the run)

1. `freeze.json`, after a full test-suite pass.
2. The smoke call. If it fails, stop and report.
3. The run, in the background: `scripts/launch_v2.sh E14R-20261203-direct8 scripts/run_policies_v2.py --experiment E14R-20261203-direct8`.
4. `scripts/check_batch_integrity_v2.py --experiment E14R-20261203-direct8`. It must pass.
5. `scripts/analyze_e14_v2.py --experiment E14R-20261203-direct8 --output artifacts/experiments/E14RA-<date>-direct8-analysis/`.
6. The report, STATE, and EXPERIMENT_LOG. Stop at **G11**. Nothing is pushed.

## Deviations

None so far.
