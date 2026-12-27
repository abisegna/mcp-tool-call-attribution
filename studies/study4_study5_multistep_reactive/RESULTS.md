# Phase 12 results

Frozen 2026-12-26T23:41:42Z (FROZEN12.json, manifest SHA-256 c91f1031...). 120 scientific batches (60 + 60), all completed, none
repeated or replaced. Arms are never pooled with each other or with earlier studies. Regenerate: `bash reproduce.sh`.
Outcome categories are disjoint and sum to N. N = calls with a corroborated origin (two routes sharing the application context).

## One-page summary

**12A (offline; Study 3 part is post hoc, its aggregates were known).** A single threshold on the ranking margin was chosen on
Study 2 with a rule fixed beforehand (most decisions with no wrong link): 0.6436477831884986 s^2. On Study 2 it keeps 351 links,
2 more than consensus (349). Applied unchanged to Study 3 it gives 526 correct and 0 wrong of 582, against 524 for consensus:
+2 links (+0.34 points, 95% interval 0.0 to 1.03), both in AnythingLLM, no added error. Forced ranking: 570 correct, 12 wrong.
A cautious ranking therefore reproduces consensus almost exactly; consensus has no measurable advantage over it, and it has
none over consensus beyond two links. Parity checks all passed.

**12B (prospective, 60 batches, 180 tasks, 468 scored calls).** Requests needed two or three dependent catalogue calls.
Every task made at least two calls (90 two, 66 three, 24 four or more); 125 tasks showed a visible chain, 111 realised the
expected sequence, 55 sent calls without a model request in between. Sequential consensus linked 148 calls (31.6%, 95% interval
22.3 to 41.0) with no wrong link, left 28 ambiguous, was inapplicable to 279 (all because a model reply proposed several calls
at once) and 13 had a missing result. The single-call rule and model timing linked none (455 inapplicable, 13 missing):
difference 31.6 points (22.3 to 41.0), no wrong link for either. The calibrated ranking made exactly the consensus decisions
(148 correct, 0 wrong, 28 threshold abstentions). Forced ranking added 10 correct and 18 wrong links (158 correct, 18 wrong,
risk 10.2%; 64% of its extra decisions were wrong). 55 of 180 tasks (30.6%) realised the sequence and had every call correctly
attributed by consensus. Batches with a decision: 26, none with a wrong link (one-sided 95% bound 10.9%).

**12C (30 pairs, 60 batches, 240 tasks).** No rule made a wrong link in either arm, forced ranking included. Consensus:
control 97 correct of 115 (18 ambiguous), adaptive 94 of 113 (16 ambiguous, 3 inapplicable); difference -1.2 points
(-6.5 to 3.6). No focal call was attributed to another task and no other task's call to the focal task, in 0 of 30 pairs per
arm. Focal calls: control 28 of 28 linked, adaptive 26 of 27 (one inapplicable). 27 pairs were evaluable in both arms (in 3
AnythingLLM shared-conversation pairs the focal request made no call in at least one arm). Branches of the policy: AnythingLLM
4 event, 6 available; Flowise 2 event, 6 available, 2 timeout; Chat UI 10 timeout of 10 - for Chat UI the arm is a fixed
offset, not adaptivity. Null result for this policy, these offsets and these loads only.

## 12A - calibrated ranking

| Sample | Policy | N | Correct | Wrong | Not assigned | Extra correct / wrong vs consensus |
|---|---|---|---|---|---|---|
| Study 2 (calibration) | Consensus | 419 | 349 | 0 | 70 | - |
| Study 2 (calibration) | Ranking, threshold 0.6436 s^2 | 419 | 351 | 0 | 68 | 2 / 0 |
| Study 2 (calibration) | Ranking, forced | 419 | 395 | 24 | 0 | 46 / 24 |
| Study 3 (post hoc) | Consensus | 582 | 524 | 0 | 58 | - |
| Study 3 (post hoc) | Ranking, threshold from Study 2 | 582 | 526 | 0 | 56 | 2 / 0 |
| Study 3 (post hoc) | Ranking, forced | 582 | 570 | 12 | 0 | 46 / 12 |

Study 3 by application (calibrated correct/wrong; consensus correct): AnythingLLM 188/0 (186); Chat UI 184/0 (184); Flowise 154/0 (154).
Parity: Study 2 consensus 349/70/0 of 419, 113/20 of 133 in the 25 single-call-inapplicable batches; forced ranking on the
sequential histories of Study 2 is 395/24 (the 276/10 of v20 was the single-call ranking). Study 3 524/58/0, forced 570/12.
Forced ranking agrees with every consensus link; threshold +inf reproduces consensus call by call; no decision without history.
Largest margin of a wrong link in Study 2: 0.41027 s^2. The 530-link point of Figure 2 (v21) is descriptive: the transferred
threshold reaches 526. Curves: calibration/study2_curve.csv, study3_curve.csv; results/fig_12A_coverage_risk.pdf.

## 12B - multi-step requests

