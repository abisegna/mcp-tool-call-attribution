"""Curves, figures, claim map and independent count check for Phase 12 (offline, standard library + matplotlib if present)."""
import collections as C, csv, hashlib, json, math, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; R = H / "results"
rd = lambda p: list(csv.DictReader(open(p)))
def put(p, rows):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
TAU = float(json.loads((H / "calibration/threshold.json").read_text())["threshold"])
def curve(rows, name):
    """rows: scored calls with rank_forced outcome and margin; N includes calls without a history."""
    N = len(rows); rk = [(float(r["margin"]), r["rank_forced"] == "correct") for r in rows if r["rank_forced"] in ("correct", "wrong")]
    out = []
    for t in ["forced"] + sorted({m for m, _ in rk if math.isfinite(m)}) + [math.inf]:
        k = [ok for m, ok in rk if t == "forced" or m >= t]; a = len(k)
        out.append({"threshold": t if t == "forced" else repr(t), "N": N, "assigned": a, "correct": sum(k), "wrong": a - sum(k), "coverage_pct": round(100 * a / N, 2), "risk_pct": round(100 * (a - sum(k)) / a, 3) if a else "NA",
                    "transferred_threshold": t != "forced" and t >= TAU and not any(x != "forced" and TAU <= x < t for x in [])})
    first = next((o for o in out if o["threshold"] != "forced" and float(o["threshold"]) >= TAU), None)
    for o in out: o["transferred_threshold"] = o is first
    put(R / f"{name}_curve.csv", out); return out
B = [r for r in rd(R / "12B_calls.csv") if r["reference"] == "strong"]; Cc = [r for r in rd(R / "12C_calls.csv") if r["reference"] == "strong"]
cb = curve(B, "12B"); cc = {t: curve([r for r in Cc if r["treatment"] == t], f"12C_{t}") for t in ("control", "adaptive")}
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    def fig(curves, path, title):
        f, ax = plt.subplots(figsize=(5.2, 3.4))
        for lab, c, col in curves:
            xs = [o["coverage_pct"] for o in c]; ys = [0 if o["risk_pct"] == "NA" else o["risk_pct"] for o in c]
            ax.plot(xs, ys, "-o", ms=3, lw=1, color=col, label=lab)
            t = next((o for o in c if o["transferred_threshold"]), None)
            if t: ax.plot([t["coverage_pct"]], [0 if t["risk_pct"] == "NA" else t["risk_pct"]], "s", ms=8, mfc="none", color=col)
        ax.set_xlabel("Coverage (%)"); ax.set_ylabel("Wrong among assigned (%)"); ax.set_title(title, fontsize=9); ax.grid(alpha=.3); ax.legend(fontsize=7, frameon=False)
        f.tight_layout(); f.savefig(path, metadata={"CreationDate": None}); plt.close(f)
    s3 = rd(H / "calibration/study3_curve.csv"); s2 = rd(H / "calibration/study2_curve.csv")
    conv = lambda c: [{"coverage_pct": float(o["coverage_pct"]), "risk_pct": "NA" if o["risk_pct"] == "NA" else float(o["risk_pct"]), "transferred_threshold": False} for o in c]
    def mark(c, raw):
        i = next((k for k, o in enumerate(raw) if o["threshold"] != "forced" and float(o["threshold"]) >= TAU), None)
        if i is not None: c[i]["transferred_threshold"] = True
        return c
    fig([("Study 2 (calibration)", mark(conv(s2), s2), "#888888"), ("Study 3 (post hoc)", mark(conv(s3), s3), "#1f77b4")], R / "fig_12A_coverage_risk.pdf", "12A: margin thresholds; square = threshold from Study 2")
    fig([("12B multi-step", cb, "#d62728")], R / "fig_12B_coverage_risk.pdf", "12B: margin thresholds; square = threshold from Study 2")
    fig([("12C control", cc["control"], "#2ca02c"), ("12C adaptive", cc["adaptive"], "#ff7f0e")], R / "fig_12C_coverage_risk.pdf", "12C: margin thresholds; square = threshold from Study 2")
except ImportError: print("matplotlib not available: figures skipped")
# ---- independent recount from call tables (does not use the rule tables)
chk = {}
for k in ("sequential", "rank_forced", "rank_calibrated", "single_call", "model_timing"):
    chk[f"12B|{k}"] = dict(C.Counter(r[k] for r in B))
    for t in ("control", "adaptive"): chk[f"12C|{t}|{k}"] = dict(C.Counter(r[k] for r in Cc if r["treatment"] == t))
rules = {r["method"]: r for r in rd(R / "12B_rules.csv") if r["scope"] == "all"}; ok = True
for k, r in rules.items():
    for c in ("correct", "wrong", "ambiguous", "inapplicable", "missing", "threshold_abstention"): ok &= int(r[c]) == chk[f"12B|{k}"].get(c, 0)
    ok &= sum(chk[f"12B|{k}"].values()) == int(r["N"])
summ = {r["method"]: r for r in rd(R / "12C_summary.csv") if r["scope"] == "all"}
for k, r in summ.items():
    for t in ("control", "adaptive"):
        for c in ("correct", "wrong", "ambiguous"): ok &= int(r[f"{t}_{c}"]) == chk[f"12C|{t}|{k}"].get(c, 0)
