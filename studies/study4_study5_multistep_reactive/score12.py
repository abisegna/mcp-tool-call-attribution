"""Phase 12 scoring (arm 12B). score12.py UNITS_DIR PRED_DIR REFERENCE_CSV OUT_DIR MANIFEST   (standard library + phase11 helpers, unchanged)
Labels are read here only, after the predictions were sealed (hash checked)."""
import collections as C, csv, hashlib, json, math, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P11 = H.parent / "phase11"
sys.path.insert(0, str(P11)); sys.path.insert(0, str(P11 / "lib"))
import rules as R, score11 as S11
CATS = ("correct", "wrong", "ambiguous", "inapplicable", "inconsistent", "missing", "threshold_abstention")
METHODS = ("sequential", "rank_forced", "rank_calibrated", "single_call", "model_timing")
EXPECT = ["lookup_supplier", "search_products", "lookup_product"]
BOOT_SEED, NBOOT = 12091, 10000
def threshold():
    f = H / "calibration/threshold.json"; assert (H / "calibration/threshold.sha256").read_text().split()[0] == hashlib.sha256(f.read_bytes()).hexdigest()
    t = json.loads(f.read_text())["threshold"]; return float("inf") if t == "Infinity" else float(t)
def put(p, rows, keys=None):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)
def boot(units, strat, fn):
    cells = C.defaultdict(list)
    for u in sorted(units): cells[strat[u]].append(u)
    rnd = random.Random(BOOT_SEED); v, undef = [], 0
    for _ in range(NBOOT):
        x = fn([rnd.choice(c) for c in cells.values() for _ in c])
        if x is None: undef += 1
        else: v.append(x)
    v.sort(); return (round(v[int(.025 * len(v))], 1), round(v[int(.975 * len(v)) - 1], 1), undef) if v else ("NA", "NA", undef)
def pattern(reg, inbound):
    """private hook timeline of one request: M = model request, T = tool send, r = tool result decoded"""
    ev = sorted((float(e["t"]), {"model_send": "M", "tool_send": "T", "response_decoded_by_client": "r"}[e["event"]], e.get("tool", "")) for e in reg
                if e.get("inbound") == inbound and e.get("event") in ("model_send", "tool_send", "response_decoded_by_client"))
    return "".join(k for _, k, _ in ev), [t for _, k, t in ev if k == "T"]
def chained(pat):
    """every pair of consecutive tool sends is separated by a result and then a model request"""
    parts = pat.split("T")[1:-1]
    return all("M" in p[p.find("r") + 1:] if "r" in p else False for p in parts)
