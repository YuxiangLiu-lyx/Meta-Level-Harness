# Experiment log

## Summary

| Study | IDs | Type | Main result |
| --- | --- | --- | --- |
| First round, 20 validation scenarios | E0–E5, P1 | Exploratory; P1 post hoc | Successes out of 20: Manual 12, Direct 10, Meta 9, Refine 11. Meta − Refine −10 pp, post hoc bootstrap [−30, +10]. |
| v2 infrastructure and controls | E6, E6S, E7S, M0, M1 | Checks, no experimental claim | Verifier controls 18/18, identical to E1. Runtime unchanged. Raw store move verified. |
| Construction repeats and validation100 | E7, E8, E9, E9V, E8A | Preregistered | 30/30 construction stages valid. sigma_h 4.41 pp, so test option A (18 units × 150 scenarios). |
| Held-out test | E10, E10A, E10P | Preregistered primary; E10P post hoc | Meta − Refine +2.33 pp [−1.00, +6.00]. Manual 36.7%, above every automatic harness. Manual − automatic mean +8.33 pp [+2.54, +14.29] (post hoc). |
| Over-denial mechanism | E11, E11A, E11P | Exploratory; predictions preregistered | Removing the conservative sentences: overdeny −10.00 pp [−14.83, −5.33], success +6.00 pp [+2.33, +10.00]. M1–M4 supported on subset S (37 of 150). |
| Design-packet note 1 | E12, E12A | Exploratory; predictions preregistered | The principle is stated in 3 of 8 harnesses built without note 1, against 8 of 8 Refine drafts (supported). |
| Confirmation on the 225 unopened held-out scenarios | E13, E13A | Confirmatory, preregistered | C1–C4 supported on 224 scenarios (deviation E13-D1). Success n − f +8.11 pp [+3.87, +12.87]. C5 inconclusive. |
| Held-out content before pushing | M2, M3 | Maintenance | Held-out fragments removed from unpushed history. History scan: only 4 known pushed paths. |
| Midterm review responses | P2 | Post hoc; not committed | Overlap, common failures, rerun flips, cost, an example, and runtime dependence. |
| Repository cleanup | M4 | Maintenance | Dead imports removed, archival scripts moved, docstrings and documents shortened. Every analysis output is unchanged. |
| Direct with 8 harnesses (supplement) | E14, E14R, E14RA | Exploratory; post hoc; predictions frozen before any call | E14 aborted after a 429 (5 entries discarded unanalyzed). E14R: Direct mean 30.75% vs same-batch Manual 37.33%; P1 Direct − Manual −6.58 pp [−12.33, −1.25] supported. The gap is on subset S (−21.96 pp) rather than R (−1.55 pp). Post hoc, cross-batch: drafts − their Refine revisions +3.58 pp [+0.25, +7.50]. |

## All entries

