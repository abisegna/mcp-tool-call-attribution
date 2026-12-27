"""Figure, claim map and independent recount for Phase 15 (reads results/*.csv only)."""
import collections as C, csv, json, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; R = H / "results"; rd = lambda p: list(csv.DictReader(open(p)))
calls = rd(R / "calls.csv"); S = [r for r in calls if r["reference"] == "strong"]; M = {(r["scope"], r["method"]): r for r in rd(R / "methods.csv")}
TR = ("tw_role_res", "tw_role_res+threshold", "ct_role_res", "ct_role_res+threshold"); NAME = {"tw_role_res": "TraceWeaver adaptation, native", "tw_role_res+threshold": "TraceWeaver adaptation, Study 1 threshold", "ct_role_res": "CrossTrace adaptation, native",
        "ct_role_res+threshold": "CrossTrace adaptation, Study 1 threshold", "strict": "strict consensus", "sequential": "sequential consensus", "echo": "echo consensus", "rank_strict_threshold": "ranking on strict histories, Study 2 threshold", "rank_strict_forced": "ranking on strict histories, forced"}
ok = len(calls) == 476 and len(S) == 469; rec = {}
for k in NAME:
    n = C.Counter(r[k] for r in S); rec[k] = dict(sorted(n.items())); t = M["all", k]; ok &= sum(n.values()) == 469 and all(int(t[c]) == n.get(c, 0) for c in ("correct", "wrong", "no_assignment", "threshold_abstention", "ambiguous", "inapplicable", "missing"))
amb = [r for r in S if r["strict"] == "ambiguous"]; ok &= len(amb) == 59
(R / "check_counts.json").write_text(json.dumps({"consistent": bool(ok), "recount": rec}, indent=1, sort_keys=True))
cl = []
def claim(text, value, formula, file, flt): cl.append({"claim": text, "value": value, "formula": formula, "file": file, "row_or_filter": flt})
for k, nm in NAME.items():
    t = M["all", k]
    claim(f"{nm}: correct links", t["correct"], "count(outcome = correct) over 469 scored calls", "results/methods.csv", f"scope=all, method={k}")
    claim(f"{nm}: wrong links", t["wrong"], "count(outcome = wrong) over 469", "results/methods.csv", f"scope=all, method={k}")
    claim(f"{nm}: coverage %", t["coverage_pct"], "(correct + wrong) / 469", "results/methods.csv", f"scope=all, method={k}")
    claim(f"{nm}: conditional risk % (denominator)", f'{t["risk_pct"]} ({t["risk_denominator"]})', "wrong / (correct + wrong)", "results/methods.csv", f"scope=all, method={k}")
for r in rd(R / "paired.csv"):
    if r["scope"] == "all" and r["a"] == "strict" and r["b"] in TR: claim(f"strict minus {NAME[r['b']]}: {r['quantity']}", f'{r["estimate"]} [{r["lo"]}, {r["hi"]}]', "difference of rates on 469 calls; batch bootstrap, seed 14091", "results/paired.csv", f"scope=all, a=strict, b={r['b']}")
for r in rd(R / "ambiguous_59.csv"): claim(f"{NAME[r['method']]} on the 59 calls ambiguous for strict: correct / wrong / no decision", f'{r["correct"]} / {r["wrong"]} / {r["no_decision"]}', "counts among calls with strict = ambiguous", "results/ambiguous_59.csv", f"method={r['method']}")
for r in rd(R / "paired_matrix.csv"):
    if r["consensus"] == "strict" and r["consensus_outcome"] == "correct" and r["method"] in TR: claim(f"{NAME[r['method']]} on the 374 strict links: confirmed / contradicted / no decision", f'{r["correct"]} / {r["wrong"]} / {r["no_decision"]}', "counts among calls with strict = correct", "results/paired_matrix.csv", f"consensus=strict, consensus_outcome=correct, method={r['method']}")
for r in rd(R / "request_totals.csv"):
    if r["scope"] == "all" and r["method"] in NAME: claim(f"{NAME[r['method']]}: requests with a correct link / receiving another request's call / correct and no observed wrong link", f'{r["with_a_correct_link"]} / {r["receiving_another_request_call"]} / {r["correct_link_and_no_observed_wrong"]}', "counts over 180 requests", "results/request_totals.csv", f"scope=all, method={r['method']}")
for r in rd(R / "structural_limits.csv"): claim(r["quantity"], r["value"], "see quantity", "results/structural_limits.csv", r["quantity"])
with open(H / "claim_map.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cl[0])); w.writeheader(); w.writerows(cl)
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f, ax = plt.subplots(figsize=(5.4, 3.5)); cv = rd(R / "coverage_risk_curve.csv")
    for k, col, lab in (("tw_role_res", "#8c564b", "TraceWeaver adaptation"), ("ct_role_res", "#9467bd", "CrossTrace adaptation")):
        c = [r for r in cv if r["method"] == k and not r["point"] and r["risk_pct"] != "NA"]; ax.plot([float(r["coverage_pct"]) for r in c], [float(r["risk_pct"]) for r in c], "-", lw=1, color=col, label=lab)
        for r in cv:
            if r["method"] == k and r["point"] == "native": ax.plot([float(r["coverage_pct"])], [float(r["risk_pct"])], "o", ms=6, color=col)
            if r["method"] == k and r["point"] == "study1_threshold" and r["risk_pct"] != "NA": ax.plot([float(r["coverage_pct"])], [float(r["risk_pct"])], "s", ms=7, mfc="none", color=col)
    for k, col, mk, lab in (("strict", "#1f77b4", "D", "Strict consensus"), ("rank_strict_threshold", "#1f77b4", "s", "Strict + ranking, Study 2 threshold"), ("rank_strict_forced", "#1f77b4", "o", "Strict + ranking, forced")):
        t = M["all", k]; ax.plot([float(t["coverage_pct"])], [float(t["risk_pct"])], mk, ms=7, mfc="none" if mk != "o" else "#1f77b4", color=col, label=lab)
    ax.axvline(100 * 180 / 469, color="#999999", lw=0.8, ls="--"); ax.text(100 * 180 / 469 + 1, 60, "one call per request\n(adapter ceiling, 38.4%)", fontsize=6.5, color="#555555")
    ax.set_xlabel("Coverage of the 469 calls (%)"); ax.set_ylabel("Wrong among assigned (%)"); ax.set_xlim(0, 100); ax.grid(alpha=.3); ax.legend(fontsize=6.5, frameon=False, loc="center right")
    f.tight_layout(); f.savefig(R / "fig_tracing_coverage_risk.pdf", metadata={"CreationDate": None}); plt.close(f)
except ImportError: print("matplotlib not available: figure skipped")
print("consistent", ok, "claims", len(cl))
