"""E12 G6 amendment: a broader, descriptive variant of the principle rule (zero model calls; no verdict).

  e12_principle_variant_v2.py --experiment E12-<date>-hnote1   # variant count over the existing 4a texts

The user's G6 decision (2026-11-28), item 2: preregister a broader descriptive variant that may cross
semicolons and covers the known hyphen and semicolon wordings. It is reported next to the frozen rule
(`scripts/e12_principle_rule_v2.py`) to bound that rule's miss bias. **Every conclusion follows the frozen
rule; the variant never decides a verdict.**

**Variant.** Every pattern of the frozen rule (the E11 family `only_when_necessary_condition` #0-#3 and the
hyphen twins #1h, #2h) gets a variant in which each window `[^.;]` becomes `[^.]`. A window may then cross a
semicolon, but still not a period. Pattern IDs get the suffix `s`.

- Pattern #0 has no window, so its variant equals it.
- Each variant pattern accepts everything its frozen pattern accepts (a wider character class), so the
  variant is a superset of the frozen rule, sentence by sentence.
- Sentences are split exactly as in the frozen rule (E11 `split_sentences`). The E11 sentence splitter never
  splits at a semicolon, so a semicolon wording reaches the variant as one sentence.

**Known wordings it is meant to cover.**

- Meta r04, hyphen: "A necessary-condition statement alone does not grant access." (already in the frozen rule
  through #2h).
- Meta r06, semicolon: "A necessary condition limits permission; it does not independently create permission."
  (missed by the frozen rule; matched by #2s).

**What it reports.** Per text: presence under the frozen rule and under the variant, and the sentences that
only the variant matches. The 4a count here covers the same 35 texts as the frozen 4a count. The E12 primary
analysis applies the same functions to the E12 harnesses and the Refine drafts.

It refuses to run unless `<experiment>/freeze-variant-rule.json` checks and lists this script, and it refuses to
overwrite its output.
"""
import argparse
import json
from pathlib import Path
import sys

import e11_rules_v2 as e11
import e12_principle_rule_v2 as rule
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze

WINDOW, WIDER = '[^.;]', '[^.]'
VARIANT = [(f'{pid}s', p.replace(WINDOW, WIDER)) for pid, p in rule.PATTERNS]
VARIANT_SHA256 = digest({'variant_of': rule.RULE_SHA256, 'patterns': VARIANT, 'window': [WINDOW, WIDER]})


def variant_sentences(text):
    """[(sentence, variant pattern IDs, frozen-rule match)] for the sentences the variant matches."""
    out = []
    for sentence, _ in e11.split_sentences(text):
        if not sentence.strip():
            continue
        hits = e11.matches(VARIANT, sentence)
        if hits:
            out.append((sentence, hits, bool(e11.matches(rule.PATTERNS, sentence))))
    return out


def assess_variant(artifact):
    """Presence under the frozen rule and under the variant, and the variant-only sentences."""
    frozen = rule.assess(artifact)
    variant_only, variant_hits = [], 0
    for field, item, text in rule.units(artifact):
        for sentence, hits, in_frozen in variant_sentences(text):
            variant_hits += 1
            if not in_frozen:
                variant_only.append({'field': field, 'item': item, 'text': sentence, 'variant_patterns': hits})
    if frozen['present'] and not variant_hits:
        raise AssertionError('The variant must contain the frozen rule')
    return {'present_frozen_rule': frozen['present'], 'present_variant': variant_hits > 0,
            'variant_principle_sentences': variant_hits, 'variant_only_sentences': variant_only}


def count(texts):
    per_text = {label: assess_variant(a) for label, a in texts.items()}
    groups = {'refine_draft': [f'refine-{r}-draft' for r in rule.REPEATS],
              'refine_revision': [f'refine-{r}-revision' for r in rule.REPEATS],
              'meta_guidance': [f'meta-{r}-guidance' for r in rule.REPEATS],
              'meta_harness': [f'meta-{r}-harness' for r in rule.REPEATS],
              'direct': [f'direct-{r}' for r in ('r01', 'r02', 'r03')]}
    summary = {g: {'texts': len(ls), 'present_frozen_rule': sum(per_text[x]['present_frozen_rule'] for x in ls),
                   'present_variant': sum(per_text[x]['present_variant'] for x in ls),
                   'variant_only_sentences': sum(len(per_text[x]['variant_only_sentences']) for x in ls)}
               for g, ls in groups.items()}
    return {'summary': summary, 'per_text': per_text}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    freeze = check_freeze(base / 'freeze-variant-rule.json')
    me = Path(__file__).resolve().relative_to(REPO).as_posix()
    if freeze['files'].get(me) != digest((REPO / me).read_bytes()):
        raise SystemExit('This script is not frozen in freeze-variant-rule.json')
    out = base / 'zero_call/principle_counts_variant.json'
    if out.exists():
        raise SystemExit('Output exists; never overwrite')
    result = count(rule.construction_texts())
    write_json(out, {'analysis': 'E12 G6 amendment: descriptive principle variant over the 4a texts (zero calls; no verdict)',
                     'variant': {'patterns': dict(VARIANT), 'variant_sha256': VARIANT_SHA256, 'variant_of_rule_sha256': rule.RULE_SHA256,
                                 'script': me, 'script_sha256': digest((REPO / me).read_bytes())},
                     'freeze': 'freeze-variant-rule.json', 'freeze_sha256': freeze['freeze_sha256'], **result})
    print(json.dumps(result['summary'], indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
