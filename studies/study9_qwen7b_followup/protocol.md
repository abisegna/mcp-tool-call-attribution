# replica_models_followup - protocol (written and frozen before any new data; local commit and SHA-256, not a public preregistration)

Date: 28 December 2026. Studies 1-8, the technical collections, the rules and the public repository are not modified.
Study 6 was rebuilt offline with the original versions before this protocol (checks/study6_reconstruction.txt): 3,808 prediction
rows and the frozen tables identical; 469 strongly referenced calls, 252 correct for sequential, 374 for strict, 0 wrong.

## Status of Arm A
replica_strict fixed, before its six technical checks, an admission criterion requiring complete groups in at least two
applications; Qwen2.5-7B-Instruct met it in one (Chat UI) and that study stopped (feasibility_plan.md, A/feasibility_result.md,
A/protocol_A.md, all kept unchanged with their dates). None of its 60 batches was ever started (no A/study folder; verified).
The present Arm A is a FOLLOW-UP PLANNED AFTER THAT SCREENING, at the authors' request. It does not rewrite or satisfy the
original criterion. Its primary analysis was chosen on the technical screening alone, before any new data.

## Common procedures (unchanged from Study 6)
Rules lib/rules.py, rules13.py, brute13.py (hashes of phase14/versions14.json); predictor predict.py and scorer score.py as in
replica_strict (scorer = phase14/score14.py with the bootstrap seed read from the environment); ranking threshold
0.6436477831884986 s^2 of Study 2; both MCP destinations loaded; capture at C and B with the model exchanges. The predictor
reads raw_B, raw_C and adapter_C under random unit names; hooks, registers, reference and names are hidden from it.
Predictions of each arm (for Arm B: of each admitted pair) are sealed and hashed before its reference is built
(phase11/reference11.py, two routes; strong = both agree; weak = one route; none). No tuning after screening.
Applications, images, engine, 4 slots, temperature 0.2, tool delay 2 s, shared conversation, simultaneous start, Study 6
wordings, time-outs: as Study 6 (versions.json). One system clock per batch (two proxies on one host); each worker records wall
clock at start and end, clock source and synchronisation status when available. Timestamping latency is not measured.

## Arm A - Qwen2.5-7B-Instruct (M5), original manifest A/manifest_A.csv (60 batches, 180 requests; seeds, order, records unchanged)
Primary analysis: the 20 Chat UI batches - the only application with complete groups in the screening. Known from the
screening and stated here: with three requested steps neither Chat UI request followed the expected sequence. Task completion,
presence of the mechanism and correct attribution are reported separately.
Transfer controls: the 20 AnythingLLM and the 20 Flowise batches, collected and reported in full; they are not in the primary
comparison because the screening showed one proposal per reply there, so strict and sequential consensus are expected to see
the same histories. A descriptive total over the 60 batches is also given. No batch is filtered after the fact by success,
number of calls, presence of groups or abstention.
Primary outcome per application: 100 x (strict correct - sequential correct) / N over all strongly referenced calls, including
calls in inapplicable groups; paired bootstrap of whole batches inside application x concurrency x steps, 10,000 resamples,
proportions recomputed on totals, seed 27091 (the scorer is run once on the 60 batches; the Chat UI row is its app scope).
With 20 batches in 4 cells of 5 the interval is coarse and may be degenerate; this is reported, not repaired.

## Arm B - one further model: Llama 3.2 3B Instruct (M6), fixed before any test
Meta, GGUF Q4_K_M, Docker Hub ai/llama3.2:3B-Q4_K_M, sha256 91651317..., 2,019,377,440 bytes, template sha256 5816fce1...
Reason: a family different from Qwen, Granite and Mistral; the vendor documents several tool calls in one reply for this
model ("The output supports multiple tool calls natively", meta-llama/llama-models, models/llama3_2/text_prompt_format.md),
whereas for Llama 3.1 it documents single calls only; the engine lists a native handler for Llama 3.2; local, free, fits CPU.
Stated before testing: the engine documents multiple calls as "supported on some models but disabled by default" unless the
client asks for them; the applications are not modified, so the result concerns the complete configuration
(model + quantisation + template + engine + application). No other model is tried, whatever the outcome.
Screening (B/manifest_B_screen.csv): Chat UI and Flowise, one check per requested length, two concurrent requests, records
EXP-2491..2494, seed 887, each run once, never in a sample; attribution outcomes are not computed or read for admission.
A model-application pair is admitted if, over its two checks: (1) capture and both reference routes work; (2) at least one
request completes the expected sequence; (3) at least one reply contains several proposals whose results all return together
in the next exchange. Whether (2) and (3) occur in the same request is also reported.
Each admitted pair: 20 new batches (B/manifest_B_V07.csv, B/manifest_B_V08.csv; design of Arm A; block seeds 859, 863, 877,
881, 883; records EXP-2401..2440), scored separately, bootstrap seed 28091. An excluded pair: counts and cause reported, no batch.
Several proposals in a reply are never called parallel execution. Passing the screening is not a replication of the gain.

## Faults and deviations
Every started batch stays in its sample with its outcome (completed, failed, zero calls, zero decisions). A started batch is
never rerun, replaced or duplicated. If a machine dies before starting some batches, those unstarted batches may be run once
on another machine; this is recorded as a deviation. Nothing is pooled with Studies 6 or 7 or between arms. Denominator zero
is written n.d. Anything not listed here is post hoc and labelled so.

## Analyses written before the data
model_app.py (table per model x application x phase), flowise_mechanism.py (label-free Flowise mechanism counts and anonymised
event orders, also on the six earlier screening traces), the scorer's own tables. The check of the "30-70 s to first content"
figure uses pre-existing data only and is independent of the new collections.
