"""Figures, claim map and an independent recount for Phase 13 (reads the call-level table only)."""
import collections as C, csv, json, math, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; R = H / "results"; rd = lambda p: list(csv.DictReader(open(p)))
calls = rd(R / "call_transitions.csv"); S = [r for r in calls if r["reference"] == "strong"]; K = [r for r in S if r["cohort_279"] == "True"]
cmp_ = {(r["cohort"], r["method"]): r for r in rd(R / "ranking_comparison.csv")}; ok = True; rec = {}
for coh, rows in (("all_468", S), ("cohort_279", K)):
    for k in ("old_sequential", "old_rank_forced", "old_rank_calibrated", "old_single_call", "old_model_timing", "mpc_all", "mpc_echo", "rank_mpc_all_forced", "rank_mpc_all_calibrated", "rank_mpc_echo_forced", "rank_mpc_echo_calibrated"):
        n = C.Counter(r[k] for r in rows); rec[f"{coh}|{k}"] = dict(sorted(n.items())); t = cmp_[coh, k]
        ok &= int(t["N"]) == len(rows) and all(int(t[c]) == n.get(c, 0) for c in ("correct", "wrong", "ambiguous", "inapplicable", "inconsistent", "missing", "threshold_abstention"))
ok &= len(S) == 468 and len(K) == 279 and len(calls) == 475
ok &= all(r["mpc_all"] == "correct" and r["mpc_echo"] == "correct" for r in S if r["old_sequential"] == "correct")
tt = {r["scope"]: r for r in rd(R / "task_totals.csv")}; ts = rd(R / "task_summary.csv")
ok &= int(tt["all"]["expected_sequence_realised"]) == sum(t["expected_sequence_realised"] == "True" for t in ts) == 111 and len(ts) == 180
(R / "check_counts.json").write_text(json.dumps({"consistent": bool(ok), "recount": rec}, indent=1, sort_keys=True))
ra = [{"unit": r["unit"], "call_flow": r["call_flow"], "app": r["app"], "histories": v, "policy": "ranking with Study 2 threshold", "margin_s2": r[f"mpc_{v}_margin"], "consensus_outcome": r[f"mpc_{v}"],
       "true_task_in_consensus_candidates": r[f"mpc_{v}_true_in_candidates"], "cause": "choice of the ranking among several admissible requests; the margin exceeded the transferred threshold"}
      for v in ("all", "echo") for r in S if r[f"rank_mpc_{v}_calibrated"] == "wrong"]
