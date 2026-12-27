# Studies 4 and 5, and the ranking threshold

Working id: `phase12`. Three parts, named A, B and C in the files.

| Part | Paper | Content |
|---|---|---|
| 12A | ranking threshold | margin threshold learned on Study 2 (`calibration/`), applied to Study 3 |
| 12B | Study 4 | 60 batches, 180 tasks, dependent multi-step requests; 468 scored calls, sequential consensus 148 correct, 0 wrong |
| 12C | Study 5 | a participant reacting to another user's traffic, paired control and adaptive batches |

- Plan: `protocol.md`, `manifest12B.csv`, `manifest12C.csv`, `FROZEN12.json`
- Sealed predictions: `pred_B/`, `pred_C/`
- Results: `RESULTS.md`, `results/`; numbers quoted in the paper: `claim_map.csv`
- Changes and limits: `deviations.md`, `PROBLEMS.md` (one scoring fix after the freeze; originals kept in `frozen_originals/` and `results_frozen_code/`)
- Recount: `reproduce.sh` (run through the top-level `reproduce.sh`)
