# Editorial revision R2

Date: 2026-11-12. Base commit: `d71f6060b659b6f4ee953ef4560bdfd1a87ebda8`.

Status: **COMPLETE_REPORT_REVISION_PENDING_FINAL_REVIEW**.

This revision responds to peer feedback about motivation, method visibility, and feasible next experiments. It translates the student's supplied token-expiry example, develops a mechanism hypothesis without calling it preregistered, adds exact artifact excerpts, simplifies existing prose, and calculates prospective budgets. The public course page initially prompted writing placeholders; the student subsequently confirmed updated rules allowing AI to complete the report. The completed revision follows that confirmation and records its source in [course requirements](../../course_requirements.md).

Changes:

- Use the student's concrete secret/token example before the technical definition, followed by a proposed mechanism and competing explanation. Do not invent a historical prediction.
- Describe the baseline directly as AI-assisted, name the upstream CedarForge corpus and pinned release, and expose the harness fields and actual instruction excerpts.
- Show an actual Refine draft/revision pair without attributing score differences to a sentence.
- Move execution numbers into a compact table, remove internal E0-E5/a1/a2 labels from the PDF, and keep all limitations in the evidence map.
- Keep paired counts in the table, retain the interval and its conditional scope, and remove repeated caveats from individual cases.
- Provide staged planning options, explicit call arithmetic, completion criteria, and a separate held-out gate. These are not approved experiments.

## Files

- `harness_evidence.json`: exact quotations, JSON locations, source hashes, stage instructions, and pinned upstream naming evidence.
- `revision_notes.md`: source interpretation, planning arithmetic, and remaining review decisions.
- `proposed_plan.json`: machine-readable hypothetical budget arithmetic and prerequisites.
- `previous_verification.json`: unchanged copy of the prior verification record. Its historical checks still apply to that earlier manuscript, not this revised PDF.
- `checks/`: new editorial, artifact, numerical, and PDF checks. Existing `../../checks/` is preserved.

The prior PDF and source are recoverable at the base commit. E0-E5, freezes, a1/a2, P1, harnesses, policies, and original evidence are unchanged. The detailed a1-to-a2 explanation remains in the internal claim map and historical analysis. No model call, solver run, sample draw, held-out content read, commit, remote push, or OpenReview upload is part of R2.
