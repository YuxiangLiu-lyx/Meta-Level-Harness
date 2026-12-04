# Meta-level harness design for natural-language-to-Cedar translation

A *harness* is a short, static set of instructions that guides a model through a task. This project asks whether a model writes a better harness for itself when it first writes design guidance and then the harness (**Meta**) than when it drafts a harness and then revises it (**Refine**). The task is translating natural-language access requirements and a Cedar schema into one Cedar policy, which a formal verifier then checks. The model is GPT-6.1 Sol, run through the Codex CLI.

On 150 held-out test scenarios, Meta was not better than Refine: the difference was +2.33 percentage points (pp), 95% interval [−1.00, +6.00] ([E10](artifacts/experiments/E10-20261126-test/report.md)). A fixed **Manual** baseline (36.7% success) beat every automatic harness (24.7–33.3%) ([E10](artifacts/experiments/E10-20261126-test/report.md)).

Follow-up experiments traced much of that gap to over-denial. The automatic harnesses tell the model to read a requirement of the form "X or Y may … only when …" as a prerequisite rather than a grant. The resulting policies deny roles that should be allowed. Removing one note (note 1) from the material given to every design stage changed this. A preregistered confirmatory run used 224 of 225 held-out scenarios that had never been opened. In it, harnesses built without note 1 succeeded more often (+8.11 pp [+3.87, +12.87]) and over-denied less (−15.92 pp [−22.62, −9.60]) than harnesses built with it ([E13](artifacts/experiments/E13-20261128-confirm/report.md)). Most of them still stated the rule, so how note 1 acts was not settled.

## Results

| Study | Status | Main result | Report |
| --- | --- | --- | --- |
| First round, 20 validation scenarios, one harness per method | Exploratory | Successes out of 20: Manual 12, Direct 10, Meta 9, Refine 11 | [E4](artifacts/experiments/E4-20261110-validation/report.md) |
| Meta vs Refine on 150 held-out scenarios (8 harnesses each) | Preregistered primary analysis | Meta − Refine +2.33 pp [−1.00, +6.00]: no evidence for Meta > Refine, and no evidence of equivalence | [E10](artifacts/experiments/E10-20261126-test/report.md) |
| Manual vs the 16 automatic harnesses, same data | Post hoc | Manual − automatic mean +8.33 pp [+2.54, +14.29] | [E10P](artifacts/experiments/E10P-20261127-test-posthoc/report.md) |
| Mechanism: remove the "only when" sentences, or add them to Manual | Exploratory; post hoc hypotheses, predictions preregistered before the run | Removal: over-denial −10.00 pp [−14.83, −5.33], success +6.00 pp [+2.33, +10.00]. Adding them to Manual: over-denial +13.33 pp [+6.67, +20.67], success −6.67 pp [−13.33, −0.67]. The effects concentrate in 37 of 150 scenarios that a frozen text rule selects. | [E11](artifacts/experiments/E11-20261127-mechanism/report.md) |
| Design material without note 1 (8 new harnesses) | Exploratory; post hoc hypothesis | 3 of 8 harnesses state the "only when" principle, against 8 of 8 with note 1. Success +10.0 pp [+6.3, +13.9] against Direct harnesses built in the same batch. | [E12](artifacts/experiments/E12-20261128-hnote1/report.md) |
| Confirmation on 224 never-opened scenarios (6 vs 6 harnesses) | Confirmatory, preregistered | Without note 1: success +8.11 pp [+3.87, +12.87], over-denial −15.92 pp [−22.62, −9.60], larger on the "only when" subset (+11.14 pp [+2.02, +21.87]). Adding the "only when" sentences to Manual: over-denial +20.09 pp [+13.84, +26.34], success −11.61 pp [−16.52, −6.70]. Whether removing note 1 removes the principle sentence itself was inconclusive (5 of 6 still state it). | [E13](artifacts/experiments/E13-20261128-confirm/report.md) |

Intervals are 95% bootstrap intervals. [docs/EXPERIMENT_LOG.md](docs/EXPERIMENT_LOG.md) lists every experiment, including the analyses, maintenance runs, and the first-round post hoc analysis ([P1](artifacts/posthoc/P1-20261111-midreport/report.md)).

## How the study is built

