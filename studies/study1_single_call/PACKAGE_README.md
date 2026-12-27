# Phase 9 package

Start with SUMMARY.md, then MANUSCRIPT_CHANGES.md and supplement_offline_attribution/SUMMARY.md.

## Offline reproduction (no models, no Docker, no new runs; Python 3 with `cryptography` and `mitmproxy` installed)
Shareable package - aggregated tables from the elementary CSVs, compared byte by byte:

    python3 phase9/reproduce_tables.py

Private package - predictions, reference, scores and Das comparison from the saved traffic (needs private data):

    bash phase9/reproduce_full.sh

Not reproducible from the shareable package: anything needing the recorded traffic, the private reference or the Das material.
Blind ids are random, so predict9.py is checked by comparing predictions per unit and call, not by file hash.

## Contents
- Plan (frozen): protocol.md, analysis_plan.md, evidence_contract.md, manifest_planned.csv, FROZEN9.json; deviations.md, versions.md.
- outputs/scores: E9-A and E9-B tables. outputs/supp_scores: supplement. outputs/elementary: per unit/attempt/task/prediction tables.
- outputs/pred, outputs/supp_pred: predictions with hashes and time. outputs/traces: example traces; all false verdicts are in
  outputs/elementary/e9a_false_verdicts.csv (naive rule only). outputs/posthoc: post hoc check. outputs/tests9: technical tests.
- DAS_CROSSWALK.md, das/das_fields.csv, das/das_native_control.csv, related_work_matrix.md.
- FIELDS.md: join keys and columns. SHA256SUMS: inventory.

Predictions with an assigned task and a "correct" outcome reveal the reference of that synthetic call. The private reference file, blind
maps and traffic are only in the private package. The receipt private key is in neither.
