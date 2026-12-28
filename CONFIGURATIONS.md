# Experimental configurations

Seeds and configurations for the eleven studies and the model checks. The protocol and executed manifest take precedence over comments in the generator. See the tables below for Studies 7–11. The [software inventory](SOFTWARE_VERSIONS.md) and [CSV](software_versions.csv) distinguish VERIFIED, CONFIGURED, INFERRED and UNKNOWN evidence. In particular, the server build for Studies 6–8 and the worker proxy version are CONFIGURED. The Node.js versions and Chat UI release number are UNKNOWN.

## Common setup

| Item | Value |
|---|---|
| Applications | AnythingLLM 1.21.0, Chat UI at revision `cac5329`, Flowise 3.1.4 |
| Model | Qwen2.5-3B-Instruct, Q4_K_M quantisation, llama.cpp on CPU, 4 parallel slots, temperature 0.2 |
| Second model (Study 3 arm) | Granite 4.0 H Tiny, same quantisation and slots |
| Capture | mitmproxy 12.3.2 (CONFIGURED on workers) at the client side and at the backend side of each application |
| Tool delay | fixed 2 s, or drawn in advance between 0.5 and 3.5 s (profile P2, Studies 1-3) |
| Bootstrap | 10,000 resamples of whole batches within design strata |
| TraceWeaver code | commit `ee8dff3d` of https://github.com/Sachin-A/TraceWeaver, through `tw_adapter.py` |
| Tracing thresholds | TraceWeaver 3.2944265783049147, CrossTrace 3.589113442732369, fixed on Study 1 (`studies/study3_sequential/lib/tau_frozen.json`) |
| Ranking threshold | 0.6436477831884986 s², learned on Study 2 (`studies/study4_study5_multistep_reactive/calibration/threshold.json`) |

## Seeds

| Study | Manifest seed | Model seeds, one per block | Bootstrap seed | Source |
|---|---|---|---|---|
| 1 | 20261226 | 101, 103, 107, 109, 113 | 9 | `studies/study1_single_call/protocol.md`, `make_manifest9.py`, `analysis_plan.md` |
| 2 | 10092 | 211, 223, 227, 229, 233 | 10091 | `studies/study2_single_call/protocol.md`, `tenB/make_manifest10.py`, `analysis_plan.md` |
| 3 | 11002 | 307, 311, 313, 317, 331 | 10091 | `studies/study3_sequential/protocol.md`, `make_manifest11.py` |
| 4 | 12002 | 401, 409, 419, 421, 431 | 12091 | `studies/study4_study5_multistep_reactive/protocol.md`, `make_manifest12.py` |
| 5 | 12003 | 433, 439, 443, 449, 457 | 12091 | same files |
| Ranking threshold analysis | - | - | 12091 | `studies/study4_study5_multistep_reactive/protocol.md` |
| Strict and echo on Study 4 (retrospective) | - | - | 13091 | `studies/study4_retrospective_strict_echo/protocol.md`, `score13.py` |
| 6 | 14002 | 503, 509, 521, 523, 541 | 14091 | `studies/study6_validation/protocol.md`, `make_manifest14.py`, `score14.py` |
| Tracing on Study 6 (both poolings) | - | - | 14091 | `studies/study6_tracing_pooled/protocol.md`, `studies/study6_tracing_by_machine/protocol.md` |

In the wording arm of Study 3, AnythingLLM was also run with the model seeds of Studies 1 and 2.

## Freeze fingerprints

Protocols were fixed before each collection; they were not publicly preregistered. The fingerprint is the first
16 hexadecimal digits of a SHA-256 hash.

