"""Phase 17.1 A1. Label-free regeneration of strict and sequential consensus on the 60 Study 6 batches at client tolerances 50, 100, 200, 500 ms
(post hoc, offline). Logic of experiments/attribution_extension/scripts/e5_robust.py: the frozen rule code of study6_validation/lib is imported unchanged and the
single tolerance constant is set in BOTH modules (rules.EPS and rules13.EPS); groups (connected components of padded client windows) are rebuilt for each
value; no timestamp is altered; the loader is the frozen load13 (both MCP destinations: rules.MCP_PORTS). Three variants per tolerance:
 full    - tolerance used for grouping and for every window test (what Table C.3 reports);
 groups  - tolerance used only to build the groups, window tests at the frozen 50 ms;
 windows - groups at the frozen 50 ms, tolerance used only in the window tests.
Reads raw_B, raw_C, adapter_C of each batch under a random name; reads no reference, hook, register or manifest. timing_predict.py UNITS_DIR OUT_DIR"""
import csv, hashlib, json, pathlib, secrets, sys, datetime
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[2]; sys.path.insert(0, str(X / "study6_validation/lib"))
import rules13 as M
R = M.R; EPS0 = (R.EPS, M.EPS); assert EPS0 == (0.05, 0.05) and set(R.MCP_PORTS) == {9700, 9710}, (EPS0, R.MCP_PORTS)
units, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def seteps(v): R.EPS = M.EPS = v
rows, groups, pm = [], [], {}
for d in sorted(units.iterdir()):
    if not (d / "raw_B.jsonl").exists(): continue
    app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08")); name = "t" + secrets.token_hex(6); pm[name] = d.name
    seteps(0.05); calls, tasks, models = M.load13(d, app)
    for tol in (50, 100, 200, 500):
        for variant in ("full", "groups", "windows"):
            if tol == 50 and variant != "full": continue
            seteps(tol / 1000 if variant in ("full", "groups") else 0.05); comps = R.components(calls, tasks, models); inside = set()
            seteps(tol / 1000 if variant in ("full", "windows") else 0.05)
            groups.append(dict(batch=name, app=app, tolerance_ms=tol, variant=variant, groups=len(comps), requests_in_groups=sum(len(ts) for _, ts, _ in comps), largest_group_requests=max((len(ts) for _, ts, _ in comps), default=0)))
            for k, (cs, ts, ms) in enumerate(comps):
                st = M.multi_proposal_consensus(cs, ts, ms, "all")[0]; sq = R.sequential(cs, ts, ms)[0]
                for i, c in enumerate(cs):
                    inside.add(c["flow"]); win = sum(R.in_window(c, t) for t in ts)
                    for meth, dd in (("strict", st), ("sequential", sq)):
                        rows.append(dict(batch=name, app=app, tolerance_ms=tol, variant=variant, component=k, group_requests=len(ts), group_calls=len(cs), call_flow=c["flow"], method=meth, decision=dd[i][0],
                                         task_flow="" if dd[i][1] is None else ts[dd[i][1]]["flow"], candidates="|".join(sorted(ts[t]["flow"] for t in (dd[i][2] or []))), windows_containing_call=win))
            for c in calls:
                if c["flow"] not in inside:
                    for meth in ("strict", "sequential"): rows.append(dict(batch=name, app=app, tolerance_ms=tol, variant=variant, component="", group_requests=0, group_calls=0, call_flow=c["flow"], method=meth, decision="missing", task_flow="", candidates="", windows_containing_call=0))
seteps(0.05); assert (R.EPS, M.EPS) == EPS0
for nm, rr in (("predictions_timing.csv", rows), ("groups_timing.csv", groups)):
    with open(out / nm, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
(out / "private_map.json").write_text(json.dumps(pm, indent=0))
hs = "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in ("predictions_timing.csv", "groups_timing.csv", "private_map.json")); (out / "HASHES.sha256").write_text(hs)
(out / "SEALED_AT.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ\n")); print("batches", len(pm), "rows", len(rows)); print(hs)
