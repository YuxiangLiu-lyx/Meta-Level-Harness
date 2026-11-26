# Compression stage instruction: DRAFT for G0 approval (not frozen, not used)

Status: DRAFT. It is defined as `COMPRESSION_INSTRUCTION_DRAFT` in `src/harness_lab/construction_v2.py`. No run may use it until the user approves the wording at gate G0. The approved text will be frozen with E9. Any later change requires a new version.

## Stage input

The compression call is a single fresh session. Its input is built exactly like every E3 construction stage:

```text
{"study": ..., "constraints": [... six E3 constraints ...], "design_packet": <E3 packet bytes>,
 "stage_instruction": <instruction below, with numbers filled in>,
 "allowed_previous_artifact": <the selected Meta harness JSON>}
```

The input therefore consists of the common block, the design packet, and the selected Meta harness. It contains no validation results, scores, or feedback. The output schema is the unchanged `HARNESS_SCHEMA`.

## Draft instruction text

> Compress the supplied final harness into a shorter final reusable harness for the same task, using the same common design packet. Keep the instructions and checks that matter most for producing correct policies, and remove redundancy. The editable instruction_blocks plus checklist must total at most {max_words} whitespace-delimited words, which is half of the supplied harness's {input_words} words. Return the entire compressed final harness JSON. No new evaluation or feedback is available.

The two numbers are filled in mechanically:

- `input_words` is the editable word count of the selected harness, counted as `validate_harness` counts it.
- `max_words` = floor(0.5 × `input_words`).

For example, the existing Meta r01 harness has 371 words, so `max_words` would be 185. The actual source harness is selected only after E8.

## Validity rule

The output must pass `validate_harness` (same schema, English only, 1 to 500 words) and have at most `max_words` editable words. Otherwise it is `DESIGN_INVALID`: it is kept and replaced once by a fresh attempt (a2). Timeouts and transport failures follow the v1.1 single-retry rule.

## Wording choices for the reviewer

1. The instruction states an explicit numeric limit rather than "half" alone, because the model cannot reliably count words without a stated target.
2. "Keep the instructions and checks that matter most for producing correct policies" asks the model to preserve usefulness. It adds no task-specific content: no mention of types, Cedar features, or observed failures. An alternative, more neutral sentence would be "Preserve the supplied harness's intent while removing redundancy."
3. The final sentence mirrors the E3 Refine revision instruction ("No new evaluation or feedback is available").
