"""Arm B descriptive tables per heterogeneity profile and application (no bootstrap; one batch per complete cell).
tables_B.py RESULTS_DIR CATALOGUE WINDOW_ARGS_CSV  -> RESULTS_DIR/profile_methods.csv, profile_tasks.csv, profile_gain.csv"""
import csv, collections, pathlib, sys
R = pathlib.Path(sys.argv[1]); rd = lambda p: list(csv.DictReader(open(p)))
prof = {r["unit"]: r["het_profile"] for r in rd(sys.argv[2])}; W = {(r["unit"], r["call_flow"]): r for r in rd(sys.argv[3])}
C = rd(R / "calls.csv"); T = rd(R / "tasks.csv")
def wa(c, v):
    w = W.get((c["unit"], c["call_flow"]))
    if not w: return "absent"
    d = w[v + "_decision"]; return ("correct" if w[v + "_task_flow"] == c["true_task_flow"] else "wrong") if d == "assigned" else d
for c in C: c["window_args_frozen"] = wa(c, "frozen"); c["window_args_adapted"] = wa(c, "adapted"); c["het"] = prof[c["unit"]]
METH = ["window_args_frozen", "window_args_adapted", "single_call", "sequential", "strict", "echo", "rank_strict_forced", "rank_strict_threshold"]
scopes = [("all", lambda c: True)] + [(h, lambda c, h=h: c["het"] == h) for h in ("H1", "H2", "H3")] + [(f"{h},{a}", lambda c, h=h, a=a: c["het"] == h and c["app"] == a) for h in ("H1", "H2", "H3") for a in ("V06", "V07", "V08")] \
       + [(f"{h},steps={s}", lambda c, h=h, s=s: c["het"] == h and c["steps_requested"] == s) for h in ("H1", "H2", "H3") for s in ("2", "3")] + [(f"{h},tasks={n}", lambda c, h=h, n=n: c["het"] == h and c["tasks"] == n) for h in ("H1", "H2", "H3") for n in ("2", "4")]
rows = []; gain = []
for name, f in scopes:
    A = [c for c in C if f(c)]; S = [c for c in A if c["reference"] == "strong"]; N = len(S); units = {c["unit"] for c in A}
    for m in METH:
        k = collections.Counter(c[m] for c in S); dec = k["correct"] + k["wrong"]
        rows.append(dict(scope=name, method=m, batches=len(units), calls_total=len(A), calls_strong=N, calls_weak_or_none=len(A) - N, correct=k["correct"], wrong=k["wrong"],
                         other=" ".join(f"{a}:{b}" for a, b in sorted(k.items()) if a not in ("correct", "wrong")), coverage_pct=round(100 * dec / N, 1) if N else "NA",
                         correct_pct=round(100 * k["correct"] / N, 1) if N else "NA", risk_pct=round(100 * k["wrong"] / dec, 1) if dec else "undefined",
                         batches_with_decision=len({c["unit"] for c in S if c[m] in ("correct", "wrong")}), batches_with_wrong=len({c["unit"] for c in S if c[m] == "wrong"})))
    n = lambda m: sum(c[m] == "correct" for c in S); amb = [c for c in S if c["strict"] == "ambiguous"]
    gain.append(dict(scope=name, calls_strong=N, strict_correct=n("strict"), sequential_correct=n("sequential"), window_args_adapted_correct=n("window_args_adapted"),
                     strict_minus_sequential_points=round(100 * (n("strict") - n("sequential")) / N, 1) if N else "NA", strict_minus_window_args_points=round(100 * (n("strict") - n("window_args_adapted")) / N, 1) if N else "NA",
                     strict_only=sum(c["strict"] == "correct" and c["window_args_adapted"] != "correct" for c in S), window_args_only=sum(c["window_args_adapted"] == "correct" and c["strict"] != "correct" for c in S),
                     strict_ambiguous=len(amb), forced_added_correct=sum(c["rank_strict_forced"] == "correct" for c in amb), forced_added_wrong=sum(c["rank_strict_forced"] == "wrong" for c in amb),
                     threshold_added_correct=sum(c["rank_strict_threshold"] == "correct" for c in amb), threshold_added_wrong=sum(c["rank_strict_threshold"] == "wrong" for c in amb),
                     threshold_abstentions=sum(c["rank_strict_threshold"] == "threshold_abstention" for c in amb)))
tk = []
for h in ("all", "H1", "H2", "H3"):
    for a in ("all", "V06", "V07", "V08"):
        X = [t for t in T if (h == "all" or prof[t["unit"]] == h) and (a == "all" or t["app"] == a)]
        tk.append(dict(het_profile=h, app=a, requests=len(X), without_calls=sum(t["scored_calls"] in ("0", "") and t["tool_sends"] in ("0", "") for t in X), expected_sequence_realised=sum(t["expected_sequence_realised"] == "True" for t in X),
                       all_calls_correct_strict=sum(t["all_calls_correct_strict"] == "True" for t in X), all_calls_correct_sequential=sum(t["all_calls_correct_sequential"] == "True" for t in X),
                       realised_and_all_correct_strict=sum(t["expected_sequence_realised"] == "True" and t["all_calls_correct_strict"] == "True" for t in X)))
for nm, rr in (("profile_methods.csv", rows), ("profile_gain.csv", gain), ("profile_tasks.csv", tk)):
    with open(R / nm, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
for g in gain[:4]: print(g)