with open(R / "ranking_error_audit.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ra[0]) if ra else ["unit"]); w.writeheader(); w.writerows(ra)
cl = []
def claim(text, num, den, cohort, method, path, flt): cl.append({"claim": text, "numerator": num, "denominator": den, "value": f"{100 * int(num) / int(den):.1f}%" if den not in ("", "0", 0) else str(num), "cohort": cohort, "method": method, "path": path, "filter": flt})
names = {"old_sequential": "sequential consensus (Phase 12)", "mpc_all": "multi-proposal consensus, main variant", "mpc_echo": "multi-proposal consensus, echo variant", "rank_mpc_all_forced": "forced ranking, main-variant histories",
         "rank_mpc_all_calibrated": "ranking with Study 2 threshold, main-variant histories", "rank_mpc_echo_forced": "forced ranking, echo-variant histories", "rank_mpc_echo_calibrated": "ranking with Study 2 threshold, echo-variant histories"}
for coh, lab in (("all_468", "468 corroborated calls of Study 4"), ("cohort_279", "279 calls inapplicable in Phase 12")):
    for k, nm in names.items():
        t = cmp_[coh, k]
        for c in ("correct", "wrong", "ambiguous", "inapplicable", "missing", "threshold_abstention"):
            if int(t[c]) or c in ("correct", "wrong"): claim(f"{nm}: {c}", t[c], t["N"], lab, k, "results/ranking_comparison.csv", f"cohort={coh}, method={k}")
for k in ("old_sequential", "mpc_all", "mpc_echo"):
    claim(f"tasks realising the expected sequence with every call correct ({names[k]})", tt["all"][f"realised_and_all_correct_{k}"], 180, "180 tasks", k, "results/task_totals.csv", "scope=all")
    claim(f"of the 111 conforming tasks, all calls correct ({names[k]})", tt["all"][f"realised_and_all_correct_{k}"], 111, "111 tasks with the expected sequence", k, "results/task_totals.csv", "scope=all")
    claim(f"tasks with every observed call correct ({names[k]})", tt["all"][f"all_calls_correct_{k}"], 180, "180 tasks", k, "results/task_totals.csv", "scope=all")
for r in rd(R / "slot_uniqueness.csv"): claim(f"assigned calls with task unique but slot not unique ({r['variant']} variant)", r["task_unique_slot_not_unique"], r["assigned"], r["cohort"], "mpc_" + r["variant"], "results/slot_uniqueness.csv", f"variant={r['variant']}, cohort={r['cohort']}")
for r in rd(R / "paired_intervals.csv"):
    if r["b"] in ("old_sequential", "mpc_all", "mpc_echo") and r["a"] != "mpc_echo" or (r["a"], r["b"]) == ("mpc_echo", "old_sequential"):
        cl.append({"claim": f"{r['a']} minus {r['b']}, {r['quantity']}", "numerator": "", "denominator": r["N"], "value": f"{r['estimate']} [{r['lo']}, {r['hi']}]", "cohort": r["cohort"], "method": r["a"], "path": "results/paired_intervals.csv", "filter": f"cohort={r['cohort']}, a={r['a']}, b={r['b']}"})
reg = json.loads((R / "regression_study3.json").read_text())
cl.append({"claim": "Study 3 regression: decisions identical to Phase 11 on all calls", "numerator": reg["mpc_all"]["calls"], "denominator": reg["mpc_all"]["calls"], "value": str(reg["mpc_all"]["identical_to_phase11"]), "cohort": "Study 3 main, 120 batches", "method": "mpc_all", "path": "results/regression_study3.json", "filter": ""})
with open(H / "claim_map.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cl[0])); w.writeheader(); w.writerows(cl)
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f, ax = plt.subplots(figsize=(5.6, 2.6)); cols = {"correct": "#2a7f3f", "ambiguous": "#c9a227", "inapplicable": "#9a9a9a", "wrong": "#c0392b"}
    for y, (k, lab) in enumerate((("mpc_echo", "Echo variant"), ("mpc_all", "Main variant"), ("old_sequential", "Phase 12 rule"))):
        n = C.Counter(r[k] for r in K); x = 0
        for c in ("correct", "wrong", "ambiguous", "inapplicable"):
            if n[c]: ax.barh(y, n[c], left=x, color=cols[c], label=c if y == 0 or (c == "inapplicable" and y == 1) else None); ax.text(x + n[c] / 2, y, str(n[c]), ha="center", va="center", fontsize=8, color="white"); x += n[c]
        ax.text(-4, y, lab, ha="right", va="center", fontsize=8)
    ax.set_yticks([]); ax.set_xlim(0, 279); ax.set_xlabel("279 calls inapplicable in Phase 12"); h, l = ax.get_legend_handles_labels(); d = dict(zip(l, h)); ax.legend(d.values(), d.keys(), fontsize=7, ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.22))
    f.tight_layout(); f.savefig(R / "fig_transitions_279.pdf", metadata={"CreationDate": None}); plt.close(f)
    f, ax = plt.subplots(figsize=(5.2, 3.4))
    for k, col, lab in (("all", "#1f77b4", "Main-variant histories"), ("echo", "#d62728", "Echo-variant histories")):
        c = [r for r in rd(R / "coverage_risk_curve.csv") if r["histories"] == k]; xs = [float(r["coverage_pct"]) for r in c]; ys = [0 if r["risk_pct"] == "NA" else float(r["risk_pct"]) for r in c]
        ax.plot(xs, ys, "-o", ms=2.5, lw=1, color=col, label=lab)
        for r in c:
            if r["is_consensus"] == "True": ax.plot([float(r["coverage_pct"])], [0], "D", ms=7, mfc="none", color=col)
            if r["is_transferred_threshold"] == "True": ax.plot([float(r["coverage_pct"])], [float(r["risk_pct"])], "s", ms=8, mfc="none", color=col)
    ax.set_xlabel("Coverage of the 468 calls (%)"); ax.set_ylabel("Wrong among assigned (%)"); ax.grid(alpha=.3); ax.legend(fontsize=7, frameon=False, title="diamond: consensus; square: Study 2 threshold", title_fontsize=7)
    f.tight_layout(); f.savefig(R / "fig_coverage_risk_468.pdf", metadata={"CreationDate": None}); plt.close(f)
except ImportError: print("matplotlib not available: figures skipped")
print("consistent", ok, "claims", len(cl))
