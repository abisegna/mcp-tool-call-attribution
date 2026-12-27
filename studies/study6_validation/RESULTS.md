# Phase 14 results - prospective validation of sequential, strict and echo consensus

Frozen 2026-12-27T12:05:57Z (FROZEN14.json, manifest SHA-256 56f6b987...). 60 new multi-step batches, all completed, none
repeated or replaced, 0 task errors. Predictions sealed 13:02:15Z before any label was built. Not pooled with earlier studies.
476 calls received, captured, loaded and predicted (all on destination 9700; 9710 observed, no call). Reference: 469
corroborated (N), 5 with one route, 2 with none, 0 conflicting; the 7 excluded calls are Chat UI. Regenerate: `bash reproduce.sh`.

## Summary
On traffic never seen, admitting several proposals in one model turn raised the share of correctly attributed calls from
53.7% to 79.7% without a wrong link. The echo variant added 12 more calls, all from a single AnythingLLM turn, so its
separate contribution is barely tested.
- Sequential consensus: 252 of 469 correct (53.7%, 95% interval 45.1-62.7), 0 wrong, 34 ambiguous, 159 inapplicable
  (multi-proposal replies), 24 missing result.
- Strict: 374 correct (79.7%, 72.5-86.6), 0 wrong, 59 ambiguous, 12 inapplicable, 24 missing.
  Strict minus sequential: +26.0 points of N (16.4-35.2) in correct links and coverage, 0.0 in wrong links.
- Echo: 386 correct (82.3%, 75.6-88.7), 0 wrong, 59 ambiguous, 24 missing.
  Echo minus strict: +2.6 points (0.0-7.7), 0.0 in wrong links.
- Every link of sequential is kept by strict and every link of strict by echo; no recipient changed; no new error.
- Batches with a decision and none with a wrong link: 43, 57, 58. One-sided 95% bound for a batch with a wrong link, assuming
  independent batches: 6.7%, 5.1%, 5.0% (not a per-call guarantee).
- Ranking with the unchanged Study 2 threshold: on sequential histories +2 correct, 0 wrong; on strict and on echo histories
  +4 correct and 1 wrong (margin 17.5 s^2, Flowise, a batch of four tasks). Forced ranking: +24 correct / 10 wrong,
  +37 / 22, +37 / 22. No ranking lost or changed a consensus link.
- Tasks (180): 107 realised the expected sequence; of these, every call correctly attributed in 72 (sequential), 85 (strict),
  85 (echo). Tasks with every observed call correct: 96, 129, 133.

## Table 1 - all 60 batches, N = 469
| Method | Correct | Wrong | Ambiguous | Threshold abstention | Inapplicable | Missing | Inconsistent | Failure | Correct/N (95% CI) | Coverage | Risk |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Sequential consensus | 252 | 0 | 34 | 0 | 159 | 24 | 0 | 0 | 53.7% (45.1-62.7) | 53.7% | 0.0% |
| Strict consensus | 374 | 0 | 59 | 0 | 12 | 24 | 0 | 0 | 79.7% (72.5-86.6) | 79.7% | 0.0% |
| Echo consensus | 386 | 0 | 59 | 0 | 0 | 24 | 0 | 0 | 82.3% (75.6-88.7) | 82.3% | 0.0% |
| Ranking + threshold, sequential histories | 254 | 0 | 0 | 32 | 159 | 24 | 0 | 0 | 54.2% | 54.2% | 0.0% |
| Ranking + threshold, strict histories | 378 | 1 | 0 | 54 | 12 | 24 | 0 | 0 | 80.6% | 80.8% | 0.3% |
| Ranking + threshold, echo histories | 390 | 1 | 0 | 54 | 0 | 24 | 0 | 0 | 83.2% | 83.4% | 0.3% |
| Ranking forced, sequential histories | 276 | 10 | 0 | 0 | 159 | 24 | 0 | 0 | 58.8% | 61.0% | 3.5% |
| Ranking forced, strict histories | 411 | 22 | 0 | 0 | 12 | 24 | 0 | 0 | 87.6% | 92.3% | 5.1% |
| Ranking forced, echo histories | 423 | 22 | 0 | 0 | 0 | 24 | 0 | 0 | 90.2% | 94.9% | 4.9% |
| Single-call (secondary) | 0 | 0 | 0 | 0 | 445 | 24 | 0 | 0 | 0.0% | 0.0% | NA |
| Model timing (secondary) | 0 | 0 | 0 | 0 | 445 | 24 | 0 | 0 | 0.0% | 0.0% | NA |

