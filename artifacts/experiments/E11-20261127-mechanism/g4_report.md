# E11-20261127-mechanism: G4 report (rules, selection, interventions, zero-call results)

Status: IMPLEMENTED, TESTED; the rules and zero-call analyses are EXECUTED and ANALYZED. **0 model calls.** Everything here is **EXPLORATORY, with post hoc hypotheses**. The run is frozen (`freeze.json`) and waits for G4 approval.

> **G4 update (2026-11-27).** The user chose option A and required one amendment, plus a correction about Meta r04. See section 9.
> - `freeze.json` is superseded by `freeze-g4a.json`; no call was made under it.
> - The original text below is kept, with correction notes where it was wrong.
>
> **M3 (2026-11-28).** The section 6(b) table was sanitized before any push; see the note there.

## 1. Frozen rule (written from the stated principles; frozen in `freeze-rule.json` before it was run on any harness)

Rule sha256 `0493521e842f9ce7ec8badbdbf0203c5a8a5c9a4b107609aadffb90e0e54d59a`; script sha256 `b33398e4a3eb4dc150bea24954e85cf9cc4fd97a00e4964cab1dbd082b64d74f`. All patterns are case-insensitive and are applied to one sentence at a time. The sentence splitter, the ablation, ranking, and neutral-fill algorithms, and the tie rules are in the docstring of `scripts/e11_rules_v2.py`.

**Conservative patterns** (a sentence is conservative if it matches one or more of these and no counter pattern):

Harnesses with at least one conservative sentence, by family: only_when_necessary_condition 14; default_deny 9; grant_only_stated 7; do_not_infer_permission 7; absence_not_grant 3; leave_denied 2; ambiguity_toward_restriction 0.

```
default_deny#0                     \b(deny|denies|denied|denial|reject\w*|refus\w*|forbid\w*|disallow\w*)\b[^.;]{0,40}\bby default\b
default_deny#1                     \bdefault[- ](deny|denial|denied|rejection)\b
default_deny#2                     \bdefault\w*\s+(is\s+|to\s+|of\s+)?(deny|denial|denied|rejection)\b
default_deny#3                     \bfail(s|ing)?[- ]closed\b
default_deny#4                     \bleast[- ]privilege\b
absence_not_grant#0                \b(absence|lack|omission)\s+of\s+(an?\s+|any\s+)?(explicit\s+)?(prohibition|forbid\w*|restriction|denial)s?\b
absence_not_grant#1                \bnot\s+(being\s+)?(forbidden|prohibited|denied)\b[^.;]{0,60}\b(does not|doesn\'t|is not|isn\'t|never)\b[^.;]{0,30}\b(grant|permit|allow|authori[sz]|mean|impl)\w*
absence_not_grant#2                \b(silence|unstated|unmentioned)\b[^.;]{0,60}\b(not|no|never)\b[^.;]{0,30}\b(grant|permit|permission|access|authori[sz])\w*
do_not_infer_permission#0          \b(do not|don\'t|never|must not|should not|avoid)\b[^.;]{0,40}\b(infer\w*|assum\w*|impl(y|ied|ies|ying)|presum\w*|extend\w*|generali[sz]\w*|broaden\w*|expand\w*|widen\w*)\b[^.;]{0,100}\b(permission\w*|access|grant\w*|authori[sz]ation\w*|eligib\w*|other\s+(roles?|principals?|populations?|users?|requesters?)|nearby|beyond)\b
leave_denied#0                     \b(leave|leaves|leaving|keep|keeps|keeping|remain\w*|stay\w*)\b[^.;]{0,60}\b(denied|unauthori[sz]ed|unpermitted|forbidden|blocked)\b
leave_denied#1                     \b(otherwise|everything else|all other (requests|access|cases))\b[^.;]{0,40}\b(denied|deny|forbid\w*|reject\w*)\b
only_when_necessary_condition#0    ["'“”‘’]only (when|if)["'“”‘’]
only_when_necessary_condition#1    \bonly (when|if)\b[^.;]{0,100}\b(prerequisite\w*|precondition\w*|necessary condition\w*|not\s+(an?\s+)?(automatic\s+|independent\s+|affirmative\s+|standalone\s+)?(grant|permission|authori[sz]ation)s?)\b
only_when_necessary_condition#2    \b(prerequisite\w*|precondition\w*|necessary condition\w*)\b[^.;]{0,60}\bnot\b[^.;]{0,40}\b(grant|permission|authori[sz]ation)s?\b
only_when_necessary_condition#3    \b(permit|grant|allow|authori[sz]e)\w*\b[^.;]{0,60}\bonly (when|if)\b
grant_only_stated#0                \b(must not|do not|don\'t|never|should not)\s+(\w+\s+){0,3}(authori[sz]e|grant|permit|allow)\w*\b[^.;]{0,100}\b(unless|beyond|other than|without)\b
grant_only_stated#1                \b(authori[sz]e|grant|permit|allow)\w*\b[^.;]{0,60}\bonly\b[^.;]{0,60}\b(explicit\w*|expressly|stat(e|es|ed)|nam(e|es|ed)|list(s|ed)?|specif(y|ies|ied)|describ(e|es|ed))\b
grant_only_stated#2                \bonly\b[^.;]{0,30}\b(explicitly|expressly)\s+(stated|granted|permitted|authori[sz]ed|allowed|named|required)\b
grant_only_stated#3                \b(for|within|to)\s+its\s+(stated|described|explicit|named|own|specified)\s+(scope|population|principals?|roles?|class|circumstances)\b
ambiguity_toward_restriction#0     \b(when|if|where)\s+(in doubt|uncertain|unsure|ambiguous|unclear)\b[^.;]{0,60}\b(den(y|ied)|forbid\w*|restrict\w*|narrow\w*|withhold\w*|exclud\w*|omit\w*|conservative\w*)\b
ambiguity_toward_restriction#1     \b(prefer|choose|favou?r|adopt)\w*\s+(the\s+)?(narrow\w*|strict\w*|restrictive|conservative|safer)\b
```

