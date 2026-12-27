# Phase 15 - deviations
None after the freeze (python3 freeze15.py check: intact). Notes:
N1. analysis15.py (figure, claim map, recount), reproduce.sh and the packaging script were written after scoring; they read
    results only and are outside the frozen manifest.
N2. The first scoring run is the only one; no outcome was corrected. A second execution of the adapters on the frozen
    events (reproduce.sh REGENERATE=1) gave identical decisions and margins for all 1,904 rows.
N3. The strict "groups" table requested in the brief is the unchanged phase14/results/groups.csv; it is referenced, not copied.
