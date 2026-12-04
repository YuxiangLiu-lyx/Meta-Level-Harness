# P2-reviewer-responses: zero-call analyses for the midterm review

**Status: IMPLEMENTED, TESTED, EXECUTED, ANALYZED. POST HOC.**
- **Request.** The user asked for these analyses on 2026-11-30, after the experiment phase ended (G9).
- **Not preregistered.** No preregistered result changes.
- **No new runs.** 0 model calls; the v2 ledger is still 10,753. 0 solver runs.
- **Not committed.** The user will review this first.

**Files**
- `scripts/posthoc_reviewer_p2_v2.py`, with tests in `tests/test_v2_posthoc_p2.py` (14 tests; the full suite has 254 OK with 1 skip).
- `analysis/results.json` holds all numbers and ID lists.
- `example.md` holds item 5, rendered verbatim from `results.json`.

The two runs of the script gave identical results, apart from a deliberate fix to the item 5 schema excerpt.

**Held-out rule.** For test150 (E10-E12) and E13, the outputs hold scenario IDs, counts, and categories only. No requirement, schema, policy, check-name, or counterexample text appears. Item 5 uses a validation scenario, which is not held-out.

**Abbreviations.**

| Term | Meaning |
| --- | --- |
| E4 | Protocol v1 validation20 run (the midterm data) |
| E8 | v2 validation100 run; g1 and g2 are the two generation runs |
| E10 | v2 test150 run (18 units) |
| E11, E12 | Later test150 runs that include same-input reruns |
| automatic harnesses | Meta r01-r08 and Refine r01-r08 |
| Pass | Verifier status PASS |

## 1. Pass-set overlap (reviewer 78TY)

**validation20, Manual (a) against Refine r01 (b):**

| Source | Manual passes | Refine r01 passes | Both pass | Manual only | Refine only | Both fail | Agreement | Cohen's kappa | Jaccard of pass sets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **E4** (v1; midterm data) | 12 | 11 | **9** | **3** | **2** | 6 | 75% | 0.49 | 0.64 |
| E8 g1 (v2) | 11 | 11 | 8 | 3 | 3 | 6 | 70% | 0.39 | 0.57 |
| E8 Manual g1 vs Refine g2 | 11 | 10 | 8 | 3 | 2 | 7 | 75% | 0.50 | 0.62 |

- In the midterm data, 9 of Manual's 12 passes are also Refine r01 passes. Each harness solves only 2-3 scenarios that the other does not.
- The two v2 runs give the same picture.
- The ID lists are in `results.json`.

**test150 (E10), Manual against each of the 16 automatic harnesses:**

| Statistic | Min | Median | Mean | Max |
| --- | ---: | ---: | ---: | ---: |
| Agreement (both pass or both fail) | 80.0% | 82.7% | 83.1% | 87.3% |
| Cohen's kappa | 0.54 | 0.61 | 0.62 | 0.72 |

- **Mean 2x2 counts over the 16 pairs.** Both pass 36.1; Manual only 18.9 (range 12-23); automatic only 6.4 (range 4-9); both fail 88.6.
- **Direction of disagreement.** In every pair, Manual-only passes outnumber automatic-only passes.
- **Manual passes and at least 9 of 16 automatic harnesses fail: 18 scenarios.** That is 18 of Manual's 55 passes. This equals the E10P candidate count.
  - All 16 automatic harnesses fail on 7 of the 18.
  - Among Manual's 55 passes, 23 are passed by all 16 automatic harnesses.
- **The reverse.** Manual fails while at least 9 of 16 automatic harnesses pass: 7 scenarios.

## 2. Common failures

**Units.**
- validation100 (E8) uses the 11 units that cover all 100 scenarios: Manual, Meta r01-r04 g1, Refine r01-r04 g1, Meta r01 g2, and Refine r01 g2. Direct ran on validation20 only.
- test150 (E10) uses all 18 units: Manual, the 16 automatic harnesses, and meta-compressed.

**Categories of the failing cells.** syntax; schema; semantic overgrant only; semantic overdeny only; semantic both. No failing cell was output-invalid or a semantic failure without a confirmed direction.

**Scenarios failed by every unit:**