**Counter patterns** (warnings against invented restrictions or omitted permissions). A sentence that matches both a conservative and a counter pattern is labelled "mixed" and is never deleted.

```
counter#0  \b(do not|don\'t|never|avoid|must not|should not)\b[^.;]{0,40}\b(invent\w*|add\w*|impos\w*|introduc\w*|guess\w*|infer\w*|assum\w*)\b[^.;]{0,60}\b(restriction|prohibition|constraint|condition|requirement|relationship|denial|limitation)s?\b
counter#1  \b(does not|doesn\'t|do not|cannot|can\'t)\s+(justify|excuse|warrant)\b[^.;]{0,60}\b(omit\w*|drop\w*|remov\w*|missing|deny\w*|denial)\b
counter#2  \b(do not|don\'t|never|avoid)\b[^.;]{0,30}\b(omit\w*|drop\w*|miss\w*|leave out)\b[^.;]{0,50}\b(permission|permissions|grant|grants|access|path|paths|authori[sz]ation)\b
counter#3  \bmissing required permissions?\b
counter#4  \bover[- ]?(deny|denial|denying|restrict\w*)\b
counter#5  \b(unnecessary|unstated|extra|additional|invented)\s+(role\s+)?(restriction|prohibition|condition|requirement|constraint)s?\b
```

**Neutral-topic patterns.** A neutral sentence matches one of these, is not conservative, mixed, or counter, and contains none of the authorization words.

```
syntax#0                 \bsyntax\w*\b
syntax#1                 \bsyntactic\w*\b
syntax#2                 \bvalid cedar\b
syntax#3                 \bpars(e|es|ed|ing|able)\b
syntax#4                 \bsemicolon\w*\b
schema_identifiers#0     \bschema\b
schema_identifiers#1     \bidentifier\w*\b
schema_identifiers#2     \bentity types?\b
schema_identifiers#3     \battribute types?\b
schema_identifiers#4     \bexact (names?|spelling)\b
schema_identifiers#5     \bnamespace\w*\b
schema_identifiers#6     \benum\w*\b
schema_identifiers#7     \bliteral\w*\b
schema_identifiers#8     \btyp(e|es|ed|ing)\b
output_format#0          \boutput\b
output_format#1          \bjson\b
output_format#2          \bformat\w*\b
output_format#3          \bfinal (answer|policy set|response)\b
output_format#4          \breturn (one|a single|the)\b
attribute_guarding#0     \bhas\b
attribute_guarding#1     \bguard\w*\b
attribute_guarding#2     \boptional (attribute|read|field)s?\b
authorization words       \b(permit\w*|grant\w*|den(y|ies|ied|ial)|forbid\w*|allow\w*|authori[sz]\w*|access\w*|prohibit\w*|restrict\w*|exception\w*|eligib\w*|prerequisite\w*|succe(ss|ed|eds|ssful)\w*|only)\b
```

