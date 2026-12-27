# Phase 15.1 results - sensitivity of the tracing comparison to machine separation (offline, post hoc)

One factor changed: the pool key (application x arm x machine, six pools, instead of application x arm, three pools).
Same frozen events, adapters, projection and thresholds as Phase 15. Frozen 2026-12-27T13:40:44Z, predictions sealed
13:41:00Z before scoring. No run, nothing started. Phase 15 is kept as the original comparison; both are retrospective.
Checks: 60 batches, 180 requests, 476 calls (472 with a parseable result, all on 9700); every event in one pool; event
file hash unchanged; Phase 15 controls reproduced (34/77/358/20, 0/0/469/0, 65/112/292/18, 19/20/430/5; 38 native
cross-batch links on 32 distinct calls, all of them across two machines; one more CrossTrace link on an unscored call).
New predictions: no link across machines, no link across batches, no technical failure, no conflict.
Inside one machine no two batches overlap in time (0 overlapping pairs in every pool; 12, 11 and 13 in the merged pools).

## Answer
Separating the machines removes the cross-instance links and lowers the adapters' wrong links, but the reading of the
comparison does not change: each adaptation still decides fewer calls than its ceiling of 38.4% and is wrong for more than
half of the links it makes. Most of the old cross-machine errors become abstentions, not correct links.

## Table 1 - 469 corroborated calls, both poolings
| Policy | Pooling | Correct | Wrong | No assignment | Threshold abstention | Missing | C/N | W/N | Coverage | Risk (denominator) |
|---|---|---|---|---|---|---|---|---|---|---|
| TraceWeaver, native | application | 34 | 77 | 354 | 0 | 4 | 7.2% | 16.4% | 23.7% | 69.4% (111) |
| TraceWeaver, native | application x machine | 44 | 62 | 359 | 0 | 4 | 9.4% | 13.2% | 22.6% | 58.5% (106) |
| TraceWeaver, threshold | application | 0 | 0 | 354 | 111 | 4 | 0.0% | 0.0% | 0.0% | NA (0) |
| TraceWeaver, threshold | application x machine | 2 | 3 | 359 | 101 | 4 | 0.4% | 0.6% | 1.1% | 60.0% (5) |
| CrossTrace, native | application | 65 | 112 | 288 | 0 | 4 | 13.9% | 23.9% | 37.7% | 63.3% (177) |
| CrossTrace, native | application x machine | 74 | 79 | 312 | 0 | 4 | 15.8% | 16.8% | 32.6% | 51.6% (153) |
| CrossTrace, threshold | application | 19 | 20 | 288 | 138 | 4 | 4.1% | 4.3% | 8.3% | 51.3% (39) |
| CrossTrace, threshold | application x machine | 15 | 18 | 312 | 120 | 4 | 3.2% | 3.8% | 7.0% | 54.5% (33) |
Technical failure and conflict: 0 everywhere. Strict consensus (fixed): 374 correct, 0 wrong, 59 ambiguous, 12
inapplicable, 24 missing; forced ranking on its histories 411/22; with the Study 2 threshold 378/1.
Differences 15.1 minus 15, points of N (95% interval; adapters not refitted in the bootstrap, conditional on the fitted pools):
TraceWeaver native correct +2.1 (-0.6 to 4.8), wrong -3.2 (-6.3 to 0.0), coverage -1.1 (-3.5 to 1.3).
CrossTrace native correct +1.9 (-1.3 to 5.1), wrong -7.0 (-11.2 to -2.8), coverage -5.1 (-8.3 to -1.9).
TraceWeaver threshold +0.4, +0.6, +1.1. CrossTrace threshold -0.9 (-2.6 to 0.9), -0.4 (-2.3 to 1.5), -1.3 (-3.4 to 0.9).

By application, native (correct / wrong; Phase 15 -> 15.1). AnythingLLM (153): TraceWeaver 15/25 -> 21/18; CrossTrace
24/36 -> 32/28. Chat UI (154): 9/21 -> 15/22; 17/40 -> 8/25. Flowise (162): 10/31 -> 8/22; 24/36 -> 34/26.
By machine: results/methods_by_pooling.csv (scope pool=...). One pool stands out: CrossTrace on the second Chat UI machine
(24 requests, 63 calls) decides nothing under machine pooling (7 correct, 16 wrong under application pooling).

