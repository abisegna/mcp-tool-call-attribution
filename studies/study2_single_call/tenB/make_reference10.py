"""PRIVATE. reference.csv for a set of units with core/reference.py. make_reference10.py UNITS_DIR GLOB OUT_CSV"""
import csv, pathlib, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "core"))
import ours as O, reference as R
rows = []
for d in sorted(pathlib.Path(sys.argv[1]).glob(sys.argv[2])):
    app = d.name.split("-")[1]; calls, tasks, models = O.load(d, app)
    for c, (t, s) in zip(calls, R.reference(d, app, calls, tasks)):
        rows.append({"unit": d.name, "flow_id": c["flow"], "true_task_flow_id": "" if t is None else tasks[t]["flow"], "reference": s})
with open(sys.argv[3], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["unit", "flow_id", "true_task_flow_id", "reference"]); w.writeheader(); w.writerows(rows)
print("reference rows", len(rows))
