"""Scoring; reads the private reference only now. score.py PRED_DIR REFERENCE_CSV UNITS_DIR OUT_DIR TAU_MODE
TAU_MODE = 'cv' (10A: per block from the other blocks) or a JSON file of frozen thresholds {method: tau} (10B)."""
import collections as C, csv, hashlib, json, math, pathlib, random, sys
sys.dont_write_bytecode = True
BASE = tuple(f"{a}_{b}_{c}" for a in ("tw", "ct") for b in ("mcp", "role", "pool") for c in ("end", "res"))
OURS = ("F", "M", "R", "M_noname", "R_noname", "T", "T_result", "G", "window_args")
KINDS = ("correct", "wrong", "ambiguous", "incoherent", "not_applicable", "precondition_violated", "missing_input", "no_assignment", "conflict", "abstain")
PAIRS = [("R", "F"), ("R", "M"), ("R", "R_noname"), ("M", "M_noname"), ("M", "M_noname"), ("R", "T_result"), ("R", "T"), ("F", "T"), ("F", "T_result"), ("R", "window_args"),
         ("R", "tw_role_res"), ("R", "ct_role_res"), ("R", "tw_mcp_res"), ("R", "ct_mcp_res"), ("T_result", "tw_pool_res"), ("T_result", "ct_pool_res"), ("F", "tw_role_res"), ("F", "ct_role_res")]
PAIRS = list(dict.fromkeys(PAIRS))
R_ = lambda p: list(csv.DictReader(open(p)))

