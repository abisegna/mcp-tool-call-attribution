# Deviations
## Before the freeze
1. First AnythingLLM/Chat UI smoke attempts failed (wrong path to the image list; no request reached the apps); kept in tenB/smoke/failed, rerun.
2. CrossTrace published version not accessed; arXiv v1 used.
3. Solver version changed for TraceWeaver (expired licence).
4. Manuscript v13 received after the adapters were written; no design change.
## After the freeze
5. 2026-12-26, after all 150 batches were collected, predicted, hashed and scored. Data seen: all 10B results.
   a. The frozen loader (core/ours.load, also used by the reference, the event export and the audit) reads tools/call only from the first
      MCP server (port 9700). The agent also made 26 calls to the second lab server (port 9710), in 9 main batches (3 of them in the
      primary condition). They were captured but left out of N and of every method's input. Phase 9 / 10A have no such calls.
      Impact: official N is 396 instead of 419; one-call-per-task violations are partly hidden. Sensitivity S2 (posthoc/allservers.py).
   b. TraceWeaver: the authors' scorer returns a bare 0 for an all-skip assignment while its caller unpacks two values; the frozen run
      reports the MCP-only variant as not applicable for Chat UI and Flowise main batches. Sensitivity S1/S2 (posthoc/baselines_posthoc.py).
   c. Our CrossTrace reimplementation evaluated Eq. (2) once over all batches of an application; with unequal span counts the mean delays
      are meaningless (negative or minutes) and the role variant assigned nothing. S1/S2 evaluate Eq. (2) per batch. Unchanged on 10A.
   The frozen predictions remain the reported primary results. No collection was repeated or added. Frozen files were not modified.
6. Candidate sets of our rules were not written with the frozen predictions (only their number). They were regenerated offline after
   scoring (analysis/analyze10.py); all regenerated decisions equal the frozen ones (0 differences).
7. analysis/analyze10.py and reproduce_tables.py were written after scoring; they add descriptive tables only.
