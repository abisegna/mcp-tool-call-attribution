"""Phase 15, step 1 (run once): one blind materialisation of the Study 6 events for the tracing adapters.
Same code path as phase11/predict11.py events_of(): reads only raw_B, raw_C, adapter_C from copies under random names, through the
unchanged Phase 11 loader; opaque random ids; shuffled order. Writes events/events.json (predictor input) and, apart,
events_private/key.json (opaque id -> flow id) and map.json (blind batch name -> unit). No label, hook or register is read."""
import datetime, hashlib, json, pathlib, random, secrets, shutil, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent; sys.path.insert(0, str(X / "phase11/lib"))
import rules as R
FILES = ("raw_B.jsonl", "raw_C.jsonl", "adapter_C.jsonl"); us = lambda t: None if t is None else int(round(t * 1e6))
def events_of(d, app):                                   # verbatim logic of predict11.events_of
    calls, tasks, models = R.load(d, app)
    B = {r["flow_id"]: r for r in R.J(d / "raw_B.jsonl") if "flow_id" in r}; ev, key = [], {}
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
    random.SystemRandom().shuffle(ev); return ev, key, {"ports": sorted({c["port"] for c in calls}), "calls": len(calls)}
def main(units):
    out, priv, blind = H / "events", H / "events_private", H / "events_private/blind"; out.mkdir(exist_ok=False); blind.mkdir(parents=True, exist_ok=False)
    pmap, key, ev_all, acc = {}, {}, [], []
    for d in sorted(pathlib.Path(units).iterdir(), key=lambda _: secrets.token_hex(4)):
        arm, app = d.name.split("-")[0], d.name.split("-")[1]; name = f"x-{app}-{arm}-b{secrets.token_hex(6)}"; b = blind / name; b.mkdir()
        for f in FILES: shutil.copy(d / f, b / f)
        ev, k, a = events_of(b, app); pmap[name] = d.name; key.update(k); ev_all.append({"batch": name, "app": f"{app}+{arm}", "events": ev}); acc.append({"batch": name, **a})
    ev_all.sort(key=lambda b: b["batch"]); shutil.rmtree(blind)
    (out / "events.json").write_text(json.dumps(ev_all)); (priv / "key.json").write_text(json.dumps(key, sort_keys=True)); (priv / "map.json").write_text(json.dumps(pmap, sort_keys=True))
    (out / "conversion_accounting.json").write_text(json.dumps(acc, sort_keys=True))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    (H / "events_HASHES.sha256").write_text(f"{sha(out / 'events.json')}  events/events.json\n{sha(priv / 'key.json')}  events_private/key.json\n{sha(priv / 'map.json')}  events_private/map.json\n")
    (H / "events_MATERIALISED_AT.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    n = lambda k: sum(e["kind"] == k for b in ev_all for e in b["events"]); print("batches", len(ev_all), "ingress", n("ingress"), "model", n("model"), "mcp", n("mcp")); print(open(H / "events_HASHES.sha256").read(), end="")
if __name__ == "__main__": main(sys.argv[1])
