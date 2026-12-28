# Phase 16 - result of the technical checks (Granite 4.0 H Tiny): model NOT admitted, collection not started

Six checks run on 27 December 2026 (UTC 23:10-23:26), one per application and sequence length, two concurrent requests,
reserved records EXP-1240..1245, smoke-only wording, seed 983, model M2, 4 slots, temperature 0.2. None repeated.

| Check | Application | Steps | Status | Task errors | Duration (s) | Model replies with proposals | With several proposals | Calls captured |
|---|---|---|---|---|---|---|---|---|
| SMOKE16-V08-s2 | Flowise | 2 | completed | 0 | 169.9 | 4 | 0 | 4 |
| SMOKE16-V08-s3 | Flowise | 3 | completed | 0 | 155.6 | 6 | 0 | 6 |
| SMOKE16-V06-s2 | AnythingLLM | 2 | completed | 0 | 149.5 | 4 | 0 | 4 |
| SMOKE16-V06-s3 | AnythingLLM | 3 | completed | 0 | 167.8 | 6 | 0 | 6 |
| SMOKE16-V07-s2 | Chat UI | 2 | completed | 0 | 138.0 | 4 | 0 | 4 |
| SMOKE16-V07-s3 | Chat UI | 3 | completed | 0 | 183.6 | 6 | 0 | 6 |

Go criteria: (1) the three applications exchanged messages with the model and reached the tools: met. (2) capture at C
and B and the hook and server registers were produced: met. (3) at least one natural reply with two or more tool
proposals: NOT met, 0 of 30 replies with proposals. In every check each request produced exactly the requested tools,
one proposal per model reply, each result returned before the next proposal.

Decision, as fixed in feasibility_plan.md: no scientific batch is run with this model. Nothing was scored, no label was
read, strict was not compared with sequential. The six units are kept in wsmoke/ and are not part of any sample.
This negative outcome is itself a finding to report: on these dependent requests Granite 4.0 H Tiny gave strict
consensus no opportunity in the checks, so a 60-batch study with it would most likely have tested the sequential rule only.

## Second candidate - Mistral 7B Instruct v0.3: model NOT admitted, collection not started

Six checks on 27 December 2026 (UTC 23:31-23:46), records EXP-1220..1225, seed 977, model id M3 through run16.py, same
engine, 4 slots, temperature 0.2. None repeated. All six units completed without task errors.

| Check | Application | Steps | Model requests carrying the tool list | Replies ending with tool calls | Replies with several proposals | Calls captured |
|---|---|---|---|---|---|---|
| SMOKE16M-V08-s2 | Flowise | 2 | 10 | 0 | 0 | 0 |
| SMOKE16M-V08-s3 | Flowise | 3 | 10 | 0 | 0 | 0 |
| SMOKE16M-V06-s2 | AnythingLLM | 2 | 8 | 0 | 0 | 0 |
| SMOKE16M-V06-s3 | AnythingLLM | 3 | 8 | 0 | 0 | 0 |
| SMOKE16M-V07-s2 | Chat UI | 2 | 10 | 0 | 0 | 0 |
| SMOKE16M-V07-s3 | Chat UI | 3 | 10 | 0 | 0 | 0 |

The applications sent the tool list to the model; the model answered in plain text (in one inspected reply it wrote the
tool name inside the sentence) and the engine returned no tool call. No request reached the MCP servers.
Go criteria: (1) applications reach the tools: NOT met. (2) capture and registers produced: met. (3) a multi-proposal
reply: NOT met. Whether the cause is the model or the engine's handling of its tool-call syntax was not investigated;
changing the template, the prompt or the engine would be a wrapper excluded by the brief.

Final decision: as fixed in the plan, no third model is tried and no scientific batch is run. Phase 16 ends at the
feasibility stage. Table of the twelve checks: feasibility_checks.csv (label-free, smoke_summary.py).
