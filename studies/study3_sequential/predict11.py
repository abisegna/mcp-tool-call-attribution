"""Blind predictions. predict11.py UNITS_DIR OUT_DIR   (run with venv_tw: numpy, scipy, scikit-learn, gurobi)
Reads only raw_B, raw_C and adapter_C from copies under random names. Writes predictions.csv, events, raw baseline outputs and hashes."""
import csv, datetime, hashlib, json, math, pathlib, random, secrets, shutil, sys, time
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib"))
import rules as R
FILES = ("raw_B.jsonl", "raw_C.jsonl", "adapter_C.jsonl")
FIELDS = ["batch", "component", "app", "arm", "call_flow", "method", "decision", "task_flow", "candidates", "margin", "note"]
us = lambda t: None if t is None else int(round(t * 1e6))

def events_of(d, app):
    calls, tasks, models = R.load(d, app)
    B = {r["flow_id"]: r for r in R.J(d / "raw_B.jsonl") if "flow_id" in r}
    ev, key = [], {}
    def add(kind, flow, **kw):
        i = "s" + secrets.token_hex(6); key[i] = {"kind": kind, "flow": flow}; ev.append(dict(id=i, kind=kind, **kw))
    for t in tasks: add("ingress", t["flow"], start=us(t["t0"]), end=us(t["t1"]))
    for m in models:
        r = B[m["flow"]]; done = m["end"]
        for ts, ch in r.get("response_chunks") or []:
            if '"finish_reason":"tool_calls"' in ch or '"finish_reason":"stop"' in ch: done = ts
        add("model", m["flow"], start=us(m["start"]), end=us(m["end"]), finish=us(done), after_tool=m["tool_in"] is not None)
    for c in calls:
        end = B[c["flow"]].get("response_chunks"); add("mcp", c["flow"], start=us(c["start"]), end=us(end[-1][0] if end else None), result=us(c["result"]))
    random.SystemRandom().shuffle(ev)
    return ev, key

def rows_for(name, app, arm, d):
    calls, tasks, models = R.load(d, app); out = []
    comps = R.components(calls, tasks, models)
    seen = {c["flow"] for cs, _, _ in comps for c in cs}
    for c in calls:                                  # calls that start outside every client window stay in the denominator
        if c["flow"] not in seen:
            for m in ("sequential", "single_call", "model_timing", "sequential_fallback", "single_call_fallback", "rank_single", "rank_sequential"):
                out.append({"batch": name, "component": "", "app": app, "arm": arm, "call_flow": c["flow"], "method": m, "decision": "missing", "task_flow": "", "candidates": "", "margin": "", "note": "outside_client_window"})
    for k, (cs, ts, ms) in enumerate(comps):
        rev, maps = R.single_call(cs, ts, ms)
        mt, _ = R.single_call(cs, ts, ms, content=False)
        seq, info = R.sequential(cs, ts, ms)
        screen = ";".join(R.screen_counts(cs, ts, ms))
        cf = [dict(c, result=c["result"] if c["result"] is not None else c["end"]) for c in cs]
        sf, _ = R.sequential(cf, ts, ms); rf, _ = R.single_call(cf, ts, ms)
        rk = R.ranking(cs, ts, maps)
        rks = R.ranking_sequential(cs, ts, info) if isinstance(info, tuple) and seq and seq[0][0] in ("assigned", "ambiguous") else None
        def row(c, method, dec, ti, cand="", margin="", note=""):
            out.append({"batch": name, "component": k, "app": app, "arm": arm, "call_flow": c["flow"], "method": method, "decision": dec,
                        "task_flow": "" if ti is None else ts[ti]["flow"], "candidates": cand, "margin": margin, "note": note})
        for i, c in enumerate(cs):
            flows = lambda idx: "|".join(ts[t]["flow"] for t in idx)
            row(c, "sequential", seq[i][0], seq[i][1], flows(seq[i][2]), note=info if isinstance(info, str) else "")
            row(c, "single_call", rev[i][0], rev[i][1], flows(rev[i][2]), note=screen)
            row(c, "model_timing", mt[i][0], mt[i][1], flows(mt[i][2]))
            # predeclared secondary: when a call has no parseable result, use the end of its HTTP exchange
            row(c, "sequential_fallback", sf[i][0], sf[i][1], flows(sf[i][2]))
            row(c, "single_call_fallback", rf[i][0], rf[i][1], flows(rf[i][2]))
            for nm, r, base in (("rank_single", rk, rev[i][0]), ("rank_sequential", rks, seq[i][0])):
                if r: row(c, nm, "assigned", r[i][0], margin=repr(r[i][1]))
                else: row(c, nm, base if base not in ("assigned", "ambiguous") else "inconsistent", None)
    return out

