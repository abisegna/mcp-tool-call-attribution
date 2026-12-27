"""Phase 13 scoring (retrospective). score13.py PRED_DIR OUT_DIR   - labels are opened here only, after the predictions were sealed."""
import collections as C, csv, hashlib, json, math, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P12 = H.parent / "phase12"
rd = lambda p: list(csv.DictReader(open(p)))
CATS = ("correct", "wrong", "ambiguous", "inapplicable", "inconsistent", "missing", "threshold_abstention")
OLD = ("sequential", "rank_forced", "rank_calibrated", "single_call", "model_timing")
NEW = ("mpc_all", "rank_mpc_all_forced", "rank_mpc_all_calibrated", "mpc_echo", "rank_mpc_echo_forced", "rank_mpc_echo_calibrated")
SEED, NB = 13091, 10000
def put(p, rows, keys=None):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
def threshold():
    f = P12 / "calibration/threshold.json"; assert (P12 / "calibration/threshold.sha256").read_text().split()[0] == hashlib.sha256(f.read_bytes()).hexdigest()
    return float(json.loads(f.read_text())["threshold"])
def main(pred, out):
    pred, out = pathlib.Path(pred), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for line in (pred / "HASHES_predictions.sha256").read_text().splitlines():
        h, n = line.split(); assert hashlib.sha256((pred / n).read_bytes()).hexdigest() == h, n
    TAU = threshold(); pmap = json.loads((pred / "private_map.json").read_text())
    man = {r["unit"]: r for r in rd(P12 / "manifest12B.csv")}
    old = {(r["unit"], r["call_flow"]): r for r in rd(P12 / "results/12B_calls.csv")}                      # Phase 12 call table (labels + historical outcomes)
    P = C.defaultdict(dict)
    for r in rd(pred / "predictions.csv"): P[pmap[r["batch"]], r["call_flow"]][r["method"]] = r
    assert set(P) == set(old), "call sets differ"
    calls = []
    for key in sorted(old):
        o = old[key]; p = P[key]; m = man[key[0]]; true = o["true_task_flow"]; strong = o["reference"] == "strong"
        def cat(meth, thr=None):
            r = p[meth]
            if r["decision"] != "assigned": return r["decision"]
            if thr is not None and not float(r["margin"]) >= thr: return "threshold_abstention"
            return "correct" if r["task_flow"] == true else "wrong"
        row = {"unit": key[0], "call_flow": key[1], "app": m["app"], "tasks": m["tasks"], "steps_requested": m["steps"], "tool": o["tool"], "reference": o["reference"], "true_task_flow": true,
               "cohort_279": strong and o["sequential"] == "inapplicable", "group": p["mpc_all"]["component"]}
        for k in OLD: row["old_" + k] = o.get(k, "") if strong else ""
        if strong:
            assert cat("sequential_hist") == o["sequential"] and cat("rank_hist") == o["rank_forced"] and cat("rank_hist", TAU) == o["rank_calibrated"], key      # parity with Phase 12
            for v in ("all", "echo"):
                row[f"mpc_{v}"] = cat(f"mpc_{v}"); row[f"rank_mpc_{v}_forced"] = cat(f"rank_mpc_{v}"); row[f"rank_mpc_{v}_calibrated"] = cat(f"rank_mpc_{v}", TAU)
                c = p[f"mpc_{v}"]; row[f"mpc_{v}_true_in_candidates"] = (true in c["candidates"].split("|")) if c["decision"] in ("assigned", "ambiguous") else ""
            for k in NEW: assert row[k] in CATS, (k, row[k])
        for v in ("all", "echo"):
            c = p[f"mpc_{v}"]; row.update({f"mpc_{v}_decision": c["decision"], f"mpc_{v}_reason": c["note"], f"mpc_{v}_path": c["path"], f"mpc_{v}_supported_slots": c["supported_slots"],
                                           f"mpc_{v}_slot_turn_sizes": c["slot_turn_sizes"], f"mpc_{v}_margin": p[f"rank_mpc_{v}"]["margin"]})
            if strong:
                a, b = row["old_sequential"], row[f"mpc_{v}"]
                row[f"transition_{v}"] = "kept_correct" if (a, b) == ("correct", "correct") else "gained_correct" if b == "correct" else "gained_wrong" if b == "wrong" and a != "wrong" else "lost_correct" if a == "correct" else f"{a}->{b}"
        s = row["mpc_echo_slot_turn_sizes"]                                                                     # label-free link of a call to multi-proposal replies (echo variant slots)
        row["multi_proposal_link"] = "" if not s else "direct" if all(int(x) > 1 for x in s.split("|")) else "other_turn_of_group" if all(int(x) == 1 for x in s.split("|")) else "indeterminate"
        calls.append(row)
    put(out / "call_transitions.csv", calls)
    S = [r for r in calls if r["reference"] == "strong"]; K = [r for r in S if r["cohort_279"]]
    strat = {u: (m["app"], m["tasks"], m["steps"]) for u, m in man.items()}; cells = C.defaultdict(list)
    for u in sorted(man): cells[strat[u]].append(u)
    per = C.defaultdict(list)
    for r in S: per[r["unit"]].append(r)
    rnd = random.Random(SEED); draws = [[rnd.choice(c) for c in cells.values() for _ in c] for _ in range(NB)]
    def ci(fn):
        v, und = [], 0
        for d in draws:
            x = fn([r for u in d for r in per[u]])
            if x is None: und += 1
            else: v.append(x)
        v.sort(); return (round(v[int(.025 * len(v))], 1), round(v[int(.975 * len(v)) - 1], 1), und) if v else ("NA", "NA", und)
    share = lambda rows, k, c: None if not rows else 100 * sum(r[k] == c for r in rows) / len(rows)
    methods = ["old_" + k for k in OLD] + list(NEW); comp, inter = [], []
    scopes = [("all_468", lambda r: True), ("cohort_279", lambda r: r["cohort_279"])] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")] + \
             [(f"cohort_279,app={a}", lambda r, a=a: r["cohort_279"] and r["app"] == a) for a in ("V06", "V07", "V08")] + [(f"tasks={n}", lambda r, n=n: r["tasks"] == n) for n in ("2", "4")] + \
             [(f"steps={s}", lambda r, s=s: r["steps_requested"] == s) for s in ("2", "3")] + [(f"link={l}", lambda r, l=l: r["cohort_279"] and r["multi_proposal_link"] == l) for l in ("direct", "other_turn_of_group", "indeterminate", "")]
    for name, f in scopes:
        sub = [r for r in S if f(r)]; N = len(sub)
        for k in methods:
            n = C.Counter(r[k] for r in sub); a = n["correct"] + n["wrong"]; base = "old_sequential" if k.startswith("old_") else "mpc_all" if "_all" in k else "mpc_echo"
            ex = [r for r in sub if r[k] in ("correct", "wrong") and r[base] not in ("correct", "wrong")]
            bd = len({r["unit"] for r in sub if r[k] in ("correct", "wrong")}); bw = len({r["unit"] for r in sub if r[k] == "wrong"})
            lo, hi, und = ci(lambda rows, k=k: share([r for r in rows if f(r)], k, "correct")) if N else ("NA", "NA", 0)
            comp.append({"cohort": name, "method": k, "batches_with_calls": len({r["unit"] for r in sub}), "tasks_with_calls": len({(r["unit"], r["true_task_flow"]) for r in sub}), "N": N, **{c: n[c] for c in CATS},
                         "coverage_pct": round(100 * a / N, 1) if N else "NA", "correct_pct": round(100 * n["correct"] / N, 1) if N else "NA", "correct_lo": lo, "correct_hi": hi, "undefined_replicates": und,
                         "wrong_pct": round(100 * n["wrong"] / N, 1) if N else "NA", "risk_pct": round(100 * n["wrong"] / a, 1) if a else "NA", "consensus_of_same_histories": base,
                         "extra_over_consensus_correct": sum(r[k] == "correct" for r in ex), "extra_over_consensus_wrong": sum(r[k] == "wrong" for r in ex),
                         "common_links_agree": all(r[k] == r[base] for r in sub if r[base] in ("correct", "wrong") and r[k] in ("correct", "wrong")),
                         "batches_deciding": bd, "batches_with_wrong": bw, "upper95_wrong_batch_pct": round(100 * (1 - 0.05 ** (1 / bd)), 1) if bd and not bw else "NA"})
    put(out / "ranking_comparison.csv", comp)
    for name, f in scopes[:2]:
        for a, b in (("mpc_all", "old_sequential"), ("mpc_echo", "old_sequential"), ("mpc_echo", "mpc_all"), ("rank_mpc_all_forced", "mpc_all"), ("rank_mpc_all_calibrated", "mpc_all"), ("rank_mpc_echo_forced", "mpc_echo"),
                     ("rank_mpc_echo_calibrated", "mpc_echo"), ("mpc_all", "old_rank_forced"), ("mpc_echo", "old_rank_forced")):
            for c in ("correct", "wrong"):
                d = lambda rows: None if not [r for r in rows if f(r)] else share([r for r in rows if f(r)], a, c) - share([r for r in rows if f(r)], b, c)
                lo, hi, und = ci(d); inter.append({"cohort": name, "a": a, "b": b, "quantity": f"{c}/N difference (points)", "N": sum(1 for r in S if f(r)), "estimate": round(d(S), 1), "lo": lo, "hi": hi, "undefined_replicates": und, "seed": SEED, "resamples": NB})
    put(out / "paired_intervals.csv", inter)
    # tasks: Phase 12 definitions unchanged
    T = rd(P12 / "results/12B_tasks.csv"); by_task = C.defaultdict(list)
    for r in S: by_task[r["unit"], r["true_task_flow"]].append(r)
    def struct(pat):
        """private hook timeline of the task: M model request, T tool send, r result decoded (Phase 12 definition)."""
        if "TT" in pat: return "joint_overlapping_sends"                 # a second send before the first result was decoded
        if "TT" in pat.replace("r", ""): return "joint_serial_sends"     # consecutive sends with no model request in between
        return "one_call_per_model_turn"
    tasks = []
    for t in T:
        mine = by_task.get((t["unit"], t["task_flow"]), []); complete = t["reference_complete"] == "True" and len(mine) == int(t["tool_sends"]) and bool(mine)
        row = {"unit": t["unit"], "app": t["app"], "tasks": t["tasks"], "steps_requested": t["steps_requested"], "task_flow": t["task_flow"], "tool_sends": t["tool_sends"], "pattern": t["pattern"], "observed_structure": struct(t["pattern"]),
               "expected_sequence_realised": t["expected_sequence_realised"], "reference_complete": t["reference_complete"], "scored_calls": len(mine)}
        for k in ("old_sequential", "mpc_all", "mpc_echo", "rank_mpc_all_calibrated", "rank_mpc_echo_calibrated", "rank_mpc_all_forced", "rank_mpc_echo_forced"):
            row[f"all_calls_correct_{k}"] = complete and all(r[k] == "correct" for r in mine); row[f"any_wrong_{k}"] = any(r[k] == "wrong" for r in mine)
        tasks.append(row)
    put(out / "task_summary.csv", tasks)
    ts = []
    for name, f in [("all", lambda t: True)] + [(f"app={a}", lambda t, a=a: t["app"] == a) for a in ("V06", "V07", "V08")] + [(f"structure={s}", lambda t, s=s: t["observed_structure"] == s) for s in ("one_call_per_model_turn", "joint_serial_sends", "joint_overlapping_sends")]:
        sub = [t for t in tasks if f(t)]; row = {"scope": name, "tasks": len(sub), "tasks_with_2_or_more_calls": sum(int(t["tool_sends"]) >= 2 for t in sub), "expected_sequence_realised": sum(t["expected_sequence_realised"] == "True" for t in sub)}
        for k in ("old_sequential", "mpc_all", "mpc_echo", "rank_mpc_all_calibrated", "rank_mpc_echo_calibrated", "rank_mpc_all_forced", "rank_mpc_echo_forced"):
            row[f"realised_and_all_correct_{k}"] = sum(t["expected_sequence_realised"] == "True" and t[f"all_calls_correct_{k}"] for t in sub); row[f"all_calls_correct_{k}"] = sum(t[f"all_calls_correct_{k}"] for t in sub)
            row[f"tasks_with_wrong_link_{k}"] = sum(t[f"any_wrong_{k}"] for t in sub)
        ts.append(row)
    put(out / "task_totals.csv", ts)
    # transitions, slot uniqueness, groups, audit
    tr = []
    for v in ("all", "echo"):
        for (a, b), n in sorted(C.Counter((r["old_sequential"], r[f"mpc_{v}"]) for r in S).items()): tr.append({"variant": v, "old_sequential": a, "new": b, "calls": n})
        for (a, b, w), n in sorted(C.Counter((r["mpc_" + v], r[f"mpc_{v}_reason"], r["app"]) for r in K).items()): tr.append({"variant": v, "old_sequential": "inapplicable (cohort 279) by app", "new": f"{a} {b} {w}".strip(), "calls": n})
    put(out / "transition_matrix.csv", tr)
    su = []
    for v in ("all", "echo"):
        for name, sub in (("all_468", S), ("cohort_279", K)):
            a = [r for r in sub if r[f"mpc_{v}"] in ("correct", "wrong")]; multi = [r for r in a if r[f"mpc_{v}_supported_slots"] not in ("", "1")]
            su.append({"variant": v, "cohort": name, "assigned": len(a), "slot_unique": len(a) - len(multi), "task_unique_slot_not_unique": len(multi), "of_which_correct": sum(r[f"mpc_{v}"] == "correct" for r in multi),
                       "share_pct": round(100 * len(multi) / len(a), 1) if a else "NA"})
    put(out / "slot_uniqueness.csv", su)
    G = rd(pred / "group_diagnostics_blind.csv"); gk = C.defaultdict(list)
    for r in calls: gk[r["unit"], r["group"]].append(r)
    for g in G:
        g["unit"] = pmap[g.pop("batch")]; rs = gk.get((g["unit"], g["component"]), [])
        g.update({"scored_calls": sum(r["reference"] == "strong" for r in rs), "cohort_279_calls": sum(bool(r["cohort_279"]) for r in rs), **{f"{k}_{c}": sum(r.get(k) == c for r in rs) for k in ("old_sequential", "mpc_all", "mpc_echo") for c in ("correct", "wrong", "ambiguous")}})
    put(out / "group_diagnostics.csv", sorted(G, key=lambda g: (g["unit"], g["component"])))
    aud = []
    for r in S:
        for v in ("all", "echo"):
            kind = "new_wrong_link" if r[f"mpc_{v}"] == "wrong" else "regression" if r["old_sequential"] == "correct" and r[f"mpc_{v}"] != "correct" else "true_task_excluded_from_candidates" if r[f"mpc_{v}_true_in_candidates"] is False else ""
            if kind: aud.append({"variant": v, "kind": kind, "unit": r["unit"], "call_flow": r["call_flow"], "app": r["app"], "old_sequential": r["old_sequential"], "new": r[f"mpc_{v}"], "reason": r[f"mpc_{v}_reason"], "first_excluding_constraint": "to be localised by audit13.py"})
    put(out / "error_audit.csv", aud, ["variant", "kind", "unit", "call_flow", "app", "old_sequential", "new", "reason", "first_excluding_constraint"])
    def curve(k, rows):
        rk = [(float(r[f"mpc_{k}_margin"]), r[f"rank_mpc_{k}_forced"] == "correct") for r in rows if r[f"rank_mpc_{k}_forced"] in ("correct", "wrong")]; N = len(rows); o = []
        for t in ["forced"] + sorted({m for m, _ in rk if math.isfinite(m)}) + [math.inf]:
            x = [ok for m, ok in rk if t == "forced" or m >= t]; o.append({"histories": k, "threshold": t if t == "forced" else repr(t), "N": N, "assigned": len(x), "correct": sum(x), "wrong": len(x) - sum(x),
                "coverage_pct": round(100 * len(x) / N, 2), "risk_pct": round(100 * (len(x) - sum(x)) / len(x), 3) if x else "NA", "is_consensus": t == math.inf, "is_transferred_threshold": False})
        i = next(j for j, z in enumerate(o) if z["threshold"] != "forced" and float(z["threshold"]) >= TAU); o[i]["is_transferred_threshold"] = True
        return o
    put(out / "coverage_risk_curve.csv", curve("all", S) + curve("echo", S))
    for r in comp:
        if r["cohort"] in ("all_468", "cohort_279"): print(r["cohort"], r["method"], r["N"], {c: r[c] for c in CATS if r[c]})
    print("audit rows", C.Counter((a["variant"], a["kind"]) for a in aud)); print(ts[0])
if __name__ == "__main__": main(*sys.argv[1:3])
