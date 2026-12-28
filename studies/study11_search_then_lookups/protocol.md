# Phase 20 protocol - GPT-5.4 mini on mixed workflows with a real dependency (fixed before any inference)

Status: internal freeze (FROZEN20.json: local commit, UTC time, SHA-256). Not a public preregistration. Earlier phases are read-only; nothing of
them is re-run, re-predicted or re-scored. No change to manuscript, Overleaf or GitHub; nothing is published.

## Question
Does strict consensus add correct attributions over sequential consensus when the model must first obtain an unknown datum and can then propose two
independent operations that use it? Does the gain remain on correctly executed requests, and how many wrong links does each policy produce?

## Origin of the design (declared)
Phase 18 (screening): GPT-5.4 mini completed dependent sequences without grouping. Phase 19: a gain on two independent operations. This workload was
chosen in the light of both. The three samples stay separate: no pooled or paired estimate across phases. A null result, a loss or a wrong link are
results to be delivered.

## Workflow
Prompt (only the supplier varies between batches):
"Find the first product listed in the catalogue for {supplier_name}. What is its unit price and what are its technical specifications?"
1. search_products with the supplier; the real schema of Phase 19 is kept: every catalogue tool takes one string field named product_id, so the search
   text travels in product_id. 2. P = first product of the returned list; only the search result reveals P. 3. lookup_price(product_id=P) and
get_product_specs(product_id=P): both depend on the search, neither on the other, any order. No instruction about turns, tool names, grouping or
parallelism; no forced tool; no change to system prompts. A correct sequence in three separate replies is an operational success.

## Catalogue correction (catalogue/, catalogue_diff.patch, catalogue_checks.csv)
The installed tools7.py (verified: sha256 0faab887...) answers every search with the constant list "EXP-001, EXP-002". Phase 20 uses a dedicated
copy, catalogue/tools20.py, whose only change is that search_products depends on the supplier; tool names, the single argument, the MCP schemas, the
answer format ("products matching <query>: A, B"), delays and all other tools are unchanged. It is put in place by catalogue/sitecustomize.py, active
only in processes started by run20.py: the unchanged catalogue server then resolves its helper module to the copy. No installed file, old
installation or predictor is modified. 40 new synthetic suppliers, one per batch, each with an ordered list of two distinct valid products; 80
identifiers EXP-dddd drawn without repetition among numbers never used in an earlier manifest and assigned at random; the two products of a supplier
differ in price or specifications. The map is private (private/supplier_map.json, never committed); its SHA-256 is in catalogue_fingerprint.txt.
Normalisation of the query: lower case, outer quotes and final punctuation removed, whitespace collapsed; a query matches when it equals the supplier
name or contains it as a whole phrase and no other supplier's name. Anything else: "products matching <query>: no products found" - no universal list.
All requests of a batch get the same list in the same order. Every batch starts from an empty conversation; no cache.
Offline checks on all 40 records (catalogue_checks.csv): first product differs for every supplier; stable answer; valid price and specifications for
first and second product; P absent from prompt, tool descriptions and instructions; the unchanged server, started with the adapter, returned the
supplier's list. During collection every machine re-checks the adapter before the first batch and stops if the dependency is not real. After
collection the classifier checks, in the messages actually sent, that P does not appear in any model context that holds no tool result yet;
violations are flagged and kept.

## Design
Chat UI (sha-cac5329) and Flowise 3.1.4 x {2, 4} simultaneous requests x 10 blocks = 40 batches, 120 requests, 360 intended operations. Cell order
randomised within block before collection (design seed 32002, a seed of the design only). 40 new batch identifiers mix-<APP>-n<k>-b<block>.
Barrier start, one new shared conversation per batch, same text and supplier for all concurrent requests, MCP delay 2 s and waits as in Phase 19.
Same images and configuration as Phase 19; gateway20.py is byte-identical to the Phase 19 gateway (on-disk cap counters); gpt-5.4-mini-2026-03-17
through Chat Completions, temperature 0.2, max_completion_tokens 512, parallel_tool_calls true, streaming as sent by the application; snapshot checked
in every response. Observation C (client-application) and B (application-model and both MCP destinations, ports 9700 and 9710); one host clock per
batch (tolerance 50 ms); result time and stream-end time kept apart.
Machines (frozen assignment): Chat UI blocks 1-5; Chat UI blocks 6-10; Flowise blocks 1-5; Flowise blocks 6-10. Each machine runs its batches in
manifest order, so the randomised order applies within application and machine.
Each batch is started once. Errors, timeouts, missing sends, requests without tools, spontaneous retries, cases without groups and incomplete
records are kept; nothing is replaced. If groups do not appear, collection continues to the planned sample unless a technical or budget limit stops
it; batches never started and batches started are then reported apart.

