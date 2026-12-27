# Phase 15 protocol - TraceWeaver and CrossTrace adaptations on Study 6 (offline, post hoc; local freeze, not a preregistration)

Question. On the 60 batches of Study 6 (Phase 14), how many calls do the two tracing adaptations of Study 3 link to their
request, how many links are wrong, and which calls do they resolve where strict consensus abstains? Effect of the supported
execution model versus effect of the decision policy. Unfavourable results for strict are reported.
Status. Post hoc re-analysis: every aggregate of Phase 14 was known. Strict, echo and ranking keep their Phase 14 status.
The tracing thresholds were fixed on Study 1, but this comparison is retrospective. Nothing is started; no capture is made.

Inputs (read-only, hashes in inputs15.json): phase14/study/units (raw_B, raw_C, adapter_C of the 60 batches),
phase14/FROZEN14.json (manifest prefix 56f6b9878bc4c7ba), phase14/manifest14.csv, phase14/pred14 (sealed predictions),
phase14/results/calls.csv and tasks.csv (reference and outcomes; scoring only), phase12/calibration/threshold.json,
phase11/lib/tw_adapter.py, crosstrace.py, tau_frozen.json, rules.py; TraceWeaver authors' code at commit ee8dff3d
(phase10/sources/tw/repo). Provenance check on Study 3 (582 calls, archived): CrossTrace native 518/44, threshold 451/3;
TraceWeaver native 383/87, threshold 303/0 - reproduced from phase11/results/calls.csv before this freeze.

Structural fact verified in the code before any prediction: both adapters return ingress_to_mcp, one MCP span per client
request, on the call graph model_first -> mcp -> model_final. At most one call per request can be linked: with 180 requests
the ceiling is 180 decisions, 38.4% of N = 469. The *_res variants build an MCP span only for calls with a parseable result.
A model exchange is model_final when its request ends with a tool message, otherwise model_first; intermediate exchanges
of a multi-step history are therefore model_final only, and a request ending with several tool messages is one model_final.
No extension is built: no virtual requests, no replicated ingress, no iterative removal, no use of strict's chains.

Procedure.
1. materialise15.py, once: blind copies of raw_B, raw_C, adapter_C; events exactly as phase11/predict11.py events_of
   (ingress start/end; model start/end/after_tool; MCP start/end/result; microseconds; opaque random ids; shuffled).
   events/events.json is the only predictor input; id and batch maps are stored apart; all hashed. Reused for every check.
2. predict15.py: one pool per application (original pooling application + arm): tw_role_res and ct_role_res, unchanged
   adapters, then the Phase 11 projection call -> request; +threshold = margin strictly greater than 3.2944265783049147
   (TraceWeaver) and 3.589113442732369 (CrossTrace), read from tau_frozen.json. Candidate lists 5 and 20, conflict rule,
   infinite margins as in Phase 11. A missing native decision is never turned into an error by the threshold. A crash is
   a technical failure, not an abstention; no silent substitution by another variant. Every observed call (476) gets a
   row per policy. Predictions hashed (SHA-256) before the scoring process opens any Phase 14 table.
   The six collection machines ran two per application at the same time: batches of one pool can overlap in absolute time.
   Pooling is kept; links to a request of another batch are counted and scored as wrong when the call is scored.
3. score15.py: key (batch, call flow); N = 469 corroborated calls; the 7 others are reported apart. Controls recomputed from
   the sealed Phase 14 predictions (sequential 252/0/34/159/24, strict 374/0/59/12/24, strict+threshold 378/1/54/12/24,
   strict forced 411/22/0/12/24, echo 386/0/59/0/24; strict - sequential 26.0 [16.4, 35.2]).
   Disjoint categories: correct, wrong, no_assignment, conflict, ambiguous, threshold_abstention, inapplicable, missing,
   inconsistent, failure. C/N, W/N, coverage, risk W/(C+W) with its denominator (NA at 0). By application, 2/4 tasks, 2/3 steps.
   Paired: strict - baseline (C/N, W/N, coverage); per-call matrix on strict's 374 correct, 59 ambiguous, 12 inapplicable,
   24 missing, kept apart; on the 59 ambiguous against forced ranking (37/22) and thresholded ranking (4/1); descriptive
   look at the 122 calls strict recovered over sequential. Request level (180 requests): at least one correct link; receives
   another request's call; own call sent elsewhere; correct link and no observed wrong link; requests with incomplete reference apart.
   Structural and cardinality ceilings. Empirical coverage/risk curve per adapter over distinct native margins (ties
   together), native point and Study 1 threshold marked; no threshold is chosen on Study 6.
   Bootstrap: 10,000 paired resamples of whole batches within application x tasks x steps, seed 14091, same indices for
   all methods, rates from totals, percentile 95%; intervals condition on the predictions and on the delays fitted in the
   original pools. Small subgroups descriptive; undefined replicates counted.
Limits of computation: adapters as in Phase 11 (TraceWeaver through the authors' solver; CrossTrace GMM up to 20 components).
Defects found later: deviations.md, original outcome kept, correction apart.
