"""POST HOC sensitivity: the frozen loader reads tools/call only from the first MCP server (port 9700); here both lab servers (9700, 9710).
Runs a frozen script unchanged with that single substitution.  allservers.py SCRIPT ARGS..."""
import pathlib, runpy, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(H / "core"))
import ours as O

def load(d, app):
    d = pathlib.Path(d)
    B = {r["flow_id"]: r for r in O.M.J(d / "raw_B.jsonl") if "flow_id" in r}
    calls_f = sorted((r for r in B.values() if r["port"] in (9700, 9710) and '"tools/call"' in O.body(r)), key=lambda r: (r["t_request"], r["flow_id"]))
    calls, tasks, models = O.M.load(d, [r["flow_id"] for r in calls_f], [t["flow_id"] for t in O.E8.c_requests(d, app)])
    for c, f in zip(calls, calls_f):
        c["result"] = O.result_time(f); c["legacy_result"] = O.legacy_result_time(f)
    return calls, tasks, models

O.load = load
script = sys.argv[1]; sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
