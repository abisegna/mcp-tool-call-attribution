"""Phase 19 analysis (fixed before collection). analysis19.py RESULTS_DIR REQUESTS_CSV CALLS19_CSV PRED_DIR MANIFEST OUT_DIR
Reads the frozen scorer's tables (calls, tasks, turns, batches, methods, paired, reconciliation), the task-completion table of tasks19.py and the sealed
blind prediction table. Primary outcome and intervals come unchanged from the frozen scorer (paired bootstrap of whole batches within application and
concurrency, 10,000 resamples, seed 31091). Everything here is counting; no attribution is recomputed and no completion class uses an attribution."""
import collections as C, csv, json, pathlib, sys
R, REQ, CAL, PRED, MAN, OUT = [pathlib.Path(x) for x in sys.argv[1:7]]; OUT.mkdir(parents=True, exist_ok=True); rd = lambda p: list(csv.DictReader(open(p)))
calls = rd(R / "calls.csv"); S = [c for c in calls if c["reference"] == "strong"]; tasks = rd(R / "tasks.csv"); turns = rd(R / "turns.csv"); bat = rd(R / "batches.csv"); man = rd(MAN)
meth = {(r["scope"], r["method"]): r for r in rd(R / "methods.csv")}; paired = rd(R / "paired.csv"); req = rd(REQ); c19 = {(r["unit"], r["call_flow"]): r for r in rd(CAL)}
APPS = ("V07", "V08"); NAME = {"V07": "Chat UI", "V08": "Flowise"}; POL = ("sequential", "strict", "rank_strict_forced", "rank_strict_threshold"); CLS = ("exact_two", "both_plus_extra", "incomplete", "unverifiable")
pct = lambda a, b: "NA" if not b else round(100 * a / b, 1)
def wr(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)) if rows else ["empty"]); w.writeheader(); w.writerows(rows)
def ci(scope):
    r = next((p for p in paired if p["scope"] == scope and p["a"] == "strict" and p["b"] == "sequential" and p["quantity"].startswith("correct")), None)
    return (r["estimate"], r["lo"], r["hi"], r["seed"], r["resamples"]) if r else ("NA",) * 5
# 1. primary outcome per application (+ descriptive joint row) and by concurrency
prim = []
for label, scope, sel in [(NAME[a], f"app={a}", lambda c, a=a: c["app"] == a) for a in APPS] + [("both applications (descriptive)", "all", lambda c: True)]:
    X = [c for c in S if sel(c)]; n = len(X); cs = sum(c["strict"] == "correct" for c in X); cq = sum(c["sequential"] == "correct" for c in X); e = ci(scope)
    prim.append(dict(application=label, N_strong_calls=n, correct_strict=cs, correct_sequential=cq, wrong_strict=sum(c["strict"] == "wrong" for c in X), wrong_sequential=sum(c["sequential"] == "wrong" for c in X),
                     delta_points="not assessable" if not n else round(100 * (cs - cq) / n, 1), ci95_low=e[1] if n else "NA", ci95_high=e[2] if n else "NA", bootstrap_seed=e[3], resamples=e[4],
                     calls_all=sum(sel(c) for c in calls), calls_not_strong=sum(sel(c) for c in calls) - n))
wr("primary.csv", prim)
# 2. disjoint categories, coverage, risk, batch bound per method and scope
mc = []
for scope in [f"app={a}" for a in APPS] + ["all", "tasks=2", "tasks=4"]:
    for k in POL:
        t = meth.get((scope, k));
        if not t: continue
        n = int(t["N"]); dec = int(t["correct"]) + int(t["wrong"]); other = int(t["threshold_abstention"]) + int(t["failure"]); B = int(t["batches_deciding"])
        assert sum(int(t[x]) for x in ("correct", "wrong", "ambiguous", "threshold_abstention", "inapplicable", "missing", "inconsistent", "failure")) == n
        mc.append(dict(scope=scope, method=k, N=n, correct=t["correct"], wrong=t["wrong"], ambiguous=t["ambiguous"], inconsistent=t["inconsistent"], inapplicable=t["inapplicable"], missing_evidence=t["missing"], other_abstentions=other,
                       of_which_threshold_abstention=t["threshold_abstention"], coverage_pct=pct(dec, n), risk_pct="undefined" if not dec else round(100 * int(t["wrong"]) / dec, 1), batches_with_calls=t["batches_with_calls"], batches_with_a_decision=B,
                       batches_with_a_wrong_link=t["batches_with_wrong"], upper95_share_of_batches_with_a_wrong_link_pct=round(100 * (1 - 0.05 ** (1 / B)), 1) if B and not int(t["batches_with_wrong"]) else "NA"))
