# Midterm progress report

Title: **An Exploratory Comparison of Static Harness Construction for Cedar Policy Synthesis**

The manuscript compares static harness construction methods for Cedar policy synthesis. The 2026-11-12 revision includes a token-expiry example, construction instructions, harness excerpts, and a plan for further experiments. See the [course requirements](course_requirements.md) for the format and writing-policy record.

## Deliverables

| File | Purpose |
| --- | --- |
| [main.pdf](main.pdf) | Anonymous ACL review-format PDF. |
| [main.tex](main.tex) | Editable manuscript source. |
| [references.bib](references.bib) | Six cited and verified references. |
| [abstract.txt](abstract.txt) | Plain-text abstract for review or the OpenReview form. |
| [verification.json](verification.json) | Actual page count, abstract length, build/anonymity checks, and evidence limitations. |
| [claim_evidence_map.md](claim_evidence_map.md) | Internal source index; not an anonymous attachment. |
| `checks/` | Supporting offline and PDF check records; not an anonymous attachment. |
| [R2 revision record](revisions/R2-20261112/README.md) | Exact instruction sources, proposed budget arithmetic, fresh checks, and preserved previous verification. |
| `harness_table.tex`, `execution_table.tex`, `plan_table.tex` | Instruction excerpts, concise execution coverage, and prospective experiment plan. |

The recorded PDF has **4 body pages and 1 reference page**, with a **104-word** abstract. The ACL `review` option hides author names. The 2026-11-12 checks found no unresolved citations, missing files, or overfull boxes; eight underfull-line warnings remained. Page counts and artifact hashes are in `verification.json`.

## Build

From the repository root:

```bash
sh reports/midterm/build.sh
```

The command uses latexmk, pdfLaTeX and BibTeX, puts intermediate files in the ignored `build/` directory, and writes `main.pdf`. TeX Live 2025 (pdfTeX 1.40.27) and latexmk 4.86a were used. Standard LaTeX packages include Times, latexsym, fontenc, microtype, inconsolata, booktabs, natbib and hyperref. The bundled official `acl.sty` and `acl_natbib.bst` are unchanged; their revision and hashes are in `template_provenance.json`. No network connection, experimental model call, or solver run is needed to build.

Optional macOS rendering and inspection, using a new output path:

```bash
swift reports/midterm/inspect_pdf.swift reports/midterm/main.pdf /tmp/new-midterm-pdf-review
```

After manuscript edits, rebuild and recheck the PDF. The verification records describe the 2026-11-12 build. M6 shortened this README and `course_requirements.md` and removed one comment from `main.tex`, so those three recorded hashes now differ. The TeX content and saved PDFs are unchanged.

## Evidence and check scope

All results come from saved E4 outcomes and P1 post-hoc analysis. Success counts remain 12/20, 10/20, 9/20, and 11/20; all type failures stay in the primary denominator. Meta-Refine counts remain 8/1/3/8, with a -10 percentage-point difference and a conditional paired bootstrap interval of [-30,+10] points.

The original checks remain unchanged in `checks/`: 19 tests passed, bundle relocation passed, and the historical audit was INCOMPLETE. They were not rerun merely for this report revision; experiment implementation and evidence are unchanged. R2 performs a fresh saved-result recomputation in a temporary directory from the previously verified remote clone, compares it with P1 and E4, and checks exact instruction quotations against saved artifacts and original final-response hashes. PDF compilation, rendering, page/abstract counts, and anonymity checks are new. R2 outputs are in `revisions/R2-20261112/checks/`; the previous manuscript's verification record is preserved separately.

Three findings remain distinct:

1. Saved outcomes and call accounting can be recomputed offline.
2. Current exported validator/solver decisions support all 80 saved scores.
3. Full historical byte-level audit remains **INCOMPLETE**: 61 of 538 original semantic-check hashes are unavailable across nine results; 477 match. All four discordant cases retain their key evidence. No rerun is used to claim recovery.

The existing `scripts/audit_evidence.py` intentionally exits 2 for this gap. Incomplete raw coverage yields `UNKNOWN`/`null` for aggregate tool-event audit status, not a passing zero-event audit. Validator-gate hashes were first captured at export rather than execution.

## Submitted version

The submitted PDF is [midway_report.pdf](../../midway_report.pdf). The `main.pdf` in this directory is a different build. The proposed experiments in the manuscript are historical plans; subsequent work is recorded in the [experiment log](../../docs/EXPERIMENT_LOG.md).
