# Phase 12 protocol (local freeze, no public preregistration)

Environment: the Study 3 laboratory, unchanged (phase11/work, FROZEN11.json a2de2285...): AnythingLLM 1.21.0, Chat UI cac5329,
Flowise 3.1.4; Qwen2.5-3B-Instruct Q4_K_M, llama.cpp on CPU, 4 slots, temperature 0.2; mitmproxy at C and B (model, MCP 9700 and
9710); synthetic records; read-only tools; no external service. One application per machine, one batch at a time, fresh
application state and conversation(s) per batch. Decision functions: phase11/lib/rules.py and predict11.py, unchanged.
Reference: phase11/reference11.py (two routes sharing the application's asynchronous context; only "strong" labels are scored).
Order for new data: collect -> blind predictions on randomised copies -> SHA-256 -> reference -> scoring.
No batch is repeated or replaced. Three consecutive technical failures suspend the arm on that machine. Smokes are never scored.

## 12A (offline) - see calibration/PLAN.md. Threshold file calibration/threshold.json is sealed and applied unchanged to 12B, 12C.

## 12B - multi-step requests (prospective)
manifest12B.csv: 3 applications x tasks {2,4} x requested calls {2,3} x 5 blocks = 60 batches, 180 tasks. Shared conversation,
common start, fixed 2 s tool delay. Block seeds 401, 409, 419, 421, 431. Records EXP-1000..1059 (present in the Phase 11 fixture,
never used). Same record and text for all tasks of a batch. Two formulations per length, order randomised (seed 12002).
Task (changed before the freeze, deviations D1): supplier of the record (lookup_supplier) -> catalogue search with the supplier's
name (search_products) -> for three calls, availability of the first product found (lookup_product). The driver sends one user
request per task and never forces a call.
Primary outcome: outcome of sequential consensus on every corroborated call of the 60 batches (no filter on compliance);
paired difference in correct/N and wrong/N against the single-call rule. Key comparison: calibrated and forced ranking on the
same histories. Also model timing. By application, tasks and requested length.
Secondary (private hook timeline per request: M model request, T tool send, r result decoded): calls per task (0,1,2,3,4+),
parallel sends (two sends with no model request between), visible chain (every later send preceded by the previous result and
a model request), expected sequence realised (exact tools in order, chained), tasks with all observed calls correct, share of
the 180 tasks that realise the sequence with every call correct. A task without calls is not a success.
Tracing adaptations: produced by predict11.py as a by-product; their call graph has one tool call per request, so they are
reported apart as not designed for this workload, not compared.

## 12C - reactive participant with paired control
manifest12C.csv: 3 applications x {shared, separate conversations} x 5 blocks = 30 pairs = 60 batches, 240 tasks; one new record
per pair (EXP-1100..1129); block seeds 433, 439, 443, 449, 457; seed 12003 for pair order, delays, derangement, member order.
Roles (private driver labels, client12.py): p_context and o_context start when the batch opens (same text); focal starts after
the planned focal delay; p_copy is the participant's single copy of the focal text. One availability lookup per request.
The two members of a pair share application, record, texts, model seed, configuration and the schedule of the three base
clients, and run consecutively in randomised order (5 pairs control-first, 5 adaptive-first per application).
Time unit (deviations D2): T = 70 s AnythingLLM, 31 s Chat UI, 54 s Flowise (median time to the first client-visible response
content with two concurrent tasks, Study 3). Focal delays {0.25, 0.75, 1.25, 1.75, 2.25} x T, permuted over the blocks of each
application x conversation stratum. Control: copy at a derangement of those delays + 0.20 s, open loop. Adaptive: on the local
signal of the actual focal start, send 0.20 s later if the participant's context request has already shown response content
("available"); otherwise wait for it at most 1 x T ("event" / "timeout") and send 0.20 s later. First response content:
AnythingLLM and Flowise = complete HTTP response (non-streaming API, as in Study 3); Chat UI = first stream line of type tool,
finalAnswer or non-empty token. The policy reads nothing else and is never updated.
Outcomes, paired: pairs with a focal call attributed to another task; pairs with another task's call attributed to the focal
task; both directions, by role of the other task (p_copy, p_context, o_context), same participant vs other participant;
coverage on focal calls, abstentions, wrong links and risk for consensus, forced and calibrated ranking; branch taken, actual
offsets, overlap, groups. Pairs without overlap stay in the totals; the overlapped subset is shown apart. Missing calls, tasks
without call, insufficient reference and non-evaluable pairs are reported per arm and are not counted as absence of error.

## Statistics
Disjoint categories per method: correct, wrong, ambiguous, inapplicable, inconsistent, missing, threshold_abstention (sum = N).
coverage (C+W)/N, correct C/N, wrong W/N, risk W/(C+W) (NA if 0). Extra links of a ranking over consensus: W_extra/extra.
Bootstrap: 10,000 paired resamples, seed 12091; 12A/12B whole batches within design strata (12B: application x tasks x length);
12C whole pairs within application x conversation. Percentile 95% intervals, ratios recomputed per replicate, undefined
replicates counted. With zero wrong links: one-sided 95% bound 1 - 0.05^(1/b) over batches with a decision (binomial assumption;
12C per arm). Intervals describe these workloads only.
