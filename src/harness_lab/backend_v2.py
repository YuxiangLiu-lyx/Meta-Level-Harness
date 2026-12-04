"""Protocol v2 Codex CLI backend.

Same subprocess command, flags, environment allowlist, and retry rule as the v1.1 backend
(backend.py, left unchanged). v2 adds:

- attempt identity: experiment, task, repeat, and attempt IDs are in the cache key;
- an attempt ledger separate from v1 with the v2 cap (`max_attempts`);
- elapsed time from time.monotonic(), with wall-clock start/end as separate fields;
- process-group cleanup at the limit and after normal exit;
- explicit AUTH_FAILURE / USAGE_LIMIT classification from events and stderr.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time

from .backend import CodexBackend, digest, parse_events, retryable_infrastructure, summarize, write_json

ID_PATTERN = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
AUTH_PATTERN = re.compile(r'\b(401|403)\b|unauthori[sz]ed|not logged in|authentication|login required|please log in|'
                          r'token (?:has )?expired|refresh token')
USAGE_PATTERN = re.compile(r'usage[ _]limit|rate[ _]limit|quota|too many requests|\b429\b')
# Any of these ends a batch: stop model calls, record state, ask the user.
STOP_STATUSES = {'USAGE_LIMIT', 'AUTH_FAILURE', 'PROTOCOL_VIOLATION', 'INFRA_FAILURE', 'TIMEOUT'}
KILL_GRACE_SECONDS = 5


class IncompleteAttempt(RuntimeError):
    """An attempt directory exists without a result; preserve it and diagnose."""


class BudgetExhausted(RuntimeError):
    pass


def classify(result, stderr_text):
    """Refine v1 summarize() status without ever upgrading a failure to success."""
    if result['status'] in {'COMPLETED', 'PROTOCOL_VIOLATION'}:
        return result['status']
    text = (json.dumps(result.get('errors', [])) + '\n' + stderr_text).lower()
    if USAGE_PATTERN.search(text):
        return 'USAGE_LIMIT'
    if result['status'] == 'INFRA_FAILURE' and AUTH_PATTERN.search(text):
        return 'AUTH_FAILURE'
    return result['status']


# E14R amendment (protocol, 2026-12-03): a 429 Too Many Requests is a short-term rate limit, not exhausted quota.
RATE_LIMIT_429 = re.compile(r'\b429\b|too many requests')
EXPLICIT_LIMIT = re.compile(r'quota|usage[ _]?limit|insufficient|billing|credits?\b|exhausted|upgrade')


def rate_limited_429(result, stderr_text=''):
    """True for a 429 rate limit that the E14R rule retries: status USAGE_LIMIT, no final response, no tool event,
    "429" or "too many requests" in the errors or stderr, and no explicit quota or authentication wording."""
    if result.get('status') != 'USAGE_LIMIT' or result.get('final_response') or result.get('tool_events', 0):
        return False
    text = (json.dumps(result.get('errors', [])) + '\n' + stderr_text).lower()
    return bool(RATE_LIMIT_429.search(text)) and not EXPLICIT_LIMIT.search(text) and not AUTH_PATTERN.search(text)


def wait_seconds(seconds):
    """The rate-limit wait (a separate name so tests can replace it)."""
    time.sleep(seconds)


def stderr_of(result):
    """The attempt's saved stderr text, or '' when there is none."""
    if not result.get('raw_directory'):
        return ''
    path = Path(result['raw_directory']) / 'stderr.txt'
    return path.read_text(errors='replace') if path.is_file() else ''


def kill_group(pgid, sig):
    try:
        os.killpg(pgid, sig)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


