# E10A supplementary: harness content versus test-set error types (EXPLORATORY)

Status: IMPLEMENTED, EXECUTED, ANALYZED. 0 model calls and 0 solver runs. **Exploratory and not preregistered.** It is descriptive only, with no p-values and no inference. It extends E8 supplementary S2 (n = 8, validation100) to the E10 test outcomes, where all 16 automatic harnesses have results. The lexicon, features, and script are unchanged from S2. No harness was edited.

## Research question

Do mechanically counted harness text features go along with test-set overdeny, overgrant, and schema/type failure counts across the 16 automatic harnesses?

## Hypothesis

None preregistered.

## Setup and controlled variables

- **Script and output.** `scripts/harness_content_v2.py --outcomes E10-20261126-test`, written to `results.json`.
- **Features.** Fixed lexicon over instruction blocks plus checklist. See `E8/supplementary/S2-harness-content/report.md`.
- **Outcomes.** E10 g1, n = 150 scenarios per harness. Spearman (average ranks) and Pearson correlations, n = 16.

## Execution status

Complete for all 16 harnesses.

## Results

- **No typed-operation guidance.** As before, none of the 16 harnesses mentions datetime, decimal, duration, or IP addresses, so those correlations are undefined.
- **Largest Spearman correlations with the three requested outcomes** (n = 16):

| Feature | Outcome | Spearman | Pearson |
| --- | --- | ---: | ---: |
| extension/comparison terms (0-2 per harness) | overdeny | +0.49 | +0.46 |
| checklist items | overdeny | +0.37 | +0.40 |
| extension/comparison terms | schema/type failures | −0.33 | −0.42 |
| restrictive terms | overdeny | +0.27 | +0.40 |
| default-deny terms | overdeny | +0.11 | +0.03 |
| editable words | overgrant | +0.08 | +0.03 |

  The full grid is in `results.json`.

- **Length versus overgrant.** The validation-set association (+0.72 at n = 8) did not recur: on the test set it is +0.08.
- **Syntax failures.** Editable words versus syntax failures has Spearman −0.50. All 6 syntax failures are in Meta harnesses, which are shorter than Refine harnesses, so this is a method confound.

## Error analysis

None. Undefined correlations come from constant (all-zero) features.

## Interpretation

- **No consistent associations.** No feature shows a strong or consistent association with the error types. The largest one, +0.49, is between a feature counting 0-2 mentions and overdeny. The validation-set pattern did not replicate.
- **Restrictive wording.** Again, the counts give no support for the idea that restrictive or default-deny wording goes with more overdeny.
- **Typed operations.** The descriptive fact that remains is the absence of typed-operation guidance in every automatic harness.

## Limitations

- Lexical counts are crude and do not measure meaning.
- Each harness has one generation run.
- Method and length are confounded.
- With 16 harnesses and many feature-outcome pairs, some correlations of this size are expected by chance.

## Next action

None.

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/harness_content_v2.py --outcomes E10-20261126-test --output <new dir>
```
