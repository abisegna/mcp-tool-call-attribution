#!/usr/bin/env python
"""Metrics of the supplement. score_supp.py BLIND PRED_DIR SUPP_PRED reference.csv OUT   (run after predictions.csv is hashed)"""
import collections as C, csv, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent)]
import methods as M, chain9 as CA
METHODS = ("H", "L", "G", "T", "M", "F")
NEST = {"G-L": ("G", "L"), "T-G": ("T", "G"), "M-T": ("M", "T"), "F-M": ("F", "M"), "F-T": ("F", "T"), "F-G": ("F", "G"), "F-H": ("F", "H")}

def write(p, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"]); w.writeheader(); w.writerows(rows)

def result(pred, ref):
    if not ref["true_task_flow_id"]: return "no_reference"
    if pred["decision"] == "assigned": return "correct" if pred["task_flow_id"] == ref["true_task_flow_id"] else "wrong"
    return pred["decision"]

def scopes(refs):
    yield "all", "all", lambda r: True
    for profile in ("P1", "P2"):
        for conv in ("shared", "separate"):
            f = lambda r, p=profile, c=conv: r["profile"] == p and r["conversation"] == c
            yield f"{profile}_{conv}", "pooled", f
            for app in ("V06", "V07", "V08"):
                yield f"{profile}_{conv}", app, lambda r, f=f, a=app: f(r) and r["app"] == a
            for n in ("2", "4"):
                yield f"{profile}_{conv}", f"n={n}", lambda r, f=f, n=n: f(r) and r["n"] == n
            yield f"{profile}_{conv}", "strong_reference_only", lambda r, f=f: f(r) and r["reference"] == "strong"

def main(blind, pred, supp, reference, out):
    blind, pred, supp, out = map(pathlib.Path, (blind, pred, supp, out)); out.mkdir(parents=True, exist_ok=True)
    refs = list(csv.DictReader(open(reference)))
    P = {(p["blind_id"], int(p["call"]), p["method"]): p for p in csv.DictReader(open(supp / "predictions.csv"))}
    res = {(r["blind_id"], int(r["call"]), m): result(P[r["blind_id"], int(r["call"]), m], r) for r in refs for m in METHODS}
    metrics, deltas, new_errors = [], [], []
    for scope, group, keep in scopes(refs):
        g = [r for r in refs if keep(r) and r["true_task_flow_id"]]
        if not g: continue
        N = len(g)
        for m in METHODS:
            by = C.defaultdict(list)
            for r in g: by[r["blind_id"]].append(res[r["blind_id"], int(r["call"]), m])
            n = C.Counter(x for v in by.values() for x in v); c, e = n["correct"], n["wrong"]
            metrics.append({"scope": scope, "group": group, "method": m, "N": N, "correct": c, "wrong": e,
                            **{f"unassigned_{k}": n[k] for k in ("ambiguous", "incoherent", "abstain", "one_to_one_violated", "missing")},
                            "correct_over_N": f"{c}/{N}", "coverage": f"{c + e}/{N}", "precision": f"{c}/{c + e}" if c + e else "NA",
                            "batches": len(by), "batches_all_correct": sum(all(x == "correct" for x in v) for v in by.values()), "batches_with_wrong": sum("wrong" in v for v in by.values())})
        units = C.defaultdict(list)
        for r in g: units[r["blind_id"]].append(r)
        cells = C.defaultdict(list)
        for u in sorted(units, key=lambda u: units[u][0]["unit"]):
            r = units[u][0]; cells[r["app"], r["conversation"], r["n"], r["profile"]].append(u)
        for name, (a, b) in NEST.items():
            diff = {u: sum((res[u, int(r["call"]), a] == "correct") - (res[u, int(r["call"]), b] == "correct") for r in rs) for u, rs in units.items()}
            R = random.Random(9)
            boot = sorted(100 * sum(diff[u] for u in s) / sum(len(units[u]) for u in s) for s in ([R.choice(v) for v in cells.values() for _ in v] for _ in range(10000)))
            pair = [(r, res[r["blind_id"], int(r["call"]), a], res[r["blind_id"], int(r["call"]), b]) for r in g]
            deltas.append({"scope": scope, "group": group, "comparison": name, "N": N, "delta_correct": sum(diff.values()), "delta_points": round(100 * sum(diff.values()) / N, 2),
                           "boot_2.5": round(boot[249], 2), "boot_97.5": round(boot[9749], 2),
                           "recovered": sum(x == "correct" and y != "correct" for _, x, y in pair), "lost_correct": sum(x != "correct" and y == "correct" for _, x, y in pair),
                           "new_wrong": sum(x == "wrong" and y != "wrong" for _, x, y in pair), "avoided_wrong": sum(x != "wrong" and y == "wrong" for _, x, y in pair)})
            if scope == "all":
                new_errors += [{"comparison": name, "unit": r["unit"], "call": r["call"], "reference": r["reference"], "other_method_result": y} for r, x, y in pair if x == "wrong" and y != "wrong"]
    # constraint checks on batches with complete reference
    checks = []
    frozen = C.defaultdict(dict)
    for p in csv.DictReader(open(pred / "predictions.csv")):
        if p["method"] == "full": frozen[p["blind_id"]][int(p["call"])] = p["flow_id"]
    observed = {u["blind_id"]: u for u in csv.DictReader(open(pred / "observed_units.csv"))}
    units = C.defaultdict(dict)
    for r in refs: units[r["blind_id"]][int(r["call"])] = r
    for u, rs in sorted(units.items(), key=lambda x: x[1][0]["unit"]):
        clients = observed[u]["client_flow_ids"].split(";"); flows = [frozen[u][i] for i in range(len(rs))]
        row = {"unit": rs[0]["unit"], "calls": len(rs), "client_requests": len(clients), "complete_reference": int(all(r["true_task_flow_id"] for r in rs.values()))}
        if not row["complete_reference"] or len(rs) != len(clients) or len({r["true_task_flow_id"] for r in rs.values()}) != len(rs):
            checks.append({**row, "first_excluding_constraint": "not_checkable"}); continue
        calls, tasks, models = M.load(blind / u, flows, clients); ok = M.content_filter(calls, tasks, models)
        truth = tuple(clients.index(rs[i]["true_task_flow_id"]) for i in range(len(rs)))
        for level in ("G", "T", "M"):
            row[f"truth_admissible_{level}"] = int(truth in M.solutions(level, calls, tasks, models, ok))
        app = rs[0]["app"]; stub = [{"unit": u, "app": app, "cond": "", "workload": "", "flow_id": f, "true_task": ""} for f in flows]
        import evaluate8 as E8
        order = [t["flow_id"] for t in E8.c_requests(blind / u, app)]
        full = {r["call"]: r["possible_tasks"] for r in CA.analyse(blind / u, app, stub) if r["level"] == "content+time"}
        row["truth_admissible_F"] = int(all(str(order.index(rs[i]["true_task_flow_id"])) in full[i].split(";") for i in range(len(rs))))
        row["first_excluding_constraint"] = next((n for n, k in (("window_one_to_one", "G"), ("model_timing", "T"), ("content_identifiers", "M")) if not row[f"truth_admissible_{k}"]), "none")
        checks.append(row)
    write(out / "metrics.csv", metrics); write(out / "paired_deltas.csv", deltas); write(out / "constraint_checks.csv", checks); write(out / "new_wrong_assignments.csv", new_errors)
    print("metrics", len(metrics), "deltas", len(deltas), "checks", len(checks))

if __name__ == "__main__":
    sys.path.insert(0, str(H.parent.parent / "phase8_mcp"))
    main(*sys.argv[1:6])