def put(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"]); w.writeheader(); w.writerows(rows)

def meta(unit):
    g, app, conv, n, prof, blk = unit.split("-")
    return {"group": {"E9B": "historic", "T": "main", "N": "diag"}[g], "app": app, "conv": conv, "n": n[1:], "profile": prof, "block": blk[1:]}

def identity(units_dir, unit):
    calls = []
    for l in open(pathlib.Path(units_dir) / unit / "raw_B.jsonl"):
        r = json.loads(l); b = "".join(x[1] for x in r.get("request_chunks", []))
        if r.get("port") == 9700 and '"tools/call"' in b:
            p = json.loads(b)["params"]; calls.append((p["name"], json.dumps(p.get("arguments"), sort_keys=True)))
    if len({a for _, a in calls}) > 1: return "different_arguments"
    return "identical_name_and_arguments" if len(set(calls)) <= 1 else "identical_arguments_mixed_names"

def tau_from(rows):
    wrong = [float(r["margin"]) for r in rows if r["result"] == "wrong"]
    return max(wrong) if wrong else -math.inf

def main(pred, reference, units, out, tau_mode):
    pred, out = pathlib.Path(pred), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    pmap = json.loads((pred / "private_map.json").read_text())
    ref = {(r["unit"], r["flow_id"]): r for r in R_(reference)}
    ids = {u: identity(units, u) for u in set(pmap.values())}
    rows = []
    for p in R_(pred / "predictions.csv"):
        u = pmap[p["batch"]]; r = ref.get((u, p["call_flow"]))
        true = r["true_task_flow_id"] if r else ""; strength = r["reference"] if r else "none"
        kind = p["decision"]
        res = "no_reference" if not true else (("correct" if p["task_flow"] == true else "wrong") if kind == "assigned" else kind)
        rows.append({"unit": u, **meta(u), "identity": ids[u], "call_flow": p["call_flow"], "method": p["method"], "decision": kind, "task_flow": p["task_flow"],
                     "true_task_flow": true, "reference": strength, "result": res, "margin": p["margin"], "n_candidates": p["n_candidates"]})
    put(out / "calls.csv", rows)
    strong = [r for r in rows if r["reference"] == "strong"]
    by_method = C.defaultdict(list)
    for r in strong: by_method[r["method"]].append(r)
    # abstention at a frozen rule
    taus, abst = {}, []
    frozen = None if tau_mode == "cv" else json.loads(pathlib.Path(tau_mode).read_text())
    for m in BASE:
        g = by_method.get(m, [])
        if frozen is None:
            t = {b: tau_from([r for r in g if r["block"] != b and r["margin"] != ""]) for b in sorted({r["block"] for r in g})}
            taus[m] = {"per_block": t, "all": tau_from([r for r in g if r["margin"] != ""])}
        for r in g:
            tau = frozen[m] if frozen is not None else taus[m]["per_block"][r["block"]]
            tau = float(tau)
            res = r["result"]
            if res in ("correct", "wrong") and not (float(r["margin"]) > tau or (math.isinf(float(r["margin"])) and float(r["margin"]) > 0 and tau < math.inf)): res = "abstain"
            abst.append(dict(r, method=m + "+abstain", result=res, decision="abstain" if res == "abstain" else r["decision"]))
    if frozen is None: (out / "tau_10A.json").write_text(json.dumps({m: repr(v["all"]) for m, v in taus.items()}, indent=1)); (out / "tau_cv.json").write_text(json.dumps({m: {k: repr(x) for k, x in v["per_block"].items()} for m, v in taus.items()}, indent=1))
    for r in abst: by_method[r["method"]].append(r)
    # scopes
    def scopes(rs):
        groups = sorted({r["group"] for r in rs})
        for grp in groups:
            base = lambda r, g=grp: r["group"] == g
            conds = [("all", base)] + [(f"{p}_{c}", lambda r, b=base, p=p, c=c: b(r) and r["profile"] == p and r["conv"] == c) for p in ("P1", "P2") for c in ("shared", "separate")]
            for cname, cf in conds:
                yield grp, cname, "pooled", cf
                for a in ("V06", "V07", "V08"): yield grp, cname, a, lambda r, f=cf, a=a: f(r) and r["app"] == a
                for n in ("2", "4"): yield grp, cname, f"n={n}", lambda r, f=cf, n=n: f(r) and r["n"] == n
                for i in ("identical_name_and_arguments", "identical_arguments_mixed_names", "different_arguments"):
                    yield grp, cname, i, lambda r, f=cf, i=i: f(r) and r["identity"] == i
    keys_all = [r for r in strong if r["method"] == "R"]
    metrics, deltas, matrix = [], [], []
    idx = {(r["unit"], r["call_flow"], r["method"]): r["result"] for m in by_method for r in by_method[m]}
    for grp, cond, sub, f in scopes(keys_all):
        g = [r for r in keys_all if f(r)]
        if not g: continue
        N = len(g); units_ = C.defaultdict(list)
        for r in g: units_[r["unit"]].append(r["call_flow"])
        for m in by_method:
            res = {u: [idx.get((u, c, m), "missing_input") for c in cs] for u, cs in units_.items()}
            n = C.Counter(x for v in res.values() for x in v); c, w = n["correct"], n["wrong"]
            assert sum(n[k] for k in KINDS) == N, (m, n)
            metrics.append({"group": grp, "condition": cond, "subset": sub, "method": m, "N": N, **{k: n[k] for k in KINDS},
                            "C_over_N": round(c / N, 4), "W_over_N": round(w / N, 4), "coverage": round((c + w) / N, 4),
                            "risk": round(w / (c + w), 4) if c + w else "NA", "precision": round(c / (c + w), 4) if c + w else "NA",
                            "batches": len(res), "batches_all_correct": sum(all(x == "correct" for x in v) for v in res.values()),
                            "batches_with_wrong": sum("wrong" in v for v in res.values()), "batches_without_decision": sum(not ({"correct", "wrong"} & set(v)) for v in res.values())})
        if sub not in ("pooled", "V06", "V07", "V08", "identical_name_and_arguments", "identical_arguments_mixed_names"): continue
        cells = C.defaultdict(list)
        for u in sorted(units_): x = meta(u); cells[x["app"], x["conv"], x["n"], x["profile"]].append(u)
        for a, b in PAIRS:
            if a not in by_method or b not in by_method: continue
            val = {u: (sum(idx.get((u, c, a)) == "correct" for c in cs) - sum(idx.get((u, c, b)) == "correct" for c in cs), len(cs)) for u, cs in units_.items()}
            rnd = random.Random(10091)
            boot = sorted(100 * sum(val[u][0] for u in s) / sum(val[u][1] for u in s) for s in ([rnd.choice(v) for v in cells.values() for _ in v] for _ in range(10000)))
            pr = [(idx.get((r["unit"], r["call_flow"], a)), idx.get((r["unit"], r["call_flow"], b))) for r in g]
            deltas.append({"group": grp, "condition": cond, "subset": sub, "a": a, "b": b, "N": N, "correct_a": sum(x == "correct" for x, _ in pr), "correct_b": sum(y == "correct" for _, y in pr),
                           "delta_points": round(100 * (sum(x == "correct" for x, _ in pr) - sum(y == "correct" for _, y in pr)) / N, 2), "boot_2.5": round(boot[249], 2), "boot_97.5": round(boot[9749], 2),
                           "recovered": sum(x == "correct" and y != "correct" for x, y in pr), "lost": sum(x != "correct" and y == "correct" for x, y in pr),
                           "errors_a": sum(x == "wrong" for x, _ in pr), "errors_b": sum(y == "wrong" for _, y in pr),
                           "new_errors_a": sum(x == "wrong" and y != "wrong" for x, y in pr), "avoided_errors_a": sum(x != "wrong" and y == "wrong" for x, y in pr)})
            if cond in ("all", "P1_shared") and sub == "pooled":
                for (x, y), k in sorted(C.Counter(pr).items()): matrix.append({"group": grp, "condition": cond, "a": a, "b": b, "result_a": x, "result_b": y, "calls": k})
    put(out / "metrics.csv", metrics); put(out / "paired_deltas.csv", deltas); put(out / "paired_matrix.csv", matrix)
    # what the baselines do where R does not decide
    forced = []
    for grp in sorted({r["group"] for r in keys_all}):
        for cond in ("all", "P1_shared"):
            und = [r for r in keys_all if r["group"] == grp and idx[r["unit"], r["call_flow"], "R"] not in ("correct", "wrong")
                   and (cond == "all" or (r["profile"] == "P1" and r["conv"] == "shared"))]
            for m in by_method:
                if m in OURS: continue
                n = C.Counter(idx.get((r["unit"], r["call_flow"], m)) for r in und)
                forced.append({"group": grp, "condition": cond, "method": m, "calls_R_undecided": len(und), "correct": n["correct"], "wrong": n["wrong"], "other": len(und) - n["correct"] - n["wrong"]})
    put(out / "where_R_abstains.csv", forced)
    # risk-coverage curves (every margin value is one operating point; ties together)
    curve = []
    for grp in sorted({r["group"] for r in keys_all}):
        for cond in ("all", "P1_shared"):
            for m in BASE:
                g = [r for r in by_method.get(m, []) if r["group"] == grp and (cond == "all" or (r["profile"] == "P1" and r["conv"] == "shared"))]
                dec = [(float(r["margin"]), r["result"]) for r in g if r["result"] in ("correct", "wrong")]
                c = w = 0
                for t in sorted({x for x, _ in dec}, reverse=True):
                    c += sum(x == t and y == "correct" for x, y in dec); w += sum(x == t and y == "wrong" for x, y in dec)
                    curve.append({"group": grp, "condition": cond, "method": m, "threshold_ge": repr(t), "N": len(g), "correct": c, "wrong": w, "coverage": round((c + w) / len(g), 4), "risk": round(w / (c + w), 4)})
    put(out / "risk_coverage.csv", curve)
    print("calls", len(rows), "strong", len(keys_all), "metrics", len(metrics), "deltas", len(deltas))

if __name__ == "__main__":
    main(*sys.argv[1:6])