wr("methods_by_scope.csv", mc)
# 3. task completion classes (no attribution used for the class)
byreq = C.defaultdict(list)
for c in S: byreq[c["unit"], c["true_task_flow"]].append(c)
tc = []; rq = []
for r in req:
    own = byreq.get((r["unit"], r["task_flow"]), []); row = dict(r, strong_calls=len(own))
    for k in POL: row[f"correct_{k}"] = sum(c[k] == "correct" for c in own); row[f"wrong_{k}"] = sum(c[k] == "wrong" for c in own)
    row["gained_by_strict"] = sum(c["strict"] == "correct" and c["sequential"] != "correct" for c in own); row["lost_by_strict"] = sum(c["sequential"] == "correct" and c["strict"] != "correct" for c in own); rq.append(row)
wr("requests.csv", [{k: v for k, v in r.items() if k != "task_flow"} | {"request": f'{r["unit"]}-r{i}'} for i, r in enumerate(rq)])
for a in APPS + ("all",):
    A = [r for r in rq if a in ("all", r["app"])]; planned = sum(int(m["tasks"]) for m in man if a in ("all", m["app"]))
    for cl in CLS + ("any",):
        X = [r for r in A if cl in ("any", r["completion_class"])]; n = sum(r["strong_calls"] for r in X); row = dict(application=NAME.get(a, "both (descriptive)"), completion_class=cl, requests=len(X), requests_planned=planned, requests_observed=len(A),
            requests_with_client_error=sum(r["client_error"] == "True" for r in X), requests_with_multi_proposal_reply=sum(r["multi_proposal_reply"] == "True" for r in X), strong_calls=n)
        for k in POL: row[f"correct_{k}"] = sum(r[f"correct_{k}"] for r in X); row[f"wrong_{k}"] = sum(r[f"wrong_{k}"] for r in X)
        row.update(gained_by_strict=sum(r["gained_by_strict"] for r in X), lost_by_strict=sum(r["lost_by_strict"] for r in X), delta_points_within_class=pct(row["correct_strict"] - row["correct_sequential"], n))
        for k in POL:
            row[f"requests_all_calls_correct_{k}"] = sum(r["strong_calls"] > 0 and r[f"correct_{k}"] == r["strong_calls"] and r["batch_reference_incomplete"] == "False" for r in X); row[f"requests_with_a_wrong_link_{k}"] = sum(r[f"wrong_{k}"] > 0 for r in X)
        row["requests_without_strong_calls"] = sum(r["strong_calls"] == 0 for r in X); tc.append(row)
wr("task_completion.csv", tc)
# 4. mechanism
T = {(t["unit"], t["task_flow"]): t for t in tasks}; R19 = {(r["unit"], r["task_flow"]): r for r in rq}; reuse = C.Counter(); pm = json.loads((PRED / "private_map.json").read_text()) if (PRED / "private_map.json").exists() else {}
for p in rd(PRED / "predictions.csv"):
    if p["method"] == "mpc_all" and p["note"] == "identifier_reused": reuse[pm.get(p["batch"], p["batch"])] += 1
