#!/usr/bin/env python
"""Predictions of L, G, T, M from the blind traffic (no references). methods.py BLIND_DIR PRED_DIR OUT_DIR"""
import collections as C, csv, hashlib, itertools, json, pathlib, sys
TOL = 0.05
J = lambda p: [json.loads(l) for l in open(p)] if p.exists() else []
body = lambda r, k="request_chunks": "".join(c[1] for c in r.get(k, []))
last_output = lambda r: r["response_chunks"][-1][0] if r.get("response_chunks") else None

# ---------------------------------------------------------------- pure decision core
def in_window(call, task):
    return task["t0"] - TOL <= call["start"] <= task["t1"] + TOL

def chains(call, task, models):
    """(m1, m2) pairs that time alone allows for this call inside this task."""
    first = [i for i, m in enumerate(models) if m["out"] is not None and task["t0"] - TOL <= m["start"] and m["out"] <= call["start"]]
    second = [i for i, m in enumerate(models) if m["out"] is not None and call["out"] is not None and call["out"] <= m["start"] and m["out"] <= task["t1"] + TOL]
    return [(a, b) for a in first for b in second if a != b]

def disjoint(options, used=frozenset()):
    if not options: return True
    return any(a not in used and b not in used and disjoint(options[1:], used | {a, b}) for a, b in options[0])

def solutions(level, calls, tasks, models, content_ok=None):
    """All bijections call -> task admissible at level G, T or M."""
    out = []
    for p in itertools.permutations(range(len(tasks)), len(calls)):
        if not all(in_window(c, tasks[t]) for c, t in zip(calls, p)): continue
        if level != "G":
            opts = [chains(c, tasks[t], models) for c, t in zip(calls, p)]
            if level == "M": opts = [[x for x in o if content_ok(i, x, p[i])] for i, o in enumerate(opts)]
            if not disjoint(opts): continue
        out.append(p)
    return out

def decide(level, calls, tasks, models, content_ok=None):
    """[(decision, task or None, number of candidates)] per call."""
    n = len(calls)
    if not calls or not tasks: return [("missing", None, 0)] * n
    if level == "L":
        cands = [[t for t, x in enumerate(tasks) if in_window(c, x)] for c in calls]
    else:
        if len(calls) != len(tasks): return [("one_to_one_violated", None, 0)] * n
        sols = solutions(level, calls, tasks, models, content_ok)
        cands = [sorted({s[i] for s in sols}) for i in range(n)]
    return [("assigned", c[0], 1) if len(c) == 1 else ("ambiguous", None, len(c)) if c else ("incoherent", None, 0) for c in cands]

# ---------------------------------------------------------------- traffic
def sse(text):
    for line in text.split("\n"):
        if line.startswith("data:") and "[DONE]" not in line:
            try: yield json.loads(line[5:])
            except ValueError: pass

def model_content(r):
    """tool calls emitted {id: (name, args)} and final text."""
    t = body(r, "response_chunks"); calls, parts, text = {}, {}, ""
    if t.lstrip().startswith("{"):
        try: m = json.loads(t)["choices"][0]["message"]
        except (ValueError, KeyError, IndexError): return {}, ""
        for c in m.get("tool_calls") or []: parts[c["id"]] = [c["function"]["name"], c["function"]["arguments"]]
        text = m.get("content") or ""
    else:
        cur = {}
        for e in sse(t):
            for ch in e.get("choices", []):
                d = ch.get("delta") or {}; text += d.get("content") or ""
                for c in d.get("tool_calls") or []:
                    k = c.get("index", 0)
                    if c.get("id"): cur[k] = c["id"]; parts[c["id"]] = ["", ""]
                    f = c.get("function") or {}
                    if k in cur: parts[cur[k]][0] += f.get("name") or ""; parts[cur[k]][1] += f.get("arguments") or ""
    for i, (name, args) in parts.items():
        try: calls[i] = (name, json.loads(args))
        except ValueError: pass
    return calls, text

