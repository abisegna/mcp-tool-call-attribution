# Multi-proposal consensus (Phase 13) - method

## Turn model
A model exchange is one request to the model and its reply. A reply may propose k >= 0 tool calls, each with an identifier,
a name and arguments. A request may end with a block of tool messages; the block answers the assistant message just before
it, which the application echoes. A TURN is a reply with k >= 1 proposals plus the unique later request whose trailing block
returns them. A HISTORY is a root turn (its request has no trailing block) followed by the turns produced by each returning
exchange, until an exchange proposes nothing. A SLOT is one returned proposal. One history per task.

## Applicability (first failing test is reported; the group is then inapplicable)
identifier_reused; duplicate_or_missing_return_id; followup_without_proposal; return_spans_several_turns; several_followups;
return_without_assistant_turn; partial_return_of_echoed_turn (block differs from the echoed assistant message);
partial_return (main variant: block differs from the k proposals); missing_followup; followup_without_response; cycle;
number of histories differs from number of requests. A group with a call lacking a parseable result is "missing", as before.
Main variant "all": block = all and only the k proposals. Secondary variant "echo": block = echoed assistant message = a
non-empty subset of the proposals; unreturned proposals form no slot.

## Pseudocode
```
for each group (connected client windows, 50 ms padding):
  if a call has no parseable result: all calls missing
  turns, histories, slots <- turns_of(model exchanges, variant)        # or inapplicable with the reason
  G[c] <- { slot x : name(x) ends with name(c), args(x) = args(c), end(reply of x) <= start(c), result(c) <= start(return of x) }
  J[h] <- { task u : start(u) - eps <= start(first reply of h), end(last exchange of h) <= end(u) + eps, u passes the reply test
            over all identifiers of h and the final answer }
  keep in G and J only the edges that belong to some perfect matching; if either has none: all calls inconsistent
  D(c) <- union over kept slots x of c of the kept tasks of the history of x
  c is assigned to u if D(c) = {u}; otherwise ambiguous with candidates D(c)
```
Groups without any multi-proposal reply or multi-result return are decided by the unchanged Phase 11 rule; the general code
gives the same decisions and edges on them (26 groups of Study 4, 120 of Study 3).

## Minimal example: slot ambiguous, task unique
One request. Reply proposes a and b, both lookup(A). Two calls lookup(A) follow, and one request returns a and b. Each call
can fill either slot, so no slot is forced, but both slots belong to the only history, whose only admissible task is the
request: D(c) = {u} for both calls (unit test test_identical_interchangeable_proposals). With two such requests in the same
window and no reply evidence, D(c) = {u1, u2} and nothing is assigned.

## Conditional correctness
Assume the actual execution is a set of histories of this form, the observer captured every exchange and call of the group,
and the actual call-slot and history-task pairs satisfy the edge tests. Then the actual assignment is a pair of perfect
matchings, so each of its edges survives the filter and the actual task of c is in D(c). If D(c) is a singleton it is the
actual task. The two matchings are independent because slots are fixed to histories before matching: any call-slot matching
combines with any history-task matching, hence D(c) equals the set of tasks over all complete solutions (checked against an
exhaustive enumerator on every group decided by the general path: 20 groups for the main variant, 33 for the echo variant,
none skipped; task sets and ranking margins agree).
What can exclude the true history: an application that starts a second history for a task (retry, restart) while another
task makes no call; a follow-up that mixes results of two turns or returns them over several requests; an identifier reused
or rewritten by the application; a proposal executed without being returned; clocks or event boundaries that invert a
tested order; a reply test that removes the true recipient. The echo variant additionally trusts the application's echo to
say which proposals were kept: a proposal executed but not echoed would leave an unexplained call (inconsistent), while a
proposal echoed but not executed would leave an empty slot (inconsistent).
No new matching algorithm is claimed.

## Cost
Per group with n calls, s slots, h histories and t tasks: edge construction O(n s + h t); the filter runs one maximum
matching and one reachability search per vertex, O(v (v + e)) with v vertices and e edges, as in Phase 11. Ranking is
unchanged: one assignment problem per history-task matching and per forbidden pair. Largest Study 4 group: 4 tasks,
16 calls.