| ID | Question | Status | Key results | Evidence directory | Next action |
| --- | --- | --- | --- | --- | --- |
| E0-20261110-preflight | Can the existing subscription support isolated tasks? | ANALYZED | 3/3 diagnostics; 0 tool events; grouped 20+20 data | artifacts/experiments/E0-20261110-preflight | E1 |
| E1-20261110-sanity | Does the verifier detect known faults? | ANALYZED | 5/5 references pass; 10/10 semantic mutants detected; 3/3 grammar/schema controls | artifacts/experiments/E1-20261110-sanity | E2 |
| E2-20261110-manual | What is Manual development performance? | ANALYZED | 20/20 outputs; 10/20 pass; 20/20 syntax/schema | artifacts/experiments/E2-20261110-manual | Freeze common packet |
| E3-20261110-construction | Can all design stages complete? | ANALYZED_PARTIAL | 5/5 attempted; 4 valid; Meta final stage timeout; no final response | artifacts/experiments/E3-20261110-construction | Disclosed infrastructure amendment |
| E3R-20261110-recovery | Does one same-input retry recover Meta? | ANALYZED | 1/1 recovered; 5 logical stages and 6 attempts total; 3 final harnesses | artifacts/experiments/E3R-20261110-recovery | Freeze E4 under v1.1 |
| E4-20261110-validation | Does Meta outperform Refine on paired validation? | ANALYZED | 80/80 final outputs; Manual 12, Direct 10, Meta 9, Refine 11 passes /20 | artifacts/experiments/E4-20261110-validation | Preserve paired evidence |
| E5-20261110-evidence | What conclusions do saved results support? | ANALYZED a2 | 110/120 attempts; 100 final policies; 20 resolved pairs; Meta-Refine -10 pp | artifacts/experiments/E5-20261110-evidence | New preregistered repeated-design round |
| M0-20261126-raw-store-migration | Did the manual raw-store move preserve all attested bytes? | ANALYZED (maintenance, 0 model calls) | 2931 recorded hash claims: 2870 match, 61 known P1 gaps, 0 missing, 0 other mismatch; exporter reproduces P1 bundle byte-identically | artifacts/maintenance/M0-20261126-raw-store-migration | Protocol v2 Phase 0 |
| E6-20261126-v2-infra | Is protocol v2 infrastructure ready and preregistered before any model call? | ANALYZED (Phase 0, 0 model calls; G0 approved 2026-11-26) | 77/77 tests; validation80 and test-ID samples preregistered; E3 prompts reproduced byte for byte; freeze 78 files | artifacts/experiments/E6-20261126-v2-infra | Gate G0 |
| E6S-20261126-v2-sanity | Does the v2 verifier reproduce the E1 controls? | ANALYZED (0 model calls) | 18/18 expectations; 18/18 statuses and check statuses identical to E1; 0 unresolved | artifacts/experiments/E6S-20261126-v2-sanity | Use v2 verifier in Phase 1 |
| E7S-20261126-v2-smoke | Does the unchanged runtime still work under v2? | ANALYZED | 3/3 expected answers; 0 tool events; precheck unchanged | artifacts/experiments/E7S-20261126-v2-smoke | E7 |
| E7-20261126-construction | Can the exact E3 procedure produce independent repeats? | ANALYZED | 30/30 stages VALID on a1; 0 invalid/retries/timeouts/tool events; 16 harnesses | artifacts/experiments/E7-20261126-construction | E8 |
| E8-20261126-validation100 | Per-harness validation100 success, harness variance, generation noise | ANALYZED | 1,140/1,140 completed; 0 retries/timeouts/tool events/unresolved; integrity passed. G1: the user chose not to calibrate against the usage meter and to continue as planned (no fallback). Manual 45; Meta r01-r04 28/32/34/37; Refine r01-r04 37/34/26/27; g2 Meta r01 30, Refine r01 35 (/100); Direct r02/r03 10/10 (/20) | artifacts/experiments/E8-20261126-validation100 | E9 |
| E9-20261126-compression | Can the approved instruction halve the best Meta (r01-r03) harness? | ANALYZED | Source Meta r03 (34/100), 353 words; 1/1 VALID on a1; 155 words (ratio 0.439); 0 DESIGN_INVALID | artifacts/experiments/E9-20261126-compression | E9V |
| E9V-20261126-compression-validation100 | How much validation100 success does the compressed harness retain? | ANALYZED | 100/100 completed; 0 retries/timeouts/tool events/unresolved; 29/100 (−5 pp vs. source) | artifacts/experiments/E9V-20261126-compression-validation100 | Validation analysis |
| E8A-20261126-validation-analysis | What do the preregistered variance components and decision rule give? (0 calls) | ANALYZED | S2_Meta 14.25, S2_Refine 28.67, V_gen 2.00 pp²; sigma_h 4.41 pp [1.95, 7.42] → Option A (18 units × 150 IDs = 2,700); test configuration proposed, not frozen | artifacts/experiments/E8A-20261126-validation-analysis | Gate G2 |
| M1-20261126-exporter-scope | Why did the P1 exporter test fail after E7S, and what is the smallest fix? | ANALYZED (maintenance, 0 calls) | P1 exporter indexes only P1-ledger attempts; 87/87 tests; P1 package byte-identical; earlier v2 freezes verified against snapshots | artifacts/maintenance/M1-20261126-exporter-scope | E10 freezes |
| E10-20261126-test | Does Meta outperform Refine on held-out test scenarios (Option A)? | EXECUTED, ANALYZED | 2,700/2,700 completed (2,706 attempts; 6 timeouts recovered; 0 tool events; 0 unresolved); integrity passed; Meta − Refine +2.33 pp, 95% [−1.00, +6.00]; Meta 29.5%, Refine 27.2%, Manual 36.7%, compressed 26.7% | artifacts/experiments/E10-20261126-test | Gate G3 |
| E10A-20261127-test-analysis | What does the preregistered test analysis give? (0 calls) | ANALYZED | Primary interval contains zero; compression retention on test −6.67 pp; family exposure +6.25 / +1.74 / +0.69 pp (design20 / validation100 / unseen); tokens by method; post-hoc test spread sqrt(mean S2) 2.6 pp; exploratory content analysis n = 16 | artifacts/experiments/E10A-20261127-test-analysis | Gate G3 |
| E10P-20261127-test-posthoc | Post-hoc test analyses requested at G3 (0 calls; not preregistered) | ANALYZED (post hoc) | Manual − automatic mean +8.33 pp [+2.54, +14.29]; 17/64 single pairs opposite in sign (r01-r01 −1.33 pp); validation-test Spearman +0.74 (8 automatic); approx. test sigma_h 2.34 pp; qualitative cases: grant narrowed to the success-guarantee role (17/17 automatic policies) | artifacts/experiments/E10P-20261127-test-posthoc | None (G3 reported) |
| E11-20261127-mechanism | Do self-added conservative harness constraints cause overdeny? (EXPLORATORY; post hoc hypotheses; NH / RM / TP) | EXECUTED, ANALYZED | 1,800/1,800 completed (0 retries/timeouts/tool events/unresolved); integrity passed under freeze-g4a; P1 inconclusive (NH − auto success +3.67 [−2.96, +10.38], overdeny −9.58 [−16.46, −2.75]); P2 pooled supported (overdeny −10.00 [−14.83, −5.33], success +6.00 [+2.33, +10.00]; per harness 2 supported, 2 inconclusive); P3a supported (overdeny +13.33, success −6.67); P3b supported (overdeny +13.33, success −8.67); subset S = 37/150: M1-M4 all supported (absolute S − R effects 16.3-30.6 pp) | artifacts/experiments/E11-20261127-mechanism | G5 decided |
| E11A-20261127-mechanism-analysis | What do the preregistered E11 analyses give? (0 calls) | ANALYZED | main: paired bootstrap seed 20261127; subset: stratified bootstrap seed 2026112713; noise mean abs 1.87/2.27/2.13 pp (success/overdeny/overgrant); on S Manual/NH/TP-neutral 17-19/37 vs automatic 5-10/37; on R automatic mean 31.0% vs Manual 31.9-33.6% | artifacts/experiments/E11A-20261127-mechanism-analysis | G5 decided |
| M2-20261128-heldout-sanitization | Remove held-out fragments from E11 zero-call results; scan all history (G5 item 2; 0 calls) | ANALYZED (maintenance) | Git bundle backup; original moved to raw store, sanitized version in git; 65ed51b rewritten to 229264f (original blob unreachable); E11 freezes verify vs snapshots; scan r3: post-extraction findings only in unpushed commits (E10 score files and manifest_test_v2 name checks; E10P report quotes requirement clauses; g4_report paraphrase wording; 1 template-overlap fixture) | artifacts/maintenance/M2-20261128-heldout-sanitization | Done at G6 (M3) |
| M3-20261128-prepush-sanitization | Remove the remaining held-out content from unpushed history before any push (G6 item 5; 0 calls) | ANALYZED (maintenance) | Git bundle backup (448e9d0f); E10 scores (2,700) and manifest_test_v2 kept out of git with verified raw copies; E10P report, g4_report 6(b), subset test fixture sanitized (originals in raw store); 5 unpushed commits rewritten (79a50d3..6ed13f1 -> 9620e35..75274ef), 2,704 removed blobs unreachable; all 15 v2 freezes match snapshots, 4 gain working-tree drift; history scan: 4 paths (pushed pre-extraction P1 overlap only) | artifacts/maintenance/M3-20261128-prepush-sanitization | E12 amendment and run |
| E11P-20261128-mechanism-posthoc | Post hoc E11 analyses requested at G5 (0 calls; not preregistered) | ANALYZED (post hoc) | (a) without 3 seen cases M1-M4 stay supported (S − R 15.7-24.6 pp); (b) extended partition 55/95: same concentration, R_ext automatic 34.0% vs Manual 31.6-33.7%; (c) conservative noise-inclusive intervals change only P3a to inconclusive; run-level overdeny shift +2.00 [−0.40, +4.40] pp; E11 noise sentence corrected | artifacts/experiments/E11P-20261128-mechanism-posthoc | G6 |
| E12-20261128-hnote1 | Does removing design-packet note 1 reduce the "only when is not a grant" principle in built harnesses? (EXPLORATORY; post hoc H-note1) | EXECUTED, ANALYZED | 4a (0 calls, rule frozen first): principle in Refine drafts 8/8, Meta harnesses 7/8, Direct 3/3; G6 amendment frozen before any call (decision table, semicolon variant, same-batch Direct r01-r03 + Manual, cap 8,000); construction 8/8 VALID on a1 under freeze-g6; principle in 3/8 E12 harnesses vs 8/8 drafts: supported (−0.625, Newcombe [−0.863, −0.170]; variant also 3/8); evaluation 1,800/1,800 under freeze-eval (0 retries/timeouts/tool events); integrity: only the construction ledger-row count, reconciled (1,808 = 1,800 + 8); E12 − same-batch Direct success +10.0 [+6.3, +13.9], overdeny −14.7 [−19.4, −10.2] (S: +23.5 / −31.3); E12 − same-batch Manual success +3.3 [−1.8, +8.6]; ledger 7,588/8,000 | artifacts/experiments/E12-20261128-hnote1 | Done (G7: committed cf42928, pushed) |
| E12A-20261128-hnote1-analysis | What do the preregistered E12 analyses give? (0 calls) | ANALYZED | primary: G6 table verdict supported (3/8 vs 8/8; Fisher p = 0.0128); secondary: stratified scenario bootstrap seed 2026112813; E12 overall success 34.7-40.0% per harness, above all 19 unmodified full-packet automatic harnesses (24.7-33.3%); with principle (3) − without (5) on S: success −10.3 [−18.9, −3.1], overdeny +8.3 [+0.2, +17.3] | artifacts/experiments/E12A-20261128-hnote1-analysis | Done (G7) |
| E13-20261128-confirm | Confirmatory: on the 225 never-opened held-out scenarios, do harnesses built without design-packet note 1 beat full-packet harnesses (success up, overdeny down, concentrated on the E11 subset), and does the E11 conservative block raise Manual's overdeny? | ANALYZED (CONFIRMATORY; 3,165 attempts; deviation E13-D1) | Preregistration pushed as a65b614 before the first call; construction 12/12 VALID a1; evaluation 3,150/3,150 (3 timeout retries, 0 tool events); ledger 10,753/11,000; integrity stop: 14 unresolved, all policy_underwriting-chain2-T3-011 (upstream plan check with empty action/resource) -> E13-D1, excluded before any C1-C4 result (224 scenarios, S 52, R 172); analysis freeze 097388cd (231 tests OK, 1 skip); C1 success n - f +8.11 [+3.87, +12.87] supported; C2 overdeny -15.92 [-22.62, -9.60] supported; C3 S - R +11.14 [+2.02, +21.87] supported (S +16.67, R +5.52); C4 overdeny +20.09 [+13.84, +26.34], success -11.61 [-16.52, -6.70] supported; C5 n 5/6 vs f 6/6 inconclusive; S225 sensitivity same side throughout (C3 +10.83 [+1.80, +21.26]); pooled E12+E13 principle n 8/14, f 14/14; plan-executability scan rule added for E14 on | artifacts/experiments/E13-20261128-confirm; artifacts/experiments/E13A-20261128-confirm-analysis | G9 decided (2026-11-30): committed and pushed; experiment phase ended, no further model calls |
| P2-reviewer-responses | Zero-call analyses for the midterm review (requested 2026-11-30 after G9; POST HOC) | ANALYZED (0 calls; not committed, awaiting review) | validation20 E4 Manual vs Refine r01: 9 shared passes, 3/2 unique (kappa 0.49); test150 Manual vs 16 automatic: agreement 80.0-87.3%, kappa 0.54-0.72, Manual pass with >=9/16 automatic fail 18; every unit fails 49/100 validation100 and 81/150 test150 scenarios (mostly semantic); identical-input reruns: test150 pass->fail 11.4% [6.7, 17.0], fail->pass 4.0% [1.9, 6.5], discordant 6.2% [4.0, 8.8]; construction <=1.5% of input per use at 150 uses, CLI fixed prompt ~8.9k tokens/call; example escrow_disbursement-chain2-T4-015 (meta-r01 overdeny); runtime dependence documented | artifacts/posthoc/P2-reviewer-responses | User review |
| E8 supplementary S1/S2 | Drift against E4; validation20 vs. validation80; harness content vs. error types (exploratory) | ANALYZED (0 calls; not preregistered) | Identical inputs 20/20; E4 to E8 changes within regeneration noise; validation20 easier by +12.5 to +35 pp; no harness mentions datetime/decimal/duration/IP | artifacts/experiments/E8-20261126-validation100/supplementary | None |
| M4-cleanup | Remove unused code and shorten human-facing documents without changing any result (0 calls) | ANALYZED (maintenance; not committed) | 9 unused imports removed; 7 one-shot archival scripts moved to scripts/archive/; docstrings and comments trimmed (code unchanged by AST check); README, STATE, AGENTS, CLAUDE rewritten; all offline analysis outputs and the test suite identical before and after | artifacts/maintenance/M4-cleanup | Author review |
| E14-20261203-direct8 | Supplement (POST HOC, requested 2026-12-03): Direct at 8 harnesses (the unchanged Refine r01-r08 drafts) vs the same-batch Manual on test150 | ABORTED (EXECUTED in part; not analyzed) | Draft identity check PASS; freeze 47173e0f... (199 files); run stopped 2026-12-04 03:06 UTC on a 429 Too Many Requests after 6 attempts (5 scored, discarded unanalyzed by user decision) | artifacts/experiments/E14-20261203-direct8 | E14R |
| E14R-20261203-direct8 | E14 rerun from the start: same plan entries (plan_sha256 264fd926...), predictions, and analysis code; 429 retry amendment (up to 4 retries after 10-40 min waits) | ANALYZED (EXPLORATORY; post hoc; 1,365 attempts) | Freeze 92ce9c30... (201 files; 287 tests OK); cap 12,200 -> 12,400 (disclosed); smoke E14RS-20261203-smoke COMPLETED; run 2026-12-04 03:34-10:58 UTC; 1,350/1,350 scored; 12 429 attempts, each cleared by its first 10-min retry (a1-rl1), 0 second retries; 3 timeouts with infra retries (1 from host sleep); 0 tool events; 0 unresolved; ledger 12,125/12,400; integrity PASS; Direct mean success 30.75% (r01 25.33 ... r05 36.00), overdeny 43.83%; Manual 37.33%, overdeny 34.67%; P1 Direct - Manual success -6.58 [-12.33, -1.25] supported; overdeny +9.17 [+1.92, +16.92]; P2 (cross-batch, description only): Meta - Manual E10 -7.17, Refine - Manual E10 -9.50, E12 Direct r01-r03 - Manual -6.67, every difference interval contains 0; S/R: Direct - Manual success S -21.96 [-37.84, -7.43], R -1.55 [-6.53, +3.32], S - R -20.41 [-36.68, -5.06]; Manual E14R - E10 success +0.67 [-2.67, +4.00] | artifacts/experiments/E14R-20261203-direct8; artifacts/experiments/E14RA-20261204-direct8-analysis | G11 decided (2026-12-04): archived to the raw store; draft-vs-revision supplement; local commit, not pushed |
| E14RA-supplement draft vs revision | POST HOC, CROSS-BATCH (requested at G11): each Direct draft (E14R) against the Refine revision built from it (E10), 0 calls | ANALYZED (descriptive; no verdict) | Paired two-level bootstrap, 100,000 replicates, seed 2026120401; pooled draft - revision success +3.58 [+0.25, +7.50] (S +7.09 [-0.68, +17.91], R +2.43 [-0.77, +5.86]); overdeny -3.33 [-8.83, +1.75] (S -9.46, R -1.33); Manual-anchored success +2.92 [-2.00, +8.17], overdeny -7.33 [-14.67, -0.25]; per pair success -3.33 (r01) to +10.00 (r05); r05, r06, r08 ahead on S by +32.43, +16.22, +13.51 | artifacts/experiments/E14RA-20261204-direct8-analysis/supplementary_draft_vs_revision | None |