def strings(text):
    out = set()
    def walk(v):
        if isinstance(v, str): out.add(v)
        elif isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
    for chunk in [text] + text.split("\n"):
        try: walk(json.loads(chunk.strip().strip("\0")))
        except ValueError: pass
    return out

def load(d, call_flows, client_flows):
    B = {r["flow_id"]: r for r in J(d / "raw_B.jsonl") if "flow_id" in r}; Cr = {r["flow_id"]: r for r in J(d / "raw_C.jsonl") if "flow_id" in r}
    ad = {r["flow_id"]: r for r in J(d / "adapter_C.jsonl")}
    calls = []
    for f in call_flows:
        r = B[f]; p = json.loads(body(r))["params"]
        calls.append({"flow": f, "start": r["t_request"], "out": last_output(r) or r["t_end"], "name": p["name"], "args": p.get("arguments")})
    tasks = [{"flow": f, "t0": ad[f]["t0"], "t1": ad[f]["t1"], "raw": body(Cr[f], "response_chunks")} for f in client_flows]
    models = []
    for r in sorted(B.values(), key=lambda r: (r["t_request"], r["flow_id"])):
        if r["method"] != "POST" or not r["path"].endswith("/chat/completions"): continue
        try: q = json.loads(body(r))
        except ValueError: q = {}
        msgs = q.get("messages") or []
        emitted, text = model_content(r)
        models.append({"start": r["t_request"], "out": last_output(r), "emitted": emitted, "text": text,
                       "tool_id": msgs[-1].get("tool_call_id") if msgs and msgs[-1].get("role") == "tool" else None})
    return calls, tasks, models

def content_filter(calls, tasks, models):
    values = [strings(t["raw"]) for t in tasks]
    def linked(x, text):
        hit = [i for i, t in enumerate(tasks) if x in t["raw"]] or [i for i, v in enumerate(values) if text and text in v]
        return hit or list(range(len(tasks)))
    def ok(i, chain, t):
        m1, m2 = models[chain[0]], models[chain[1]]; x = m2["tool_id"]
        if not x or x not in m1["emitted"]: return False
        name, args = m1["emitted"][x]
        return name.endswith(calls[i]["name"]) and args == calls[i]["args"] and t in linked(x, m2["text"])
    return ok

def main(blind, pred, out):
    blind, pred, out = map(pathlib.Path, (blind, pred, out)); out.mkdir(parents=True, exist_ok=True)
    units = list(csv.DictReader(open(pred / "observed_units.csv"))); frozen = list(csv.DictReader(open(pred / "predictions.csv")))
    by = C.defaultdict(dict)
    for p in frozen: by[p["blind_id"], p["method"]][int(p["call"])] = p
    rows = []
    for u in sorted(units, key=lambda u: u["blind_id"]):
        b = u["blind_id"]; n = int(u["observed_calls"])
        if not n: continue
        flows = [by[b, "full"][i]["flow_id"] for i in range(n)]; clients = [x for x in u["client_flow_ids"].split(";") if x]
        calls, tasks, models = load(blind / b, flows, clients)
        ok = content_filter(calls, tasks, models)
        for level in ("L", "G", "T", "M"):
            for i, (dec, t, k) in enumerate(decide(level, calls, tasks, models, ok)):
                rows.append({"blind_id": b, "call": i, "flow_id": flows[i], "method": level, "candidates": k, "decision": dec, "task_flow_id": tasks[t]["flow"] if t is not None else ""})
        for level, src in (("H", "window_args"), ("F", "full")):
            for i in range(n):
                p = by[b, src][i]
                rows.append({"blind_id": b, "call": i, "flow_id": p["flow_id"], "method": level, "candidates": 1 if p["decision"] == "assigned" else "", "decision": p["decision"], "task_flow_id": p["task_flow_id"]})
    with open(out / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("rows", len(rows), "sha256", hashlib.sha256((out / "predictions.csv").read_bytes()).hexdigest())

if __name__ == "__main__":
    main(*sys.argv[1:4])
