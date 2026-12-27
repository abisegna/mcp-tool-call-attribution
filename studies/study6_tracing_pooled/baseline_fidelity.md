# Baseline fidelity (Phase 15)

Components. TraceWeaver: authors' code, commit ee8dff3d (phase10/sources/tw/repo, LICENSE.md in the repository), run through
phase11/lib/tw_adapter.py, variant tw_role_res, solver call FindAssignments("MaxScoreBatchSubsetWithSkips"), fixed random
state; candidate list 5. CrossTrace: our reimplementation of the preprint (arXiv 2508.11342v1, Algorithm 1, Eqs. 1-5),
phase11/lib/crosstrace.py, variant ct_role_res, delay means per batch (the Phase 11 correction), GMM up to 20 components,
candidate list 20. Both files byte-identical to those of Study 3 (hashes in inputs15.json and FROZEN15_manifest.txt); the
defective 10B adapter is not used. Thresholds from phase11/lib/tau_frozen.json: 3.2944265783049147 and 3.589113442732369,
selected on Study 1 labels, strict '>'. Provenance check on Study 3 reproduced: 518/44, 451/3, 383/87, 303/0.

Graph and cardinality. Call graph given to both: client request -> model_first -> mcp -> model_final. The adapters return
ingress_to_mcp, a map from each client request to one MCP span. The projection inverts it: a call is assigned when exactly
one request maps to it. Hence at most one call per request; calls beyond the first of a request can only be unassigned,
or be the single call chosen for a request. Neither code has a native mode with several calls per request in our
adaptation; none was built.
Roles. A model exchange is model_final when its request ends with a tool message (after_tool), otherwise model_first.
In Study 6: 180 model_first, 420 model_final. Intermediate exchanges of a multi-step history are model_final, and a
request that returns several results at once is one model_final exchange: the adapters cannot represent the chain.
Spans and times. Microsecond integers from the same loader as the consensus rules: client window, model exchange start
and end, MCP start and first parseable JSON-RPC result. A call without a parseable result (4, Chat UI) builds no MCP span.
Nothing else is passed: no tool name, argument, proposal identifier or message content beyond the role derivation.
Loss in the conversion: identifiers, names, arguments, the order of proposals, and which result a model request returns.
Pools. One pool per application (application + arm), as in Phase 11. In Study 6 two machines per application ran at the
same time, so batches of a pool overlap in absolute time (12, 11 and 13 overlapping batch pairs); in Study 3 one machine
ran each pool. The adapters therefore could, and did, link calls to requests of another batch (20 and 18 links). We
kept the pooling and scored those links as wrong; no offset was invented. Clocks: each machine's own; opaque ids unique
(1,256 events). CrossTrace estimates delay means per batch and likelihoods per pool.
Candidates and margins. Margin = best score for the chosen call minus best score for another call in the request's list;
infinite when no alternative is listed (did not occur). All 111 scored TraceWeaver decisions and 127 of 177 CrossTrace
decisions came from lists at their size limit, so a missing alternative may inflate margins.
Differences from the original works. TraceWeaver was designed for request-response services with a known call graph and
many requests per service; here the graph is our three-stage abstraction and a pool has 60 requests. The CrossTrace code
is our reading of a preprint without authors' code; unspecified choices are marked [U] in the source. Neither result says
anything about the original systems on their intended workloads.
