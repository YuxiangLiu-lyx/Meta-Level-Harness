"""E12 (H-note1) principle rule: does a text state the "only when is not a grant" principle? Zero model calls.

  e12_principle_rule_v2.py --experiment E12-<date>-hnote1     # 4a count over the existing construction texts

The user's G5 decision (2026-11-28), item 4. The rule is the frozen E11 rule family
`only_when_necessary_condition` (`scripts/e11_rules_v2.py`, imported unchanged), plus one disclosed
amendment: the hyphenated form "necessary-condition" that the E11 rule missed (Meta r04).

- **Amendment.** Each E11 family pattern that contains "necessary condition" gets a twin with
  "necessary-condition" in its place (`#<i>h`). No other pattern changes.
- **Sentences.** Each instruction block and checklist item of a harness, or the guidance string of a Meta
  guidance stage, is split with the frozen E11 `split_sentences`.
- **Principle sentence.** It matches at least one family pattern, original or amended. Its E11 label
  (conservative, or mixed if a counter pattern also matches) is reported but does not change the decision.
- **Principle present.** The text has at least one principle sentence.
- **Known miss.** Meta r06's "A necessary condition limits permission; it does not independently create
  permission." is not matched: the semicolon ends the window. It is reported, and the rule is not widened.

The 4a count covers:

- the Refine drafts and revisions r01-r08;
- the Meta guidance and final harnesses r01-r08;
- the Direct harnesses r01-r03.

Per text it reports the number of sentences, the principle sentences with their pattern IDs (harness text,
not held-out content), and presence under the original E11 family and under the amended rule. Per pair
(draft -> revision, guidance -> harness) it reports whether the principle appears, disappears, stays, or
stays absent, and which principle sentences are carried over verbatim (after E11 `normalize`).

It refuses to run unless `<experiment>/freeze-rule.json` checks and lists this script, and it refuses to
overwrite its output.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import e11_rules_v2 as e11
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze

FAMILY = 'only_when_necessary_condition'
ORIGINAL = [(f'{FAMILY}#{i}', p) for i, p in enumerate(e11.CONSERVATIVE[FAMILY])]
AMENDED = [(f'{FAMILY}#{i}h', p.replace('necessary condition', 'necessary-condition'))
           for i, p in enumerate(e11.CONSERVATIVE[FAMILY]) if 'necessary condition' in p]
PATTERNS = ORIGINAL + AMENDED
RULE_SHA256 = digest({'family': FAMILY, 'patterns': PATTERNS, 'e11_rule_sha256': e11.RULE_SHA256})

E3, E3R, E7 = ('artifacts/experiments/E3-20261110-construction', 'artifacts/experiments/E3R-20261110-recovery',
               'artifacts/experiments/E7-20261126-construction')
REPEATS = [f'r{i:02}' for i in range(1, 9)]


def principle_sentences(text):
    """[(sentence, original pattern IDs, amended pattern IDs, E11 label)] for one text unit."""
    out = []
    for sentence, _ in e11.split_sentences(text):
        if not sentence.strip():
            continue
        original = e11.matches(ORIGINAL, sentence)
        amended = e11.matches(AMENDED, sentence)
        if original or amended:
            out.append((sentence, original, amended, e11.classify(sentence)['label']))
    return out


def units(artifact):
    """Text units of a harness dict (instruction_blocks then checklist) or a guidance dict."""
    if set(artifact) == {'guidance'}:
        return [('guidance', 0, artifact['guidance'])]
    return [(field, i, text) for field in ('instruction_blocks', 'checklist') for i, text in enumerate(artifact[field])]


def assess(artifact):
    sentences, total = [], 0
    for field, item, text in units(artifact):
        total += sum(1 for s, _ in e11.split_sentences(text) if s.strip())
        for sentence, original, amended, label in principle_sentences(text):
            sentences.append({'field': field, 'item': item, 'text': sentence, 'original_patterns': original,
                              'amended_patterns': amended, 'e11_label': label})
    return {'sentences': total, 'principle_sentences': len(sentences),
            'present_original_rule': any(s['original_patterns'] for s in sentences),
            'present': bool(sentences), 'principle': sentences}


def transition(before, after):
    if before['present'] and after['present']:
        kind = 'stays'
    elif before['present']:
        kind = 'disappears'
    elif after['present']:
        kind = 'appears'
    else:
        kind = 'stays_absent'
    b = {e11.normalize(s['text']) for s in before['principle']}
    a = {e11.normalize(s['text']) for s in after['principle']}
    return {'transition': kind, 'carried_verbatim': len(a & b), 'dropped': len(b - a), 'new': len(a - b)}


def stage_output(path):
    return json.loads(json.loads((REPO / path).read_text())['final_response'])


def construction_texts():
    """{label: artifact} for every text in the 4a scope; final harnesses checked against their stage outputs."""
    from harness_lab.construction_v2 import harness_path
    texts = {}
    for r in REPEATS:
        if r == 'r01':
            draft, revision = f'{E3}/tasks/refine-draft/result.json', f'{E3}/tasks/refine-revision/result.json'
            guidance, harness = f'{E3}/tasks/meta-guidance/result.json', f'{E3R}/tasks/meta-harness/result.json'
        else:
            draft, revision = (f'{E7}/tasks/refine-{r}-refine-draft/a1/result.json', f'{E7}/tasks/refine-{r}-refine-revision/a1/result.json')
            guidance, harness = (f'{E7}/tasks/meta-{r}-meta-guidance/a1/result.json', f'{E7}/tasks/meta-{r}-meta-harness/a1/result.json')
        texts[f'refine-{r}-draft'] = stage_output(draft)
        texts[f'refine-{r}-revision'] = stage_output(revision)
        texts[f'meta-{r}-guidance'] = stage_output(guidance)
        texts[f'meta-{r}-harness'] = stage_output(harness)
        for method, stage in (('refine', 'revision'), ('meta', 'harness')):
            if json.loads((REPO / harness_path(f'{method}-{r}')).read_text()) != texts[f'{method}-{r}-{stage}']:
                raise ValueError(f'{method}-{r}: final harness differs from its stage output')
    for r in ('r01', 'r02', 'r03'):
        path = f'{E3}/tasks/direct/result.json' if r == 'r01' else f'{E7}/tasks/direct-{r}-direct/a1/result.json'
        texts[f'direct-{r}'] = stage_output(path)
        if json.loads((REPO / harness_path(f'direct-{r}')).read_text()) != texts[f'direct-{r}']:
            raise ValueError(f'direct-{r}: final harness differs from its stage output')
    return texts


def count(texts):
    per_text = {label: assess(a) for label, a in texts.items()}
    pairs = {}
    for r in REPEATS:
        pairs[f'refine-{r}: draft -> revision'] = transition(per_text[f'refine-{r}-draft'], per_text[f'refine-{r}-revision'])
        pairs[f'meta-{r}: guidance -> harness'] = transition(per_text[f'meta-{r}-guidance'], per_text[f'meta-{r}-harness'])
    groups = {'refine_draft': [f'refine-{r}-draft' for r in REPEATS], 'refine_revision': [f'refine-{r}-revision' for r in REPEATS],
              'meta_guidance': [f'meta-{r}-guidance' for r in REPEATS], 'meta_harness': [f'meta-{r}-harness' for r in REPEATS],
              'direct': [f'direct-{r}' for r in ('r01', 'r02', 'r03')]}
    summary = {g: {'texts': len(ls), 'present': sum(per_text[x]['present'] for x in ls),
                   'present_original_rule': sum(per_text[x]['present_original_rule'] for x in ls),
                   'principle_sentences': sum(per_text[x]['principle_sentences'] for x in ls)} for g, ls in groups.items()}
    transitions = {}
    for kind in ('refine', 'meta'):
        rows = [v for k, v in pairs.items() if k.startswith(kind)]
        transitions[kind] = {t: sum(v['transition'] == t for v in rows) for t in ('stays', 'disappears', 'appears', 'stays_absent')}
    return {'summary': summary, 'transitions': transitions, 'pairs': pairs, 'per_text': per_text}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    freeze = check_freeze(base / 'freeze-rule.json')
    me = Path(__file__).resolve().relative_to(REPO).as_posix()
    if freeze['files'].get(me) != digest((REPO / me).read_bytes()):
        raise SystemExit('This script is not frozen in freeze-rule.json')
    out = base / 'zero_call/principle_counts.json'
    if out.exists():
        raise SystemExit('Output exists; never overwrite')
    result = count(construction_texts())
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, {'analysis': 'E12 4a: principle counts over existing construction texts (zero calls; POST HOC hypothesis H-note1)',
                     'rule': {'family': FAMILY, 'original_patterns': [p for p, _ in ORIGINAL], 'amended_patterns': dict(AMENDED),
                              'rule_sha256': RULE_SHA256, 'e11_rule_sha256': e11.RULE_SHA256, 'script': me,
                              'script_sha256': digest((REPO / me).read_bytes())},
                     'freeze': 'freeze-rule.json', 'freeze_sha256': freeze['freeze_sha256'], **result})
    print(json.dumps({'summary': result['summary'], 'transitions': result['transitions']}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
