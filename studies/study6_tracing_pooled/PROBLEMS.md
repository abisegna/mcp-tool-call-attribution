# Phase 15 - problems and limits
1. Post hoc: all Phase 14 aggregates were known; the comparison adds retrospective baselines.
2. Structural mismatch: one call per request. The adapters cannot exceed 38.4% coverage on this traffic; the comparison of
   coverage with strict is not like for like and is reported as diagnostic.
3. Batches of the same pool overlap in time (six machines): 20 and 18 cross-batch links, a condition absent in Study 3.
   Per-batch pooling was not tried: it would be a new variant chosen after seeing results.
4. Candidate lists at their limit for most decisions: margins, and therefore the thresholded variants, may be distorted.
   TraceWeaver with its Study 1 threshold decides nothing here.
5. Thresholds come from Study 1 (single-call workload); they were not recalibrated and need not transfer.
6. CrossTrace is a reimplementation of a preprint; TraceWeaver runs through our adapter on a graph we supplied.
7. Seven Chat UI calls have no corroborated reference; seven requests have an incomplete reference.
8. Intervals condition on the predictions and fitted delays; calls in a batch are not independent.
9. The private package includes the TraceWeaver authors' code needed to regenerate predictions; it is not in the shareable
   package and must not be redistributed without checking its licence.
