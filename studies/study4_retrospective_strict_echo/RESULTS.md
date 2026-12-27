# Phase 13 results - multi-proposal consensus on Study 4 (retrospective, post hoc)

Offline re-analysis of the 60 batches of Phase 12B. No new run. Frozen 2026-12-27T11:07:35Z, predictions sealed before scoring
(pred13/HASHES_predictions.sha256). The Phase 12 results are unchanged and remain the only prospective ones.
N = 468 calls with corroborated origin (7 weak calls excluded: 5 assigned, 2 missing). Cohort = the 279 calls inapplicable
to sequential consensus in Phase 12 (33 batches, 100 tasks; AnythingLLM 102, Chat UI 71, Flowise 106).

## Summary
Allowing several proposals per model reply recovers half of the 279 excluded calls with the conservative rule and four
fifths with the variant that accepts AnythingLLM's partial returns, with no wrong link, no lost link and no change to the
148 original links.
- Main variant (all and only the k results returned): 141 of 279 correct (50.5%, 95% interval 41.5-59.7), 0 wrong, 36
  ambiguous, 102 inapplicable (all AnythingLLM, partial return). On 468: 289 correct (61.8%, 54.9-68.4) against 148 (31.6%);
  +30.1 points (22.1-38.3); 0 wrong; 64 ambiguous, 102 inapplicable, 13 missing.
- Echo variant (secondary, fixed before labels): 229 of 279 correct (82.1%, 75.3-89.1), 0 wrong, 50 ambiguous. On 468:
  377 correct (80.6%, 74.1-86.3); +48.9 points (39.2-58.8); 0 wrong; 78 ambiguous, 13 missing.
- Ranking on the same extended histories. Forced: main +21 correct and +43 wrong (310/43, risk 12.2%); echo +27 and +51
  (404/51, risk 11.2%). With the Study 2 threshold (0.6436477831884986 s^2): 0 extra correct and 6 extra wrong links in
  both variants (Chat UI 4, Flowise 2; two batches; margins 0.83 to 2.29 s^2). Here consensus is strictly better than the
  calibrated ranking: same correct links, six fewer wrong ones.
- Tasks (180; Phase 12 definitions): sequence realised and every call correct 55 -> 65 (main) -> 87 (echo); of the 111
  conforming tasks, 49.5% -> 58.6% -> 78.4%. Tasks with every observed call correct: 59 -> 96 -> 126.
- Every assigned call had exactly one supported slot: "task unique, slot not unique" occurred 0 times.
- Checks: historical pipeline identical to the sealed Phase 12 predictions (950 rows); 12 unit tests; exhaustive oracle
  agrees on all groups decided by the general path (20 main, 33 echo, none skipped); general code equals the historical rule
  on the 26 groups without multi-proposal replies; Study 3 regression identical on 584 calls (526 assigned, 58 ambiguous).

## Table 1 - 468 corroborated calls
| Procedure | Correct | Wrong | Ambiguous | Threshold abstention | Inapplicable | Missing | Coverage | Risk |
|---|---|---|---|---|---|---|---|---|
| Sequential consensus (Phase 12) | 148 | 0 | 28 | 0 | 279 | 13 | 31.6% | 0.0% |
| Multi-proposal consensus, main | 289 | 0 | 64 | 0 | 102 | 13 | 61.8% | 0.0% |
| Multi-proposal consensus, echo | 377 | 0 | 78 | 0 | 0 | 13 | 80.6% | 0.0% |
| Ranking, Study 2 threshold, main histories | 289 | 6 | 0 | 58 | 102 | 13 | 63.0% | 2.0% |
| Ranking, Study 2 threshold, echo histories | 377 | 6 | 0 | 72 | 0 | 13 | 81.8% | 1.6% |
| Ranking, forced, main histories | 310 | 43 | 0 | 0 | 102 | 13 | 75.4% | 12.2% |
| Ranking, forced, echo histories | 404 | 51 | 0 | 0 | 0 | 13 | 97.2% | 11.2% |
| Ranking, Study 2 threshold (Phase 12 histories) | 148 | 0 | 0 | 28 | 279 | 13 | 31.6% | 0.0% |
| Ranking, forced (Phase 12 histories) | 158 | 18 | 0 | 0 | 279 | 13 | 37.6% | 10.2% |
| Single-call / model timing (Phase 12) | 0 | 0 | 0 | 0 | 455 | 13 | 0.0% | NA |

