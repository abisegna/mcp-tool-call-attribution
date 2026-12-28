# replica_models_followup - results (28 December 2026)

Follow-up planned after the screening of replica_strict; Studies 1-8, earlier collections, rules and public repository untouched.
Protocol, manifests, analyses and admission criteria frozen 2026-12-28T16:54:55Z before any new data (FROZEN.json).
Study 6 rebuilt offline first: 3,808 prediction rows and frozen tables identical (469 strongly referenced, 252 sequential,
374 strict, 0 wrong). Nothing below is pooled with Studies 6 or 7 or across arms. "n.d." = zero denominator.

## A. Qwen2.5-7B-Instruct (Q4_K_M), original manifest of 60 batches - all 60 started and completed once, none repeated or excluded
Predictions sealed 17:42:07Z before the reference was built. 180 requests; 444 calls captured: 439 strongly referenced, 5 weak
(Chat UI), 0 without reference, 0 in conflict. No request without calls. No wrong attribution by either rule in any application.

| | Chat UI (PRIMARY) | AnythingLLM (control) | Flowise (control) | All 60 (descriptive) |
|---|---|---|---|---|
| Batches planned / started / completed | 20 / 20 / 20 | 20 / 20 / 20 | 20 / 20 / 20 | 60 / 60 / 60 |
| Requests (client errors) | 60 (0) | 60 (8) | 60 (0) | 180 (8) |
| Requests completing the expected sequence | 12 | 53 | 52 | 117 |
| Calls strongly referenced (weak) | 146 (5) | 143 (0) | 150 (0) | 439 (5) |
| Replies with several proposals / with proposals | 48 / 91 | 17 / 143 | 6 / 144 | 71 / 378 |
| Complete returns / replies with several proposals | 48 / 48 | 0 / 17 (all partial) | 6 / 6 | 54 / 71 |
| Strict correct (coverage) | 144 (98.6%) | 76 (53.1%) | 114 (76.0%) | 334 (76.1%) |
| Sequential correct (coverage) | 24 (16.4%) | 76 (53.1%) | 102 (68.0%) | 202 (46.0%) |
| Wrong, strict / sequential (risk) | 0 / 0 (0%) | 0 / 0 (0%) | 0 / 0 (0%) | 0 / 0 (0%) |
| Strict: ambiguous / inapplicable / missing / inconsistent | 2 / 0 / 0 / 0 | 21 / 46 / 0 / 0 | 36 / 0 / 0 / 0 | 59 / 46 / 0 / 0 |
| Sequential: ambiguous / inapplicable | 0 / 122 | 21 / 46 | 32 / 16 | 53 / 184 |
| **Strict - sequential, points of N (95% interval)** | **+82.2 (68.0 to 94.8)** | 0.0 (0.0 to 0.0, degenerate) | +8.0 (0.0 to 18.7) | +30.1 (24.0 to 36.1) |
| Batches with a strict decision | 20 | 13 | 20 | 53 |
| Requests with every call correct, strict / sequential | 54 / 12 | 25 / 25 | 41 / 35 | 120 / 72 |
| Requests with expected sequence AND every call correct (strict) | 12 | 24 | 37 | 73 |

Primary outcome (fixed before the data): in Chat UI strict consensus attributed 144 of 146 strongly referenced calls and
sequential consensus 24, a difference of 82.2 percentage points (paired batch bootstrap inside concurrency x steps, 10,000
resamples, seed 27091: 68.0 to 94.8), with no wrong attribution in 20 deciding batches (one-sided 95% bound per deciding batch
13.9%, post hoc). Three things kept apart: (i) task completion was poor - 12 of 60 requests followed the expected sequence, none
of the 30 with three steps, because the model proposed the dependent steps together; (ii) the mechanism was present - 48 of 91
replies carried several proposals, all 48 returned completely, sent overlapping; (iii) attribution was correct for 144 calls.
Controls: AnythingLLM returned partial results for all 17 grouped replies, so both rules decide the same calls; Flowise produced
6 grouped replies (all complete), giving +8.0 points with an interval that includes zero. They are not in the primary comparison
because the screening had shown one proposal per reply there; they show that the gain does not transfer by default.
Ranking on the 59 calls left ambiguous by strict (all 60 batches): forced 29 correct and 30 wrong; Study 2 threshold 59 abstentions.
Limits: 20 batches in four cells of five; one model of the same family as Study 6; the primary application was chosen on a
technical screening in which the original two-application criterion had failed; conversation, wording and tools as Study 6.