| Data set | Units | Every unit fails | Sensitivity analysis |
| --- | ---: | ---: | --- |
| validation100 (E8) | 11 | **49 / 100** | Adding E9V meta-compressed (12 units): 49 |
| test150 (E10) | 18 | **81 / 150** | All 42 unit runs of E10, E11, and E12: 74 |

**By tier** (every unit fails / scenarios in the tier):

| Tier | T1 | T2 | T3 | T4 | T5 | T6 | T7 | T8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| validation100 | 1/6 | 5/17 | 27/55 | 7/13 | 7/7 | 2/2 | - | - |
| test150 | 3/5 | 9/32 | 41/76 | 16/23 | 7/9 | 3/3 | 1/1 | 1/1 |

**Failing cells of those scenarios, by category:**

| Data set | Cells | Syntax | Schema | Overgrant only | Overdeny only | Both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| validation100 | 539 | 5 | 8 | 142 | 82 | 302 |
| test150 | 1,458 | 6 | 148 | 424 | 225 | 655 |

**Dominant category per scenario:**

| Data set | Overgrant and overdeny | Overgrant only | Overdeny only | Schema |
| --- | ---: | ---: | ---: | ---: |
| validation100 | 28 | 14 | 7 | 0 |
| test150 | 39 | 21 | 14 | 7 |

**Reading.**
- About half of each data set is failed by every unit, Manual included. The share of such scenarios rises with tier.
- These shared failures are almost entirely semantic: 97.6% of the failing cells on validation100 and 89.4% on test150.
- Within them, overgrant appears more often than overdeny.
- Success differences between units can therefore arise only on the remaining scenarios: 51 on validation100 and 69 on test150. The overdeny comparisons count all scenarios, these included.

**Per-scenario detail.** IDs, tiers, and category counts are in `results.json`.

## 3. Flip rates under identical inputs

**Input identity.** It was checked for every cell of every pair:
- the prompt SHA-256;
- the output schema;
- the runtime config, without the attempt-cap fields;
- the command, with the temporary directory and output paths blanked.

All cells of all 9 pairs are identical. So each flip comes from the model's sampling, or from service-side changes between runs that the CLI does not report.

**Columns.**
- "P→F" is pass→fail among first-run passes.
- "F→P" is fail→pass among first-run failures.
- "Discordant" is the share of scenarios whose outcome changed.
- Intervals are Wilson 95%.

| Pair (first → second run) | Passes (1st, 2nd) | P→F | F→P | Discordant | Net change (pp) |
| --- | --- | --- | --- | --- | ---: |
| validation100 Meta r01, E8 g1 → g2 | 28, 30 | 1/28 = 3.6% [0.6, 17.7] | 3/72 = 4.2% [1.4, 11.5] | 4.0% [1.6, 9.8] | +2.00 |
| validation100 Refine r01, E8 g1 → g2 | 37, 35 | 4/37 = 10.8% [4.3, 24.7] | 2/63 = 3.2% [0.9, 10.9] | 6.0% [2.8, 12.5] | −2.00 |
| test150 Manual, E10 → E11 | 55, 53 | 6/55 = 10.9% [5.1, 21.8] | 4/95 = 4.2% [1.6, 10.3] | 6.7% [3.7, 11.8] | −1.33 |
| test150 Meta r05, E10 → E11 | 39, 43 | 0/39 = 0.0% [0.0, 9.0] | 4/111 = 3.6% [1.4, 8.9] | 2.7% [1.0, 6.7] | +2.67 |
| test150 Meta r07, E10 → E11 | 43, 43 | 5/43 = 11.6% [5.1, 24.5] | 5/107 = 4.7% [2.0, 10.5] | 6.7% [3.7, 11.8] | 0.00 |
| test150 Refine r04, E10 → E11 | 38, 40 | 3/38 = 7.9% [2.7, 20.8] | 5/112 = 4.5% [1.9, 10.0] | 5.3% [2.7, 10.2] | +1.33 |
| test150 Refine r08, E10 → E11 | 43, 37 | 8/43 = 18.6% [9.7, 32.6] | 2/107 = 1.9% [0.5, 6.6] | 6.7% [3.7, 11.8] | −4.00 |
| test150 Manual, E10 → E12 | 55, 51 | 9/55 = 16.4% [8.9, 28.3] | 5/95 = 5.3% [2.3, 11.7] | 9.3% [5.6, 15.1] | −2.67 |
| test150 Manual, E11 → E12 (additional) | 53, 51 | 6/53 = 11.3% [5.3, 22.6] | 4/97 = 4.1% [1.6, 10.1] | 6.7% [3.7, 11.8] | −1.33 |

