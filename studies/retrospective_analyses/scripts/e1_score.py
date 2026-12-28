"""E1 scoring: joins the sealed candidate sets with the reference. e1_score.py NAME SETS_DIR REFERENCE_CSV MANIFEST_CSV STRATA OUT_DIR
STRATA = comma-separated manifest columns used as bootstrap strata. Writes per_call rows, class tables, paired mode differences."""
import csv, collections as C, hashlib, pathlib, random, sys
sys.dont_write_bytecode = True
name, sets, ref, man, strata, out = sys.argv[1:7]; sets, out = pathlib.Path(sets), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
want = (sets / "SEALED.txt").read_text().split()[0]; assert hashlib.sha256((sets / "sets.csv").read_bytes()).hexdigest() == want, "sets changed after sealing"
rd = lambda p: list(csv.DictReader(open(p))); S = rd(sets / "sets.csv"); G = {(r["unit"], r["flow_id"]): r for r in rd(ref)}; M = {r["unit"]: r for r in rd(man)}
MODES = ["impl_strict", "full", "no_reply", "no_grouping", "window", "full_relaxed_result"]; SEED, NB = 17091, 10000
rows = []
for r in S:
    g = G.get((r["unit"], r["call_flow"]), {"reference": "none", "true_task_flow_id": ""}); cand = r["candidates"].split("|") if r["candidates"] else []
    strong = g["reference"] == "strong"; uniq = r["class"] == "unique"
    rows.append({"run_id": r["unit"], "dataset": name, "app": r["app"], "condition": "C0", "observation_view": "V0", "mode": r["mode"], "split": "development" if "dev" in name else "confirmatory", "observed_call_id": r["call_flow"],
                 "gt_status": g["reference"], "true_origin": g["true_task_flow_id"] if strong else "", "predicted_origin": cand[0] if uniq else "", "status": r["class"], "candidate_origin_count": r["n_candidates"],
                 "solver_completeness": r["complete"], "is_correct": (strong and uniq and cand[0] == g["true_task_flow_id"]) if strong else "", "is_false_consensus": (strong and uniq and cand[0] != g["true_task_flow_id"]) if strong else "",
                 "truth_in_candidates": (g["true_task_flow_id"] in cand) if strong and cand else ("" if not strong else False), "runtime_ms": r["runtime_ms"], "error_reason": r["reason"], "component": r["component"], "multi_group": r["multi"]})
