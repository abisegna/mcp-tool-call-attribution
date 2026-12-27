"""Phase 12 scoring, arm 12C. score12C.py UNITS_DIR PRED_DIR REFERENCE_CSV OUT_DIR MANIFEST  (labels read only here, after sealing)."""
import collections as C, csv, hashlib, json, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H)); import score12 as S
R, S11, put, CATS, METHODS = S.R, S.S11, S.put, S.CATS, S.METHODS
PARTICIPANT = {"p_context": "participant", "p_copy": "participant", "focal": "focal_client", "o_context": "other_client"}
def main(units_dir, pred_dir, ref, out, manifest):
    units_dir, pred_dir, out = pathlib.Path(units_dir), pathlib.Path(pred_dir), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for line in (pred_dir / "HASHES_predictions.sha256").read_text().splitlines():
        h, n = line.split(); assert hashlib.sha256((pred_dir / n).read_bytes()).hexdigest() == h, n
    TAU = S.threshold(); man = {r["unit"]: r for r in csv.DictReader(open(manifest))}
    pmap = json.loads((pred_dir / "private_map.json").read_text()); lab = {(r["unit"], r["flow_id"]): r for r in csv.DictReader(open(ref))}
    preds = C.defaultdict(dict); comp = {}
    for p in csv.DictReader(open(pred_dir / "predictions.csv")):
        u = pmap[p["batch"]]
        if u in man:
            preds[u, p["call_flow"]][p["method"]] = p
            if p["method"] == "sequential": comp[u, p["call_flow"]] = p["component"]   # fix D9
    calls, tasks, batches = [], [], []
    for uname in sorted(man):
        m = man[uname]; d = units_dir / uname; base = {"unit": uname, "pair": m["pair"], "treatment": m["treatment"], "app": m["app"], "conversation": m["conversation"], "block": m["block"]}
        if not (d / "unit.json").exists(): batches.append({**base, "status": "not_run"}); continue
        u = S11.load_unit(d, m); priv = S11.private_tasks(u); role = {f: p.get("role", "") for f, p in priv.items()}
        log = u["meta"].get("policy_log", {}); win = {role.get(t["flow"], ""): (t["t0"], t["t1"]) for t in u["client"]}
        ov = lambda a, b: a in win and b in win and win[a][0] <= win[b][1] + R.EPS and win[b][0] <= win[a][1] + R.EPS
        ncalls = C.Counter()
        for c in u["calls"]:
            l = lab.get((uname, c["flow"])); refk = l["reference"] if l else "none"; true = l["true_task_flow_id"] if l else ""; P = preds.get((uname, c["flow"]), {})
            row = {**base, "group": comp.get((uname, c["flow"]), ""), "call_flow": c["flow"], "tool": c["name"], "reference": refk, "true_role": role.get(true, "") if true else "", "margin": P.get("rank_sequential", {}).get("margin", "")}
            if refk == "strong":
                ncalls[row["true_role"]] += 1
                for k, meth, thr in (("sequential", "sequential", None), ("rank_forced", "rank_sequential", None), ("rank_calibrated", "rank_sequential", TAU), ("single_call", "single_call", None), ("model_timing", "model_timing", None)):
                    p = P.get(meth); to = ""
                    if p is None: cat = "missing"
                    elif p["decision"] != "assigned": cat = p["decision"]
                    elif thr is not None and not float(p["margin"]) >= thr: cat = "threshold_abstention"
                    else: cat = "correct" if p["task_flow"] == true else "wrong"; to = role.get(p["task_flow"], "?") if cat == "wrong" else ""
                    assert cat in CATS; row[k] = cat; row[k + "_wrong_to"] = to
            calls.append(row)
        for t in u["client"]:
            r = role.get(t["flow"], ""); p = priv.get(t["flow"], {})
            tasks.append({**base, "role": r, "task_flow": t["flow"], "status": p.get("status", ""), "start_s": round(t["t0"] - min(x["t0"] for x in u["client"]), 3), "end_s": round(t["t1"] - min(x["t0"] for x in u["client"]), 3), "scored_calls": ncalls[r]})
        batches.append({**base, "status": u["status"], "started": u["meta"].get("started"), "duration_s": u["meta"].get("duration_s"), "cpu_s": u["meta"].get("cpu_s"), "mem_available_min_gib": u["meta"].get("mem_available_min_gib"),
                        "client_requests": len(u["client"]), "task_errors": sum(t.get("status") != "ok" for t in u["meta"].get("tasks_private", [])), "calls": len(u["calls"]), "received_by_servers": len(u["received"]),
                        "scored_calls": sum(ncalls.values()), "tasks_without_scored_call": sum(ncalls[r] == 0 for r in PARTICIPANT), "groups": len({comp.get((uname, c["flow"])) for c in u["calls"]}),
                        "branch": log.get("branch", ""), "focal_delay_planned": m["focal_delay"], "focal_start_s": round(log.get("focal_start_t", float("nan")), 3), "copy_start_s": round(log.get("copy_start_t", float("nan")), 3),
                        "copy_minus_focal_s": round(log.get("copy_start_t", float("nan")) - log.get("focal_start_t", float("nan")), 3), "first_content_s": round(log.get("first_content_t", float("nan")), 3), "first_content_kind": log.get("first_content_kind", ""),
                        "focal_overlaps_copy": ov("focal", "p_copy"), "focal_overlaps_context": ov("focal", "p_context") or ov("focal", "o_context"), "load_error": u["error"]})
    put(out / "12C_calls.csv", calls); put(out / "12C_tasks.csv", tasks); put(out / "12C_batches.csv", batches)
    Sx = [r for r in calls if r["reference"] == "strong"]; B = {b["unit"]: b for b in batches}
    pairs = sorted({m["pair"] for m in man.values()}); strat = {m["pair"]: (m["app"], m["conversation"]) for m in man.values()}
    prow, summ = [], []
    for p in pairs:
        row = {"pair": p, "app": strat[p][0], "conversation": strat[p][1]}
        for tr in ("control", "adaptive"):
            cs = [r for r in Sx if r["pair"] == p and r["treatment"] == tr]; b = next((x for x in batches if x.get("pair") == p and x["treatment"] == tr), {})
            foc = [r for r in cs if r["true_role"] == "focal"]
            row.update({f"{tr}_status": b.get("status", ""), f"{tr}_branch": b.get("branch", ""), f"{tr}_copy_minus_focal_s": b.get("copy_minus_focal_s", ""), f"{tr}_focal_overlaps_copy": b.get("focal_overlaps_copy", ""),
                        f"{tr}_scored_calls": len(cs), f"{tr}_focal_calls": len(foc), f"{tr}_evaluable": bool(foc) and b.get("status") == "completed"})
            for k in METHODS:
                row[f"{tr}_{k}_focal_correct"] = sum(r[k] == "correct" for r in foc); row[f"{tr}_{k}_focal_wrong"] = sum(r[k] == "wrong" for r in foc)
                row[f"{tr}_{k}_focal_to"] = "|".join(sorted(r[k + "_wrong_to"] for r in foc if r[k] == "wrong"))
                row[f"{tr}_{k}_into_focal_from"] = "|".join(sorted(r["true_role"] for r in cs if r[k] == "wrong" and r[k + "_wrong_to"] == "focal"))
                row[f"{tr}_{k}_correct"] = sum(r[k] == "correct" for r in cs); row[f"{tr}_{k}_wrong"] = sum(r[k] == "wrong" for r in cs)
                row[f"{tr}_{k}_wrong_same_participant"] = sum(r[k] == "wrong" and PARTICIPANT.get(r["true_role"]) == PARTICIPANT.get(r[k + "_wrong_to"]) for r in cs)
        prow.append(row)
    put(out / "12C_pairs.csv", prow)
    def boot(fn, sel):
        cells = C.defaultdict(list)
        for r in sel: cells[r["app"], r["conversation"]].append(r)
        rnd = random.Random(S.BOOT_SEED); v, und = [], 0
        for _ in range(S.NBOOT):
            x = fn([rnd.choice(c) for c in cells.values() for _ in c])
            if x is None: und += 1
            else: v.append(x)
        v.sort(); return (round(v[int(.025 * len(v))], 1), round(v[int(.975 * len(v)) - 1], 1), und) if v else ("NA", "NA", und)
    for scope, sel in [("all", prow), ("focal_overlaps_copy_in_both", [r for r in prow if r["control_focal_overlaps_copy"] is True and r["adaptive_focal_overlaps_copy"] is True])] + [(f"app={a}", [r for r in prow if r["app"] == a]) for a in ("V06", "V07", "V08")] + [(f"conversation={c}", [r for r in prow if r["conversation"] == c]) for c in ("shared", "separate")]:
        for k in METHODS:
            row = {"scope": scope, "method": k, "pairs": len(sel), "pairs_evaluable_both": sum(r["control_evaluable"] and r["adaptive_evaluable"] for r in sel)}
            for tr in ("control", "adaptive"):
                cs = [r for r in Sx if r["treatment"] == tr and r["pair"] in {x["pair"] for x in sel}]; n = C.Counter(r[k] for r in cs); N = len(cs); a = n["correct"] + n["wrong"]
                foc = [r for r in cs if r["true_role"] == "focal"]; bd = len({r["unit"] for r in cs if r[k] in ("correct", "wrong")}); bw = len({r["unit"] for r in cs if r[k] == "wrong"})
                row.update({f"{tr}_N": N, **{f"{tr}_{c}": n[c] for c in CATS}, f"{tr}_coverage_pct": round(100 * a / N, 1) if N else "NA", f"{tr}_risk_pct": round(100 * n["wrong"] / a, 1) if a else "NA",
                            f"{tr}_focal_N": len(foc), f"{tr}_focal_correct": sum(r[k] == "correct" for r in foc), f"{tr}_focal_wrong": sum(r[k] == "wrong" for r in foc),
                            f"{tr}_pairs_focal_call_to_other": sum(r[f"{tr}_{k}_focal_wrong"] > 0 for r in sel), f"{tr}_pairs_other_call_to_focal": sum(bool(r[f"{tr}_{k}_into_focal_from"]) for r in sel),
                            f"{tr}_wrong_same_participant": sum(r[f"{tr}_{k}_wrong_same_participant"] for r in sel), f"{tr}_wrong_between_participants": n["wrong"] - sum(r[f"{tr}_{k}_wrong_same_participant"] for r in sel),
                            f"{tr}_upper95_wrong_batch_pct": round(100 * (1 - 0.05 ** (1 / bd)), 1) if bd and not bw else "NA"})
            def d(rs, what, k=k):
                na = sum(r["adaptive_scored_calls"] for r in rs); nc = sum(r["control_scored_calls"] for r in rs)
                return None if not na or not nc else 100 * sum(r[f"adaptive_{k}_{what}"] for r in rs) / na - 100 * sum(r[f"control_{k}_{what}"] for r in rs) / nc
            def df(rs, what, k=k):
                na = sum(r["adaptive_focal_calls"] for r in rs); nc = sum(r["control_focal_calls"] for r in rs)
                return None if not na or not nc else 100 * sum(r[f"adaptive_{k}_focal_{what}"] for r in rs) / na - 100 * sum(r[f"control_{k}_focal_{what}"] for r in rs) / nc
            for name, f, w in (("correct_all", d, "correct"), ("wrong_all", d, "wrong"), ("correct_focal", df, "correct"), ("wrong_focal", df, "wrong")):
                x = f(sel, w); lo, hi, und = boot(lambda rs: f(rs, w), sel) if sel else ("NA", "NA", 0)
                row.update({f"adaptive_minus_control_{name}_pts": round(x, 1) if x is not None else "NA", f"{name}_lo": lo, f"{name}_hi": hi, f"{name}_undefined_replicates": und})
            summ.append(row)
    put(out / "12C_summary.csv", summ)
    br = C.Counter((b["app"], b["treatment"], b.get("branch", "")) for b in batches)
    put(out / "12C_branches.csv", [{"app": a, "treatment": t, "branch": b, "batches": n} for (a, t, b), n in sorted(br.items())])
    for r in summ:
        if r["scope"] == "all": print({k: r[k] for k in ("method", "control_N", "control_correct", "control_wrong", "adaptive_N", "adaptive_correct", "adaptive_wrong", "control_pairs_focal_call_to_other", "adaptive_pairs_focal_call_to_other", "adaptive_minus_control_correct_all_pts", "correct_all_lo", "correct_all_hi")})
    print(dict(br))
if __name__ == "__main__": main(*sys.argv[1:6])