| Study or analysis | Frozen (UTC) | Fingerprint | Hash of | Check |
|---|---|---|---|---|
| 1 | 2026-12-25 18:14 | `04a29f50ca65fefc` | `studies/study1_single_call/FROZEN9.json` | `sha256sum` of the file |
| 2 | 2026-12-26 09:53 | `e8f37df9640c195f` | `studies/study2_single_call/FROZEN10.json` | `sha256sum` of the file |
| 3 | 2026-12-26 18:08 | `a2de22856134e470` | `studies/study3_sequential/FROZEN11.json` | `sha256sum` of the file |
| 4 and 5, ranking threshold | 2026-12-26 23:41 | `c91f1031025a45e8` | `studies/study4_study5_multistep_reactive/FROZEN12_manifest.txt` | `sha256sum` of the file |
| Strict and echo on Study 4 | 2026-12-27 11:07 | `cc2006e7ba59d75b` | `studies/study4_retrospective_strict_echo/FROZEN13_manifest.txt` | `sha256sum` of the file |
| 6 | 2026-12-27 12:05 | `56f6b9878bc4c7ba` | `studies/study6_validation/FROZEN14_manifest.txt` | `sha256sum` of the file |
| Tracing on Study 6, one pool per application | 2026-12-27 13:26 | `6805467ee1aff9c4` | `studies/study6_tracing_pooled/FROZEN15_manifest.txt` | `sha256sum` of the file |
| Tracing on Study 6, by machine | 2026-12-27 13:40 | `bb6a9d3989b829cd` | `studies/study6_tracing_by_machine/FROZEN15_1_manifest.txt` | `sha256sum` of the file |
| 7 | 2026-12-28 14:04 | `ff46e039d8f1f75c` | `studies/study7_heterogeneous_requests/FROZEN_B_manifest.txt` | original file list in FROZEN_B.json |
| 9 and Llama screening | 2026-12-28 16:54 | `5f578cce5185b80e` | `studies/study9_qwen7b_followup/FROZEN_manifest.txt` | original file list in FROZEN.json |

Each manifest lists the frozen files with their own hashes. Files that are not published (captures, private maps,
collection harness) appear in the manifests but not in this repository.

## Designs

| Study | Batches | Tasks | Concurrent requests | Conversation | Notes |
|---|---|---|---|---|---|
| 1 | 120 | 360 | 2 or 4 | shared or separate | single calls |
| 2 | 120 + 30 diagnostic | 360 + diagnostic | 2 or 4 | shared or separate | diagnostic: two read-only tools with the same arguments |
| 3 | 120 main, plus five arms | 574 in the main workload | 2, 4 or 8 | shared or separate | arms: staggered arrival, imitation, faults, wording, second model |
| 4 | 60 | 180 | 2 or 4 | shared | two or three dependent steps |
| 5 | paired control and adaptive batches | - | - | - | a participant reacting to another user's traffic |
| 6 | 60 | 180 | 2 or 4 | shared | two or three dependent steps; two machines per application, blocks 1-3 and 4-5 |
| 7 | 36 | 108 | 2 or 4 | shared | three profiles varying products, suppliers and wording |
| 8 | 240 fault + 30 control | 810 | 2 or 4 | shared | four interventions and controls, excluding the 30-batch pilot |
| 9 | 60 | 180 | 2 or 4 | shared | 20 Chat UI batches and 20 per transfer control, planned after screening |
| 10 | 40 | 120 | 2 or 4 | shared | independent lookups, 10 batches per application and concurrency level |
| 11 | 40 | 120 | 2 or 4 | shared | search followed by price and specification lookups, 10 batches per cell |

## Studies 7–9 and model checks

Weight fingerprints below refer to GGUF files. The model checks describe screening unless the row explicitly identifies a subsequent descriptive run. Model seeds follow the executed manifests.

