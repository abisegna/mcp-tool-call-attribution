# Phase 10 protocol (local freeze; NOT a public preregistration)
Manuscript: JISA_v13.pdf (SHA-256 cfdc2fc8...0ab2). CPU only, synthetic data, lab services, mitmproxy, one application at a time,
Qwen2.5-3B-Instruct Q4_K_M, 4 slots, temperature 0.2. No paid resource. No earlier run is repeated.

## 10B collection
150 batches, 450 planned tasks (manifest_planned.csv, seed 10092). Main: 120 batches = AnythingLLM 1.21.0, Chat UI cac5329,
Flowise 3.1.4 x shared/separate conversation x 2/4 tasks x P1 (2 s) / P2 (0.5-3.5 s plan drawn in the manifest) x 5 blocks.
Diagnostic: 30 batches, shared, P1, 2/4 tasks x 5 blocks x 3 apps: lookup_product and check_status (same argument schema),
half of the tasks each, order randomised; prompts do not name a tool. Residual clue: answers of the two tools differ in wording.
New products EXP-400..549, four new main formulations, two per diagnostic type, llama seeds 211/223/227/229/233.
Application order: Flowise (image already on disk), AnythingLLM, Chat UI (disk limit); cells shuffled inside application and block.
A scientific batch is never retried or replaced. Three consecutive batches not completed stop the collection.
Capture, adapters and application configuration are those of Phase 9 (copy in tenB/work). Changes in the copy: 150+10 new
catalogue records; the private hook also logs model requests (event model_send) for the assumption audit. The hook change was
made after the smoke batches and was not smoke-tested.

## Rules
F: frozen Phase 9 procedure (chain9.py, unchanged). M: Phase 9 supplement M (stream end). R: M with the MCP call output time replaced by
the first chunk after which the JSON-RPC response with the request id and result/error is completely parseable (complete
newline-terminated SSE data line, or complete JSON body). No other change: same disjointness, identifiers, suffix tool-name test
(the six tool names of a server are not suffixes of one another, so the suffix test cannot create false uniqueness), arguments, client
link. A call without a parseable result makes R and T_result report missing_input (no silent substitution by stream end).
M_noname / R_noname: identical without the name test. T / T_result: model timing only. G: windows one-to-one. window_args: historic.
Tolerance 0.05 s as before; equal timestamps are compatible with both orders.
Decision: assigned only if all admissible reconstructions agree; several = ambiguous; none = incoherent; calls != requests =
precondition_violated; missing input apart. Exact enumeration.
Baselines: TraceWeaver (authors' code, commit ee8dff3d62eb145f5d50352cc5cc50649c173cd5, Apache-2.0) and CrossTrace (our reimplementation of arXiv:2508.11342v1),
exactly the variants, adapters, tie rules and abstention thresholds (tenB/tau_frozen.json) of 10A; see baseline_fidelity.md.
Neutral events are pooled per application and design group (main / diagnostic) for the baselines.
