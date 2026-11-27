# E10P-20261127-test-posthoc: post-hoc test analyses requested at G3 (zero model calls)

Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. 0 model calls and 0 solver runs; saved E10 scores and raw verifier outputs only.

> **Sanitized before any push (M3, 2026-11-28; G6 decision, item 5).** Section (f) originally quoted requirement clauses, generated-policy fragments, role and attribute names, and check names of held-out test scenarios. Those passages are replaced by abstract descriptions of role categories and sentence structure, and the scenarios are referred to by ID. Every number and finding is unchanged. The original file is kept outside git; its hashes are in `artifacts/maintenance/M3-20261128-prepush-sanitization/text_replacements.json`.

**Everything in this report is POST HOC.** The user requested these analyses at G3, after the preregistered results were known. None of them is preregistered, and none changes a preregistered result: the primary Meta − Refine result in `E10A` stays +2.33 pp [−1.00, +6.00]. No harness, policy, or score was edited, re-scored, or re-adjudicated.

## Research question

Beyond the preregistered contrast, the user asked six questions about the test results:

- **(a) Manual versus the automatic harnesses.** How does Manual compare with the automatic harnesses, under the same bootstrap?
- **(b) Single-harness pairs.** How much does a single Meta-versus-Refine harness pair vary? In particular, what does the midterm pair (r01 versus r01) show?
- **(c) Validation versus test.** Do validation100 success ranks carry over to the test?
- **(d) Test-set sigma_h.** What is the harness-level SD on the test, approximately, after allowing for generation noise?
- **(e) Tiers and error direction.** How do success by tier and error direction look per harness?
- **(f) Qualitative failures.** Why do automatic harnesses fail where Manual passes, mainly through overdeny?

## Hypothesis

None. Descriptive post-hoc analysis.

## Setup and controlled variables

- **Script and output.** `scripts/posthoc_test_v2.py`, written to `analysis/results.json`. Unit tests are in `tests/test_v2_posthoc_tools.py`.
- **Inputs.**
  - E10 g1 scores for all 18 units on the 150 test scenarios.
  - E10A `results.json`, used for the reproduction check.
  - E8A validation100 per-harness rates (g1) and the E9V compressed-harness rate.
  - E8A V_gen and its descriptive interval.
- **(a) Bootstrap.**
  - The same settings as the preregistered primary: 100,000 replicates, seed 20261126, type-7 quantiles.
  - Each replicate draws Meta harnesses (8, with replacement), then Refine harnesses (8), then one scenario resample common to every harness, Manual included. Manual is a single fixed harness and is not resampled at the harness level.
  - The draw sequence is identical to the primary analysis. The script asserts that the Meta − Refine interval from these replicates equals E10A exactly; it does: [−1.00, +6.00].
- **(b) Pair bootstrap.** The r01-r01 pair uses a paired scenario bootstrap with the P1 midterm settings: 100,000 replicates, seed 20261111, type 7.
- **(f) Case selection.** The rule was fixed in the script before any policy or counterexample was read:
  - Manual PASS, and at least 9 of the 16 automatic harnesses failing;
  - ranked by the number of automatic harnesses with a confirmed overdeny, then by automatic failures, then by scenario ID;
  - at most one scenario per domain; the top 4.
- **(f) Sources.** The analysis reads:
  - the public requirements;
  - the saved final policies;
  - the verifier's raw check outputs (check names, check types, and counterexamples).

  Reference policies and verification plans were not opened. Floor and ceiling directions are inferred from the verifier commands and outputs: a failed floor check means the reference floor permits a request that the candidate denies (overdeny).

## Execution status

Complete. All 150 × 18 outcomes are resolved, and the reproduction assertion passed.

## Results

### (a) Manual versus automatic harnesses (post hoc)

| Contrast | Estimate | 95% two-level bootstrap interval |
| --- | ---: | --- |
| Manual − mean of 16 automatic (Meta r01-r08 + Refine r01-r08) | **+8.33 pp** | **[+2.54, +14.29] pp** |
| Manual − Meta mean | +7.17 pp | [+1.08, +13.50] pp |
| Manual − Refine mean | +9.50 pp | [+3.58, +15.67] pp |
| Meta − Refine (reproduction check) | +2.33 pp | [−1.00, +6.00] pp (equals E10A) |

