# Study 8 · Restart experiment

[Confirmatory protocol](protocol_confirmatory.md) · [Manifest](manifest_live.csv) · [Batch scores](results/per_unit.csv) · [Results](results/summary.csv) · [Bounds](recount/c1_fault_bounds.csv)

The 270 confirmatory batches include 30 controls and 240 fault batches. The separate [pilot](pilot/live_summary.csv) does not enter the analysis. Among 1,464 corroborated calls in the fault arm, strict consensus attributed 192 with no observed errors. Of these, 190 came from Flowise.

The original one-sided 95% upper bound of 1.3% uses the 234 fault batches containing scored calls. Conditioning on at least one decision leaves 27 batches and yields 10.5% in a retrospective analysis. Both bounds concern batches under the independence and common-risk assumptions.

The repository command rebuilds the summary, including its bootstrap, from per-batch scores, then independently recomputes both bounds. `fault_watch.py` documents the laboratory intervention. Offline reproduction never runs the fault controller or requires an application. Reconstructing the batch scores would require the original private observations and reference.
