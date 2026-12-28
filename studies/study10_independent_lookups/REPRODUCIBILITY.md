# Reproducibility of Study 10 (Phase 19)

## What `bash reproduce.sh` does, from public material only
1. Re-scores all 241 corroborated calls for the four policies from the sealed prediction table, the Study 2 threshold and the reference owner of
   each call, with the rule of the frozen scorer (assigned and equal to the owner = correct; assigned and different = wrong; margin below the
   threshold = threshold abstention; otherwise the abstention category emitted by the algorithm). Result: 0 differences in 964 outcomes.
2. Recomputes N, correct and wrong links, the gain of strict over sequential and its 95% percentile interval per application.
3. Counts the published request classes, grouped replies, abstentions and ranking outcomes, and checks them against the manuscript (30 checks).
4. Regenerates all 11 tables with the analysis script and compares them byte by byte with the delivered ones.
5. Checks the SHA-256 of every file of the package and writes the hashes of its own outputs.
Requirements: bash and python3 (standard library). No API, no Docker, no network connection, no private data. A few seconds.

## Bootstrap: original parameters and resampling unit
Unit: the whole batch. Strata: application x concurrency (four cells of 10 batches). Within each cell batches are drawn with replacement, the same
draws for both rules; the ratio is recomputed on the totals of each resample. 10,000 resamples, seed 31091, generator Python `random.Random`,
draw order as in code/score.py (cells in the order of the sorted batch identifiers). Percentile limits: elements int(0.025 n) and int(0.975 n) - 1
of the sorted values, rounded to one decimal. verify_study10.py re-implements this without numpy and obtains the intervals of the frozen scorer
(data/paired.csv) exactly.

| Result | Manuscript | Recomputed | Status |
|---|---|---|---|
| Chat UI, gain of strict | +43.0 points | +43.0 (52 - 0 of 121) | identical |
| 95% interval, Chat UI | 30.9 to 55.0 | 30.9 to 55.0 | identical |
| Flowise, gain of strict | +73.3 points | +73.3 (88 - 0 of 120) | identical |
| 95% interval, Flowise | 60.0 to 86.7 | 60.0 to 86.7 | identical |
| Requests executed exactly | 118/120 | 118/120 | identical |
| Replies with two proposals | 120/120 | 120/120 | identical |
| Strict ambiguities | 92 | 92 ambiguous (+ 9 with missing evidence) | identical for the ambiguous calls; one Chat UI batch lacked evidence |
| Forced ranking on ambiguous calls | 48 correct, 44 wrong | 48, 44 | identical |
| Wrong links of strict | 0 | 0 | identical |

## Two runs from clean folders
The archive was unpacked twice into empty folders and `bash reproduce.sh` was run in each: exit code 0 both times, 30 of 30 checks passed,
11 of 11 tables identical, and identical output hashes (OUTPUT_HASHES.txt) in the two runs.

## What still needs private data
- Checking the hashes in docs/predictions.sha256: they refer to the prediction files before anonymisation (original capture identifiers and
  blind batch names). The public table is the same content with identifiers replaced by opaque codes.
- Re-running the predictor (code/predict.py) and the frozen scorer on the raw captures, rebuilding the reference from the two routes, and the
  task-completion check on tool results (code/tasks19.py): they read the raw HTTP captures and the application hook register, which are not public.
  code/score.py also imports loading helpers of an earlier phase that live elsewhere in the repository.
- The private diagnosis of the wrong links of the forced ranking.
What the public material does verify: every reported number follows from the sealed per-call predictions and the per-call reference owners.
What it cannot verify: that those predictions and owners follow from the captures.