The v1.1 retry amendment was made before any validation output was observed. Original failed attempts and unknown usage are retained. No final test evaluation is performed. Reports distinguish completion, output errors, protocol violations, and unresolved infrastructure/evaluation outcomes.

## Final incidents and analysis corrections

- E3 Meta final-harness attempt: no final response; timeout; one same-input recovery under the disclosed v1.1 amendment. Initial failed E3 report remains separate.
- E4 Refine validation position 18: no final response; one same-input recovery under the same rule. Observed wall elapsed 1165.7377 seconds exceeded the configured 180 seconds; cause unknown. Record real elapsed time and unknown token cost.
- Analysis a1 incorrectly described an empty list of semantic checks after schema failure as passing in case-summary prose. a2 corrects the wording; policy outputs, scores, and paired counts never changed. a1 files are preserved under artifacts/analysis_revisions/a1. The correction required zero additional model calls.
- Final evidence audit: all 110 session IDs distinct; 0 observed tool events; 0 unresolved final evaluations; 375 held-out scenarios not opened or evaluated. Eleven focused tests pass. Frozen snapshots preserve their original file hashes.

## User confirmation received after E0-E5 delivery

The user's asynchronous reply explicitly permits a uniform maximum of one retry for infrastructure failures with no final response, while retaining the original failure and clearly disclosing the protocol amendment. This matches the v1.1 rule already applied to the two missing-response timeouts. Completed answers remain ineligible for retry.