| Sample | Model | Quantisation | Weight SHA-256 | Seeds | Synthetic records and source |
|---|---|---|---|---|---|
| 7 | Qwen2.5-3B-Instruct | Q4_K_M | `48f4925de3417c3e259c5b460024ec9907458c52c9a7aab81269a4befd473e5e` | manifest 27102, profiles 829, 839, 853, bootstrap 27191 | 84 distinct records, non-contiguous EXP-2101 to EXP-2328, [catalogue](studies/study7_heterogeneous_requests/B/catalogue_B.csv) |
| 8 | Qwen2.5-3B-Instruct | Q4_K_M | `48f4925de3417c3e259c5b460024ec9907458c52c9a7aab81269a4befd473e5e` | manifest 18002, blocks 701, 709, 719, 727, 733, 739, 743, 751, 757, 761, bootstrap 18091 | 90 records per application, 175 distinct across applications, [manifest](studies/study8_restarts/manifest_live.csv) |
| Screening | Granite 4.0 H Tiny | Q4_K_M | `9811e90b0eecf2b194aafad5bb386279f338a45412a9e6f86b718cca6626c495` | 983 | EXP-1240 to EXP-1245, [checks](studies/model_checks/granite_mistral7b/feasibility_checks.csv) |
| Screening | Mistral 7B Instruct v0.3 | Q4_K_M | `8e82de1e92aa0014bc506f8b6bd41a9f8960a45c99b854829ec3c7f14a25d3c0` | 977 | EXP-1220 to EXP-1225, [checks](studies/model_checks/granite_mistral7b/feasibility_checks.csv) |
| Screening and descriptive run | Mistral Nemo Instruct 2407 (12B) | Q4_K_M | `3fd3b27ec12a4e53bc76df42eefadfdcda5ee278b1ce06882f2cfa37672aa5cc` | screening 971, manifest 16002, blocks 601, 607, 613, 617, 619, bootstrap 16091 | screening EXP-968 to EXP-973, descriptive EXP-1060 to EXP-1099 and EXP-1193 to EXP-1212, [protocol](studies/model_checks/mistral_nemo/protocol.md) |
| Screening | Qwen2.5-7B-Instruct | Q4_K_M | `7848e617403f9c800ec80c974126803ec949388869dcd3d6ff6e886de0576b9b` | 857 | EXP-2091 to EXP-2096, [checks](studies/model_checks/qwen2.5_7b/manifest_A_smoke.csv) |
| 9 | Qwen2.5-7B-Instruct | Q4_K_M | `7848e617403f9c800ec80c974126803ec949388869dcd3d6ff6e886de0576b9b` | manifest 27002, blocks 809, 811, 821, 823, 827, bootstrap 27091 | EXP-2001 to EXP-2060, [executed manifest](studies/study9_qwen7b_followup/manifest_executed_A.csv) |
| Screening | Llama 3.2 3B Instruct | Q4_K_M | `91651317fc958f8e6b4f1414cd71e2529ad335b4a6af9c3add2f5f09c822fba0` | 887 | EXP-2491 to EXP-2494, [four checks](studies/model_checks/llama3.2_3b_screening/manifest_B_screen.csv), no collection |

For the original Qwen2.5-3B file digest see [versions](studies/study2_single_call/versions.md). Study 8 has a [confirmatory protocol](studies/study8_restarts/protocol_confirmatory.md) and executed manifest. Its public release checksums do not timestamp the original collection.

## Hosted model studies

Chat UI and Flowise used `gpt-5.4-mini-2026-03-17`, temperature 0.2, a 512-token completion cap, parallel tool calls enabled, a 2 s tool delay and a 50 ms tolerance. Chat UI streamed responses and Flowise did not. Design seeds control the schedule only. The provider's internal revision is unknown. Both protocols used 10,000 paired whole-batch resamples stratified by application and concurrency.

| Study | Design seed | Bootstrap seed | Protocol | Version evidence |
|---|---:|---:|---|---|
| 10 | 31002 | 31091 | [Independent](studies/study10_independent_lookups/protocol.md) · [Manifest](studies/study10_independent_lookups/data/manifest19.csv) | [Observed settings](studies/study10_independent_lookups/software_versions_observed.csv) |
| 11 | 32002 | 32091 | [Mixed](studies/study11_search_then_lookups/protocol.md) | [Observed settings](studies/study11_search_then_lookups/software_versions_observed.csv) |