- **Task.** Scenarios come from the RAISE / CedarForge data set ([upstream](https://github.com/Aizhouym/raise), commit `206962d`). Each scenario has natural-language requirements, a Cedar schema, reference policies, and a verification plan. The model sees only fixed public instructions, the harness, the requirements, and the schema, and returns one Cedar policy.
- **Scoring.** A policy succeeds if it parses, validates against the schema, and passes every check in the verification plan. The checks use Cedar 4.14.1 and the CVC5 1.4.2 solver. A failed check gives a counterexample: an over-grant (a request that should be denied is allowed) or an over-denial (a request that should be allowed is denied).
- **Methods.** Manual is a fixed checklist prepared before the study. Direct writes a harness in one stage. Meta writes guidance and then a harness in a second, fresh session. Refine writes a harness and then revises it in a fresh session. Every automatic stage gets the same design material: three example scenarios, the Manual harness, and summaries of Manual's errors. A harness is static JSON text of at most 500 words, with no tools, retrieval, or repair loop.
- **Model and runtime.** GPT-6.1 Sol at medium reasoning effort, through the official Codex CLI with a ChatGPT subscription login. Every call is a fresh, ephemeral session with all tools disabled. Calls ran one at a time.
- **Data.** Development scenarios come from the published non-held-out split, grouped so that near-duplicates stay together. The 150 test scenarios were opened only after the test configuration was frozen. The other 225 held-out scenarios were opened only for the confirmatory run.
- **Process.** Each experiment was frozen (file hashes plus a snapshot zip) and approved by the author before any model call. Every attempt is logged in a ledger.

## Repository map

- `artifacts/experiments/`: one folder per experiment (E0–E13), with freezes, snapshots, plans, scores, and a `report.md`. Folders ending in `A` or `P` hold analyses that made no model calls.
- `artifacts/harnesses/`, `artifacts/harnesses_v2/`: the generated harnesses, unedited.
- `artifacts/posthoc/`: post hoc analyses (P1 for the midterm, P2 for the midterm review).
- `artifacts/maintenance/`: maintenance runs (M0–M4): raw-store move, held-out cleanup before pushing, and the code cleanup.
- `artifacts/analysis_revisions/`: a superseded first-round analysis (a1).
- `artifacts/task_ledger.jsonl`, `artifacts/task_ledger_v2.jsonl`: one row per model attempt.
- `configs/`: runtime, verifier, Manual harness, and public instructions.
- `data/`: scenario IDs, hashes, and answer-free inputs. Held-out inputs are not in git.
- `docs/`: [protocol](docs/RESEARCH_PROTOCOL.md), [experiment log](docs/EXPERIMENT_LOG.md), and [current status](docs/STATE.md).
- `reports/midterm/`: midterm report source and its checks.
- `scripts/`: command-line entry points ([scripts/README.md](scripts/README.md)).
- `src/harness_lab/`: shared code for the Codex backend, verifier, runner, and statistics.
- `tests/`: unit tests.
- `harness_design_proposal.pdf`, `midway_report.pdf`: the proposal and the submitted midterm report.

## How to reproduce

**Offline analysis, no model calls.** Python 3.13 and the standard library are enough:

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts
python3.13 -B -m unittest discover -s tests
python3.13 -B scripts/analyze_v2.py validation --e8 E8-20261126-validation100 \
  --e9 E9-20261126-compression --e9v E9V-20261126-compression-validation100 --output /tmp/e8a
python3.13 -B scripts/review_offline.py analyze artifacts/posthoc/P1-20261111-midreport/review_bundle --output /tmp/p1
```

Without the external raw store, tests that need it or need files kept out of git are skipped. Each report ends with the command that produced it. The analyses of the held-out runs (E10–E13) read score files that are kept out of git because they name held-out checks; their outputs are committed. Raw model events and verifier logs are in an external store that is not published.

**Full re-runs.** Each experiment folder holds `freeze*.json` and `snapshot*.zip`. Unzip the snapshot into a clean checkout to get the exact code and configuration; the current working tree no longer matches the older freezes. A re-run needs the Codex CLI with a ChatGPT login, the verifier binaries (`scripts/install_verifier.py`), and the upstream data. Generation is not bit-for-bit reproducible, so a re-run is a new sample and needs a new experiment ID.

## Limitations

- One model and one runtime. The Codex CLI adds its own fixed system prompt, so results may not transfer to other models or interfaces.
- Each harness generated one policy per scenario. Rerunning with identical inputs changes some outcomes, and most intervals resample scenarios, not reruns.
- Verification plans can require relationships that the requirement text does not state, so passing the plan is not a complete measure of a correct translation.
- The Manual baseline was prepared in an AI-assisted setup, not written independently by a person.
- The over-denial hypotheses (E11, E12) were formed after looking at test results. Only E13 is confirmatory, and it excluded one scenario whose verification plan cannot run (deviation E13-D1).
- Some first-round evidence is incomplete: 61 solver-log hashes are unavailable ([P1](artifacts/posthoc/P1-20261111-midreport/report.md)). Token use is unknown for attempts that timed out.

## Use of AI tools

- **Engineering assistant.** Claude Code wrote the code, tests, analysis scripts, and report drafts under the rules in [CLAUDE.md](CLAUDE.md). Codex filled this role in the first round, until 2026-11-26.
- **Experimental subject.** GPT-6.1 Sol, through the Codex CLI, was used only as the experimental subject, in isolated sessions.
- **Research decisions.** The author made all research decisions: approving every experiment before it ran, exclusions, and scope.
- **Midterm report.** It was drafted with AI assistance, under the course rules as the author confirmed them.