The reply arrived after delivery of the completed E0-E5 results. At amendment time, the optional preference question was unanswered; the amendment was an investigator decision under the original task's bounded-network-retry authorization. This later confirmation does not retroactively make the amendment preregistered or imply that explicit confirmation preceded execution. The original E3 report remains unchanged as a historical record. Recording this reply adds no model calls and changes no runtime configuration, frozen evidence, outputs, scores, or results; total attempts remain 110/120.

## P1-20261111-midreport: post-hoc offline analysis

IMPLEMENTED, TESTED, EXECUTED, ANALYZED. Output: artifacts/posthoc/P1-20261111-midreport. No new experiment was run; calls remain 110/120. All E0-E5 outputs, scores, freezes, and a1/a2 artifacts are retained. Main results 12/20, 10/20, 9/20, 11/20 and pairing 8/1/3/8 are unchanged. All four discordant cases were re-read from raw output/validator/solver evidence. Three Refine-only cases are Meta schema/type failures; the Meta-only case is a Refine semantic failure with floor and ceiling counterexamples.

Post-hoc paired percentile bootstrap: 20 scenario pairs, 100000 replicates, seed 20261111, -10 pp estimate, 95% interval [-30,+10] pp, conditional on these harnesses/outputs. No equivalence claim or type-failure exclusion.

