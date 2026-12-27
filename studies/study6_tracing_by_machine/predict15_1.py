"""Phase 15.1: copy of phase15/predict15.py with ONE change - the pool key is application + arm + machine (partition.json) instead of
application + arm. Same frozen events (phase15/events/events.json), adapters, projection and thresholds. predict15_1.py OUT_DIR
Runs the Study 3 adapters unchanged (phase11/lib/tw_adapter.py with the TraceWeaver authors' code, phase11/lib/crosstrace.py) on one pool per
application (original pooling: application + arm), variants tw_role_res and ct_role_res, and projects their output onto call -> request with
the projection code of phase11/predict11.py (thresholds from phase11/lib/tau_frozen.json, strict '>'). events_private/key.json is used only to
translate opaque ids back to flow ids after the adapters have returned. No label is read."""
import csv, datetime, hashlib, json, math, pathlib, sys, time, traceback
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent; P15 = X / "phase15"; sys.path.insert(0, str(X / "phase11/lib"))
FIELDS = ["batch", "app", "pool", "call_flow", "method", "decision", "task_flow", "task_batch", "margin", "n_candidates", "note"]
def main(out):
    import tw_adapter as TW, crosstrace as CT
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=False); log = []
    for line in (P15 / "events_HASHES.sha256").read_text().splitlines():
        h, n = line.split(); assert hashlib.sha256((P15 / n).read_bytes()).hexdigest() == h, n
    part = json.loads((H / "partition.json").read_text())          # blind batch name -> pool id (application+arm|machine); the only change
    ev_all = json.loads((P15 / "events/events.json").read_text()); tau = json.loads((X / "phase11/lib/tau_frozen.json").read_text()); raw = {"tw": {}, "ct": {}}
    for pool in sorted(set(part.values())):
        e = [x for b in ev_all if part[b["batch"]] == pool for x in b["events"]]; batch_of = {x["id"]: b["batch"] for b in ev_all if part[b["batch"]] == pool for x in b["events"]}
        for tool, mod, v in (("tw", TW, "tw_role_res"), ("ct", CT, "ct_role_res")):
            t = time.time()
            try: raw[tool][f"{pool}|{v}"] = mod.run(e, v) if tool == "tw" else mod.run(e, v, batch_of)
            except Exception as ex: raw[tool][f"{pool}|{v}"] = {"error": f"{type(ex).__name__}: {ex}", "trace": traceback.format_exc()[-1500:]}
            log.append({"pool": pool, "variant": v, "events": len(e), "ingress": sum(x["kind"] == "ingress" for x in e), "seconds": round(time.time() - t, 2), "error": raw[tool][f"{pool}|{v}"].get("error", "")}); print(log[-1], file=sys.stderr, flush=True)
    for tool in raw: (out / f"{tool}_raw.json").write_text(json.dumps(raw[tool], sort_keys=True))
    key = json.loads((P15 / "events_private/key.json").read_text()); rows = []            # ---- projection (as predict11.py), after the adapters returned
    calls, where = {}, {}
    for b in ev_all:
        for e in b["events"]:
            where[e["id"]] = b["batch"]
            if e["kind"] == "mcp": calls.setdefault(part[b["batch"]], []).append((e["id"], b["batch"], e["result"]))
    for tool, K, v in (("tw", 5, "tw_role_res"), ("ct", 20, "ct_role_res")):
        for pool, cs in calls.items():
            r = raw[tool].get(f"{pool}|{v}", {"error": "not run"}); inv = {}
            if "error" not in r:
                for ing, m in r["ingress_to_mcp"].items(): inv.setdefault(m, []).append(ing)
                pos = r["out_order"].index("mcp") if "out_order" in r else r["mcp_position"]
            for cid, batch, res in cs:
                row = {"batch": batch, "app": pool.split("+")[0], "pool": pool, "call_flow": key[cid]["flow"], "method": v, "decision": "", "task_flow": "", "task_batch": "", "margin": "", "n_candidates": "", "note": ""}
                if "error" in r: row.update(decision="not_applicable", note=r["error"][:80])
                elif len(inv.get(cid, [])) != 1: row.update(decision="no_assignment" if not inv.get(cid) else "conflict", note="no_result_span" if res is None else "")
                else:
                    ing = inv[cid][0]; cands = r["candidates"].get(ing, {}).get("cands", [])
                    mine = [s for s, a in cands if len(a) > pos and a[pos] == cid]; other = [s for s, a in cands if len(a) <= pos or a[pos] != cid]
                    margin = float("inf") if not other else (max(mine) - max(other)) if mine else float("-inf")
                    row.update(decision="assigned", task_flow=key[ing]["flow"], task_batch=where[ing], margin=repr(margin), n_candidates=len(cands), note="list_at_limit" if len(cands) >= K else "")
                    t = float(tau[v]); ab = not (margin > t or (math.isinf(margin) and margin > 0 and t < math.inf))
                rows.append(row)
                rows.append(dict(row, method=v + "+threshold", decision="abstain" if row["decision"] == "assigned" and ab else row["decision"], task_flow="" if row["decision"] == "assigned" and ab else row["task_flow"],
                                 task_batch="" if row["decision"] == "assigned" and ab else row["task_batch"]))
    rows.sort(key=lambda r: (r["batch"], r["method"], r["call_flow"]))
    with open(out / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    (out / "run_log.json").write_text(json.dumps(log, indent=1))
    sums = "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in ("predictions.csv", "tw_raw.json", "ct_raw.json"))
    (out / "HASHES_predictions.sha256").write_text(sums); (out / "SEALED_AT.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    print("rows", len(rows)); print(sums, end="")
if __name__ == "__main__": main(sys.argv[1])