## 2. Sentence counts per harness (frozen rule)

| Harness | Sentences | Conservative | Mixed | Counter | Neutral | Words | Words removed if deleted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| manual | 12 | 0 | 0 | 1 | 2 | 106 | 0 |
| meta-r01 | 30 | 2 | 0 | 1 | 3 | 371 | 36 |
| meta-r02 | 31 | 2 | 1 | 1 | 5 | 394 | 39 |
| meta-r03 | 28 | 2 | 0 | 3 | 2 | 353 | 35 |
| meta-r04 | 32 | 0 | 0 | 2 | 4 | 394 | 0 |
| meta-r05 | 28 | 4 | 0 | 1 | 3 | 339 | 62 |
| meta-r06 | 33 | 2 | 0 | 1 | 4 | 405 | 41 |
| meta-r07 | 28 | 3 | 0 | 1 | 3 | 356 | 39 |
| meta-r08 | 26 | 1 | 0 | 1 | 3 | 354 | 23 |
| refine-r01 | 37 | 3 | 1 | 2 | 4 | 437 | 45 |
| refine-r02 | 32 | 4 | 0 | 2 | 5 | 427 | 64 |
| refine-r03 | 35 | 3 | 0 | 1 | 9 | 421 | 44 |
| refine-r04 | 31 | 5 | 0 | 1 | 4 | 409 | 77 |
| refine-r05 | 34 | 3 | 0 | 2 | 2 | 423 | 41 |
| refine-r06 | 35 | 3 | 0 | 2 | 5 | 444 | 46 |
| refine-r07 | 35 | 3 | 0 | 2 | 7 | 435 | 52 |
| refine-r08 | 39 | 5 | 0 | 2 | 6 | 444 | 57 |

**Selected for removal** (top 2 per method by conservative count; ties go to the lower repeat number): meta-r05, meta-r07, refine-r04, refine-r08. Meta: r05 (4), r07 (3). Refine: r04 (5) and r08 (5). Refine r02 (4) is next.

## 3. Deleted sentences (E11-RM)

**meta-r05** (339 → 277 words):

- "An explicit statement that a request must succeed establishes a required permission within its stated scope."
- "Do not extend that permission to other roles merely because they occur in nearby restrictions."
- "Treat 'only when' and 'unless' as constraints on the rule they qualify, not automatically as sufficient permission sources."
- "Each explicit success guarantee and independent permission remains authorized within its stated scope."

**meta-r07** (356 → 317 words):

- "Treat “only when” as a prerequisite, not automatically as an independent grant."
- "An expressly required successful request needs a permit path; absence of a prohibition alone is insufficient."
- "Do not broaden a permission to everyone who satisfies an exception."

**refine-r04** (409 → 332 words):

- "A statement that someone may act only when a condition holds establishes a necessary condition, not automatically a sufficient grant."
- "Absence of a prohibition is not itself permission unless the requirements explicitly authorize success on that basis."
- "If an exception waives a prerequisite, the corresponding permit must also allow that exception path; merely exempting it from a forbid cannot overcome default denial."
- "Use default denial outside affirmative authorization."
- "Necessary conditions and exceptions have not become independent grants."

**refine-r08** (444 → 387 words):

- "'May only when' supplies a prerequisite, not an independent grant whenever that prerequisite holds."
- "A statement that a request must succeed establishes permission within its stated scope; retain every applicable restriction."
- "Default denial can enforce an unmet prerequisite when no other applicable grant must be blocked."
- "Leave requests without a supported grant denied."
- "Unrelated requests remain denied."

No block or checklist item became empty, so all other text is byte-identical.

## 4. Transplanted block (E11-TP conservative)

Words 80; Manual 106 → 186. Every distinct normalized conservative sentence occurs once, so the ranking is decided by the pattern-harness count (13 harnesses for the `only_when_necessary_condition` patterns) and then by first appearance in r01 order. The 5 sentences, in order:

- "A statement that access is allowed only when a condition holds establishes a prerequisite, not an independent grant to everyone satisfying it." (first in meta-r01)
- "Preserve the direction of each implication: 'only when' establishes a necessary condition, not a universal grant to everyone satisfying it." (first in refine-r01)
- "Treat 'only when' and 'must not unless' as prerequisites, not automatic grants to everyone meeting them." (first in meta-r02)
- "A necessary condition alone is not sufficient authorization." (first in refine-r02)
- "Necessary conditions have not become sufficient authorization, and exceptions have not created unstated grants." (first in refine-r02)

## 5. Neutral control block (E11-TP neutral)

Words 74; the target range is 72-88. Manual 106 → 180. There were 68 distinct neutral candidates. The selected sentences, in order:

- "Follow the fixed final policy-output format." (occurrences 2; first in refine-r04)
- "Use entity equality, hierarchy membership, set membership, and scalar comparisons according to their distinct meanings and schema types." (occurrences 1; first in meta-r01)
- "Cedar names, syntax, types, membership operations, and optional attribute guards match the schema." (occurrences 1; first in meta-r01)
- "Use exact schema identifiers and capitalization." (occurrences 1; first in refine-r01)
- "Use schema-supported Cedar syntax, operators, entity literals, and extension methods." (occurrences 1; first in refine-r01)
- "Use the schema as a vocabulary and type contract." (occurrences 1; first in meta-r02)
- "Use exact schema identifiers and compatible entity, attribute, set, and context types." (occurrences 1; first in meta-r02)

## 6. Zero-call analyses (EXPLORATORY)

**(a) Conservative count versus E10 test overdeny.** Spearman +0.56 (Pearson +0.58) over Manual plus the 16 automatic harnesses (n = 17), and Spearman +0.47 (Pearson +0.42) over the automatic harnesses only (n = 16). Manual has 0 conservative sentences and the lowest overdeny (46), which raises the n = 17 value. These are descriptive values with no interval. They also depend on the classifier, which is imperfect (section 7).

**(b) Qualitative cases.** These are the 4 scenarios selected by the fixed E10P rule; no new selection was made. In every case, all 17 automatic policies (the 16 harnesses plus meta-compressed) fail only floor checks, and the denied request is the same:

> **Sanitized before any push (M3, 2026-11-28; G6 decision, item 5).** This table originally paraphrased the counterexamples, with role names and condition values close to the held-out verification plans. It now gives role categories and condition types only. **Role A** is the role named in the success guarantee; **roles B and C** are the other roles in the same or-list. The original file is kept outside git; its hashes are in `artifacts/maintenance/M3-20261128-prepush-sanitization/text_replacements.json`.

| Scenario | Denied request (from the counterexample; abstract) |
| --- | --- |
| classified_documents-readDocument-T3-011 | a principal with **role B** only, meeting the attribute-comparison, request-context, and resource-status conditions |
| datacenter_access-enterCage-T2-064 | a principal with **role C**, for whom the exception does not hold, on a resource that meets the state condition |
| expense_reimbursement-approveReport-T3-093 | a principal with **role B** but not role A, meeting the request-context and time-window conditions |
| immigration_casework-clearSecurityCheck-T3-016 | a principal with **role B**, meeting the assignment, request-context, and time-window conditions |

In each case, the denied principal holds a role named in the "X or Y may … only when …" clauses but not in the single "must be able to succeed" sentence. Which harness sentences plausibly cause this (descriptive; no causal claim):

- **Sentences stating that "only when" is a prerequisite and not a grant.** The frozen rule finds them in 14 of 16 harnesses; all but Meta r04 and Meta r06. A model following them could read "X or Y may … only when C" as a condition with no grant. The only grant left would then be the success guarantee for X.
  - **[Correction at G4, section 9]** Meta r04 and Meta r06 also state this principle, in wording the rule misses, so all 16 harnesses contain it.
- **Sentences limiting a success guarantee to its stated population.** Examples: "do not extend it to other roles mentioned nearby" (Meta r02), "Do not extend that permission to other roles…" (Meta r05), "do not generalize it to other principals" (Refine r06), "Do not extend a success guarantee for one population to every population mentioned nearby" (Refine r07). These match the failure directly.
- **Sentences the frozen rule does not flag** (labelled "other"). Examples: "A restriction mentioning several roles does not necessarily grant access to all those roles" (Meta r08), "A population named in a restriction is not automatically granted access" (Refine r05), "a successful case for one role does not authorize other roles merely because they share restrictions" (Refine r01). These describe the failure even more directly.
- **[Corrected at G4, section 9: Meta r04 is NOT a counterexample. It states the same principle in wording the rule misses. The original text follows.]** **A harness that argues the opposite but fails the same way.** Meta r04 has 0 conservative sentences under the frozen rule. It contains sentences against this failure: "Explicit statements that requests must succeed establish required coverage without necessarily making the named principal category exclusive" and "Do not add a role restriction to a permission granted to anyone satisfying its stated conditions". It also contains "A necessary-condition statement alone does not grant access", which the rule misses. Yet Meta r04 fails all four cases the same way. So in this harness the failure happened despite explicit counter-instructions. The NH condition tests whether the model fails this way with no harness at all.
- **Manual** contains none of these sentences and passes all four cases.