mech = []
for a in APPS + ("all",):
    for n_t in ("2", "4", "any"):
        tu = [t for t in turns if a in ("all", t["app"]) and (n_t == "any" or next((m["tasks"] for m in man if m["unit"] == t["unit"]), "") == n_t)]; multi = [t for t in tu if int(t["proposals"]) > 1]
        X = [r for r in rq if a in ("all", r["app"]) and n_t in ("any", r["tasks"])]; gq = {(t["unit"], t["owner_task_flow"]) for t in multi if t["return_type"] == "complete" and t["owner_known"] == "True"}
        Sx = [c for c in S if a in ("all", c["app"]) and n_t in ("any", c["tasks"])]; gain = [c for c in Sx if c["strict"] == "correct" and c["sequential"] != "correct"]
        ok = lambda r: r["completion_class"] in ("exact_two", "both_plus_extra")
        mech.append(dict(application=NAME.get(a, "both (descriptive)"), concurrent_requests=n_t, replies_with_proposals=len(tu), replies_with_several_proposals=len(multi), groups_returned_completely_in_one_continuation=sum(t["return_type"] == "complete" for t in multi),
            groups_returned_partially=sum(t["return_type"] == "partial" for t in multi), groups_not_returned=sum(t["return_type"] not in ("complete", "partial") for t in multi), groups_with_unknown_owner=sum(t["owner_known"] != "True" for t in multi),
            calls_in_groups_with_reused_identifier=sum(v for u, v in reuse.items() if any(m["unit"] == u and a in ("all", m["app"]) and n_t in ("any", m["tasks"]) for m in man)),
            requests=len(X), requests_serial_sends=sum(r["observed_structure"] == "joint_serial_sends" for r in X), requests_overlapping_sends=sum(r["observed_structure"] == "joint_overlapping_sends" for r in X),
            requests_one_call_per_reply=sum(r["observed_structure"] == "one_call_per_model_turn" for r in X), requests_other_structure=sum(r["observed_structure"] not in ("joint_serial_sends", "joint_overlapping_sends", "one_call_per_model_turn") for r in X),
            completed_with_complete_group=sum(ok(r) and (r["unit"], r["task_flow"]) in gq for r in X), completed_without_complete_group=sum(ok(r) and (r["unit"], r["task_flow"]) not in gq for r in X),
            not_completed_with_complete_group=sum(not ok(r) and (r["unit"], r["task_flow"]) in gq for r in X), not_completed_without_complete_group=sum(not ok(r) and (r["unit"], r["task_flow"]) not in gq for r in X),
            links_gained_by_strict=len(gain), gained_in_a_request_with_a_complete_group=sum((c["unit"], c["true_task_flow"]) in gq for c in gain), gained_in_other_requests=sum((c["unit"], c["true_task_flow"]) not in gq for c in gain),
            links_lost_by_strict=sum(c["sequential"] == "correct" and c["strict"] != "correct" for c in Sx)))
wr("mechanism.csv", mech)
# 5. abstention: what the two rankings add on calls ambiguous for strict; changes elsewhere; no invented links outside the model
ab = []
for a in APPS + ("all",):
    Sx = [c for c in S if a in ("all", c["app"])]; amb = [c for c in Sx if c["strict"] == "ambiguous"]; dec = [c for c in Sx if c["strict"] in ("correct", "wrong")]; out = [c for c in Sx if c["strict"] in ("inapplicable", "missing", "inconsistent", "failure")]
    for k in ("rank_strict_forced", "rank_strict_threshold"):
        ab.append(dict(application=NAME.get(a, "both (descriptive)"), policy=k, strict_ambiguous_calls=len(amb), comparison="not assessable (no ambiguous call)" if not amb else "assessable", added_correct=sum(c[k] == "correct" for c in amb), added_wrong=sum(c[k] == "wrong" for c in amb),
            still_suspended=sum(c[k] not in ("correct", "wrong") for c in amb), strict_decisions=len(dec), strict_decisions_changed_or_dropped=sum(c[k] != c["strict"] for c in dec), strict_decisions_dropped_by_threshold=sum(c[k] == "threshold_abstention" for c in dec),
            calls_outside_model=len(out), links_emitted_outside_model=sum(c[k] in ("correct", "wrong") for c in out), total_correct=sum(c[k] == "correct" for c in Sx), total_wrong=sum(c[k] == "wrong" for c in Sx)))
wr("abstention.csv", ab)
# 6. concurrency, batch quality, overlap
cq = []
for a in APPS:
    for n_t in ("2", "4"):
        M = [m for m in man if m["app"] == a and m["tasks"] == n_t]; B = [b for b in bat if b["app"] == a and b["tasks"] == n_t]; Sx = [c for c in S if c["app"] == a and c["tasks"] == n_t]; X = [r for r in rq if r["app"] == a and r["tasks"] == n_t]; e = ci(f"app={a}")
        ov = [int(r["overlapping_requests"]) for r in X if r["overlapping_requests"] != ""]; sp = [float(r["start_spread_ms"]) for r in X if r["start_spread_ms"] != ""]
        cs = sum(c["strict"] == "correct" for c in Sx); cqn = sum(c["sequential"] == "correct" for c in Sx); du = {c["unit"] for c in Sx if c["strict"] in ("correct", "wrong")}
        cq.append(dict(application=NAME[a], concurrent_requests=n_t, batches_planned=len(M), batches_started=sum(b["status"] != "not_run" for b in B), batches_completed=sum(b["status"] == "completed" for b in B), batches_failed=sum(b["status"] not in ("completed", "not_run") for b in B),
            batches_without_strong_calls=sum(1 for b in B if b["status"] != "not_run" and not any(c["unit"] == b["unit"] for c in Sx)), batches_with_a_strict_decision=len(du), requests=len(X), requests_with_client_error=sum(r["client_error"] == "True" for r in X),
            requests_overlapping_all_others=sum(1 for r in X if r["overlapping_requests"] != "" and int(r["overlapping_requests"]) == int(n_t) - 1), max_start_spread_ms=max(sp) if sp else "NA", N_strong_calls=len(Sx), correct_strict=cs, correct_sequential=cqn,
            wrong_strict=sum(c["strict"] == "wrong" for c in Sx), wrong_sequential=sum(c["sequential"] == "wrong" for c in Sx), delta_points=pct(cs - cqn, len(Sx))))
