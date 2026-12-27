"""12A. calibrate.py predict | select | apply   (see PLAN.md). 'predict' needs scipy; the others use the standard library."""
import collections as C, csv, hashlib, json, math, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]
S2U = X / "phase10/tenB/study/units"; S2REF = X / "phase10/posthoc/S2_reference_private.csv"
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def put(p, rows):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
def predict():
    sys.path.insert(0, str(X / "phase11/lib")); import rules as R
    rows, h = [], hashlib.sha256()
    for d in sorted(S2U.glob("T-*")):
        for n in ("raw_B.jsonl", "raw_C.jsonl"): h.update(sha(d / n).encode())
        app = d.name.split("-")[1]; calls, tasks, models = R.load(d, app)
        seq, info = R.sequential(calls, tasks, models); sc, _ = R.single_call(calls, tasks, models)
        rk = R.ranking_sequential(calls, tasks, info) if isinstance(info, tuple) and seq and seq[0][0] in ("assigned", "ambiguous") else None
        for i, c in enumerate(calls):
            rows.append({"unit": d.name, "app": app, "call_flow": c["flow"], "consensus": seq[i][0], "consensus_task": tasks[seq[i][1]]["flow"] if seq[i][0] == "assigned" else "",
                         "single_call": sc[i][0], "rank_task": tasks[rk[i][0]]["flow"] if rk else "", "margin": repr(rk[i][1]) if rk else ""})
    put(H / "study2_predictions.csv", rows)
    (H / "study2_predictions.sha256").write_text(json.dumps({"predictions_sha256": sha(H / "study2_predictions.csv"), "traces_sha256": h.hexdigest(), "rules_sha256": sha(X / "phase11/lib/rules.py"), "rows": len(rows)}, indent=1))
    print("sealed", len(rows))
def s2():
    lab = {(r["unit"], r["flow_id"]): r for r in csv.DictReader(open(S2REF))}; out = []
    for p in csv.DictReader(open(H / "study2_predictions.csv")):
        l = lab.get((p["unit"], p["call_flow"]))
        if not l or l["reference"] != "strong": continue
        a, cv, tk, pr = p["unit"].split("-")[1:5]
        out.append({"sample": "study2", "unit": p["unit"], "stratum": f"{a}|{cv}|{tk}|{pr}", "app": a, "call_flow": p["call_flow"], "consensus": "correct" if p["consensus"] == "assigned" and p["consensus_task"] == l["true_task_flow_id"] else ("wrong" if p["consensus"] == "assigned" else p["consensus"]),
                    "single_call": p["single_call"], "ranked": p["margin"] != "", "margin": float(p["margin"]) if p["margin"] else None, "rank_right": p["rank_task"] == l["true_task_flow_id"] if p["margin"] else None})
    return out
def s3():
    c = [r for r in csv.DictReader(open(X / "phase11/results/calls.csv")) if r["reference"] == "strong" and r["arm"] == "main"]
    cons = {(r["unit"], r["call_flow"]): r["outcome"] for r in c if r["method"] == "sequential"}; out = []
    rk = {(r["unit"], r["call_flow"]): r for r in c if r["method"] == "rank_sequential"}
    for k, o in cons.items():
        r = rk[k]; ok = r["outcome"] in ("correct", "wrong")
        out.append({"sample": "study3", "unit": k[0], "stratum": "|".join((r["app"], r["conversation"], r["tasks"], r["profile"])), "app": r["app"], "call_flow": k[1], "consensus": o,
                    "ranked": ok, "margin": float(r["margin"]) if ok else None, "rank_right": r["outcome"] == "correct" if ok else None})
    return out
def policy(rows, thr):
    """thr: 'forced' or float (may be inf). Returns per call outcome."""
    o = []
    for r in rows:
        if not r["ranked"]: o.append("no_history")
        elif thr == "forced" or r["margin"] >= thr: o.append("correct" if r["rank_right"] else "wrong")
        else: o.append("withheld")
    return o
