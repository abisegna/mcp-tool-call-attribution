# 12A - calibrated ranking: plan fixed before the threshold is selected

Declared: the aggregate results of Study 3 were known. In addition, before this plan was written, a preliminary script
(prelim/calibrated/calibrated_ranking.py) had already applied a different Study-2 rule (keep if margin > largest wrong margin,
0.4102702236341429 s^2) to Study 3 and shown 526 correct / 0 wrong. The Study 3 application below is therefore post hoc.
Only 12B and 12C are prospective for the threshold.

Data. Calibration: the 120 main batches of Study 2 (phase10/tenB/study/units/T-*), both tool destinations, reference
phase10/posthoc/S2_reference_private.csv (strong labels only). Verification: the 120 main batches of Study 3
(phase11/pred/predictions.csv, arm main, sealed margins; reference phase11/reference_private.csv). No diagnostic, no other arm.
Code. phase11/lib/rules.py unchanged: load (ports 9700, 9710), sequential, ranking_sequential. Margin = increase of the global
cost when the call is forced to another task; inf if no alternative; unit s^2; full float precision (repr).
Step 1. Study 2 predictions (consensus decision, forced task, margin) are computed without labels and sealed (SHA-256) first.
Step 2. Parity: Study 2 consensus 349/70/0 of 419 (113/20 of 133 in the 25 batches where the single-call rule is inapplicable);
Study 3 consensus 524/58/0 of 582, forced ranking 570/12; forced ranking agrees with every consensus link; threshold inf
reproduces consensus call by call; no ranking decision without an admissible history. Any difference is reported before use.
Step 3. Selection, Study 2 only. Candidates: "forced" (assign every ranked call), every distinct finite margin observed, +inf.
Assign iff margin >= threshold; ties are never split; a missing margin is never inf. Among candidates with 0 wrong links on
Study 2 take the one with most decisions; if equal, the highest. If inf wins it is declared. If none qualifies: calibration failed.
Written to calibration/threshold.json (inf encoded as the string "Infinity"), sealed, never modified.
Step 4. Apply unchanged to Study 3 (post hoc), later to 12B and 12C separately. No recalibration of any kind.
Outputs per sample: consensus, forced, calibrated: N, correct, wrong, withheld, coverage, risk, extra links over consensus
(correct, wrong, wrong/extra), full curve with the transferred threshold marked. Any threshold picked on the Study 3 curve is
descriptive. Intervals: 10,000 paired resamples of whole batches within application x conversation x tasks x delay profile,
seed 12091, ratios recomputed from counts; undefined replicates counted.
