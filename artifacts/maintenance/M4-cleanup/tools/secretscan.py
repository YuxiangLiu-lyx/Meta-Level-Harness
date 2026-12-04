"""Scan changed and new files (git status, plus renames) for credential-like strings. Prints counts and hits."""
import json, re, subprocess, sys
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
PATTERNS = {
    'openai_key': r'sk-[A-Za-z0-9_-]{20,}', 'github_token': r'gh[pousr]_[A-Za-z0-9]{30,}', 'aws_key': r'AKIA[0-9A-Z]{16}',
    'slack_token': r'xox[abpr]-[A-Za-z0-9-]{10,}', 'private_key': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'bearer': r'[Bb]earer\s+[A-Za-z0-9._-]{20,}', 'jwt': r'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.',
    'assignment': r'(?i)(api[_-]?key|secret|password|passwd|access[_-]?token|refresh[_-]?token)\s*[:=]\s*["\'][^"\']{8,}["\']',
    'email': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', 'auth_file': r'auth\.json',
}
out = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=REPO, capture_output=True, text=True).stdout
paths = []
for line in out.splitlines():
    p = line[3:]
    if ' -> ' in p: p = p.split(' -> ')[1]
    paths.append(p)
hits, scanned = [], 0
for p in sorted(set(paths)):
    f = REPO / p
    if not f.is_file(): continue
    try: text = f.read_text()
    except Exception: continue
    scanned += 1
    for name, pat in PATTERNS.items():
        for m in re.finditer(pat, text):
            hits.append({'file': p, 'pattern': name, 'match': m.group(0)[:60]})
json.dump({'files_scanned': scanned, 'files': sorted(set(paths)), 'hits': hits}, open(sys.argv[1], 'w'), indent=1)
print('files scanned', scanned, 'hits', len(hits))
for h in hits: print(h)
