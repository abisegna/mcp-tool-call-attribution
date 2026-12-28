# Phase 17.1 - final offline checks for v30.1 (28 December 2026). Everything here is retrospective (post hoc); no new run.

## A. Timing sensitivity of Study 6 at the client tolerance
Method (scripts/timing_predict.py, logic of e5_robust.py): frozen rule code of Phase 14 imported unchanged; the single tolerance
constant set in both modules (rules.EPS and rules13.EPS, asserted 0.05 before and restored after); groups rebuilt for every
value; no timestamp altered; frozen loader with both MCP destinations (9700, 9710); 60 batches read under random names with no
reference, hook or register. Predictions sealed and hashed (pred/HASHES.sha256, commit) before the 469 strong references were
joined (scripts/timing_score.py).

### A2. Reproduction - all expected values reproduced exactly, no discrepancy
| Rule, tolerance | Correct | Wrong | Ambiguous | Inapplicable | Missing | Inconsistent | Coverage |
|---|---|---|---|---|---|---|---|
| Sequential 50 ms | 252 | 0 | 34 | 159 | 24 | 0 | 53.7% |
| Strict 50 ms | 374 | 0 | 59 | 12 | 24 | 0 | 79.7% |
| Strict 100 ms | 370 | 0 | 63 | 12 | 24 | 0 | 78.9% |
| Strict 200 ms | 252 | 0 | 181 | 12 | 24 | 0 | 53.7% |
| Strict 500 ms | 218 | 0 | 215 | 12 | 24 | 0 | 46.5% |
| Sequential 100 / 200 / 500 ms | 248 / 156 / 122 | 0 | 38 / 130 / 164 | 159 | 24 | 0 | 52.9 / 33.3 / 26.0% |
No wrong attribution and no inconsistent group at any tolerance. Coverage fell monotonically over these four values (verified,
not assumed).

### A3. Call-level comparison (timing_overlap.csv)
| Comparison | Both, same request | Both, different | Only first | Only second | Neither | Jaccard |
|---|---|---|---|---|---|---|
| 1. Strict 200 ms vs sequential 50 ms | 156 | 0 | 96 | 96 | 121 | 0.448 |
| 2. Strict 200 ms vs strict 50 ms | 252 | 0 | 0 | 122 | 95 | 0.674 |
| 3. Strict 100 ms vs strict 50 ms | 370 | 0 | 0 | 4 | 95 | 0.989 |
| 4. Strict 500 ms vs strict 50 ms | 218 | 0 | 0 | 156 | 95 | 0.583 |
Answer to the explicit question: NO. The 252 calls attributed by strict consensus at 200 ms are not the 252 attributed by
sequential consensus at 50 ms. Only 156 calls are common; 96 are attributed by strict at 200 ms and not by sequential at 50 ms,
and 96 the other way round. The equality of the two totals is a coincidence of counts, not a regression to the sequential rule.
At the same tolerance strict stays above sequential: 252 vs 156 at 200 ms, 218 vs 122 at 500 ms, and every sequential
attribution is also a strict one. Per application the two "252" differ entirely:
| | AnythingLLM | Chat UI | Flowise | Total |
|---|---|---|---|---|
| Sequential 50 ms | 113 | 74 | 65 | 252 |
| Strict 50 ms | 113 | 130 | 131 | 374 |
| Strict 200 ms | 47 | 74 | 131 | 252 |
| Strict 500 ms | 19 | 68 | 131 | 218 |

### A4. Mechanism (mechanism.csv, mechanism_gaps.csv, example.md)
- Groups: none merged. Every batch is one group at every tolerance (60 groups at 50, 100, 200 and 500 ms), because the requests
  of a batch start together. Rebuilding groups with the wider tolerance and keeping the window tests at 50 ms changes nothing
  (374 of 374 identical); widening only the window tests reproduces the whole loss (252). The loss is entirely an effect of the
  wider admissible interval, not of regrouping.
- What becomes admissible: a model history must end no later than the tolerance after the client response of its recipient.
  Concurrent responses of one batch end 0.10-0.21 s apart (median 0.15 s) in AnythingLLM and Chat UI; at 50 ms that gap
  separates them, at 200 ms the later history also fits the earlier request, so exchanging two histories gives a second complete
  reconstruction. 126 calls gain at least one candidate at 200 ms (168 at 500 ms).
- Attributions lost at 200 ms: 122, all of them now ambiguous (none wrong, none in another class): 66 in AnythingLLM, 56 in
  Chat UI, 0 in Flowise (whose 131 attributions are unchanged at every tolerance). At 100 ms: 4 (AnythingLLM); at 500 ms: 156.
- Of the 122 attributions that strict adds to sequential at 50 ms, 96 survive at 200 ms and at 500 ms (all 122 at 100 ms).
- Of the 252 sequential attributions (50 ms), strict keeps 156 at 200 ms and loses 96; at 500 ms it keeps 122.
- Second coincidence to avoid misreading: the number of attributions lost at 200 ms (122) equals the number strict adds to
  sequential at 50 ms (122), but they are different calls: the 122 lost are 26 of the added ones and 96 sequential ones.
- Example (example.md, AnythingLLM, two requests): the two responses end 0.122 s apart; a call has one owner at 50 ms and two
  at 200 ms; no event moved.
Three different perturbations, not to be merged: a wider tolerance (this section: more candidates, more ambiguity, no error);
a clock offset between the capture points (events appear in another order; coverage can fall to zero); coarser timestamps
(loss of order inside the rounding unit).

## B. Software versions (SOFTWARE_VERSIONS.md, software_versions.csv, versions_evidence.json)
Verified from the execution itself, for Studies 3, 6, 7 and 8: AnythingLLM 1.21.0 (user agent in the captures; image digest on
the machines of Studies 6-8); Flowise 3.1.4 and Chat UI revision cac5329 (image tags and digests listed by the machines of
Studies 6-8; client identities in all captures); both MCP servers are our own implementations (lab-catalog-mcp 1.3.0,
lab-orders-mcp 3.1.0) on the MCP Python SDK, protocol revision 2025-11-25, served by uvicorn (initialize exchanges in all
captures); per-request temperature 0.2; llama.cpp tag v1.2.0 commit 7b923e6 for Study 3 (start-up line in all 518 archived logs).
Configured, not directly evidenced at run time: llama.cpp for Studies 6-8 (logs not archived; the build script clones tag
v1.2.0 and aborts unless the commit is 7b923e6); MCP SDK 2.4.0 and mitmproxy 12.3.2 on the workers (exact pins; verified on the
coordinator). Inferred: Python 3.13.18. Unknown: Node.js per application; a Chat UI release number (configuration files
disagree: 0.10.0 vs 0.20.0 - cite the revision only). No version change found between studies, machines or arms.

## C. Integrity
Phases 11, 14, 15.1, 16, replica_strict and replica_models_followup freeze checks intact after this phase; nothing outside
phase17_1/ was written. The repository recount regenerates the sensitivity, overlap, application and mechanism tables from sealed predictions and Study 6 scores. It checks hashes for the gap table, example and software evidence.
