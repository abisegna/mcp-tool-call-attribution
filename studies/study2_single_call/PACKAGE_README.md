# Phase 10: attribution of MCP tool calls to user requests

Start here: SINTESI_IT.md (Italian, one page), PHASE10_FOR_PAPER.md (numbers, sources, proposed edits), deviations.md.
Frozen before collection: protocol.md, analysis_plan.md, analysis_plan_10A.md, ground_truth.md, baseline_fidelity.md, versions.md,
core/, FROZEN10.json (`python3 freeze10.py check`, needs the original tree).

## Rebuild the score tables (offline)
    python3 reproduce_tables.py
Standard library only. Rebuilds results/10A, results/10B and the three post hoc score sets from calls.csv and compares bytes.
It reproduces scores. Regenerating predictions, the reference or the descriptive tables in results/10B_extra needs the private package
(captured traffic, hooks, keys), the baseline sources (cited in baseline_fidelity.md, not redistributed) and their Python environment.

## Layout
results/10A, results/10B        frozen results (primary)      results/10B_extra   batches, tasks, timing, candidates, costs
posthoc/10B_results             S1: baseline adapter fixes     posthoc/S2_results  S1 + both MCP servers
posthoc/10B_weak_results        weak reference counted         tenB/manifest_planned.csv, results/10B_extra/manifest_executed.csv
