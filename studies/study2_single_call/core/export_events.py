"""Neutral observable events for the tracing baselines: opaque ids, shuffled record order, no labels.
export_events.py UNITS_DIR GLOB OUT_JSON KEY_JSON   (KEY_JSON maps opaque ids back to flows; evaluator only)"""
import json, pathlib, random, secrets, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ours as O
us = lambda t: None if t is None else int(round(t * 1e6))

def main(units, pattern, out, key):
    data, k = [], {}
    for d in sorted(pathlib.Path(units).glob(pattern), key=lambda _: secrets.token_hex(4)):
        app = d.name.split("-")[1]; calls, tasks, models = O.load(d, app)
        B = {r["flow_id"]: r for r in O.M.J(d / "raw_B.jsonl") if "flow_id" in r}
        mf = sorted((r for r in B.values() if r["method"] == "POST" and r["path"].endswith("/chat/completions")), key=lambda r: (r["t_request"], r["flow_id"]))
        bid = "b" + secrets.token_hex(6); ids = lambda: "s" + secrets.token_hex(6)
        ev = []
        for t in tasks:
            i = ids(); k[i] = {"unit": d.name, "kind": "ingress", "flow": t["flow"]}; ev.append({"id": i, "kind": "ingress", "start": us(t["t0"]), "end": us(t["t1"])})
        for r, m in zip(mf, models):
            done = m["out"]
            for ts, ch in r["response_chunks"]:
                if '"finish_reason":"tool_calls"' in ch or '"finish_reason":"stop"' in ch: done = ts
            try: last_role = json.loads(O.body(r))["messages"][-1]["role"]
            except (ValueError, KeyError, IndexError): last_role = None
            i = ids(); k[i] = {"unit": d.name, "kind": "model", "flow": r["flow_id"]}
            ev.append({"id": i, "kind": "model", "start": us(r["t_request"]), "end": us(m["out"]), "finish": us(done), "after_tool": last_role == "tool"})
        for c in calls:
            i = ids(); k[i] = {"unit": d.name, "kind": "mcp", "flow": c["flow"]}
            ev.append({"id": i, "kind": "mcp", "start": us(c["start"]), "end": us(c["out"]), "result": us(c["result"])})
        random.SystemRandom().shuffle(ev)
        data.append({"batch": bid, "app": app, "events": ev})
    pathlib.Path(out).write_text(json.dumps(data)); pathlib.Path(key).write_text(json.dumps(k))

if __name__ == "__main__":
    main(*sys.argv[1:5])
