"""E5 robustness of strict consensus to the timing assumptions (offline, recorded traces; post hoc, exploratory).
e5_robust.py NAME UNITS_DIR REFERENCE_CSV OUT_DIR [PREFIX]
(a) tolerance at the client boundary: 0, 10, 50 (frozen), 100, 200, 500, 1000 ms; (b) clock offset between the two capture points:
every backend timestamp shifted by -1000 ... +1000 ms; (c) timestamp resolution: all timestamps floored to 1 ms, 10 ms, 100 ms, 1 s.
The transformation is applied to the parsed events; the frozen rule decides; the reference is joined at the end."""
import copy, csv, pathlib, sys, collections as C
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib"))
import rules13 as M
R = M.R
def shift(calls, tasks, models, d):
    cs = copy.deepcopy(calls); ms = copy.deepcopy(models)
    for c in cs:
        for k in ("start", "result", "end"):
            if c.get(k) is not None: c[k] += d
    for m in ms:
        for k in ("start", "end"):
            if m.get(k) is not None: m[k] += d
    return cs, tasks, ms
def floor(calls, tasks, models, g):
    f = lambda x: None if x is None else (x // g) * g; cs = copy.deepcopy(calls); ts = copy.deepcopy(tasks); ms = copy.deepcopy(models)
    for c in cs:
        for k in ("start", "result", "end"): c[k] = f(c.get(k))
    for t in ts: t["t0"], t["t1"] = f(t["t0"]), f(t["t1"])
    for m in ms: m["start"], m["end"] = f(m["start"]), f(m["end"])
    return cs, ts, ms
def decide(calls, tasks, models):
    out = {}
    for cs, ts, ms in R.components(calls, tasks, models):
        dec, info, _ = M.multi_proposal_consensus(cs, ts, ms, "all")
        for c, d in zip(cs, dec): out[c["flow"]] = (d[0], None if d[1] is None else ts[d[1]]["flow"])
    return out
def main(name, units, ref, out, prefix=""):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); G = C.defaultdict(dict)
    for r in csv.DictReader(open(ref)):
        if r["reference"] == "strong": G[r["unit"]][r["flow_id"]] = r["true_task_flow_id"]
    conds = [("tolerance_ms", v) for v in (0, 10, 50, 100, 200, 500, 1000)] + [("backend_clock_offset_ms", v) for v in (-1000, -500, -200, -100, -50, -10, 0, 10, 50, 100, 200, 500, 1000)] + [("resolution_ms", v) for v in (0.001, 1, 10, 100, 1000)]
    agg = C.defaultdict(C.Counter); eps0 = (R.EPS, M.EPS)
    for d in sorted(pathlib.Path(units).iterdir()):
        if not d.name.startswith(prefix) or not (d / "raw_B.jsonl").exists(): continue
        app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08")); calls, tasks, models = M.load13(d, app); g = G[d.name]
        for kind, v in conds:
            R.EPS, M.EPS = eps0
            if kind == "tolerance_ms": R.EPS = M.EPS = v / 1000; ev = (calls, tasks, models)
            elif kind == "backend_clock_offset_ms": ev = shift(calls, tasks, models, v / 1000)
            else: ev = floor(calls, tasks, models, v / 1000)
            dec = decide(*ev); a = agg[(kind, v)]
            for f, t in g.items():
                cls, task = dec.get(f, ("missing", None)); a["N"] += 1
                if cls == "assigned": a["correct" if task == t else "false_consensus"] += 1; a["units_fc:" + d.name] += task != t
                else: a["abstain_" + cls] += 1
    R.EPS, M.EPS = eps0; rows = []
    for (kind, v), a in agg.items():
        n = a["N"]; A = a["correct"] + a["false_consensus"]
        rows.append({"dataset": name, "factor": kind, "value": v, "N": n, "correct": a["correct"], "false_consensus": a["false_consensus"], "batches_with_false_consensus": sum(1 for k, x in a.items() if k.startswith("units_fc:") and x), "coverage_pct": round(100 * A / n, 1),
                     "risk_pct": "NA" if not A else round(100 * a["false_consensus"] / A, 2), **{k: x for k, x in sorted(a.items()) if k.startswith("abstain_")}})
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "robustness.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, restval=0); w.writeheader(); w.writerows(rows)
    for r in rows: print(f'{name} {r["factor"]:24} {str(r["value"]):>7}  correct {r["correct"]:4} FC {r["false_consensus"]:3} (batches {r["batches_with_false_consensus"]}) cov {r["coverage_pct"]}')
if __name__ == "__main__": main(*sys.argv[1:6])
