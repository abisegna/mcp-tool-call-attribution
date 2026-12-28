# Study 7 · Heterogeneous requests

[Protocol](B/protocol_B.md) · [Manifest](B/manifest_B.csv) · [Results](RESULTS.md) · [Deviations](deviations.md) · [Limitations](PROBLEMS.md)

Arm B used 36 batches with 108 requests. Of 277 captured calls, 273 had corroborated origins. Strict consensus assigned 206 correctly and sequential consensus assigned 140 correctly. Neither made an observed false assignment. Strict made decisions in 29 batches. The comparison with Study 6 is descriptive and unpaired.

Run the repository's `./reproduce.sh` to validate the synthetic catalogue, verify the three public prediction hashes and rebuild the profile tables from calls, tasks and the saved window-rule decisions. `B/results/collisions.csv` contains the collision counts. Recomputing collisions from messages or issuing predictions requires private inputs.

In the side-by-side table, the second block refers to Study 7. The public table and its generator correct a model name inherited from an earlier script. The counts are unchanged.

The original freeze list records the pre-collection environment, including unpublished deployment files. The public scripts have portable import paths. `lib/tools7.py` is the synthetic catalogue implementation from Study 3. The private-map checksum, private echo audit and turn-to-request ownership fields are omitted. Only the scored calls retain their corroborated origins. Flow keys are opaque event identifiers.

Arm A is under [model checks](../model_checks/qwen2.5_7b/). The restart recount and clock note are under [Study 8](../study8_restarts/recount/). In the source reports, arm letters refer to these original collection folders.
