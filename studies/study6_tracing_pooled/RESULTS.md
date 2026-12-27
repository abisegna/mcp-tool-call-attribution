# Phase 15 results - TraceWeaver and CrossTrace adaptations on Study 6 (offline, post hoc)

No run, nothing started. Events materialised once from the Phase 14 captures (13:26:14Z), tracing predictions sealed before
the scoring process opened any Phase 14 table. Controls reproduced from the sealed Phase 14 predictions: sequential
252/0/34/159/24, strict 374/0/59/12/24, strict + threshold 378/1/54/12/24, strict forced 411/22/0/12/24, echo 386/0/59/0/24;
strict minus sequential 26.0 points (16.4-35.2). 476 calls observed (all on 9700), every one with a state per policy;
N = 469 corroborated calls; 180 requests. No technical failure, no conflict. Regenerate: `bash reproduce.sh`.

## Verdict on comparability
The comparison is diagnostic, not a like-for-like benchmark. Both adapters model one tool call per request
(model_first -> mcp -> model_final) and return one MCP span per client request, so they can decide at most 180 of the 469
calls (38.4%) whatever the timing; strict consensus is not bound by this. What can be read from the numbers:
(i) the share of calls an execution model with one call per request can reach on multi-step traffic, and
(ii) how often the single link each adapter does emit is right. On (ii) the result is unfavourable to the adapters as
configured: about two links in three are wrong. The effect of the decision policy alone is isolated only by the
comparison of consensus and ranking on identical histories (Phase 14), which stays the paper's main comparison.

## Table 1 - 469 corroborated calls
| Method | Correct | Wrong | No assignment | Threshold abstention | Ambiguous | Inapplicable | Missing evidence | C/N | W/N | Coverage | Risk (denominator) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Strict consensus | 374 | 0 | 0 | 0 | 59 | 12 | 24 | 79.7% | 0.0% | 79.7% | 0.0% (374) |
| Strict + ranking, Study 2 threshold | 378 | 1 | 0 | 54 | 0 | 12 | 24 | 80.6% | 0.2% | 80.8% | 0.3% (379) |
| Strict + ranking, forced | 411 | 22 | 0 | 0 | 0 | 12 | 24 | 87.6% | 4.7% | 92.3% | 5.1% (433) |
| TraceWeaver adaptation, native | 34 | 77 | 354 | 0 | 0 | 0 | 4 | 7.2% | 16.4% | 23.7% | 69.4% (111) |
| TraceWeaver adaptation, Study 1 threshold | 0 | 0 | 354 | 111 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% | NA (0) |
| CrossTrace adaptation, native | 65 | 112 | 288 | 0 | 0 | 0 | 4 | 13.9% | 23.9% | 37.7% | 63.3% (177) |
| CrossTrace adaptation, Study 1 threshold | 19 | 20 | 288 | 138 | 0 | 0 | 4 | 4.1% | 4.3% | 8.3% | 51.3% (39) |
Conflict, inconsistent and technical failure: 0 for every method. 95% intervals (batch bootstrap, conditional on the
predictions and the delays fitted in the pools): TraceWeaver native C/N 4.9-9.6, W/N 13.4-19.4, risk 59.5-78.9;
CrossTrace native C/N 11.9-15.9, W/N 21.0-26.8, risk 57.5-68.8; CrossTrace threshold C/N 2.8-5.3, W/N 2.8-5.8, risk 37.1-64.7.
Strict minus baseline, points of N (correct; wrong; coverage): TraceWeaver native +72.5 (64.9-79.8); -16.4 (-19.4 to -13.4);
+56.1 (47.8-63.8). TraceWeaver threshold +79.7 (72.5-86.6); 0.0; +79.7. CrossTrace native +65.9 (58.5-73.0); -23.9
(-26.8 to -21.0); +42.0 (34.6-49.0). CrossTrace threshold +75.7 (68.6-82.4); -4.3 (-5.8 to -2.8); +71.4 (64.6-77.9).

By application (correct / wrong; N): AnythingLLM 153: TraceWeaver 15/25, CrossTrace 24/36, CrossTrace threshold 5/7.
Chat UI 154: 9/21, 17/40, 7/9. Flowise 162: 10/31, 24/36, 7/4. Two tasks (155): 24/42, 34/32, 13/9. Four tasks (314):
10/35, 31/80, 6/11. Two steps (178): 23/32, 35/50, 5/8. Three steps (291): 11/45, 30/62, 14/12.

