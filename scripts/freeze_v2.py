"""Protocol v2 freezes: freeze JSON plus snapshot zip; never overwrites.

  freeze_v2.py                                            # E6 Phase 0 freeze (freeze.json, snapshot.zip)
  freeze_v2.py --experiment E6-20261126-v2-infra --name freeze-g0 --kind g0-amendment
  freeze_v2.py --experiment E7-<date>-construction --kind construction    # Phase 1 experiments: freeze.json

Every freeze covers all v2 code, scripts, tests, configs, data, harnesses (v1 and v2),
the protocol, agent rules, and E6 preregistration records, plus the experiment's own
plan/spec/decision/data-preparation files. Phase 1 scripts check `<experiment>/freeze.json`
before every call.

Before writing anything, the full test suite runs with the pinned interpreter (protocol v2
process rule, adopted at G2). Any failure or error refuses the freeze. The test output is
kept next to the freeze as `<name>-tests.log` and summarized in the freeze metadata.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

from harness_lab.backend import digest
from harness_lab.construction_v2 import COMPRESSION_INSTRUCTION_SHA256
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze, create_freeze

E6 = Path('artifacts/experiments/E6-20261126-v2-infra')


def common_files():
    names = [*Path('src/harness_lab').glob('*.py'), *Path('scripts').glob('*.py'), Path('scripts/launch_v2.sh'),
             *Path('tests').glob('*.py'), *Path('configs').glob('*.json'), Path('configs/public_instructions.txt'),
             *Path('data').glob('*.json'), *Path('data').glob('*.jsonl'), Path('artifacts/design_packet.json'),
             *Path('artifacts/harnesses').glob('*.json'), *Path('artifacts/harnesses_v2').glob('*.json'),
             Path('docs/RESEARCH_PROTOCOL.md'), Path('AGENTS.md'), E6 / 'environment.json', E6 / 'data_preparation.json',
             *(E6 / 'preregistered_specs').glob('*.json')]
    for optional in [Path('CLAUDE.md'), Path('docs/agent_tasks/PROMPT_v2_experiments.md'), E6 / 'g0_decisions.json',
                     Path('artifacts/experiments/E8A-20261126-validation-analysis/test_configuration_proposed.json')]:
        if optional.exists():
            names.append(optional)
    return names


def run_full_test_suite():
    """Run every test with the pinned interpreter; return (summary, output). The caller refuses on failure."""
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': 'src'}
    command = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests']
    proc = subprocess.run(command, capture_output=True, text=True, cwd=REPO, env=env)
    output = proc.stdout + proc.stderr
    ran = re.findall(r'^Ran (\d+) tests? in ', output, re.M)
    passed = proc.returncode == 0 and bool(re.search(r'^OK\b', output, re.M))
    summary = {'command': 'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ' + ' '.join(command[1:]),
               'interpreter': sys.executable, 'returncode': proc.returncode, 'tests_ran': int(ran[-1]) if ran else None,
               'result': 'OK' if passed else 'FAILED', 'skipped': sum(int(n) for n in re.findall(r'skipped=(\d+)', output)),
               'output_sha256': digest(output.encode()), 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    return summary, output


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', default=str(E6.name))
    parser.add_argument('--name', default='freeze')
    parser.add_argument('--kind', default='phase0')
    args = parser.parse_args()
    env = require_v2_environment()
    base = Path('artifacts/experiments') / args.experiment
    freeze = REPO / base / f'{args.name}.json'
    snapshot = REPO / base / ('snapshot.zip' if args.name == 'freeze' else f'snapshot-{args.name.removeprefix("freeze-")}.zip')
    tests_log = REPO / base / f'{args.name}-tests.log'
    if freeze.exists() or snapshot.exists() or tests_log.exists():
        raise SystemExit('Freeze, snapshot, or test log exists; never overwrite')
    tests, output = run_full_test_suite()
    if tests['result'] != 'OK':
        sys.stderr.write(output[-4000:])
        raise SystemExit('Full test suite did not pass; refusing to freeze')
    tests_log.parent.mkdir(parents=True, exist_ok=True)
    tests_log.write_text(output)
    own = [p for p in [base / 'plan.json', base / 'spec.json', base / 'g2_decision.json', base / 'data_preparation.json',
                       base / 'pre_existing_upstream_bytecode.json', base / 'freeze-config.json',
                       base / 'preregistration.json', base / 'preregistration.md', base / 'freeze-rule.json', base / 'g4_report.md',
                       base / 'g4_decision.json', base / 'preregistration_g4_amendment.md', base / 'preregistration_g4_amendment.json',
                       base / 'freeze-subset-rule.json', base / 'freeze.json',
                       base / 'g5_decision.json', base / 'construction_plan.json', base / 'g6_report.md',  # E12 (G5 decision)
                       base / 'g6_decision.json', base / 'preregistration_g6_amendment.md',  # E12 (G6 decision)
                       base / 'preregistration_g6_amendment.json', base / 'freeze-variant-rule.json', base / 'freeze-g6.json',
                       base / 'construction_metrics.json', base / 'construction_attempts.jsonl',
                       base / 'g8_decision.json', base / 'preregistration_g8_amendment.md',  # E13 (G7, G8 decisions)
                       base / 'freeze-g8.json']
           if (REPO / p).exists() and p != base / f'{args.name}.json']
    # E11 rule outputs, pre-G4 zero-call analyses, G4-amendment subset; E12 zero-call outputs and modified packet.
    for sub in ('rules', 'zero_call', 'subset', 'packet'):
        own += sorted(p.relative_to(REPO) for p in (REPO / base / sub).rglob('*') if p.is_file())
    files = sorted(set(common_files() + own))
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=REPO).stdout.strip()
    dirty = bool(subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True, cwd=REPO).stdout.strip())
    samples = json.loads((REPO / 'data/test_samples_v2.json').read_text())
    prep = json.loads((REPO / E6 / 'data_preparation.json').read_text())
    metadata = {
        'protocol': 'v2', 'experiment_id': args.experiment, 'kind': args.kind, 'python': env,
        'git_head_at_freeze': head, 'working_tree_dirty': dirty, 'file_hashes_are_authoritative': True,
        'attempt_cap': json.loads((REPO / 'configs/runtime_v2.json').read_text())['max_attempts'],
        'ledger': 'artifacts/task_ledger_v2.jsonl',
        'validation80_ids_sha256': prep['validation80_ids_sha256'], 'validation100_ids_sha256': prep['validation100_ids_sha256'],
        'test_sample_ids_sha256': {k: samples[k]['ids_sha256'] for k in ['option_A', 'option_A_fallback_120', 'option_B']},
        'decision_rule': 'sigma_h point estimate >= 4 pp -> Option A, else Option B',
        'seeds': {'grouping': 20261110, 'test_sample': 20261126, 'analysis': 20261126,
                  'order': {'E8': 2026112608, 'E9V': 2026112609, 'E10': 2026112610, 'E11': 2026112611, 'E12': 2026112812,
                            'E13': 2026112820},
                  'E11_analysis': 20261127, 'E11_subset_analysis': 2026112713, 'E11P_noise': 2026112801,
                  'E12_analysis': 2026112813, 'E13_analysis': 2026112821},
        'compression_instruction_sha256': COMPRESSION_INSTRUCTION_SHA256 if (REPO / E6 / 'g0_decisions.json').exists() else None,
        'g0_approved': (REPO / E6 / 'g0_decisions.json').exists(),
        'own_files': [str(p) for p in own],
        'full_test_suite': tests, 'full_test_suite_log': str(tests_log.relative_to(REPO)),
        'v1_modules_unchanged': {p: digest((REPO / p).read_bytes()) for p in
                                 ['src/harness_lab/backend.py', 'src/harness_lab/protocol.py', 'src/harness_lab/verifier.py']},
    }
    create_freeze(freeze, files, metadata)
    with zipfile.ZipFile(snapshot, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for name in json.loads(freeze.read_text())['files']:
            z.write(name, name)
    frozen = check_freeze(freeze)
    print(json.dumps({'freeze': str(freeze.relative_to(REPO)), 'files': len(frozen['files']),
                      'freeze_sha256': frozen['freeze_sha256'], 'snapshot_sha256': digest(snapshot.read_bytes())}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
