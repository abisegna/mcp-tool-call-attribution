"""Blind predictions for a set of batches. predict.py UNITS_DIR GLOB OUT_DIR GROUPING   (GROUPING: 'app' or 'app_group')
Traffic files are copied under random batch ids; only the application (and, for 'app_group', main/diagnostic pool) is visible.
Writes predictions.csv, events.json, baseline raw outputs, HASHES; private_map.json and private_key.json are for the evaluator."""
import csv, datetime, hashlib, json, pathlib, secrets, shutil, subprocess, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ours as O, export_events as X
FILES = ("adapter_B.jsonl", "adapter_C.jsonl", "evidence_B.jsonl", "evidence_C.jsonl", "flows_B.jsonl", "flows_C.jsonl", "egress_B.jsonl", "egress_C.jsonl", "raw_B.jsonl", "raw_C.jsonl")
VENV = str(H.parent / "venv_tw/bin/python")
FIELDS = ["batch", "app", "pool", "call_flow", "method", "decision", "task_flow", "margin", "n_candidates", "seconds"]

def main(units, pattern, out, grouping):
    out = pathlib.Path(out); blind = out / "blind"; blind.mkdir(parents=True, exist_ok=False)
    src = sorted(pathlib.Path(units).glob(pattern)); ids = {d: "b" + secrets.token_hex(6) for d in src}
    rows, pmap = [], {}
    for d in sorted(src, key=lambda d: ids[d]):
        app = d.name.split("-")[1]; pool = "diag" if grouping == "app_group" and d.name.startswith("N-") else "main"
        b = blind / f"x-{app}-{pool}-{ids[d]}"; b.mkdir()
        for f in FILES:
            if (d / f).exists(): shutil.copy(d / f, b / f)
        pmap[b.name] = d.name
        t = datetime.datetime.now().timestamp(); calls, tasks, models, res = O.predict(b, app); sec = datetime.datetime.now().timestamp() - t
        for m, out_m in res.items():
            for c, (kind, ti, cand) in zip(calls, out_m):
                rows.append({"batch": b.name, "app": app, "pool": pool, "call_flow": c["flow"], "method": m, "decision": kind,
                             "task_flow": tasks[ti]["flow"] if ti is not None else "", "margin": "", "n_candidates": len(cand), "seconds": round(sec, 3)})
    # tracing baselines on neutral events, one pool per application (and design group)
    ev, key = [], {}
    for name in pmap:
        _, app, pool, _ = name.split("-"); X_out, K_out = out / "_e.json", out / "_k.json"
        X.main(blind, name, X_out, K_out)
        e = json.loads(X_out.read_text()); key.update(json.loads(K_out.read_text())); X_out.unlink(); K_out.unlink()
        ev.append(dict(e[0], app=f"{app}+{pool}", batch=name))
    ev.sort(key=lambda b: b["batch"])
    (out / "events.json").write_text(json.dumps(ev)); (out / "private_key.json").write_text(json.dumps(key)); (out / "private_map.json").write_text(json.dumps(pmap))
    subprocess.run([VENV, str(H / "tw_adapter.py"), str(out / "events.json"), str(out / "tw_raw.json")], check=True)
    subprocess.run([VENV, str(H / "crosstrace.py"), str(out / "events.json"), str(out / "ct_raw.json")], check=True)
    rows += baseline_rows(ev, key, json.loads((out / "tw_raw.json").read_text()), json.loads((out / "ct_raw.json").read_text()))
    rows.sort(key=lambda r: (r["batch"], r["method"], r["call_flow"]))
    with open(out / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    sums = "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in ("predictions.csv", "events.json", "tw_raw.json", "ct_raw.json"))
    (out / "HASHES_predictions.sha256").write_text(sums)
    (out / "FROZEN_AT.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    print("batches", len(pmap), "rows", len(rows)); print(sums, end="")

def baseline_rows(ev, key, tw, ct):
    """Project each baseline output on the link MCP call -> incoming request."""
    rows = []
    calls = {}                                                # pool -> [(event id, batch)]
    for b in ev:
        for e in b["events"]:
            if e["kind"] == "mcp": calls.setdefault(b["app"], []).append((e["id"], b["batch"]))
    for raw, variants in ((tw, ("tw_mcp_end", "tw_mcp_res", "tw_role_end", "tw_role_res", "tw_pool_end", "tw_pool_res")),
                          (ct, ("ct_mcp_end", "ct_mcp_res", "ct_role_end", "ct_role_res", "ct_pool_end", "ct_pool_res"))):
        for pool, cs in calls.items():
            for v in variants:
                r = raw.get(f"{pool}|{v}", {"error": "not run"}); inv = {}
                if "error" not in r:
                    for ing, m in r["ingress_to_mcp"].items(): inv.setdefault(m, []).append(ing)
                    pos = r["out_order"].index("mcp") if "out_order" in r else r["mcp_position"]
                app, grp = pool.split("+")
                for cid, batch in cs:
                    row = {"batch": batch, "app": app, "pool": grp, "call_flow": key[cid]["flow"], "method": v, "task_flow": "", "margin": "", "n_candidates": "", "seconds": r.get("seconds", "")}
                    if "error" in r: row["decision"] = "not_applicable"
                    elif len(inv.get(cid, [])) == 0: row["decision"] = "no_assignment"
                    elif len(inv[cid]) > 1: row["decision"] = "conflict"
                    else:
                        ing = inv[cid][0]; cands = r["candidates"].get(ing, {}).get("cands", [])
                        mine = [s for s, a in cands if len(a) > pos and a[pos] == cid]; other = [s for s, a in cands if len(a) <= pos or a[pos] != cid]
                        row.update(decision="assigned", task_flow=key[ing]["flow"], n_candidates=len(cands),
                                   margin="inf" if not other else (repr(max(mine) - max(other)) if mine else "-inf"))
                    rows.append(row)
    return rows

if __name__ == "__main__":
    main(*sys.argv[1:5])
