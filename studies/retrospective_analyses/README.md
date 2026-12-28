# Retrospective analyses

[Protocol](protocol.md) · [Results and interpretation](results/analysis.md) · [Per-call scores](results/per_call.csv) · [Figures](results/figures/)

The public recount compares the outcomes, assigned origins and candidate counts of strict consensus and the independent enumerator on 1,909 corroborated calls. It rebuilds the six modes in `results/per_run.csv` and runs the graph and input-separation tests. The original candidate-set equality test requires private observation sets. The enumerator uses the same parser as the implementation.

The remaining result files cover synthetic enumeration, evidence loss, ambiguity and minimal evidence, policy checks, clock sensitivity and scalability. Their integrity is verified against the release checksums. Repeating perturbations of captured traffic needs the private event streams. Real witness records are excluded. The example under `results/witness_pairs/` is synthetic.

The [tolerance analysis](timing_tolerance/) compares the actual assignments behind two identical coverage totals on Study 6.

See [Study 8](../study8_restarts/) for the separate live restart experiment.
