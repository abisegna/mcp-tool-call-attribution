# Arm B - heterogeneous requests with the Study 6 model (frozen before the first batch)

Local freeze with hashes and commit (FROZEN_B.json); not a public preregistration. Synthetic workload.
Question: how much of the gain of strict consensus remains when the arguments already help to tell the requests apart?

Design (B/manifest_B.csv, seed 27102; B/catalogue_B.csv): Qwen2.5-3B-Instruct Q4_K_M (Study 6 weights, sha256 48f4925d...),
3 applications x {2,4} concurrent requests x {2,3} requested steps x 3 profiles = 36 batches, 108 requests, one batch per cell:
 H1 different products with pairwise different suppliers (same wording);
 H2 different products with the same supplier (same wording): the second step can coincide;
 H3 the same product asked with different wordings: expected arguments equal.
Everything else as in Study 6 (images, capture, engine, 4 slots, temperature 0.2, 2 s tool delay, shared conversation, common
start, time-outs). Order randomised inside each application; profile seeds 829, 839, 853; 84 records EXP-2101.., each used in
one batch. No request identifier is added to prompts or arguments. Wordings 1-2 are those of Study 6; wordings 3-4 are new
(needed for H3 with four requests). One machine per application; each batch once; none repeated or excluded.
Catalogue properties verified before collection by B/check_catalogue.py (no violation). Known property of the unchanged Study 6
tool: the catalogue search returns the same list for any query, so the third step asks the stock of the same product in every
profile; H1 therefore separates requests at steps 1 and 2 only.
The assigned profile is kept even if the actual calls depart from the design; actual collisions (same server, tool name and
arguments inside a batch, per step, and across requests by the reference) are measured by B/collisions.py.

Procedures: as Arm A (predict.py, sealed predictions, reference11.py, score.py with RS_SEED=27191 - intervals of the scorer are
not used for cells). Historical rule "window plus arguments" = the single-call control of the predictor (client window, tool name,
arguments and reply test; rules.single_call), reported next to sequential and strict consensus.
Reported per profile and per application (descriptive; one batch per complete cell, no bootstrap inside cells): the classes of
every method on the strongly referenced calls, coverage, risk, weak references, requests without calls; gain of strict over
window-plus-arguments and over sequential; forced and threshold ranking on the strict histories; requests completing the
expected sequence and requests fully attributed.
The comparison with Study 6 is not paired and does not isolate the causal effect of heterogeneity. Not pooled with any other sample.
Clocks: as Arm A (C/c2_clock.md).
