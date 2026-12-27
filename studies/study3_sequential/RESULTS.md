# Phase 11 results (for manuscript v20)

Protocol frozen 2026-12-26 18:08 UTC (FROZEN11.json, SHA-256 a2de2285...2732f), before any scientific batch. 400/400 batches collected,
0 lost. Predictions sealed before labels (pred/PARTS.txt). Every table: `bash make_tables.sh` (rebuilt once more, byte-identical).
Full tables: results/tables.md and results/*.csv. N = calls with a strong reference. "Wrong" = unique link to the wrong request.
All rules read both MCP servers. Deviations: deviations.md. Weaknesses: PROBLEMS.md.

## Step 0 - numbers of v20 recomputed from the Study 2 traces (verify_v20/)
| item | v20 | recomputed | difference |
|---|---|---|---|
| sequential rule on the 25 batches violating A1 | 113 correct, 0 wrong, 20 ambiguous of 133 | 113 / 0 / 20 of 133 | none |
| ranking by time cost on the same histories | 276 correct, 10 wrong (of 286) | 276 / 10 | none |
| on the 50 ambiguous calls | 40 right, 10 wrong | 40 / 10 | none |
| Figure 2, 11 plotted points | | all 11 match (coverage within 0.05 points, risk within 0.1: constant reading offset) | none |
| single-call 236/419, model timing 208, sequential 349/70, 82 deciding batches, Table 5, 305/47/8 calls per task | | identical | none |
Wording to check in v20: "at the highest observed finite margin ... two wrong alongside 236 correct" is true when margin >= that value is kept.

## Step 1 - Study 3, prospective (120 batches, 582 calls; ALL batches, no A1 filter)
| rule | correct | wrong | ambiguous | inapplicable | correct/N % [95% CI] | wrong/N % [95% CI] |
|---|---|---|---|---|---|---|
| **sequential (primary)** | **524** | **0** | **58** | **0** | **90.0 [87.3, 92.5]** | **0.0** |
| single-call, revised | 496 | 0 | 56 | 30 | 85.2 [79.5, 90.4] | 0.0 |
| model timing | 443 | 0 | 109 | 30 | 76.1 [70.3, 81.3] | 0.0 |
| ranking, sequential histories (forced) | 570 | 12 | 0 | 0 | 97.9 [96.6, 99.3] | 2.1 [0.7, 3.4] |
| ranking, single-call histories (forced) | 540 | 12 | 0 | 30 | 92.8 [87.0, 97.7] | 2.1 [0.7, 3.4] |
| CrossTrace role, forced | 518 | 44 | (20 none) | | 89.0 [83.7, 93.1] | 7.6 [5.5, 9.6] |
| CrossTrace role, frozen threshold | 451 | 3 | (128 withheld) | | 77.5 [72.5, 81.7] | 0.5 [0.0, 1.0] |
| TraceWeaver role, forced | 383 | 87 | (112 none) | | 65.8 [63.0, 68.5] | 14.9 [12.7, 17.2] |
| TraceWeaver role, frozen threshold | 303 | 0 | (279 withheld) | | 52.1 [49.2, 54.9] | 0.0 |
Paired, sequential minus: single-call +4.8 points [0.0, 10.4]; model timing +13.9 [8.9, 19.7]; CrossTrace threshold +12.5 [7.8, 18.0];
CrossTrace forced +1.0 [-4.2, 7.0] correct with -7.6 [-9.6, -5.5] wrong.
On the 58 calls the sequential rule leaves ambiguous: ranking 46 right / 12 wrong; CrossTrace forced 45 / 12; CrossTrace threshold 7 / 0.
Batches with at least one link and no wrong link: sequential 113/113 (one-sided 95% bound for a wrong batch: 2.6%).
| | AnythingLLM | Chat UI | Flowise | 2 tasks | 4 tasks | 8 tasks | fixed delay | variable delay |
|---|---|---|---|---|---|---|---|---|
| sequential correct/N | 186/206 | 184/184 | 154/192 | 64/74 | 137/165 | 323/343 | 233/287 | 291/295 |
Multiple calls per task occurred in 3 of 120 batches only (all AnythingLLM); there the single-call rule is inapplicable (30 calls).
Capture: 584 calls received = 584 captured; 582 strong, 2 without label (Chat UI).

## Step 2 - realistic conditions (separate arms)
| arm | batches | N | rule | correct | wrong | ambiguous | inapplicable | missing |
|---|---|---|---|---|---|---|---|---|
| staggered arrivals | 40 | 330 | sequential | 292 (88.5% [80.7, 95.1]) | 0 | 20 | 6 | 12 |
| | | | single-call | 268 | 0 | 20 | 30 | 12 |
| | | | ranking (sequential histories) | 298 | 14 (4.2% [1.8, 7.2]) | | 6 | 12 |
| adversarial client | 40 | 80 | sequential, single-call, both rankings | 80 | 0 | 0 | 0 | 0 |
Staggered: components of client windows = 26 for 20 batches at mean inter-arrival 24 s (sizes 1-8) and 21 at 8 s. The 14 ranking errors are
all in Flowise. 12 calls "missing": Chat UI batches containing a call without a parseable result. Adversary: copy sent 0.2 s after the
victim (20 batches) and sent 0.2 s before (20): no error and no abstention for any rule, victim or adversary.

## Step 3 - injected faults (10 batches per cell, 4 tasks; one fault on the first tool call)
| application | fault | what the application did (batches) | applicability test fired | wrong links (sequential / single-call / ranking / fallback variants) | fallback sequential: correct of N |
|---|---|---|---|---|---|
| AnythingLLM | bad tool JSON | same history continues, no new call, task answered (10) | 10/10 (inconsistent) | 0 / 0 / 0 / 0 | 0 of 41 |
| AnythingLLM | HTTP 500 | same history continues, no new call (10) | 10/10 (missing result) | 0 / 0 / 0 / 0 | 36 of 46 |
| AnythingLLM | timeout | continues (9); new proposal in the same history (1) | 10/10 (missing) | 0 / 0 / 0 / 0 | 0 of 43 |
| Chat UI | bad tool JSON | continues, no new proposal (10) | 10/10 (missing) | 0 / 0 / 0 / 0 | 0 of 59 |
| Chat UI | HTTP 500 | continues (8); new proposal in the same history (2) | 10/10 (missing) | 0 / 0 / 0 / 0 | 41 of 41 |
| Chat UI | timeout | application resends the call (10) | 10/10 (missing) | 0 / 0 / 0 / 0 | 0 of 50 |
| Flowise | bad tool JSON | task ends without a further model request, answered (10) | 10/10 (inapplicable) | 0 / 0 / 0 / 0 | 0 of 30 |
| Flowise | HTTP 500 | task fails with an error to the client (9); continues (1) | 10/10 (missing) | 0 / 0 / 0 / 0 | 0 of 40 |
| Flowise | timeout | task fails (6); continues (4) | 10/10 (missing) | 0 / 0 / 0 / 0 | 0 of 40 |
**No application restarted a task with a new model history** in 90 batches (the case of the v20 counterexample). The primary rules made
no link at all in any faulted batch: the whole batch is withheld, including its three unaffected tasks (390 calls, 0 correct, 0 wrong).
CrossTrace role, forced, in the AnythingLLM cells: 70 correct, 16 wrong; it assigned nothing in Chat UI and Flowise cells.

## Step 4 - where the multiple calls come from (AnythingLLM, 20 batches and 60 tasks per cell)
| formulations | model seeds | tasks with 1 / 2 / 3 calls | mean calls per task | batches not one-call-per-task |
|---|---|---|---|---|
| Study 1 | Study 1 | 60 / 0 / 0 | 1.00 | 0 |
| Study 1 | Study 2 | 60 / 0 / 0 | 1.00 | 0 |
| Study 2 | Study 1 | 39 / 17 / 4 | 1.42 | 9 |
| Study 2 | Study 2 | 44 / 15 / 1 | 1.28 | 7 |
The extra calls follow the Study 2 formulations, not the seeds. On these 80 batches: sequential 200 correct, 0 wrong, 80 ambiguous of 280;
single-call 136 correct, 0 wrong, 96 inapplicable.

## Step 5 - second model (Granite-4.0-H-Tiny Q4_K_M, 4 parallel slots; primary condition, 30 batches, 90 calls)
| rule | correct | wrong | ambiguous |
|---|---|---|---|
| sequential = single-call | 70 (77.8% [73.3, 82.2]) | 0 | 20 |
| model timing | 55 | 0 | 35 |
| ranking (forced) | 80 | 10 (11.1% [4.4, 17.8]) | |
| CrossTrace role forced / threshold | 86 / 70 | 4 / 2 | |
| TraceWeaver role forced / threshold | 82 / 67 | 8 / 2 | |
Feasible: all three applications ran with it, one call per task in every batch. The 12-request Llama harness can be removed from the paper.

## Totals
Sequential rule over all arms: 1,752 scored calls, 1,166 unique links, **0 wrong** (main 524, staggered 292, adversary 80, origin 200,
second model 70; faults 0 links). Capture accounting per arm: results/capture_accounting.csv (1,770 calls, 1,752 strong, 14 weak, 4 none).
