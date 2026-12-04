"""Size metrics: code lines, comment lines, docstring lines per Python file; doc counts."""
import ast, io, json, sys, tokenize
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
def stats(p):
    src = p.read_text()
    comments = sum(1 for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.COMMENT)
    tree = ast.parse(src)
    doc = 0
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) \
           and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            doc += n.body[0].end_lineno - n.body[0].lineno + 1
    lines = src.count('\n')
    return {'lines': lines, 'comment_tokens': comments, 'docstring_lines': doc}
files = sorted([*REPO.glob('scripts/**/*.py'), *REPO.glob('src/harness_lab/*.py'), *REPO.glob('tests/*.py')])
per = {str(p.relative_to(REPO)): stats(p) for p in files}
tot = {k: sum(v[k] for v in per.values()) for k in ('lines', 'comment_tokens', 'docstring_lines')}
docs = ['README.md', 'AGENTS.md', 'CLAUDE.md', *[str(p.relative_to(REPO)) for p in sorted(REPO.glob('docs/*.md'))], *[str(p.relative_to(REPO)) for p in sorted(REPO.glob('scripts/**/*.md'))]]
words = {d: len((REPO / d).read_text().split()) for d in docs if (REPO / d).exists()}
json.dump({'python_files': len(per), 'totals': tot, 'per_file': per, 'doc_words': words}, open(sys.argv[1], 'w'), indent=1)
print(len(per), tot); print(words)
for k, v in sorted(per.items(), key=lambda kv: -(kv[1]['comment_tokens'] + kv[1]['docstring_lines']))[:30]:
    print(k, v)
