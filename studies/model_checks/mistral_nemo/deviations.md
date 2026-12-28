# Phase 16 - deviations
D1. A second candidate model was tested after the first failed. Allowed by the brief after the author's confirmation
    (given on 27 December 2026); plan addendum written and committed before its checks.
D2. Six further technical checks were therefore run (twelve in total, six per model).
D3. Deliverables that presuppose a collection (FROZEN16.json, executed manifest, sealed predictions, claim map of
    results, bootstrap tables) do not exist. manifest16.csv is the planned manifest, never executed.
D4. run16.py adds the model id M3 in memory; no frozen file was modified (freeze checks of Phases 11, 12, 14 intact).

## Part B (Nemo study)
- D16-B1. The study was run with a model that had not met the admission gate, by decision of the author after the checks; declared in protocol.md before the freeze.
- D16-B2. Three models were screened for the same capability (Granite, Mistral 7B, Nemo); only the third was studied.
- D16-B3. No start-up smoke on the machines (protocol changed before the freeze); the machines verified frozen files and the hash of the weights.
- D16-B4. The inspection of why Chat UI calls lack a result (one batch read by hand) is post hoc.
