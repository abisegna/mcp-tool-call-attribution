# Data dictionary (results/)
calls.csv - one row per observed tools/call. unit, app, tasks, steps_requested, block, call_flow, tool, port, reference
 (strong/weak/conflict/none), true_task_flow, group (component of overlapping client windows); per history set k in
 {sequential, strict, echo}: k_decision, k_reason, k_supported_slots, k_margin (s^2), k_assigned_task, k (outcome),
 rank_k_forced, rank_k_threshold, k_true_in_candidates; single_call, model_timing; cohort flags.
 Outcomes: correct, wrong, ambiguous, threshold_abstention, inapplicable, missing, inconsistent, failure.
turns.csv - one row per model reply with proposals: proposals, tools, followups, returned, return_type (complete, partial,
 none, several_followups), echo_matches_return, is_continuation, returned_positions, omitted_positions. The public table omits the private owner.
tasks.csv - one row per client request: tool_sends, tools, pattern (M model request, T tool send, r result decoded),
 observed_structure, visible_chain, expected_sequence_realised, reference_complete, all_calls_correct_<method>, any_wrong_<method>.
groups.csv - one row per group: label-free structure and reasons for each rule, oracle agreement.
batches.csv, manifest_executed.csv - one row per batch: design cell, seed, record, machine, times, CPU, memory, disk, errors.
methods.csv - one row per scope x method: counts per outcome, correct/coverage/wrong % with 95% intervals, risk, deciding
 batches, batches with a wrong link, bound; for rankings: decisions added (correct, wrong), consensus links lost/changed.
paired.csv - paired differences in points of N with intervals. transitions.csv - before/after counts per application.
discordant.csv - every wrong link, lost link, recipient change, excluded true task. echo_audit.csv - one row per omitted
 proposal of a partial return with private verdict and hook evidence omitted. reconciliation.csv - received, captured, loaded, predicted, reference.
task_totals.csv, turn_totals.csv, slot_uniqueness.csv, coverage_risk_curve.csv, check_counts.json; claim_map.csv (top level).
