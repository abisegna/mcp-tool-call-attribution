# Who Asked for That? Tracing AI Agent Tool Calls Back to User Requests

Replication materials for the paper by Andrea Bisegna, Tahir Ahmad and Silvio Ranise.

Several users ask the same AI agent for the same record, and the service logs every read under the agent's account.
The paper asks which user request triggered each Model Context Protocol (MCP) tool call, using only HTTP traffic
captured at the client side and at the backend side of the application. A call is attributed only when every
admissible reconstruction of the traffic names the same request (*consensus*); otherwise the method abstains.

This repository documents Studies 1–11 and includes the attribution rules, protocols and analysis code.
The release includes sealed predictions and call-level scores for Studies 1–7 and 9 and batch-level scores for Study 8. Study 10 provides anonymised predictions and scores by call, request and batch. Study 11 provides anonymised call scores and request summaries. Applications: AnythingLLM 1.21.0, Chat UI (revision cac5329), Flowise 3.1.4.
All records are synthetic.

The `v1.0` tag preserves the earlier release. For the additional experiments and offline analyses in Appendix C, see [extensions](extensions/README.md). Run `python3 extensions/check.py` to check the derived tables.

## Quick start

```bash
pip install numpy
./reproduce.sh          # recounts the published tables listed in REPRODUCE.md and checks hashes
```

Expected output: fourteen `OK` lines. See [REPRODUCE.md](REPRODUCE.md) for Studies 1-3 and for what
needs private inputs.

## Map of the experiments

| Study | Question | Design | Folder | In the paper |
|---|---|---|---|---|
| 1 | Single calls: which rules and thresholds? | 120 batches, 360 tasks; development | [studies/study1_single_call](studies/study1_single_call) | Table D.2 and Appendix D.1 |
| 2 | Single-call rules fixed before collection; tracing adapters | 120 batches + 30 diagnostic; prospective | [studies/study2_single_call](studies/study2_single_call) | Tables D.2 and D.4 |
| 3 | Sequential consensus, repeated calls, five side arms (staggered arrival, imitation, faults, wording, second model) | 120 main batches, 584 calls; prospective | [studies/study3_sequential](studies/study3_sequential) | Tables B.1 and D.3, Fig. 3 |
| 4 | Dependent multi-step requests | 60 batches, 468 scored calls; prospective for the sequential rule | [studies/study4_study5_multistep_reactive](studies/study4_study5_multistep_reactive) | Tables D.2 and D.5 |
| 5 | A participant who reacts to another user's traffic | paired batches; prospective | same folder (`12C` files) | Appendix D |
| - | Margin threshold for ranking, learned on Study 2 | offline | same folder, [`calibration/`](studies/study4_study5_multistep_reactive/calibration) | Sections 4-5 |
| 4, reanalysis | Strict and echo consensus developed on Study 4 | offline, retrospective | [studies/study4_retrospective_strict_echo](studies/study4_retrospective_strict_echo) | Table D.5 |
| 6 | Strict and echo consensus on new traffic | 60 batches, 469 scored calls; prospective | [studies/study6_validation](studies/study6_validation) | Table 2, Fig. 2 |
| 6, tracing | TraceWeaver and CrossTrace adaptations, one pool per application | offline, retrospective | [studies/study6_tracing_pooled](studies/study6_tracing_pooled) | Appendix B, Table B.2, Fig. B.1 |
| 6, tracing | Same, one pool per application and machine | offline, retrospective | [studies/study6_tracing_by_machine](studies/study6_tracing_by_machine) | Appendix B, Table B.2, Fig. B.1 |
| 7 | Heterogeneous requests | 206 correct with strict vs 140 with sequential consensus on 273 calls, no wrong links observed | [Study 7](studies/study7_heterogeneous_requests) | Table 3 |
| 8 | Restarts | 240 fault batches, 192 of 1,464 calls attributed, no wrong links observed | [Study 8](studies/study8_restarts) | Table C.4 |
| 9 | Qwen2.5-7B-Instruct follow-up | Chat UI, 144 vs 24 correct on 146 calls (+82.2 percentage points), no wrong links. Controls, AnythingLLM 76 vs 76 of 143 and Flowise 114 vs 102 of 150 | [Study 9](studies/study9_qwen7b_followup) | Section 5.1 and Table 5 |
| 10 | GPT-5.4 mini, independent lookups | 40 new batches. Strict linked 52/121 calls in Chat UI and 88/120 in Flowise | [Study 10](studies/study10_independent_lookups) | Table 4, Sections 5.1 and 5.3 |
| 11 | GPT-5.4 mini, search followed by two lookups | 40 new batches. Strict linked 94/174 calls in Chat UI and 161/180 in Flowise | [Study 11](studies/study11_search_then_lookups) | Table 4, Sections 5.1 and 5.3 |
| Model checks | Portability | Screening across models preceded the separate GPT studies | [Checks](studies/model_checks) | Table C.5 |
| Retrospective | Reconstruction and missing evidence | Enumerator agreement on 1,909 calls | [Analyses](studies/retrospective_analyses) | Appendix C |
| Timing tolerance | How much overlap do equal totals conceal? | Strict at 200 ms and sequential at 50 ms each assign 252 calls, with 156 in common | [Timing analysis](studies/retrospective_analyses/timing_tolerance) | Study 6 reanalysis |

