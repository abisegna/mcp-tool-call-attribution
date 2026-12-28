# Phase 19 protocol - strict consensus with GPT-5.4 mini on independent operations (fixed before any inference)

Status: local freeze (FROZEN19.json: local commit, UTC time, SHA-256). This is NOT a public preregistration.
Earlier phases are read-only. No earlier batch is re-run, no new screening, no change to manuscript, Overleaf or GitHub; nothing is published.

## Question
When a request contains two legitimately independent operations, how much does strict consensus gain over sequential consensus in attributing
MCP calls to the originating request? What does forcing a decision cost where strict abstains? Is the gain present when the application carries
out both operations correctly?

## Origin of the design (declared)
The workload was chosen AFTER the Phase 18 screening, where GPT-5.4 mini grouped the two independent operations in 4 of 4 requests and
completed 8 of 8 dependent sequences without grouping. Those 12 batches motivated this design and are excluded from every Phase 19 estimate.
The Phase 18 outcome (no pair admitted under a criterion on dependent tasks) stays as it is. Phase 19 tests new data on a different task.

## Design
- Applications: Chat UI (image sha-cac5329) and Flowise 3.1.4; same images, tool configuration, timeouts and fixed MCP delay of 2 s as the
  independent screening condition. Both MCP destinations loaded (ports 9700 and 9710).
- 2 applications x {2, 4} concurrent requests x 10 blocks = 40 batches, 120 requests, 240 intended operations. Each block holds the four cells in an
  order randomised before collection (design seed 31002; a seed of the design, not of the hosted model). manifest19.csv is the planned manifest.
- 40 new batch identifiers (ind-<APP>-n<k>-b<block>) and 40 new synthetic products EXP-3001..EXP-3040, none used in any earlier manifest; price and
  specifications are served for each (checked by make_manifest19.py with the laboratory tool code). The two tools take only the product identifier:
  neither needs the other's result.
- One new shared conversation per batch, simultaneous start at a barrier, no memory between batches. Same text and same product for all concurrent
  requests of a batch. No marker distinguishing requesters in text, arguments or headers. Native identifiers kept.
- Prompt (the independent prompt of the screening, only the product replaced):
  "What is the unit price of product {product_id}, and what are its technical specifications?"
  No hint about parallelism, grouping, order, tool names or number of turns. No forced tool.
- Model: gpt-5.4-mini-2026-03-17 through Chat Completions, temperature 0.2 (as sent by the applications), max_completion_tokens 512,
  parallel_tool_calls true, streaming as sent by the application. gateway19.py = the Phase 18 arm C gateway behind capture point B, with one
  addition that touches no request or response (counters kept on disk so that caps survive a restart). The snapshot actually served is read from
  every API response. Engine slots, engine seed and chat template do not apply to a hosted model.
- Observation: C client-application, B application-model and both MCP destinations; one host clock for C and B within a batch (tolerance 50 ms);
  result time and stream-end time kept distinct (as in Studies 6 and 9).
- Every batch is run once. No selection by number of proposals, groups, success, overlap or result. Errors, timeouts, no-call requests, extra calls
  and spontaneous retries are kept. No batch is replaced. Absence of grouping is an informative result and collection continues, unless a technical
  or budget impediment stops it. Batches started before a stop keep their outcome.
- Machines: 4 (Chat UI blocks 1-5, Chat UI blocks 6-10, Flowise blocks 1-5, Flowise blocks 6-10), each running its batches in manifest order.
  The randomised order within blocks therefore holds within each application; the two applications run on separate machines in parallel.

## Predictions (label-free) and sealing
Rules of Studies 6 and 9 unchanged, no retraining: lib/rules.py, lib/rules13.py, lib/brute13.py (hashes equal to Study 6); predict.py and score.py are
the Phase 18 copies. Compared policies: sequential consensus, strict consensus, ranking forced and ranking with the Study 2 threshold
(0.6436477831884986 s^2, hash checked) - both rankings on exactly the admissible histories of strict; where strict has no admissible history the
ranking emits nothing (checked in abstention.csv: links_emitted_outside_model must be 0). No new threshold, no adaptation for GPT.
The predictor reads only raw_B, raw_C and adapter_C from copies under opaque names that carry only the application code. It never reads hooks,
private maps, labels, cost logs, manifest order, the expected product, or the fact that a request should produce two calls.
All predictions are written with SHA-256 and UTC time (pred/HASHES_predictions.sha256, pred/SEALED_AT.txt) BEFORE the reference is built.