Manual is 36.67%; the automatic mean is 28.33% (Meta 29.50%, Refine 27.17%).

### (b) The 64 single-harness pairs (Meta r_i − Refine r_j)

| Quantity | Value |
| --- | ---: |
| Pairs | 64 |
| Min / median / max | −4.67 / +2.33 / +8.00 pp |
| Same sign as the overall +2.33 pp | 43 (67.2%) |
| Opposite sign (Refine ahead) | 17 (26.6%) |
| Zero difference | 4 (6.3%) |

- **Where the opposite-sign pairs come from.** They involve Meta r02 (8 of 8 Refine partners), Meta r05 (5), Meta r01 (3), and Meta r07 (1).
- **The midterm pair, r01-r01.**
  - On the test, Meta r01 scores 41/150 and Refine r01 43/150, a difference of −1.33 pp with a paired 95% interval of [−6.67, +4.00] pp.
  - The pair agrees on most scenarios: both pass 34, both fail 100, Meta only 7, Refine only 9.
  - For reference, the midterm (E4/P1, validation20, protocol v1.1) had 9/20 vs 11/20, or −10 pp.
  - So the r01 pair points the same direction as in the midterm, but it is one of the 17 opposite-sign pairs and does not represent the 8-vs-8 comparison.

### (c) Validation100 versus test success

| Harness | validation100 | test |
| --- | ---: | ---: |
| Manual | 45.0% | 36.7% |
| Meta r01 / r02 / r03 / r04 | 28 / 32 / 34 / 37% | 27.3 / 24.7 / 33.3 / 33.3% |
| Refine r01 / r02 / r03 / r04 | 37 / 34 / 26 / 27% | 28.7 / 27.3 / 25.3 / 25.3% |
| Meta compressed | 29.0% | 26.7% |

| Set | n | Spearman | Pearson |
| --- | ---: | ---: | ---: |
| All harnesses with both results | 10 | +0.80 | +0.83 |
| Automatic r01-r04 only | 8 | +0.74 | +0.67 |

- **Ranks carried over.** Ranks were largely preserved. Within each method, the two best harnesses on validation100 were also the two best among r01-r04 on the test.
- **Levels fell.** Every harness scored lower on the test.
- **Spreads.** The Refine spread narrowed from 26-37% to 25.3-28.7%. The Meta spread stayed similar: 28-37% versus 24.7-33.3%.
- **Driver of the all-harness correlation.** It is helped by Manual, which is highest on both sets.

### (d) Approximate test-set sigma_h (post hoc approximation)

The test has one generation run per harness, so generation noise was not observed. The approximation rescales the validation V_gen (2.00 pp² at n = 100) to n = 150 scenarios: V_gen_test ≈ 2.00 × 100/150 = 1.33 pp². It then computes sigma_h ≈ sqrt(max(0, S2_test − V_gen_test)).

| Harness set | Quantity | Meta | Refine | Combined (mean S2) |
| --- | --- | ---: | ---: | ---: |
| r01-r08 | S2_test | 11.14 pp² | 2.51 pp² | 6.83 pp² |
| r01-r08 | **approx. sigma_h** | **3.13 pp** | **1.08 pp** | **2.34 pp** |
| r01-r04 (validation comparison) | approx. sigma_h | 4.22 pp | 1.15 pp | 3.09 pp |
| r01-r08, V_gen_val at its descriptive lower bound (0.25) | approx. sigma_h | 3.31 pp | 1.53 pp | 2.58 pp |
| r01-r08, V_gen_val at its descriptive upper bound (15.25) | approx. sigma_h | 0.99 pp | 0 (truncated) | 0 (truncated) |

**Assumptions.**

1. The mean per-scenario regeneration variance is the same on the test as on validation100, so V_gen scales as 1/n.
2. Regeneration outcomes are independent across scenarios.
3. The V_gen from two validation pairs (Meta r01, Refine r01) applies to every harness of both methods.
4. This is an approximation, not an estimate with an interval.

For reference, the validation sigma_h was 4.41 pp [1.95, 7.42].

### (e) Success by tier, and error direction per harness

**Success by tier** (% of scenarios; T6-T8 had 0 passes for every unit):

