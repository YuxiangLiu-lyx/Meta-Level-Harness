"""Protocol v2 policy-generation runner core: preregistered order, resume, stop rules."""
import json
from pathlib import Path
import random
import re

from .backend import digest

# A batch stops when unresolved evaluations exceed this share of its planned evaluations.
VERIFIER_UNRESOLVED_STOP_SHARE = 0.02
# Freeze names inside an experiment directory: `freeze` (freeze.json) or `freeze-<suffix>`.
FREEZE_NAME = re.compile(r'freeze(-[a-z0-9][a-z0-9-]*)?')


def freeze_file(base, name='freeze'):
    """Path of the named freeze in an experiment directory; rejects any other name."""
    if not FREEZE_NAME.fullmatch(name):
        raise ValueError('Invalid freeze name: ' + repr(name))
    return Path(base) / f'{name}.json'


def build_plan(experiment_id, unit_sets, split_ids, order_seed):
    """Scenario-major order.

    unit_sets: [{"split": name, "units": [{"harness": id, "generation_run": "g1"}, ...]}].
    Every scenario in the union of the named splits is placed in one fixed random
    permutation (Python random.Random(order_seed).shuffle of the sorted union). For the
    k-th scenario, its units (concatenated over the unit sets that contain it, in spec
    order) are rotated left by k modulo their count, then run in that order."""
    membership = {}
    for spec in unit_sets:
        for sid in split_ids[spec['split']]:
            membership.setdefault(sid, []).extend(spec['units'])
    scenarios = sorted(membership)
    rng = random.Random(order_seed)
    rng.shuffle(scenarios)
    entries = []
    for k, sid in enumerate(scenarios):
        units = membership[sid]
        if len({(u['harness'], u['generation_run']) for u in units}) != len(units):
            raise ValueError('Duplicate harness/generation unit for ' + sid)
        r = k % len(units)
        for unit in units[r:] + units[:r]:
            entries.append({'index': len(entries), 'scenario_position': k, 'scenario_id': sid,
                            'harness': unit['harness'], 'generation_run': unit['generation_run'],
                            'task_id': f"{unit['harness']}-{unit['generation_run']}-{sid}"})
    if len({e['task_id'] for e in entries}) != len(entries):
        raise ValueError('Task identities are not unique')
    return {'experiment_id': experiment_id, 'order_seed': order_seed, 'unit_sets': unit_sets,
            'scenario_permutation': scenarios, 'entries': entries, 'planned_generations': len(entries),
            'plan_sha256': digest(entries)}


def stop_for_unresolved(unresolved, planned):
    return unresolved > VERIFIER_UNRESOLVED_STOP_SHARE * planned


def parse_policy(result, parse_json):
    """v1 rule: only a JSON object with exactly the `policy` key yields a policy."""
    if result['status'] != 'COMPLETED':
        return None
    try:
        value = parse_json(result['final_response'])
    except (ValueError, TypeError):
        return None
    if isinstance(value, dict) and set(value) == {'policy'}:
        return value['policy']
    return None


def entry_paths(base, entry):
    base = Path(base)
    return base / 'tasks' / entry['task_id'], base / 'scores' / entry['task_id']
