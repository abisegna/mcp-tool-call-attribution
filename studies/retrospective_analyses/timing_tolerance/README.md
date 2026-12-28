# Client tolerance on Study 6

[Results](RESULTS.md) · [Sealed predictions](pred/) · [Sensitivity](timing_sensitivity.csv) · [Overlap](timing_overlap.csv) · [By application](timing_by_application.csv) · [Mechanism](mechanism.csv) · [Example](example.md)

This retrospective analysis varies the client tolerance without changing timestamps. Strict consensus at 200 ms and sequential consensus at 50 ms each assign 252 of the 469 corroborated calls. The rules agree on 156 assignments, and each assigns another 96 calls that the other leaves undecided.

The repository command verifies both prediction files and uses [timing_score.py](scripts/timing_score.py) to match their event keys to [Study 6 call scores](../../study6_validation/results/calls.csv). It regenerates the four tables above. The private name map and its checksum are omitted. Rerunning the predictions and measuring [response gaps](mechanism_gaps.csv) would require the original observations.

The [version inventory](../../../SOFTWARE_VERSIONS.md) and [CSV](../../../software_versions.csv) accompany the [execution evidence](versions_evidence.json). The public recount verifies their hashes. Re-extracting evidence requires private captures.
