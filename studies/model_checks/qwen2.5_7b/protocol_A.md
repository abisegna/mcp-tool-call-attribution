# Arm A - prospective replication of strict versus sequential consensus with Qwen2.5-7B-Instruct (frozen before the first batch)

Local freeze with hashes and commit (FROZEN_A.json); not a public preregistration.
Question: does the gain of strict over sequential consensus measured in Study 6 reappear with a second model able to do the task?
The model was admitted on technical checks only (A/feasibility_result.md); the replication is conditional on the system
exercising the mechanism (grouped proposals with complete return in at least two applications during the checks).

Design (A/manifest_A.csv, seed 27002): 3 applications x {2,4} concurrent requests x {2,3} requested steps x 5 blocks = 60 batches,
180 requests; identical requests inside a batch; shared conversation, common start, 2 s tool delay, 4 slots, temperature 0.2,
Study 6 wordings (two per length), Study 6 images, engine, time-outs and runner. Block seeds 809, 811, 821, 823, 827; records
EXP-2001..2060; none used before. Six machines (application x blocks 1-3 / 4-5), each batch once, none repeated, replaced or
excluded; every started batch is analysed. Nothing is changed after the checks.
Differences from Study 6: model (Qwen2.5-7B-Instruct Q4_K_M, sha256 7848e617...); records outside the stock table of the fixture.

Procedures: predict.py (Study 6 predictor; reads raw_B, raw_C, adapter_C under random names; no label), predictions sealed and
hashed before the reference is built; reference: phase11/reference11.py (two routes; strong = both agree); score.py with
RS_SEED=27091; ranking threshold 0.6436477831884986 s^2 learned on Study 2, no recalibration.

Primary outcome: difference strict minus sequential in correct attributions, in percentage points of the strongly referenced
calls, with a paired bootstrap of whole batches inside application x concurrency x steps (10,000 resamples, seed 27091),
proportions recomputed on totals. Reported next to it: wrong attributions of both rules.
Secondary, all on the same calls: per-method classes (correct, wrong, ambiguous, threshold abstention, inapplicable, missing,
inconsistent), coverage = (correct + wrong)/N, risk = wrong/decided (undefined without decisions); weakly referenced calls and
requests without calls shown apart; forced and threshold ranking on the strict histories, with the decisions added on ambiguous
calls; requests completing the expected sequence and requests fully attributed (two different outcomes); per application:
replies with proposals, with several proposals, return type, serial/overlapping sending, and the stage at which occasions are
lost. With zero wrong attributions the number of batches with at least one scored decision is always given.
Not pooled with Study 6, Arm B or the Nemo study. Anything not listed here is post hoc and labelled so.
Clocks: C and B timestamps come from two mitmproxy processes on the same machine (one system clock); see C/c2_clock.md.
