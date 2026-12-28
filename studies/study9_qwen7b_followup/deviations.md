# Deviations and post hoc elements
- D1. Fifteen machines (application x block) instead of the six or three used earlier; decided before the first batch for speed. Each batch still ran on one machine with one clock.
- D2. The original admission criterion of replica_strict (two applications) was not met; this follow-up was planned afterwards and does not rewrite it.
- D3. The scorer was run on screening checks to read request-sequence, reply and reference columns; model_app.csv also lists their rule outcomes for completeness, without intervals; they were not used for any decision.
- D4. The 13.9% batch bound for Chat UI and the wording check of the time unit are post hoc.
- D5. timing.py was written after the freeze; it reads pre-existing Study 3 data only.
- D6. The Flowise "replies not finished normally" and "rejected model requests" counters are label-free heuristics on raw_B.
- D7. Clock: one system clock per batch (clock source tsc recorded by every worker, wall clock at start and end); no independent offset measurement.
- D8. Not a public preregistration: local commits and SHA-256 manifests only.
