#!/usr/bin/env bash
# One offline command. No application is started.
#  - With the private package (study/, private/, pred_*/, plus phase10/posthoc/S2_reference_private.csv, phase11/results/calls.csv,
#    phase11/lib/rules.py, phase11/score11.py next to phase12/): regenerates every table from captured batches, sealed predictions and labels.
#  - With the shareable package only: regenerates curves, figures, claim map and the independent recount from the call-level tables.
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}
if [ -d study/B/units ] && [ -f private/reference_B.csv ]; then
  python3 calibration/calibrate.py select > calibration/select.out && python3 calibration/calibrate.py apply > calibration/apply.out || exit 1
  python3 score12.py study/B/units pred_B private/reference_B.csv results manifest12B.csv > results/12B.out || exit 1
  python3 score12C.py study/C/units pred_C private/reference_C.csv results manifest12C.csv > results/12C.out || exit 1
else echo "private package not present: derived-data mode"; fi
$PY analysis12.py || exit 1
sha256sum results/*.csv results/check_counts.json calibration/*.csv calibration/threshold.json claim_map.csv > results.sha256
grep -c . results.sha256
