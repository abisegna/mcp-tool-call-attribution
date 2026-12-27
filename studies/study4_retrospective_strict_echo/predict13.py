"""Blind predictions of Phase 13. predict13.py UNITS_DIR OUT_DIR [APPS_FROM_NAME_INDEX]   (needs numpy/scipy for the ranking)
Reads only raw_B, raw_C and adapter_C from copies under random names. Every observed call of every batch gets a row per method.
Writes predictions.csv, group_diagnostics_blind.csv, the private name map and SHA-256 hashes. No label is read."""
import csv, datetime, hashlib, json, math, pathlib, secrets, shutil, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib"))
import rules13 as M, brute13 as BR
R = M.R
FILES = ("raw_B.jsonl", "raw_C.jsonl", "adapter_C.jsonl"); ENUM_LIMIT = 2_000_000
FIELDS = ["batch", "component", "app", "call_flow", "method", "decision", "task_flow", "candidates", "margin", "note", "path", "supported_slots", "slot_turn_sizes"]
def rows_for(name, app, d):
    calls, tasks, models = M.load13(d, app); out, diag = [], []
    comps = R.components(calls, tasks, models); inside = {c["flow"] for cs, _, _ in comps for c in cs}
    for c in calls:
        if c["flow"] not in inside:
            for m in ("sequential_hist", "mpc_all", "mpc_echo", "rank_hist", "rank_mpc_all", "rank_mpc_echo"):
                out.append(dict(batch=name, component="", app=app, call_flow=c["flow"], method=m, decision="missing", task_flow="", candidates="", margin="", note="outside_client_window", path="", supported_slots="", slot_turn_sizes=""))
    for k, (cs, ts, ms) in enumerate(comps):
        g = {"batch": name, "component": k, "app": app, "calls": len(cs), "tasks": len(ts), "calls_without_result": sum(c["result"] is None for c in cs), "multi": M.has_multi(ms)}
        g.update({f"all_{a}": b for a, b in M.structure(ms, "all").items()}); g.update({"echo_turn_reason": M.structure(ms, "echo")["turn_reason"], "echo_dropped_proposals": M.structure(ms, "echo")["dropped_proposals"]})
        res = {"sequential_hist": R.sequential(cs, ts, ms) + ("historical",)}
        for v in ("all", "echo"): res[f"mpc_{v}"] = M.multi_proposal_consensus(cs, ts, ms, v)
        if not M.has_multi(ms):                               # diagnostic: the general code on groups decided by the historical path
            gd, gi = M.general(cs, ts, ms, "all"); hd, hi = res["sequential_hist"][:2]
            g["general_equals_historical"] = (gd == hd) and (gi == hi)
        for meth, (dec, info, path) in res.items():
            ok = isinstance(info, tuple) and dec and dec[0][0] in ("assigned", "ambiguous")
            rk = R.ranking_sequential(cs, ts, info) if ok else None
            g[f"{meth}_outcome"] = ",".join(sorted({d[0] for d in dec})) if dec else "no_call"; g[f"{meth}_reason"] = info if isinstance(info, str) else ""
            if ok and meth != "sequential_hist" and path == "general":                 # independent exhaustive check on tractable groups
                built, _ = M.turns_of(ms, meth[4:]); maps = BR.enumerate_maps(cs, ts, ms, built, R.recipients, ENUM_LIMIT)
                if maps is None: g[f"{meth}_oracle"] = "skipped_limit"
                else:
                    sets_ok = [sorted({m[i] for m in maps}) for i in range(len(cs))] == [d[2] for d in dec]; bf = BR.margins(cs, ts, sorted(maps))
                    marg_ok = all(a[0] == b[0] and ((math.isinf(a[1]) and math.isinf(b[1])) or math.isclose(a[1], b[1], rel_tol=1e-9, abs_tol=1e-9)) for a, b in zip(rk, bf))
                    g[f"{meth}_oracle"] = "agree" if sets_ok and marg_ok else f"MISMATCH sets={sets_ok} margins={marg_ok}"; g[f"{meth}_oracle_maps"] = len(maps)
            sizes = {}
            if isinstance(info, tuple):
                em = {e[0]: len(m["emitted"]) for m in ms for e in m["emitted"]}
                sizes = {i: "|".join(str(z) for z in sorted({em[info[0][s]] for s in info[2][i]})) for i in range(len(cs))}
            for i, c in enumerate(cs):
                flows = "|".join(ts[t]["flow"] for t in dec[i][2])
                out.append(dict(batch=name, component=k, app=app, call_flow=c["flow"], method=meth, decision=dec[i][0], task_flow="" if dec[i][1] is None else ts[dec[i][1]]["flow"], candidates=flows, margin="",
                                note=info if isinstance(info, str) else "", path=path, supported_slots=len(info[2][i]) if isinstance(info, tuple) else "", slot_turn_sizes=sizes.get(i, "")))
                rm = "rank_hist" if meth == "sequential_hist" else "rank_" + meth
                if rk: out.append(dict(batch=name, component=k, app=app, call_flow=c["flow"], method=rm, decision="assigned", task_flow=ts[rk[i][0]]["flow"], candidates="", margin=repr(rk[i][1]), note="", path=path, supported_slots="", slot_turn_sizes=""))
                else: out.append(dict(batch=name, component=k, app=app, call_flow=c["flow"], method=rm, decision=dec[i][0] if dec[i][0] not in ("assigned", "ambiguous") else "inconsistent", task_flow="", candidates="", margin="", note="", path=path, supported_slots="", slot_turn_sizes=""))
        diag.append(g)
    return out, diag
def main(units, out, idx="1"):
    units, out = pathlib.Path(units), pathlib.Path(out); blind = out / "blind"; blind.mkdir(parents=True, exist_ok=False)
    pmap, rows, diag = {}, [], []
    for d in sorted(units.iterdir(), key=lambda _: secrets.token_hex(4)):
        app = d.name.split("-")[int(idx)]; name = f"y-{app}-{secrets.token_hex(6)}"; b = blind / name; b.mkdir()
        for f in FILES:
            if (d / f).exists(): shutil.copy(d / f, b / f)
        pmap[name] = d.name; r, g = rows_for(name, app, b); rows += r; diag += g
    rows.sort(key=lambda r: (r["batch"], r["method"], r["call_flow"])); diag.sort(key=lambda r: (r["batch"], r["component"]))
    with open(out / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    with open(out / "group_diagnostics_blind.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in diag for k in r))); w.writeheader(); w.writerows(diag)
    (out / "private_map.json").write_text(json.dumps(pmap, sort_keys=True)); shutil.rmtree(blind)
    sums = "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in ("predictions.csv", "group_diagnostics_blind.csv", "private_map.json"))
    (out / "HASHES_predictions.sha256").write_text(sums); (out / "SEALED_AT.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    print("batches", len(pmap), "rows", len(rows), "groups", len(diag)); print(sums, end="")
if __name__ == "__main__": main(*sys.argv[1:4])
