# Fields
Stable keys: unit (batch name {T|N}-{app}-{conversation}-n{tasks}-{profile}-b{block}), call_flow, task_flow (random flow ids), method.
app: V06 AnythingLLM, V07 Chat UI, V08 Flowise. group: main, diag, historic. profile: P1 fixed 2 s, P2 variable 0.5-3.5 s.
calls.csv: decision = output of the method; result = decision scored against the reference (correct, wrong, or the non-decision);
  reference = strong|weak|conflict|none; true_task_flow private-label projection; margin = score gap of the tracing baselines.
Decisions: assigned, ambiguous (several admissible), incoherent (none admissible), precondition_violated (calls != requests),
  missing_input, not_applicable (baseline could not run), no_assignment, conflict, abstain (margin not above frozen threshold).
metrics.csv: N strong-reference calls; counts per decision; C_over_N, W_over_N, coverage=(C+W)/N, risk=W/(C+W); batches_*.
paired_deltas.csv: a, b methods; delta_points = 100*(correct_a-correct_b)/N; boot_2.5/97.5; recovered, lost, errors, new/avoided errors.
timing_events.csv / errors_trace_*.csv: milliseconds from the first task request of the batch.
reconciliation.csv: planned/started tasks, calls received by servers, captured, strong reference, evaluable fraction.
Method names: tw_* TraceWeaver, ct_* CrossTrace; _mcp one tool layer, _role model->tool->model, _pool shared model pool;
  _end call ends at last stream byte, _res at arrival of the result.
Exclusions: none of the 150 batches was excluded, retried or replaced. Failed smoke attempts are in the private package (smoke/failed).
