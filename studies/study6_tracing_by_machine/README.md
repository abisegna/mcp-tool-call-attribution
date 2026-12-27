# Tracing adaptations on Study 6, one pool per application and machine (retrospective)

Working id: `phase15_1`. Same events, adapters and thresholds as `../study6_tracing_pooled`; only the pool key
changes. Native settings: TraceWeaver 44 correct and 62 wrong; CrossTrace 74 correct and 79 wrong.
Of the 38 links that had crossed machines, 4 became correct, 5 stayed wrong and 29 became abstentions.

- Plan: `protocol.md`, `FROZEN15_1.json`; the code change: `wrapper.diff`
- Sealed predictions: `pred15_1/`
- Results: `RESULTS.md`; both poolings side by side in `results/methods_by_pooling.csv`; fate of the cross-machine links in `results/old_cross_machine_links_fate.csv`; `claim_map.csv`
- Changes and limits: `deviations.md`, `PROBLEMS.md`