def main(units_dir, pred_dir, ref, out, manifest):
    units_dir, pred_dir, out = pathlib.Path(units_dir), pathlib.Path(pred_dir), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for line in (pred_dir / "HASHES_predictions.sha256").read_text().splitlines():
        h, n = line.split(); assert hashlib.sha256((pred_dir / n).read_bytes()).hexdigest() == h, n
    TAU = threshold(); man = {r["unit"]: r for r in csv.DictReader(open(manifest))}
    pmap = json.loads((pred_dir / "private_map.json").read_text())
    lab = {(r["unit"], r["flow_id"]): r for r in csv.DictReader(open(ref))}
    preds = C.defaultdict(dict); comp = {}
    for p in csv.DictReader(open(pred_dir / "predictions.csv")):
        u = pmap[p["batch"]]
        if u in man:
            preds[u, p["call_flow"]][p["method"]] = p
            if p["method"] == "sequential": comp[u, p["call_flow"]] = p["component"]   # fix D9
    calls, tasks, batches, groups, recon = [], [], [], [], []
    strat = {u: (m["app"], m["tasks"], m["steps"]) for u, m in man.items()}
    for uname in sorted(man):
        m = man[uname]; d = units_dir / uname
        if not (d / "unit.json").exists():
            batches.append({"unit": uname, "app": m["app"], "status": "not_run"}); continue
        u = S11.load_unit(d, m); reg, task_of, _, _ = S11.hook(d, u["client"]); priv = S11.private_tasks(u)
        inb_of = {i: inb for inb, i in task_of.items()}
        per_task = C.defaultdict(list)
        for c in u["calls"]:
            l = lab.get((uname, c["flow"])); refk = l["reference"] if l else "none"; true = l["true_task_flow_id"] if l else ""
            P = preds.get((uname, c["flow"]), {})
            def cat(method, thr=None):
                p = P.get(method)
                if p is None: return "missing"
                if p["decision"] != "assigned": return p["decision"]
                if thr is not None and not (float(p["margin"]) >= thr): return "threshold_abstention"
                return "correct" if p["task_flow"] == true else "wrong"
            row = {"unit": uname, "app": m["app"], "tasks": m["tasks"], "steps_requested": m["steps"], "group": comp.get((uname, c["flow"]), ""), "call_flow": c["flow"], "tool": c["name"], "port": c.get("port", ""),
                   "reference": refk, "true_task_flow": true, "margin": P.get("rank_sequential", {}).get("margin", ""), "sequential_note": P.get("sequential", {}).get("note", "")}
            if refk == "strong":
                row.update(sequential=cat("sequential"), rank_forced=cat("rank_sequential"), rank_calibrated=cat("rank_sequential", TAU), single_call=cat("single_call"), model_timing=cat("model_timing"))
                for k in METHODS: assert row[k] in CATS, (k, row[k])
                per_task[true].append(row)
            calls.append(row)
        for i, t in enumerate(u["client"]):
            pat, tools = pattern(reg, inb_of.get(i)) if i in inb_of else ("", [])
            mine = per_task.get(t["flow"], []); steps = int(m["steps"]); pr = priv.get(t["flow"], {})
            realised = len(tools) == steps and tools == EXPECT[:steps] and chained(pat)
            row = {"unit": uname, "app": m["app"], "tasks": m["tasks"], "steps_requested": steps, "task_flow": t["flow"], "task_status": pr.get("status", ""), "hook_identified": i in inb_of,
                   "tool_sends": len(tools), "tools": "|".join(tools), "pattern": pat, "parallel_sends": "TT" in pat.replace("r", ""), "visible_chain": len(tools) >= 2 and chained(pat),
                   "expected_sequence_realised": realised, "scored_calls": len(mine), "reference_complete": len(mine) == len(tools)}
            for k in METHODS:
                row[f"all_calls_correct_{k}"] = bool(mine) and len(mine) == len(tools) and all(r[k] == "correct" for r in mine)
                row[f"any_wrong_{k}"] = any(r[k] == "wrong" for r in mine)
            tasks.append(row)
        by_port = C.Counter(c.get("port") for c in u["calls"]); rec = C.Counter(r["register"] for r in u["received"])
        recon.append({"unit": uname, "app": m["app"], "received_by_servers": len(u["received"]), "received_per_register": json.dumps(rec), "captured_and_loaded": len(u["calls"]), "loaded_per_port": json.dumps(by_port),
                      "predicted": sum(1 for c in u["calls"] if (uname, c["flow"]) in preds), **C.Counter("ref_" + (lab.get((uname, c["flow"])) or {"reference": "none"})["reference"] for c in u["calls"])})
        gs = C.defaultdict(list)
        for r in calls:
            if r["unit"] == uname: gs[r["group"]].append(r)
        for g, rs in gs.items(): groups.append({"unit": uname, "app": m["app"], "group": g, "calls": len(rs), "scored": sum(r["reference"] == "strong" for r in rs), "sequential_note": rs[0]["sequential_note"], **{f"{k}_{c}": sum(r.get(k) == c for r in rs) for k in ("sequential", "rank_calibrated") for c in ("correct", "wrong")}})
        meta = u["meta"]
        batches.append({"unit": uname, "app": m["app"], "tasks": m["tasks"], "steps_requested": m["steps"], "formulation": m["formulation"], "seed": m["seed"], "product": m["product"], "status": u["status"], "started": meta.get("started"), "duration_s": meta.get("duration_s"),
                        "cpu_s": meta.get("cpu_s"), "mem_available_min_gib": meta.get("mem_available_min_gib"), "disk_free_gib": meta.get("disk_free_gib"), "task_errors": sum(t.get("status") != "ok" for t in meta.get("tasks_private", [])),
                        "calls": len(u["calls"]), "scored_calls": sum(r["unit"] == uname and r["reference"] == "strong" for r in calls), "groups": len(gs),
                        "model_exchanges_with_parallel_proposals": sum(len(x["emitted"]) > 1 for x in u["models"]), "load_error": u["error"]})
    put(out / "12B_calls.csv", calls); put(out / "12B_tasks.csv", tasks); put(out / "12B_batches.csv", batches); put(out / "12B_groups.csv", groups); put(out / "12B_reconciliation.csv", recon)
    S = [r for r in calls if r["reference"] == "strong"]
    scopes = [("all", lambda r: True)] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")] + [(f"tasks={n}", lambda r, n=n: r["tasks"] == n) for n in ("2", "4")] + [(f"steps={s}", lambda r, s=s: r["steps_requested"] == s) for s in ("2", "3")]
    rules, paired = [], []
    for name, f in scopes:
        sub = [r for r in S if f(r)]
        if not sub: continue
        per = C.defaultdict(list)
        for r in sub: per[r["unit"]].append(r)
        N = len(sub)
        for k in METHODS:
            n = C.Counter(r[k] for r in sub); assert sum(n.values()) == N; a = n["correct"] + n["wrong"]
            pc = lambda us, k=k: 100 * sum(r[k] == "correct" for u in us for r in per[u]) / sum(len(per[u]) for u in us)
            lo, hi, _ = boot(per, strat, pc); bd = sum(any(r[k] in ("correct", "wrong") for r in v) for v in per.values()); bw = sum(any(r[k] == "wrong" for r in v) for v in per.values())
            ex = [r for r in sub if r[k] in ("correct", "wrong") and r["sequential"] not in ("correct", "wrong")]
            rules.append({"scope": name, "method": k, "batches": len(per), "N": N, **{c: n[c] for c in CATS}, "coverage_pct": round(100 * a / N, 1), "correct_pct": round(100 * n["correct"] / N, 1), "correct_lo": lo, "correct_hi": hi,
                          "wrong_pct": round(100 * n["wrong"] / N, 1), "risk_pct": round(100 * n["wrong"] / a, 1) if a else "NA", "extra_over_consensus_correct": sum(r[k] == "correct" for r in ex), "extra_over_consensus_wrong": sum(r[k] == "wrong" for r in ex),
                          "extra_risk_pct": round(100 * sum(r[k] == "wrong" for r in ex) / len(ex), 1) if ex else "NA", "common_links_agree": all(r[k] == r["sequential"] for r in sub if r["sequential"] in ("correct", "wrong") and r[k] in ("correct", "wrong")),
                          "batches_deciding": bd, "batches_with_wrong": bw, "upper95_wrong_batch_pct": round(100 * (1 - 0.05 ** (1 / bd)), 1) if bd and not bw else "NA"})
            if k != "sequential":
                d = lambda us, c, k=k: 100 * sum((r["sequential"] == c) - (r[k] == c) for u in us for r in per[u]) / sum(len(per[u]) for u in us)
                l1, h1, _ = boot(per, strat, lambda us: d(us, "correct")); l2, h2, _ = boot(per, strat, lambda us: d(us, "wrong"))
                paired.append({"scope": name, "a": "sequential", "b": k, "N": N, "diff_correct_pts": round(d(list(per), "correct"), 1), "c_lo": l1, "c_hi": h1, "diff_wrong_pts": round(d(list(per), "wrong"), 1), "w_lo": l2, "w_hi": h2})
    put(out / "12B_rules.csv", rules); put(out / "12B_paired.csv", paired)
    beh = []
    for name, f in [("all", lambda r: True)] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")] + [(f"steps={s}", lambda r, s=s: str(r["steps_requested"]) == s) for s in ("2", "3")]:
        ts = [t for t in tasks if f(t)]
        if not ts: continue
        row = {"scope": name, "planned_tasks": sum(int(m["tasks"]) for m in man.values() if f({"app": m["app"], "steps_requested": m["steps"]})), "observed_tasks": len(ts), **{f"tasks_with_{k}_calls": sum((t["tool_sends"] if t["tool_sends"] < 4 else 4) == k for t in ts) for k in range(5)},
               "tasks_with_parallel_sends": sum(t["parallel_sends"] for t in ts), "tasks_with_visible_chain": sum(t["visible_chain"] for t in ts), "expected_sequence_realised": sum(t["expected_sequence_realised"] for t in ts),
               "reference_incomplete": sum(not t["reference_complete"] for t in ts), "task_errors": sum(t["task_status"] != "ok" for t in ts)}
        for k in METHODS:
            row[f"realised_and_all_correct_{k}"] = sum(t["expected_sequence_realised"] and t[f"all_calls_correct_{k}"] for t in ts)
            row[f"all_observed_calls_correct_{k}"] = sum(t[f"all_calls_correct_{k}"] for t in ts)
        beh.append(row)
    put(out / "12B_behaviour.csv", beh)
    err = [r for r in S if any(r[k] == "wrong" for k in METHODS) or (r["sequential"] in ("correct", "wrong")) != (r["rank_calibrated"] in ("correct", "wrong"))]
    put(out / "12B_wrong_or_discordant.csv", err or [{"unit": ""}])
    for r in rules:
        if r["scope"] == "all": print({k: r[k] for k in ("method", "N", *CATS)})
    for r in paired:
        if r["scope"] == "all": print(r)
    print(beh[0] if beh else "")
if __name__ == "__main__": main(*sys.argv[1:6])
