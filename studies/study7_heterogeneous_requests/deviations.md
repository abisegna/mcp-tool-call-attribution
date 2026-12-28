# Deviations and post hoc elements
- D1. Records above EXP-1299 are not in the stock table of the fixture (too few free records); stated in the plan before any test.
- D2. Arm A stopped at the admission checks; the scorer was run on the six checks only to read request-sequence and reply columns.
- D3. B/window_args.py (adapted variant) and B/tables_B.py were written after the freeze of Arm B and before any Arm B data existed
  (commit before the first archive). The frozen historical rule is reported unchanged next to the adapted one.
- D4. score.py differs from phase14/score14.py in one line (bootstrap seed from the environment); the scorer's bootstrap intervals
  are not used for Arm B.
- D5. Wordings 3 and 4 are new (needed for H3 with four requests).
- D6. The 9.8% batch bound for Arm B and the "complementary calls" count are post hoc descriptions.
- D7. Clock: no independent offset measurement was taken because both capture points share one system clock; the worker logs
  record wall-clock start and end and the clock source.
- D8. Not a public preregistration: local commits and SHA-256 manifests only.