## Blind attribution and reference
Rules of Studies 6, 9 and Phase 19 unchanged (hashes of lib/rules.py, rules13.py, brute13.py equal to Study 6; predict.py and score.py equal to
Phase 19 apart from the library path). Policies: sequential consensus, strict consensus, forced ranking, ranking with the Study 2 threshold
(0.6436477831884986 s^2, read from the original file, hash checked). The rankings work on strict's histories and emit nothing without an admissible
history (checked: links_emitted_outside_model = 0). No recalibration, no rule added for this workload.
The predictor reads only raw_B, raw_C and adapter_C in copies with opaque names carrying the application code. It does not know the supplier-product
map, the expected flow, the number of calls, labels, hooks, private ports, the manifest or cost logs.
Predictions are sealed with SHA-256 and UTC time before the reference is built, before the task classification and before scoring.
Reference: the two routes of Phase 19 (frozen phase11/reference11.py): application hook register (asynchronous request context) and socket route
(local port of each outgoing MCP connection against the server register). They share the capture of B and the host clock; they do not share the
ownership signal. Calls are corroborated (strong), weak, conflicting or without reference; per batch: server register, capture, predictions,
duplicates, missing calls. Request-level dependency uses the reference side only: hook ownership of each model exchange and native tool-call
identifiers inside the request's own message thread; never the global time order, never a method's verdict.

## Task classifier (tasks20.py; frozen; fixtures in fixtures/)
Events kept distinct: search correct; dependency respected; reads correct; grouping of the two reads (same reply after the search; complete, partial
or no return in the next exchange; serial or overlapping MCP sends). Classes in priority order: unverifiable; exact_mixed; valid_with_extras;
invalid_or_incomplete (no_calls, search_missing, search_wrong, early_proposal, wrong_product with flag second_item, invalid_result, missing_step).
Full definitions in the header of tasks20.py. Client-side errors are reported apart. The natural-language answer is not assessed.

## Analysis (analysis20.py and the frozen scorer)
Primary, per application: N = all corroborated calls of all started batches. Delta = 100 x (correct_strict - correct_sequential) / N, with numerators,
N and wrong links of both rules. 95% percentile interval from 10,000 paired resamples of whole batches within application and concurrency, same draws
for the methods, ratio recomputed on totals; seed 32091. "Not assessable" if N = 0. Marginal intervals per application; any total is descriptive.
Per policy: correct, wrong, ambiguous, inconsistent, inapplicable, missing evidence, other abstentions (disjoint, sum N); coverage; risk (undefined
without decisions); with zero wrong links in B deciding batches the one-sided 95% bound 1 - 0.05^(1/B) under independence and common risk; none if B = 0.
Secondary: (1) exact_mixed requests only: links gained and lost, requests with all three calls attributed, both denominators; (2) call role (search
vs the two reads) within exact_mixed: N, correct, wrong, suspended per policy; requests with only the search, both reads, the whole chain attributed;
requests holding a group vs others; association only; (3) actual behaviour of sequential consensus when a group follows the first step, by role;
(4) rankings on strict-ambiguous calls only, with and without threshold, cases without admissible history and changes to existing decisions apart;
(5) quality by application and concurrency: batches planned, started, completed, failed, without references, with decisions; grouped proposals and
returns; arguments; reused identifiers; actual overlap; client errors; private diagnosis and anonymised summary of every wrong link.

## Budget and stop rules
costs.csv. Caps for the whole collection, to be approved by the owner before any API use: 800 API model requests and 8 USD, enforced as per-machine
caps that sum to the totals (200 requests each; 3 USD per Chat UI machine, 1 USD per Flowise machine), retries included, counters persistent.
Where streaming gives no usage the cost is an upper bound from byte counts. Only synthetic prompts, tool definitions and synthetic results reach the
provider; no key in files. No paid test prompt. Stop before collection if snapshot, applications, reference, visibility of B or the catalogue
dependency is missing; no substitute simulation.

## Deviations
Recorded in deviations.md. The frozen analysis is preserved; any correction is offline and shown apart; no batch is repeated; no criterion changes
during collection. No sample increase or further experiment after delivery.