## Table 2 - paired differences (points of N, 95% interval)
| Comparison | Correct | Coverage | Wrong |
|---|---|---|---|
| Strict - sequential | +26.0 (16.4 to 35.2) | +26.0 (16.4 to 35.2) | 0.0 (0.0 to 0.0) |
| Echo - strict | +2.6 (0.0 to 7.7) | +2.6 (0.0 to 7.7) | 0.0 (0.0 to 0.0) |
| Echo - sequential | +28.6 (18.3 to 39.0) | +28.6 (18.3 to 39.0) | 0.0 (0.0 to 0.0) |
Per call: sequential -> strict: 252 kept, 122 gained (inapplicable -> correct), 25 inapplicable -> ambiguous, 12 still
inapplicable, 34 ambiguous and 24 missing unchanged; 0 lost, 0 changed, 0 wrong. Strict -> echo: 374 kept, 12 gained, 0 lost.

## Table 3 - by application, concurrency and requested steps (correct / N)
| | Sequential | Strict | Echo |
|---|---|---|---|
| AnythingLLM | 113/153 | 113/153 | 125/153 |
| Chat UI | 74/154 | 130/154 | 130/154 |
| Flowise | 65/162 | 131/162 | 131/162 |
| 2 tasks | 125/155 | 155/155 | 155/155 |
| 4 tasks | 127/314 | 219/314 | 231/314 |
| 2 steps | 132/178 | 158/178 | 158/178 |
| 3 steps | 120/291 | 216/291 | 228/291 |
Calls in groups inapplicable to sequential because of multi-proposal replies: 159 (AnythingLLM 12, Chat UI 56, Flowise 91).
Strict: 122 correct, 25 ambiguous, 12 inapplicable (76.7%, 63.0-89.9). Echo: 134 correct, 25 ambiguous (84.3%, 75.2-93.2).
Calls that only echo makes applicable: 12, one AnythingLLM batch, all correct.
Residual: 59 ambiguous (AnythingLLM 28, Flowise 31) and 24 missing (two Chat UI batches of four tasks with a call lacking a
parseable result). Request unique with slot not unique: 0 calls (not evaluable beyond the unit test).

## Model turns and the echo audit
420 model replies with proposals; 49 with several proposals (AnythingLLM 1, Chat UI 14, Flowise 34). Returns: 48 complete,
1 partial (AnythingLLM, two proposals, one returned, echo matching). The private send record of the owning request shows
three sends and three returned proposals: the omitted proposal was not sent. No send of an apparently omitted proposal was
found. With one partial return, the reliability of the echo is essentially not evaluable in this study.
Observed structure of the 180 tasks (private timeline): one call per model turn 144, joint proposals sent serially 23,
sent with overlapping exchanges 13. Calls per task: two 92, three 62, four or more 26; none without a call.

## Tasks
| | Expected sequence realised | ... and every call correct: sequential / strict / echo | Every observed call correct: sequential / strict / echo |
|---|---|---|---|
| AnythingLLM (60) | 30 | 20 / 20 / 20 | 38 / 38 / 42 |
| Chat UI (60) | 47 | 32 / 40 / 40 | 32 / 49 / 49 |
| Flowise (60) | 30 | 20 / 25 / 25 | 26 / 42 / 42 |
| All (180) | 107 | 72 / 85 / 85 | 96 / 129 / 133 |
Seven Chat UI tasks have an incomplete reference and cannot count as complete.

## What the manuscript can claim
Sustainable: on new traffic the strict variant attributes more calls than sequential consensus (+26.0 points) with no
observed wrong link among 374 links in 57 batches; the unchanged threshold made one wrong link on the extended histories,
consensus none; forced ranking made 10 to 22.
To reduce: echo's contribution. Prospectively it is +12 calls from one turn; the retrospective +88 came from a workload in
which AnythingLLM received many multi-proposal replies (35 partial returns then, 1 now). "Echo raises coverage" is
supported in direction only.
Unproven: reliability of the echo across applications; behaviour with other models, more than four tasks, or results
returned over several requests; the slot-uncertain case; any per-call error rate (zero errors bound only the batch rate
near 5%).
Note: sequential coverage here (53.7%) is higher than in Study 4 (31.6%) because the new wording produced fewer
multi-proposal replies (49 against 90). Coverage depends on wording; the two studies are not pooled.
