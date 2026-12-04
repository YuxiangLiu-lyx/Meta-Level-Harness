"""Protocol v2.1 harness handling: accept the exact null harness (no instruction blocks, no checklist).

The v1 validator rejects a harness with zero editable words, but E11 needs one. This module handles
only that case and delegates every other harness to the unchanged v1 functions in protocol.py, so
their model input stays byte-identical.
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
    """Model input: the v1 JSON construction, minus its non-empty word check for the exact null harness only."""
    if not is_null_harness(harness):
        return generation_input(scenario, harness, public)
    value = {'public_instructions': public, 'harness': harness}
    for key in harness['input_order']:
        value[key] = scenario[key]
    assert set(value) == {'public_instructions', 'harness', 'requirements', 'schema'}
    return json.dumps(value, ensure_ascii=True, indent=2)