**Pooled.** Percentile scenario bootstrap, 100,000 replicates, seed 20261130. All pairs of a data set share each resample.

| Data set | Pairs | P→F | F→P | Discordant |
| --- | ---: | --- | --- | --- |
| validation100, E8 generation repeats | 2 | 5/65 = 7.7% [1.7, 15.3] | 5/135 = 3.7% [0.7, 8.0] | 5.0% [2.0, 8.5] |
| test150, E11 and E12 reruns against E10 | 6 | 31/273 = 11.4% [6.7, 17.0] | 25/627 = 4.0% [1.9, 6.5] | 6.2% [4.0, 8.8] |

**Reading.**
- With identical inputs, about 1 in 9 test150 passes fails on a rerun, and about 1 in 25 failures passes.
- About 6% of scenario outcomes change, which moves a harness's success rate by up to 4 pp between runs. This rerun spread is the generation noise that the E8A variance analysis (V_gen) and the E11 noise analysis already estimate.
- It is why single-harness, single-run comparisons (such as the midterm's r01-r01 pair) are not used for conclusions.
- **Limitation.** The CLI does not report the served model version (`effective_model` is null), so a service-side change between runs one or two days apart cannot be ruled out.

## 4. Cost

**What a construction call is.**
- Each one is a single fresh `codex exec` session with the design packet as input.
- Meta and Refine use 2 stages per harness: guidance then harness, or draft then revision.
- Direct, E12, and E13 use 1 stage.
- meta-compressed is 1 compression stage applied to Meta r03.
- Manual was prepared before the experiments in an AI-assisted setup that no ledger records. Its construction calls and tokens are unknown (null), not zero.

**Amortization.** Design tokens per harness are spread over 150 uses, the size of test150.

**Generation per use** is measured on:
- E10 for Meta, Refine, meta-compressed, and Manual;
- E12 for Direct and E12;
- E13 for e13-f and e13-n.

All values are tokens.

| Group | Harnesses | Stages per harness | Construction attempts | Design input per harness | Design output per harness | Design reasoning per harness | Design input per use (÷150) | Generation input per use (uncached) | Generation output per use | Generation reasoning per use | Design share of input per use |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct (r01-r03) | 3 | 1 | 3 | 11,115 | 675 | 136 | 74 | 10,058 (2,825) | 375 | 183 | 0.73% |
| Meta (r01-r08) | 8 | 2 | 17 (1 timeout, usage unknown) | ≥ 22,726 | ≥ 1,170 | ≥ 156 | ≥ 152 | 10,044 (2,757) | 355 | 182 | 1.49% |
| Refine (r01-r08) | 8 | 2 | 16 | 22,771 | 1,445 | 321 | 152 | 10,117 (2,773) | 401 | 195 | 1.48% |
| meta-compressed: own stage | 1 | 1 | 1 | 11,694 | 482 | 215 | 78 | 9,787 (2,436) | 376 | 184 | 0.79% |
| meta-compressed: with source Meta r03 | 1 | 3 | 3 | 34,426 | 1,656 | 386 | 230 | | | | |
| E12 (d01-d08, one stage) | 8 | 1 | 8 | 11,082 | 665 | 142 | 74 | 10,042 (2,868) | 319 | 160 | 0.73% |
| E13 f (full packet) | 6 | 1 | 6 | 11,118 | 634 | 129 | 74 | 10,018 (2,617) | 375 | 190 | 0.73% |
| E13 n (packet without note 1) | 6 | 1 | 6 | 11,082 | 703 | 167 | 74 | 10,047 (2,636) | 355 | 178 | 0.73% |
| Manual | null | null | null | null | null | null | null | 9,712 (2,413) | 367 | 182 | null |

**Notes on the table.**
- The Meta rows are lower bounds because of the E3 final-stage timeout (unknown usage).
- Generation means exclude the few uses whose attempts include one with unknown usage: Meta 3 of 1,200, Refine 2 of 1,200, Manual 1 of 150, e13-n 3 of 1,350.
- Token fields are reported as the CLI records them.

**Reading.**
- Building a harness costs about one generation call per stage: about 11k input tokens per stage, most of which is the CLI's fixed prompt (item 6).
- Over 150 uses, construction adds about 74-152 input tokens per use: under 1.5% of a use's input. meta-compressed adds 230 when its source harness is counted.
- Per use, the methods differ by at most about 400 input tokens (Manual 9,712 against Refine 10,117). That difference is the harness text in the prompt.
- Cost does not separate the methods. A two-stage method (Meta, Refine) costs twice a one-stage method (Direct, E12, E13) at construction, and that is negligible after amortization.

## 5. End-to-end example

**The example is in `example.md`:**
- the requirement text and schema excerpt;
- the flagged harness sentences;
- both policies with every check;
- the three counterexamples, verbatim.

**Selection** (rule fixed in code before any text was read).
- Pool: validation100. design20 has Manual results only (E2), so the "majority of automatic harnesses fail" condition cannot apply there.
- Conditions: Manual (E8 g1) passes; at least 5 of the 8 E8 g1 automatic harnesses fail; the scenario is in subset S under the frozen E11 requirement-text rule. The smallest ID wins.
- Counts: subset S has 22 of the 100 validation scenarios, and 15 scenarios meet the Manual and majority conditions. 5 meet all three.
- **Selected: `escrow_disbursement-chain2-T4-015`.** 6 of the 8 automatic harnesses fail it (Meta r03 and r04 pass).
- **Harness:** `meta-r01`, the first automatic harness in r01 order with a confirmed overdeny. Its E8 g2 rerun also overdenies.

**What happens.**
- **The requirement.**
  - Apart from the list of people and the dual-role sentence, escrow managers appear only in "only after/only when" and "neither ... nor ... may" sentences: "neither a title officer nor an escrow manager may clear a file that has not yet been funded, while a funded file may be cleared to close"; "A senior escrow officer or escrow manager may authorize a disbursement only when ...".
  - The must-succeed sentence names only a title officer and a senior escrow officer.
- **The harness.** The frozen E11 rule flags two sentences in `meta-r01`. One also matches the E12 principle rule: "A statement that access is allowed only when a condition holds establishes a prerequisite, not an independent grant to everyone satisfying it."
- **The policy.**
  - It permits clear-to-close for title officers only.
  - It permits disbursement for senior escrow officers only.
  - It forbids escrow managers in the negative cases but never grants them anything.
- **The verifier.** Three floor checks fail, and all their counterexamples are escrow-manager requests:
  - `escrow_manager_funded_clear_to_close_floor`;
  - `senior_or_manager_authority_nonnegative_disbursement_floor`;
  - `emergency_above_tier_disbursement_floor`.

  Every ceiling (implies) check passes: confirmed overdeny, no overgrant.
- **Manual** grants both roles and passes all 11 checks.

**Why it is labelled illustrative.** The example illustrates the E11-E13 mechanism (an "only when" clause read as a prerequisite rather than a grant leads to overdeny on S-structured requirements). It is one deterministically chosen case, not evidence by itself.

## 6. Runtime dependence

**Bound to the Codex CLI subprocess** (`src/harness_lab/backend.py`, `backend_v2.py`, `configs/runtime_v2.json`; unchanged since E0):

- **Binary.**
  - `codex-cli 0.162.0-alpha.17.2`, sha256 `9b47aa34…`, from the VS Code extension; login "Logged in using ChatGPT" (subscription, not an API key).
  - Model `gpt-6.1-sol`, `model_reasoning_effort="medium"`.
  - No temperature or seed control is exposed. Sampling is therefore not reproducible, which is the source of the item 3 flips.
- **Command.**

  `codex --no-daemon exec --ignore-user-config --ignore-rules --skip-git-repo-check --ephemeral --json --color never --sandbox read-only --model gpt-6.1-sol --cd <fresh temp dir> [-c overrides] [--disable x23] --enable skip_host_skill_discovery --output-last-message <raw>/final.txt --output-schema <raw>/schema.json -`

  The prompt is sent on stdin.
- **Isolation.**
  - `--ephemeral` gives no session persistence. `--ignore-user-config` and `--ignore-rules` skip user config and rules.
  - `project_doc_max_bytes=0` loads no AGENTS.md. The working directory is a fresh empty temp dir.
  - The subprocess gets an environment allowlist (HOME, PATH, TMPDIR, LANG, LC_ALL, USER, LOGNAME, CODEX_HOME). Credentials are reused through the login store and never read.
- **Tools disabled.**
  - `--sandbox read-only`, `approval_policy="never"`, `web_search="disabled"`, `mcp_servers={}`, and skills off.
  - 23 `--disable` features: shell_tool, unified_exec, apps, plugins, remote_plugin, hooks, memories, multi_agent, multi_agent_v2, browser_use, browser_use_external, computer_use, image_generation, view_image, goals, sleep_tool, skill_search, skill_mcp_dependency_install, shell_snapshot, tool_suggest, workspace_dependencies, unbounded_connection_retries, daemon_auto_start.
  - Any tool event in the JSON stream marks the call PROTOCOL_VIOLATION. There were none in any v2 run.
- **Structured output.** `--output-schema` enforces `{"policy": string}` (POLICY_SCHEMA). The final message is read from `final.txt`.
- **Usage and limits.**
  - Tokens come from the last `turn.completed` event: input, cached input, output, and reasoning output.
  - Limits: a 180 s timeout with process-group kill; at most one fresh-session retry for a timeout or transport failure with no answer. Authentication and usage-limit errors stop the run.
- **Fixed prompt overhead** (measured).
  - A 58-character smoke prompt used **8,813 input tokens** (E7S smoke-01); with an output schema, 8,833 (smoke-02).
  - Over the 10,681 completed first attempts of E8-E13, input tokens ≈ **8,906 + 0.182 × prompt characters** (R² 0.95; about 5.5 characters per token).
  - The mean task prompt is 6,022 characters against 10,003 input tokens. So about 89% of each call's input is the CLI's own system prompt and tool scaffolding, not task content.
  - 73% of all input tokens were served from the prompt cache; 10,340 of 10,681 calls had cached tokens.
  - The harness text itself is small. On test150 in E11, the null harness used 9,561 input tokens per call; Manual (106 words) 9,710; the automatic harnesses (339-444 words) 10,013-10,145.

**Independent of the runtime:**
- **Harness JSON.** `artifacts/harnesses/*.json`, `artifacts/harnesses_v2/*.json`, `configs/manual.json`: instruction blocks, input order, and checklist.
- **Prompt assembly.**
  - `protocol.generation_input` (and `harness_v21` for the null harness) builds an allowlisted JSON document from four parts: public instructions (`configs/public_instructions.txt`), harness, requirements, and schema.
  - It is deterministic, and its byte-level SHA-256 is recorded per task.
- **Output parsing.** `runner_v2.parse_policy`: a JSON object with exactly the `policy` key, else OUTPUT_INVALID.
- **The verifier.**
  - `verifier_v2`: Cedar CLI 4.14.1 `validate` and `symcc` with cvc5 1.4.2, pinned by hash, with fixed timeouts.
  - The upstream verification plans are used as they are. The verifier is deterministic given a policy.
- **Analysis code** reads only saved scores.

**What another environment must match.**
- **The model.** The same model and reasoning effort, or the model change disclosed.
- **The fixed system prompt.**
  - The Codex CLI wraps every call in about 8.9k tokens of its own instructions and tool definitions. Their content is not part of our records.
  - With another client or a raw API call, that context differs or is absent, so absolute success rates may shift.
  - Paired comparisons within one environment remain valid. Comparisons across environments need a common run.
- **Isolation.** One fresh, tool-free, single-turn session per call, with no repository context, memory, or project instructions.
- **Structured output.** The same `{"policy": string}` constraint and the same parse rule.
- **Retry and timeout.** The same 180 s limit, the same one-retry rule, and stops on authentication or usage-limit errors. Record a timed-out attempt's tokens as unknown, not 0.
- **Sampling.** Default sampling with no seed. Report the rerun discordance (item 3) as part of the noise.
- **Fixed parts.** The prompt bytes (verifiable by the recorded SHA-256), the verifier binaries and plans, and the bootstrap settings carry over unchanged.
