"""Zero-call executability scan of verification plans (protocol v2 rule after E13; read-only).

  scan_plan_executability_v2.py --manifest data/manifest_X.json --output NEW_FILE

Required by docs/RESEARCH_PROTOCOL.md (rule added after E13, deviation E13-D1): after scenarios are extracted and
before any evaluation call, every verification plan of the data manifest is scanned. A failure stops the experiment
and goes to the user before the evaluation freeze. No model call, no solver run, no candidate policy.

For each manifest record (the scenario's `verification_plan.py` is loaded the way the verifier loads it,
`verifier_v2.load_plan_no_bytecode`):

- **Failures** (the pinned verifier would return UNRESOLVED for every candidate, or the material is not the frozen one):
  - the plan file differs from the SHA-256 in the manifest, or does not load;
  - the plan has no check (the verifier then marks every evaluation unresolved);
  - a check type the verifier does not run;
  - an empty or malformed principal type, resource type, or action (`Action::"name"`, optionally namespaced);
  - a missing policy file named by `reference_path` (implies, liveness, liveness-overlap) or `floor_path` (floor).
- **Warnings** (reported for review, not failures): the action name, principal type, or resource type does not occur
  as a word in the scenario's `schema.cedarschema` text.

The report lists scenario IDs, check indices, check types, and problem codes only; no plan, schema, or requirement
text. Exit status 0 only when there is no failure. Never overwrites.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, RUNTIME, load
from harness_lab.verifier_v2 import PLAN_FILE, load_plan_no_bytecode

RUNS = {'implies', 'floor', 'liveness-overlap', 'liveness', 'never-errors', 'always-denies', 'always-denies-liveness'}
PATH_FIELD = {'implies': 'reference_path', 'liveness': 'reference_path', 'liveness-overlap': 'reference_path',
              'floor': 'floor_path'}
NAME = r'[A-Za-z_][A-Za-z0-9_]*'
TYPE = re.compile(rf'{NAME}(::{NAME})*')
ACTION = re.compile(rf'({NAME}::)*Action::"([^"\\]+)"')


def word_in(text, word):
    return re.search(rf'(?<![A-Za-z0-9_]){re.escape(word)}(?![A-Za-z0-9_])', text) is not None


def check_plan(folder, plan_sha256):
    """(failures, warnings) for one scenario folder: lists of {'check_index', 'check_type', 'problem'}."""
    folder = Path(folder)
    failures, warnings = [], []
    path = folder / PLAN_FILE
    if not path.exists() or digest(path.read_bytes()) != plan_sha256:
        return [{'check_index': None, 'check_type': None, 'problem': 'plan_missing_or_hash_differs'}], []
    try:
        checks = load_plan_no_bytecode(folder)
    except Exception as error:  # noqa: BLE001 - any load error is a failure to report, not to raise
        return [{'check_index': None, 'check_type': None, 'problem': f'plan_does_not_load:{type(error).__name__}'}], []
    if not checks:
        return [{'check_index': None, 'check_type': None, 'problem': 'plan_has_no_check'}], []
    schema_path = folder / 'schema.cedarschema'
    schema = schema_path.read_text() if schema_path.exists() else None
    if schema is None:
        failures.append({'check_index': None, 'check_type': None, 'problem': 'schema_missing'})
    for i, check in enumerate(checks):
        kind = check.get('type')

        def fail(problem):
            failures.append({'check_index': i, 'check_type': kind, 'problem': problem})

        if kind not in RUNS:
            fail('check_type_not_run_by_verifier')
            continue
        types = {}
        for field in ('principal_type', 'resource_type'):
            value = str(check.get(field) or '').strip()
            if not TYPE.fullmatch(value):
                fail(f'{field}_empty_or_malformed')
            else:
                types[field] = value.split('::')[-1]
        action = ACTION.fullmatch(str(check.get('action') or '').strip())
        if not action:
            fail('action_empty_or_malformed')
        if kind in PATH_FIELD:
            target = check.get(PATH_FIELD[kind])
            if not target or not Path(target).is_file():
                fail(f'{PATH_FIELD[kind]}_missing')
        if schema is not None:
            names = {**types, **({'action': action.group(2)} if action else {})}
            for field, word in names.items():
                if not word_in(schema, word):
                    warnings.append({'check_index': i, 'check_type': kind, 'problem': f'{field}_not_in_schema_text'})
    return failures, warnings


def scan(manifest, raw_root):
    per = {}
    for record in manifest['records']:
        failures, warnings = check_plan(Path(raw_root) / record['scenario_directory_rel'], record['files'].get(PLAN_FILE))
        if failures or warnings:
            per[record['id']] = {'failures': failures, 'warnings': warnings}
    failed = sorted(s for s, v in per.items() if v['failures'])
    return {'scenarios_scanned': len(manifest['records']), 'scenarios_with_failures': len(failed), 'failed_scenarios': failed,
            'scenarios_with_warnings_only': sorted(s for s, v in per.items() if not v['failures']),
            'findings': per, 'passed': not failed}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--manifest', required=True, help='data manifest (relative to the repository)')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise SystemExit(f'{output} exists; never overwrite')
    manifest_path = REPO / args.manifest
    manifest = json.loads(manifest_path.read_text())
    report = {'check': 'zero-call verification-plan executability scan (protocol v2)', 'manifest': args.manifest,
              'manifest_sha256': digest(manifest_path.read_bytes()),
              **scan(manifest, Path(load(RUNTIME)['raw_root']))}
    write_json(output, report)
    print(json.dumps({k: report[k] for k in ('scenarios_scanned', 'scenarios_with_failures', 'failed_scenarios', 'passed')}, indent=1))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
