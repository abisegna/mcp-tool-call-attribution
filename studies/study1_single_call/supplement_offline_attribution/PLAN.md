# Supplement: offline attribution comparison (L, G, T, M vs H and F)
Status: supplementary analysis added **after the Phase 9 freeze** (FROZEN9.json), requested by the author while collection was starting.
Written before any E9-B definitive unit was predicted or scored. Already seen: all Phase 8 results (development, 66/90 and 64/90) and the
Phase 9 development smoke units (2 tasks per batch, one per application). The primary E9-B comparison is unchanged. No new run.
Not a replication of TraceWeaver or of Pan and Wang; no claim of superiority over them.

## Inputs (all methods): the blind traffic copy written by predict9.py, its observed calls and client requests
Excluded: references, hooks, evaluator sockets, seeds, delay plan, manifest, file order, task indices, informative names.
Clock: one host; proxy timestamps. Comparisons use <= (equal times are compatible with both orders). Request/response ids of one HTTP
exchange pair that exchange only. Streaming: an exchange's output time is the time of its last response body chunk (flow end if no chunk).
Partial or errored model exchanges are kept if they have a response chunk; otherwise they cannot be an output event.

## Methods
- H: historical rule (frozen `window_args`), taken from predictions.csv.
- L: task is a candidate of a call if call start in [task start - 0.05, task end + 0.05] (window and tolerance of E9-B). No joint constraint.
- G: L candidates + one-to-one correspondence between the batch's MCP calls and its client requests.
- T: G + model exchanges by destination and time only. Each call i of task t needs two distinct model exchanges m1, m2 (not shared between
  calls): task start-0.05 <= m1 request; m1 output <= call request; call output <= m2 request; m2 output <= task end+0.05. No content,
  no correlation ids, no role read from bodies: every exchange is a possible m1 or m2.
- M: T + generic content/identifier constraints: m2's last message is a tool result whose tool-call id was emitted in m1's output; name
  and arguments of that tool call equal those of the MCP call (name up to an application prefix, i.e. suffix match); the client link: the
  tool-call id occurs in a client response, else m2's text equals a JSON string value of a client response; if neither, all tasks.
- F: frozen full method (chain9.py), predictions unchanged.
**F is not nested in M.** F does not require the call inside the task window nor m1 after the task start, reads the model completion time
from finish_reason, takes the tool result time from the message content, parses each application's answer field, and has one Chat UI rule.
Therefore F-M, F-T and F-G mix several constraint groups; only G-L, T-G, M-T change a single group.

## Decision (G, T, M)
All globally admissible solutions. One possible task -> assigned; several -> ambiguous; no solution -> incoherent; calls != client
requests -> one_to_one_violated; no calls/requests -> missing. L: one candidate -> assigned, several -> ambiguous, none -> incoherent.

## Outcomes
N = calls with usable reference (same for all methods). Correct C, wrong E, unassigned by reason, C/N, (C+E)/N, C/(C+E) (NA if 0),
batches all correct / with an error / whose reference is excluded by the constraints. Paired differences in percentage points, recovered,
lost, new false attributions, avoided errors. Central: F vs T (P1, shared conversation), also F vs G. Separately: separate conversations,
P2, application, 2/4 tasks, without weak references. 10000 bootstrap resamples of whole paired batches within cell, seed 9.
After predictions are hashed: on batches with complete reference, is the true mapping admissible, and which constraint excludes it first.
