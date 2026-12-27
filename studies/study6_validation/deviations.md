# Phase 14 - deviations
None affecting a frozen file, the manifest, the rules, the threshold or the data (python3 freeze14.py check: intact before
and after collection and after scoring).
D1. Tooling written after the freeze and outside the frozen list: ingest14.py (hash-checked extraction of worker archives),
    analysis14.py (figures, claim map, recount; tested before collection on Study 4 data), reproduce.sh, make_packages14.py.
    They read data or results and change no outcome.
D2. The number of machines (six, two per application, split by blocks) was fixed in the protocol before the freeze, after
    the author asked for a faster collection. Machine is confounded with application and block group.
D3. No pre-freeze smoke used the new wording: the first run of each formulation is the technical smoke of each machine
    (six smokes, other records, seed 991, all completed, not scored, kept under incoming/*/x/wsmoke).
D4. Before the freeze the first choice of records (EXP-1200..1259) was found to overlap records used in earlier phases and
    was replaced by EXP-1130..1189; the dry run of score14.py on Study 4 data led to a vectorised bootstrap (same scheme).
