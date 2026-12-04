# E14RA-20261204-direct8-analysis: the frozen E14 analysis of E14R (zero model calls)

**Status.** IMPLEMENTED, TESTED, EXECUTED, ANALYZED. EXPLORATORY, post hoc. The analysis used the saved E14R results only: 0 model calls and 0 solver runs. The write-up is in [`../E14R-20261203-direct8/report.md`](../E14R-20261203-direct8/report.md).

## `results.json` (`63999a1a…`)

- **When it ran.** On 2026-12-04, once, after the E14R integrity check passed:

  `scripts/analyze_e14_v2.py --experiment E14R-20261203-direct8 --output artifacts/experiments/E14RA-20261204-direct8-analysis/`
- **Code.** `scripts/analyze_e14_v2.py` is unchanged since the E14 freeze (`443373b7…`) and is listed in the E14R freeze (`92ce9c30…`).
- **Input checks.** Before computing anything, the script checks:
  - the plan units;
  - the harness hashes;
  - the test150 IDs (`7546291504af…`);
  - the frozen E11 subset rule, and its output for test150 (S 37, R 113).
- **Settings.** 100,000 replicates, seed 2026120315, type-7 95% percentile intervals.
- **Labels.** The frozen code labels the batch "E14"; every row comes from E14R.
- **P1.** mean(Direct) − Manual, success: −6.58 pp [−12.33, −1.25]. **Supported.**
- **Also in the file** (descriptive, as preregistered):
  - Direct − Manual for overdeny and overgrant;
  - the P2 cross-batch anchored contrasts (E14R, Meta E10, Refine E10, and Direct r01-r03 E12), with their differences;
  - Manual across E10, E11, E12, and E14R;
  - Direct − Manual on S, R, and S − R;
  - each harness − Manual;
  - per-unit rates and status counts.

The script refuses an existing output directory.

## Supplement: each draft against the revision built from it (`supplementary_draft_vs_revision/`)

**Status.** POST HOC and CROSS-BATCH; descriptive only, with no verdict.

- **Request.** The user requested this at G11 (2026-12-04), after the E14R results were known. It was not preregistered, and the E14 preregistration had listed it as "not analyzed". 0 model calls.
- **Command.** `scripts/posthoc_e14_pairs_v2.py --output …/supplementary_draft_vs_revision`. Script sha256 `a951f7cb…`; output `results.json` `369200fe…`.
- **Pairs.** Pair k joins Direct draft `e14-draft-rk`, evaluated in E14R (2026-12-04), and `refine-rk`, the revision the Refine procedure built from exactly that draft, evaluated in E10 (2026-11-26).
  - The pairing comes from `E14R/zero_call/draft_identity.json`.
  - Each revision's hash equals the harness E10 evaluated.
  - Both batches cover the same 150 test150 scenarios. S (37) and R (113) come from the frozen E11 subset output.
- **Statistic.** draft − revision, in pp, for each pair and pooled (the mean of the 8 pair differences).
  - **Anchored variant.** (draft − Manual E14R) − (revision − Manual E10). Its point estimate equals the P2 "E14R contrast − Refine contrast", but here the pairs are resampled together.
- **Interval.** A paired two-level percentile bootstrap. Each replicate draws, in order:
  1. 8 pair indices with replacement (a draft and its revision move together);
  2. one resample of all 150 scenarios;
  3. one resample within S and one within R.

  100,000 replicates, seed 2026120401, type-7 95% intervals. A single pair's interval is therefore a paired scenario bootstrap.
- **Batch effect.** It is not separable from the draft-revision difference. Manual moved by +0.67 pp in success and +4.00 pp in overdeny between E10 and E14R.

### Pooled over the 8 pairs (pp)

