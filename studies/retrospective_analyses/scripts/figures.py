"""Figures of the extension (static PDF). figures.py  -> results/figures/*.pdf (+ the plotted numbers as CSV).
fig_e1_modes: unit = call with corroborated origin, denominator N per dataset. fig_e2_conditions: unit = call in a censored view of
Study 6, strict consensus. fig_e3_budget: Study 6, coverage against the share of call -> proposal links revealed."""
import csv, pathlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = pathlib.Path(__file__).resolve().parents[1]; R = H / "results"; F = R / "figures"; F.mkdir(exist_ok=True); rd = lambda p: list(csv.DictReader(open(p)))
BLUE, ORANGE, AQUA, RED, GREY, INK, MUTED = "#257de0", "#f47230", "#00b894", "#dc3c3d", "#c9c9c9", "#191919", "#666666"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
# E1
ds = [("study3_main", "Study 3, main (N = 582)", BLUE), ("study4_dev", "Study 4, development (N = 468)", ORANGE), ("study6", "Study 6 (N = 469)", AQUA)]
modes = [("window", "client windows only"), ("no_grouping", "+ proposals, not chained"), ("no_reply", "+ histories (grouped returns)"), ("full", "+ reply test (strict model)")]
fig, ax = plt.subplots(figsize=(6.4, 2.9)); out = []
for j, (d, lab, col) in enumerate(ds):
    S = {r["mode"]: r for r in rd(R / "e1" / d / "summary.csv") if r["scope"] == "all"}
    for i, (m, _) in enumerate(modes):
        v = float(S[m]["coverage_pct"]); y = i * 4 + j; ax.barh(y, v, height=0.86, color=col, label=lab if i == 0 else None); ax.text(v + 1, y, f"{v:.1f}", va="center", color=INK, fontsize=7)
        out.append({"dataset": d, "mode": m, "unique_origin_pct": v, "N": S[m]["N"]})
ax.set_yticks([i * 4 + 1 for i in range(4)]); ax.set_yticklabels([l for _, l in modes]); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("Calls with a unique admissible origin (% of N)"); ax.grid(axis="x", color="#eeeeee", lw=0.6); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.45, 1.14)); fig.tight_layout(); fig.savefig(F / "fig_e1_modes.pdf", metadata={"CreationDate": None}); plt.close(fig)
csv.DictWriter(open(F / "fig_e1_modes.csv", "w", newline=""), fieldnames=list(out[0])).writerows([dict(zip(out[0], out[0]))] + out)
# E2
cs = {(r["family"], r["method"]): r for r in rd(R / "e2/study6/censoring_summary.csv") if r["kind"] == "all"}; ch = {(r["variant"], r["method"]): r for r in rd(R / "e2/study6/coherent_summary.csv")}
conds = [("C0", "C0 complete capture"), ("C3a", "C3a one event lost"), ("C3b", "C3b two events lost"), ("C3c", "C3c outage at B"), ("C3d", "C3d outage at B and C"), ("C3e", "C3e coherent loss (request A,\nall activity of B)")]
fig, ax = plt.subplots(figsize=(6.4, 2.7)); out = []
for i, (c, lab) in enumerate(conds):
    if c == "C3e": r = ch[("e1_history_and_calls", "strict")]; n = int(r["calls_in_view"]); ok = int(r["correct"]); fc = int(r["false_consensus_origin_unobserved"]) + int(r["false_consensus_origin_observed"]); views = r["views"]
    else: r = cs[(c, "strict")]; n = int(r["N"]); ok = int(r["correct"]); fc = int(r["false_consensus"]); views = r["views"]
    a, b, w = 100 * ok / n, 100 * fc / n, 100 * (n - ok - fc) / n
    ax.barh(i, a, color=BLUE, height=0.7, label="correct" if i == 0 else None); ax.barh(i, b, left=a, color=RED, height=0.7, label="false consensus (unique and wrong)" if i == 0 else None, edgecolor="white", lw=1); ax.barh(i, w, left=a + b, color=GREY, height=0.7, label="withheld" if i == 0 else None, edgecolor="white", lw=1)
    ax.text(101, i, f"{ok} / {fc} / {n - ok - fc}   ({views} views)", va="center", fontsize=6.5, color=INK); out.append({"condition": c, "views": views, "calls": n, "correct": ok, "false_consensus": fc, "withheld": n - ok - fc})
ax.set_yticks(range(len(conds))); ax.set_yticklabels([l for _, l in conds], fontsize=7); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("Calls in the views (%); right: correct / false consensus / withheld"); ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.2))
fig.subplots_adjust(left=0.27, right=0.72, bottom=0.17, top=0.86); fig.savefig(F / "fig_e2_conditions.pdf", metadata={"CreationDate": None}); plt.close(fig)
csv.DictWriter(open(F / "fig_e2_conditions.csv", "w", newline=""), fieldnames=list(out[0])).writerows([dict(zip(out[0], out[0]))] + out)
# E3
B = [r for r in rd(R / "e3/study6/evidence_budget.csv") if r["view"] == "V2"]; fig, ax = plt.subplots(figsize=(4.6, 2.9))
for st, col, lab in (("targeted", BLUE, "links for ambiguous calls first"), ("random", ORANGE, "links chosen at random (20 seeds)")):
    X = [int(r["budget_pct"]) for r in B if r["strategy"] == st]; Y = [float(r["coverage_pct_mean"]) for r in B if r["strategy"] == st]; ax.plot(X, Y, "-o", color=col, lw=2, ms=5, label=lab)
    if st == "random": ax.fill_between(X, [100 * int(r["unique_origin_min"]) / int(r["N"]) for r in B if r["strategy"] == st], [100 * int(r["unique_origin_max"]) / int(r["N"]) for r in B if r["strategy"] == st], color=col, alpha=0.15, lw=0)
ax.axhline(92.3, color=MUTED, lw=0.8, ls=":"); ax.text(100, 93.0, "all links: 92.3% (36 calls missing or outside the model)", ha="right", fontsize=6.5, color=MUTED); ax.axhline(79.7, color=MUTED, lw=0.8, ls=":"); ax.text(100, 78.2, "HTTP traffic only: 79.7%", ha="right", fontsize=6.5, color=MUTED)
ax.set_xlabel("Call -> proposal links revealed (% of 436 calls)"); ax.set_ylabel("Calls with a unique origin (% of 469)"); ax.set_ylim(75, 96); ax.grid(color="#eeeeee", lw=0.6); ax.set_axisbelow(True); ax.legend(frameon=False, fontsize=7, loc="center right")
fig.tight_layout(); fig.savefig(F / "fig_e3_budget.pdf", metadata={"CreationDate": None}); plt.close(fig); print("figures written")
