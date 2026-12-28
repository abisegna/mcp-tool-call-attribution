# Phase 16 protocol - prospective validation of strict consensus with a second model (local freeze, no public preregistration)

Question. With a model of another family, does strict consensus attribute more calls than sequential consensus when the
model proposes several calls in one turn, with how many wrong links, and how often does that opportunity exist?
Reference study: Study 6 (Phase 14, Qwen2.5-3B-Instruct): 476 calls, 469 scored, strict 374 correct, sequential 252.
Historical figures, no target. Never pooled with this phase, never treated as paired.

Model. Mistral Nemo Instruct 2407 (12B), GGUF Q4_K_M, 7,477,207,872 bytes, SHA-256
3fd3b27ec12a4e53bc76df42eefadfdcda5ee278b1ce06882f2cfa37672aa5cc, model id M4 added in memory by run16.py. Same engine
build and command line as Phase 14, 4 slots, temperature 0.2, CPU. No wrapper, no special prompt, no change of the
traffic. Third model screened: Granite 4.0 H Tiny never grouped proposals and Mistral 7B v0.3 never called a tool
(feasibility_result.md). Nemo did NOT meet the admission gate either: it grouped proposals in Chat UI only, made one
call per request in AnythingLLM, and Flowise failed at the first follow-up (the engine rejects the tool-call
identifiers the model's template requires). On 28 December 2026 the author decided to run the complete 60-batch design
anyway, with every unfavourable outcome kept. This study is therefore a prospective description of strict consensus
with a second model on a design that is known in advance to fail in one application; it is not a confirmation that the
model was admitted for. Expected before collection and stated here: Flowise batches end with client errors and at most
one call per request; the primary quantities remain over all 60 batches, with the per-application table mandatory.

Design (manifest16.csv, seed 16002; generator = the Phase 14 generator with the model id, seeds and records changed).
3 applications (AnythingLLM 1.21.0, Chat UI cac5329, Flowise 3.1.4, images of Study 6) x 2 or 4 concurrent requests in one
conversation with a common start x 2 or 3 requested dependent steps x 5 blocks = 60 batches, 20 per application, 180
tasks, 450 nominal calls. Block seeds 601, 607, 613, 617, 619. Records EXP-1060..1099 and EXP-1193..1212 (never used).
The two formulations per length of Study 6, balanced by the same procedure; same text and record inside a batch. Steps:
supplier of the record -> catalogue search with the returned supplier name -> for three steps, availability of the first
item. The wording reveals no intermediate answer and does not ask for joint or separate proposals. Order: per
application, block by block, the four cells of a block in random order (saved in the manifest before collection).
Fixed 2 s tool delay, time-outs, reset and fresh conversation per batch, tool catalogue and prefixes as in Study 6;
runner phase12/run12.py and laboratory phase11/work unchanged (FROZEN11 a2de2285..., FROZEN12 c91f1031...).
Machines: six cloud machines of the Study 6 type, two per application: blocks 1-3 on one, blocks 4-5 on the other.
Machine is confounded with application and block group; flows of different machines are never mixed. One batch at a
time per machine. No separate start-up check: the machine verifies the frozen files and the hash of the weights. No batch is repeated, replaced or added; after a restart only
batches never started are run. Three consecutive technical failures suspend a machine. Interrupted or failed batches stay
in the accounting; application errors and collection defects are reported separately.
The number of calls and of multi-proposal replies is an outcome; no quota.

Observation. mitmproxy at C and at B (model, MCP 9700 and 9710), streaming events and time of the parseable result kept.
Predictors read raw_B, raw_C, adapter_C only, from copies under random names (predict16.py = phase14/predict14.py; diff
limited to the docstring and the lib path; decisions identical to the sealed Phase 14 predictions on its 60 batches).
Rules: lib/rules.py, lib/rules13.py, lib/brute13.py, byte-identical to Phase 14. Definitions, exclusions, outcome
categories, priorities, 50 ms tolerance, ranking cost and tie-breaks, single-call and model-timing controls: Phase 14.
Threshold: phase12/calibration/threshold.json at full precision (assign iff margin >= threshold), no recalibration.
Order: collect -> ingest with hash check -> predictions for every observed call, with abstentions, candidates and
margins -> SHA-256 and time -> reference -> scoring. With several archives, predictions are produced once, after the last
ingestion, and scoring starts only after they are sealed.

Reference (phase11/reference11.py, unchanged): route 1 = order of HTTP requests per local port against the proxy flow
order, with the application hook's inbound request; route 2 = MCP session + JSON-RPC identifier in the hook's send and
serialisation records. Both rely on the application's asynchronous context and are not independent. strong = both agree
(scored); weak, conflict, none are counted, excluded from N, and the decisions made on them are reported.

Analysis (score16.py = phase14/score14.py with bootstrap seed 16091). Primary, prospective: all 60 batches, N = all
observed calls with strong reference, the same for every method; paired gain 100 x (C_strict - C_sequential) / N, with W
for both, difference in W/N, coverage and risk. No filter on multi-proposal batches, expected sequences or applicable
groups. Disjoint categories summing to N: correct, wrong, ambiguous, threshold_abstention, inapplicable, missing,
inconsistent, failure. C/N, coverage (C+W)/N, risk W/(C+W), NA when the denominator is 0. 95% percentile intervals from
10,000 paired resamples of whole batches within application x concurrency x steps, ratios recomputed on totals. With
W = 0: 1 - 0.05^(1/b), b = batches with a scored decision, assuming independent batches with a common risk (no guarantee
of zero error). Reconciliation of every observed and received call and of the 180 tasks. Echo, the two rankings on the
three sets of histories, single-call and model timing: secondary.
Planned diagnostics (score16.py, analysis16.py, extra16.py): replies with proposals and with several proposals, tasks and
batches concerned, by application, concurrency and steps; joint proposal vs serial vs overlapping sends; complete,
partial, absent and several-follow-up returns; call-by-call transitions sequential -> strict -> echo with losses and
contradictions; ranking on the calls ambiguous for strict; tasks with every call correct and tasks that also followed
the requested sequence (tasks without calls or with incomplete reference never count as complete); gain by application
and with one application left out (descriptive); concentration of the gain in few batches; Study 6 side by side from its
archived tables. Every wrong link or violated assumption is documented with a minimal anonymised trace after scoring.
If no multi-proposal reply occurs in the 60 batches: "mechanism not exercised". If rare: the opportunities are counted.
No change of model, no extension of the sample, null or unfavourable results reported in full.
After the freeze: no change to prompts, rules, threshold or loader; any defect goes to deviations.md with the original
result kept and offline corrections labelled post hoc. No new batch to compensate.