## Estimation with smaller pools
Each pool fits its own delays. With 24 requests the CrossTrace mean delay between the tool result and the following model
request came out negative (-1.10 s) in the second Chat UI pool, because the estimator pairs averages of unmatched events
and requests there made several calls. Its admissibility test then accepts no candidate: 0 decisions for 24 requests, with
no error raised. This is an estimation failure of the adaptation on a small multi-step pool, counted as "no assignment".
The pooling change therefore alters both the admissible competitors and the fitted delays; the differences above cannot
be attributed to one mechanism. CrossTrace made 153 decisions (of at most 156 in the five pools that decided), TraceWeaver 106.
Lists at their limit: TraceWeaver 106 of 106 decisions (111 of 111 before); CrossTrace 98 of 153 (127 of 177).
Infinite margins: one TraceWeaver decision (none before); it passes the threshold.

## Fate of the old cross-machine links
| Policy | Old cross-machine links (scored) | Now correct | Still wrong, other request | Now no decision |
|---|---|---|---|---|
| TraceWeaver, native | 20 | 3 | 2 | 15 |
| CrossTrace, native | 18 | 1 | 3 | 14 |
| CrossTrace, threshold (subset of the 18) | 5 | 0 | 0 | 5 (4 no assignment, 1 below threshold) |
Of the 38 native links, 4 become correct, 5 stay wrong and 29 become abstentions.

## Old -> new on all 469 calls
| Policy | New errors | Errors removed | Correct lost | Correct gained | Net correct | Net wrong | Wrong -> wrong: same / other recipient |
|---|---|---|---|---|---|---|---|
| TraceWeaver, native | 28 | 43 | 17 | 27 | +10 | -15 | 26 / 8 |
| TraceWeaver, threshold | 3 | 0 | 0 | 2 | +2 | +3 | 0 / 0 |
| CrossTrace, native | 39 | 72 | 39 | 48 | +9 | -33 | 21 / 19 |
| CrossTrace, threshold | 12 | 14 | 16 | 12 | -4 | -2 | 6 / 0 |
Outside the old cross-machine links the changes are of the same size (TraceWeaver: 28 new errors, 25 removed; CrossTrace:
39 and 57): refitting the delays moves many decisions that never crossed machines. Full matrices: results/transition_matrix.csv.

## The 59 calls ambiguous for strict, and strict's other outcomes
| Policy | Pooling | Correct | Wrong | No decision | Contradicts strict's 374 links |
|---|---|---|---|---|---|
| TraceWeaver, native | application / x machine | 1 / 5 | 7 / 8 | 51 / 46 | 64 / 49 |
| TraceWeaver, threshold | application / x machine | 0 / 0 | 0 / 0 | 59 / 59 | 0 / 3 |
| CrossTrace, native | application / x machine | 9 / 9 | 16 / 16 | 34 / 34 | 87 / 55 |
| CrossTrace, threshold | application / x machine | 2 / 1 | 2 / 0 | 55 / 58 | 17 / 17 |
| Forced ranking, strict histories | - | 37 | 22 | 0 | 0 |
| Ranking with Study 2 threshold | - | 4 | 1 | 54 | 0 |
On strict's 12 inapplicable calls: TraceWeaver 1 right / 1 wrong, CrossTrace 1 / 3 (before 0/3 and 0/4). On the 24 with a
missing result: 0 / 4 and 1 / 5 (before 0/3 and 2/5).

## Requests (180): at least one correct link and no observed wrong link
Strict 161. TraceWeaver native 29 -> 43; CrossTrace native 36 -> 54; TraceWeaver threshold 0 -> 2; CrossTrace threshold
17 -> 15. Requests receiving another request's call: TraceWeaver 77 -> 62, CrossTrace 112 -> 79. Seven Chat UI requests
have an incomplete reference (results/requests_by_pooling.csv). Of the 7 calls without corroborated reference the adapters
decided 2 and 3 (thresholds 0 and 0; before 0 and 2).

The ceiling is unchanged: at most one call per request, 180 of 469 (38.4%). This is still not a comparison under the same
execution model; consensus against ranking on identical histories remains the comparison that isolates the decision policy.