A = {(r["sample"], r["policy"]): r for r in rd(R / "12A_policies.csv")}
m3 = rd(H / "calibration/study3_margins.csv"); n3 = sum(1 for r in m3 if r["ranked"] == "True" and float(r["margin"]) >= TAU and r["rank_right"] == "True")
ok &= n3 == int(A["study3_posthoc", "ranking_calibrated"]["correct"])
(R / "check_counts.json").write_text(json.dumps({"consistent": bool(ok), "counts": chk, "study3_calibrated_correct_recount": n3}, indent=1, sort_keys=True))
# ---- claim map
cl = []
def claim(text, value, num, den, series, path, flt): cl.append({"claim": text, "value": value, "numerator": num, "denominator": den, "series": series, "path": path, "filter_or_command": flt})
a = A["study3_posthoc", "ranking_calibrated"]; f3 = A["study3_posthoc", "ranking_forced"]; c3 = A["study3_posthoc", "consensus"]
claim("Threshold selected on Study 2 (s^2)", repr(TAU), 351, 419, "Study 2 main", "calibration/threshold.json", "python3 calibration/calibrate.py select")
claim("Study 3: calibrated ranking correct links", a["correct"], a["correct"], a["N"], "Study 3 main (post hoc)", "results/12A_policies.csv", "sample=study3_posthoc, policy=ranking_calibrated")
claim("Study 3: calibrated ranking wrong links", a["wrong"], a["wrong"], a["N"], "Study 3 main (post hoc)", "results/12A_policies.csv", "same row")
claim("Study 3: extra links of calibrated ranking over consensus", a["extra_correct"], a["extra_correct"], int(a["extra_correct"]) + int(a["extra_wrong"]), "Study 3 main (post hoc)", "results/12A_policies.csv", "extra_correct, extra_wrong")
claim("Study 3: consensus correct", c3["correct"], c3["correct"], c3["N"], "Study 3 main", "results/12A_policies.csv", "policy=consensus")
claim("Study 3: forced ranking wrong", f3["wrong"], f3["wrong"], f3["N"], "Study 3 main", "results/12A_policies.csv", "policy=ranking_forced")
for k, lab in (("sequential", "sequential consensus"), ("single_call", "single-call rule"), ("rank_calibrated", "calibrated ranking"), ("rank_forced", "forced ranking"), ("model_timing", "model timing")):
    r = rules[k]
    claim(f"12B: {lab} correct links", r["correct"], r["correct"], r["N"], "12B, 60 batches", "results/12B_rules.csv", f"scope=all, method={k}")
    claim(f"12B: {lab} wrong links", r["wrong"], r["wrong"], r["N"], "12B, 60 batches", "results/12B_rules.csv", f"scope=all, method={k}")
r = rules["sequential"]
claim("12B: calls inapplicable to the sequential rule (parallel proposals)", r["inapplicable"], r["inapplicable"], r["N"], "12B", "results/12B_rules.csv", "scope=all, method=sequential")
p = next(x for x in rd(R / "12B_paired.csv") if x["scope"] == "all" and x["b"] == "single_call")
claim("12B: sequential minus single-call, correct/N (points, 95% interval)", f'{p["diff_correct_pts"]} [{p["c_lo"]}, {p["c_hi"]}]', "", "", "12B", "results/12B_paired.csv", "scope=all, b=single_call")
b = next(x for x in rd(R / "12B_behaviour.csv") if x["scope"] == "all")
claim("12B: tasks realising the expected chained sequence", b["expected_sequence_realised"], b["expected_sequence_realised"], b["planned_tasks"], "12B tasks", "results/12B_behaviour.csv", "scope=all")
claim("12B: tasks with a visible chain", b["tasks_with_visible_chain"], b["tasks_with_visible_chain"], b["planned_tasks"], "12B tasks", "results/12B_behaviour.csv", "scope=all")
claim("12B: tasks realising the sequence with every call correctly attributed (sequential)", b["realised_and_all_correct_sequential"], b["realised_and_all_correct_sequential"], b["planned_tasks"], "12B tasks", "results/12B_behaviour.csv", "scope=all")
for k in ("sequential", "rank_forced", "rank_calibrated"):
    r = summ[k]
    for t in ("control", "adaptive"):
        claim(f"12C {t}: {k} correct", r[f"{t}_correct"], r[f"{t}_correct"], r[f"{t}_N"], f"12C {t}, 30 batches", "results/12C_summary.csv", f"scope=all, method={k}")
        claim(f"12C {t}: {k} wrong", r[f"{t}_wrong"], r[f"{t}_wrong"], r[f"{t}_N"], f"12C {t}", "results/12C_summary.csv", f"scope=all, method={k}")
        claim(f"12C {t}: pairs with a focal call attributed to another task ({k})", r[f"{t}_pairs_focal_call_to_other"], r[f"{t}_pairs_focal_call_to_other"], r["pairs"], f"12C {t}", "results/12C_summary.csv", f"scope=all, method={k}")
r = summ["sequential"]
claim("12C: adaptive minus control, consensus correct/N (points, 95% interval)", f'{r["adaptive_minus_control_correct_all_pts"]} [{r["correct_all_lo"]}, {r["correct_all_hi"]}]', "", "", "12C, 30 pairs", "results/12C_summary.csv", "scope=all, method=sequential")
claim("12C: pairs evaluable in both arms", r["pairs_evaluable_both"], r["pairs_evaluable_both"], r["pairs"], "12C", "results/12C_summary.csv", "scope=all")
put(H / "claim_map.csv", cl); print("consistent", ok, "claims", len(cl))
