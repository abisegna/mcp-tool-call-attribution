"""Figures, claim map and independent recount for Phase 14. analysis14.py [RESULTS_DIR]  (reads call-level tables only)."""
import collections as C, csv, json, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; R = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H / "B/results"; rd = lambda p: list(csv.DictReader(open(p)))
calls = rd(R / "calls.csv"); S = [r for r in calls if r["reference"] == "strong"]; M = {(r["scope"], r["method"]): r for r in rd(R / "methods.csv")}
CATS = ("correct", "wrong", "ambiguous", "threshold_abstention", "inapplicable", "missing", "inconsistent", "failure")
METHODS = sorted({m for s, m in M if s == "all"}); ok = True; rec = {}
for k in METHODS:
    n = C.Counter(r[k] for r in S); rec[k] = dict(sorted(n.items())); t = M["all", k]; ok &= int(t["N"]) == len(S) == sum(n.values()) and all(int(t[c]) == n.get(c, 0) for c in CATS)
tasks = rd(R / "tasks.csv"); tt = {r["scope"]: r for r in rd(R / "task_totals.csv")}
ok &= int(tt["all"]["expected_sequence_realised"]) == sum(t["expected_sequence_realised"] == "True" for t in tasks)
for k in ("sequential", "strict", "echo"): ok &= int(tt["all"][f"realised_and_all_correct_{k}"]) == sum(t["expected_sequence_realised"] == "True" and t[f"all_calls_correct_{k}"] == "True" for t in tasks)
(R / "check_counts.json").write_text(json.dumps({"consistent": bool(ok), "calls": len(calls), "scored": len(S), "recount": rec, "reference": dict(sorted(C.Counter(r["reference"] for r in calls).items()))}, indent=1, sort_keys=True))
cl = []
def claim(text, value, num, den, table, row): cl.append({"claim": text, "value": value, "numerator": num, "denominator": den, "table": table, "row": row})
names = {"sequential": "sequential consensus", "strict": "strict consensus", "echo": "echo consensus", "single_call": "single-call rule", "model_timing": "model timing"}
for sc in ("all", "app=V06", "app=V07", "app=V08", "sequential_inapplicable_multi", "echo_only_applicable"):
    for k in METHODS:
        t = M.get((sc, k));
        if not t or not int(t["N"]): continue
        nm = names.get(k, k.replace("rank_", "ranking on ").replace("_forced", " histories, forced").replace("_threshold", " histories, Study 2 threshold"))
        for c in CATS:
            if int(t[c]) or c in ("correct", "wrong"): claim(f"{nm}: {c} [{sc}]", t[c], t[c], t["N"], "results/methods.csv", f"scope={sc}, method={k}")
        if sc == "all": claim(f"{nm}: correct % of N with 95% interval", f'{t["correct_pct"]} [{t["correct_lo"]}, {t["correct_hi"]}]', t["correct"], t["N"], "results/methods.csv", f"scope=all, method={k}")
        if sc == "all" and k.startswith("rank_"): claim(f"{nm}: decisions added over consensus (correct / wrong), consensus links lost", f'{t["added_correct"]} / {t["added_wrong"]}, lost {t["consensus_links_lost"]}', t["added_decisions"], t["N"], "results/methods.csv", f"scope=all, method={k}")
for r in rd(R / "paired.csv"):
    if r["scope"] == "all" and (r["a"], r["b"]) in (("strict", "sequential"), ("echo", "strict"), ("echo", "sequential")): claim(f"{r['a']} minus {r['b']}, {r['quantity']}", f'{r["estimate"]} [{r["lo"]}, {r["hi"]}]', "", r["N"], "results/paired.csv", f"scope=all, a={r['a']}, b={r['b']}")
for k in ("sequential", "strict", "echo"):
    claim(f"tasks realising the expected sequence with every call correct ({k})", tt["all"][f"realised_and_all_correct_{k}"], tt["all"][f"realised_and_all_correct_{k}"], tt["all"]["planned_tasks"], "results/task_totals.csv", "scope=all")
claim("tasks realising the expected sequence", tt["all"]["expected_sequence_realised"], tt["all"]["expected_sequence_realised"], tt["all"]["planned_tasks"], "results/task_totals.csv", "scope=all")
for r in rd(R / "turn_totals.csv"):
    if r["app"] == "all":
        for k, v in r.items():
            if k != "app": claim(f"model turns: {k}", v, v, r["replies_with_proposals"], "results/turn_totals.csv", "app=all")
for r in rd(R / "slot_uniqueness.csv"): claim(f"{r['method']}: assigned calls with request unique but slot not unique", r["task_unique_slot_not_unique"], r["task_unique_slot_not_unique"], r["assigned"], "results/slot_uniqueness.csv", f"method={r['method']}")
with open(R.parent / "claim_map.csv" if R.name == "results" else R / "claim_map.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cl[0])); w.writeheader(); w.writerows(cl)
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cols = {"correct": "#2a7f3f", "wrong": "#c0392b", "ambiguous": "#c9a227", "inapplicable": "#9a9a9a", "missing": "#5d6d7e", "inconsistent": "#7d3c98"}
    f, ax = plt.subplots(figsize=(5.8, 2.6))
    for y, k in enumerate(("echo", "strict", "sequential")):
        n = C.Counter(r[k] for r in S); x = 0
        for c in cols:
            if n[c]:
                ax.barh(y, n[c], left=x, color=cols[c], label=c)
                if n[c] > len(S) * 0.03: ax.text(x + n[c] / 2, y, str(n[c]), ha="center", va="center", fontsize=8, color="white")
                x += n[c]
    ax.set_yticks(range(3)); ax.set_yticklabels(["Echo", "Strict", "Sequential"], fontsize=8); ax.set_xlim(0, len(S)); ax.set_xlabel(f"{len(S)} corroborated calls (prospective)")
    h, l = ax.get_legend_handles_labels(); d = dict(zip(l, h)); ax.legend(d.values(), d.keys(), fontsize=7, ncol=6, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.25))
    f.tight_layout(); f.savefig(R / "fig_outcomes.pdf", metadata={"CreationDate": None}); plt.close(f)
    f, ax = plt.subplots(figsize=(5.2, 3.4))
    for k, col in (("sequential", "#7f7f7f"), ("strict", "#1f77b4"), ("echo", "#d62728")):
        c = [r for r in rd(R / "coverage_risk_curve.csv") if r["histories"] == k and r["coverage_pct"] != "NA"]; xs = [float(r["coverage_pct"]) for r in c]; ys = [0 if r["risk_pct"] == "NA" else float(r["risk_pct"]) for r in c]
        ax.plot(xs, ys, "-o", ms=2.5, lw=1, color=col, label=f"{k} histories"); t = next((r for r in c if r["at_or_above_transferred_threshold"] == "True"), None)
        if c: ax.plot([xs[-1]], [ys[-1]], "D", ms=7, mfc="none", color=col)
        if t: ax.plot([float(t["coverage_pct"])], [0 if t["risk_pct"] == "NA" else float(t["risk_pct"])], "s", ms=8, mfc="none", color=col)
    ax.set_xlabel("Coverage (%)"); ax.set_ylabel("Wrong among assigned (%)"); ax.grid(alpha=.3); ax.legend(fontsize=7, frameon=False, title="diamond: consensus; square: Study 2 threshold", title_fontsize=7)
    f.tight_layout(); f.savefig(R / "fig_coverage_risk.pdf", metadata={"CreationDate": None}); plt.close(f)
except ImportError: print("matplotlib not available: figures skipped")
print("consistent", ok, "claims", len(cl))