| draft − revision | All | S | R | S − R |
| --- | --- | --- | --- | --- |
| Success | +3.58 [+0.25, +7.50] | +7.09 [−0.68, +17.91] | +2.43 [−0.77, +5.86] | +4.66 [−3.69, +15.85] |
| Overdeny | −3.33 [−8.83, +1.75] | −9.46 [−22.97, +2.03] | −1.33 [−6.08, +3.10] | −8.13 [−20.94, +2.98] |
| Overgrant | +2.83 [+0.17, +5.67] | +5.07 [−1.35, +12.50] | +2.10 [−1.22, +5.75] | +2.97 [−5.31, +11.65] |
| Success, Manual-anchored | +2.92 [−2.00, +8.17] | +4.39 [−5.07, +16.22] | +2.43 [−3.10, +8.08] | +1.96 [−8.86, +14.78] |
| Overdeny, Manual-anchored | −7.33 [−14.67, −0.25] | −6.76 [−20.95, +6.08] | −7.52 [−15.38, +0.11] | +0.77 [−14.08, +14.80] |
| Overgrant, Manual-anchored | +4.83 [+0.50, +9.42] | +10.47 [+2.03, +20.61] | +2.99 [−2.21, +8.41] | +7.49 [−3.26, +19.40] |

**Mean rates (%).** Each cell is success / overdeny / overgrant.

| Side | All | S | R |
| --- | --- | --- | --- |
| Drafts (E14R) | 30.75 / 43.83 / 46.08 | 26.69 / 62.16 / 35.14 | 32.08 / 37.83 / 49.67 |
| Revisions (E10) | 27.17 / 47.17 / 43.25 | 19.59 / 71.62 / 30.07 | 29.65 / 39.16 / 47.57 |

### Per pair (pp; paired scenario bootstrap)

| Pair | Success, all | Success, S | Success, R | Overdeny, all | Overdeny, S | Overdeny, R |
| --- | --- | --- | --- | --- | --- | --- |
| r01 | −3.33 [−7.33, +0.67] | −5.41 [−13.51, 0.00] | −2.65 [−7.08, +1.77] | +7.33 [+2.67, +12.67] | +8.11 [−2.70, +18.92] | +7.08 [+1.77, +12.39] |
| r02 | +2.00 [−2.67, +6.67] | 0.00 [0.00, 0.00] | +2.65 [−3.54, +8.85] | −4.67 [−10.67, +1.33] | −5.41 [−16.22, +5.41] | −4.42 [−11.50, +2.65] |
| r03 | +4.67 [+1.33, +8.67] | 0.00 [−8.11, +8.11] | +6.19 [+1.77, +10.62] | −3.33 [−9.33, +2.00] | +2.70 [−5.41, +10.81] | −5.31 [−12.39, +1.77] |
| r04 | +2.67 [−1.33, +6.67] | +2.70 [0.00, +8.11] | +2.65 [−2.65, +7.96] | −1.33 [−6.67, +4.00] | −5.41 [−16.22, +5.41] | 0.00 [−6.19, +6.19] |
| r05 | +10.00 [+3.33, +16.67] | +32.43 [+18.92, +48.65] | +2.65 [−4.42, +9.73] | −12.00 [−19.33, −4.67] | −35.14 [−51.35, −18.92] | −4.42 [−12.39, +3.54] |
| r06 | +6.00 [+1.33, +11.33] | +16.22 [+5.41, +29.73] | +2.65 [−2.65, +7.96] | −9.33 [−15.33, −3.33] | −27.03 [−43.24, −10.81] | −3.54 [−9.73, +2.65] |
| r07 | +1.33 [−2.00, +5.33] | −2.70 [−8.11, 0.00] | +2.65 [−1.77, +7.08] | +3.33 [−1.33, +8.00] | +2.70 [−8.11, +13.51] | +3.54 [−0.88, +8.85] |
| r08 | +5.33 [+0.67, +10.00] | +13.51 [+2.70, +24.32] | +2.65 [−2.65, +7.96] | −6.67 [−13.33, −0.67] | −16.22 [−29.73, −2.70] | −3.54 [−10.62, +3.54] |

`results.json` also holds:

- overgrant for every pair;
- S − R for every pair;
- each unit's rates on all, S, and R, Manual in both batches included.

### Reading

- **Pooled.** The drafts are ahead of their revisions on success by +3.58 pp. After anchoring on each batch's Manual, the gap is +2.92 pp, and its interval contains 0.
- **Where the gap comes from.** Three pairs (r05, r06, r08) are ahead on S by +13.5 to +32.4 pp, with overdeny on S lower by 16 to 35 pp.
- **The other pairs.** The other five pairs differ on S by −5.4 to +2.7 pp in success.
- **Not the cause.** These are cross-batch, post hoc descriptions. They do not show that the revision step causes the difference.
