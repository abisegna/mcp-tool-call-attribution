"""PRIVATE evaluator side. Reference per call with the recovered Phase 9 procedure: signal 1 = application-context hook + local socket
port seen by the B proxy (evaluate8.truth_node); signal 2 = MCP session + JSON-RPC id serialised in the context (score9.second_signal).
strong = both agree; weak = signal 1 only; conflict; none."""
import pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ours as O
sys.path.append(str(O.P9 / "work/provider9")); sys.path.append(str(O.P9 / "traces9"))
import score9 as S

def reference(d, app, calls, tasks):
    """[(true task index or None, strength)] in the order of `calls`."""
    d = pathlib.Path(d); att = S.E7.predictions(d, app); ct = S.E8.c_requests(d, app)
    if not calls: return []
    truth, _ = S.E8.truth_node(d, att, ct)
    raw = {r["flow_id"]: r for r in S.J(d / "raw_B.jsonl") if "flow_id" in r}
    s2 = S.second_signal(d, [raw[p["flow_id"]] for p in att], ct)
    idx = [t["flow"] for t in tasks]; by = {}
    for p, a, b in zip(att, truth, s2):
        t, s = (None, "none") if a is None else (a, "weak") if b is None else (a, "strong") if a == b else (None, "conflict")
        by[p["flow_id"]] = (None if t is None else idx.index(ct[t]["flow_id"]), s)
    return [by.get(c["flow"], (None, "none")) for c in calls]