Portable export uses an explicit allowlist, relative index, unchanged raw bytes, and original checksums where available. Relocation tests deny host-user paths, network, and child processes; metrics remain identical after raw evidence is removed from a temporary copy. Nineteen tests pass. Bibliographic metadata was verified separately using primary web sources; analysis itself uses saved local data only.

Expanded audit discovered 61 unavailable original check-log hashes across nine outputs in seven shared verifier directories. The original verifier's log path omitted task identity, allowing later identical-policy evaluations to overwrite earlier logs. All currently available decisions match saved scores; the full historical audit is nevertheless INCOMPLETE. The old auditor checked model logs only and did not detect this. No old report or score was changed. Validator-gate hashes are first captured at export, not retroactively called execution-time hashes. All four discordant cases retain their recorded check-log bytes.

Manual provenance is corrected in current writing material to a fixed baseline prepared in an AI-assisted setup; independent human-only authorship is not established. P1 includes limitations, method/data/performance/pair tables, four case audits, two body-case notes, an evidence index, an anonymous ACL-style outline, and verified BibTeX. Next action: write the mid report with these disclosures; no new model experiments are authorized by this analysis task.

## M0-20261126-raw-store-migration: raw-store location move

IMPLEMENTED, TESTED, EXECUTED, ANALYZED on 2026-11-26. This was a maintenance check, not an experiment: 0 model calls (still 110/120), 0 solver runs, 0 held-out reads.

