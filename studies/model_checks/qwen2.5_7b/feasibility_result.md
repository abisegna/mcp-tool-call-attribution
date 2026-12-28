# Arm A - result of the technical checks: Qwen2.5-7B-Instruct NOT admitted; the 60 batches are not run

Six checks, 28 December 2026, 14:02-14:30 UTC, each run once, model id M5 (sha256 7848e617...), same engine, 4 slots,
temperature 0.2, two concurrent requests, records EXP-2091..2096, seed 857. Table: A/feasibility_checks.csv. No coverage,
correctness or gain of any rule was computed or read; the scorer was used only for the request-sequence and reply columns.

| Check | Application | Steps | Client errors | Calls captured (strong reference) | Requests completing the expected sequence | Replies with proposals | With several proposals | Return of those | Sending |
|---|---|---|---|---|---|---|---|---|---|
| SMOKERS-V08-s2 | Flowise | 2 | 0 | 4 (4) | 2 of 2 | 4 | 0 | - | one call per model turn |
| SMOKERS-V08-s3 | Flowise | 3 | 0 | 6 (6) | 2 of 2 | 6 | 0 | - | one call per model turn |
| SMOKERS-V06-s2 | AnythingLLM | 2 | 0 | 4 (4) | 2 of 2 | 4 | 0 | - | one call per model turn |
| SMOKERS-V06-s3 | AnythingLLM | 3 | 0 | 6 (6) | 2 of 2 | 6 | 0 | - | one call per model turn |
| SMOKERS-V07-s2 | Chat UI | 2 | 0 | 4 (4) | 2 of 2 | 4 | 0 | - | one call per model turn |
| SMOKERS-V07-s3 | Chat UI | 3 | 0 | 6 (6) | 0 of 2 | 2 | 2 | complete (2 of 2) | three calls of one reply sent overlapping |

Criteria.
1. Every application has a request completing the expected dependent sequence: MET (Flowise 4 of 4, AnythingLLM 4 of 4,
   Chat UI 2 of 4).
2. Capture at C and B and both reference routes work in every check: MET (30 of 30 calls strongly referenced).
3. A natural reply with several proposals and complete return in at least two applications: NOT MET. It occurred in Chat UI
   only (three steps: each request got one reply with three proposals, all returned). In Flowise and AnythingLLM the model
   proposed one call per reply in all 20 replies, executing the steps one after the other.
Reason per application: Flowise - no grouped reply; AnythingLLM - no grouped reply; Chat UI - grouped replies with three
requested steps, none with two.
Reading: with this model the two applications in which Study 6 measured most of the gain do not exercise the mechanism in
the checks; a 60-batch run would mostly describe sequential traffic. As fixed in the plan, Arm A stops here, no other model is
tried, and nothing is changed to induce grouping. This is an outcome, not a failure of the rules: whether a model groups
proposals depends on the model and on the application.
Not tested: the gain of strict over sequential consensus with a second model.
