# Baseline fidelity
## TraceWeaver (Ashok et al., SIGCOMM 2024, doi:10.1145/3651890.3672254)
Paper: author copy sachin.cs.illinois.edu/papers/traceweaver-ashok-sigcomm24.pdf, SHA-256 e03194f4...6f0f.
Code: github.com/Sachin-A/TraceWeaver commit ee8dff3d62eb145f5d50352cc5cc50649c173cd5, Apache-2.0. Entry: TraceWeaverV3.FindAssignments, method
"MaxScoreBatchSubsetWithSkips" (predictor index 10 of executor.py, the one the experiment scripts run as the full system).
| paper step | function executed | parameters | adaptation | consequence |
|---|---|---|---|---|
| dependency graph | invocation_graph argument | model->mcp->model (mcp variants: one node) | given from application design; the artifact's executor derives it from ground truth | no true link used |
| time pruning | FindTopKAssignments / cutoffs | containment in the incoming span | none | |
| delay distributions, iteration | BuildDistributions, ComputeEpPairDistParams3/5 (GMM) | as in code; numpy and random seeded 0 | seed added | deterministic runs |
| scoring | ScoreAssignmentAsPerInvocationGraph | top K = 5 | none | |
| joint selection | BuildMISInstance, Gurobi_MIS | weights as in code | solver gurobipy 14.0.0 restricted licence (pinned 11.0.2 licence expired 2025-11-24); gurobi-optimods 1.1.0 | free; instances far below size limit |
| input loading | not used | | our format adapter; ground-truth argument replaced by dummy ("NA") entries | no label reaches the code |
Classification: tw_mcp_*, tw_role_* = original code with format adapter (tw_role uses a payload field to name two model endpoints: the code
has no support for two calls to the same endpoint). tw_pool_* = adaptation (shared span pool, cross-role disjointness in the joint
selection); not run where the code never obtains a delay pair (reported as not applicable).
## CrossTrace intra-service correlation (Phan et al., ICSOC 2026, doi:10.1007/978-981-92-8606-5_14)
No authors' code found (searched 2026-12-26; an unrelated repository has the same name). Source: arXiv:2508.11342v1 (published version
not accessed). Classification: documented reimplementation (core/crosstrace.py); ct_pool_* = adaptation. Cross-service TCP/eBPF
identifiers are not simulated.
| paper step | code | parameters | choice where unspecified |
|---|---|---|---|
| candidates, Eq. 1-2 | structural(), means() | delta = 4; mean delays as difference of averages | threshold on every delay; pool: means over structural candidates |
| high-certainty set, Eq. 3-4 | run() | D = 0.2; top candidate without conflict | single candidate = certain; fallback to all top candidates if < 2 |
| distributions | fit() | normal, log-normal, exponential, else GMM 1-20 by BIC | KS p >= 0.05 and BIC (paper also names AD and chi-square without a rule) |
| score, Eq. 5 | run() | sum of log densities | ties by opaque id |
| greedy assignment, conflicts | run() | order by top-two margin | group = holders of the top choice; most served requests, then highest total |
Not reproducible from the paper: the exact conflict search and goodness-of-fit decision. No authors' example is available for comparison.
## Synthetic checks
core/test_baselines.py: unique, symmetric, conflict, tie, repeated endpoint, result before stream end.