## Table 2 - the 279 historically inapplicable calls
| Procedure | Correct | Wrong | Ambiguous / withheld | Inapplicable | Correct % (95% CI) |
|---|---|---|---|---|---|
| Multi-proposal consensus, main | 141 | 0 | 36 | 102 | 50.5 (41.5-59.7) |
| Multi-proposal consensus, echo | 229 | 0 | 50 | 0 | 82.1 (75.3-89.1) |
| Ranking, Study 2 threshold, main | 141 | 6 | 30 | 102 | 50.5 |
| Ranking, Study 2 threshold, echo | 229 | 6 | 44 | 0 | 82.1 |
| Ranking, forced, main | 152 | 25 | 0 | 102 | 54.5 |
| Ranking, forced, echo | 246 | 33 | 0 | 0 | 88.2 |
Upper 95% bound for a batch with a wrong consensus link among deciding batches: cohort 13.9% (main, 20 batches), 8.7%
(echo, 33); all calls 6.3% (46) and 5.0% (59).

## Table 3 - transitions (Phase 12 -> Phase 13)
| Phase 12 outcome | N | Main: correct / ambiguous / inapplicable / missing | Echo: correct / ambiguous / missing |
|---|---|---|---|
| correct | 148 | 148 / 0 / 0 / 0 | 148 / 0 / 0 |
| ambiguous | 28 | 0 / 28 / 0 / 0 | 0 / 28 / 0 |
| inapplicable | 279 | 141 / 36 / 102 / 0 | 229 / 50 / 0 |
| missing | 13 | 0 / 0 / 0 / 13 | 0 / 0 / 13 |
No link was lost or changed; no decision changed outside the cohort.

## Table 4 - by application, load, length and structure (consensus correct / N)
| | Phase 12 | Main | Echo | Cohort main | Cohort echo |
|---|---|---|---|---|---|
| AnythingLLM | 32/150 | 32/150 | 120/150 | 0/102 | 88/102 |
| Chat UI | 72/158 | 139/158 | 139/158 | 67/71 | 67/71 |
| Flowise | 44/160 | 118/160 | 118/160 | 74/106 | 74/106 |
| 2 tasks | 66/158 | 114/158 | 152/158 | | |
| 4 tasks | 82/310 | 175/310 | 225/310 | | |
| 2 calls requested | 84/180 | 124/180 | 144/180 | | |
| 3 calls requested | 64/288 | 165/288 | 233/288 | | |
Cohort calls whose supported slots lie in a multi-proposal reply ("direct"): 162; main 91 correct, 36 ambiguous, 35
inapplicable; echo 124 correct, 38 ambiguous. Calls excluded only because another turn of their group had several proposals:
117; main 50 correct, 67 inapplicable; echo 105 correct, 12 ambiguous. Indeterminate: 0.
Observed structure of the 180 tasks (private timeline): one call per model turn 125 (AnythingLLM 60, Chat UI 35,
Flowise 30); joint proposals sent serially 30 (Flowise); sent with overlapping exchanges 25 (Chat UI). Tasks with every call
correct, Phase 12 -> main -> echo: 59 -> 69 -> 99 of 125; 0 -> 10 -> 10 of 30; 0 -> 17 -> 17 of 25.
Model traffic: 528 proposals in 90 multi-proposal replies and single ones, 474 results returned, 54 proposals discarded by
AnythingLLM.

## Files
results/call_transitions.csv, group_diagnostics.csv, task_summary.csv, task_totals.csv, ranking_comparison.csv,
paired_intervals.csv, transition_matrix.csv, slot_uniqueness.csv, coverage_risk_curve.csv, error_audit.csv (empty),
ranking_error_audit.csv, regression_study3.json, check_counts.json, fig_transitions_279.pdf, fig_coverage_risk_468.pdf;
claim_map.csv (90 entries).
