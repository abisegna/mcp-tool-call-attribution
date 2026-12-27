# Phase 13 - deviations
The whole phase is retrospective and post hoc. FROZEN13.json (2026-12-27T11:07:35Z) documents the analysis; it does not make
it prospective.
D1. Label-free development before the freeze used the Study 4 traces themselves (formats, structural counts and the
    decision counts of both variants: 294/64/102/15 and 382/78/0/15 of 475). No label was read. The echo variant was
    introduced after seeing, in the request format, that AnythingLLM returns one proposal of a multi-proposal reply.
D2. analysis13.py (figures, claim map, recount, ranking error audit) and reproduce.sh were written after the freeze and
    after scoring; they read results only and change no outcome. They are not in the frozen manifest.
D3. error_audit.csv is empty: the consensus variants made no wrong link, lost no Phase 12 link and never excluded the true
    task from the candidates of a decided call, so no constraint had to be localised. The six wrong links of the
    calibrated ranking are listed in results/ranking_error_audit.csv (12 rows: both history variants).
No frozen file was changed after the freeze (python3 freeze13.py check).
