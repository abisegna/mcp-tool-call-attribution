# Analysis plan
## E9-A
Unit: operation. Truth: effect row present for the attempt. Per view and deadline: 2x3 matrix truth {effect, no effect} x verdict
{COMMITTED, FINAL_NO_EFFECT, UNKNOWN}; correct/total; defined/total; correct/defined; false positives (COMMITTED, no effect); dangerous
false negatives (FINAL_NO_EFFECT, effect). Pairs resolved in both members (primary: notification-origin pairs; disconnect pairs apart).
Time to first response with a final state; audit requests; bytes of the response and of the receipt inside it; receipt verification from
the saved file without the provider. Pair traces compared separately as (i) observer labels, (ii) content of call-perimeter traffic after
the Phase 8 normalisation with adapter headers removed, (iii) timed traces (0.1 s); omitted fields stated. No overhead or latency claim.
Control: effects per operation (0/1/2+), suspended retries, per strategy and order.
## E9-B
Methods: window_args (historical rule), content_only, full (frozen chain9.py), no_app_rules. "Without model traffic" is not defined for the
chain without changing it: NA; the remaining evidence is window_args. Assignment only when all admissible mappings agree; zero admissible
mappings = incoherent (not an assignment). Predictions are written and hashed before any reference is read.
Reference: hook in the application's asynchronous context + socket port (as Phase 8), with a second signal independent of socket order:
(MCP session sent by that context, JSON-RPC id serialised in it). strong = both agree; weak = socket only; disagreement = none.
Sensitivity without weak references.
**Primary:** P1, shared conversation, per application and pooled: paired difference full - window_args in correct assignments / all calls
with usable reference (ambiguous, abstain, incoherent stay in the denominator). Separately: the subgroup of batches with exactly one call
per task and no task error. P1 separate and P2 are separate analyses. No post hoc choice of group.
Per method: correct, wrong, ambiguous, abstain, incoherent, no reference, coverage, correct/total, precision among assigned (NA if none),
batches all correct, batches with >=1 wrong; recovered and worsened calls; every wrong assignment listed. Denominators for planned tasks
and for observed calls. Overlap: peak handlers, response-order inversions.
Intervals: 10000 bootstrap resamples of whole batches within cell (app, conversation, n, profile), seed 9; descriptive only.
