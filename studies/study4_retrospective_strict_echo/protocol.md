# Phase 13 protocol - retrospective, post hoc (local freeze; not prospective, not preregistered)

Question. In Study 4 (Phase 12B) 279 corroborated calls were inapplicable to sequential consensus. How many can be attributed
to the right user request if a model reply may propose several calls? How many new links are wrong, how many stay undecided?
Known before this analysis: every aggregate of Phase 12 (148/0/28/279/13 of 468; forced ranking 158/18; per application),
and, from label-free development on the Phase 12 traces, the decision counts of the new rule (main variant 294 assigned,
64 ambiguous, 102 inapplicable, 15 missing of 475 calls; secondary 382/78/0/15). No label was opened during development.
Offline only: no application, model, proxy or container is started; no trace is generated.

Inputs (read-only): phase12/study/B/units (60 batches: raw_B, raw_C, adapter_C for the predictor), phase12/pred_B (sealed
Phase 12 predictions, used for parity), phase12/results/12B_calls.csv and 12B_tasks.csv (labels and historical outcomes,
scoring only), phase12/manifest12B.csv (strata, scoring only), phase12/calibration/threshold.json (full precision),
phase11/lib/rules.py (unchanged: loader, sequential rule, matching filter, ranking). Hashes in inputs13.json.

Separation. predict13.py reads only raw_B, raw_C, adapter_C from copies under random names and writes predictions for every
observed call of the 60 batches (weak references included). score13.py opens labels after the SHA-256 of the predictions
is recorded. The 279 cohort is identified only in scoring, by batch + call flow, from the Phase 12 call table.

Rule (lib/rules13.py, METHOD.md). multi_proposal_consensus: a history is a succession of turns; a turn is one model reply
with k >= 1 proposals and the unique later model request whose trailing block of tool messages returns them; every returned
proposal is a slot; calls are matched to slots by name suffix, equal arguments, end of the proposing reply <= call start and
call result <= start of the returning request; histories are matched to tasks by the window of the whole history and the
historical reply test over all identifiers of the history and the final answer; only edges of some perfect matching are kept;
a call is assigned when all supported histories of its supported slots have one task. Groups, 50 ms padding, both MCP
destinations, first parseable JSON-RPC result, missing-result rule and outcome categories are those of Phase 12.
  main variant "all": the follow-up returns all and only the k proposals, once each, any order.
  secondary variant "echo": the follow-up returns a non-empty subset and its echoed assistant message lists exactly the
  returned identifiers (AnythingLLM keeps one proposal of a multi-proposal reply and discards the others). Fixed here from
  the observed request format, before any label was opened. Reported next to the main variant, never instead of it.
Abstentions (first failing prerequisite): identifier_reused, duplicate_or_missing_return_id, followup_without_proposal,
return_spans_several_turns, several_followups, return_without_assistant_turn, partial_return_of_echoed_turn, partial_return,
missing_followup, followup_without_response, cycle, chains!=requests; no perfect matching = inconsistent.
Groups with no multi-proposal reply and no multi-result return are decided by the unchanged historical rule (explicit
compatibility path); the general code is also run on them as a diagnostic.
Ranking: phase11 ranking_sequential unchanged, on the extended histories; cost once per call; margin = cost increase for
another task of that call; threshold 0.6436477831884986 s^2 from Study 2, assign iff margin >= threshold, no recalibration.
Oracle: exhaustive enumeration (lib/brute13.py), limit 2,000,000 call-slot assignments per group, on every group decided by
the general path; compares task sets per call and ranking margins; labels not used.

Outcomes (disjoint, sum to N): correct, wrong, ambiguous, inapplicable, inconsistent, missing, threshold_abstention.
Cohorts: 468 corroborated calls; the 279 historically inapplicable. Exploratory main outcome: outcomes of the main variant on
the 279. Mandatory: totals on 468 next to 148/468; before/after matrix; per application, tasks 2/4, steps 2/3, observed
structure (private hook timeline of Phase 12: one call per model turn / joint proposals sent serially / sent overlapping).
Tasks: Phase 12 definition of "expected sequence realised" unchanged; a task is complete only if its reference is complete
and every call is correct. Slot uniqueness: assigned calls with more than one supported slot.
Statistics: 10,000 paired resamples of whole batches within application x tasks x requested length, seed 13091, the 279 mask
applied inside each replicate, ratios recomputed, undefined replicates counted; percentile 95% intervals. With no wrong link:
1 - 0.05^(1/b), b = batches with a decision in the cohort (binomial assumption). No claim beyond these 60 batches.
Regression check (separate): the same predictor on the 120 main batches of Study 3 against the sealed Phase 11 predictions.
Any defect found after the freeze: deviations.md, both versions kept, impact quantified.
