"""Phase 14 scoring. score14.py UNITS_DIR PRED_DIR REFERENCE_CSV OUT_DIR MANIFEST  - labels and private records are opened here only,
after the hashes of the sealed predictions are verified."""
import ast, collections as C, csv, hashlib, json, math, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent
sys.path.insert(0, str(H / "lib")); import rules as R
sys.path.insert(1, str(X / "study3_sequential")); import score11 as S11            # unit loading and private hook helpers of Phase 11, unchanged
CATS = ("correct", "wrong", "ambiguous", "threshold_abstention", "inapplicable", "missing", "inconsistent", "failure")
BASE = {"sequential": "sequential_hist", "strict": "mpc_all", "echo": "mpc_echo"}; RANK = {"sequential": "rank_hist", "strict": "rank_mpc_all", "echo": "rank_mpc_echo"}
METHODS = ["sequential", "strict", "echo"] + [f"rank_{k}_{p}" for k in BASE for p in ("forced", "threshold")] + ["single_call", "model_timing"]
EXPECT = ["lookup_supplier", "search_products", "lookup_product"]; SEED, NB = int(__import__("os").environ["RS_SEED"]), 10000   # bootstrap seed supplied per arm
rd = lambda p: list(csv.DictReader(open(p)))
def put(p, rows, keys=None):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or list(dict.fromkeys(k for r in rows for k in r)) or ["empty"]); w.writeheader(); w.writerows(rows)
def threshold():
    f = X / "study4_study5_multistep_reactive/calibration/threshold.json"; assert (X / "study4_study5_multistep_reactive/calibration/threshold.sha256").read_text().split()[0] == hashlib.sha256(f.read_bytes()).hexdigest()
    return float(json.loads(f.read_text())["threshold"])
def pattern(reg, inbound):
    ev = sorted((float(e["t"]), {"model_send": "M", "tool_send": "T", "response_decoded_by_client": "r"}[e["event"]], e.get("tool", "")) for e in reg if e.get("inbound") == inbound and e.get("event") in ("model_send", "tool_send", "response_decoded_by_client"))
    return "".join(k for _, k, _ in ev), [t for _, k, t in ev if k == "T"]
def chained(pat):
    return all(("r" in p) and "M" in p[p.find("r") + 1:] for p in pat.split("T")[1:-1])
def struct(pat):
    return "joint_overlapping_sends" if "TT" in pat else "joint_serial_sends" if "TT" in pat.replace("r", "") else "one_call_per_model_turn"