def curve(rows):
    cand = ["forced"] + sorted({r["margin"] for r in rows if r["ranked"] and math.isfinite(r["margin"])}) + [math.inf]; out = []
    for t in cand:
        n = C.Counter(policy(rows, t)); a = n["correct"] + n["wrong"]
        out.append({"threshold": t if t == "forced" else repr(t), "N": len(rows), "assigned": a, "correct": n["correct"], "wrong": n["wrong"], "coverage_pct": round(100 * a / len(rows), 2), "risk_pct": round(100 * n["wrong"] / a, 3) if a else "NA"})
    return cand, out
def select():
    rows = s2(); par = {"N": len(rows), **C.Counter(r["consensus"] for r in rows)}
    viol = [r for r in rows if r["single_call"] == "inapplicable"]
    par["single_call_inapplicable"] = {"batches": len({r["unit"] for r in viol}), "N": len(viol), **C.Counter(r["consensus"] for r in viol)}
    par["forced"] = dict(C.Counter(policy(rows, "forced")))
    par["forced_agrees_with_consensus_links"] = all(r["rank_right"] for r in rows if r["consensus"] == "correct")
    par["inf_reproduces_consensus"] = all((p in ("correct", "wrong")) == (r["consensus"] in ("correct", "wrong")) for p, r in zip(policy(rows, math.inf), rows))
    par["ranking_without_history"] = sum(1 for r in rows if r["ranked"] and r["consensus"] not in ("correct", "wrong", "ambiguous"))
    cand, cv = curve(rows); put(H / "study2_curve.csv", cv)
    put(H / "study2_margins.csv", [{k: (repr(v) if k == "margin" and v is not None else v) for k, v in r.items()} for r in rows])
    ok = [(c["assigned"], math.inf if t == "forced" else t, t) for t, c in zip(cand, cv) if c["wrong"] == 0 and t != "forced"] + [(c["assigned"], -math.inf, t) for t, c in zip(cand, cv) if c["wrong"] == 0 and t == "forced"]
    if not ok: js = {"status": "calibration_failed"}
    else:
        a, _, t = max(ok, key=lambda z: (z[0], z[1])); n = C.Counter(policy(rows, t))
        wrong_m = [r["margin"] for r in rows if r["ranked"] and not r["rank_right"]]
        js = {"status": "selected", "threshold": "forced" if t == "forced" else ("Infinity" if math.isinf(t) else repr(t)), "threshold_is_infinity": t != "forced" and math.isinf(t), "unit": "seconds squared",
              "operator": "assign iff margin >= threshold", "ties": "never split", "missing_margin": "never assigned", "infinity_encoding": "the JSON string \"Infinity\"",
              "criterion": "largest number of decisions among candidates with zero wrong links on Study 2; ties -> highest threshold",
              "calibration_sample": "Study 2, 120 main batches, both destinations, strong labels", "N": len(rows), "assigned": a, "correct": n["correct"], "wrong": n["wrong"],
              "consensus_links": par.get("correct", 0), "largest_wrong_margin": repr(max(wrong_m)) if wrong_m else None, "candidates": len(cand),
              "hashes": {**json.loads((H / "study2_predictions.sha256").read_text()), "reference_sha256": sha(S2REF), "calibrate_py_sha256": sha(__file__), "plan_sha256": sha(H / "PLAN.md")}}
    (H / "parity_study2.json").write_text(json.dumps(par, indent=1)); (H / "threshold.json").write_text(json.dumps(js, indent=1))
    (H / "threshold.sha256").write_text(sha(H / "threshold.json") + "  threshold.json\n"); print(json.dumps(par), "\n", json.dumps({k: v for k, v in js.items() if k != "hashes"}))
def thr():
    js = json.loads((H / "threshold.json").read_text()); assert (H / "threshold.sha256").read_text().split()[0] == sha(H / "threshold.json")
    return "forced" if js["threshold"] == "forced" else float("inf") if js["threshold"] == "Infinity" else float(js["threshold"])