The user manually moved the external raw store. The old path is /Users/liuyuxiang/Documents/USA/599/harness_experiment_raw and the new path is /Users/liuyuxiang/developer/harness_experiment_raw. The old location no longer exists. The move date is inferred, not recorded: the filesystem change time is 2026-11-13 03:51 EST.

Historical records and configs/runtime.json keep their original absolute paths unchanged. The new configs/runtime_v2.json changes only protocol and raw_root. src/harness_lab/raw_store.py maps recorded paths at read time.

Verification results:

- 2931 recorded hash claims were checked, collected from results, scores, the data manifest, the verifier config, the E0 prompt audit, and the P1 bundle manifest. 2870 match and 61 are exactly the P1-listed historical gaps. None are missing and there are no other mismatches.
- The verifier version recomputed from the moved binaries equals all 118 recorded scores.
- The CLI binary hash equals the E0 record.
- 591 of 593 recorded former-root paths exist under the new root. The 2 absent paths are timeout final.txt outputs that were never written.
- The repository-side manifests all match: 575/575, 1563/1563, and 1529/1529.

Reader checks:

- audit_evidence.py and review_offline.py are unchanged, and their outputs are identical to P1.
- export_review_bundle.py was changed only in how it reads paths. It previously exited 0 with 1204 files missing. It now reproduces the P1 bundle byte for byte.
- Tests: 24/24 pass.

