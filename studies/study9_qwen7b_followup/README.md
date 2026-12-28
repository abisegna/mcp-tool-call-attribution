# Study 9 · Qwen2.5-7B-Instruct follow-up

[Protocol](protocol.md) · [Original manifest](A/manifest_A.csv) · [Executed manifest](manifest_executed_A.csv) · [Results](RESULTS.md) · [Deviations](deviations.md) · [Problems](PROBLEMS.md)

The [earlier screening](../model_checks/qwen2.5_7b_screening/) found complete grouped returns in Chat UI alone. The authors then chose Chat UI as the primary application and froze this follow-up before collecting the 60 batches. The earlier criterion required two applications and remained unmet. The original manifest was reused unchanged. Arm B of the joint protocol refers to the [Llama screening](../model_checks/llama3.2_3b_screening/).

| Application | Corroborated calls | Strict correct | Sequential correct | Difference in percentage points | Wrong, either rule |
|---|---:|---:|---:|---:|---:|
| Chat UI, primary | 146 | 144 | 24 | +82.2 | 0 |
| AnythingLLM, control | 143 | 76 | 76 | 0.0 | 0 |
| Flowise, control | 150 | 114 | 102 | +8.0 | 0 |

Attribution and task completion measure different outcomes. In Chat UI, 12 of 60 requests completed the expected sequence. Five further calls had weak references and fall outside the denominator.

The repository command checks [sealed predictions](A/pred/), compares the two manifests with [batch scores](A/results/batches.csv), and recreates the paired bootstrap from [call scores](A/results/calls.csv). It rebuilds the collection rows of [model_app.csv](model_app.csv). The screening rows use separate checks. [Flowise counts](flowise_mechanism.csv), [event examples](flowise_examples.md) and the [Study 3 timing check](timing.csv) require private traffic for regeneration.

The [freeze list](FROZEN_manifest.txt) describes the original files, including the collection harness. Release checksums cover portable imports and the public recount option in the scorer. We omit the private map and its checksum, the echo audit and turn-to-request ownership fields. In the comparison with Study 6, the second block names Study 9 and Qwen2.5-7B-Instruct to correct a model label inherited from an earlier script. Counts are unchanged.