def main(units_dir, pred_dir, ref, out, manifest):
    units_dir, pred, out = pathlib.Path(units_dir), pathlib.Path(pred_dir), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    for line in (pred / "HASHES_predictions.sha256").read_text().splitlines():
        h, n = line.split(); assert hashlib.sha256((pred / n).read_bytes()).hexdigest() == h, n
    TAU = threshold(); man = {r["unit"]: r for r in rd(manifest)}; pmap = json.loads((pred / "private_map.json").read_text()); inv = {v: k for k, v in pmap.items()}
    lab = {(r["unit"], r["flow_id"]): r for r in rd(ref)}; P = C.defaultdict(dict)
    for r in rd(pred / "predictions.csv"): P[pmap[r["batch"]], r["call_flow"]][r["method"]] = r
    turns_b = C.defaultdict(list)
    for t in rd(pred / "turns_blind.csv"): turns_b[pmap[t["batch"]]].append(t)
    calls, tasks, batches, turns, audit, recon = [], [], [], [], [], []
    for uname in sorted(man):
        m = man[uname]; d = units_dir / uname
        if not (d / "unit.json").exists(): batches.append({"unit": uname, "app": m["app"], "status": "not_run"}); continue
        u = S11.load_unit(d, m); reg, task_of, model_owner, _ = S11.hook(d, u["client"]); priv = S11.private_tasks(u); inb_of = {i: inb for inb, i in task_of.items()}
        per_task = C.defaultdict(list); n0 = len(calls)
        for c in u["calls"]:
            l = lab.get((uname, c["flow"])); refk = l["reference"] if l else "none"; true = l["true_task_flow_id"] if l else ""; p = P.get((uname, c["flow"]), {})
            def cat(meth, thr=None):
                r = p.get(meth)
                if r is None: return "failure"
                if r["decision"] != "assigned": return r["decision"]
                if thr is not None and not float(r["margin"]) >= thr: return "threshold_abstention"
                return "correct" if r["task_flow"] == true else "wrong"
            row = {"unit": uname, "app": m["app"], "tasks": m["tasks"], "steps_requested": m["steps"], "block": m["block"], "call_flow": c["flow"], "tool": c["name"], "port": c.get("port", ""), "reference": refk, "true_task_flow": true,
                   "group": p.get("sequential_hist", {}).get("component", "")}
            for k in BASE:
                b = p.get(BASE[k], {}); row.update({f"{k}_decision": b.get("decision", ""), f"{k}_reason": b.get("note", ""), f"{k}_supported_slots": b.get("supported_slots", ""), f"{k}_margin": p.get(RANK[k], {}).get("margin", ""),
                                                    f"{k}_assigned_task": b.get("task_flow", "")})
            if refk == "strong":
                for k in BASE:
                    row[k] = cat(BASE[k]); row[f"rank_{k}_forced"] = cat(RANK[k]); row[f"rank_{k}_threshold"] = cat(RANK[k], TAU)
                    b = p.get(BASE[k], {}); row[f"{k}_true_in_candidates"] = (true in b.get("candidates", "").split("|")) if b.get("decision") in ("assigned", "ambiguous") else ""
                row["single_call"] = cat("single_call"); row["model_timing"] = cat("model_timing")
                for k in METHODS: assert row[k] in CATS, (k, row[k])
                per_task[true].append(row)
            row["cohort_sequential_inapplicable_multi"] = refk == "strong" and row["sequential_decision"] == "inapplicable" and row["sequential_reason"] == "parallel_proposals"
            row["cohort_echo_only_applicable"] = refk == "strong" and row["strict_decision"] == "inapplicable" and row["echo_decision"] != "inapplicable"
            calls.append(row)
        sends_by_task = C.defaultdict(list)
        for e in reg:
            if e.get("event") == "tool_send" and e.get("inbound") in task_of:
                try: a = ast.literal_eval(e.get("args", "None"))
                except (ValueError, SyntaxError): a = e.get("args")
                sends_by_task[task_of[e["inbound"]]].append((e.get("tool", ""), json.dumps(a, sort_keys=True)))
        for i, t in enumerate(u["client"]):
            pat, tools = pattern(reg, inb_of.get(i)) if i in inb_of else ("", []); mine = per_task.get(t["flow"], []); steps = int(m["steps"])
            row = {"unit": uname, "app": m["app"], "tasks": m["tasks"], "steps_requested": steps, "task_flow": t["flow"], "task_status": priv.get(t["flow"], {}).get("status", ""), "hook_identified": i in inb_of, "tool_sends": len(tools),
                   "tools": "|".join(tools), "pattern": pat, "observed_structure": struct(pat) if tools else "no_call", "visible_chain": len(tools) >= 2 and chained(pat),
                   "expected_sequence_realised": len(tools) == steps and tools == EXPECT[:steps] and chained(pat), "scored_calls": len(mine), "reference_complete": len(mine) == len(tools)}
            for k in METHODS:
                row[f"all_calls_correct_{k}"] = bool(mine) and len(mine) == len(tools) and all(r[k] == "correct" for r in mine); row[f"any_wrong_{k}"] = any(r[k] == "wrong" for r in mine)
            tasks.append(row)
        # turns and echo audit (private evidence: hook sends per request, independent of the echoed text)
        raw = {r["flow_id"]: r for r in R.J(d / "raw_B.jsonl") if "flow_id" in r}; flows = [t["flow"] for t in u["client"]]
        ret_by_task = C.defaultdict(list); tb = turns_b.get(uname, [])
        for t in tb:
            em, _ = R.model_content(raw[t["reply_flow"]]); owner = model_owner.get(t["reply_flow"]); pos = [int(x) for x in t["returned_positions"].split("|") if x != ""]
            t["_em"], t["_owner"] = em, owner
            if owner is not None: ret_by_task[owner] += [(em[j][1], json.dumps(em[j][2], sort_keys=True)) for j in pos]
        for t in tb:
            em, owner = t.pop("_em"), t.pop("_owner"); row = {**{k: v for k, v in t.items() if k != "batch"}, "unit": uname, "owner_task_flow": flows[owner] if owner is not None else "", "owner_known": owner is not None}
            turns.append(row)
            if t["return_type"] != "partial": continue
            om = [int(x) for x in t["omitted_positions"].split("|") if x != ""]
            if owner is None: verdict = ["indeterminate_owner_unknown"] * len(om)
            else:
                extra = C.Counter(sends_by_task[owner]);
                for name, a in ret_by_task[owner]:
                    key = next((s for s in extra if name.endswith(s[0]) and s[1] == a and extra[s] > 0), None)
                    if key: extra[key] -= 1
                left = +extra; verdict = []
                for j in om:
                    key = next((s for s in left if em[j][1].endswith(s[0]) and s[1] == json.dumps(em[j][2], sort_keys=True) and left[s] > 0), None)
                    verdict.append("sent_despite_omission" if key else "not_sent")
                    if key: left[key] -= 1
                if sum(left.values()) and "sent_despite_omission" not in verdict: verdict = [v + "(unexplained_extra_send_in_task)" for v in verdict]
            for j, v in zip(om, verdict):
                audit.append({"unit": uname, "app": m["app"], "reply_flow": t["reply_flow"], "owner_task_flow": row["owner_task_flow"], "proposals": t["proposals"], "returned": t["returned"], "echo_matches_return": t["echo_matches_return"],
                              "omitted_position": j, "omitted_tool": em[j][1], "omitted_arguments": json.dumps(em[j][2], sort_keys=True), "private_verdict": v,
                              "task_hook_sends": len(sends_by_task[owner]) if owner is not None else "", "task_returned_proposals": len(ret_by_task[owner]) if owner is not None else ""})
        mine = calls[n0:]; by_port = C.Counter(str(c.get("port")) for c in u["calls"]); rec = C.Counter(r["register"] for r in u["received"]); meta = u["meta"]
        recon.append({"unit": uname, "app": m["app"], "received_by_servers": len(u["received"]), "received_per_register": json.dumps(rec, sort_keys=True), "captured_and_loaded": len(u["calls"]), "loaded_per_port": json.dumps(by_port, sort_keys=True),
                      "duplicate_call_flows": len(u["calls"]) - len({c["flow"] for c in u["calls"]}), "predicted": sum(1 for c in u["calls"] if (uname, c["flow"]) in P), **{f"ref_{k}": sum(r["reference"] == k for r in mine) for k in ("strong", "weak", "conflict", "none")}})
        batches.append({"unit": uname, "app": m["app"], "tasks": m["tasks"], "steps_requested": m["steps"], "block": m["block"], "formulation": m["formulation"], "seed": m["seed"], "product": m["product"], "planned_order": m["order"], "status": u["status"],
                        "started_utc": meta.get("started"), "finished_utc": meta.get("finished"), "duration_s": meta.get("duration_s"), "cpu_s": meta.get("cpu_s"), "mem_available_min_gib": meta.get("mem_available_min_gib"), "disk_free_gib": meta.get("disk_free_gib"),
                        "client_requests": len(u["client"]), "task_errors": sum(t.get("status") != "ok" for t in meta.get("tasks_private", [])), "calls": len(u["calls"]), "scored_calls": sum(r["reference"] == "strong" for r in mine),
                        "groups": len({r["group"] for r in mine}), "load_error": u["error"]})
    put(out / "calls.csv", calls); put(out / "tasks.csv", tasks); put(out / "batches.csv", batches); put(out / "turns.csv", turns); put(out / "echo_audit.csv", audit); put(out / "reconciliation.csv", recon)
    G = rd(pred / "group_diagnostics_blind.csv")
    for g in G: g["unit"] = pmap[g.pop("batch")]
    put(out / "groups.csv", sorted(G, key=lambda g: (g["unit"], g["component"])))
    aggregate(calls, tasks, turns, audit, man, out, TAU)


