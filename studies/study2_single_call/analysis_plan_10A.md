# 10A - offline comparison with tracing methods on the Phase 9 E9-B batches (retrospective)
Registered before any Phase 10 scoring. Already known to the author and to the implementer: all Phase 9 aggregates (F 62/90 and 294/360,
M 66/90 and 284/360, T 50/90 and 229/360, result-arrival sensitivity, five mixed-name and five stream-closure batches) and manuscript v13.
The reading control core/reconcile.py reproduced those counts today. The baseline adapters were run on the Phase 9 events to check that
they execute and are deterministic; no accuracy of a baseline had been computed.

Unit: observed call. N = calls with strong reference (Phase 9 private reference). Batches are the resampling unit.
Inputs: neutral events (opaque ids, shuffled order, proxy timestamps); batches of one application pooled (non-overlapping in time);
batch boundaries are not given to the baselines and are implied by time containment.
Call graph (from application design, not from true links): model -> MCP tool -> model. Only the link MCP call -> request is scored.

Variants (fixed now): {tw, ct} x {mcp, role, pool} x {end, res}.
  mcp  = only the MCP egress span per request (native use; temporal; model spans omitted)
  role = first and final model exchange separated by a payload field (last message is a tool result) - uses content
  pool = both model roles drawn from one pool, temporal only - adaptation
  end  = MCP span ends at the last stream chunk (transport semantics); res = at the arrival of the result (reads the payload)
Primary comparator of each baseline: <b>_role_res (all original stages, most informative input). Others are secondary and all reported.
Primary contrasts (descriptive): R minus tw_role_res and R minus ct_role_res, percentage points of N, P1 shared; also all conditions.
Information-equal comparisons: T_result versus *_pool_res and *_mcp_res; T versus *_end.

Modes. Native: the method's own decision (both baselines always decide when they have a candidate, so forced ranking equals native;
calls without an assignment or assigned to several requests are reported as such and not filled arbitrarily; ties: opaque id order).
Abstention: accept a decision when score margin > tau, margin = best score of candidates giving the chosen link minus best score of
candidates giving another one (infinite if none). tau = largest margin of any wrong decision on calibration data (ties stay together;
no wrong decision: accept all). Calibration for 10A: 5-fold by block (block b is scored with tau from the other four). For 10B: tau from
all of 10A. Risk-coverage curves are reported for every variant. No threshold is chosen on test labels.
Our methods: F, M, R, M_noname, R_noname, T, T_result, G, window_args; no ranking exists for them, so no forced mode.
Metrics: correct, wrong, ambiguous, incoherent, not applicable, precondition violated, missing input, no assignment, conflict,
abstained (one reason per call, summing to N); C/N, W/N, (C+W)/N, W/(C+W), C/(C+W) (NA if denominator 0); batches all correct / with an
error / with no decision; paired matrices; bootstrap 10,000 whole batches within cell (app, conversation, n, profile), seed 10091.
