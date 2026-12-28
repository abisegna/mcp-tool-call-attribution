# Study 10 · Independent lookups

A user supplied a product identifier and requested its price and specifications. These two operations can run independently. [Screening](screening.csv) motivated this workload. No screening request enters either GPT evaluation. The [protocol](protocol.md) was fixed before collecting 40 new batches. See [deviations](deviations.md) for scheduling and [versions](software_versions_observed.csv) for observed and configured settings.

| Application | Calls scored / seen | Strict correct | Sequential decisions | Additional correct / wrong if forced |
|---|---:|---:|---:|---:|
| Chat UI | 121 / 122 | 52 | 0 | 32 / 28 |
| Flowise | 120 / 120 | 88 | 0 | 16 / 16 |

All 120 requests produced a paired proposal. The applications returned the results together, even though Flowise dispatched the calls serially. The threshold selected on Study 2 produced the same decisions as strict consensus. Forcing all 92 ambiguities added 48 correct links and 44 errors. Nine other calls lacked evidence. Of 120 requests, 118 completed both operations exactly and two could not be classified.

## Checking the results

Run `./reproduce.sh` from the repository root. See [Table 4 inputs](tables/primary.csv), [application and concurrency cells](tables/concurrency.csv), [methods](tables/methods_by_scope.csv), [ranking](tables/abstention.csv), [turns](tables/mechanism.csv), [completion](tables/task_completion.csv) and [call reconciliation](tables/reconciliation_totals.csv). V07 is Chat UI and V08 is Flowise. Descriptive totals appear separately from application estimates.

The [offline verification](REPRODUCIBILITY.md) starts from [anonymised sealed predictions](data/pred/predictions.csv) and [call scores with reference owners](data/calls.csv). It checks 964 outcomes across four policies, regenerates 11 tables and recomputes the paired bootstrap intervals. The original prediction digests predate anonymisation. They cannot authenticate the anonymised identifiers. Regenerating predictions and references requires private captures and application records.

To check only Study 10, run `bash reproduce.sh` in this directory. The script uses Python's standard library and writes to `out/`. See [requests](data/requests.csv), [batches](data/batches.csv), [planned](data/manifest19.csv) and [executed](data/manifest_executed.csv) manifests, [model turns](data/turns.csv) and [results](docs/RESULTS.md). The laboratory scripts in `code/` document the experiment. Only `analysis19.py` runs in the public recount.

The original protocol and deviation log describe the laboratory package. The hashes in FROZEN19.json include files outside the public subset. The repository checks the protocol and [reference script](../study3_sequential/reference11.py) against those hashes. As in the paper, the socket and session/identifier routes share the application's asynchronous context. Their agreement cannot exclude common errors.