| Rule | Correct | Wrong | Ambiguous | Inapplicable | Missing | Threshold abstention | Correct % (95% CI) |
|---|---|---|---|---|---|---|---|
| Sequential consensus (primary) | 148 | 0 | 28 | 279 | 13 | 0 | 31.6 (22.3-41.0) |
| Ranking, calibrated | 148 | 0 | 0 | 279 | 13 | 28 | 31.6 (22.3-41.0) |
| Ranking, forced | 158 | 18 | 0 | 279 | 13 | 0 | 33.8 (23.8-43.9) |
| Single-call | 0 | 0 | 0 | 455 | 13 | 0 | 0.0 |
| Model timing | 0 | 0 | 0 | 455 | 13 | 0 | 0.0 |

| Sequential consensus | N | Correct | Ambiguous | Inapplicable | Missing | Forced ranking correct / wrong |
|---|---|---|---|---|---|---|
| AnythingLLM | 150 | 32 | 16 | 102 | 0 | 38 / 10 |
| Chat UI | 158 | 72 | 2 | 71 | 13 | 74 / 0 |
| Flowise | 160 | 44 | 10 | 106 | 0 | 46 / 8 |
| 2 tasks | 158 | 66 | 2 | 90 | 0 | 68 / 0 |
| 4 tasks | 310 | 82 | 26 | 189 | 13 | 90 / 18 |
| 2 calls requested | 180 | 84 | 24 | 72 | 0 | 92 / 16 |
| 3 calls requested | 288 | 64 | 4 | 207 | 13 | 66 / 2 |

| Tasks (of 60 per application) | Visible chain | Expected sequence realised | Calls sent in parallel | Realised and all calls correct (consensus) |
|---|---|---|---|---|
| AnythingLLM | 60 | 48 | 0 | 12 |
| Chat UI | 35 | 33 | 25 | 26 |
| Flowise | 30 | 30 | 30 | 17 |
| All (180) | 125 | 111 | 55 | 55 |

AnythingLLM executes one call at a time even when the model proposes several (visible chain, yet the rule is inapplicable
because of the multi-proposal reply). Reference: 468 strong, 7 weak (Chat UI; 6 tasks with incomplete reference). All 475 calls
received by the servers were captured, loaded and predicted; all on destination 9700 (9710 read, no call). Tracing adaptations:
not compared (their call graph has one tool call per request). Curve: results/12B_curve.csv, fig_12B_coverage_risk.pdf:
every finite threshold keeps wrong links or adds nothing; only +inf has zero wrong links.

## 12C - reactive participant vs open-loop control

| Rule | Control: N / correct / wrong / ambiguous | Adaptive: N / correct / wrong / ambiguous / inapplicable | Adaptive - control, correct/N (95% CI) |
|---|---|---|---|
| Sequential consensus | 115 / 97 / 0 / 18 | 113 / 94 / 0 / 16 / 3 | -1.2 (-6.5 to 3.6) |
| Ranking, calibrated | 115 / 97 / 0 / 18 withheld | 113 / 94 / 0 / 16 withheld / 3 | -1.2 (-6.5 to 3.6) |
| Ranking, forced | 115 / 115 / 0 / 0 | 113 / 110 / 0 / 0 / 3 | -2.7 (-8.0 to 0.0) |
| Single-call | 115 / 97 / 0 / 18 | 113 / 94 / 0 / 16 / 3 | -1.2 (-6.5 to 3.6) |
| Model timing | 115 / 93 / 0 | 113 / 92 / 0 | 0.5 (-7.0 to 7.8) |

Per application, consensus correct/N (control; adaptive): AnythingLLM 35/35; 30/33. Chat UI 40/40; 40/40. Flowise 22/40; 24/40.
Focal calls linked: control 28/28, adaptive 26/27 (difference -3.7 points, -10.7 to 0.0). Wrong links between requests of the
same participant: 0; between participants: 0. Pairs with focal and copy overlapping in both arms: 14, with 48/56 and 50/56
correct and no wrong link. Copy minus focal start: adaptive 0.2 s in 12 batches, 10-54 s in 18; control from -140 s to +140 s.
Groups per batch: 1 in 35, 2 in 21, 3 in 4. Tasks without a scored call: 4 batches per arm. One-sided 95% bound for a batch
with a wrong link among deciding batches: 9.5% control, 9.8% adaptive (per arm; pair members are not independent).

## Which v21.1 claims change
- Strengthen: "no observed wrong link" now also holds on 468 multi-step calls and 228 calls with an imitating participant.
- Scale down: the advantage of consensus over ranking. It holds against forced ranking (12 wrong in Study 3, 18 in 12B) but
  not against a ranking with a threshold learned on earlier data, which matched consensus (526 vs 524; 148 vs 148).
- Scale down: multi-step recovery. Consensus recovers links that the single-call rule cannot (148 vs 0), but only for
  one-proposal-at-a-time chains: 60% of the calls were inapplicable. Coverage 31.6%, not the 90% of Study 3.
- State as a limit: parallel tool proposals are common with this model (55 of 180 tasks sent calls in parallel; 279 of 468
  calls fell in groups with a multi-proposal reply) and are outside the rule.
- Keep, with its scope: the imitation result is null for a reactive policy too; Chat UI never reacted; no claim of
  robustness to an adversary that learns from attribution errors.