class CodexBackendV2(CodexBackend):
    def __init__(self, config, ledger):
        if config.get('protocol') != 'v2' or 'max_attempts' not in config:
            raise ValueError('CodexBackendV2 requires the protocol v2 runtime config')
        super().__init__(config, ledger)

    def identity(self, experiment_id, task_id, repeat_id, attempt_id, prompt, output_schema):
        return {'protocol': 'v2', 'experiment_id': experiment_id, 'task_id': task_id, 'repeat_id': repeat_id,
                'attempt_id': attempt_id, 'prompt': prompt, 'runtime': self.config, 'output_schema': output_schema}

    def ledger_rows(self):
        return [json.loads(x) for x in self.ledger.read_text().splitlines()] if self.ledger.exists() else []

    def attempts_used(self):
        return len(self.ledger_rows())

    def run(self, experiment_id, task_id, repeat_id, attempt_id, prompt, output_dir, output_schema=None,
            diagnostic_files=None):
        for value in (experiment_id, task_id, repeat_id, attempt_id):
            if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
                raise ValueError('Invalid identity component: ' + repr(value))
        out = Path(output_dir)
        identity = self.identity(experiment_id, task_id, repeat_id, attempt_id, prompt, output_schema)
        key = digest(identity)
        if (out / 'result.json').exists():
            result = json.loads((out / 'result.json').read_text())
            if result['cache_key'] != key:
                raise RuntimeError('Cache identity mismatch; use a new experiment or attempt ID')
            return result
        if out.exists():
            raise IncompleteAttempt(f'Incomplete attempt exists at {out}; preserve it and diagnose explicitly')
        rows = self.ledger_rows()
        if len(rows) >= self.config['max_attempts']:
            raise BudgetExhausted('Protocol v2 attempt cap exhausted')
        if any((r['experiment_id'], r['task_id'], r['repeat_id'], r['attempt_id']) == (experiment_id, task_id, repeat_id, attempt_id)
               for r in rows):
            raise RuntimeError('Attempt already started; do not silently retry')
        raw = Path(self.config['raw_root']) / 'codex_v2' / experiment_id / task_id / repeat_id / attempt_id
        out.mkdir(parents=True)
        write_json(out / 'input.json', identity)
        raw.mkdir(parents=True, exist_ok=False)
        wall_started = time.time()
        mono_started = time.monotonic()
        with self.ledger.open('a') as stream:
            stream.write(json.dumps({'experiment_id': experiment_id, 'task_id': task_id, 'repeat_id': repeat_id,
                                     'attempt_id': attempt_id, 'cache_key': key, 'wall_started_unix': wall_started,
                                     'raw_directory': str(raw)}) + '\n')
        stragglers_killed = False
        with tempfile.TemporaryDirectory(prefix='harness-task-') as work:
            for name, content in (diagnostic_files or {}).items():
                (Path(work) / name).write_text(content)
            # Identical argument construction to the v1.1 backend.
            command = [self.config['binary'], '--no-daemon', 'exec', '--ignore-user-config', '--ignore-rules',
                       '--skip-git-repo-check', '--ephemeral', '--json', '--color', 'never', '--sandbox', 'read-only',
                       '--model', self.config['requested_model'], '--cd', work, *self.options(),
                       '--output-last-message', str(raw / 'final.txt')]
            if output_schema is not None:
                write_json(raw / 'schema.json', output_schema)
                command += ['--output-schema', str(raw / 'schema.json')]
            command += ['-']
            write_json(out / 'command.json', command)
            timed_out = False
            with (raw / 'events.jsonl').open('wb') as stdout, (raw / 'stderr.txt').open('wb') as stderr:
                process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=stdout, stderr=stderr,
                                           cwd=work, env=self.environment(), start_new_session=True)
                pgid = process.pid
                try:
                    process.communicate(prompt.encode(), timeout=self.config['task_timeout_seconds'])
                except subprocess.TimeoutExpired:
                    timed_out = True
                    kill_group(pgid, signal.SIGTERM)
                    try:
                        process.wait(timeout=KILL_GRACE_SECONDS)
                    except subprocess.TimeoutExpired:
                        kill_group(pgid, signal.SIGKILL)
                        process.wait()
                mono_ended = time.monotonic()
                wall_ended = time.time()
                # Children that outlive the leader (or ignore SIGTERM) are removed too.
                if group_alive(pgid):
                    stragglers_killed = kill_group(pgid, signal.SIGKILL)
        events, malformed = parse_events((raw / 'events.jsonl').read_text(errors='replace'))
        result = summarize(events, process.returncode, timed_out)
        result['status'] = classify(result, (raw / 'stderr.txt').read_text(errors='replace'))
        final_path = raw / 'final.txt'
        final = final_path.read_text() if final_path.exists() else None
        result.update({
            'experiment_id': experiment_id, 'task_id': task_id, 'repeat_id': repeat_id, 'attempt_id': attempt_id,
            'cache_key': key, 'elapsed_seconds': mono_ended - mono_started, 'elapsed_clock': 'time.monotonic',
            'wall_started_unix': wall_started, 'wall_ended_unix': wall_ended,
            'wall_elapsed_seconds': wall_ended - wall_started,
            # Positive when wall time outran the monotonic clock (e.g. macOS host sleep); an observation, not compute.
            'wall_minus_monotonic_seconds': (wall_ended - wall_started) - (mono_ended - mono_started),
            'timeout_limit_seconds': self.config['task_timeout_seconds'], 'process_group_stragglers_killed': stragglers_killed,
            'raw_directory': str(raw), 'malformed_event_lines': len(malformed), 'final_response': final,
            'raw_sha256': {p.name: digest(p.read_bytes()) for p in sorted(raw.iterdir()) if p.is_file()}})
        # Non-English original text stays only in the external raw store, as in v1.
        if final and any('一' <= c <= '鿿' for c in final):
            result['final_response'] = None
            result['non_english_evidence'] = True
        write_json(out / 'result.json', result)
        return result

    def run_with_infra_retry(self, experiment_id, task_id, repeat_id, attempt_id, prompt, output_dir,
                             output_schema=None):
        """v1.1 rule: at most one fresh-session retry for a timeout or recognized transport
        failure with no final response. Completed answers are never retried."""
        first = self.run(experiment_id, task_id, repeat_id, attempt_id, prompt, output_dir, output_schema)
        attempts = [first]
        result = first
        if self.config.get('infrastructure_retry_limit', 0) == 1 and retryable_infrastructure(first):
            result = self.run(experiment_id, task_id, repeat_id, attempt_id + '-retry-1', prompt,
                              str(output_dir) + '-retry-1', output_schema)
            attempts.append(result)
        fields = ['task_id', 'attempt_id', 'status', 'input_tokens', 'cached_input_tokens', 'output_tokens',
                  'reasoning_output_tokens', 'elapsed_seconds', 'wall_elapsed_seconds', 'raw_directory']
        return {**result, 'attempts': [{k: r.get(k) for k in fields} for r in attempts]}

    def run_with_rate_limit_retry(self, experiment_id, task_id, repeat_id, attempt_id, prompt, output_dir,
                                  output_schema=None, sleep=None, on_wait=None):
        """E14R amendment: after a 429 rate limit (`rate_limited_429`), wait and start one fresh attempt with the same
        input, once per entry of the runtime's `rate_limit_retry_waits_seconds` (600, 1200, 1800, 2400 s).

        Retry k is `<attempt_id>-rl<k>` in `<output_dir>-rl<k>`, and goes through run_with_infra_retry. Every attempt
        stays in the ledger and on disk. A cached retry is reused without waiting. Without the config key this is
        exactly run_with_infra_retry."""
        result = self.run_with_infra_retry(experiment_id, task_id, repeat_id, attempt_id, prompt, output_dir, output_schema)
        attempts = list(result['attempts'])
        for k, wait in enumerate(self.config.get('rate_limit_retry_waits_seconds') or [], start=1):
            if not rate_limited_429(result, stderr_of(result)):
                break
            retry_dir = f'{output_dir}-rl{k}'
            if not Path(retry_dir).exists():
                if on_wait is not None:
                    on_wait(k, wait, result)
                (sleep or wait_seconds)(wait)
            result = self.run_with_infra_retry(experiment_id, task_id, repeat_id, f'{attempt_id}-rl{k}', prompt,
                                               retry_dir, output_schema)
            attempts += result['attempts']
        return {**result, 'attempts': attempts}