def main(units, out):
    import tw_adapter as TW, crosstrace as CT
    units, out = pathlib.Path(units), pathlib.Path(out); blind = out / "blind"; blind.mkdir(parents=True, exist_ok=False)
    pmap, rows, ev_all, key = {}, [], [], {}
    src = sorted(units.iterdir(), key=lambda _: secrets.token_hex(4))
    for d in src:
        arm, app = d.name.split("-")[0], d.name.split("-")[1]
        if arm == "SMOKE": arm, app = "smoke", d.name.split("-")[1]
        name = f"x-{app}-{arm}-b{secrets.token_hex(6)}"; b = blind / name; b.mkdir()
        for f in FILES:
            if (d / f).exists(): shutil.copy(d / f, b / f)
        pmap[name] = d.name; t = time.time()
        rows += rows_for(name, app, arm, b)
        ev, k = events_of(b, app); key.update(k); ev_all.append({"batch": name, "app": f"{app}+{arm}", "events": ev})
        print(d.name, round(time.time() - t, 2), "s", file=sys.stderr, flush=True)
    ev_all.sort(key=lambda b: b["batch"])
    (out / "events.json").write_text(json.dumps(ev_all)); (out / "private_key.json").write_text(json.dumps(key)); (out / "private_map.json").write_text(json.dumps(pmap))
    tau = json.loads((H / "lib/tau_frozen.json").read_text()); raw = {"tw": {}, "ct": {}}
    for pool in sorted({b["app"] for b in ev_all}):
        e = [x for b in ev_all if b["app"] == pool for x in b["events"]]
        batch_of = {x["id"]: b["batch"] for b in ev_all if b["app"] == pool for x in b["events"]}
        for tool, mod in (("tw", TW), ("ct", CT)):
            for v in (f"{tool}_role_res", f"{tool}_mcp_res", f"{tool}_pool_res"):
                t = time.time()
                try: raw[tool][f"{pool}|{v}"] = mod.run(e, v) if tool == "tw" else mod.run(e, v, batch_of)
                except Exception as ex: raw[tool][f"{pool}|{v}"] = {"error": f"{type(ex).__name__}: {ex}"}
                print(pool, v, raw[tool][f"{pool}|{v}"].get("error") or round(time.time() - t, 2), file=sys.stderr, flush=True)
    for tool in raw: (out / f"{tool}_raw.json").write_text(json.dumps(raw[tool]))
    # projection onto call -> incoming request
    calls = {}
    for b in ev_all:
        for e in b["events"]:
            if e["kind"] == "mcp": calls.setdefault(b["app"], []).append((e["id"], b["batch"]))
    for tool, K in (("tw", 5), ("ct", 20)):
        for v in (f"{tool}_role_res", f"{tool}_mcp_res", f"{tool}_pool_res"):
            for pool, cs in calls.items():
                r = raw[tool].get(f"{pool}|{v}", {"error": "not run"}); inv = {}
                if "error" not in r:
                    for ing, m in r["ingress_to_mcp"].items(): inv.setdefault(m, []).append(ing)
                    pos = r["out_order"].index("mcp") if "out_order" in r else r["mcp_position"]
                app, arm = pool.split("+")
                for cid, batch in cs:
                    row = {"batch": batch, "component": "", "app": app, "arm": arm, "call_flow": key[cid]["flow"], "method": v, "decision": "", "task_flow": "", "candidates": "", "margin": "", "note": ""}
                    if "error" in r: row.update(decision="not_applicable", note=r["error"][:80])
                    elif len(inv.get(cid, [])) != 1: row["decision"] = "no_assignment" if not inv.get(cid) else "conflict"
                    else:
                        ing = inv[cid][0]; cands = r["candidates"].get(ing, {}).get("cands", [])
                        mine = [s for s, a in cands if len(a) > pos and a[pos] == cid]; other = [s for s, a in cands if len(a) <= pos or a[pos] != cid]
                        margin = float("inf") if not other else (max(mine) - max(other)) if mine else float("-inf")
                        row.update(decision="assigned", task_flow=key[ing]["flow"], margin=repr(margin))
                        t = tau[v]; t = float(t)
                        ab = not (margin > t or (math.isinf(margin) and margin > 0 and t < math.inf))
                    rows.append(row)
                    rows.append(dict(row, method=v + "+threshold", decision="abstain" if row["decision"] == "assigned" and ab else row["decision"], task_flow="" if row["decision"] == "assigned" and ab else row["task_flow"]))
    rows.sort(key=lambda r: (r["batch"], r["method"], r["call_flow"]))
    with open(out / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    sums = "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in ("predictions.csv", "events.json", "tw_raw.json", "ct_raw.json", "private_map.json"))
    (out / "HASHES_predictions.sha256").write_text(sums)
    (out / "FROZEN_AT.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    print("batches", len(pmap), "rows", len(rows)); print(sums, end="")

if __name__ == "__main__":
    main(*sys.argv[1:3])