wr("concurrency.csv", cq)
# 7. reconciliation totals and strict errors (public summary; private diagnosis with identifiers)
rc = rd(R / "reconciliation.csv"); tot = []
for a in APPS + ("all",):
    X = [r for r in rc if a in ("all", r["app"])]; Cx = [c for c in calls if a in ("all", c["app"])]
    tot.append(dict(application=NAME.get(a, "both (descriptive)"), received_by_servers=sum(int(r["received_by_servers"]) for r in X), captured_and_loaded=sum(int(r["captured_and_loaded"]) for r in X), missing_from_capture=sum(max(0, int(r["received_by_servers"]) - int(r["captured_and_loaded"])) for r in X),
        duplicate_call_flows=sum(int(r["duplicate_call_flows"]) for r in X), predicted=sum(int(r["predicted"]) for r in X), reference_strong_corroborated=sum(int(r["ref_strong"]) for r in X), reference_weak=sum(int(r["ref_weak"]) for r in X), reference_conflict=sum(int(r["ref_conflict"]) for r in X),
        reference_none=sum(int(r["ref_none"]) for r in X), canonical_calls=sum(c19.get((c["unit"], c["call_flow"]), {}).get("canonical_operation", "other") != "other" for c in Cx), other_tool_calls=sum(c19.get((c["unit"], c["call_flow"]), {}).get("canonical_operation", "other") == "other" for c in Cx),
        calls_with_valid_result=sum(c19.get((c["unit"], c["call_flow"]), {}).get("result_valid") == "True" for c in Cx)))
wr("reconciliation_totals.csv", tot)
err_pub, err_priv = [], []
for c in S:
    for k in POL:
        if c[k] == "wrong":
            r = R19.get((c["unit"], c["true_task_flow"]), {}); base = dict(policy=k, application=NAME[c["app"]], concurrent_requests=c["tasks"], tool=c["tool"], completion_class_of_true_request=r.get("completion_class", ""), structure_of_true_request=r.get("observed_structure", ""),
                strict_decision=c["strict"], sequential_decision=c["sequential"], true_request_among_strict_candidates=c["strict_true_in_candidates"], supported_slots=c["strict_supported_slots"])
            err_pub.append(base); err_priv.append(dict(base, unit=c["unit"], call_flow=c["call_flow"], true_task_flow=c["true_task_flow"], assigned_task_flow=c["strict_assigned_task"], margin=c["strict_margin"]))
wr("wrong_links_summary.csv", err_pub or [dict(policy="none", note="no wrong link under any policy")]); (OUT / "private").mkdir(exist_ok=True)
with open(OUT / "private" / "wrong_links_diagnosis.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(err_priv[0]) if err_priv else ["none"]); w.writeheader(); w.writerows(err_priv)
# public call-level and batch-level tables with opaque identifiers
cid = {}; pub = []
for c in calls:
    u = c["unit"]; q = cid.setdefault((u, c["true_task_flow"]), f"{u}-q{len([1 for k in cid if k[0] == u])}") if c["true_task_flow"] else ""
    x = c19.get((u, c["call_flow"]), {}); pub.append(dict(unit=u, application=NAME[c["app"]], concurrent_requests=c["tasks"], block=c["block"], call=f"{u}-c{sum(1 for p in pub if p['unit'] == u)}", tool=c["tool"], reference=c["reference"], true_request=q, group=c["group"],
        canonical_operation=x.get("canonical_operation", ""), result_valid=x.get("result_valid", ""), **{k: c.get(k, "") for k in POL}, sequential_reason=c["sequential_reason"], strict_reason=c["strict_reason"], strict_supported_slots=c["strict_supported_slots"]))
wr("calls_public.csv", pub); wr("batches_public.csv", [{k: b.get(k, "") for k in ("unit", "app", "tasks", "block", "product", "planned_order", "status", "started_utc", "finished_utc", "duration_s", "client_requests", "task_errors", "calls", "scored_calls", "groups")} for b in bat])
for r in prim: print(r)
