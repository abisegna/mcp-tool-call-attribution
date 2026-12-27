# Phase 15.1 - problems and limits
1. Post hoc sensitivity: Phase 14 and Phase 15 outcomes were known; one alternative pooling was examined, chosen because
   the six machines were separate deployments. No other pooling (for instance per batch) was tried.
2. Pool size and pooling change together. Six pools of 36 or 24 requests fit their own delays; differences cannot be
   split between "competitors removed" and "delays refitted". Outside the old cross-machine links as many decisions
   changed as inside.
3. CrossTrace decided nothing in one pool of 24 requests because a fitted mean delay was negative. It is an estimation
   failure of our reimplementation on a small multi-step pool; it lowers CrossTrace's coverage (153 decisions).
4. The ceiling of one call per request (38.4%) is unchanged; the comparison stays diagnostic.
5. Candidate lists at their limit for all TraceWeaver and 98 of 153 CrossTrace decisions; one infinite margin.
6. Bootstrap intervals condition on the fitted pools and do not measure variability between deployments.
7. Thresholds from Study 1 were not recalibrated; with machine pooling they keep 5 and 33 decisions.
8. The private package contains the TraceWeaver authors' code; the shareable one does not.
