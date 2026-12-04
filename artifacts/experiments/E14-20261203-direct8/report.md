# E14-20261203-direct8: aborted after a 429 rate limit

**Status.** IMPLEMENTED, TESTED, EXECUTED in part, ABORTED. Not analyzed. The plan and predictions run again from the start as [E14R-20261203-direct8](../E14R-20261203-direct8/report.md).

## What E14 was

E14 is an exploratory supplement requested on 2026-12-03 ([preregistration](preregistration.md)). It evaluates the eight Refine r01-r08 drafts as Direct r01-r08, with Manual, on test150: 9 units × 150 scenarios = 1,350 generations. The user approved it at G10 (`g10_decision.json`). Before the run, P2, M4, and the E14 preparation were committed locally (`fbba07f`, not pushed). The freeze `freeze.json` (`47173e0f…`) matched the committed tree.

## What happened

- The run started on 2026-12-04 at 03:05:57 UTC.
- It stopped at 03:06:52 UTC, on its 6th attempt (`e14-draft-r06`, entry 5). The Codex CLI reported "exceeded retry limit, last status: 429 Too Many Requests". The attempt has status USAGE_LIMIT, no final response, and no tool event.
- The runner stopped by rule. 5 entries were scored; 6 attempts were made. The v2 ledger went from 10,753 to 10,759.
- The frozen runner treats a saved USAGE_LIMIT attempt as final, so a restart would have stopped on the same entry without a call.

## Decision (user, 2026-12-03)

- The user confirmed that usage was sufficient and treated the 429 as a short-term rate limit.
- E14 is aborted. Its folder is kept unchanged (`aborted.json` lists its files).
- Its 5 completed entries are discarded as a whole, by rule. The decision does not depend on their results, and they are not analyzed.
- E14R reruns the same frozen plan, scenario order, predictions, and analysis code from the start, under a disclosed protocol amendment for 429 rate limits.

## Disclosure

While diagnosing the stop, the research engineer saw the score statuses of entries 3 and 4 in the last lines of the runner log and the progress file. No other result was viewed, and none is used.

## Counts

| Item | Value |
| --- | ---: |
| Planned generations | 1,350 |
| Attempts | 6 |
| Scored entries (discarded) | 5 |
| Attempts stopped by a 429 | 1 |
| Tool events | 0 |

## Next action

E14R-20261203-direct8.
