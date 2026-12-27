# Phase 15.1 protocol - sensitivity of the tracing comparison to machine separation (offline, post hoc; local freeze)

Question. Phase 15 pooled, per application, events produced on two machines whose batches overlapped in time, so an adapter
could link a call to a request of another instance. How do the TraceWeaver and CrossTrace attributions change when each
machine is treated as a separate deployment? How many errors disappear because the right origin is found, how many become
abstentions, how many new errors appear?
Status. Post hoc: all Phase 14 and Phase 15 outcomes were known. Both tracing comparisons are retrospective. Phase 15 stays
the original comparison; 15.1 is reported apart. Nothing is started and no traffic is generated.

Only change: the pool key. Phase 15: application x arm (3 pools of 20 batches, 60 requests). Phase 15.1: application x arm
x machine (6 pools: per application 12 batches / 36 requests and 8 batches / 24 requests). Machine from
phase14/manifest_executed.csv (field machine) through the technical map blind batch -> unit; anonymised as m1/m2 in
partition.json, which is the only new input of the wrapper. No labelled table is used to build pools.
Unchanged: the frozen event materialisation phase15/events/events.json (same opaque ids, order, roles, timestamps;
materialise15.py is not run again), adapters (authors' TraceWeaver code at ee8dff3d with phase11/lib/tw_adapter.py;
phase11/lib/crosstrace.py), call graph, roles, result instant, candidate limits 5 and 20, tie-breaks, infinite margins,
projection, thresholds (strictly greater than 3.2944265783049147 and 3.589113442732369, from tau_frozen.json).
predict15_1.py is a copy of phase15/predict15.py with the key changed in event selection, batch_of, raw-output map,
inversion and projection (wrapper.diff). Each of the six pools is run separately and fits its own delays; parameters of the
merged pools are not reused. No per-batch variant, no clock change, no removal of the 38 links, no manual candidate edit.
A technical error is not an abstention. Machine ids are never passed to the adapters.
Because pooling changes both the admissible competitors and the delay estimates, differences are not attributed to one of
the two mechanisms.
Order: freeze -> predictions for the 476 calls x 4 policies (1,904 rows) -> SHA-256 -> scoring with the unchanged
phase15/score15.py (reference of Phase 14, N = 469; 7 calls apart) -> compare15_1.py.
Checks: every event in exactly one pool; event file hash unchanged; no new link across machines (otherwise stop and
diagnose); links across batches of one machine are counted, never deleted; Phase 15 controls recomputed from the archive
(34/77/358/20; 0/0/469/0; 65/112/292/18; 19/20/430/5; 38 native cross-batch links on 32 distinct calls).
Tables: per policy, Phase 15 next to 15.1 (overall, per application, per machine), disjoint categories; fate of the old
cross-machine links (correct / still wrong / no decision by cause); old -> new matrix on 469 calls with recipient changes,
new errors, correct links lost, net changes, also outside the old cross-machine links; lists at limit and infinite margins;
the 59 calls ambiguous for strict and the 374/12/24 other strict outcomes; request level (180).
Uncertainty: 15.1 minus 15 for C/N, W/N and coverage, 10,000 paired resamples of whole batches within application x
tasks x steps, seed 14091; adapters are not refitted in the bootstrap; intervals are descriptive and conditional on the
fitted pools. The ceiling of one call per request (180/469 = 38.4%) is unchanged.
