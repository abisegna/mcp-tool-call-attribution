"""R / M / T families and F on one batch directory (raw captures only; no reference). Frozen Phase 9 code is imported, never modified."""
import itertools, json, pathlib, sys
sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[2]; P9 = ROOT / "phase9"
for p in (P9 / "supplement_offline_attribution", P9, ROOT / "phase8_mcp", ROOT / "phase7_mcp"): sys.path.append(str(p))
import methods as M, chain9 as CA, evaluate7 as E7, evaluate8 as E8
body = M.body

def result_time(flow):
    """Time of the first chunk after which the JSON-RPC response with the request id and result/error is completely parseable
    (SSE: a newline-terminated data line; plain JSON: the whole body). None if never."""
    rid = json.loads(body(flow))["id"]; buf = ""; seen = 0
    for ts, ch in flow["response_chunks"]:
        buf += ch
        lines = buf[seen:].split("\n")[:-1]                      # only complete lines
        for line in lines:
            seen += len(line) + 1
            if line.startswith("data:"):
                try: m = json.loads(line[5:].strip())
                except ValueError: continue
                if m.get("id") == rid and ("result" in m or "error" in m): return ts
        if buf.lstrip().startswith("{"):
            try: m = json.loads(buf)
            except ValueError: continue
            if m.get("id") == rid and ("result" in m or "error" in m): return ts
    return None

def legacy_result_time(flow):
    """Phase 9 post hoc sensitivity (forpaper/diagnose.py), kept for reconciliation only."""
    got = [ts for ts, ch in flow["response_chunks"] if '"result"' in ch or '"error"' in ch]
    return got[0] if got else M.last_output(flow) or flow["t_end"]

def load(d, app):
    d = pathlib.Path(d)
    B = {r["flow_id"]: r for r in M.J(d / "raw_B.jsonl") if "flow_id" in r}
    calls_f = sorted((r for r in B.values() if r["port"] == 9700 and '"tools/call"' in body(r)), key=lambda r: (r["t_request"], r["flow_id"]))
    clients = [t["flow_id"] for t in E8.c_requests(d, app)]
    calls, tasks, models = M.load(d, [r["flow_id"] for r in calls_f], clients)
    for c, f in zip(calls, calls_f):
        c["result"] = result_time(f); c["legacy_result"] = legacy_result_time(f)
    return calls, tasks, models

def content_filter(calls, tasks, models, use_name=True):
    values = [M.strings(t["raw"]) for t in tasks]
    def linked(x, text):
        hit = [i for i, t in enumerate(tasks) if x in t["raw"]] or [i for i, v in enumerate(values) if text and text in v]
        return hit or list(range(len(tasks)))
    def ok(i, chain, t):
        m1, m2 = models[chain[0]], models[chain[1]]; x = m2["tool_id"]
        if not x or x not in m1["emitted"]: return False
        name, args = m1["emitted"][x]
        return (not use_name or name.endswith(calls[i]["name"])) and args == calls[i]["args"] and t in linked(x, m2["text"])
    return ok

# variant -> (level of M.solutions, call-output time, use name)
FAMILY = {"M": ("M", "out", True), "R": ("M", "result", True), "M_noname": ("M", "out", False), "R_noname": ("M", "result", False),
          "T": ("T", "out", None), "T_result": ("T", "result", None), "G": ("G", "out", None)}

def family(calls, tasks, models, variant):
    """[(decision, task index or None, candidate task indices)] per call; all admissible solutions."""
    level, clock, use_name = FAMILY[variant]; n = len(calls)
    if not calls or not tasks: return [("missing_input", None, [])] * n
    if level != "G" and any(c[clock] is None for c in calls): return [("missing_input", None, [])] * n
    cs = [dict(c, out=c[clock]) for c in calls]
    if n != len(tasks): return [("precondition_violated", None, [])] * n
    ok = content_filter(cs, tasks, models, use_name) if level == "M" else None
    sols = M.solutions(level, cs, tasks, models, ok)
    out = []
    for i in range(n):
        c = sorted({s[i] for s in sols})
        out.append(("assigned", c[0], c) if len(c) == 1 else ("ambiguous", None, c) if c else ("incoherent", None, []))
    return out

def frozen_F(d, app, calls, tasks):
    stub = [{"unit": "b", "app": app, "cond": "", "workload": "", "flow_id": c["flow"], "true_task": ""} for c in calls]
    if not calls: return []
    res = {r["call"]: r for r in CA.analyse(pathlib.Path(d), app, stub) if r["level"] == "content+time"}
    order = [t["flow_id"] for t in E8.c_requests(pathlib.Path(d), app)]; idx = [t["flow"] for t in tasks]
    out = []
    for i in range(len(calls)):
        r = res[i]; c = sorted({idx.index(order[int(x)]) for x in r["possible_tasks"].split(";") if x != ""})
        kind = "incoherent" if r["admissible_task_assignments"] == 0 else "assigned" if r["determined"] else "ambiguous"
        out.append((kind, c[0] if kind == "assigned" else None, c))
    return out

def window_args(d, app, calls, tasks):
    att = E7.predictions(pathlib.Path(d), app); ct = E8.c_requests(pathlib.Path(d), app)
    res = {a["flow_id"]: r["R_args"] for a, r in zip(att, E7.rules_attribution(att, ct))}; idx = [t["flow"] for t in tasks]
    out = []
    for c in calls:
        v = res[c["flow"]]
        out.append(("assigned", idx.index(ct[v]["flow_id"]), [idx.index(ct[v]["flow_id"])]) if isinstance(v, int) else (v if v != "abstain" else "abstain", None, []))
    return out

def predict(d, app):
    calls, tasks, models = load(d, app)
    res = {v: family(calls, tasks, models, v) for v in FAMILY}
    res["F"] = frozen_F(d, app, calls, tasks); res["window_args"] = window_args(d, app, calls, tasks)
    return calls, tasks, models, res
