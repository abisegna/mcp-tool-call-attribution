# Join keys and fields
Join keys: E9-A rows join on (`unit`, `operation_id`, `attempt_id`); E9-B rows on (`unit`, `call`), with `flow_id` as the recorded
request. `unit` is the manifest id (part, application, cell, block).

| column | meaning |
|---|---|
| app | V06 AnythingLLM, V07 Chat UI, V08 Flowise, V09 RAGFlow |
| block | replicate (1-5) |
| planned_order, realized_order, order | C cancel applied before the write; W write before the cancel |
| signal | origin of time: notification or disconnect |
| effect, effect_rows | rows in the provider's effects table (independent read) |
| view, deadline, verdict | A0-A3 (and A0_naive); immediate/+1s/+5s/+30s; COMMITTED, FINAL_NO_EFFECT, UNKNOWN |
| o1, o2, o3 | frozen Phase 7 observer labels |
| conversation, n, profile | shared/separate; tasks in the batch; P1 fixed delay, P2 per-call delays |
| method | window_args, content_only, full, no_app_rules (frozen); H, L, G, T, M, F (supplement) |
| decision, result | assigned/ambiguous/abstain/incoherent; correct/wrong/... /no_reference |
| reference | strong (two signals agree), weak (one), conflict, none |
| one_call_per_task | batch has exactly one call per task and no task error |
| N, correct_over_N, coverage, precision | calls with usable reference; correct/N; (correct+wrong)/N; correct/(correct+wrong), NA if none |
| boot_2.5, boot_97.5 | percentile bootstrap over whole batches within cell, 10000 resamples, seed 9 |
| reason (exclusions.csv) | why a unit is left out of the primary paired comparison (disconnect origin) |
