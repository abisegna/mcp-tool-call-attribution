"""Phase 15 scoring (post hoc). score15.py PRED_DIR OUT_DIR  - opens the Phase 14 reference and the competing predictions only after the
hashes of the sealed tracing predictions are verified. Needs numpy (bootstrap, same scheme and seed as Phase 14)."""
import collections as C, csv, hashlib, json, math, pathlib, random, sys, datetime
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent; P14 = X / "phase14"
rd = lambda p: list(csv.DictReader(open(p)))
CATS = ("correct", "wrong", "no_assignment", "conflict", "ambiguous", "threshold_abstention", "inapplicable", "missing", "inconsistent", "failure")
TR = ("tw_role_res", "tw_role_res+threshold", "ct_role_res", "ct_role_res+threshold")
OWN = ("sequential", "strict", "echo", "rank_strict_threshold", "rank_strict_forced", "rank_sequential_threshold", "rank_sequential_forced", "rank_echo_threshold", "rank_echo_forced")
METHODS = OWN + TR; SEED, NB = 14091, 10000
P14M = {"sequential": "sequential_hist", "strict": "mpc_all", "echo": "mpc_echo"}; P14R = {"sequential": "rank_hist", "strict": "rank_mpc_all", "echo": "rank_mpc_echo"}
def put(p, rows, keys=None):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or list(dict.fromkeys(k for r in rows for k in r)) or ["empty"]); w.writeheader(); w.writerows(rows)
def main(pred, out):
    pred, out = pathlib.Path(pred), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for line in (pred / "HASHES_predictions.sha256").read_text().splitlines():
        h, n = line.split(); assert hashlib.sha256((pred / n).read_bytes()).hexdigest() == h, n
    (out / "scoring_opened_labels_at.txt").write_text(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    bmap = json.loads((H / "events_private/map.json").read_text()); TAU = float(json.loads((X / "phase12/calibration/threshold.json").read_text())["threshold"])
    man = {r["unit"]: r for r in rd(P14 / "manifest14.csv")}; base = {(r["unit"], r["call_flow"]): r for r in rd(P14 / "results/calls.csv")}
    T15 = C.defaultdict(dict)
    for r in rd(pred / "predictions.csv"):
        k = (bmap[r["batch"]], r["call_flow"]); assert r["method"] not in T15[k]; T15[k][r["method"]] = r
    assert set(T15) == set(base) and all(set(v) == set(TR) for v in T15.values()), "join is not one-to-one"
    m14 = json.loads((P14 / "pred14/private_map.json").read_text()); P14P = C.defaultdict(dict)
    for r in rd(P14 / "pred14/predictions.csv"): P14P[m14[r["batch"]], r["call_flow"]][r["method"]] = r
    task_unit = {}
    for t in rd(P14 / "results/tasks.csv"): task_unit[t["task_flow"]] = t
    calls = []
    for key in sorted(base):
        b = base[key]; m = man[key[0]]; true = b["true_task_flow"]; strong = b["reference"] == "strong"
        row = {"unit": key[0], "call_flow": key[1], "app": m["app"], "tasks": m["tasks"], "steps_requested": m["steps"], "reference": b["reference"], "true_task_flow": true}
        for k in OWN:                                   # outcome from Phase 14 table; predicted request from the sealed Phase 14 predictions
            hist = k.split("_")[1] if k.startswith("rank_") else k; p = P14P[key][P14R[hist] if k.startswith("rank_") else P14M[hist]]
            dec = p["decision"] == "assigned" and (not k.endswith("threshold") or float(p["margin"]) >= TAU)
            row[k + "_pred"] = p["task_flow"] if dec else ""; row[k] = b[k] if strong else ("decided" if dec else "undecided")
            if strong: assert (row[k] in ("correct", "wrong")) == dec and (not dec or (row[k] == "correct") == (p["task_flow"] == true)), (key, k)
        for k in TR:
            p = T15[key][k]; d = p["decision"]
            o = ("correct" if p["task_flow"] == true else "wrong") if d == "assigned" else "threshold_abstention" if d == "abstain" else "failure" if d == "not_applicable" else "conflict" if d == "conflict" else "missing" if p["note"] == "no_result_span" else "no_assignment"
            row[k + "_pred"] = p["task_flow"] if d == "assigned" else ""; row[k] = o if strong else ("decided" if d == "assigned" else "undecided")
            row[k + "_margin"] = p["margin"]; row[k + "_cross_batch"] = d == "assigned" and bmap[p["task_batch"]] != key[0]; row[k + "_list_at_limit"] = p["note"] == "list_at_limit" if d in ("assigned", "abstain") else ""
            if not k.endswith("threshold"): row[k + "_native_margin"] = T15[key][k]["margin"]; row[k + "_n_candidates"] = T15[key][k]["n_candidates"]
        if strong:
            for k in METHODS: assert row[k] in CATS, (k, row[k])
        calls.append(row)
    put(out / "calls.csv", calls)
    S = [r for r in calls if r["reference"] == "strong"]; NS = [r for r in calls if r["reference"] != "strong"]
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
        num, den = W @ num_u, W @ den_u; ok = den > 0; v = np.sort(100 * num[ok] / den[ok]); und = int((~ok).sum())
        return (round(float(v[int(.025 * len(v))]), 1), round(float(v[int(.975 * len(v)) - 1]), 1), und) if len(v) else ("NA", "NA", und)
    HIT = {"correct": ("correct",), "coverage": ("correct", "wrong"), "wrong": ("wrong",)}
    scopes = [("all", lambda r: True)] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")] + [(f"tasks={n}", lambda r, n=n: r["tasks"] == n) for n in ("2", "4")] + [(f"steps={s}", lambda r, s=s: r["steps_requested"] == s) for s in ("2", "3")]
    meth, paired = [], []
    for name, f in scopes:
        sub = [r for r in S if f(r)]; N = len(sub); one = vec(sub, lambda r: True)
        for k in METHODS:
            n = C.Counter(r[k] for r in sub); assert sum(n.values()) == N; a = n["correct"] + n["wrong"]
            row = {"scope": name, "method": k, "N": N, **{c: n[c] for c in CATS}, "correct_pct": round(100 * n["correct"] / N, 1), "wrong_pct": round(100 * n["wrong"] / N, 1), "coverage_pct": round(100 * a / N, 1),
                   "risk_pct": round(100 * n["wrong"] / a, 1) if a else "NA", "risk_denominator": a}
            for w in HIT:
                lo, hi, und = ci(vec(sub, lambda r, k=k, w=w: r[k] in HIT[w]), one); row.update({f"{w}_lo": lo, f"{w}_hi": hi})
            num, den = W @ vec(sub, lambda r: r[k] == "wrong"), W @ vec(sub, lambda r: r[k] in ("correct", "wrong")); okk = den > 0; v = np.sort(100 * num[okk] / den[okk])
            row.update({"risk_lo": round(float(v[int(.025 * len(v))]), 1) if len(v) else "NA", "risk_hi": round(float(v[int(.975 * len(v)) - 1]), 1) if len(v) else "NA", "risk_undefined_replicates": int((~okk).sum()),
                        "batches_deciding": len({r["unit"] for r in sub if r[k] in ("correct", "wrong")}), "batches_with_wrong": len({r["unit"] for r in sub if r[k] == "wrong"})})
            if k in TR: row.update({"cross_batch_links": sum(r[k + "_cross_batch"] for r in sub), "decisions_with_infinite_margin": sum(r[k] in ("correct", "wrong") and r[k + "_margin"] == "inf" for r in sub),
                                    "decisions_with_list_at_limit": sum(r[k] in ("correct", "wrong") and r[k + "_list_at_limit"] is True for r in sub)})
            meth.append(row)
        for a, b in [("strict", k) for k in TR + ("sequential", "rank_strict_threshold", "rank_strict_forced")] + [("echo", k) for k in TR]:
            for w in HIT:
                est = 100 * (sum(r[a] in HIT[w] for r in sub) - sum(r[b] in HIT[w] for r in sub)) / N; lo, hi, und = ci(vec(sub, lambda r: r[a] in HIT[w]) - vec(sub, lambda r: r[b] in HIT[w]), one)
                paired.append({"scope": name, "a": a, "b": b, "quantity": f"{w} (points of N)", "N": N, "estimate": round(est, 1), "lo": lo, "hi": hi, "undefined_replicates": und, "seed": SEED, "resamples": NB})
    put(out / "methods.csv", meth); put(out / "paired.csv", paired)
    # paired matrix per call against strict (and the other consensus sets, for reference)
    mat = []
    for ref in ("strict", "sequential", "echo"):
        for sc in ("correct", "ambiguous", "inapplicable", "missing"):
            sub = [r for r in S if r[ref] == sc]
            for k in TR + ("rank_strict_forced", "rank_strict_threshold"):
                n = C.Counter("agrees_correct" if r[k] == "correct" else "wrong" if r[k] == "wrong" else "no_decision" for r in sub)
                mat.append({"consensus": ref, "consensus_outcome": sc, "calls": len(sub), "method": k, "correct": n["agrees_correct"], "wrong": n["wrong"], "no_decision": n["no_decision"], **{f"nodecision_{c}": sum(r[k] == c for r in sub) for c in CATS[2:]}})
    put(out / "paired_matrix.csv", mat)
    amb = [r for r in S if r["strict"] == "ambiguous"]; A = []
    for k in TR:
        A.append({"method": k, "ambiguous_calls": len(amb), "correct": sum(r[k] == "correct" for r in amb), "wrong": sum(r[k] == "wrong" for r in amb), "no_decision": sum(r[k] not in ("correct", "wrong") for r in amb),
                  "forced_ranking_correct": sum(r["rank_strict_forced"] == "correct" for r in amb), "forced_ranking_wrong": sum(r["rank_strict_forced"] == "wrong" for r in amb),
                  "threshold_ranking_correct": sum(r["rank_strict_threshold"] == "correct" for r in amb), "threshold_ranking_wrong": sum(r["rank_strict_threshold"] == "wrong" for r in amb),
                  "correct_where_forced_ranking_wrong": sum(r[k] == "correct" and r["rank_strict_forced"] == "wrong" for r in amb), "wrong_where_forced_ranking_correct": sum(r[k] == "wrong" and r["rank_strict_forced"] == "correct" for r in amb),
                  "correct_where_threshold_ranking_undecided": sum(r[k] == "correct" and r["rank_strict_threshold"] != "correct" for r in amb), "both_wrong_with_forced": sum(r[k] == "wrong" and r["rank_strict_forced"] == "wrong" for r in amb),
                  "strict_correct_links_not_reproduced": sum(r["strict"] == "correct" and r[k] != "correct" for r in S), "strict_correct_links_contradicted": sum(r["strict"] == "correct" and r[k] == "wrong" for r in S)})
    put(out / "ambiguous_59.csv", A)
    rec = [r for r in S if r["sequential"] == "inapplicable" and r["strict"] == "correct"]
    put(out / "recovered_by_strict.csv", [{"method": k, "calls": len(rec), "correct": sum(r[k] == "correct" for r in rec), "wrong": sum(r[k] == "wrong" for r in rec), "no_decision": sum(r[k] not in ("correct", "wrong") for r in rec)} for k in TR + ("rank_strict_forced", "rank_strict_threshold")])
    # request level
    tasks = rd(P14 / "results/tasks.csv"); req = []
    for t in tasks:
        tf = t["task_flow"]; mine = [r for r in S if r["true_task_flow"] == tf]; row = {"unit": t["unit"], "app": t["app"], "tasks": t["tasks"], "steps_requested": t["steps_requested"], "task_flow": tf, "tool_sends": t["tool_sends"],
            "scored_calls": len(mine), "reference_complete": t["reference_complete"]}
        for k in METHODS:
            row[f"{k}_any_correct"] = any(r[k] == "correct" for r in mine); row[f"{k}_own_call_sent_elsewhere"] = any(r[k] == "wrong" for r in mine)
            row[f"{k}_receives_other_call"] = any(r[k] == "wrong" and r[k + "_pred"] == tf for r in S); row[f"{k}_n_correct"] = sum(r[k] == "correct" for r in mine)
        req.append(row)
    put(out / "requests.csv", req)
    rq = []
    for name, f in [("all", lambda t: True), ("reference_complete", lambda t: t["reference_complete"] == "True"), ("reference_incomplete", lambda t: t["reference_complete"] != "True")] + [(f"app={a}", lambda t, a=a: t["app"] == a) for a in ("V06", "V07", "V08")]:
        sub = [t for t in req if f(t)]
        for k in METHODS:
            rq.append({"scope": name, "method": k, "requests": len(sub), "with_a_correct_link": sum(t[f"{k}_any_correct"] for t in sub), "receiving_another_request_call": sum(t[f"{k}_receives_other_call"] for t in sub),
                       "with_own_call_sent_elsewhere": sum(t[f"{k}_own_call_sent_elsewhere"] for t in sub), "correct_link_and_no_observed_wrong": sum(t[f"{k}_any_correct"] and not t[f"{k}_receives_other_call"] and not t[f"{k}_own_call_sent_elsewhere"] for t in sub),
                       "all_scored_calls_correct": sum(t["scored_calls"] > 0 and t[f"{k}_n_correct"] == t["scored_calls"] for t in sub)})
    put(out / "request_totals.csv", rq)
    ev = json.loads((H / "events/events.json").read_text()); ning = sum(e["kind"] == "ingress" for b in ev for e in b["events"]); nm = sum(e["kind"] == "mcp" for b in ev for e in b["events"]); nres = sum(e["kind"] == "mcp" and e["result"] is not None for b in ev for e in b["events"])
    lim = [{"quantity": "ingress spans (client requests)", "value": ning}, {"quantity": "MCP spans observed", "value": nm}, {"quantity": "MCP spans with a parseable result (usable by *_res variants)", "value": nres},
           {"quantity": "scored calls N", "value": len(S)}, {"quantity": "structural ceiling of decisions: one call per request", "value": ning}, {"quantity": "ceiling coverage = requests / N (%)", "value": round(100 * ning / len(S), 1)},
           {"quantity": "requests with at least one scored call (cardinality ceiling of correct links)", "value": sum(t["scored_calls"] > 0 for t in req)},
           {"quantity": "cardinality ceiling of correct/N (%)", "value": round(100 * sum(t["scored_calls"] > 0 for t in req) / len(S), 1)},
           {"quantity": "model exchanges classified model_first (request does not end with a tool message)", "value": sum(e["kind"] == "model" and not e["after_tool"] for b in ev for e in b["events"])},
           {"quantity": "model exchanges classified model_final (request ends with a tool message)", "value": sum(e["kind"] == "model" and e["after_tool"] for b in ev for e in b["events"])}]
    for k in TR: lim.append({"quantity": f"{k}: decisions among all 476 calls", "value": sum((r[k] in ("correct", "wrong", "decided")) for r in calls)})
    for k in ("strict",) + TR: lim.append({"quantity": f"{k}: decisions among the 7 calls without corroborated reference", "value": sum(r[k] == "decided" for r in NS)})
    put(out / "structural_limits.csv", lim)
    cv = []
    for k in ("tw_role_res", "ct_role_res"):
        a = [(float(r[k + "_native_margin"]), r[k] == "correct") for r in S if r[k] in ("correct", "wrong")]; tau = float(json.loads((X / "phase11/lib/tau_frozen.json").read_text())[k]); N = len(S)
        pts = [("native", a)] + [(repr(t), [x for x in a if x[0] >= t]) for t in sorted({m for m, _ in a if math.isfinite(m)})] + [("inf", [x for x in a if math.isinf(x[0]) and x[0] > 0])]
        for lab, z in pts: cv.append({"method": k, "keep_margin_at_least": lab, "N": N, "assigned": len(z), "correct": sum(o for _, o in z), "wrong": len(z) - sum(o for _, o in z), "coverage_pct": round(100 * len(z) / N, 2), "risk_pct": round(100 * (len(z) - sum(o for _, o in z)) / len(z), 2) if z else "NA", "point": "native" if lab == "native" else ""})
        z = [x for x in a if x[0] > tau]; cv.append({"method": k, "keep_margin_at_least": f">{tau!r}", "N": N, "assigned": len(z), "correct": sum(o for _, o in z), "wrong": len(z) - sum(o for _, o in z), "coverage_pct": round(100 * len(z) / N, 2), "risk_pct": round(100 * (len(z) - sum(o for _, o in z)) / len(z), 2) if z else "NA", "point": "study1_threshold"})
    put(out / "coverage_risk_curve.csv", cv)
    put(out / "batches.csv", [{"unit": u, "app": man[u]["app"], "tasks": man[u]["tasks"], "steps_requested": man[u]["steps"], "scored_calls": sum(r["unit"] == u for r in S), **{f"{k}_{c}": sum(r["unit"] == u and r[k] == c for r in S) for k in ("strict",) + TR for c in ("correct", "wrong")}} for u in units])
    chk = {k: {c: sum(r[k] == c for r in S) for c in ("correct", "wrong", "ambiguous", "threshold_abstention", "inapplicable", "missing")} for k in ("sequential", "strict", "rank_strict_threshold", "rank_strict_forced", "echo")}
    want = {"sequential": (252, 0, 34, 159, 24), "strict": (374, 0, 59, 12, 24), "rank_strict_threshold": (378, 1, 54, 12, 24), "rank_strict_forced": (411, 22, 0, 12, 24), "echo": (386, 0, 59, 0, 24)}
    okc = all((v["correct"], v["wrong"], v["ambiguous"] + v["threshold_abstention"], v["inapplicable"], v["missing"]) == want[k] for k, v in chk.items())
    gain = next(p for p in paired if p["scope"] == "all" and (p["a"], p["b"]) == ("strict", "sequential") and p["quantity"].startswith("correct"))
    (out / "controls.json").write_text(json.dumps({"table4_controls_reproduced": okc, "controls": chk, "strict_minus_sequential_correct": [gain["estimate"], gain["lo"], gain["hi"]], "expected": [26.0, 16.4, 35.2], "calls": len(calls), "N": len(S)}, indent=1, sort_keys=True))
    print("controls ok", okc, "gain", gain["estimate"], gain["lo"], gain["hi"])
    for r in meth:
        if r["scope"] == "all" and r["method"] in TR + ("strict",): print(r["method"], r["N"], {c: r[c] for c in CATS if r[c]}, "cov", r["coverage_pct"], "risk", r["risk_pct"], "xbatch", r.get("cross_batch_links", ""))
    for a in A: print(a)
if __name__ == "__main__": main(*sys.argv[1:3])
