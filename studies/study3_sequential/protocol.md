# Phase 11 protocol (local freeze; not a public preregistration)

Manuscript v20 (inputs/v20.pdf). CPU only, synthetic data, lab services, mitmproxy, one application at a time. No Phase 9, 10 or 10.1 file
is modified. Step 0 (verify_v20/) reproduced the v20 numbers before this protocol was written.

## Collection (manifest_planned.csv, seed 11002; 400 batches)
Applications: Flowise 3.1.4, AnythingLLM 1.21.0, Chat UI cac5329. Collection is split over five machines of the same cloud type
(change requested by the author before the freeze, to shorten it): this machine = Flowise, all arms; four fresh machines =
AnythingLLM main+model2+stag, AnythingLLM orig+adv+fault, Chat UI main+model2, Chat UI stag+adv+fault. Manifest order is kept inside
each job; machine is confounded with (application, arm group) and this is reported. Each fresh machine verifies the frozen lab files
(freeze11.py check-lab) and runs three smoke batches of its application before collecting; Chat UI is first smoked after the freeze. New products EXP-600..939, four new formulations,
model seeds 307, 311, 313, 317, 331. Model M1 = Qwen2.5-3B-Instruct Q4_K_M, 4 slots, temperature 0.2.
| arm | batches | design |
|---|---|---|
| main (Study 3) | 120 | 40 per application: three complete blocks of shared/separate x 2/4/8 tasks x P1 (2 s) / P2 (0.5-3.5 s), plus 4 cells drawn once |
| stag | 40 | 8 tasks, exponential inter-arrival with mean 8 s or 24 s, no barrier |
| adv | 40 | victim and adversary, separate conversations, same text: copy sent 0.2 s after the victim, or 0.2 s before |
| fault | 90 | application x {BADJSON, TMO, E500} x 10; 4 tasks, shared conversation, P1; one fault on the first tool call |
| orig | 80 | AnythingLLM: formulations of Study 1 / Study 2 x model seeds of Study 1 / Study 2; 5 blocks x shared/separate x 2/4 tasks, P1; same products in the four cells |
| model2 | 30 | shared, P1, 2/4 tasks, 10 per application, M2 = Granite-4.0-H-Tiny Q4_K_M, 4 parallel slots (llama.cpp) |
Faults: BADJSON = the arguments of the first tool call emitted by the model are corrupted between model and observer
(lab/badjson_addon.py); TMO = the MCP server never answers and drops the connection after 150 s; E500 = the server answers HTTP 500
before execution. TMO and E500 act only on calls to the first MCP server (9700), where the application sends its catalogue calls. They are added in the phase11 copy of the MCP server; the existing faults.py has no such modes.
A scientific batch is never retried or replaced. Three consecutive batches not completed stop the collection.

## Rules (lib/rules.py, predict11.py)
Both MCP servers (ports 9700, 9710) are read. Batch = connected component of the padded client windows (50 ms).
- Primary: sequential rule (v20 §3.5), its prerequisites are its applicability test.
- Secondary: revised single-call rule (§3.4); model timing; margin ranking (cost of §4.3) on the single-call histories and on the
  sequential histories, forced choice; the stronger applicability screen (§5.2.3), reported, not used to filter.
- Predeclared variants sequential_fallback and single_call_fallback: a call without a parseable JSON-RPC result takes the end of its
  HTTP exchange. The primary rules report "missing" for the whole batch in that case.
- Baselines: TraceWeaver (authors' code, commit ee8dff3d) and our CrossTrace reimplementation with the two Phase 10 adapter fixes;
  role, MCP-only and pooled variants; forced and with the thresholds of lib/tau_frozen.json (first-study labels). Pools per application and arm.

Interpretation choices, fixed here: the stronger screen never gates a decision; if calls and proposal slots differ the sequential rule
reports "inconsistent"; one call without a parseable result makes its whole batch "missing"; a textual reply hit is searched over all
requests and then intersected with timing (in the sequential rule any identifier of the chain counts); ranking ties follow the order of the
client records, and a margin below 1e-9 s^2 is a tie; calls starting outside every client window are "missing" and stay in N.

## Outcomes and analysis (score11.py)
Primary: correct / wrong / ambiguous / inapplicable (inconsistent and missing shown apart) of the sequential rule over ALL main batches,
no filtering on the number of calls. N = calls with a strong reference. Intervals: 10,000 bootstrap resamples of whole batches within
application x conversation x tasks x profile, seed 10091, paired. Zero-error batches: one-sided 95% Clopper-Pearson. Arms are never pooled.
Reference: as in Phase 10 (two association routes sharing the application's asynchronous context); only strong labels are scored.
Order: collect all -> blind predictions and hashes -> reference -> scoring. No intermediate look at rule results; collection checks use
only completion status and the private application record. Defects found after the freeze go to deviations.md and both results are reported.
