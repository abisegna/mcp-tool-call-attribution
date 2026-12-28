# Study 11 · Search followed by two lookups

Each request named a supplier. The search had to reveal the first product's identifier before the model could request the price and specifications together. The [protocol](protocol.md) was fixed after Study 10 and before collecting 40 new batches. See [deviations](deviations.md) and [versions](software_versions_observed.csv).

| Application | Calls scored / seen | Strict correct | Sequential decisions | Additional correct / wrong if forced |
|---|---:|---:|---:|---:|
| Chat UI | 174 / 182 | 94 | 0 | 28 / 41 |
| Flowise | 180 / 180 | 161 | 0 | 9 / 10 |

Strict made 255 correct links and no observed wrong links on 354 scored calls. The calibrated policy made the same decisions. Forcing a decision on 88 ambiguous calls introduced 51 wrong links across 22 requests. Eleven further calls lacked evidence. Sequential consensus abstained on all calls, including the initial searches.

In 104 verified workflows strict attributed 243 of 312 calls, including 84 initial searches and all three calls in 73 workflows. Eight weak calls in five Chat UI batches left 16 requests unclassifiable. The 42 corroborated calls in those batches remain in the primary denominator.

## Checking the results

Run `./reproduce.sh` at the repository root. [Per-call scores](tables/calls_public.csv) retain synthetic call and batch codes, reference strength and outcomes. Only strong calls are scored. [Request summaries](tables/requests.csv) contain counts with no request keys. V07 is Chat UI and V08 is Flowise. The check reconstructs the [primary table](tables/primary.csv) including the paired intervals and reconciles [ranking](tables/abstention.csv), [call roles](tables/call_roles.csv) and [workflow counts](tables/chains.csv). The analysis does not pool Studies 10 and 11.

The [turn counts](tables/mechanism.csv) refer to model replies. The request classifier uses stricter checks. In particular a returned pair need not belong to a verifiable workflow. Grouping and sequential dispatch are compatible.

FROZEN20.json describes the original laboratory files. The check verifies the [reference script](../study3_sequential/reference11.py) and protocol against it. The script uses the socket and session/identifier routes, both relying on asynchronous context as described in the paper. We omit raw messages, private ownership associations, the catalogue key, hook records and port maps. Recreating predictions and labels requires the original records.
