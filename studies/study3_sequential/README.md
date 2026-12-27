# Study 3 - sequential consensus

Working id: `phase11`. 120 main batches (574 requests, 584 calls) with two, four or eight concurrent requests,
plus five separate arms: staggered arrival, imitation, faults, request wording, second model.
Sequential consensus attributed 524 of 582 scored calls with no wrong link observed.

- Plan: `protocol.md`, `manifest_planned.csv`, `FROZEN11.json`
- Rules: `lib/rules.py`; tracing adapters: `lib/tw_adapter.py`, `lib/crosstrace.py`, thresholds `lib/tau_frozen.json`
- Sealed predictions: `pred/`
- Results: `RESULTS.md`, `results/` (`calls.csv` per call; `step1_*` main workload, `step2_*` staggered and imitation, `step3_*` faults, `step4_*` wording, `step5_*` second model)
- Changes and limits: `deviations.md`, `PROBLEMS.md`
