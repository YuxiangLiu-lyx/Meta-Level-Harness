"""Check that edits changed only docstrings and comments.

Usage: astcheck.py REFERENCE_ROOT FILE [FILE ...]   (FILE relative to the repository root)
For each file, parses the reference copy and the current copy, removes the docstring of the module and of
every class and function, and compares the remaining ASTs. Comments are not in the AST, so any difference
means code, a non-docstring string, or a constant changed. Exit 1 on any difference.
"""
import ast, sys
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')

def stripped(src):
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree, include_attributes=False)

ref_root = Path(sys.argv[1]); bad = 0
for f in sys.argv[2:]:
    a = (ref_root / f).read_text(); b = (REPO / f).read_text()
    if a == b:
        print(f'UNCHANGED {f}'); continue
    if stripped(a) == stripped(b):
        print(f'OK (docstrings/comments only) {f}')
    else:
        bad += 1; print(f'FAIL code changed: {f}')
sys.exit(1 if bad else 0)
