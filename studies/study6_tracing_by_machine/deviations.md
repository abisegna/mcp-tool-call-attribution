# Phase 15.1 - deviations
None after the freeze (python3 freeze15_1.py check: intact; inputs of Phases 14 and 15 unchanged).
N1. claims15_1.py, reproduce.sh and the packaging script were written after scoring; they read results only.
N2. Scoring of the new predictions uses the unchanged phase15/score15.py (output in results/base); compare15_1.py only
    joins the two scored tables.
N3. A second execution of the adapters on the six pools reproduced all 1,904 rows (reproduce.sh REGENERATE=1).
