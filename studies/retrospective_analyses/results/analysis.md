# Analysis - attribution extension (28 December 2026)

All results are offline re-analyses of recorded traces (Studies 3, 4, 6) plus one synthetic grid. No new collection.
Unit: executed tool call. N: calls with corroborated origin. Batches are the resampling unit (10,000 resamples, seed 17091).
Development split: Study 4. Confirmatory: Study 6 (primary) and the main workload of Study 3. Protocol: ../protocol.md.

## E1 - identifiability

### The implementation is exact for its model (H1.1: supported)
An enumerator written separately from the frozen rules (scripts/enum_e1.py) gives the same class and the same candidate
set as strict consensus on every scored call: 468/468 (Study 4), 469/469 (Study 6), 582/582 (Study 3 main), 390/390
(Study 3 fault arm), and on 155,520/155,520 synthetic calls. No enumeration was truncated; the largest real group has 192
joint reconstructions; median 0.2 ms and 95th percentile 1.3-2.2 ms per group. So, relative to the declared model, the
coverage of strict consensus equals the conditional ceiling of exact consensus: there is no implementation gap.

### What the unattributed calls are (H1.2: supported; the paper's wording needs care)
| Study | N | Unique origin | Several origins | Missing result | Outside the model | No reconstruction |
|---|---|---|---|---|---|---|
| 3, main | 582 | 524 (90.0%) | 58 | 0 | 0 | 0 |
| 4 (development) | 468 | 289 (61.8%) | 64 | 13 | 102 (partial return) | 0 |
| 6 | 469 | 374 (79.7%) | 59 | 24 | 12 (partial return) | 0 |
| 3, fault arm | 390 | 0 | 0 | 319 | 30 (missing follow-up) | 41 |
In Study 6, 59 of the 95 unattributed calls are genuinely ambiguous (56 with two admissible origins, 3 with three); the
other 36 are withheld because evidence is missing (24) or the execution is outside the strict model (12). Relaxing the
requirement of a parseable result does not recover the 24: the groups then have no admissible reconstruction.
The true origin was inside the candidate set of every scored call with candidates, in every split.