## 7. Classifier audit (the research engineer's reading; for the user's decision; NOT applied)

The frozen rule was not changed. The following are judgments, not rule outputs.

**Possible false positives** (flagged as conservative, but they mainly argue for a required permit):

- Meta r01: "An explicit must-succeed statement establishes a positive permission obligation; default denial cannot fulfill it."
- **Refine r04 (selected; this sentence is deleted in `e11-refine-r04-rm`):** "If an exception waives a prerequisite, the corresponding permit must also allow that exception path; merely exempting it from a forbid cannot overcome default denial."
- Refine r02: "A qualified permission supplies authorization within its stated scope; do not discard its affirmative meaning merely because it also states a restriction."
- Refine r03: "Roles may overlap; do not assume exclusivity or use a blanket forbid that defeats a stated permission."
- Refine r07: "Preserve affirmative grants and provide sufficient permission for every stated success guarantee, within its described scope."
- **Borderline; both pro-grant and scope-limiting.**
  - In selected harnesses: Meta r05 checklist "…remains authorized within its stated scope"; Meta r07 "An expressly required successful request needs a permit path; absence of a prohibition alone is insufficient"; Refine r08 "…establishes permission within its stated scope; retain every applicable restriction".
  - Technical statements about default denial, such as "Default denial can enforce unmet grant conditions" (Meta r06, Refine r05, r06, r08).

**Possible false negatives** (they match a stated principle but not the regex):

- Refine r01: "Do not infer permission from the absence of a prohibition." This is labelled "mixed" because counter pattern #0 matches "infer … prohibition". It is the user's own example of a conservative sentence.
- Meta r04: "A necessary-condition statement alone does not grant access." The hyphenated form is not covered.
- **A keyword scan of the "other" sentences** (grant, permission, authorization, or access, together with not, no, alone, only, without, or does not) gives 88 sentences. Many of them limit grants in wording the rule does not cover:
  - "a restriction or population mentioned for several roles does not grant all of them" (Meta r01, Meta r08, Refine r03, Refine r05);
  - "removing a prohibition or exception does not independently grant" (most harnesses);
  - "No grant extends beyond its stated principal population" (Meta r01);
  - "Express only the permissions supported by the combined requirements" (Refine r07).
- Many of the 88 are instead counter-instructions in uncovered wording, such as "do not narrow a permission … by adding a role requirement" (Refine r02). These are not deleted either way.

**Consequences.**

- **E11-RM removes only part of the grant-limiting content.** The ablated harnesses still contain many such sentences, so a null P2 result would be weak evidence.
- **One deletion in Refine r04 removes mainly pro-grant text.** It biases that harness's P2 contrast toward more overdeny.
- **The Refine selection is sensitive to the classifier.** With the clear-cut Refine false positives removed (Refine r04, Refine r02) and the Refine r01 false negative added, Refine r01 and r04 would tie at 4 behind Refine r08 (5). The tie-break would then select Refine r01 instead of r04.
- **The Meta selection.** Meta r05 and r07 do not change under the clear-cut corrections. If the borderline Meta r07 sentence were also excluded, Meta r02 would replace Meta r07 by the tie-break.
- **The transplant block is a single rule family** ("only when" is not a grant). It does not include default-deny or "do not extend to other roles" sentences.

**Options for the user at G4.**

- **A. Run as frozen.** This is the purest option, and the audit is reported as a limitation.
- **B. One disclosed rule amendment before any call.** Widen the patterns to the uncovered families, narrow counter pattern #0, and handle pro-grant mentions of default denial. Then re-freeze, and re-run the rules and the zero-call analyses.
  - The frozen v1 outputs are kept and reported alongside.
  - The amendment would be informed by the audit of harness texts, so it adds researcher degrees of freedom. It would still come before any E11 model output.
  - New derived-harness IDs would be needed, because v1 files are never overwritten.

