# Study 6 - prospective validation of strict and echo consensus

Working id: `phase14`. 60 new batches, 180 tasks, 476 calls of which 469 with corroborated origin.

| Rule | Correct | Wrong | Ambiguous | Inapplicable | Missing |
|---|---|---|---|---|---|
| Sequential | 252 | 0 | 34 | 159 | 24 |
| Strict | 374 | 0 | 59 | 12 | 24 |
| Echo | 386 | 0 | 59 | 0 | 24 |

- Rules (verbatim copies): `lib/rules.py`, `lib/rules13.py`, `lib/brute13.py`; tests: `tests/`
- Plan: `protocol.md`, `manifest14.csv`, `FROZEN14.json`; executed batches and machines: `manifest_executed.csv`
- Sealed predictions: `pred14/`
- Results: `RESULTS.md`, `results/` (`calls.csv`, `tasks.csv`, `methods.csv`, `paired.csv`, ...), `claim_map.csv`
- Columns: `DATA_DICTIONARY.md`
- Changes and limits: `deviations.md`, `PROBLEMS.md`