### Which evidence makes calls identifiable (paired, same traces)
| Constraints used | Study 3 main | Study 4 (dev) | Study 6 | Synthetic |
|---|---|---|---|---|
| client windows only | 0.2% | 0.2% | 0.6% | 5.9% |
| + proposals matched to calls, not chained | 39.0% | 33.5% | 36.0% | 22.2% |
| + histories with grouped returns, no reply test | 81.3% | 56.4% | 79.7% | 80.6% |
| + reply test (strict model) | 90.0% | 61.8% | 79.7% | 82.8% |
Chaining the proposals of a reply and of successive turns into one history adds 43.7 points in Study 6 (95% interval
37.4-49.6; 451 alternative origins eliminated) and 42.3 points in Study 3 (39.4-45.1). The reply test adds 8.8 points in
Study 3 (6.4-11.3) and nothing in Study 6. No mode produced a unique wrong origin and none excluded the true origin.
Not nested: the "not chained" mode keeps the identifier test per proposal, so on 48 calls of Study 3 it has fewer
origins than the "no reply test" mode; H1.3 holds for the nested pairs only (full within each of the others; "not
chained" within "windows only").

### Witness pairs
59 pairs from Study 6 (results/witness_pairs/real_w*.json), one per ambiguous call, 16 batches, Flowise 31 and
AnythingLLM 28; each holds two reconstructions that satisfy every constraint against the same recorded observation and
give the call to different requests; all 59 pass the independent checker. They show indistinguishability within the
model; that the alternative execution could really have occurred is not shown by a recorded trace.
Realisable pairs exist in the synthetic semantics: results/witness_pairs/synthetic_minimal.json is the smallest (two
requests, one reply with one proposal each, identical arguments and answers): two executions with identical observations
and exchanged owners. We did not reproduce such a pair on a live application by controlling the scheduling.

### Synthetic grid (12,960 executions, 216 cells, 60 random schedules per cell)
Unique origin under the strict model: 82.8% overall; 97.5% with distinct arguments against 68.1% with identical
arguments; 100% when arguments and final answers both differ; 59.8% when both are identical and requests start
together; it falls with the number of requests (90.5%, 83.3%, 78.7% for 2, 3, 4) and of proposals per reply (92.7%,
85.9%, 77.5%). Truth was in the candidate set of all 155,520 calls; no false consensus.
These shares describe the generator, not deployments.

## E2 - false certainty

### Losing events at random does not produce a wrong certain answer; it removes all answers
Strict consensus on censored copies of Study 6 (development values of Study 4 in brackets):
| Condition | Views | Calls | Correct | False consensus | Withheld |
|---|---|---|---|---|---|
| C0 complete | 60 | 469 | 374 | 0 | 95 |
| C3a one event removed | 1,256 [1,224] | 10,876 | 9 [12] | 0 [0] | 10,867 |
| C3b two events removed | 14,351 [13,645] | 135,211 | 0 | 0 [0] | 135,211 |
| C3c outage at B, 1-10 s | 595 [632] | 3,594 | 0 | 0 [0] | 3,594 |
| C3d outage at B and C | 606 [641] | 2,867 | 0 | 0 [0] | 2,867 |
Every such loss is caught by a structural check (unreturned proposal, counts of calls and returned proposals, counts of
histories and requests) and the whole batch is withheld. The price is total: one lost event in a batch removes
essentially all attributions of that batch. Same picture for the recorded faults of Study 3 (C4: 90 batches, 390 calls,
0 attributed, 0 wrong), as the paper reports.

### A coherent loss does produce it (post hoc family, built after seeing the zeros above)
The fault controller removes the client record of request A and every B-side event of another request B. The view then
has as many histories as requests. Study 6, 54 usable batches, 358 views (Study 4 in brackets, 44 batches, 298 views):
| Method | Calls of the unobserved request A named to a visible request | Views with at least one | Batches |
|---|---|---|---|
| strict consensus | 264 [223] | 112 of 358 [97 of 298] | 54 of 54 [44 of 44] |
| strict + continuity guard | 186 [191] | 80 [83] | 48 [43] |
| sequential consensus | 166 | 77 | 41 |
| ranking, Study 2 threshold | 286 | 120 | 54 |
| ranking, forced | 376 | 132 | 54 |
If B's tool calls stay visible, or only B's final exchange is lost, no method gives a wrong link (0 in 358 views each).
So false certainty needs the simultaneous disappearance of one request at the client side and of all activity of
another request at the backend side: the capture-loss analogue of the paper's North/South example. The guard (abstain
when a client answer was produced by no captured reply) removes about 30% of these errors and costs nothing on complete
traces (374 of 374 kept); it cannot help when the two requests received the same answer text.
These are conditional on the constructed loss. They are not rates of faults and not real restarts: no application was
restarted, and Study 3's injected faults never produced the pattern.

## E3 - which extra evidence is needed
Links revealed to the analyst as extra constraints (built from the reference by a privileged script):
| | Study 3 main | Study 4 (dev) | Study 6 |
|---|---|---|---|
| Ambiguous calls | 58 | 64 | 59 |
| resolved by call -> proposal links alone (V2) | 52 | 56 | 59 |
| resolved by request -> first exchange links alone (V1r) | 4 | 0 | 0 |
| need both | 2 | 8 | 0 |
| Coverage, HTTP only -> all V2 links -> both kinds | 90.0 -> 99.0 -> 100% | 61.8 -> 73.7 -> 75.4% | 79.7 -> 92.3 -> 92.3% |
In Study 6 the ambiguity is entirely "which call executes which proposal" when several requests issue identical calls:
the histories were already tied to their requests. Revealing the link for 10% of the calls (46 of 436), chosen among
the ambiguous ones, gives 87.5%; 25% gives 91.4%; random choice needs 50% for 89.6% (Fig. fig_e3_budget). The 36 calls
that stay unattributed are the missing and out-of-model ones: no link of these two kinds helps them inside the strict
model. No revealed link created a wrong unique origin. Targeting uses only the candidate sets (no label).
These are counts of links, not measured overhead; no instrumentation was implemented. V4 (continuity signal) and V5
(request identifier everywhere) were not simulated beyond the trivial bound (V5 attributes everything in the model).

## Hypotheses
| | Status |
|---|---|
| Strict consensus equals exact consensus for its model | supported (1,909 real and 155,520 synthetic calls, no disagreement) |
| The unattributed residue is all ambiguity | refuted: 36 of 95 in Study 6 are missing evidence or model violations |
| Model-turn structure is what makes calls identifiable | supported: +42 to +44 points over unchained proposals |
| Incomplete evidence creates false certainty | supported only for coherent losses; refuted for single, paired and interval losses (0 in 33,000 views) |
| A cheap continuity check removes it | partly: -30%, not when answers coincide |
| A small amount of extra provenance restores identifiability | supported for ambiguity (call -> proposal link); not for missing or out-of-model calls |
| Silent restarts occur in the studied applications | undetermined: never observed, not injected live |