| Unit | T1 (5) | T2 (32) | T3 (76) | T4 (23) | T5 (9) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Manual | 40.0 | 59.4 | 38.2 | 21.7 | 0.0 |
| Meta mean (8) | 40.0 | 50.8 | 28.8 | 13.6 | 11.1 |
| Refine mean (8) | 40.0 | 46.1 | 27.3 | 12.5 | 4.2 |
| Meta compressed | 40.0 | 43.8 | 27.6 | 8.7 | 11.1 |

- **Per-harness ranges.** T2: Meta 40.6-62.5%, Refine 40.6-50.0%. T3: Meta 23.7-32.9%, Refine 22.4-31.6%.
- **T5.** The single T5 pass per Meta harness is the same count for every Meta harness (1/9). Refine r04 has 2/9, Refine r08 1/9, and the other Refine harnesses 0/9. Manual has 0/9.
- **Full table.** It is in `analysis/results.json`.

**Error direction** (counts of the 150 scenarios with a confirmed counterexample; every semantic failure has at least one confirmed direction):

| Harness | Overgrant | Overdeny | Overgrant only | Overdeny only | Both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Manual | 76 | 46 | 41 | 11 | 35 |
| Meta r01 / r02 / r03 / r04 | 63 / 66 / 66 / 72 | 71 / 84 / 61 / 59 | 24 / 20 / 28 / 30 | 32 / 38 / 23 / 17 | 39 / 46 / 38 / 42 |
| Meta r05 / r06 / r07 / r08 | 69 / 67 / 64 / 64 | 73 / 56 / 60 / 64 | 27 / 33 / 30 / 29 | 31 / 22 / 26 / 29 | 42 / 34 / 34 / 35 |
| Refine r01 / r02 / r03 / r04 | 73 / 66 / 62 / 61 | 69 / 68 / 74 / 72 | 32 / 28 / 24 / 24 | 28 / 30 / 36 / 35 | 41 / 38 / 38 / 37 |
| Refine r05 / r06 / r07 / r08 | 57 / 70 / 65 / 65 | 69 / 69 / 72 / 73 | 25 / 29 / 27 / 23 | 37 / 28 / 34 / 31 | 32 / 41 / 38 / 42 |
| Meta mean / Refine mean | 66.4 / 64.9 | 66.0 / 70.8 | 27.6 / 26.5 | 27.3 / 32.4 | 38.8 / 38.4 |
| Meta compressed | 71 | 77 | 23 | 29 | 48 |

Manual's failures lean toward overgrant: 41 overgrant-only against 11 overdeny-only. The automatic harnesses are roughly balanced, or lean toward overdeny.

### (f) Qualitative error analysis

**Selection.** The rule gives 18 candidate scenarios. Six of them have all 16 automatic harnesses with a confirmed overdeny; the top 4 by the fixed ranking are below. The full candidate list is in `analysis/results.json`. In each of the four:

- all 16 automatic harnesses, and the compressed harness, fail with overdeny only;
- none fails on syntax or schema;
- Manual passes.

The cases are described by role category and sentence structure only (sanitized at M3, see the note at the top). Role categories:

- **Role A** is the role named in the success guarantee.
- **Roles B and C** are the other roles listed with role A in the same necessary-condition clause.

| Case | Scenario (tier) | Who is denied in the counterexample |
| --- | --- | --- |
| 1 | classified_documents-readDocument-T3-011 (T3) | a principal with role B only |
| 2 | datacenter_access-enterCage-T2-064 (T2) | a principal with role C |
| 3 | expense_reimbursement-approveReport-T3-093 (T3) | a principal with role B but not role A |
| 4 | immigration_casework-clearSecurityCheck-T3-016 (T3) | a principal with role B |

**A common structure.** All four scenarios follow the same template:

1. Several roles appear together in necessary-condition clauses of the form "A role-1 or role-2 may <act> only when <condition>". These are paired with "must not" prohibitions.
2. A final success guarantee names one of those roles: "A request by a role-1 … that does not trip any prohibition above must be able to succeed".