with open(out / "per_call.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
sc = [r for r in rows if r["gt_status"] == "strong"]; by = C.defaultdict(dict)
for r in sc: by[r["mode"]][(r["run_id"], r["observed_call_id"])] = r
N = len(by["impl_strict"]); units = sorted({r["run_id"] for r in sc}); cols = strata.split(",")
cells = C.defaultdict(list)
for u in units: cells[tuple(M[u][c] for c in cols)].append(u)
rnd = random.Random(SEED); draws = [[rnd.choice(c) for c in cells.values() for _ in c] for _ in range(NB)]
def per_unit(f):
    d = C.Counter()
    for r in sc:
        if f(r): d[r["run_id"]] += 1
    return d
nu = per_unit(lambda r: r["mode"] == "impl_strict")
def ci(num):                                   # num: Counter unit -> numerator; ratio of totals
    v = []
    for dr in draws:
        den = sum(nu[u] for u in dr); v.append(100 * sum(num[u] for u in dr) / den if den else None)
    v = sorted(x for x in v if x is not None); return round(v[int(.025 * len(v))], 1), round(v[int(.975 * len(v)) - 1], 1)
summ, cls = [], []
for sc_name, flt in [("all", lambda r: True)] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")]:
    for m in MODES:
        R = [r for r in by[m].values() if flt(r)]; n = len(R)
        if not n: continue
        a = sum(r["status"] == "unique" for r in R); e = sum(r["is_false_consensus"] is True for r in R); k = C.Counter(r["status"] for r in R); t = sum(r["truth_in_candidates"] is True for r in R); wc = sum(bool(r["candidate_origin_count"]) and int(r["candidate_origin_count"]) > 0 for r in R)
        row = {"dataset": name, "scope": sc_name, "mode": m, "N": n, "unique_origin": a, "unique_and_correct": a - e, "false_consensus": e, "coverage_pct": round(100 * a / n, 1), "risk_pct": "NA" if not a else round(100 * e / a, 1),
               "calls_with_candidates": wc, "truth_in_candidates": t, "truth_excluded_local": wc - t, "mean_candidates_when_any": round(sum(int(r["candidate_origin_count"]) for r in R) / wc, 2) if wc else "NA", "incomplete_enumeration": sum(str(r["solver_completeness"]) == "False" for r in R)}
        if sc_name == "all": row["coverage_lo"], row["coverage_hi"] = ci(per_unit(lambda r, m=m: r["mode"] == m and r["status"] == "unique"))
        summ.append(row)
        for c, v in sorted(k.items()): cls.append({"dataset": name, "scope": sc_name, "mode": m, "class": c, "calls": v, "pct_of_N": round(100 * v / n, 1)})
        for z, v in sorted(C.Counter(int(r["candidate_origin_count"]) for r in R).items()): cls.append({"dataset": name, "scope": sc_name, "mode": m, "class": f"|S|={z}", "calls": v, "pct_of_N": round(100 * v / n, 1)})
pair = []
for a, b in (("full", "no_reply"), ("no_reply", "no_grouping"), ("full", "no_grouping"), ("no_grouping", "window"), ("full", "impl_strict"), ("full_relaxed_result", "full")):
    ua = per_unit(lambda r: r["mode"] == a and r["status"] == "unique"); ub = per_unit(lambda r: r["mode"] == b and r["status"] == "unique"); d = C.Counter({u: ua[u] - ub[u] for u in units}); lo, hi = ci(d)
    elim = sum(int(by[b][k]["candidate_origin_count"]) - int(by[a][k]["candidate_origin_count"]) for k in by[a] if int(by[a][k]["candidate_origin_count"]) > 0 and int(by[b][k]["candidate_origin_count"]) > 0)
    grew = sum(int(by[a][k]["candidate_origin_count"]) > int(by[b][k]["candidate_origin_count"]) > 0 for k in by[a])
    pair.append({"dataset": name, "a": a, "b": b, "N": N, "unique_a": sum(ua.values()), "unique_b": sum(ub.values()), "difference_points": round(100 * (sum(ua.values()) - sum(ub.values())) / N, 1), "lo": lo, "hi": hi,
                 "alternative_origins_eliminated_by_a": elim, "calls_where_a_has_more_origins_than_b": grew, "seed": SEED, "resamples": NB})
agree = sum((by["impl_strict"][k]["status"], by["impl_strict"][k]["predicted_origin"], by["impl_strict"][k]["candidate_origin_count"]) == (by["full"][k]["status"], by["full"][k]["predicted_origin"], by["full"][k]["candidate_origin_count"]) for k in by["full"])
allc = C.Counter(r["gt_status"] for r in rows if r["mode"] == "impl_strict")
for nm, d in (("summary.csv", summ), ("classes.csv", cls), ("paired_modes.csv", pair)):
    with open(out / nm, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in d for k in r))); w.writeheader(); w.writerows(d)
print(name, "calls", sum(allc.values()), dict(allc), "N", N, "impl == independent on", agree, "of", len(by["full"]))
for r in summ:
    if r["scope"] == "all": print(" ", r["mode"], "unique", r["unique_origin"], "FC", r["false_consensus"], "cov", r["coverage_pct"], (r.get("coverage_lo"), r.get("coverage_hi")), "truth_excluded", r["truth_excluded_local"], "mean|S|", r["mean_candidates_when_any"])