## Deviations from protocol v1
1. enum_e1.py was edited after the confirmatory E1 run (existence tests instead of truncation, a counter reset); the
   real-trace outputs were regenerated and are identical.
2. Synthetic schedules are a random sample of 60 per cell, not an exhaustive enumeration of interleavings.
3. Family C3e (coherent loss) and the ambiguity-source table are post hoc.
4. The continuity guard uses rule (ii) of the protocol only (client answer without captured reply); rule (i) is already
   enforced by the strict model's own checks.
5. E3 covers V2 and V1r; V1 and V3 are already in V0 (reported as E1 ablations); V4 and V5 not simulated.
6. Not done: live restarts C1/C2, E4, witness reproduction on a live application, peak-memory measurement.

## Limits
One model produced all multi-step traffic; three applications; four concurrent requests at most in Studies 4 and 6.
Both reference routes share the application's asynchronous context. The censoring is a projection of complete
captures. The synthetic semantics is ours. Parser shared between method and enumerator (the solver is independent, the
loader is not).

## Additional tests (28 December 2026, all post hoc and exploratory)

### E5 - robustness to timing assumptions (scripts/e5_robust.py)
Strict consensus on transformed copies of the recorded traces. No transformation produced a wrong unique origin.
| Perturbation | Study 6 coverage (79.7% unperturbed) | Study 3 main (90.0%) |
|---|---|---|
| client tolerance 0 / 10 / 50 ms | 79.7 / 79.7 / 79.7 | 90.0 / 90.0 / 90.0 |
| client tolerance 100 / 200 / 500 / 1000 ms | 78.9 / 53.7 / 46.5 / 45.2 | 86.6 / 62.5 / 53.3 / 52.9 |
| backend clock ahead by 10 / 50 ms | 79.7 / 79.7 | 90.0 / 90.0 |
| backend clock ahead by 100 ms or more | 0 | 0 |
| backend clock behind by 10 / 50 / 100 / 200 / 500 ms | 79.7 / 78.9 / 63.3 / 48.6 / 0 | 90.0 / 86.6 / 72.7 / 58.4 / 18.9 |
| timestamps floored to 1 ms / 10 ms / 100 ms / 1 s | 79.3 / 78.0 / 75.9 / 14.3 | 90.0 / 86.9 / 82.8 / 40.0 |
The rule fails closed: a clock offset beyond the tolerance, or one-second timestamps, cost coverage and never produced
an error in these data (0 wrong links in 25 conditions x 2 studies). The frozen 50 ms tolerance sits on a plateau.

### Scalability (synthetic, identical arguments and answers, two proposals per reply, two turns)
| Concurrent requests | Calls with unique origin | Frozen rule, ms per group (median / 95th) | Enumerator, ms (median / 95th) |
|---|---|---|---|
| 2 | 90.0% | 0.08 / 0.17 | 0.11 / 4.4 |
| 4 | 65.0% | 0.21 / 0.52 | 6.6 / 116 |
| 8 | 43.3% | 0.62 / 0.75 | 120 / 317 |
Identifiability falls with concurrency in this worst case (everything identical); the rule itself stays under a
millisecond per group. Larger sizes: see results/e5/scalability.csv when present.

### E4 - policy overlay (scripts/e4_policy.py; a relabelling of recorded traces, not new traffic)
Each request of a batch is in turn the only one without permission; a call is a violation when its true requester is
that one. Study 6, 469 violations over all choices:
| Policy | Attributed to the violator | Attributed to an authorised requester | Unattributed |
|---|---|---|---|
| strict consensus | 374 (79.7%) | 0 | 95 |
| ranking, Study 2 threshold | 378 (80.6%) | 1 | 90 |
| ranking, forced | 411 (87.6%) | 22 (5.1% of attributed) | 36 |
Each wrong link is at once a false accusation and a phantom violation charged to the violator's side (22 of 1,097
compliant calls under forced ranking). Study 4 (development): 0, 6 and 43 false accusations. This restates Table 4 in
audit terms; it adds no evidence about real policies.
With the frozen rule alone (results/e5/scalability_rule_only.csv): 16, 32 and 64 concurrent requests give 27.0%, 11.3%
and 4.0% unique origins and 2.6, 20.5 and 235 ms per group (median); no wrong link in 4,704 synthetic calls.