def aggregate(calls, tasks, turns, audit, man, out, TAU):
    """Use the original batch bootstrap for either original or published scores."""
    S = [r for r in calls if r["reference"] == "strong"]
    strat = {u: (m["app"], m["tasks"], m["steps"]) for u, m in man.items()}; cells = C.defaultdict(list)
    for u in sorted(man): cells[strat[u]].append(u)
    import numpy as np                                                    # only for the bootstrap (same resampling scheme, vectorised)
    units = sorted(man); uix = {u: i for i, u in enumerate(units)}; rnd = random.Random(SEED); W = np.zeros((NB, len(units)), dtype=np.int32)
    for b_ in range(NB):
        for c in cells.values():
            for _ in c: W[b_, uix[rnd.choice(c)]] += 1
    def vec(rows, pred):
        v = np.zeros(len(units));
        for r in rows:
            if pred(r): v[uix[r["unit"]]] += 1
        return v
    def ci_ratio(num_u, den_u):
        num, den = W @ num_u, W @ den_u; ok = den > 0; v = np.sort(100 * num[ok] / den[ok]); und = int((~ok).sum())
        return (round(float(v[int(.025 * len(v))]), 1), round(float(v[int(.975 * len(v)) - 1]), 1), und) if len(v) else ("NA", "NA", und)
    HIT = {"correct": ("correct",), "coverage": ("correct", "wrong"), "wrong": ("wrong",)}
    def q(rows, k, what):
        if not rows: return None
        return 100 * sum(r[k] in HIT[what] for r in rows) / len(rows)
    scopes = [("all", lambda r: True)] + [(f"app={a}", lambda r, a=a: r["app"] == a) for a in ("V06", "V07", "V08")] + [(f"tasks={n}", lambda r, n=n: r["tasks"] == n) for n in ("2", "4")] + [(f"steps={s}", lambda r, s=s: r["steps_requested"] == s) for s in ("2", "3")] + \
             [("sequential_inapplicable_multi", lambda r: r["cohort_sequential_inapplicable_multi"]), ("echo_only_applicable", lambda r: r["cohort_echo_only_applicable"])] + \
             [(f"sequential_inapplicable_multi,app={a}", lambda r, a=a: r["cohort_sequential_inapplicable_multi"] and r["app"] == a) for a in ("V06", "V07", "V08")]
    meth, paired = [], []
    for name, f in scopes:
        sub = [r for r in S if f(r)]; N = len(sub)
        for k in METHODS:
            n = C.Counter(r[k] for r in sub); assert sum(n.values()) == N; a = n["correct"] + n["wrong"]; base = k.split("_")[1] if k.startswith("rank_") else None
            row = {"scope": name, "method": k, "batches_with_calls": len({r["unit"] for r in sub}), "N": N, **{c: n[c] for c in CATS}, "correct_pct": round(100 * n["correct"] / N, 1) if N else "NA", "coverage_pct": round(100 * a / N, 1) if N else "NA",
                   "wrong_pct": round(100 * n["wrong"] / N, 1) if N else "NA", "risk_pct": round(100 * n["wrong"] / a, 1) if a else "NA"}
            for what in ("correct", "coverage", "wrong"):
                lo, hi, und = ci_ratio(vec(sub, lambda r, k=k, what=what: r[k] in HIT[what]), vec(sub, lambda r: True)) if N else ("NA", "NA", 0); row.update({f"{what}_lo": lo, f"{what}_hi": hi, f"{what}_undefined": und})
            bd = len({r["unit"] for r in sub if r[k] in ("correct", "wrong")}); bw = len({r["unit"] for r in sub if r[k] == "wrong"})
            row.update({"batches_deciding": bd, "batches_with_wrong": bw, "upper95_wrong_batch_pct": round(100 * (1 - 0.05 ** (1 / bd)), 1) if bd and not bw else "NA"})
            if base:
                dec = lambda v: v in ("correct", "wrong")
                row.update({"same_histories_consensus": base, "added_decisions": sum(dec(r[k]) and not dec(r[base]) for r in sub), "added_correct": sum(r[k] == "correct" and not dec(r[base]) for r in sub),
                            "added_wrong": sum(r[k] == "wrong" and not dec(r[base]) for r in sub), "consensus_links_lost": sum(dec(r[base]) and not dec(r[k]) for r in sub), "consensus_links_changed": sum(dec(r[base]) and dec(r[k]) and r[k] != r[base] for r in sub)})
            meth.append(row)
        for a, b in (("strict", "sequential"), ("echo", "strict"), ("echo", "sequential"), ("sequential", "single_call")) + tuple((f"rank_{k}_{p}", k) for k in BASE for p in ("forced", "threshold")):
            for what in ("correct", "coverage", "wrong"):
                est = (q(sub, a, what) - q(sub, b, what)) if N else None
                lo, hi, und = ci_ratio(vec(sub, lambda r: r[a] in HIT[what]) - vec(sub, lambda r: r[b] in HIT[what]), vec(sub, lambda r: True)) if N else ("NA", "NA", 0)
                paired.append({"scope": name, "a": a, "b": b, "quantity": f"{what} (points of N)", "N": N, "estimate": round(est, 1) if est is not None else "NA", "lo": lo, "hi": hi, "undefined_replicates": und, "seed": SEED, "resamples": NB})
    put(out / "methods.csv", meth); put(out / "paired.csv", paired)
    trans, disc = [], []
    for a, b in (("sequential", "strict"), ("strict", "echo"), ("sequential", "echo")):
        for (x, y, app), n in sorted(C.Counter((r[a], r[b], r["app"]) for r in S).items()): trans.append({"from_method": a, "to_method": b, "app": app, "from": x, "to": y, "calls": n})
        for r in S:
            x, y = r[a], r[b]; dx, dy = x in ("correct", "wrong"), y in ("correct", "wrong")
            kind = "new_wrong" if y == "wrong" and x != "wrong" else "lost_link" if dx and not dy else "recipient_changed" if dx and dy and r[f"{a}_assigned_task"] != r[f"{b}_assigned_task"] else ""
            if kind: disc.append({"from_method": a, "to_method": b, "kind": kind, "unit": r["unit"], "call_flow": r["call_flow"], "app": r["app"], "from": x, "to": y, "reason": r[f"{b}_reason"]})
    for r in S:
        for k in METHODS:
            if r[k] == "wrong": disc.append({"from_method": "", "to_method": k, "kind": "wrong_link", "unit": r["unit"], "call_flow": r["call_flow"], "app": r["app"], "from": "", "to": "wrong", "reason": r.get(f"{k.split('_')[1]}_margin", "") if k.startswith("rank_") else ""})
        for k in BASE:
            if r[f"{k}_true_in_candidates"] is False: disc.append({"from_method": "", "to_method": k, "kind": "true_task_excluded_from_candidates", "unit": r["unit"], "call_flow": r["call_flow"], "app": r["app"], "from": "", "to": r[k], "reason": r[f"{k}_reason"]})
    put(out / "transitions.csv", trans); put(out / "discordant.csv", disc, ["from_method", "to_method", "kind", "unit", "call_flow", "app", "from", "to", "reason"])
    tt = []
    for name, f in [("all", lambda t: True)] + [(f"app={a}", lambda t, a=a: t["app"] == a) for a in ("V06", "V07", "V08")] + [(f"structure={s}", lambda t, s=s: t["observed_structure"] == s) for s in ("one_call_per_model_turn", "joint_serial_sends", "joint_overlapping_sends", "no_call")]:
        sub = [t for t in tasks if f(t)]; row = {"scope": name, "planned_tasks": sum(int(m["tasks"]) for m in man.values() if name == "all" or name == f"app={m['app']}") if not name.startswith("structure") else "", "observed_tasks": len(sub),
               **{f"tasks_with_{k}_calls": sum(min(t["tool_sends"], 4) == k for t in sub) for k in range(5)}, "visible_chain": sum(t["visible_chain"] for t in sub), "expected_sequence_realised": sum(t["expected_sequence_realised"] for t in sub),
               "reference_incomplete": sum(not t["reference_complete"] for t in sub), "task_errors": sum(t["task_status"] != "ok" for t in sub)}
        for k in METHODS:
            row[f"realised_and_all_correct_{k}"] = sum(t["expected_sequence_realised"] and t[f"all_calls_correct_{k}"] for t in sub); row[f"all_calls_correct_{k}"] = sum(t[f"all_calls_correct_{k}"] for t in sub); row[f"tasks_with_wrong_{k}"] = sum(t[f"any_wrong_{k}"] for t in sub)
        tt.append(row)
    put(out / "task_totals.csv", tt)
    if audit is not None:
        ts = []
        for app in ("all", "V06", "V07", "V08"):
            sub = [t for t in turns if app == "all" or t["app"] == app]; mp = [t for t in sub if int(t["proposals"]) > 1]
            ts.append({"app": app, "replies_with_proposals": len(sub), "replies_with_several_proposals": len(mp), **{f"multi_{k}": sum(t["return_type"] == k for t in mp) for k in ("complete", "partial", "none", "several_followups")},
                       "multi_partial_with_matching_echo": sum(t["return_type"] == "partial" and t["echo_matches_return"] == "True" for t in mp), "omitted_proposals": sum(a["app"] == app or app == "all" for a in audit),
                       **{f"omitted_{v}": sum((a["app"] == app or app == "all") and a["private_verdict"] == v for a in audit) for v in sorted({a["private_verdict"] for a in audit})}})
        put(out / "turn_totals.csv", ts)
    su = []
    for k in BASE:
        a = [r for r in S if r[k] in ("correct", "wrong")]; mu = [r for r in a if r[f"{k}_supported_slots"] not in ("", "1")]
        su.append({"method": k, "assigned": len(a), "slot_unique": len(a) - len(mu), "task_unique_slot_not_unique": len(mu), "of_which_correct": sum(r[k] == "correct" for r in mu), "residual_ambiguous": sum(r[k] == "ambiguous" for r in S)})
    put(out / "slot_uniqueness.csv", su)
    cv = []
    for k in BASE:
        rk = [(float(r[f"{k}_margin"]), r[f"rank_{k}_forced"] == "correct") for r in S if r[f"rank_{k}_forced"] in ("correct", "wrong")]
        for t in ["forced"] + sorted({x for x, _ in rk if math.isfinite(x)}) + [math.inf]:
            z = [ok for x, ok in rk if t == "forced" or x >= t]; cv.append({"histories": k, "threshold": t if t == "forced" else repr(t), "N": len(S), "assigned": len(z), "correct": sum(z), "wrong": len(z) - sum(z),
                "coverage_pct": round(100 * len(z) / len(S), 2) if S else "NA", "risk_pct": round(100 * (len(z) - sum(z)) / len(z), 3) if z else "NA", "is_consensus": t == math.inf, "at_or_above_transferred_threshold": t != "forced" and t >= TAU})
    put(out / "coverage_risk_curve.csv", cv)
    for r in meth:
        if r["scope"] == "all": print(r["method"], r["N"], {c: r[c] for c in CATS if r[c]}, r.get("added_correct", ""), r.get("added_wrong", ""))
    print("tasks", {k: v for k, v in tt[0].items() if k in ("observed_tasks", "expected_sequence_realised", "realised_and_all_correct_sequential", "realised_and_all_correct_strict", "realised_and_all_correct_echo")})
    print("discordant", C.Counter(d["kind"] + ":" + d["to_method"] for d in disc))


def from_scores(out):
    data = H / "A/results"
    man = {r["unit"]: r for r in rd(H / "A/manifest_A.csv")}
    calls, tasks = rd(data / "calls.csv"), rd(data / "tasks.csv")
    for row in calls + tasks:
        for key, value in row.items():
            if value in ("True", "False"):
                row[key] = value == "True"
    for row in tasks:
        row["tool_sends"] = int(row["tool_sends"])
    # The per-turn private audit is excluded. Its aggregate is checked by hash.
    aggregate(calls, tasks, None, None, man, out, threshold())


if __name__ == "__main__":
    if sys.argv[1] == "--from-scores":
        from_scores(pathlib.Path(sys.argv[2]))
    else:
        main(*sys.argv[1:6])