**Case 1 (classified_documents-readDocument-T3-011, T3).**
- **Requirement structure.** An or-list of two roles (A or B) with three necessary conditions: an ordering comparison between a principal attribute and a resource attribute, a request-context condition, and a resource-status condition. One prohibition restates the comparison condition. The success guarantee names role A.
- **Manual.** One permit for role A or role B under all three conditions.
- **Automatic (17/17).** The permit names only role A. Each of the 17 policies fails only one floor check out of 5, and passes every ceiling check.
- **Counterexample (one floor check).** A principal with role B only, meeting all three conditions. The reference floor permits this; every automatic policy denies it.

**Case 2 (datacenter_access-enterCage-T2-064, T2).**
- **Requirement structure.** An or-list of three roles (A, B, or C) with one necessary condition on the resource state, introduced by "only while" rather than "only when". An exception lifts that condition when a principal-attribute condition holds. One prohibition covers two other resource states when the principal-attribute condition fails. The success guarantee names role A.
- **Manual.** It permits all three roles when the state condition or the exception holds, and forbids the prohibited combination.
- **Automatic (17/17).** The permit names only role A; in Meta r01 and Refine r01 it is a bare role-membership test with no other condition. Each of the 17 policies fails only one floor check out of 7 and passes every ceiling check. So the verifier finds no defect in how the forbid and the exception are scoped.
- **Counterexample (one floor check).** A principal with role C, for whom the exception does not hold, acting on a resource that meets the state condition, is denied.

**Case 3 (expense_reimbursement-approveReport-T3-093, T3; roles as boolean principal attributes).**
- **Requirement structure.** An or-list of two roles (A or B), each a boolean principal attribute, with two necessary conditions: a request-context condition and a time-window condition. A prohibition bars role A from acting on a resource that the principal submitted (a self-relation). The success guarantee names role A.
- **Manual.** It permits the disjunction of the two role attributes, with forbids for the self-relation, the context condition failing, and the time window failing.
- **Automatic (17/17).** The permit requires role A's attribute; in Meta r01 and Refine r01 it also requires the absence of the self-relation, the context condition, and the time window, with forbids matching Manual's. Each of the 17 policies fails only one floor check out of 6 and passes every ceiling check.
- **Counterexample (one floor check).** A principal with role B but not role A, meeting both conditions, is denied.

**Case 4 (immigration_casework-clearSecurityCheck-T3-016, T3).**
- **Requirement structure.** An or-list of two roles (A or B) with three necessary conditions: an assignment relation between the principal and the resource, a request-context condition, and a time-window condition. Each condition has a matching prohibition. The success guarantee names role A.
- **Manual.** A single permit for either role under all three conditions, with no forbid.
- **Automatic (17/17).** The permit names only role A; in Meta r01 and Refine r01 a forbid covers either role when any condition fails. Each of the 17 policies fails the same two floor checks out of 8 and passes every ceiling check.
- **Counterexample.** Two floor checks fail. In both, a principal with role B who meets all three conditions is denied.

**Classification.** All four cases fall in **over-restriction (过度限制)**, with the same sub-type: the grant population is narrowed to the role named in the success guarantee. The other categories were checked and do not apply:

Every ceiling check passes for all 17 automatic policies in all four cases, and the only failed checks are the floors that the guaranteed role does not cover. So the verifier finds:

- **Missing condition (遗漏条件).** No overgrant from a missing condition.
- **Exception scope (例外范围).** No mis-scoped exception, including the exception in case 2.
- **Rule interaction (规则交互).** No failure of rule interaction.

The failure is in the permit's role set only. This was verified mechanically for all four scenarios: in 17 of 17 automatic policies (16 harnesses plus meta-compressed), the permit mentions only the guaranteed role, while Manual's permit mentions every role in the necessary-condition clauses.

**Does the pattern extend beyond the four?** The next two candidates under the same ranking (ranks 5 and 6) were read to check this; they were not part of the selected four.

- **research_instruments-operateInstrument-T3-058.** The same mechanism. In 17/17 automatic policies the permit names only role A, and a principal with role B is denied (Manual names both).
- **patent_prosecution-accessApplication-T4-003.** The same mechanism for overdeny. The requirement gives three roles separate access paths. In 17/17 automatic policies the permit covers only one role's path (that role plus a principal-resource relation), with no path for the other two roles. A principal with one of those roles who meets that role's assignment condition is denied (Manual has all three paths).
  - This case also has **missing-condition (遗漏条件) overgrants** in 11/16 harnesses. For example, Meta r01's permit checks only the principal-resource relation, without that role's membership test, so a principal with no roles who holds that relation is permitted.

