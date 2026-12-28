# Arm B - screening of Llama 3.2 3B Instruct (M6): both pairs EXCLUDED, no batch collected

Four checks, 28 December 2026, 16:55-17:18 UTC, each run once, two concurrent requests, records EXP-2491..2494, seed 887.
Table: screening_checks.csv. No attribution outcome was computed for admission (the scorer was used only for the
request-sequence, reply and reference columns).

| Check | Application | Steps | Client errors | Calls captured (strong / weak / none) | Requests completing the expected sequence | Replies with proposals | With several proposals | Complete return of a group |
|---|---|---|---|---|---|---|---|---|
| SCREENB-V07-s2 | Chat UI | 2 | 0 of 2 | 19 (17 / 2 / 0) | 0 of 2 | 19 | 0 | n.d. (0 groups) |
| SCREENB-V07-s3 | Chat UI | 3 | 0 of 2 | 16 (16 / 0 / 0) | 0 of 2 | 16 | 0 | n.d. |
| SCREENB-V08-s2 | Flowise | 2 | 2 of 2 (HTTP 500 to the client) | 10 (10 / 0 / 0) | 0 of 2 | 12 | 0 | n.d. |
| SCREENB-V08-s3 | Flowise | 3 | 0 of 2 | 6 (6 / 0 / 0) | 2 of 2 | 6 | 0 | n.d. |

Criteria per pair. (1) capture and both reference routes work: met in both applications (49 of 51 calls strongly referenced).
(2) at least one request completes the expected sequence: Chat UI NOT met (the model repeated single calls, 8 to 10 per
request); Flowise met (2 requests, three steps). (3) at least one reply with several proposals returned together: NOT met in
either application - all 53 replies with proposals carried exactly one proposal. (2) and (3) in the same request: never.
Decision fixed in the protocol: Llama 3.2 3B x Chat UI excluded (criteria 2 and 3); Llama 3.2 3B x Flowise excluded
(criterion 3). No batch of manifest_B_V07.csv or manifest_B_V08.csv was started. No other model is tried.
Scope: the result concerns the complete configuration (weights, quantisation, embedded template, engine build and its tool-call
handler, unmodified applications). The vendor documents several calls per reply for this model; the engine documents that
multiple calls are disabled by default unless the client requests them, and the applications do not request them. Whether the
model would group proposals under another engine setting was not tested.
