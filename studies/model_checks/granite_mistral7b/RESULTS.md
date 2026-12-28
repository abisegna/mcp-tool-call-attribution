# Phase 16 results - second-model validation of strict consensus: stopped at the feasibility gate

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
