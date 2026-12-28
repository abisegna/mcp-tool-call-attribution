"""E1 on recorded traces. e1_real.py DATASET_NAME UNITS_DIR OUT_DIR [UNIT_PREFIX]
Blind step: reads raw_B, raw_C, adapter_C only (frozen loader), runs the frozen strict rule and the independent enumerator in four
modes for every group, writes sets.csv (one row per call and mode) with its SHA-256. No label is read here."""
import csv, hashlib, json, pathlib, sys, datetime
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib")); sys.path.insert(0, str(H))
import rules13 as M, enum_e1 as E
R = M.R
MODES = ("full", "no_reply", "no_grouping", "window")
def main(name, units, out, prefix=""):
    units, out = pathlib.Path(units), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); rows = []
    for d in sorted(units.iterdir()):
        if not d.name.startswith(prefix) or not (d / "raw_B.jsonl").exists(): continue
        app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08"))
        calls, tasks, models = M.load13(d, app); comps = R.components(calls, tasks, models); inside = {c["flow"] for cs, _, _ in comps for c in cs}
        for c in calls:
            if c["flow"] not in inside:
                for m in ("impl_strict",) + MODES: rows.append({"dataset": name, "unit": d.name, "app": app, "component": "", "call_flow": c["flow"], "mode": m, "class": "outside_client_window", "candidates": "", "n_candidates": 0, "reason": "", "maps": 0, "complete": True, "runtime_ms": 0, "group_calls": 0, "group_requests": 0, "multi": ""})
        for k, (cs, ts, ms) in enumerate(comps):
            dec, info, path = M.multi_proposal_consensus(cs, ts, ms, "all")
            base = {"dataset": name, "unit": d.name, "app": app, "component": k, "group_calls": len(cs), "group_requests": len(ts), "multi": M.has_multi(ms)}
            for i, c in enumerate(cs):
                cls = {"assigned": "unique", "ambiguous": "multiple", "inapplicable": "out_of_model", "missing": "missing_result", "inconsistent": "empty"}[dec[i][0]]
                rows.append({**base, "call_flow": c["flow"], "mode": "impl_strict", "class": cls, "candidates": "|".join(ts[t]["flow"] for t in dec[i][2]), "n_candidates": len(dec[i][2]), "reason": info if isinstance(info, str) else "", "maps": "", "complete": True, "runtime_ms": ""})
            for m in MODES:
                r = E.analyse(cs, ts, ms, m)
                for i, c in enumerate(cs):
                    rows.append({**base, "call_flow": c["flow"], "mode": m, "class": r["class"][i], "candidates": "|".join(ts[t]["flow"] for t in r["S"][i]), "n_candidates": len(r["S"][i]), "reason": r["reason"], "maps": r["maps"], "complete": r["complete"], "runtime_ms": r["runtime_ms"]})
            r = E.analyse(cs, ts, ms, "full", relax_missing=True)
            for i, c in enumerate(cs):
                rows.append({**base, "call_flow": c["flow"], "mode": "full_relaxed_result", "class": r["class"][i], "candidates": "|".join(ts[t]["flow"] for t in r["S"][i]), "n_candidates": len(r["S"][i]), "reason": r["reason"], "maps": r["maps"], "complete": r["complete"], "runtime_ms": r["runtime_ms"]})
    with open(out / "sets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    h = hashlib.sha256((out / "sets.csv").read_bytes()).hexdigest(); (out / "SEALED.txt").write_text(f"{h}  sets.csv\n{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\n"); print(name, "rows", len(rows), h[:16])
if __name__ == "__main__": main(*sys.argv[1:5])