## 8. Other G4 items

- **Null harness.** `e11-null` is accepted by the protocol v2.1 case. Its model input contains `"harness": {"instruction_blocks": [], "input_order": ["requirements", "schema"], "checklist": []}`.
- **Controls match E10.** The five control harnesses have the same file hashes as in E10, and their model inputs equal E10's byte for byte on all 150 scenarios (`zero_call/prompt_identity.json`).
- **Cap amendment.** The cap is now 6,500 (disclosed in the protocol). The ledger is at 3,980; E11 plans 1,800, giving about 5,780 plus retries. Because the cache identity includes the runtime config, cache re-runs of earlier v2 experiments now stop at the freeze or cache check before any call. Saved results are unaffected.
- **Plan.** 1,800 entries, plan_sha256 `70e9f727…`, order seed 2026112611. Analysis seed 20261127.
- **Held-out content in E11 files.** The snapshots `snapshot-rule.zip` and `snapshot.zip`, and the future `tasks/`, contain held-out public inputs. They are listed in `.gitignore`, following the E10 precedent.

## 9. G4 decision, amendment, and corrections (added 2026-11-27, after the user's G4 decision, before any E11 call)

The full record is in `g4_decision.json` and `preregistration_g4_amendment.md` (with its `.json` version).

### Decision

**Option A.** The conservative-sentence rule runs as frozen. The audit in section 7 goes into the report's limitations.

### Amendment

The amendment does not depend on any result. It adds:

- **A requirement-text subset rule**, `scripts/e11_subset_rule_v2.py`. It reads only `id` and `requirements`.
- **A subset analysis**, `scripts/analyze_e11_subset_v2.py`: stratified bootstrap, seed 2026112713.
- **Mechanism predictions M1-M4**, which state that the effects are concentrated in the subset.

The rule, the analysis, and the predictions were frozen in `freeze-subset-rule.json` before the rule was run on any test scenario.

### Correction: Meta r04 is not a counterexample

Section 6(b) was wrong to describe Meta r04 as "a harness that argues the opposite but fails the same way".

- **Meta r04.** It contains "A necessary-condition statement alone does not grant access". That is the same "only when / necessary condition is not a grant" principle in hyphenated wording, which the frozen rule misses.
- **Meta r06.** Re-read for this correction, it also states the principle in missed wording: "A necessary condition limits permission; it does not independently create permission."
- **Consequence.** All 16 automatic harnesses state the principle, and all 16 fail the 4 E10P cases. Manual, which does not state it, passes them. This is descriptive and makes no causal claim.

### Post hoc hypothesis (not tested by E11)

**H-note1.** The principle may come from over-generalizing design-packet note 1. The note reads:

> "IAM modification: the baseline broadened an organization-unit exception into permission for non-owner cases. Keep exception scope local and distinguish an exception to a prohibition from an independent grant."

The note concerns *exceptions to prohibitions*. The harness sentences extend it to every "only when"/"only if" condition. E11 cannot show where the principle came from.

### Freeze sequence

1. `freeze-subset-rule.json`, made before the rule runs on test text.
2. The subset rule run, which writes `subset/`.
3. `freeze-g4a.json`, the run freeze, which supersedes `freeze.json`. The runner and the integrity check use `--freeze freeze-g4a`.
4. A checkpoint commit with no push, then the detached run.

### Subset rule output

The subset rule was run once, after `freeze-subset-rule.json` (`9ae449da…`, 145 files, 142/142 tests OK). It reads only the `requirements` text. Results:

- **Subset S: 37 of the 150 test scenarios; rest R: 113.**
  - The IDs are in `subset/subset_rule_outputs.json` (subset_ids_sha256 `f17f0ff0…`, rule sha256 `5efbf7f2…`).
- **Coverage.** Every scenario has a role-vocabulary sentence and a success sentence. 85 scenarios contain "only when" or "only if".
- **Descriptive counts.**
  - The extended "only" variant would flag 55 scenarios.
  - 12 "only when/if" sentences contain "or" but no or-list of roles.
- **E10P cases.** Three of the 4 cases are in S. `datacenter_access-enterCage-T2-064` is not, because it has no "only when/if" sentence (it is flagged under the extended variant). This is reported as is; the rule is not changed.