Headline result (Study 6, 469 calls with corroborated origin): sequential consensus 252 correct, strict consensus
374 correct, echo 386 correct, no wrong link observed; forced ranking on the strict histories 411 correct and 22 wrong.

In Studies 10 and 11, sequential consensus abstained throughout. The calibrated ranking matched strict in both tests. Forcing the remaining ambiguous decisions added 48 correct and 44 wrong links in Study 10, and 37 correct and 51 wrong links in Study 11. The two workloads and the earlier [screening](studies/study10_independent_lookups/screening.csv) are reported separately.

## Where things are

| You want | Look at |
|---|---|
| Seeds, versions and available freeze fingerprints | [CONFIGURATIONS.md](CONFIGURATIONS.md) |
| Software and version evidence | [Inventory](SOFTWARE_VERSIONS.md) and [machine-readable table](software_versions.csv) |
| The attribution rules | [`studies/study6_validation/lib/`](studies/study6_validation/lib) (`rules.py` sequential and ranking, `rules13.py` strict and echo, `brute13.py` brute-force oracle) |
| Unit tests of the rules | `studies/study4_retrospective_strict_echo/tests/`, `studies/study6_validation/tests/` |
| Tracing adapters and their thresholds | [`studies/study3_sequential/lib/`](studies/study3_sequential/lib) (`tw_adapter.py`, `crosstrace.py`, `tau_frozen.json`) |
| A number quoted in the paper | `claim_map.csv` in the study folder: claim, value, formula, file, row |
| Call outcomes where released | `results/calls.csv` in the study folder (Study 1: `outputs/scores/`) |
| What was fixed before collection | `protocol.md` and the `FROZEN*.json` manifest in the study folder |
| What went wrong or changed | `PROBLEMS.md` and `deviations.md` in the study folder |
| Column meanings | `DATA_DICTIONARY.md` (Study 6), `FIELDS.md` (Study 1), `field_dictionary.md` (Study 2) |

Each new folder has a `README.md` with entry points and limits. Study 7 uses `B/results/`. Study 8 reports batch counts in `results/per_unit.csv`. Study 9 uses `A/results/` and separates the primary application and both controls in [model_app.csv](studies/study9_qwen7b_followup/model_app.csv).

## Layout

```
studies/     one folder per study or analysis (table above)
support/     shared evaluation code used by Studies 1-3
layout.tsv   repository folder <-> working-folder id used inside the frozen scripts
reproduce.sh one command for the recount
```

For Studies 10 and 11, the recount recomputes paired bootstrap intervals. [Study 10](studies/study10_independent_lookups/REPRODUCIBILITY.md) also checks 964 outcomes from anonymised predictions and regenerates all 11 tables. See [reproduction limits](REPRODUCE.md).

The original scripts for Studies 1–6 are byte-identical to the ones frozen before each collection, so the hashes in the freeze manifests
can be checked. They refer to one another through short working-folder ids (`phase9` ... `phase15_1`);
`layout.tsv` maps them to the folders above and `reproduce.sh` assembles that layout in `.build/`.
"Phase N" in the documents is the same id. The later folders use repository-relative paths. Their SHA256SUMS describe the public files, separately from any pre-collection freeze.

## What is not here

- Raw HTTP captures, application records, port maps and the private id maps. They contain session material of the
  laboratory instances; predictions and reference labels cannot be rebuilt without them.
- Deployment and collection harness for the applications.
- The TraceWeaver authors' code. `tw_adapter.py` expects it at commit `ee8dff3d` of
  https://github.com/Sachin-A/TraceWeaver.
- Model files and container images (versions are listed in each `protocol.md`).

Protocols were fixed before each collection without public preregistration; the freeze manifests are published
here for verification.

## Licence and citation

Code: MIT ([LICENSE](LICENSE)). Data tables and documents: CC BY 4.0 ([LICENSE-DATA](LICENSE-DATA)).
To cite, see [CITATION.cff](CITATION.cff).

---

Fondazione Bruno Kessler, Center for Cybersecurity
