# replica_strict - feasibility plan for Arm A (written and committed before any test with the candidate)

Date: 28 December 2026. Not a public preregistration: a local commit with hashes.

## One candidate
Qwen2.5-7B-Instruct, GGUF Q4_K_M, Docker Hub ai/qwen2.5:7B-Q4_K_M, blob sha256
7848e617403f9c800ec80c974126803ec949388869dcd3d6ff6e886de0576b9b, 4,683,073,952 bytes (same registry and quantisation as the
Study 6 weights, whose blob 48f4925d... equals the file used in Study 6). Model id M5, added in memory by run_rs.py.
Same family as the Study 6 model: a positive result shows transfer to another model of the Qwen family, not to another family.
Other families were already tried in Phase 16 (Granite 4.0 H Tiny, Mistral 7B v0.3, Mistral Nemo): none is proposed again.
No second candidate will be tried for Arm A if this one fails.

## Unchanged from Study 6 (Phase 14)
Applications and images (AnythingLLM 1.21.0, Chat UI cac5329, Flowise 3.1.4), capture points C and B (mitmproxy 12.3.2), MCP
destinations, llama.cpp build, 4 slots, temperature 0.2 per request, 2 s tool delay, shared conversation, common start,
time-outs, runner (phase12/run12.py executed unchanged). Rules: lib/rules.py, rules13.py, brute13.py with the SHA-256 recorded in
phase14/versions14.json; ranking threshold 0.6436477831884986 s^2 from phase12/calibration/threshold.json (hash checked by the
scorer). predict.py = phase14/predict14.py (one comment changed); score.py = phase14/score14.py with the bootstrap seed read from
the environment; analysis.py = phase14/analysis14.py; extra.py = phase16/extra16.py. Before the freeze the predictor and scorer are
re-run on the Study 6 units and must reproduce its sealed prediction hashes and call table.
Differences: the model; records outside the stock table (see make_manifests.py); seeds.

## Six technical checks (A/manifest_A_smoke.csv), excluded from every analysis
One per application and requested length (2, 3), two concurrent requests, smoke-only wording, records EXP-2091..2096, seed 857.
Each is run once. Recorded per check: client errors; calls captured; replies with proposals and with several proposals; type of
return of each multi-proposal reply (complete, partial, none, several follow-ups); serial versus overlapping sending of the
calls of one reply; requests whose calls follow the expected dependent sequence (supplier lookup, catalogue search, and for
three steps stock lookup), from the private reference; whether capture files and both reference routes are produced.

## Admission criteria (all three)
1. In every application at least one request completes the expected dependent sequence.
2. Capture (C and B) and the reference (two routes) work in every check.
3. In at least two applications at least one natural reply with several proposals whose results are all returned.
Coverage, correctness and gain of any rule are NOT consulted for admission and are not computed on the checks.
No prompt asks for grouping; no wrapper synthesises calls. Several proposals in one reply are not evidence of parallel execution.
The selection conditions the replication on the system exercising the mechanism: this is stated wherever Arm A is reported.

## If not admitted
Arm A stops; the reason is reported per application; the 60 batches are not run. Arms B and C proceed.

Weights downloaded before the first check: 4,683,073,952 bytes, SHA-256 7848e617403f9c800ec80c974126803ec949388869dcd3d6ff6e886de0576b9b.
Code check before the checks: predict.py reproduces the 3,808 sealed prediction rows of Study 6; score.py (seed 14091) reproduces its call, method, task, turn and paired tables byte for byte.
