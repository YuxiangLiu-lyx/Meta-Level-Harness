# E13-20261128-confirm: G8 amendment to the preregistration

**Status.** CONFIRMATORY. Written after the user's G8 decision (2026-11-28; `g8_decision.json`). It comes before any E13 model call and before any of the 225 scenarios is opened, and is frozen in `freeze-g8.json`.

**The user approved E13 and confirmed all six readings in the G8 report:**

1. extraction after the approval, in one run;
2. interval verdicts (the E11 rule);
3. the C4 combination;
4. the relative C5 thresholds;
5. the stratified two-level bootstrap for C3;
6. the E12 ledger reconciliation.

Only the items below change. Everything else in `preregistration.md` stands.

## 1. C5: a floor rule (user-specified)

If p_f ≤ 2/6, C5 is **inconclusive**: there is no room for a drop.

Order of application (`analyze_e13_v2.c5_verdict`):

1. **Not estimable** if a group has no built harness.
2. **Inconclusive** if 3 k_f ≤ n_f, that is, p_f ≤ 2/6. The comparison is exact for any n_f. This step also covers k_f = 0, which `preregistration.md` had called not estimable.
3. Otherwise, the relative thresholds:
   - supported if p_n ≤ p_f / 2;
   - not supported (no substantial drop) if p_n ≥ (7/8) p_f;
   - inconclusive otherwise.

With 6 f harnesses:

| f harnesses with the principle | n harnesses with the principle: supported | inconclusive | not supported |
| ---: | --- | --- | --- |
| 6 | 0-3 | 4-5 | 6 |
| 5 | 0-2 | 3-4 | 5-6 |
| 4 | 0-2 | 3 | 4-6 |
| 3 | 0-1 | 2 | 3-6 |
| 0-2 | none | all | none |

## 2. Run freeze

- **Superseded freeze.** `freeze.json` (`d51a6031…`) was made before this decision and is kept unchanged. No call was made under it.
- **New run freeze.** `freeze-g8.json` includes `g8_decision.json`, this amendment, and the amended code. It supersedes `freeze.json`.
- **Where it is checked.** Construction (before every attempt), extraction, and the subset step check `freeze-g8.json` (`build_e13_harnesses_v2.RUN_FREEZE`). The evaluation freeze `freeze-eval.json` follows in the pipeline, as preregistered.

## 3. ID hashes only in git

The user asked that the committed preregistration contain ID hashes only.

- **The ID list is kept out of git.** The list was removed from `preregistration.json`, which keeps the count, `ids_sha256` (`d68604bd…`), `ids_text_sha256`, and the sha256 of the ID record. `data/unused225_ids_v2.json` (the list) is in `.gitignore`.
- **The scripts check the IDs against the hash.** They read the IDs from that local record and check them against the preregistered `ids_sha256` (`e13_subset_v2.preregistered_ids`, `prepare_e13_v2.require_approval_and_ids`).
- **The list can be reproduced.** `scripts/e13_ids_v2.py` rebuilds the record from committed files: `data/manifest.json` minus `data/test_samples_v2.json` option_A.
- **The IDs were already derivable.** All 375 held-out IDs have been in the pushed `data/manifest.json` since commit `8c3011a`, and test150 in `data/test_samples_v2.json` since `33c7744`. So the 225 IDs could already be derived; leaving the list out changes how the commit looks, not what is public.

## Deviations

None so far.
