"""PRIVATE evaluator side. reference11.py UNITS_DIR OUT_CSV  -- call-level labels with the Phase 9 procedure (both MCP servers).
strong = socket signal and session+id signal agree; weak = socket only; conflict; none. The two routes share the application's async context."""
import csv, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent
sys.path.insert(0, str(H / "lib")); sys.path.append(str(X / "phase10/core"))
import rules as R
import reference as REF                      # recovered Phase 9 procedure

def main(units, out):
    rows = []
    for d in sorted(pathlib.Path(units).iterdir()):
        app = d.name.split("-")[1]; calls, tasks, _ = R.load(d, app)
        for c, (t, s) in zip(calls, REF.reference(d, app, calls, tasks)):
            rows.append({"unit": d.name, "flow_id": c["flow"], "true_task_flow_id": "" if t is None else tasks[t]["flow"], "reference": s})
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["unit", "flow_id", "true_task_flow_id", "reference"]); w.writeheader(); w.writerows(rows)
    print("reference rows", len(rows))

if __name__ == "__main__":
    main(*sys.argv[1:3])
