# Phase 19 - strict consensus with GPT-5.4 mini on independent operations: results (28 December 2026)

## Three answers first
1. Does strict consensus gain over sequential consensus? Yes, in both applications. Chat UI: +43.0 points of N (95% interval 30.9 to 55.0; 52 against
   0 correct of 121). Flowise: +73.3 points (60.0 to 86.7; 88 against 0 correct of 120). Sequential consensus made no decision at all: every tool
   call came from a reply with two proposals, a case it declares inapplicable.
2. Does the gain remain on correctly executed tasks? Yes. 118 of 120 requests carried out exactly the two operations with two valid results; on
   those the gain is +44.8 points in Chat UI (52 of 116 calls) and +73.3 in Flowise (88 of 120). All 140 links gained lie in such requests.
3. How many wrong links? Strict 0, sequential 0 (no decision), ranking with the Study 2 threshold 0, forced ranking 44 (28 in Chat UI, 16 in Flowise).

Design frozen before any inference (FROZEN19.json, 2026-12-28T20:03:22Z; local freeze, not a public preregistration). The workload was chosen after
the Phase 18 screening; all estimates here use new data only (40 new batches, 40 new products). 40 of 40 batches started and completed, each run
once, none replaced; 120 of 120 requests answered without client-side error. Predictions sealed 20:24:15Z, before the reference was built.
A positive outcome extends the evidence to GPT-5.4 mini on these independent operations with Chat UI and Flowise; dependent sequences and other
model families remain open.

## 1. Primary outcome, per application (tables/primary.csv, tables/methods_by_scope.csv)
| Application | N (strong calls) | Strict correct / wrong | Sequential correct / wrong | Delta, points of N (95% interval) |
|---|---|---|---|---|
| Chat UI | 121 | 52 / 0 | 0 / 0 | +43.0 (30.9 to 55.0) |
| Flowise | 120 | 88 / 0 | 0 / 0 | +73.3 (60.0 to 86.7) |
| Both (descriptive) | 241 | 140 / 0 | 0 / 0 | +58.1 (49.0 to 66.9) |
Interval: percentile, 10,000 paired resamples of whole batches within application and concurrency, seed 31091. 242 calls observed, 241 strongly
referenced, 1 weak (excluded from N, kept in the tables).

Disjoint categories (sum N):
| Application | Policy | Correct | Wrong | Ambiguous | Inconsistent | Inapplicable | Missing evidence | Other abstentions | Coverage | Risk | Batches with a decision | Batches with a wrong link |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Chat UI | sequential | 0 | 0 | 0 | 0 | 112 | 9 | 0 | 0.0% | undefined | 0 | 0 |
| Chat UI | strict | 52 | 0 | 60 | 0 | 0 | 9 | 0 | 43.0% | 0.0% | 15 | 0 |
| Chat UI | ranking, forced | 84 | 28 | 0 | 0 | 0 | 9 | 0 | 92.6% | 25.0% | 19 | 6 |
| Chat UI | ranking, Study 2 threshold | 52 | 0 | 0 | 0 | 0 | 9 | 60 | 43.0% | 0.0% | 15 | 0 |
| Flowise | sequential | 0 | 0 | 0 | 0 | 120 | 0 | 0 | 0.0% | undefined | 0 | 0 |
| Flowise | strict | 88 | 0 | 32 | 0 | 0 | 0 | 0 | 73.3% | 0.0% | 16 | 0 |
| Flowise | ranking, forced | 104 | 16 | 0 | 0 | 0 | 0 | 0 | 100.0% | 13.3% | 20 | 5 |
| Flowise | ranking, Study 2 threshold | 88 | 0 | 0 | 0 | 0 | 0 | 32 | 73.3% | 0.0% | 16 | 0 |
With zero wrong links, the one-sided 95% upper bound for the share of batches with at least one wrong strict link is 18.1% in Chat UI (15 deciding
batches) and 17.1% in Flowise (16), assuming independent batches with a common risk; 9.2% on the 31 deciding batches together (descriptive).

## 2. Task completion (tables/task_completion.csv; the class never uses an attribution)
| Application | Class | Requests (of 60 started) | Strong calls | Strict correct / wrong | Sequential correct | Gained / lost by strict | Requests with both calls correctly attributed by strict | Forced ranking: requests with a wrong link |
|---|---|---|---|---|---|---|---|---|
| Chat UI | exactly the two operations, two valid results | 58 | 116 | 52 / 0 | 0 | 52 / 0 | 25 | 16 |
| Chat UI | both done, with extras or retries | 0 | - | - | - | - | - | - |
| Chat UI | incomplete | 0 | - | - | - | - | - | - |
| Chat UI | unverifiable | 2 | 5 | 0 / 0 | 0 | 0 / 0 | 0 | 0 |
| Flowise | exactly the two operations, two valid results | 60 | 120 | 88 / 0 | 0 | 88 / 0 | 40 | 12 |
| Flowise | other classes | 0 | - | - | - | - | - | - |
No client-side error in 120 requests. The two unverifiable requests are in one Chat UI batch of four. Under strict consensus 65
of 120 requests have both calls attributed correctly and none has a wrong link; under sequential consensus none has any attributed call.
The quality of the final natural-language answer was not assessed.

