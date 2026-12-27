# Phase 14 protocol - prospective validation of sequential, strict and echo consensus (local freeze, no public preregistration)

Question. On traffic never seen, does admitting several tool proposals in one model turn attribute more calls without wrong
links? Contribution of strict over sequential consensus, and of echo over strict, on the same traffic, loader and reference.
Historical context only (never pooled, no target): Study 4 sequential 148/468; retrospective strict 289, echo 377;
thresholded ranking 6 wrong links per variant.

Design (manifest14.csv, seed 14002). 3 applications (AnythingLLM 1.21.0, Chat UI cac5329, Flowise 3.1.4, images of 12B) x
2 or 4 concurrent requests in one conversation with a common start x 2 or 3 requested dependent steps x 5 blocks = 60
batches, 20 per application, 180 tasks, 450 nominal calls. Block seeds 503, 509, 521, 523, 541 (unused before). Records
EXP-1130..1189 (in the Phase 11 fixture, never used). Two new formulations per length, balanced; same text and record
inside a batch. Steps: supplier of the record (lookup_supplier) -> catalogue search with the returned supplier name
(search_products) -> for three steps, availability of the first item found (lookup_product). The wording does not reveal
intermediate answers and does not ask for joint or separate proposals. Order: per application, block by block, the four
cells of a block in random order. Everything else as Study 4: Qwen2.5-3B-Instruct Q4_K_M, llama.cpp on CPU, 4 slots,
temperature 0.2, fixed 2 s tool delay, time-outs, reset and fresh conversation per batch, tool prefixes; runner
phase12/run12.py and laboratory phase11/work unchanged (FROZEN11 a2de2285..., FROZEN12 c91f1031...).
Machines: six cloud machines of one type, two per application: blocks 1-3 on one, blocks 4-5 on the other. Machine is
confounded with application and block group. One batch at a time per machine. One technical smoke per machine
(manifest14_smoke.csv, other records, seed 991), never scored. No batch is repeated, replaced or added. Three consecutive
technical failures suspend the machine. Interrupted or failed batches stay in the accounting.

Observation. mitmproxy at C and at B (model, MCP 9700 and 9710). Predictors read raw_B, raw_C, adapter_C only, from copies
under random names (predict14.py). Rules: lib/rules.py (Phase 11, byte-identical), lib/rules13.py and lib/brute13.py
(Phase 13, byte-identical). Interface adaptation only: predict14.py = phase13/predict13.py plus the single-call and
model-timing controls of Phase 12 and a label-free turn table; parity with the sealed predictions of Phases 12 and 13
verified before the freeze (identical decisions, candidates and margins on the 475 calls of Study 4).
  sequential: phase 12B criterion, one proposal per model reply.
  strict: several proposals if one follow-up returns all and only their identifiers; one slot per returned proposal.
  echo: also a non-empty proper subset if the echoed assistant message lists exactly the returned identifiers.
  Exclusions, outcome categories and priorities as in Phase 13 (identifier reuse, several follow-ups, results of several
  turns in one request, partial return without matching echo -> inapplicable; call without parseable result -> group
  missing; no perfect matching -> inconsistent). No recovery heuristic. Same rule for all applications.
  Ranking on each of the three sets of histories: forced, and with the Study 2 threshold read at full precision from
  phase12/calibration/threshold.json (assign iff margin >= threshold). No recalibration. Secondary: single-call, model timing.
Order: collect -> ingest with hash check -> predictions for every observed call -> SHA-256 -> reference -> scoring.

Reference (phase11/reference11.py, unchanged): route 1 = order of HTTP requests per local port against the proxy flow
order, with the application hook's inbound request; route 2 = MCP session + JSON-RPC identifier in the hook's send and
serialisation records. Both rely on the application's asynchronous context. strong = both agree (scored); weak, conflict,
none are counted and excluded from N. The requested sequence is never used as evidence of the executed one.
Echo audit (score14.py): for every multi-proposal reply with a partial return, the private hook's tool sends of the owning
request are compared with the proposals returned in that request's replies: an omitted proposal is "not_sent" when the
sends are fully explained by returned proposals, "sent_despite_omission" when an unexplained send matches its name and
arguments, "indeterminate" when the owner cannot be established. Any sent_despite_omission is reported.

Analysis (score14.py). Primary: all 60 batches, N = all observed calls with strong reference, the same for every method, no
filter on call pattern, applicability or task success. Disjoint categories summing to N: correct, wrong, ambiguous,
threshold_abstention, inapplicable, missing, inconsistent, failure. correct C/N, coverage (C+W)/N, wrong W/N, risk W/(C+W)
(NA when 0). Paired differences strict - sequential and echo - strict in points of N for correct, coverage and wrong;
per-call gains, losses, recipient changes, new errors; every error inspected after scoring. 95% percentile intervals from
10,000 paired resamples of whole batches within application x concurrency x steps, seed 14091, ratios recomputed on totals.
Batches with a decision and with an error; with zero errors, 1 - 0.05^(1/B) under independence of batches (not a per-call
guarantee). Ranking: decisions added, correct, wrong, consensus links lost, on the same histories. No threshold chosen a
posteriori. Secondary: by application, 2/4 tasks, 2/3 steps; calls in groups inapplicable to sequential because of
multi-proposal replies; calls that only echo makes applicable; multi-proposal turns, complete and partial returns; slot
uncertain with unique request; residual ambiguity; of 180 tasks, those realising the expected sequence (exact tools in
order, each later send after the previous result and a model request, private timeline) and those also fully attributed.
Where no opportunity exists: "not evaluable". Null or unfavourable results are reported in full.
After the freeze: no change to prompts, rules, threshold or loader; any deviation in deviations.md with both values.
