# E8 supplementary S1: drift check against E4, and validation20/validation80 subset rates

Status: IMPLEMENTED, EXECUTED, ANALYZED. 0 model calls and 0 solver runs; saved results only. The user requested this at G2. It is **not preregistered** and is descriptive only. Existing E8 results are unchanged.

## Research question

1. Did Manual, Meta r01, and Refine r01 behave differently on the same validation20 scenarios in E8 (2026-11-26) than in E4 (2026-11-10)?
2. How do success rates differ between the validation20 and validation80 subsets of validation100?

## Hypothesis

None. This is a descriptive check.

## Setup and controlled variables

- **Script.** `scripts/drift_check_v2.py --e8 E8-20261126-validation100`. Output: `results.json`.
- **Same model input.** Pairing is by scenario. For every pair, the model input (prompt bytes) was compared directly: **20/20 identical** for each of the three harnesses. The runtime binary, model, and effort are the same.
- **Differences between E4 and E8.**
  - Protocol: v1.1 vs. v2.
  - Verifier: v1 vs. v2. E6S reproduced all 18 E1 control outcomes under v2, but E4 policies were not re-scored, so verifier drift and model drift are not separated.
  - Calendar time: 16 days apart.
- **Statistics.** McNemar p-values are exact two-sided binomial tests on the discordant pairs. They are descriptive only.

## Execution status

Complete. Every pair was found, and token usage is known for every final attempt.

## Results

**Drift on validation20** (E4 → E8 generation run g1):

| Harness | E4 pass | E8 g1 pass | Diff | E4-only / E8-only | McNemar p | Identical status | Mean input tokens E4 → E8 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Manual | 12/20 | 11/20 | −5 pp | 1 / 0 | 1.000 | 19/20 | 9,706.0 → 9,710.4 |
| Meta r01 | 9/20 | 10/20 | +5 pp | 1 / 2 | 1.000 | 17/20 | 10,034.8 → 10,038.4 |
| Refine r01 | 11/20 | 11/20 | 0 pp | 0 / 0 | 1.000 | 19/20 | 10,115.7 → 10,119.9 |

**Same-time regeneration reference** (E8 g1 vs. E8 g2, the same harness and inputs):

| Harness | Scenarios | g1 → g2 | g1-only / g2-only | Identical status |
| --- | --- | --- | --- | ---: |
| Meta r01 | validation20 | 10 → 10 | 0 / 0 | 19/20 |
| Meta r01 | validation100 | 28 → 30 | 1 / 3 | 93/100 |
| Refine r01 | validation20 | 11 → 10 | 1 / 0 | 19/20 |
| Refine r01 | validation100 | 37 → 35 | 4 / 2 | 92/100 |

Comparing E4 with E8 g2 gives Meta r01 9 → 10 (1/2 discordant) and Refine r01 11 → 10 (1/0).

**Confirmed overgrant / overdeny on validation20** (E4 → E8 g1):

| Harness | Overgrant | Overdeny |
| --- | --- | --- |
| Manual | 8 → 8 | 4 → 5 |
| Meta r01 | 6 → 7 | 6 → 7 |
| Refine r01 | 7 → 8 | 7 → 8 |

**Subset rates in E8** (validation20 n = 20, validation80 n = 80):

| Unit | validation20 | validation80 | Diff (v20 − v80) |
| --- | ---: | ---: | ---: |
| Manual | 11 (55%) | 34 (42.5%) | +12.5 pp |
| Meta r01 / r02 / r03 / r04 | 10 / 11 / 9 / 10 | 18 / 21 / 25 / 27 | +27.5 / +28.75 / +13.75 / +16.25 pp |
| Meta r01 g2 | 10 | 20 | +25.0 pp |
| Refine r01 / r02 / r03 / r04 | 11 / 12 / 8 / 11 | 26 / 22 / 18 / 16 | +22.5 / +32.5 / +17.5 / +35.0 pp |
| Refine r01 g2 | 10 | 25 | +18.75 pp |
| Direct r02 / r03 | 10 / 10 | not run | — |

## Error analysis

None. Every pairing and every input comparison succeeded.

## Interpretation

- **No meaningful drift.** With identical model inputs, the E4-to-E8 changes are no larger than same-time regeneration noise: 0-3 discordant scenarios out of 20, and 17-19/20 identical statuses.
- **A small, consistent token increase.** Mean input tokens rose by about 4 per call for all three harnesses even though the prompts are byte-identical. This suggests a small change in runtime-supplied context, for example a date string. The cause is unobserved.
- **validation20 was easier.** For every unit, validation20 was markedly easier than validation80: automatic harnesses scored about 40-60% on validation20 and about 20-34% on validation80. These are the same 20 scenarios for every unit, so this is one draw of 20 scenarios, not independent evidence. It indicates that the midterm validation20 rates overstate success on the broader validation pool.

## Limitations

- Verifier drift is not separated from model drift.
- n = 20 per harness.
- The subset contrast compares different scenario sets with different tier mixes (validation20 has no T1 or T5 scenarios); it is not a controlled comparison.

## Next action

None required. The test (E10) is unaffected; it uses neither subset.

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/drift_check_v2.py --e8 E8-20261126-validation100 --output <new dir>
```
