# 10B analysis plan (frozen before the first scientific batch)
Primary condition: main group, shared conversation, fixed delay, both task counts, all applications (30 batches, 90 planned calls).
Primary contrast: R minus F, correct over all calls with strong reference, percentage points; 95% bootstrap over whole paired batches
within cell (app, conversation, n, profile), 10,000, seed 10091; with errors, new false links and abstentions side by side; R also alone.
Key secondary, in this order: R vs T_result; R vs tw_role_res; R vs ct_role_res; also T. Factorial name x output time: R, M, R_noname, M_noname.
All other conditions and totals are secondary. The order is not changed after seeing results.
Diagnostic group: all batches first; then those with really mixed names and equal arguments, with the number respecting the design.
Contrast: R vs R_noname. Never pooled with the main sample.
Metrics and modes: as analysis_plan_10A.md (core/score.py with frozen thresholds).
Zero-error batches: one-sided 95% Clopper-Pearson 1-0.05^(1/B), B = batches with at least one assignment and complete reference.
Assumption audit per batch after predictions are hashed (core/assumptions.py): verified / violated / not_verifiable.
Order: collect all 150 -> blind predictions and hashes -> private reference -> scoring. No intermediate look at results.
