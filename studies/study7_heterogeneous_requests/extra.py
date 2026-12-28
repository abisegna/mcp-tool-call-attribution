"""Planned diagnostics of Phase 16 beyond the Phase 14 tables (frozen before collection). extra16.py [RESULTS_DIR] [STUDY6_RESULTS_DIR]
Reads the scored call-level tables only. Writes opportunities.csv, gain_by_app.csv, leave_one_app_out.csv, three_way_transitions.csv,
strict_ambiguous_ranking.csv, send_patterns.csv, study6_side_by_side.csv and appends its claims to claim_map.csv."""
import collections as C, csv, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; R = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H / "B/results"
S6 = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else H.parent / "study6_validation/results"; rd = lambda p: list(csv.DictReader(open(p)))
def wr(name, rows, fields=None):
    with open(R / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
calls = rd(R / "calls.csv"); S = [r for r in calls if r["reference"] == "strong"]; turns = rd(R / "turns.csv"); tasks = rd(R / "tasks.csv"); bat = {r["unit"]: r for r in rd(R / "batches.csv")}
pct = lambda a, b: "NA" if not b else round(100 * a / b, 1)
# 1. opportunities: replies with proposals / with several proposals, by application, concurrency and requested steps
opp = []
keys = [("all", lambda b: True)] + [(f"app={a}", lambda b, a=a: b["app"] == a) for a in ("V06", "V07", "V08")] + [(f"tasks={n}", lambda b, n=n: b["tasks"] == n) for n in ("2", "4")] + [(f"steps={s}", lambda b, s=s: b["steps_requested"] == s) for s in ("2", "3")] \
     + [(f"app={a},tasks={n},steps={s}", lambda b, a=a, n=n, s=s: (b["app"], b["tasks"], b["steps_requested"]) == (a, n, s)) for a in ("V06", "V07", "V08") for n in ("2", "4") for s in ("2", "3")]
for name, f in keys:
    U = {u for u, b in bat.items() if f(b)}; T = [t for t in turns if t["unit"] in U]; M = [t for t in T if int(t["proposals"]) > 1]; tk = [t for t in tasks if t["unit"] in U]
    cs = [r for r in S if r["unit"] in U]; n = len(cs); cseq = sum(r["sequential"] == "correct" for r in cs); cstr = sum(r["strict"] == "correct" for r in cs)
    opp.append({"scope": name, "batches": len(U), "planned_tasks": sum(int(bat[u]["tasks"]) for u in U), "replies_with_proposals": len(T), "replies_with_several_proposals": len(M),
                "batches_with_a_multi_proposal_reply": len({t["unit"] for t in M}), "tasks_owning_a_multi_proposal_reply": len({(t["unit"], t["owner_task_flow"]) for t in M if t["owner_known"] == "True"}),
                "multi_owner_unknown": sum(t["owner_known"] != "True" for t in M), "multi_complete": sum(t["return_type"] == "complete" for t in M), "multi_partial": sum(t["return_type"] == "partial" for t in M),
                "multi_none": sum(t["return_type"] == "none" for t in M), "multi_several_followups": sum(t["return_type"] == "several_followups" for t in M),
                "scored_calls": n, "calls_in_groups_inapplicable_to_sequential_for_multi": sum(r["cohort_sequential_inapplicable_multi"] == "True" for r in cs),
                "correct_sequential": cseq, "correct_strict": cstr, "gain_calls": cstr - cseq, "gain_points_of_N": pct(cstr - cseq, n), "wrong_sequential": sum(r["sequential"] == "wrong" for r in cs), "wrong_strict": sum(r["strict"] == "wrong" for r in cs)})
wr("opportunities.csv", opp)
# 2. gain by application and leave-one-application-out (descriptive sensitivity)
def gain(cs):
    n = len(cs); a = sum(r["sequential"] == "correct" for r in cs); b = sum(r["strict"] == "correct" for r in cs); e = sum(r["echo"] == "correct" for r in cs)
    return {"N": n, "correct_sequential": a, "correct_strict": b, "correct_echo": e, "strict_minus_sequential_calls": b - a, "strict_minus_sequential_points": pct(b - a, n), "echo_minus_strict_calls": e - b,
            "wrong_sequential": sum(r["sequential"] == "wrong" for r in cs), "wrong_strict": sum(r["strict"] == "wrong" for r in cs), "wrong_echo": sum(r["echo"] == "wrong" for r in cs),
            "batches_with_gain": len({r["unit"] for r in cs if r["strict"] == "correct" and r["sequential"] != "correct"})}
wr("gain_by_app.csv", [{"scope": "all", **gain(S)}] + [{"scope": f"app={a}", **gain([r for r in S if r["app"] == a])} for a in ("V06", "V07", "V08")])
wr("leave_one_app_out.csv", [{"excluded": a, **gain([r for r in S if r["app"] != a])} for a in ("V06", "V07", "V08")])
top = C.Counter(r["unit"] for r in S if r["strict"] == "correct" and r["sequential"] != "correct"); tot = sum(top.values())
wr("gain_concentration.csv", [{"batches_with_gain": len(top), "gained_calls": tot, "largest_batch_share_pct": pct(max(top.values(), default=0), tot), "top3_batches_share_pct": pct(sum(v for _, v in top.most_common(3)), tot)}])
# 3. three-way transitions per call
tw = C.Counter((r["app"], r["sequential"], r["strict"], r["echo"]) for r in S)
wr("three_way_transitions.csv", [{"app": a, "sequential": x, "strict": y, "echo": z, "calls": n} for (a, x, y, z), n in sorted(tw.items())])
loss = [r for r in S if (r["sequential"] == "correct" and r["strict"] != "correct") or (r["strict"] == "correct" and r["echo"] != "correct")]
contra = [r for r in S if len({r[f"{k}_assigned_task"] for k in ("sequential", "strict", "echo") if r[f"{k}_decision"] == "assigned"}) > 1]
wr("losses_and_contradictions.csv", [{"kind": "loss", "unit": r["unit"], "call_flow": r["call_flow"], "sequential": r["sequential"], "strict": r["strict"], "echo": r["echo"]} for r in loss] +
   [{"kind": "contradiction", "unit": r["unit"], "call_flow": r["call_flow"], "sequential": r["sequential"], "strict": r["strict"], "echo": r["echo"]} for r in contra], ["kind", "unit", "call_flow", "sequential", "strict", "echo"])
# 4. ranking on the calls that strict leaves ambiguous (same histories)
amb = [r for r in S if r["strict"] == "ambiguous"]; rows = []
for sc, cs in [("all", amb)] + [(f"app={a}", [r for r in amb if r["app"] == a]) for a in ("V06", "V07", "V08")]:
    for k in ("rank_strict_forced", "rank_strict_threshold"):
        n = C.Counter(r[k] for r in cs); rows.append({"scope": sc, "policy": k, "strict_ambiguous": len(cs), "correct": n["correct"], "wrong": n["wrong"], "threshold_abstention": n["threshold_abstention"], "other": len(cs) - n["correct"] - n["wrong"] - n["threshold_abstention"]})
wr("strict_ambiguous_ranking.csv", rows)
# 5. send patterns of the tasks (private timeline, from tasks.csv)
sp = C.Counter((t["app"], t["tasks"], t["steps_requested"], t["observed_structure"]) for t in tasks)
wr("send_patterns.csv", [{"app": a, "tasks": n, "steps": s, "observed_structure": o, "task_count": c} for (a, n, s, o), c in sorted(sp.items())])
# 6. Study 6 side by side (archived tables only; not pooled, not paired)
def tab(d, label):
    m = {(r["scope"], r["method"]): r for r in rd(d / "methods.csv")}; tt = {r["app"]: r for r in rd(d / "turn_totals.csv")}["all"]; tk = {r["scope"]: r for r in rd(d / "task_totals.csv")}["all"]
    pr = {(r["a"], r["b"], r["quantity"]): r for r in rd(d / "paired.csv") if r["scope"] == "all"}; out = []
    for k in ("sequential", "strict", "echo", "rank_strict_threshold", "rank_strict_forced"):
        t = m["all", k]; out.append({"study": label, "row": k, "N": t["N"], "correct": t["correct"], "wrong": t["wrong"], "ambiguous": t["ambiguous"], "threshold_abstention": t["threshold_abstention"], "inapplicable": t["inapplicable"], "missing": t["missing"],
                                     "inconsistent": t["inconsistent"], "correct_pct": t["correct_pct"], "interval": f'{t["correct_lo"]}-{t["correct_hi"]}'})
    g = pr["strict", "sequential", "correct (points of N)"]
    out.append({"study": label, "row": "strict minus sequential, correct (points of N)", "N": g["N"], "correct_pct": g["estimate"], "interval": f'{g["lo"]}-{g["hi"]}'})
    out.append({"study": label, "row": "replies with proposals / with several proposals", "N": tt["replies_with_proposals"], "correct": tt["replies_with_several_proposals"]})
    out.append({"study": label, "row": "tasks realising the expected sequence (of planned)", "N": tk["planned_tasks"], "correct": tk["expected_sequence_realised"]}); return out
if (S6 / "methods.csv").exists():
    wr("study6_side_by_side.csv", tab(S6, "Study 6 (Phase 14, Qwen2.5-3B-Instruct)") + tab(R, "Phase 16 (Granite 4.0 H Tiny)"))
# claims
cm = R.parent / "claim_map.csv" if R.name == "results" else R / "claim_map.csv"; cl = rd(cm) if cm.exists() else []
cl = [c for c in cl if not c["file"].startswith(("results/opportunities", "results/gain_", "results/leave_one", "results/strict_ambiguous"))]
def claim(text, value, num, den, f, flt): cl.append({"claim": text, "value": value, "numerator": num, "denominator": den, "file": f, "filter": flt})
for o in opp[:4]:
    claim(f"model replies with several proposals [{o['scope']}]", o["replies_with_several_proposals"], o["replies_with_several_proposals"], o["replies_with_proposals"], "results/opportunities.csv", f"scope={o['scope']}")
    claim(f"batches with a multi-proposal reply [{o['scope']}]", o["batches_with_a_multi_proposal_reply"], o["batches_with_a_multi_proposal_reply"], o["batches"], "results/opportunities.csv", f"scope={o['scope']}")
    claim(f"strict minus sequential, correct calls [{o['scope']}]", o["gain_calls"], o["gain_calls"], o["scored_calls"], "results/opportunities.csv", f"scope={o['scope']}")
for r in rd(R / "leave_one_app_out.csv"): claim(f"strict minus sequential without {r['excluded']} (points of N)", r["strict_minus_sequential_points"], r["strict_minus_sequential_calls"], r["N"], "results/leave_one_app_out.csv", f"excluded={r['excluded']}")
for r in rows[:2]: claim(f"{r['policy']} on calls ambiguous for strict: correct / wrong / abstained", f'{r["correct"]} / {r["wrong"]} / {r["threshold_abstention"]}', r["correct"], r["strict_ambiguous"], "results/strict_ambiguous_ranking.csv", f"scope=all, policy={r['policy']}")
with open(cm, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["claim", "value", "numerator", "denominator", "file", "filter"]); w.writeheader(); w.writerows(cl)
print("extra16 ok; opportunities", opp[0]["replies_with_several_proposals"], "of", opp[0]["replies_with_proposals"], "gain", opp[0]["gain_calls"], "losses", len(loss), "contradictions", len(contra))
