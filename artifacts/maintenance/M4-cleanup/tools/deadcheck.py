"""Unused imports, unused function parameters, and commented-out code (static, conservative)."""
import ast, re, sys
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
files = sorted([*REPO.glob('scripts/*.py'), *REPO.glob('src/harness_lab/*.py'), *REPO.glob('tests/*.py')])
code_like = re.compile(r'^\s*#\s*(?:[A-Za-z_][A-Za-z0-9_.\[\]\'"]*\s*=[^=]|print\(|return\b|import\b|from\s+\S+\s+import\b|def\b|class\b|if\b.*:\s*$|for\b.*:\s*$|while\b|raise\b|assert\b|[A-Za-z_][A-Za-z0-9_.]*\(.*\)\s*$)')
for p in files:
    src = p.read_text(); tree = ast.parse(src); rel = p.relative_to(REPO)
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    used |= {n.value.id for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    allnames = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__all__' for t in n.targets):
            allnames |= {e.value for e in n.value.elts}
    # string annotations / names referenced in strings are ignored (conservative: we report, then inspect)
    for n in tree.body if p.name != '__init__.py' else []:
        pass
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                name = a.asname or a.name.split('.')[0]
                if name not in used and name not in allnames:
                    print(f'{rel}:{n.lineno}: unused import {a.name}' + (f' as {a.asname}' if a.asname else ''))
        elif isinstance(n, ast.ImportFrom) and n.module != '__future__':
            for a in n.names:
                name = a.asname or a.name
                if name != '*' and name not in used and name not in allnames:
                    print(f'{rel}:{n.lineno}: unused from-import {n.module}.{a.name}')
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
            params = [a.arg for a in n.args.args + n.args.kwonlyargs] + ([n.args.vararg.arg] if n.args.vararg else []) + ([n.args.kwarg.arg] if n.args.kwarg else [])
            for a in params:
                if a in ('self', 'cls') or a.startswith('_'): continue
                if a not in names:
                    print(f'{rel}:{n.lineno}: unused parameter {a} in {n.name}()')
    for i, line in enumerate(src.splitlines(), 1):
        if code_like.match(line):
            print(f'{rel}:{i}: commented-out code? {line.strip()[:100]}')