Limitations: files without recorded hashes are only baselined (192 files, listed in inventory.jsonl), and binary integrity is shown indirectly through the verifier-version digest.

Next action: v2 reads external paths through raw_store.py or a v2 manifest, and v2 uses a new verifier config and version.

## E6-20261126-v2-infra: protocol v2 Phase 0 (infrastructure and preregistration)

IMPLEMENTED, TESTED, and ANALYZED on 2026-11-26. Only zero-call preparation steps were EXECUTED: there were 0 subject-model calls, the v2 ledger is not yet created, and the v1 ledger remains 110/120.

The development agent changed from Codex to Claude Code. The subject runtime is unchanged: the same binary hash and version, "Logged in using ChatGPT", and identical model, effort, flags, and timeout. Python 3.13.7 is pinned.

What was added:

- New v2 modules. The v1 modules are byte-unchanged.
- A v2 verifier with per-attempt immutable logs and bytecode-free plan loading. The E6S controls give 18/18.
- A monotonic timeout clock with process-group kill.
- Construction repeats that reproduce all E3 prompts byte for byte, with the DESIGN_INVALID rule.
- validation80, re-derived by extending the original grouping (IDs sha256 29eebe60...).
- Test-ID samples: Option A 150 (7546291...), the fallback 120, and Option B 375. No held-out content was opened.
- A scenario-major resumable runner with stop rules and a G1 pause.
- The variance analysis and decision rule, and a two-level bootstrap.
- The protocol v2 section, an AGENTS cap of 4,500, and a freeze (78 files).

The compression instruction is a DRAFT pending G0.

Limitations:

- 264 of 375 held-out IDs share a family with validation100, because the published split separates signatures, not families.
- Under Option B the compression source may not be tested.

Next: gate G0.

G0 (2026-11-26): the user approved Phase 0 with these decisions:

- the compression instruction is frozen verbatim;
- the compression source is restricted to Meta r01-r03, with retention reported on validation100 and on the test set;
- a family-exposure secondary analysis is added;
- three preregistration choices are confirmed.

The amended freeze is E6/freeze-g0.json (freeze_sha256 77ffaaaa…); the pre-G0 freeze is retained. Phase 1 starts with the smoke calls, then E7, then E8 up to G1.
