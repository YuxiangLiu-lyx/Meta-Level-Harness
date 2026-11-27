# E8 supplementary S2: harness content versus error types (EXPLORATORY)

Status: IMPLEMENTED, EXECUTED, ANALYZED. 0 model calls and 0 solver runs. The user requested this at G2. It is **exploratory and not preregistered**: descriptive only, with no p-values and no inference. Existing E8 results are unchanged, and no harness was edited.

## Research question

Do simple, mechanically counted properties of the 16 automatic harnesses (length, restrictive or default-deny wording, mentions of typed operations such as datetime or decimal) go along with their overdeny, overgrant, and schema/type failure counts?

## Hypothesis

None preregistered.

## Setup and controlled variables

- **Script.** `scripts/harness_content_v2.py --outcomes E8-20261126-validation100`. Output: `results.json`, which includes each harness file's SHA-256.
- **Features.** Case-insensitive regex counts over the editable text (instruction blocks plus checklist). The lexicon is fixed in the script and recorded in `results.json`; it was fixed before any correlation was computed:
  - default-deny / forbid terms (default deny, forbid, deny, least privilege, fail closed, …);
  - general restrictive terms (only, must not, never, do not, unless, restrict…, exclud…, …);
  - typed-operation terms: datetime, decimal, duration, IP, and extension method names.
- **Outcomes.** E8 validation100, generation run g1. They exist only for r01-r04 of each method, so correlations use **n = 8** harnesses. r05-r08 are listed with features only.
- **Correlations.** Spearman (average ranks for ties) and Pearson.

## Execution status

Complete for all 16 harnesses (features) and the 8 harnesses with outcomes.

## Results

**Typed operations.** **None of the 16 automatic harnesses mentions datetime, decimal, duration, or IP addresses.** The only typed-operation matches are generic "extension" or comparison-method words: 6 harnesses with 1-2 mentions each, 7 mentions in total, 6 of them in Refine harnesses.

**Features** (editable words; default-deny terms; restrictive terms):

| Harness | Words | Default-deny | Restrictive | Overdeny | Overgrant | Schema/type |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Meta r01 | 371 | 3 | 16 | 53 | 44 | 6 |
| Meta r02 | 394 | 3 | 20 | 56 | 44 | 0 |
| Meta r03 | 353 | 1 | 17 | 38 | 46 | 4 |
| Meta r04 | 394 | 6 | 15 | 38 | 46 | 3 |
| Meta r05-r08 | 339-405 | 2-3 | 12-17 | — | — | — |
| Refine r01 | 437 | 5 | 19 | 45 | 48 | 2 |
| Refine r02 | 427 | 3 | 19 | 45 | 52 | 1 |
| Refine r03 | 421 | 4 | 21 | 55 | 49 | 4 |
| Refine r04 | 409 | 5 | 14 | 57 | 49 | 3 |
| Refine r05-r08 | 423-444 | 2-4 | 14-16 | — | — | — |

**Largest Spearman correlations** (n = 8; the full grid is in `results.json`):

| Feature | Outcome | Spearman |
| --- | --- | ---: |
| editable words | overgrant | +0.72 |
| instruction blocks | schema/type failures | −0.70 |
| extension/comparison terms | overdeny | +0.55 |
| checklist items | overdeny | +0.54 |
| editable words | schema/type failures | −0.50 |

Restrictive wording shows little association: total restrictive terms have Spearman +0.24 with overdeny and +0.28 with overgrant.

## Error analysis

The datetime/decimal/duration/IP correlations are undefined because every count is zero.

## Interpretation

- **Exploratory only.** With 8 harnesses, any single correlation is unstable.
- **Method confound.** The largest one, length vs. overgrant, is confounded with method. Refine harnesses are longer (mean 430 vs. 371 words) and also have more overgrant scenarios (mean 49.5 vs. 45.0 for r01-r04).
- **No support for the restrictive-wording idea.** The counts give no support for the idea that more restrictive or default-deny wording goes with more overdeny.
- **Clearest descriptive fact.** No automatic harness gives any guidance on typed Cedar operations (datetime, decimal, duration, IP). This is consistent with the midterm's suggestion to study shared type/operator guidance as a controlled diagnostic, but it does not test that suggestion.

## Limitations

- Lexical counts are crude. They miss paraphrases (for example, "time" without "datetime") and do not measure meaning.
- The outcomes come from one generation run per harness.
- No test-set outcomes were used. The same script can run on E10 g1 outcomes (n = 16) after the test, also as exploratory.

## Next action

Optional, after E10: `harness_content_v2.py --outcomes E10-20261126-test`, reported as exploratory.

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B scripts/harness_content_v2.py --outcomes E8-20261126-validation100 --output <new dir>
```
