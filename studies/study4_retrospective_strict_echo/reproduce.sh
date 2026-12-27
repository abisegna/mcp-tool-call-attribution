#!/usr/bin/env bash
# One offline command; nothing is started. PY must have numpy/scipy (ranking) and matplotlib (figures).
#  private package (phase12/study/B/units, phase12/results/12B_*.csv, manifest, pred_B, threshold, phase11/lib/rules.py present):
#     unit tests -> scoring of the sealed predictions -> figures, claim map, recount.  With RECOMPUTE=1 the predictions are also
#     recomputed from the traces into a scratch directory and compared with the sealed ones (decisions and margins).
#  shareable package: figures, claim map and recount from results/call_transitions.csv.
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}
if [ -f ../phase12/results/12B_calls.csv ] && [ -f pred13/private_map.json ]; then
  $PY tests/test_rules13.py > results/tests.out 2>&1 || { echo "tests failed"; exit 1; }
  python3 score13.py pred13 results > results/score.out || exit 1
  if [ "${RECOMPUTE:-0}" = 1 ]; then rm -rf recomputed; $PY predict13.py ../phase12/study/B/units recomputed > /dev/null || exit 1
    python3 - <<'P' || exit 1
import csv, json
def tab(d):
    m = json.load(open(d + "/private_map.json")); return {(m[r["batch"]], r["call_flow"], r["method"]): (r["decision"], r["task_flow"], r["candidates"], r["margin"], r["note"]) for r in csv.DictReader(open(d + "/predictions.csv"))}
a, b = tab("pred13"), tab("recomputed"); print("recomputed predictions identical:", a == b); raise SystemExit(0 if a == b else 1)
P
  fi
else echo "private inputs not present: derived-data mode"; fi
$PY analysis13.py || exit 1
sha256sum results/*.csv results/check_counts.json results/regression_study3.json claim_map.csv > results.sha256; grep -c . results.sha256