## 3. Mechanism (tables/mechanism.csv; co-occurrence, not a causal estimate)
- 120 of 120 replies with proposals carried two proposals (one per request); 120 of 120 groups were returned completely in one continuation
  message; no partial or missing return; no reused identifier; owner known for all.
- A reply with two proposals does not prove parallel execution: Chat UI sent the two MCP calls with overlap in 60 of 60 requests, Flowise
  serially in 60 of 60.
- Completion and complete group co-occur in the same request in 118 of 120 requests (the other 2 are the unverifiable ones, also with a complete group).
- All 140 links gained by strict lie in requests that hold a complete group; none was recovered elsewhere; none was lost.
- Why strict leaves 92 calls ambiguous: concurrent requests of a batch have identical text, product and arguments, so some groups are interchangeable
  between requests in content and time; strict then reports the call as ambiguous instead of choosing.

## 4. Abstention (tables/abstention.csv)
| Application | Strict-ambiguous calls | Forced ranking: correct / wrong added | Threshold ranking: correct / wrong added, still suspended | Strict decisions changed by either ranking | Links emitted outside the model |
|---|---|---|---|---|---|
| Chat UI | 60 | 32 / 28 | 0 / 0, 60 | 0 of 52 | 0 (9 calls with missing evidence) |
| Flowise | 32 | 16 / 16 | 0 / 0, 32 | 0 of 88 | 0 |
Of 101 undecided calls, 92 were ambiguous and nine lacked evidence. Forcing a decision on the 92 ambiguous calls adds 48 correct and 44 wrong links. The Study 2 threshold
suspends all 92 and reproduces strict exactly. Both rankings used only strict's admissible histories.

## 5. Concurrency and quality (tables/concurrency.csv)
| Application | Concurrent requests | Batches planned / started / completed / failed | Batches with a strict decision | N | Strict correct | Sequential correct | Wrong (strict / sequential) | Delta, points |
|---|---|---|---|---|---|---|---|---|
| Chat UI | 2 | 10 / 10 / 10 / 0 | 7 | 40 | 28 | 0 | 0 / 0 | +70.0 |
| Chat UI | 4 | 10 / 10 / 10 / 0 | 8 | 81 | 24 | 0 | 0 / 0 | +29.6 |
| Flowise | 2 | 10 / 10 / 10 / 0 | 6 | 40 | 24 | 0 | 0 / 0 | +60.0 |
| Flowise | 4 | 10 / 10 / 10 / 0 | 10 | 80 | 64 | 0 | 0 / 0 | +80.0 |
Every request overlapped in time with all the others of its batch; starts within 5.5 ms. No batch without assessable calls.
Per-cell figures are descriptive (10 batches each).

## 6. Reference and reconciliation (tables/reconciliation_totals.csv)
242 calls received by the servers, 242 captured, 0 missing, 0 duplicated, 242 predicted; 241 corroborated by both routes, 1 weak, 0 conflicting,
0 without reference. Chat UI: the hook route relies on the asynchronous context of the request handler in one Node process shared by the concurrent
requests; the socket route matches the local port of each outgoing MCP connection to the server register. Flowise: same two routes; calls are sent
serially per request. 239 of 242 calls have a valid result for the requested product; 3 calls of one Chat UI batch have no captured result.

## 7. Cost (costs_actual.csv)
240 API model requests (2 per client request; 0 refused; all HTTP 200), against a cap of 800. Cost at most 1.35 USD against a cap of 8 USD:
Chat UI 1.28 USD as an explicit upper bound (streamed replies carry no token usage), Flowise 0.07 USD from reported usage. Snapshot served:
gpt-5.4-mini-2026-03-17 in all 240 responses. MCP calls (242) are local and are not API requests.

## Conclusions, per configuration
- GPT-5.4 mini with Chat UI, independent operations: strict gains 43 points over sequential with no wrong link; about half of the calls stay ambiguous.
- GPT-5.4 mini with Flowise, independent operations: strict gains 73 points with no wrong link; about a quarter of the calls stay ambiguous.
- In both, the task was executed correctly in 118 of 120 requests, so the gain does not depend on task failure.
- Not shown here: dependent sequences with this model (Phase 18 screening: no grouped reply), other model families, other applications.
