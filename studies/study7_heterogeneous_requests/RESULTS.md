# replica_strict - results (mandate JISA v27.2, 28 December 2026)

Three separate parts; nothing is pooled with Study 6, with the Nemo study or between arms. All collections are new; no earlier
collection was re-run. Local resources, CPU, synthetic data, zero cost. Manuscript, Overleaf and public repository untouched.

## A. Replication with a second model (Qwen2.5-7B-Instruct): STOPPED at the admission checks - NOT TESTED
Plan and single candidate fixed before any test (feasibility_plan.md); six checks run once (../model_checks/qwen2.5_7b/feasibility_result.md,
../model_checks/qwen2.5_7b/feasibility_checks.csv). The model does the task (requests completing the expected sequence: Flowise 4 of 4, AnythingLLM 4 of
4, Chat UI 2 of 4; no client error; 30 of 30 calls strongly referenced), but a reply with several proposals and complete return
appeared in one application only (Chat UI with three steps, 2 replies); Flowise and AnythingLLM proposed one call per reply in
all 20 replies. Criterion 3 (at least two applications) not met, so the 60 batches were not run, as fixed in advance.
Consequence: whether the gain of strict over sequential consensus reappears with a second model remains untested. Four models
other than the Study 6 one have now been screened (Granite 4.0 H Tiny, Mistral 7B v0.3, Mistral Nemo, Qwen2.5-7B); none grouped
proposals in at least two of the three applications. Grouping is a property of the model-application pair.

## B. Heterogeneous requests with the Study 6 model (Qwen2.5-3B-Instruct): 36 new batches, 108 requests
Frozen 2026-12-28T14:04:26Z (FROZEN_B.json) before the first batch; all 36 batches completed once, none repeated or excluded,
no client error; predictions sealed 15:00:42Z before the reference was built. 277 calls captured, 273 strongly referenced
(4 weak, shown apart); no request without calls. Synthetic workload; one batch per cell: sub-groups are descriptive.

Frozen outcome, strongly referenced calls (coverage = (correct + wrong)/N; no rule made a wrong attribution, so risk = 0 wherever
a decision exists; "batches" = batches with at least one scored decision):

| Profile | N | Window + arguments, as frozen | Window + arguments, adapted* | Sequential | Strict | Strict - sequential | Strict - window+args* |
|---|---|---|---|---|---|---|---|
| H1 distinct products and suppliers | 88 | 0 | 35 (39.8%), 12 batches | 62 (70.5%), 9 | 69 (78.4%), 10 | +8.0 points | +38.6 |
| H2 distinct products, same supplier | 95 | 0 | 36 (37.9%), 12 | 51 (53.7%), 7 | 80 (84.2%), 10 | +30.5 | +46.3 |
| H3 same product, different wording | 90 | 0 | 0, 0 | 27 (30.0%), 5 | 57 (63.3%), 9 | +33.3 | +63.3 |
| All | 273 | 0 | 71 (26.0%), 24 | 140 (51.3%), 21 | 206 (75.5%), 29 | +24.2 | +49.5 |

Wrong attributions: 0 for every rule in every profile (strict: 0 of 206 in 29 deciding batches; one-sided 95% bound on a batch
with a wrong link 9.8%, assuming independent batches with a common risk).
* The historical rule as frozen recognises three-digit records only and abstains on every call (also on Study 6: 469 of 469).
The adapted variant (pattern widened, request text read from the raw client request) was defined after the freeze of Arm B and
before any Arm B data existed: a declared deviation, reported next to the frozen column.

Withheld by strict: 37 inapplicable (partial return), 26 without a captured result in the batch (all Chat UI), 4 ambiguous.
Ranking on the strict histories, on the 4 ambiguous calls: forced 4 correct, 0 wrong; Study 2 threshold 0 decided, 4 abstentions.
Strict and window-plus-arguments are complementary on few calls: strict only 146, window-plus-arguments only 11.

Per application (strict / sequential correct of N): H1 AnythingLLM 24/24 of 30, Chat UI 18/11 of 31, Flowise 27/27 of 27;
H2 AnythingLLM 17/17 of 32, Chat UI 30/30 of 30, Flowise 33/4 of 33; H3 AnythingLLM 9/9 of 29, Chat UI 18/18 of 31,
Flowise 30/0 of 30. The gain of strict over sequential comes from Flowise in H2 and H3 and from Chat UI in H1.

Requests (two different outcomes): completing the expected sequence 68 of 108 (H1 23, H2 24, H3 21 of 36); with every call
attributed correctly by strict 81 (H1 27, H2 30, H3 24), by sequential 57; both 56.
Replies: 251 with proposals, 22 with several (Flowise 14 complete; Chat UI 3 complete; AnythingLLM 5 partial).

Actual collisions (same server, tool and arguments inside a batch; B/results/collisions.csv), calls colliding of calls:
| Profile | Step 1 supplier | Step 2 search | Step 3 stock |
|---|---|---|---|
| H1 | 0 of 36 | 0 of 35 | 11 of 13 |
| H2 | 0 of 36 | 32 of 38 | 11 of 15 |
| H3 | 35 of 36 | 26 of 36 | 12 of 16 |
The design was realised at steps 1 and 2. Step 3 collides in every profile because the unchanged Study 6 search tool returns the
same list for any query (known and stated before collection).

Reading. Arguments alone identify the first step when products differ (H1, H2) and nothing when they coincide (H3) or at later
steps; strict consensus keeps most of its coverage in all three profiles and its advantage over sequential consensus is smallest
when requests are fully distinct (+8.0 points) and largest when they coincide (+33.3). The comparison with Study 6 (strict
79.7%, sequential 53.7%, 469 calls) is not paired and does not isolate the causal effect of heterogeneity.

## C. Offline checks
C1 (../study8_restarts/recount/c1_fault_bounds.csv, recomputed from live_fault_per_unit.csv, controls and pilot excluded): 240 fault batches; 234 with at
least one strongly referenced call, 0 with a wrong link, bound 1.3% (protocol quantity; V06 78, V07 80, V08 76); 27 with at
least one strict decision, 0 with a wrong link, bound 10.5% (post hoc, conditional on a decision; Flowise 26, AnythingLLM 1,
Chat UI 0). The values 234, 27, 26, 1.3% and 10.5% are confirmed. fault_injected is set on all 270 rows, controls included.
Bounds are per batch under independence and common risk, not per link.
C2 (../study8_restarts/recount/c2_clock.md): in Study 6 the C and B timestamps come from two mitmproxy processes on the same machine, hence one system
clock. No independent measurement of an offset exists or is needed; no correction applied. Artificial-offset tests do not
estimate a real offset. Not tested: capture points on different hosts.

## What stands, what is refuted, what is untested
Stands: strict consensus made no wrong attribution in a new sample (206 decisions, 29 batches); its gain over sequential
consensus reappears with the Study 6 model on heterogeneous requests (+24.2 points overall, descriptive); arguments plus window
do not replace it (26.0% against 75.5%); the fault-study bounds 1.3% and 10.5% as defined above.
Refuted: nothing previously claimed. Corrected: the historical window-plus-arguments rule cannot be compared as frozen on
four-digit records (it abstains on all).
Untested: the gain with a second model (Arm A stopped); heterogeneity beyond a synthetic catalogue; a search tool whose output
depends on the query; capture points on different clocks.