## Flowise mechanism (flowise_mechanism.csv, flowise_examples.md; label-free)
| Source | Batches | Replies with proposals | One proposal | Several | Complete / partial / none / split | Proposals | Tool sends | Reused identifiers | Unreadable |
|---|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B, six earlier checks | 2 | 10 | 10 | 0 | n.d. | 10 | 10 | 0 | 0 |
| Qwen2.5-7B, Arm A | 20 | 144 | 138 | 6 | 6 / 0 / 0 / 0 | 150 | 150 | 0 | 0 |
| Llama 3.2 3B, screening | 2 | 18 | 18 | 0 | n.d. | 18 | 16 | 0 | 0 |
Observed cause: with these models Flowise receives one proposal per model reply and executes the steps one after the other
(model request, one proposal, one call, result, next model request). Where several proposals did occur (6 replies) every result
returned together and every proposal was sent; no identifier was reused and no message was unreadable. Two anonymised event
orders per source are in flowise_examples.md.

## B. One further model - Llama 3.2 3B Instruct (Meta, Q4_K_M): both pairs excluded at screening, no batch collected
| Pair | Checks | Client errors | Calls (strong / weak) | Requests completing the sequence | Replies with several proposals / with proposals | Admitted |
|---|---|---|---|---|---|---|
| Llama 3.2 3B x Chat UI | 2 | 0 of 4 | 35 (33 / 2) | 0 of 4 | 0 / 35 | no (criteria 2 and 3) |
| Llama 3.2 3B x Flowise | 2 | 2 of 4 | 16 (16 / 0) | 2 of 4 | 0 / 18 | no (criterion 3) |
The model was fixed before any test (reason, version and source in protocol.md). It never proposed more than one call per reply.
The result concerns the complete configuration: the vendor documents several calls per reply; the engine keeps them disabled
unless the client requests them, and the applications do not. No other model was tried. The gain of strict over sequential
consensus with a model outside the Qwen family remains untested.

## Model x application summary (model_app.csv has every numerator and denominator, screening and collection apart)
| Model x application | Phase | Replies with several proposals | Complete returns | Strict - sequential |
|---|---|---|---|---|
| Qwen2.5-7B x Chat UI | screening (2 checks) | 2 / 6 | 2 / 2 | n.d. (not an outcome) |
| Qwen2.5-7B x Chat UI | collection (20) | 48 / 91 | 48 / 48 | +82.2 points (68.0 to 94.8) |
| Qwen2.5-7B x AnythingLLM | collection (20) | 17 / 143 | 0 / 17 | 0.0 |
| Qwen2.5-7B x Flowise | collection (20) | 6 / 144 | 6 / 6 | +8.0 (0.0 to 18.7) |
| Llama 3.2 3B x Chat UI | screening (2) | 0 / 35 | n.d. | no collection |
| Llama 3.2 3B x Flowise | screening (2) | 0 / 18 | n.d. | no collection |
A pair that passes a screening is not a replication; a complete group alone does not prove a gain (Flowise: 6 groups, +8.0).

## Origin of the "30-70 s to first content" figure (timing.csv; pre-existing Study 3 data only, post hoc)
The values 70 s (AnythingLLM), 31 s (Chat UI), 54 s (Flowise) are stated in phase12/protocol.md as "median time to the first
client-visible response content with two concurrent tasks, Study 3"; no derivation script was archived. Recomputed from the
Study 3 main arm, fault-free batches with two concurrent requests (start: client request sent):
| Application | Batches / requests | First response byte, median (IQR) | Completion of the response | First tool proposal in the batch | Batch duration | Stated |
|---|---|---|---|---|---|---|
| AnythingLLM | 12 / 24 | 71.2 s (70.0-73.0) | 71.2 s | 32.2 s | 71.3 s | 70 s |
| Chat UI | 13 / 26 | 0.1 s (0.1-0.1) | 65.9 s (60.9-71.0) | 31.2 s (27.7-34.8) | 65.9 s | 31 s |
| Flowise | 12 / 24 | 53.4 s (48.0-55.0) | 53.4 s | 25.0 s | 53.6 s | 54 s |
Verified: 70 s and 54 s match, but for AnythingLLM and Flowise the response is not streamed, so "first content" is the complete
response. Not verified as worded: for Chat UI the stream opens after 0.1 s (keep-alive every second); 31 s matches the first
tool proposal (31.2 s), i.e. the first substantive event, not the first byte. Suggested wording: "the median time to the first
substantive response event (complete response in AnythingLLM and Flowise, first tool update in Chat UI)".

## What stands, what is untested
Stands: with a second, larger model of the Qwen family the gain of strict over sequential consensus reappears in the application
that returns complete groups (Chat UI, +82.2 points, 0 wrong) and is absent or small in the two controls; 0 wrong attributions
in 334 strict decisions over 53 deciding batches.
Untested: a model of another family (four non-Qwen models examined: Granite 4.0 H Tiny, Mistral 7B v0.3, Mistral Nemo, Llama 3.2 3B
excluded or descriptive); other engines or client settings that enable multiple calls.