## Reference
The two routes of Study 6 (frozen phase11/reference11.py, unchanged): the application-side hook register (asynchronous context shared by the
request handler) and the socket route (local port of each outgoing MCP connection matched to the server-side register). A call is "strong" when both
agree, "weak" with one route, "conflict" when they disagree, "none" otherwise. Reconciliation per batch: received by servers, captured, missing,
duplicate, corroborated, weak, conflicting, without reference. Dependence on the shared asynchronous context is described per application in RESULTS.md.

## Task completion for independent operations (tasks19.py; fixed here; uses no attribution)
Canonical operations for product P: lookup_price(product_id=P) and get_product_specs(product_id=P) (tool-name suffix; argument compared after
strip/upper). Valid result: captured, not an error, and its text contains "price of P:" or "specifications of P:" respectively.
Per request, over its strongly referenced calls: exact_two (exactly two calls, one per operation, both valid); both_plus_extra (both operations valid
plus further calls: retries, duplicates, other tools); incomplete (an operation without valid result; includes requests with no call);
unverifiable (an incomplete request in a batch where some call lacks a strong reference). Client-side errors are reported separately.
The quality of the final natural-language answer is not assessed. The old field for dependent sequences is not used as a success measure.

## Analysis (fixed)
Primary, per application: all strongly referenced calls of all started batches, N stated. Delta = 100 x (correct_strict - correct_sequential) / N,
with the wrong links of both rules beside it; "not assessable" if N = 0. 95% percentile interval from 10,000 paired resamples of whole batches
within application and concurrency (frozen scorer, seed 31091), ratio recomputed on the totals of each resample. Both applications are reported
whatever the sign. No paired comparison with Qwen or Phase 18. Joint totals are descriptive.
Per method: correct, wrong, ambiguous, inconsistent, inapplicable, missing evidence, other abstentions (disjoint, sum N; the algorithms' own
classification). Coverage = (correct + wrong) / N; risk = wrong / (correct + wrong), undefined without decisions. With zero wrong links and B batches
holding at least one decision: one-sided 95% upper bound 1 - 0.05^(1/B) for the share of batches with a wrong link, under the stated assumptions of
independent batches and a common risk; never computed on calls.
Secondary (analysis19.py): task completion classes x application (requests, corroborated calls, correct and wrong per policy, links gained and lost
by strict, gain isolated on exact_two, requests with all calls correct and with a wrong link, with both denominators; requests without calls or with
incomplete reference are not counted as successes); mechanism (replies with several proposals, groups returned completely in one continuation,
partial or missing returns, reused identifiers, serial or overlapping MCP sends, completion x complete group, links gained inside vs outside requests
holding a complete group - co-occurrence only, no causal claim); abstention (what the two rankings add on strict-ambiguous calls, changes to
decisions already made, calls outside the model; "not assessable" without ambiguous calls); concurrency (2 vs 4, actual overlap, batches planned,
started, completed, failed, with a decision, without assessable calls); every wrong link of any policy kept with a private diagnosis and an
anonymised summary.

## Cost and stop rules
costs.csv. Caps for the whole collection: 800 API model requests and 8 USD, enforced by the gateways as per-machine caps that sum to the totals
(200 requests each; 3 USD on each Chat UI machine, 1 USD on each Flowise machine). A gateway at its cap answers 429 and logs the refusal: the batch in
progress keeps its outcome and later batches of that machine are not started by hand. Where streaming carries no token usage the cost is an explicit
upper bound from byte counts. Only synthetic laboratory prompts and laboratory tool definitions reach the provider; no key in files (the network
proxy injects it); no historical data, log or private identifier is sent. No paid test prompt before collection.
Stop before collection if the snapshot, an application or a reference route is unavailable; no substitute model or environment.

## Deviations
Any problem goes to deviations.md. A defect that needs a correction keeps the original result; the corrected analysis is shown separately as an
offline sensitivity, without repeating batches. No sample extension, no other model, no further experiment after delivery.
