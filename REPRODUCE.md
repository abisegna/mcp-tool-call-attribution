# Reproducing the results

Requirements: Python 3.10 or later with `numpy`. No network, model, container or GPU.

## One command

```bash
./reproduce.sh
```

It copies the tree into `.build/` under the working-folder ids of `layout.tsv`, runs the available original
`reproduce.sh` and compares the regenerated `results.sha256` with the committed one.

| Folder | What is recomputed from the published data |
|---|---|
| studies/study4_study5_multistep_reactive | tables of Studies 4 and 5 and of the threshold analysis, from call-level tables |
| studies/study4_retrospective_strict_echo | Table D.5 counts, intervals and claim map |
| studies/study6_validation | Table 2, Fig. 2 data, task-level counts, intervals |
| studies/study6_tracing_pooled | Appendix B, one pool per application |
| studies/study6_tracing_by_machine | Appendix B, one pool per application and machine; comparison of the two poolings |
| studies/study7_heterogeneous_requests | synthetic catalogue properties, rule unit tests, three public prediction hashes and three profile tables from calls, tasks and saved window decisions |
| studies/study8_restarts | confirmatory summary and bootstrap from batch counts, then bounds with both denominators |
| studies/model_checks | screening totals from the check rows and consistency of descriptive Nemo aggregates |
| studies/study9_qwen7b_followup | original and executed manifest checks, sealed predictions, rule tests, method counts and paired intervals from call scores, task totals, transitions, discordance, slot uniqueness, coverage and risk, and the three collection rows of model_app.csv |
| studies/retrospective_analyses/timing_tolerance | sealed timing hashes, then sensitivity, overlap, per-application and mechanism tables from Study 6 call scores and sealed predictions |
| studies/retrospective_analyses | graph and input-separation tests, agreement of decisions and candidate counts, per-run table from scored calls |
| studies/study10_independent_lookups | Re-score 241 calls for four policies, recompute paired intervals and regenerate all 11 tables from anonymised inputs. [Study 10 details](studies/study10_independent_lookups/REPRODUCIBILITY.md). |
| studies/study11_search_then_lookups | Recount Table 4, including bootstrap intervals, from anonymous scores. Check the initial search, complete workflows and forced errors from role and request summaries. |
| extensions | Appendix C aggregate consistency checks |

For the eight later entries under studies/ `support/recount.py` verifies the published data files against their folder's `SHA256SUMS` before recounting. Regenerated tables are under `.build/<folder>/recounted/`. Logs are in `.build/<folder>.log`. The command prints fourteen OK lines on success. A hash check alone verifies file integrity. It cannot regenerate a table whose source was excluded. These include the collision observations, fault injection records, descriptive Nemo decisions and traffic perturbations. The pre-collection hashes describe the original experimental environment, including files outside this release.

The Study 9 recount uses the original stratified bootstrap with seed 27091 and 10,000 resamples. Screening rows, private turn audits and observations that require captured messages cannot be regenerated from these scores. The timing recount joins the opaque call keys already present in both public tables. Its gap measurements and example require the original client windows. The step verifies their hashes along with the software inventory. See [Study 9](studies/study9_qwen7b_followup/README.md) and [timing tolerance](studies/retrospective_analyses/timing_tolerance/README.md).

For Studies 10 and 11, `table4.csv` in the respective recount directory includes only the application-specific rows. Both sets of intervals are recomputed. The Study 10 checks also write verification.csv and call_scores_recomputed.csv under recounted/. Both studies exclude screening. The checks use protocol fingerprints, held-out scoring summaries and anonymised counts. They never invoke a hosted model. Reconstructing the reference from captured records is outside the public recount.

The release omits the private hook verdicts and model-reply ownership fields from the Study 6 turn and echo tables. Their release checksums cover these reduced tables. No score or aggregate changed. Recomputing the original private tables would require the original observations.

## Studies 1 to 3

Their published tables are in `outputs/scores/` (Study 1) and `results/` (Studies 2 and 3). Studies 1 and 2 ship a
`reproduce_tables.py` that rebuilds the aggregated tables from the elementary ones and compares them byte by byte.
Run them after `./reproduce.sh`, inside the assembled layout (Study 1 also needs `pyyaml`, `cryptography` and `mitmproxy`):

```bash
cd .build
python3 phase9/reproduce_tables.py
(cd phase10 && python3 reproduce_tables.py)      # prints: tables checked: 30 different: 0
```

Study 3 tables were produced by `score11.py` from the sealed predictions and the private reference; they are
published as they are and cannot be rebuilt from this repository alone.

## What needs private inputs

Rebuilding predictions (`predict*.py`), reference labels and the tracing decisions needs the raw captures and
private maps, which are not published. The public prediction files for Study 7 are in `B/pred/`. Study 8 starts at batch summaries.

## Appendix C

Run `python3 extensions/check.py` from the repository root. See [the data dictionary](extensions/README.md) for what can be verified without the private inputs.
