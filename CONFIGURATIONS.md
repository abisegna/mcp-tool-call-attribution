# Experimental configurations

One place for the seeds, versions and freeze fingerprints of the six studies. Each value is taken from the file
named in the last column; the frozen files remain the reference.

## Common setup

| Item | Value |
|---|---|
| Applications | AnythingLLM 1.21.0, Chat UI at revision `cac5329`, Flowise 3.1.4 |
| Model | Qwen2.5-3B-Instruct, Q4_K_M quantisation, llama.cpp on CPU, 4 parallel slots, temperature 0.2 |
| Second model (Study 3 arm) | Granite 4.0 H Tiny, same quantisation and slots |
| Capture | mitmproxy 12.3.2 at the client side and at the backend side of each application |
| Tool delay | fixed 2 s, or drawn in advance between 0.5 and 3.5 s (profile P2, Studies 1-3) |
| Bootstrap | 10,000 resamples of whole batches within design strata |
| TraceWeaver code | commit `ee8dff3d` of https://github.com/Sachin-A/TraceWeaver, through `tw_adapter.py` |
| Tracing thresholds | TraceWeaver 3.2944265783049147, CrossTrace 3.589113442732369, fixed on Study 1 (`studies/study3_sequential/lib/tau_frozen.json`) |
| Ranking threshold | 0.6436477831884986 s², learned on Study 2 (`studies/study4_study5_multistep_reactive/calibration/threshold.json`) |

## Seeds

| Study | Manifest seed | Model seeds, one per block | Bootstrap seed | Source |
|---|---|---|---|---|
| 1 | 20261226 | 101, 103, 107, 109, 113 | 9 | `studies/stud| 1 | 20261226 | 101, 103, 107, 109, 113 | 9 | `studies/stud| 1 | 20261226 | 101, 103, 107, 109, 113 | 9 233 | 10091 | `studies/study2_single_call/protocol.md`, `tenB/make_manifest10.py`, `analysis_plan.md` |
| 3 | 11002 | 307, 311, 313, 317, 331 | 10091 | `studies/study3_sequential/protocol.md`, `make_manifest11.py` |
| 4 | 12002 | 401, 409, 419, 421, 431 | 12091 | `studies| 4 | 12002 | 401, 409, 419, 421, 431 | 12091 | `studies| 4 | 12002  |
| 5 | 12003 | 433, 439, 443, 449, 457 | 12091 | same files |
| Ranking threshold analysis | - | - | 12091 | `| Ranking threshold analysis | - | - | 12091 | `| Ranking threshold analysis | - | - | 12091 | `| Ranking threshold analysis | - | - | 12091 | `| Rankiric| Ranking threshold analysis | - | - | 12091 | `| Ranking threshold analysis | - | - | 12091 | `| Ranking threshold analysis | - | - | 1est14.py`, `score14.py` |
| Tracing on Study 6 (both poolings) | - | - | 14091 | `studies/study| Tracing on Study otocol.md`, `studies/study6_tracing_by_machine/protocol.md` |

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
| Tracing on Study 6, one pool per application | 2026-12-27 13:26 | `6805467ee1aff9c4` | `| Tracing on Study 6, one pool per applman| Tracing on Study 6, one pool per application | 2026-12-27 13:26 chine | 2026-12-27 13:40 | `bb6a9d3989b829cd` | `studies/study6_tracing_by_machine/FROZEN15_1_manifest.txt` | `sha256sum` of the file |

Each manifest lists the frozen files with their own hashes. Files that are not published (captures, private maps,
collection harness) appear in the manifests but not in this repository.

## Designs

| Study | Batches | Tasks | Concurrent requests | Conversation | Notes |
|---|---|---|---|---|---|
| 1 | 120 | 360 | 2 or 4 | shared or separate | single calls |
| 2 | 120 + 30 diagnostic | 360 + diagno| 2 | 120 + 30 diagnostic | 360 + diagno| 2 | 120 + 30 diagnostic | 360 + diagno| 2 | 120 + 30 diagnostic | 360 + diagno| 2 | 120 + 30 diagnostic | 360 + diagno|r 8| 2 | 120 + 30 diagnostic | 360 + diagno| 2 | 120 + 30 diagnostic | 360 + diagno| 2 | 120 + 30 diagnostic | 360 + diagno|red | two or three dependent steps |
| 5 | paired control and adaptive batches | - | - | - | a participant reacting to another user's traffic |
| 6 | 60 | 180 | 2 or 4 | shared | two or three dependent steps; two machines per application, blocks 1-3 and 4-5 |
