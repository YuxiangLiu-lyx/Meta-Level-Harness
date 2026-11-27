"""Protocol v2.1 harness handling: an explicit null-harness case for E11 (exploratory).

The v1 validator (`protocol.validate_harness`) rejects a harness with zero editable words, and
`protocol.generation_input` validates every harness before building the model input. E11-NH needs
a harness with no instruction blocks and no checklist. This module adds exactly that one case and
delegates every other harness to the unchanged v1 functions, so their behaviour and the generated
model input stay byte-identical. `protocol.py` itself is not modified.
"""
import json

from .protocol import generation_input, validate_harness

NULL_HARNESS_ID = 'e11-null'
NULL_HARNESS = {'instruction_blocks': [], 'input_order': ['requirements', 'schema'], 'checklist': []}


def is_null_harness(harness):
    """True only for the exact null harness: both lists empty and input order requirements, schema."""
    return (isinstance(harness, dict) and list(harness) == list(NULL_HARNESS) and harness['instruction_blocks'] == []
            and harness['checklist'] == [] and harness['input_order'] == ['requirements', 'schema'])


def validate_harness_v21(harness):
    """0 for the exact null harness; otherwise exactly `protocol.validate_harness`."""
    if is_null_harness(harness):
        return 0
    return validate_harness(harness)


def generation_input_v21(scenario, harness, public):
    """Model input. For the exact null harness the same JSON construction as `protocol.generation_input`
    is used without the non-empty word check; every other harness goes through the v1 function."""
    if not is_null_harness(harness):
        return generation_input(scenario, harness, public)
    value = {'public_instructions': public, 'harness': harness}
    for key in harness['input_order']:
        value[key] = scenario[key]
    assert set(value) == {'public_instructions', 'harness', 'requirements', 'schema'}
    return json.dumps(value, ensure_ascii=True, indent=2)
