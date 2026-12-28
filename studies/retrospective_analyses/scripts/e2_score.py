"""E2 scoring of the censored views. e2_score.py NAME DECISIONS_DIR REFERENCE_CSV MANIFEST_CSV STRATA OUT_DIR"""
import csv, gzip, hashlib, json, pathlib, random, sys, collections as C
sys.dont_write_bytecode = True
name, dd, ref, man, strata, out = sys.argv[1:7]; dd, out = pathlib.Path(dd), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
G = {(r["unit"], r["flow_id"]): r for r in csv.DictReader(open(ref))}; MAN = {r["unit"]: r for r in csv.DictReader(open(man))}
METH = ("strict", "strict_guard", "sequential", "rank_threshold", "rank_forced"); SEED, NB = 17091, 10000
agg = C.defaultdict(C.Counter); unit_agg = C.defaultdict(lambda: C.defaultdict(C.Counter)); fc_rows = []; h = hashlib.sha256(); nviews = 0
with gzip.open(dd / "decisions.jsonl.gz", "rt") as f:
    for line in f:
        line = line.rstrip("\n"); h.update(line.encode()); v = json.loads(line); nviews += 1; u = v["unit"]; removed_req = {x[1] for x in v["removed"] if x[0] == "request"}
        for key in ((v["family"], "all"), (v["family"], v["kind"])):
            for m in METH: agg[key + (m,)]["views"] += 1
        seen_fc = C.Counter()
        for flow, d in v["decisions"].items():
            g = G.get((u, flow))
            for m in METH:
                cls, task, cand, why = d[m]
                for key in ((v["family"], "all"), (v["family"], v["kind"])):
                    a = agg[key + (m,)]; a["calls_in_view"] += 1
                    if not g or g["reference"] != "strong": a["calls_without_strong_reference"] += 1; continue
                    a["N"] += 1; cens = g["true_task_flow_id"] in removed_req; a["N_true_origin_censored"] += cens
                    if cls == "assigned":
                        ok = task == g["true_task_flow_id"]; a["correct"] += ok; a["false_consensus"] += not ok; a["false_consensus_origin_censored"] += (not ok) and cens
                    else: a["abstain_" + cls] += 1
                    if cand: a["with_candidates"] += 1; a["truth_excluded_local"] += g["true_task_flow_id"] not in cand
                    if key[1] == "all":
                        ua = unit_agg[(v["family"], m)][u]; ua["N"] += 1; ua["A"] += cls == "assigned"; ua["FC"] += cls == "assigned" and task != g["true_task_flow_id"]
                        if cls == "assigned" and task != g["true_task_flow_id"]:
                            seen_fc[m] += 1; fc_rows.append({"dataset": name, "unit": u, "family": v["family"], "kind": v["kind"], "removed": json.dumps(v["removed"]), "method": m, "call_flow": flow, "assigned": task, "true": g["true_task_flow_id"], "true_origin_censored": cens})
        for m in METH:
            for key in ((v["family"], "all"), (v["family"], v["kind"])): agg[key + (m,)]["views_with_false_consensus"] += seen_fc[m] > 0
assert h.hexdigest() == (dd / "SEALED.txt").read_text().split()[0], "decisions changed after sealing"
cols = strata.split(","); units = sorted({u for d in unit_agg.values() for u in d}); cells = C.defaultdict(list)
for u in units: cells[tuple(MAN[u][c] for c in cols)].append(u)
rnd = random.Random(SEED); draws = [[rnd.choice(c) for c in cells.values() for _ in c] for _ in range(NB)]
def ci(d, num, den):
    v = sorted(100 * sum(d[u][num] for u in dr) / s for dr in draws for s in [sum(d[u][den] for u in dr)] if s)
    return ("NA", "NA") if not v else (round(v[int(.025 * len(v))], 2), round(v[int(.975 * len(v)) - 1], 2))
rows = []
for (fam, kind, m), a in sorted(agg.items()):
    n = a["N"]; A = a["correct"] + a["false_consensus"]
    r = {"dataset": name, "family": fam, "kind": kind, "method": m, "views": a["views"], "calls_in_views": a["calls_in_view"], "N": n, "correct": a["correct"], "false_consensus": a["false_consensus"], "of_which_true_origin_censored": a["false_consensus_origin_censored"],
         "coverage_pct": "NA" if not n else round(100 * A / n, 2), "FC_over_N_pct": "NA" if not n else round(100 * a["false_consensus"] / n, 3), "FC_over_A_pct": "NA" if not A else round(100 * a["false_consensus"] / A, 3),
         "views_with_false_consensus": a["views_with_false_consensus"], "truth_excluded_local": a["truth_excluded_local"], "with_candidates": a["with_candidates"], **{k: v for k, v in sorted(a.items()) if k.startswith("abstain_")}}
    if kind == "all": r["coverage_lo"], r["coverage_hi"] = ci(unit_agg[(fam, m)], "A", "N"); r["FC_over_N_lo"], r["FC_over_N_hi"] = ci(unit_agg[(fam, m)], "FC", "N")
    rows.append(r)
keys = list(dict.fromkeys(k for r in rows for k in r))
with open(out / "censoring_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys, restval=0); w.writeheader(); w.writerows(rows)
with open(out / "false_consensus_cases.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["dataset", "unit", "family", "kind", "removed", "method", "call_flow", "assigned", "true", "true_origin_censored"]); w.writeheader(); w.writerows(fc_rows)
print(name, "views", nviews)
for r in rows:
    if r["kind"] == "all": print(f'  {r["family"]:4} {r["method"]:15} views {r["views"]:6} N {r["N"]:7} correct {r["correct"]:7} FC {r["false_consensus"]:5} (origin censored {r["of_which_true_origin_censored"]}) cov {r["coverage_pct"]} FC/A {r["FC_over_A_pct"]} views with FC {r["views_with_false_consensus"]} truth excluded {r["truth_excluded_local"]}')