def boot(rows, fa, fb):
    per = C.defaultdict(lambda: [0, 0, 0]); st = {}
    for r, a, b in zip(rows, fa, fb): per[r["unit"]][0] += 1; per[r["unit"]][1] += a; per[r["unit"]][2] += b; st[r["unit"]] = r["stratum"]
    cells = C.defaultdict(list)
    for u in sorted(per): cells[st[u]].append(u)
    rnd = random.Random(12091); v = []
    for _ in range(10000):
        s = [rnd.choice(x) for x in cells.values() for _ in x]; v.append(100 * sum(per[u][1] - per[u][2] for u in s) / sum(per[u][0] for u in s))
    v.sort(); return round(100 * sum(p[1] - p[2] for p in per.values()) / len(rows), 2), round(v[249], 2), round(v[9749], 2)
def summarise(rows, t, sample):
    cons = [r["consensus"] for r in rows]; out = []
    for name, pol in (("consensus", cons), ("ranking_calibrated", policy(rows, t)), ("ranking_forced", policy(rows, "forced"))):
        n = C.Counter(pol); a = n["correct"] + n["wrong"]; N = len(rows)
        ex = [(p, c) for p, c in zip(pol, cons) if p in ("correct", "wrong") and c not in ("correct", "wrong")]
        bw = len({r["unit"] for r, p in zip(rows, pol) if p == "wrong"}); bd = len({r["unit"] for r, p in zip(rows, pol) if p in ("correct", "wrong")})
        row = {"sample": sample, "policy": name, "threshold": "" if name != "ranking_calibrated" else repr(t), "N": N, "correct": n["correct"], "wrong": n["wrong"], "not_assigned": N - a, "coverage_pct": round(100 * a / N, 1),
               "correct_pct": round(100 * n["correct"] / N, 1), "wrong_pct": round(100 * n["wrong"] / N, 2), "risk_pct": round(100 * n["wrong"] / a, 2) if a else "NA",
               "extra_correct": sum(p == "correct" for p, _ in ex), "extra_wrong": sum(p == "wrong" for p, _ in ex), "extra_risk_pct": round(100 * sum(p == "wrong" for p, _ in ex) / len(ex), 1) if ex else "NA",
               "common_links_agree": all(p == c for p, c in zip(pol, cons) if c in ("correct", "wrong")), "batches_deciding": bd, "batches_with_wrong": bw,
               "upper95_wrong_batch_pct": round(100 * (1 - 0.05 ** (1 / bd)), 1) if bd and not bw else "NA"}
        if name != "consensus":
            row["correct_minus_consensus_pts"], row["c_lo"], row["c_hi"] = boot(rows, [p == "correct" for p in pol], [c == "correct" for c in cons])
            row["wrong_minus_consensus_pts"], row["w_lo"], row["w_hi"] = boot(rows, [p == "wrong" for p in pol], [c == "wrong" for c in cons])
        out.append(row)
    return out
def apply():
    t = thr(); r2, r3 = s2(), s3(); par = {"N": len(r3), **C.Counter(r["consensus"] for r in r3), "forced": dict(C.Counter(policy(r3, "forced"))),
        "forced_agrees_with_consensus_links": all(r["rank_right"] for r in r3 if r["consensus"] == "correct"),
        "inf_reproduces_consensus": all((p == "correct") == (r["consensus"] == "correct") for p, r in zip(policy(r3, math.inf), r3)),
        "ranking_without_history": sum(1 for r in r3 if r["ranked"] and r["consensus"] not in ("correct", "ambiguous"))}
    (H / "parity_study3.json").write_text(json.dumps(par, indent=1)); _, cv = curve(r3)
    for c in cv: c["at_or_above_transferred_threshold"] = c["threshold"] != "forced" and float(c["threshold"]) >= t
    put(H / "study3_curve.csv", cv); put(H / "study3_margins.csv", [{k: (repr(v) if k == "margin" and v is not None else v) for k, v in r.items()} for r in r3])
    rows = summarise(r2, t, "study2_calibration") + summarise(r3, t, "study3_posthoc")
    for app in ("V06", "V07", "V08"): rows += summarise([r for r in r3 if r["app"] == app], t, f"study3_posthoc_{app}")
    put(H.parent / "results/12A_policies.csv", rows); print(json.dumps(par))
    for r in rows[:6]: print(r)
if __name__ == "__main__": {"predict": predict, "select": select, "apply": apply}[sys.argv[1]]()
