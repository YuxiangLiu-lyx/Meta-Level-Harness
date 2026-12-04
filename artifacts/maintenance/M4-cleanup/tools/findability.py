"""Every number token removed from a rewritten document or from code docstrings/comments must still occur
somewhere in the working tree (any tracked or untracked-not-ignored text file, plus the ignored-but-present
experiment files are NOT counted). Prints the numbers that are no longer findable, with context."""
import ast, io, json, re, subprocess, sys, tokenize
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
BEFORE = Path('/tmp/cleanup-before'); MID = Path(sys.argv[1])
NUM = re.compile(r'(?<![\w.])[+−-]?\d[\d,]*(?:\.\d+)?(?![\w])')
def nums(text):
    out = set()
    for m in NUM.findall(text):
        t = m.lstrip('+−-').replace(',', '')
        if len(t.replace('.', '')) >= 2:  # ignore single digits
            out.add(t)
    return out
def doc_comment_text(src):
    parts = [t.string for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.COMMENT]
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            d = ast.get_docstring(n, clean=False)
            if d: parts.append(d)
    return '\n'.join(parts)
files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=REPO, capture_output=True, text=True).stdout.split()
corpus_nums = set()
for f in files:
    p = REPO / f
    if not p.is_file() or p.suffix in ('.zip', '.pdf', '.png', '.jpg') or p.stat().st_size > 20_000_000: continue
    try: corpus_nums |= nums(p.read_text())
    except Exception: pass
missing = {}
pairs = [(BEFORE / n, REPO / n) for n in ('README.md', 'AGENTS.md', 'CLAUDE.md')]
pairs += [(BEFORE / 'STATE.pre-cleanup.md', REPO / 'docs/STATE.md'), (BEFORE / 'EXPERIMENT_LOG.pre-cleanup.md', REPO / 'docs/EXPERIMENT_LOG.md')]
for old, new in pairs:
    lost = sorted(nums(old.read_text()) - nums(new.read_text()) - corpus_nums)
    if lost: missing[str(new.relative_to(REPO))] = lost
for p in sorted(MID.rglob('*.py')):
    rel = p.relative_to(MID); cur = REPO / rel
    if not cur.exists(): continue
    a, b = p.read_text(), cur.read_text()
    if a == b: continue
    lost = sorted(nums(doc_comment_text(a)) - nums(doc_comment_text(b)) - corpus_nums)
    if lost: missing[str(rel)] = lost
print(json.dumps(missing, indent=1) if missing else 'all removed numbers are still findable in the working tree')
