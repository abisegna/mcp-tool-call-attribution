# Phase 16 - feasibility plan (written before any test)

Model: IBM Granite 4.0 H Tiny, GGUF Q4_K_M, file granite-4.0-h-tiny-q4_k_m.gguf, 4,230,976,032 bytes,
SHA-256 9811e90b0eecf2b194aafad5bb386279f338a45412a9e6f86b718cca6626c495 (Docker Hub blob ai/granite-4.0-h-tiny, the
pin of phase11/work/models/fetch_models.py). Already on this machine; used in Study 3 (second-model arm, 30 batches,
four slots), where every task produced one call. Family different from Qwen. Licence Apache-2.0.
Why: proposed by the author; already validated with the three applications and the same engine; zero cost.
Selection for capability is declared: the model is admitted to the study only if the technical checks show at least one
natural reply with several tool proposals.

Engine and parameters: the Phase 14 engine, llama.cpp v1.2.0 build of Phase 11, frozen command line of
phase11/work/models/llama_server.py (--jinja, chat template embedded in the GGUF, native tool-call parsing of the
engine), 4 slots, context 8192 per slot, temperature 0.2, CPU only, 4 threads. Model id M2 in the manifest; the runner
phase12/run12.py selects it without code change. No wrapper, no special prompt, no traffic transformation.
Differences imposed by the model: weights, embedded chat template and tool-call syntax; larger file, hence slower
generation on the same CPUs. Applications, MCP servers, tool catalogue, time-outs and capture are those of Study 6.

Technical checks (at most six, excluded from the sample): one per application and sequence length, two concurrent
requests, shared conversation, reserved records EXP-1240..1245, two smoke-only wordings, seed 983.
Recorded for each check, from label-free evidence only: unit completed or not; model exchanges at B; tool calls at
9700/9710; capture files present; hook records present (reference technically constructible); number of model replies
with tool proposals and with more than one proposal (predict-side turn table, no labels).
Not done on the checks: scoring, reading accuracy labels, comparing strict with sequential, tuning anything.

Go criteria (all required): (1) the three applications exchange messages with the model and reach the tools;
(2) capture at C and B and the reference records are produced; (3) at least one natural model reply with two or more
identifiable tool proposals in the six checks. A complete return or a successful attribution is not required.
Stop criteria: no multi-proposal reply, model unusable in an application, or any cost above zero. In that case no
scientific batch is run, an alternative local model of a non-Qwen family is proposed and confirmation is awaited.
Negative checks are reported.

Fixed technical cases: a check that fails for infrastructure reasons (container start, port, proxy) may be repeated once
after the fault is fixed, with the fault documented; a check where the model answers without calling tools counts as
executed. No seventh distinct check.

Resources: 4 CPUs, 15 GB RAM per machine; model about 4.2 GB resident plus 4 x 8192 context. Collection on machines of
the same type as Study 6, one batch at a time per machine; machine recorded per batch.

## Addendum - second candidate, written before any test with it (27 December 2026, after the author's confirmation)

Granite 4.0 H Tiny was not admitted (feasibility_result.md: 0 of 30 replies with several proposals). As fixed above, the
collection was not started and one alternative was proposed and confirmed by the author. No further model is tried if
this one fails.

Model: Mistral 7B Instruct v0.3 (Mistral AI), GGUF Q4_K_M, 7.25 B parameters, file size 4,372,815,808 bytes, SHA-256
8e82de1e92aa0014bc506f8b6bd41a9f8960a45c99b854829ec3c7f14a25d3c0 (Docker Hub ai/mistral:7B-Q4_K_M, the registry of the
other pinned models). Licence Apache-2.0. Family different from Qwen and from Granite. Zero cost, local.
Why: its tool-call syntax is a list ([TOOL_CALLS] followed by a JSON array), so several proposals per reply are native
to the format. Whether it produces them on these requests is unknown and is what the checks establish.
Chat template: the one embedded in the GGUF (SHA-256 e16746b40344d6c5b5265988e0328a0bf7277be86f1c335156eae07e29c82826),
used through --jinja as for the other models; tool parsing by the engine. The template raises an error on non-alternating
user/assistant messages and on tool-call identifiers that are not nine alphanumeric characters; if an application cannot
work with it, that is a negative outcome of the checks, not something to patch.
Engine and parameters: unchanged (llama.cpp v1.2.0 build of Phase 11, 4 slots, context 8192 per slot, temperature 0.2,
CPU). Model id M3. Difference imposed by the model: the frozen launcher of Phase 11 lists M1 and M2 only; run16.py adds
the M3 entry in memory and then executes phase12/run12.py unchanged. No frozen file is modified, no prompt, wrapper of
the traffic or grouping aid is added.

Checks: six new ones (manifest16_smoke.csv), one per application and sequence length, two concurrent requests,
records EXP-1220..1225 (never used), the smoke-only wording, seed 977. Same recorded quantities, same go and stop
criteria, same rule on repetitions as above. Selection for capability is declared: Mistral is admitted only if it shows
at least one natural multi-proposal reply, after Granite failed the same criterion.
