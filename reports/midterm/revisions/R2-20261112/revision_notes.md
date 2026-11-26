# Revision reasoning and planning notes

These are internal evidence and reasoning notes, not an anonymous submission attachment. The student confirmed updated requirements allowing AI to complete the report. The revised PDF therefore contains a complete narrative without student-writing placeholders. It still requires normal author review and manual submission. The underlying public-policy check and later student update are recorded separately in `../../course_requirements.md`.

## Introduction: supplied example and proposed rationale

The student supplied the token-expiry example in the review: a policy may be syntactically valid but allow expired-token access. The edited introduction translates that hypothetical example. In the actual Kubernetes observation, Meta failed type checking, so its authorization behavior was not evaluated. Do not describe an observed Meta overgrant for that case.

Facts available for the student's explanation:

- A static harness is reused across scenarios; its construction can affect many later translations without changing model weights.
- Meta separates guidance from final instruction writing; Refine starts from a concrete draft. Neither process receives intermediate evaluation.
- A possible mechanism to discuss is whether an explicit design step helps identify recurring semantic constraints before drafting. A competing explanation is that such guidance can omit concrete target-language details. These are candidate interpretations, not a recovered preregistered hypothesis.
- Current results do not support a general Meta advantage. They also cannot determine whether the particular harnesses are typical of their construction methods.

The manuscript frames this as a mechanism to investigate, not a preregistered prediction. An earlier proposal or the student's own recollection could establish the original rationale; the current evidence does not. Final review should preserve that distinction.

## Methods: facts to explain

Use `harness_evidence.json` to inspect the full saved instructions before choosing excerpts. Table 1's wording selection is post hoc, not a controlled prompt ablation.

| Artifact | Observed content or change | Interpretation limit |
| --- | --- | --- |
| Meta guidance | Prioritizes permission boundaries and exception scope over extra syntax reminders. | Not evidence that this prioritization caused datetime errors. |
| Meta final | Restricts grants to their stated principal population. | All methods also contain semantic and schema guidance. |
| Refine draft to final | Five instruction blocks become six; an explicit warning against deriving permission from absent prohibitions appears. Input order is unchanged. | The draft already says to deny access without stated authorization. Do not claim the revision invented default denial. |
| All final harnesses | `instruction_blocks`, `input_order`, `checklist`; complete requirements then schema. | Mental checks are instructions, not executed verification or model-side tools. |

The upstream README calls the bundled corpus CedarForge. Cite RAISE and identify its pinned data release; do not invent a separate benchmark name. The 20-case validation set is an implementation pilot without a power calculation. The historical record does not justify claiming it was statistically sufficient.

## Results and interpretation

- Explain the result and pair tables, rather than repeating every count in prose.
- Preserve type failures in the main comparison. A type failure prevents semantic checking; it is not evidence of semantic success.
- The paired interval covers both directions and is conditional on the saved harnesses and outputs. It neither proves equivalence nor measures construction variance.
- Separate three evidence questions: saved-result recomputation, agreement of available logs with scores, and completeness of original logs. Only the last is incomplete.
- The grants case supports a specific role/approval error. The Kubernetes case supports a specific API/type error. Neither identifies a causal harness sentence.

The revision connects these observations to repeated construction and a shared language-guidance diagnostic. They motivate the next experiment without establishing a successful optimization method.

## Prospective experiments: decisions still needed

The paper's planning table and `proposed_plan.json` are candidate scales to make the review concrete. They are not a new freeze or authorization. Weeks start only after approval of a new protocol. The final-report instructions name December 17, while the website schedule says TBD; confirm the applicable date and available working days.

| Stage | Nominal additional calls | Completion criterion |
| --- | --- | --- |
| Logging prerequisite | 0 | Two evaluations of identical policy text retain distinct immutable paths; hashes and manifest checks pass; timeout enforcement is checked offline. Do not recreate missing historical bytes. |
| Minimum repeat study | 2 x (1+2+2) construction + 6 x 20 policy = **130** | Two new harnesses for each of Direct, Meta, Refine; all six scored on the existing validation set; every attempt retained. Include all three harnesses per automatic method in a descriptive repeat comparison. |
| Optional sample expansion | 4 original harnesses x 20 new scenarios = **80** | Sample groups before outcomes, exclude design/validation/held-out groups, freeze IDs; report the new set separately and a 40-case fixed-harness aggregate. No best harness selection. |
| Optional type guidance diagnostic | 4 original harnesses x 20 existing scenarios x 2 fresh arms = **160** | Freeze one identical Cedar supplement before either arm; balanced arm order, identical runtime, no outcome-dependent supplement changes, primary success and separate error categories for every method. |
| Final held-out, separate gate | 2 predetermined final systems x 375 = **750** | Freeze system-selection rule and analysis before opening data; primary Meta/Refine pair only; full four-method testing would instead cost 1500. |

Minimum development scope is 130 nominal calls. All development options total 370; a proposed hard cap of 400 leaves at most 30 recovery attempts. At most one retry per missing-response infrastructure failure, no semantic retry, stop on authentication/quota failure. These are **new-round** estimates, not permission to exceed the first-round 120 cap, of which 110 attempts are already used. Token cost and actual runtime cannot be guaranteed from the current logs. Held-out calls and their recovery reserve require a separate allocation.

Three harnesses per automatic method permit only a rough descriptive view of variability. Their scores also contain policy-generation noise; this design does not isolate pure construction variance. Report per-harness outcomes, keep scenarios as paired units, and avoid claiming a precise variance estimate. Runtime changes must be recorded as a possible cross-run confound.

The expansion deliberately holds the original four harnesses fixed. It answers a conditional generalization question and does not extend the repeat experiment to 40 cases. Extending all ten harnesses (Manual plus three per automatic method) would cost 200 new calls instead of 80. Do not conflate these designs.

If time or quota is insufficient, complete logging and the repeat study first, defer optional arms, and keep held-out closed. Do not decide which results to report after seeing outcomes.

Before executing future experiments, confirm available time and quota, the new protocol, and the final allocation. None of these prospective budget calculations authorizes new calls in the present turn. The report can describe them as a proposal while execution remains gated.