How often this mechanism occurs across all automatic overdeny failures was **not measured**.

**A mechanism hypothesis, from the harness texts (not tested).** Several automatic harnesses contain explicit instructions that produce this reading. These harnesses are not held-out material and are quoted verbatim:

- **Meta r02.** "Treat 'only when' and 'must not unless' as prerequisites, not automatic grants to everyone meeting them. … An explicit success guarantee supplies authorization for its stated population, subject to applicable restrictions; do not extend it to other roles mentioned nearby."
- **Refine r06.** "A statement that a particular class of requests must succeed establishes permission for that class under its stated conditions; do not generalize it to other principals or circumstances."
- **Refine r07.** "Do not extend a success guarantee for one population to every population mentioned nearby."
- **Refine r01, Meta r05, Refine r08.** Similar wording: a success guarantee establishes permission "for its stated population" or "within its stated scope".
- **Manual.** It has no such rule. It asks to "identify each action, eligible principal, …" and to "implement the stated permissions and restrictions together".

The shared design packet's first error note is a plausible common source. It describes a design20 case where the Manual baseline "broadened an organization-unit exception into permission for non-owner cases", and it says to "distinguish an exception to a prohibition from an independent grant". Both construction methods saw this packet.

There is also a specification question here. Grammatically, "may … only when" states a necessary condition. The verifier's floor, however, treats each listed role as eligible when the conditions hold. So the automatic harnesses adopt a literal reading that this benchmark scores as overdeny.

## Error analysis

None. Every outcome was resolved, every pairing and counterexample file was found, and the reproduction check passed.

## Interpretation

- **Manual versus automatic (post hoc).** Manual outperformed the automatic harnesses by 8.3 pp on average, with an interval excluding zero. Against each method's mean, the intervals also exclude zero. This is post hoc, and Manual is a single, manually authored harness, so this does not generalize to manual harnesses as a class.
- **Single-harness pairs.** A single-pair comparison, like the midterm's, would have pointed the opposite way to the 8-vs-8 estimate in about a quarter of the possible pairs, including the r01-r01 pair. This is direct evidence for why the study needed multiple harnesses per method.
- **Validation to test.** Harness ranks largely carried over, but levels fell and the Refine spread narrowed.
- **Test-set sigma_h.** The approximate value, 2.3 pp combined, is below the 4 pp design threshold. It is driven by Meta (3.1 pp versus Refine 1.1 pp), and it is sensitive to the assumed generation noise.
- **The qualitative cases** point to one shared, systematic failure in both automatic methods. Narrowing the grant to the role in the success guarantee produces an identical overdeny across all 17 automatic policies in each case. Because both methods share it, it does not separate Meta from Refine. It plausibly lowers both, relative to Manual, on scenarios with this template.

## Limitations

- **Post hoc.** Every analysis here was requested after the preregistered results were seen. No multiplicity adjustment is applied, and the intervals in (a) and (b) are descriptive.
- **Manual's provenance.** Manual is one harness, written before protocol v2, with no construction randomness.
- **The sigma_h approximation** rests on the stated assumptions. Test-set generation noise was not observed.
- **Case selection.** The qualitative cases were selected by a fixed rule but are not representative of all failures. The frequency of the mechanism was not measured.
- **Directions without the reference text.** Floor and ceiling directions were inferred from verifier outputs without opening reference policies.
- **Mechanism.** The link from harness wording and the design packet to the failure is a hypothesis; no intervention was run.

## Next action

None required; the results are reported at G3. A possible follow-up, if the user asks: a mechanical count of how many automatic overdeny failures fit the "grant narrowed to the guaranteed role" pattern across all 150 scenarios. This needs zero model calls.

## Reproduction

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B scripts/posthoc_test_v2.py --e10 E10-20261126-test --e10a E10A-20261127-test-analysis --e8a E8A-20261126-validation-analysis --output <new dir>
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B -m unittest tests.test_v2_posthoc_tools
```

The qualitative case reading uses the E10 task records (kept outside git; see `E10/excluded_from_git.json`) and the raw verifier outputs under `verifier_v2/E10-20261126-test/` in the raw store.
