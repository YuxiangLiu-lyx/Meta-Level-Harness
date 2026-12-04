"""Fake Codex/Cedar executables and a throwaway repository layout for protocol v2 tests.

Nothing here calls a model, the real CLI, or the real raw store (which is only read to
copy one non-held-out scenario directory into a temporary location).
"""
import json
import os
from pathlib import Path
import shutil
import stat

ROOT = Path(__file__).resolve().parents[1]
RAW = Path('/Users/liuyuxiang/developer/harness_experiment_raw')
PYTHON = '/opt/homebrew/bin/python3.13'

FAKE_CODEX = r'''#!PYTHON -B
import json, os, signal, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))
mode = open(os.path.join(here, 'mode.txt')).read().strip()
args = sys.argv[1:]
final = args[args.index('--output-last-message') + 1]
sys.stdin.read()
def emit(e):
    print(json.dumps(e), flush=True)
def complete(text):
    open(final, 'w').write(text)
    emit({"type": "item.completed", "item": {"type": "agent_message", "text": text}})
    emit({"type": "turn.completed", "usage": {"input_tokens": 11, "cached_input_tokens": 0, "output_tokens": 7, "reasoning_output_tokens": 3}})
emit({"type": "thread.started", "thread_id": "fake-%d" % os.getpid()})
emit({"type": "turn.started"})
def child():
    c = subprocess.Popen(['/bin/sleep', '60'])
    open(os.path.join(here, 'child.pid'), 'w').write(str(c.pid))
if mode in ('sleep', 'sleep_ignore_term'):
    if mode == 'sleep_ignore_term':
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    child()
    time.sleep(60)
elif mode == 'straggler':
    child()
    complete(json.dumps({"policy": "permit(principal, action, resource);"}))
elif mode == 'policy':
    complete(json.dumps({"policy": "permit(principal, action, resource);"}))
elif mode == 'harness':
    complete(json.dumps({"instruction_blocks": ["Write a policy."], "input_order": ["requirements", "schema"], "checklist": ["Check types."]}))
elif mode == 'invalid':
    complete("not json")
elif mode == 'usage':
    emit({"type": "error", "message": "You've hit your usage limit. Try again later."})
    sys.exit(1)
elif mode == 'ratelimit' or mode.startswith('ratelimit-then-policy:'):
    # The E14 429 events; 'ratelimit-then-policy:N' answers normally from call N+1 on (count kept in calls.txt).
    calls_path = os.path.join(here, 'calls.txt')
    calls = int(open(calls_path).read()) + 1 if os.path.exists(calls_path) else 1
    open(calls_path, 'w').write(str(calls))
    if mode == 'ratelimit' or calls <= int(mode.split(':')[1]):
        emit({"type": "error", "message": "exceeded retry limit, last status: 429 Too Many Requests"})
        emit({"type": "turn.failed", "error": {"message": "exceeded retry limit, last status: 429 Too Many Requests"}})
        sys.exit(1)
    complete(json.dumps({"policy": "permit(principal, action, resource);"}))
elif mode == 'quota429':
    emit({"type": "error", "message": "429 Too Many Requests: You exceeded your current quota"})
    sys.exit(1)
elif mode == 'auth':
    sys.stderr.write("Error: 401 Unauthorized: please log in\n")
    sys.exit(1)
elif mode == 'tool':
    emit({"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}})
    complete(json.dumps({"policy": "permit(principal, action, resource);"}))
'''.replace('PYTHON', PYTHON)

FAKE_CEDAR = '''#!/bin/sh
case "$1" in
  validate) exit 0 ;;
  symcc) echo "Property: VERIFIED"; exit 0 ;;
esac
exit 2
'''


def executable(path, text):
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def fake_codex(directory, mode='policy'):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'mode.txt').write_text(mode)
    return executable(directory / 'codex', FAKE_CODEX)


def set_mode(binary, mode):
    (Path(binary).parent / 'mode.txt').write_text(mode)


def runtime_config(binary, raw_root, timeout=5, max_attempts=50):
    config = json.loads((ROOT / 'configs/runtime_v2.json').read_text())
    config.update(binary=str(binary), raw_root=str(raw_root), task_timeout_seconds=timeout, max_attempts=max_attempts)
    return config


def first_validation_scenario():
    manifest = json.loads((ROOT / 'data/manifest_v2.json').read_text())
    record = next(r for r in manifest['records'] if r['split'] == 'validation20')
    public = json.loads((ROOT / 'data/validation20.jsonl').read_text().splitlines()[0])
    assert public['id'] == record['id']
    return record, public


def copy_scenario(record, raw_root):
    """Copy one non-held-out scenario's material files (no __pycache__) to a temporary raw root."""
    target = Path(raw_root) / 'scen' / record['id']
    source = RAW / record['scenario_directory_rel']
    for name in record['files']:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target / name)
    return {**record, 'scenario_directory_rel': f"scen/{record['id']}"}


def verifier_config(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    cedar = executable(directory / 'cedar', FAKE_CEDAR)
    cvc5 = executable(directory / 'cvc5', '#!/bin/sh\nexit 0\n')
    return {'protocol': 'v2', 'cedar': str(cedar), 'cvc5': str(cvc5), 'timeout_seconds': 5, 'validate_timeout_seconds': 5}


def build_repo(tmp, mode='policy', max_attempts=50):
    """A minimal throwaway repository for runner tests."""
    tmp = Path(tmp)
    repo, raw = tmp / 'repo', tmp / 'raw'
    for d in ['configs', 'data', 'artifacts/harnesses', 'artifacts/experiments']:
        (repo / d).mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    binary = fake_codex(tmp / 'bin', mode)
    (repo / 'configs/runtime_v2.json').write_text(json.dumps(runtime_config(binary, raw, max_attempts=max_attempts)))
    (repo / 'configs/verifier_v2.json').write_text(json.dumps(verifier_config(tmp / 'bin')))
    for rel in ['configs/public_instructions.txt', 'configs/manual.json', 'artifacts/harnesses/meta.json']:
        shutil.copyfile(ROOT / rel, repo / rel)
    record, public = first_validation_scenario()
    record = copy_scenario(record, raw)
    (repo / 'data/manifest_v2.json').write_text(json.dumps({'splits': {'validation100': [record['id']]}, 'records': [record]}))
    (repo / 'data/validation100.jsonl').write_text(json.dumps(public, ensure_ascii=True) + '\n')
    return repo, raw, binary, record


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
