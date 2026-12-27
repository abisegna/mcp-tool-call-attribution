# Tracing adaptations on Study 6, one pool per application (retrospective)

Working id: `phase15`. The TraceWeaver and CrossTrace adaptations of Study 3, unchanged, on the Study 6 traffic.
They link at most one call per request, so coverage cannot exceed 38.4% (180 of 469).
Native settings: TraceWeaver 34 correct and 77 wrong; CrossTrace 65 correct and 112 wrong.

- Plan: `protocol.md`, `FROZEN15.json`; fidelity notes: `baseline_fidelity.md`
- Sealed predictions: `pred15/`
- Results: `RESULTS.md`, `results/`, `claim_map.csv`
- Changes and limits: `deviations.md`, `PROBLEMS.md`
- Companion analysis with machines kept apart: `../study6_tracing_by_machine`