## Structural ceiling
180 ingress spans; 476 MCP spans, 472 with a parseable result (4 Chat UI calls build no span: "missing evidence");
180 model exchanges are model_first and 420 model_final. One call per request: at most 180 decisions = 38.4% of N.
All 180 requests have at least one corroborated call, so the cardinality ceiling of correct links is also 180 (38.4%).
Observed decisions on the 476 calls: TraceWeaver 113, CrossTrace 180 (its ceiling), with thresholds 0 and 41.
Of the 7 calls without corroborated reference: strict decided 3, TraceWeaver 2, CrossTrace 3 (threshold 2).
Links to a request of another batch (batches of one pool overlapped in time on two machines): TraceWeaver 20, CrossTrace 18
(threshold 5), all scored wrong. Every TraceWeaver decision came from a candidate list at its limit of 5; 127 of the 177
CrossTrace decisions from a list at its limit of 20: their margins may be inflated. No decision had an infinite margin.

## Request level (180 requests)
| Method | With a correct link | Receiving another request's call | Own call sent elsewhere | Correct link and no observed wrong link | All scored calls correct |
|---|---|---|---|---|---|
| Sequential consensus | 117 | 0 | 0 | 117 | 98 |
| Strict consensus | 161 | 0 | 0 | 161 | 132 |
| Echo consensus | 165 | 0 | 0 | 165 | 136 |
| Strict + ranking, threshold | 163 | 1 | 1 | 161 | 132 |
| Strict + ranking, forced | 166 | 17 | 17 | 151 | 151 |
| TraceWeaver, native | 34 | 77 | 72 | 29 | 0 |
| TraceWeaver, threshold | 0 | 0 | 0 | 0 | 0 |
| CrossTrace, native | 65 | 112 | 97 | 36 | 0 |
| CrossTrace, threshold | 19 | 20 | 19 | 17 | 0 |
Seven Chat UI requests have an incomplete reference; they are in the table but cannot be treated as fully verified
(results/request_totals.csv, scope reference_incomplete).

## Paired view against strict
| Strict outcome | Calls | TraceWeaver native: right / wrong / none | CrossTrace native | CrossTrace threshold |
|---|---|---|---|---|
| Correct | 374 | 33 / 64 / 277 | 54 / 87 / 233 | 17 / 17 / 340 |
| Ambiguous | 59 | 1 / 7 / 51 | 9 / 16 / 34 | 2 / 2 / 55 |
| Inapplicable | 12 | 0 / 3 / 9 | 0 / 4 / 8 | 0 / 0 / 12 |
| Missing evidence | 24 | 0 / 3 / 21 | 2 / 5 / 17 | 0 / 1 / 23 |
TraceWeaver with threshold decides nothing in any row.
The 59 ambiguous calls: forced ranking on the same histories 37 right / 22 wrong; thresholded ranking 4 / 1.
CrossTrace native 9 / 16: right on 2 calls where forced ranking is wrong, wrong on 11 where it is right; 9 right where the
thresholded ranking withholds. CrossTrace threshold 2 / 2. TraceWeaver native 1 / 7, none where forced ranking is wrong.
So the adapters do resolve a few disputed calls (at most 9), at a worse ratio than forced ranking, while contradicting
64 and 87 of strict's 374 correct links.
The 122 calls strict recovered over sequential (subset chosen by the method, descriptive): TraceWeaver 2 right / 20 wrong,
CrossTrace 15 / 24, CrossTrace threshold 5 / 2.

## Curve
results/coverage_risk_curve.csv, results/fig_tracing_coverage_risk.pdf. At every distinct margin the observed risk stays
at or above 60% for the TraceWeaver adaptation and 44% for the CrossTrace adaptation; no point with decisions has zero
observed risk. Any point read from the curve is descriptive.

## Files
results/calls.csv, requests.csv, request_totals.csv, batches.csv, methods.csv, paired.csv, paired_matrix.csv, ambiguous_59.csv,
recovered_by_strict.csv, structural_limits.csv, coverage_risk_curve.csv, controls.json, check_counts.json; claim_map.csv;
strict groups: phase14/results/groups.csv (unchanged, referenced, not copied).