### Live fault pilot (E2 conditions C1/C2/C4 on the real applications; feasibility pilot, not a confirmatory study)
30 new units on 28 December 2026, Qwen2.5-3B-Instruct, three dependent steps, 2 and 4 concurrent requests, one unit per
application x fault x concurrency, records never used before. A controller outside the runner injected one fault 1.0 or
3.5 s after the first tool call: restart of the application container, of the MCP server, of the backend capture proxy,
or of the model server (kill, 1 s down, relaunch). Unchanged runner, capture and reference (live/, live_summary.csv).
| Fault | Units | Client saw an error | Scored calls | Correct | Wrong unique origin | Withheld |
|---|---|---|---|---|---|---|
| none (control) | 6 | 0 | 53 | 45 | 0 | 8 (ambiguous) |
| application restart | 6 | 6 | 17 | 0 | 0 | 17 |
| MCP server restart | 6 | 2 | 66 | 0 | 0 | 66 |
| capture proxy restart | 6 | 1 | 29 (one unit with no captured call) | 6 | 0 | 23 |
| model server restart | 6 | 1 | 27 | 0 | 0 | 27 |
Of 24 faulty units, 14 completed without any error visible to the clients: the fault was silent at the client boundary.
In none of them did strict consensus give a wrong origin: 139 scored calls, 6 attributed (all correct, a capture restart
that hit no exchange in flight), 133 withheld through the structural checks (missing result; missing follow-up; several
follow-ups after the application retried a model request; counts that do not match). After a model-server restart
Flowise and Chat UI retried the model request inside the same client request: a real instance of a retry that the
strict model rejects ("several follow-ups") instead of misattributing. We did not observe the North/South pattern (a
second complete history for one request with another request left without calls).
Limits: one unit per cell, one model, fault times not randomised beyond two offsets, no repetition; a pilot shows that
the faults can be injected and scored, it does not bound the probability of a false consensus. In one unit the server
executed calls that the restarted capture did not record; nothing was attributed there.

### Live fault study, confirmatory (live2/; protocol_confirmatory.md written before any batch)
270 new batches on 28 December 2026 (08:14-10:58 UTC): 3 applications x 4 faults x {2, 4} requests x 10, plus 30
controls. All 270 completed and were ingested with verified hashes; none repeated; every fault was injected.
| Fault | Batches | Silent at the client boundary | Scored calls | Correct | Wrong unique origin | Withheld |
|---|---|---|---|---|---|---|
| none (control) | 30 | 30 | 294 | 248 (84.4%, 74.8-92.7) | 0 | 46 |
| application restart | 60 | 0 | 186 | 0 | 0 | 186 |
| MCP server restart | 60 | 53 | 694 | 97 (14.0%, 7.0-22.9) | 0 | 597 |
| capture proxy restart | 60 | 41 | 268 | 73 (27.2%, 13.4-40.9) | 0 | 195 |
| model server restart | 60 | 45 | 316 | 22 (7.0%, 0.7-14.9) | 0 | 294 |
| all faults | 240 | 139 | 1,464 | 192 (13.1%, 8.2-18.4) | 0 | 1,272 |
No false consensus in 240 faulty batches. With 234 faulty batches holding at least one scored call, the one-sided 95%
bound on the probability that such a batch contains a wrong unique origin is 1.3% (independent batches, common risk).
139 of the 240 faults produced no error at any client. Why calls were withheld: missing result 635; several follow-ups
(the application repeated a model request) 238; follow-up without response 157; missing follow-up 143; counts that do
not match 54; several admissible origins 43; partial return 2. The 192 attributions under fault came almost entirely
from Flowise (190; AnythingLLM 2; Chat UI 0). 44 calls of faulty batches had no corroborated origin; the rule decided
none of them. In the controls it decided 4 of 5 uncorroborated calls (not scored).
The North/South pattern was not observed. Real restarts cost coverage (84.4% -> 13.1%) and produced no wrong link.
Deviations: twelve machines planned after the start instead of six, eleven used (one machine kept its full list of 45
and its helper was stopped before collecting); one helper machine failed its first start at the integrity check before
any batch and was restarted after regenerating the manifests; on one Chat UI machine the runner logged time-outs while
stopping the model server after two batches (the batches themselves completed); view C1 (analyst told the restart
interval) was not computed: with zero errors in C2 it could only withhold more. Records were reused across applications.
Limits: one model, three applications, one fault per batch, 1 s downtime, offsets within 8 s of the first tool call.
