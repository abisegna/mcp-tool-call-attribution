#!/usr/bin/env bash
# One offline command: tables and controls from the sealed predictions. Nothing is started.
#   private package: phase15/score15.py on pred15_1 -> compare15_1.py -> claims15_1.py.
#   REGENERATE=1 (private; needs the TraceWeaver authors' code and gurobipy): reruns the adapters on the frozen events with the six pools
#   into a scratch directory and compares every decision with the sealed predictions.
#   shareable package: claims15_1.py on results/*.csv.
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}
if [ -f ../phase15/events_private/map.json ] && [ -f ../phase15/results/calls.csv ] && [ -f pred15_1/predictions.csv ] && [ -f ../phase14/results/calls.csv ]; then
  $PY ../phase15/score15.py pred15_1 results/base > results/base_score.out || exit 1
  $PY compare15_1.py > results/compare.out || exit 1
  if [ "${REGENERATE:-0}" = 1 ]; then rm -rf regenerated; $PY predict15_1.py regenerated > /dev/null 2> regenerated.log || exit 1
    python3 -c "
import csv
t=lambda d:{(r['batch'],r['call_flow'],r['method']):(r['decision'],r['task_flow'],r['task_batch'],r['margin']) for r in csv.DictReader(open(d+'/predictions.csv'))}
a,b=t('pred15_1'),t('regenerated'); print('regenerated predictions identical:',a==b,'differences',sum(a[k]!=b.get(k) for k in a)); raise SystemExit(0 if a==b else 1)" || exit 1
  fi
else echo "private inputs not present: derived-data mode"; fi
$PY claims15_1.py || exit 1
sha256sum results/*.csv results/base/*.csv results/controls.json results/check_counts.json claim_map.csv > results.sha256; grep -c . results.sha256
