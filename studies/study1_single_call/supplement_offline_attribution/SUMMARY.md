# Offline attribution supplement - summary

**Answer first.** Primary subset (P1, shared conversation, 90 calls): the frozen method F gives **12 more correct links than T**
(+13.3 points, 95% batch bootstrap 5.6 to 22.2) and **62 more than G** (+68.9, 60.0 to 77.8), with **0 new wrong assignments** in both
comparisons and no correct link lost.

| method (P1 shared) | evidence | correct / 90 | wrong | unassigned |
|---|---|---|---|---|
| H | historical window + arguments | 0 | 0 | 90 ambiguous |
| L | local time | 0 | 0 | 90 ambiguous |
| G | global one-to-one time | 0 | 0 | 90 ambiguous |
| T | G + model exchange times | 50 | 0 | 40 ambiguous |
| M | T + generic content/identifier constraints | 66 | 0 | 24 ambiguous |
| F | frozen full method | 62 | 0 | 28 ambiguous |

Increments: G-L = 0, T-G = +50 (model timing is the main source), M-T = +16. F is not nested in M: F-M = -4 mixes several groups of
constraints and is not attributable to one (all 4 on AnythingLLM). All 360 calls: T 229, M 284, F 294 correct; 0 wrong for every method.

**Admissibility of the truth** (checked after predictions were locked, 120 batches): admissible under G and F in 120/120; excluded under
T and M in 5/120 batches, first by the model-timing constraint. These batches produced no solution (16 calls "incoherent"), not wrong
links; this behaviour is not guaranteed.

**Proposed text.** "On newly collected calls with identical arguments, a time window with arguments, and global one-to-one timing,
resolved none. Adding the times of model exchanges resolved 50 of 90 calls; the frozen exploratory method resolved 62 of 90, with no
wrong assignment observed. The result is empirical, from three lab applications and one local model, and does not show that calls are
identifiable in general."

Seen before the plan was recorded: Phase 8 results and development smoke runs; no Phase 9 attribution unit had completed.
Full scopes (profile, conversation, application, 2/4 tasks, strong references): `metrics.csv`, `paired_deltas.csv`.
