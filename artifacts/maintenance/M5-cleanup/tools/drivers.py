"""(From M4-cleanup/tools; code unchanged.) Call analysis cores whose command-line entry points refuse to run on the current working tree
(freeze checks that already fail because docs/RESEARCH_PROTOCOL.md changed after G9, or output paths fixed
inside an experiment directory). Used only for the M4 before/after comparison; writes to a new directory."""
import json
from pathlib import Path
import sys

sys.path[:0] = ['src', 'scripts']
from harness_lab.backend import write_json  # noqa: E402

which, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True)
if which == 'e13a-confirm-g9':
    import analyze_e13_g9_v2 as m
    res = m.run(Path('artifacts/experiments/E13-20261128-confirm'),
                'artifacts/experiments/E13A-20261128-confirm-analysis/principle/results.json',
                'artifacts/experiments/E13-20261128-confirm/ledger_reconciliation-g9.json')
    write_json(out / 'results.json', res)
elif which == 'e12-principle':
    import e12_principle_rule_v2 as r
    import e12_principle_variant_v2 as v
    texts = r.construction_texts()
    write_json(out / 'principle_counts.json', r.count(texts))
    write_json(out / 'principle_counts_variant.json', v.count(r.construction_texts()))
else:
    raise SystemExit(f'unknown driver {which}')
print('ok', which)
