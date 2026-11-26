"""Protocol v2 Cedar/SymCC adapter.

Same commands, solver binaries, timeouts, outcome rules, and plan semantics as the v1
adapter (src/harness_lab/verifier.py, left unchanged; its execute/semantic_outcome are
reused). v2 changes only evidence handling:

- every evaluation writes into an immutable directory keyed by experiment ID, task
  identity, and attempt ID, and refuses to overwrite (root cause of the 61 P1 gaps);
- verification plans are compiled from source and executed without reading or writing
  bytecode caches, so nothing is written into scenario directories;
- scenario directories are checked unchanged after every evaluation.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import tempfile
import types

from . import verifier as v1
from .backend import digest, write_json
from .backend_v2 import ID_PATTERN

PLAN_FILE = 'verification_plan.py'


def load_plan_no_bytecode(folder):
    """Equivalent to v1 load_plan() but never touches __pycache__."""
    path = Path(folder) / PLAN_FILE
    module = types.ModuleType('verification_plan')
    module.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), 'exec', dont_inherit=True), module.__dict__)
    return module.get_checks()


def tree_state(folder):
    """Paths, sizes, and SHA-256 of every entry below a directory."""
    state = {}
    for path in sorted(Path(folder).rglob('*')):
        rel = path.relative_to(folder).as_posix()
        state[rel] = 'dir' if path.is_dir() else hashlib.sha256(path.read_bytes()).hexdigest()
    return state


class MaterialsChanged(RuntimeError):
    pass


class VerifierV2:
    def __init__(self, config, manifest, raw_root):
        if config.get('protocol') != 'v2':
            raise ValueError('VerifierV2 requires configs/verifier_v2.json')
        self.config = config
        self.records = {r['id']: r for r in manifest['records']}
        self.raw_root = Path(raw_root)
        self.version = digest({'code_v2': Path(__file__).read_text(), 'code_v1_helpers': Path(v1.__file__).read_text(),
                               'config': config,
                               'binaries': {k: digest(Path(config[k]).read_bytes()) for k in ['cedar', 'cvc5']}})

    def folder(self, scenario_id):
        return self.raw_root / self.records[scenario_id]['scenario_directory_rel']

    def score(self, scenario_id, policy, output_dir, experiment_id, task_id, attempt_id):
        for value in (experiment_id, task_id, attempt_id):
            if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
                raise ValueError('Invalid identity component: ' + repr(value))
        out = Path(output_dir)
        row = self.records[scenario_id]
        folder = self.folder(scenario_id)
        key = digest({'scenario': scenario_id, 'policy': policy, 'verifier': self.version, 'materials': row['files'],
                      'experiment_id': experiment_id, 'task_id': task_id, 'attempt_id': attempt_id})
        if (out / 'score.json').exists():
            saved = json.loads((out / 'score.json').read_text())
            if saved['cache_key'] != key:
                raise RuntimeError('Scoring cache mismatch; preserve evidence and choose a new version')
            return saved
        if out.exists():
            raise RuntimeError(f'Incomplete evaluation exists at {out}; preserve it and diagnose explicitly')
        raw = self.raw_root / 'verifier_v2' / experiment_id / task_id / attempt_id
        if raw.exists():
            raise RuntimeError(f'Verifier log directory exists at {raw}; refusing to overwrite')
        before = tree_state(folder)
        for name, sha in row['files'].items():
            if digest((folder / name).read_bytes()) != sha:
                raise MaterialsChanged('Evaluation material changed after data freeze: ' + name)
        out.mkdir(parents=True)
        raw.mkdir(parents=True, exist_ok=False)
        result = {'scenario_id': scenario_id, 'cache_key': key, 'verifier_version': self.version, 'protocol': 'v2',
                  'experiment_id': experiment_id, 'task_id': task_id, 'attempt_id': attempt_id,
                  'status': 'OUTPUT_INVALID', 'syntax_valid': None, 'schema_valid': None,
                  'checks': [], 'semantic_check_count': 0, 'raw_directory': str(raw),
                  'raw_directory_rel': raw.relative_to(self.raw_root).as_posix()}
        if isinstance(policy, str) and policy.strip():
            self._evaluate(policy, folder, raw, result)
        result['confirmed_overgrant'] = any(c['status'] == 'FAIL' and c['type'] == 'implies' for c in result['checks'])
        result['confirmed_overdeny'] = any(c['status'] == 'FAIL' and c['type'] in {'floor', 'liveness-overlap', 'liveness', 'always-denies-liveness'}
                                           for c in result['checks'])
        result['raw_sha256'] = {p.name: digest(p.read_bytes()) for p in sorted(raw.iterdir()) if p.is_file()}
        if tree_state(folder) != before:
            write_json(out / 'materials_changed.json', {'before': before, 'after': tree_state(folder)})
            raise MaterialsChanged('Evaluation modified the scenario directory: ' + str(folder))
        write_json(out / 'score.json', result)
        return result

    def _evaluate(self, policy, folder, raw, result):
        # Mirrors v1 Verifier.score() command-for-command.
        with tempfile.TemporaryDirectory(prefix='cedar-score-') as tmp:
            candidate = Path(tmp) / 'candidate.cedar'
            candidate.write_text(policy)
            schema = folder / 'schema.cedarschema'
            command = [self.config['cedar'], 'validate', '--schema', str(schema), '--policies', str(candidate)]
            gate = v1.execute(command, self.config['validate_timeout_seconds'])
            write_json(raw / 'validate.json', {'command': command, **gate})
            if gate['timeout'] or gate['returncode'] not in [0, 1, 3]:
                result['status'] = 'EVALUATION_UNRESOLVED'
                return
            if gate['returncode'] == 1:
                result.update(status='SYNTAX_FAIL', syntax_valid=False, schema_valid=False)
                return
            if gate['returncode'] == 3:
                result.update(status='SCHEMA_FAIL', syntax_valid=True, schema_valid=False)
                return
            result.update(syntax_valid=True, schema_valid=True)
            checks = load_plan_no_bytecode(folder)
            result['semantic_check_count'] = len(checks)
            for i, check in enumerate(checks):
                kind = check['type']
                inverse = kind in {'liveness-overlap', 'liveness', 'always-denies-liveness'}
                command = [self.config['cedar'], 'symcc', '--cvc5-path', self.config['cvc5'],
                           '--principal-type', check['principal_type'], '--action', check['action'],
                           '--resource-type', check['resource_type'], '--schema', str(schema), '--counterexample']
                if kind == 'implies':
                    command += ['implies', '--policies1', str(candidate), '--policies2', check['reference_path']]
                elif kind == 'floor':
                    command += ['implies', '--policies1', check['floor_path'], '--policies2', str(candidate)]
                elif kind in {'liveness-overlap', 'liveness'}:
                    command += ['disjoint', '--policies1', str(candidate), '--policies2', check['reference_path']]
                elif kind in {'never-errors', 'always-denies', 'always-denies-liveness'}:
                    command += ['always-denies' if kind == 'always-denies-liveness' else kind, '--policies', str(candidate)]
                else:
                    result['checks'].append({'name': check['name'], 'type': kind, 'status': 'UNRESOLVED'})
                    continue
                run = v1.execute(command, self.config['timeout_seconds'])
                write_json(raw / f'check-{i:02}.json', {'command': command, **run})
                result['checks'].append({'name': check['name'], 'type': kind, 'status': v1.semantic_outcome(run, inverse),
                                         'elapsed_seconds': run['elapsed_seconds'],
                                         'raw_sha256': digest((raw / f'check-{i:02}.json').read_bytes())})
            states = [r['status'] for r in result['checks']]
            if not states or 'UNRESOLVED' in states:
                result['status'] = 'EVALUATION_UNRESOLVED'
            else:
                result['status'] = 'PASS' if all(x == 'PASS' for x in states) else 'SEMANTIC_FAIL'
