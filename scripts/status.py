"""Print progress of a protocol v2 experiment: completed/planned, failures, tokens, runner state.

Read-only; makes no model call and starts nothing.
  status.py --experiment ID [--json]
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
TOKENS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def summarize(base, repo=REPO):
    repo = Path(repo)
    plan = json.loads((base / 'plan.json').read_text()) if (base / 'plan.json').exists() else None
    attempts = []
    for path in sorted((base / 'tasks').rglob('result.json')) if (base / 'tasks').exists() else []:
        attempts.append(json.loads(path.read_text()))
    incomplete = [p.parent.relative_to(base).as_posix() for p in (base / 'tasks').rglob('input.json')
                  if not (p.parent / 'result.json').exists()] if (base / 'tasks').exists() else []
    scores = [json.loads(p.read_text()) for p in sorted((base / 'scores').rglob('score.json'))] if (base / 'scores').exists() else []
    state = json.loads((base / 'run_state.json').read_text()) if (base / 'run_state.json').exists() else None
    ledger = repo / 'artifacts/task_ledger_v2.jsonl'
    runtime = json.loads((repo / 'configs/runtime_v2.json').read_text())
    used = len(ledger.read_text().splitlines()) if ledger.exists() else 0
    progress = (base / 'progress.jsonl').read_text().splitlines() if (base / 'progress.jsonl').exists() else []
    planned = plan['planned_generations'] if plan and 'planned_generations' in plan else \
        (plan or {}).get('planned_logical_stages')
    return {
        'experiment': base.name, 'planned': planned,
        'completed_evaluations': len(scores), 'model_attempts_recorded': len(attempts),
        'generation_status': dict(Counter(a['status'] for a in attempts)),
        'score_status': dict(Counter(s['status'] for s in scores)),
        'failures': [{'task_id': a['task_id'], 'attempt_id': a.get('attempt_id'), 'status': a['status']}
                     for a in attempts if a['status'] != 'COMPLETED'],
        'incomplete_attempt_directories': incomplete,
        'tool_events': sum(a.get('tool_events', 0) for a in attempts),
        'tokens': {k: {'known_subtotal': sum(a[k] for a in attempts if a.get(k) is not None),
                       'attempts_missing': sum(a.get(k) is None for a in attempts)} for k in TOKENS},
        'elapsed_seconds_monotonic_total': sum(a.get('elapsed_seconds') or 0 for a in attempts),
        'v2_ledger': {'used': used, 'cap': runtime['max_attempts'], 'remaining': runtime['max_attempts'] - used},
        'runner': None if state is None else {**{k: state.get(k) for k in ['state', 'pid', 'started_utc', 'reason', 'detail',
                                                                           'new_attempts', 'max_new_attempts']},
                                              'process_alive': alive(state['pid']) if state.get('pid') else None},
        'last_progress': json.loads(progress[-1]) if progress else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    base = REPO / 'artifacts/experiments' / args.experiment
    if not base.is_dir():
        raise SystemExit('No such experiment: ' + args.experiment)
    s = summarize(base)
    if args.json:
        print(json.dumps(s, indent=2))
        return 0
    print(f"{s['experiment']}: {s['completed_evaluations']}/{s['planned']} evaluated; "
          f"{s['model_attempts_recorded']} model attempts; v2 ledger {s['v2_ledger']['used']}/{s['v2_ledger']['cap']}")
    print('generation:', s['generation_status'], ' score:', s['score_status'], ' tool events:', s['tool_events'])
    print('failures:', len(s['failures']), s['failures'][-5:])
    print('incomplete attempts:', s['incomplete_attempt_directories'])
    print('tokens (known subtotal / attempts missing):',
          {k: (v['known_subtotal'], v['attempts_missing']) for k, v in s['tokens'].items()})
    print('runner:', s['runner'])
    print('last progress:', s['last_progress'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
