# Phase 16 results - second-model validation of strict consensus

Two parts: (A) the first two candidate models, stopped at the feasibility gate (below, unchanged); (B) the 60-batch study run on 28 December 2026 with a third model that had also failed the gate (end of this file).

## Part A - Granite 4.0 H Tiny and Mistral 7B v0.3: stopped at the feasibility gate

No scientific batch was collected. Nothing was frozen, no prediction was sealed, no label was read, strict consensus was
not compared with sequential consensus on a second model. This is the outcome fixed in advance for a failed gate.

## What was done
- Design, manifests (60 batches, 180 tasks, new records and seeds), protocol, predictor, scorer and planned diagnostics
  prepared as copies of Phase 14; the predictor reproduces the 3,808 sealed prediction rows of Study 6 and the scorer its
  call, task, turn and transition tables byte for byte.
- Twelve technical checks (two models x three applications x two sequence lengths, two concurrent requests each),
  excluded from any sample: feasibility_checks.csv.

## Outcome of the gate
| Model | Checks completed | Applications reaching the tools | Replies with proposals | With several proposals | Calls captured | Admitted |
|---|---|---|---|---|---|---|
| Granite 4.0 H Tiny (Q4_K_M) | 6 of 6 | 3 of 3 | 30 | 0 | 30 | no |
| Mistral 7B Instruct v0.3 (Q4_K_M) | 6 of 6 | 0 of 3 | 0 | 0 | 0 | no |

Granite followed each dependent request with exactly the requested tools, one proposal per reply, each result returned
before the next proposal: in the checks it offered strict consensus no opportunity. Mistral, through the same engine,
never produced a tool call.

## Answers to the closing questions
- Real opportunities for strict to improve on sequential with a second model: none observed (0 multi-proposal replies in
  30 replies with proposals, technical checks only). Not measured on a scientific sample.
- Correct attributions added or lost, errors, cost of forcing a choice, replication across applications: not measured.
- Defensible conclusion: the gain of strict consensus depends on the model proposing several calls per reply; in our
  setup this was observed with Qwen2.5-3B-Instruct (Study 6) and not with Granite 4.0 H Tiny on the same kind of request.
  Strict consensus remains validated prospectively on one model only. Twelve small technical checks do not estimate how
  often other models group proposals.

## Not planned, reported for transparency
The inspection of one raw Mistral reply and the count of model requests carrying a tool list were added after seeing
that no call had been made, to tell "tools not offered" from "tools offered and not used".


## Part B - Study with Mistral Nemo Instruct 2407 (12B), run although the gate was not met

Decision of the author on 28 December 2026 after the Nemo checks (feasibility_result.md): run the complete design.
Frozen 2026-12-28T11:45:08Z (FROZEN16.json), before the first batch; the protocol states in advance that Flowise fails
with this model. 60 batches, 180 requests, six cloud machines, 11:55-13:00 UTC; all 60 completed once, none repeated or
excluded. Predictions sealed 13:00:46Z before the reference was built. 279 calls captured, 258 with a strong reference.

| Application | Requests | Client errors | Replies with proposals | With several proposals | Scored calls | Strict correct | Strict wrong | Withheld, reason |
|---|---|---|---|---|---|---|---|---|
| AnythingLLM | 60 | 0 | 60 | 4 (all partial return) | 60 | 42 (70.0%, 56.7-83.3) | 0 | 10 several origins, 8 partial return |
| Chat UI | 60 | 0 | 60 | 38 (all complete return) | 140 | 0 | 0 | 140 call without a captured result in the batch |
| Flowise | 60 | 60 | 58 | 0 | 58 | 0 | 0 | 58 identifier reused across requests |
| All | 180 | 60 | 178 | 42 | 258 | 42 (16.3%, 12.6-20.2) | 0 | 216 |

Main readings.
- Strict consensus made no wrong attribution (0 of 42; 18 deciding batches, upper 95% bound on a batch with a wrong
  attribution 15.3%). Forcing the ranking made 2 wrong links (50 correct); with the Phase 12 threshold, 42 correct, 0 wrong.
- Strict consensus equalled sequential consensus on every call (42 = 42; gain 0, losses 0, contradictions 0). The
  advantage measured in Study 6 (+122 calls) was NOT reproduced: the 38 grouped replies with complete return all occurred
  in Chat UI, where no call could be attributed by any rule.
- Why Chat UI gives nothing: with this model the application sent every tool call twice and one copy never received a
  response in the capture (in the batch inspected, 6 calls for 4 proposals, 2 without result). The frozen rule withholds
  a whole batch when a call has no result. This is the conservative class, not an error, but it removes the test.
- Echo consensus: 46 correct, 0 wrong (+4 over strict, on AnythingLLM partial returns). Single-call control: 57 correct.
- No request reached the requested sequence of steps (0 of 180 tasks): Nemo either made one call or proposed the
  dependent steps together with placeholder arguments.

What this supports: strict consensus stayed free of wrong attributions with a second model family, on 258 scored calls.
What it does not support: any statement that the gain of strict over sequential consensus generalises to a second
model. Three non-Qwen models were tried; none produced grouped proposals in a setting where the calls were attributable.
Limits: model that had not met the admission gate; one application failing by design knowledge; one model; CPU; 60 batches.
