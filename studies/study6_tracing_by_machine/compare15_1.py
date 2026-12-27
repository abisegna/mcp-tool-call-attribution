"""Phase 15.1 comparison of the two poolings (post hoc). compare15_1.py  - reads the scored call tables of Phase 15 (pooled by application)
and of Phase 15.1 (pooled by application and machine; scored by the unchanged phase15/score15.py into results/base). Needs numpy."""
import collections as C, csv, json, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent; R = H / "results"; rd = lambda p: list(csv.DictReader(open(p)))
TR = ("tw_role_res", "tw_role_res+threshold", "ct_role_res", "ct_role_res+threshold"); SEED, NB = 14091, 10000
CAUSES = ("no_assignment", "threshold_abstention", "conflict", "missing", "failure")
def put(p, rows, keys=None):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or list(dict.fromkeys(k for r in rows for k in r)) or ["empty"]); w.writeheader(); w.writerows(rows)
def main():
    part = json.loads((H / "partition.json").read_text()); bmap = json.loads((X / "phase15/events_private/map.json").read_text()); pool_of = {bmap[b]: p for b, p in part.items()}
    man = {r["unit"]: r for r in rd(X / "phase14/manifest14.csv")}
    old = {(r["unit"], r["call_flow"]): r for r in rd(X / "phase15/results/calls.csv")}; new = {(r["unit"], r["call_flow"]): r for r in rd(R / "base/calls.csv")}
    assert set(old) == set(new) and len(old) == 476
    def preds(path):
        d = {}
        for r in rd(path): k = (bmap[r["batch"]], r["call_flow"], r["method"]); assert k not in d; d[k] = r
        return d
    po, pn = preds(X / "phase15/pred15/predictions.csv"), preds(H / "pred15_1/predictions.csv"); assert set(po) == set(pn) and len(po) == 1904
    simp = lambda o: o if o in ("correct", "wrong") else "no_decision"; calls = []
    for key in sorted(old):
        o, n = old[key], new[key]; assert o["reference"] == n["reference"] and o["true_task_flow"] == n["true_task_flow"] and o["strict"] == n["strict"]
        row = {"unit": key[0], "call_flow": key[1], "app": o["app"], "pool": pool_of[key[0]], "tasks": o["tasks"], "steps_requested": o["steps_requested"], "reference": o["reference"], "strict": o["strict"], "rank_strict_forced": o["rank_strict_forced"], "rank_strict_threshold": o["rank_strict_threshold"]}
        for k in TR:
            a, b = po[key + (k,)], pn[key + (k,)]
            xo = a["decision"] == "assigned" and bmap[a["task_batch"]] != key[0]; xn = b["decision"] == "assigned" and bmap[b["task_batch"]] != key[0]
            mo = a["decision"] == "assigned" and pool_of[bmap[a["task_batch"]]] != pool_of[key[0]]; mn = b["decision"] == "assigned" and pool_of[bmap[b["task_batch"]]] != pool_of[key[0]]
            same = a["decision"] == "assigned" and b["decision"] == "assigned" and (a["task_batch"], a["task_flow"]) == (b["task_batch"], b["task_flow"])
            row.update({f"{k}|old": o[k], f"{k}|new": n[k], f"{k}|old_cross_batch": xo, f"{k}|old_cross_machine": mo, f"{k}|new_cross_batch": xn, f"{k}|new_cross_machine": mn, f"{k}|same_recipient": same if a["decision"] == b["decision"] == "assigned" else "",
                        f"{k}|old_margin": a["margin"], f"{k}|new_margin": b["margin"], f"{k}|old_list_at_limit": a["note"] == "list_at_limit", f"{k}|new_list_at_limit": b["note"] == "list_at_limit"})
        calls.append(row)
    put(R / "calls.csv", calls)
    S = [r for r in calls if r["reference"] == "strong"]; NS = [r for r in calls if r["reference"] != "strong"]; N = len(S); assert N == 469
    import numpy as np
    units = sorted(man); uix = {u: i for i, u in enumerate(units)}; cells = C.defaultdict(list)
    for u in units: cells[(man[u]["app"], man[u]["tasks"], man[u]["steps"])].append(u)
    rnd = random.Random(SEED); W = np.zeros((NB, len(units)), dtype=np.int32)
    for b_ in range(NB):
        for c in cells.values():
            for _ in c: W[b_, uix[rnd.choice(c)]] += 1
    def vec(rows, pr):
        v = np.zeros(len(units))
        for r in rows:
            if pr(r): v[uix[r["unit"]]] += 1
        return v
    def ci(num_u, den_u):
        num, den = W @ num_u, W @ den_u; ok = den > 0; v = np.sort(100 * num[ok] / den[ok]); return (round(float(v[int(.025 * len(v))]), 1), round(float(v[int(.975 * len(v)) - 1]), 1), int((~ok).sum()))
    HIT = {"correct": ("correct",), "wrong": ("wrong",), "coverage": ("correct", "wrong")}
    meth, inter = [], []
    scopes = [("all", lambda r: True)] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")] + [(f"pool={p}", lambda r, p=p: r["pool"] == p) for p in sorted(set(part.values()))]
    for name, f in scopes:
        sub = [r for r in S if f(r)]; n_ = len(sub)
        for k in TR:
            for ver in ("old", "new"):
                c = C.Counter(r[f"{k}|{ver}"] for r in sub); a = c["correct"] + c["wrong"]; assert sum(c.values()) == n_ and set(c) <= {"correct", "wrong"} | set(CAUSES)
                meth.append({"scope": name, "method": k, "pooling": "application (Phase 15)" if ver == "old" else "application x machine (Phase 15.1)", "N": n_, "correct": c["correct"], "wrong": c["wrong"], **{x: c[x] for x in CAUSES},
                             "no_decision_total": n_ - a, "correct_pct": round(100 * c["correct"] / n_, 1), "wrong_pct": round(100 * c["wrong"] / n_, 1), "coverage_pct": round(100 * a / n_, 1), "risk_pct": round(100 * c["wrong"] / a, 1) if a else "NA", "risk_denominator": a,
                             "cross_batch_links": sum(r[f"{k}|{ver}_cross_batch"] for r in sub), "cross_machine_links": sum(r[f"{k}|{ver}_cross_machine"] for r in sub),
                             "decisions_with_list_at_limit": sum(r[f"{k}|{ver}"] in ("correct", "wrong") and r[f"{k}|{ver}_list_at_limit"] for r in sub), "decisions_with_infinite_margin": sum(r[f"{k}|{ver}"] in ("correct", "wrong") and r[f"{k}|{ver}_margin"] == "inf" for r in sub)})
            if name == "all" or name.startswith("app="):
                one = vec(sub, lambda r: True)
                for w in HIT:
                    est = 100 * (sum(r[f"{k}|new"] in HIT[w] for r in sub) - sum(r[f"{k}|old"] in HIT[w] for r in sub)) / n_
                    lo, hi, und = ci(vec(sub, lambda r: r[f"{k}|new"] in HIT[w]) - vec(sub, lambda r: r[f"{k}|old"] in HIT[w]), one)
                    inter.append({"scope": name, "method": k, "quantity": f"{w}/N, Phase 15.1 minus Phase 15 (points)", "N": n_, "estimate": round(est, 1), "lo": lo, "hi": hi, "undefined_replicates": und, "seed": SEED, "resamples": NB})
    put(R / "methods_by_pooling.csv", meth); put(R / "intervals.csv", inter)
    fate, mat = [], []
    for k in TR:
        x = [r for r in S if r[f"{k}|old_cross_machine"]]; c = C.Counter(r[f"{k}|new"] for r in x)
        fate.append({"method": k, "old_cross_machine_links_scored": len(x), "now_correct": c["correct"], "now_wrong_other_request": c["wrong"], "now_no_decision": len(x) - c["correct"] - c["wrong"], **{f"now_{z}": c[z] for z in CAUSES},
                     "old_cross_machine_links_on_unscored_calls": sum(r[f"{k}|old_cross_machine"] for r in NS)})
        for sc, sub in (("all_469", S), ("outside_old_cross_machine_links", [r for r in S if not r[f"{k}|old_cross_machine"]])):
            t = C.Counter((simp(r[f"{k}|old"]), simp(r[f"{k}|new"])) for r in sub)
            ww = [r for r in sub if r[f"{k}|old"] == "wrong" and r[f"{k}|new"] == "wrong"]
            row = {"method": k, "subset": sc, "calls": len(sub), **{f"{a}->{b}": t[a, b] for a in ("correct", "wrong", "no_decision") for b in ("correct", "wrong", "no_decision")},
                   "wrong->wrong_same_recipient": sum(r[f"{k}|same_recipient"] is True for r in ww), "wrong->wrong_other_recipient": sum(r[f"{k}|same_recipient"] is False for r in ww),
                   "new_errors": t["correct", "wrong"] + t["no_decision", "wrong"], "errors_removed": t["wrong", "correct"] + t["wrong", "no_decision"], "correct_lost": t["correct", "wrong"] + t["correct", "no_decision"],
                   "correct_gained": t["wrong", "correct"] + t["no_decision", "correct"]}
            row["net_correct"] = row["correct_gained"] - row["correct_lost"]; row["net_wrong"] = row["new_errors"] - row["errors_removed"]; mat.append(row)
    put(R / "old_cross_machine_links_fate.csv", fate); put(R / "transition_matrix.csv", mat)
    amb = [r for r in S if r["strict"] == "ambiguous"]; A = []
    for k in TR:
        for ver in ("old", "new"):
            A.append({"method": k, "pooling": ver, "ambiguous_calls": len(amb), "correct": sum(r[f"{k}|{ver}"] == "correct" for r in amb), "wrong": sum(r[f"{k}|{ver}"] == "wrong" for r in amb), "no_decision": sum(r[f"{k}|{ver}"] not in ("correct", "wrong") for r in amb),
                      "correct_where_forced_ranking_wrong": sum(r[f"{k}|{ver}"] == "correct" and r["rank_strict_forced"] == "wrong" for r in amb), "wrong_where_forced_ranking_correct": sum(r[f"{k}|{ver}"] == "wrong" and r["rank_strict_forced"] == "correct" for r in amb),
                      **{f"strict_{sc}_{o}": sum(r["strict"] == sc and simp(r[f"{k}|{ver}"]) == o for r in S) for sc in ("correct", "inapplicable", "missing") for o in ("correct", "wrong", "no_decision")}})
    for k, lab in (("rank_strict_forced", "forced ranking on strict histories"), ("rank_strict_threshold", "ranking with Study 2 threshold on strict histories")):
        A.append({"method": lab, "pooling": "n/a", "ambiguous_calls": len(amb), "correct": sum(r[k] == "correct" for r in amb), "wrong": sum(r[k] == "wrong" for r in amb), "no_decision": sum(r[k] not in ("correct", "wrong") for r in amb)})
    put(R / "ambiguous_59_and_strict.csv", A)
    ro = {(r["scope"], r["method"]): r for r in rd(X / "phase15/results/request_totals.csv")}; rn = {(r["scope"], r["method"]): r for r in rd(R / "base/request_totals.csv")}; rq = []
    for sc in ("all", "reference_complete", "reference_incomplete"):
        for k in ("strict",) + TR:
            for lab, t in (("application (Phase 15)", ro[sc, k]), ("application x machine (Phase 15.1)", rn[sc, k])):
                if k == "strict" and lab.endswith("15.1)"): assert ro[sc, k] == rn[sc, k]; continue
                rq.append({"scope": sc, "method": k, "pooling": "n/a" if k == "strict" else lab, **{c: t[c] for c in ("requests", "with_a_correct_link", "receiving_another_request_call", "with_own_call_sent_elsewhere", "correct_link_and_no_observed_wrong", "all_scored_calls_correct")}})
    put(R / "requests_by_pooling.csv", rq)
    log = {(l["pool"], l["variant"]): l for l in json.loads((H / "pred15_1/run_log.json").read_text())}; ps = json.loads((H / "pool_structure.json").read_text()); pools = []
    for p, s in ps.items():
        row = {"pool": p, **s}
        for v in ("tw_role_res", "ct_role_res"):
            row.update({f"{v}_seconds": log[p, v]["seconds"], f"{v}_error": log[p, v]["error"], f"{v}_decisions_all_calls": sum(r["pool"] == p and r[f"{v}|new"] in ("correct", "wrong", "decided") for r in calls)})
        pools.append(row)
    put(R / "pools.csv", pools)
    nat = [(k, r["unit"], r["call_flow"]) for k in ("tw_role_res", "ct_role_res") for r in S if r[f"{k}|old_cross_batch"]]
    want = {"tw_role_res": (34, 77, 358, 20), "tw_role_res+threshold": (0, 0, 469, 0), "ct_role_res": (65, 112, 292, 18), "ct_role_res+threshold": (19, 20, 430, 5)}
    got = {k: (sum(r[f"{k}|old"] == "correct" for r in S), sum(r[f"{k}|old"] == "wrong" for r in S), sum(r[f"{k}|old"] not in ("correct", "wrong") for r in S), sum(r[f"{k}|old_cross_batch"] for r in S)) for k in TR}
    ctl = {"phase15_controls_reproduced": got == want, "phase15_controls": got, "native_cross_batch_links": len(nat), "distinct_calls_in_native_cross_batch_links": len({x[1:] for x in nat}),
           "old_cross_batch_links_all_cross_machine": all(r[f"{k}|old_cross_batch"] == r[f"{k}|old_cross_machine"] for r in calls for k in TR),
           "old_cross_batch_links_on_unscored_calls": {k: sum(r[f"{k}|old_cross_batch"] for r in NS) for k in TR},
           "new_cross_machine_links": {k: sum(r[f"{k}|new_cross_machine"] for r in calls) for k in TR}, "new_cross_batch_links_same_machine": {k: sum(r[f"{k}|new_cross_batch"] for r in calls) for k in TR},
           "decisions_on_the_7_unscored_calls": {k: {"old": sum(r[f"{k}|old"] == "decided" for r in NS), "new": sum(r[f"{k}|new"] == "decided" for r in NS)} for k in TR},
           "strict": dict(C.Counter(r["strict"] for r in S)), "technical_failures_new": sum(r[f"{k}|new"] == "failure" for r in S for k in TR)}
    (R / "controls.json").write_text(json.dumps(ctl, indent=1, sort_keys=True)); print(json.dumps(ctl))
    for r in meth:
        if r["scope"] == "all": print(r["method"], r["pooling"][:22], "C", r["correct"], "W", r["wrong"], "none", r["no_decision_total"], "cov", r["coverage_pct"], "risk", r["risk_pct"], "xb", r["cross_batch_links"], "lim", r["decisions_with_list_at_limit"])
    for r in fate: print(r)
    for r in mat: print({k: v for k, v in r.items()})
    for r in A: print({k: v for k, v in r.items() if not k.startswith("strict_")})
if __name__ == "__main__": main()
