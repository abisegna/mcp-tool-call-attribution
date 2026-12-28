"""E1 synthetic space. Executions are generated from an explicit runtime semantics, the observation O is obtained by deleting
ownership, and the classes are computed in the four modes. e1_synth.py OUT_DIR [SCHEDULES_PER_CELL=60] [SEED=17093]
Semantics: each request r has a client window [a_r, b_r]; it runs T turns; a turn is a model reply with k proposals, k tool calls
(each after the reply, results before the follow-up request) and the follow-up exchange that returns all k results and either
proposes the next turn or gives the final answer, which the client receives before b_r. 4 model slots: exchanges of different
requests overlap freely. Tool delay 2 s. Factors: requests, proposals per reply, turns, arguments identical or distinct across
requests, final answers identical or distinct, common or staggered start."""
import csv, itertools, json, pathlib, random, sys, collections as C
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib")); sys.path.insert(0, str(H))
import rules13 as M, enum_e1 as E
TOOLS = ["lookup_supplier", "search_products", "lookup_product"]
def execution(rnd, n, k, T, same_args, same_answer, staggered):
    ev = {"requests": [], "exchanges": [], "calls": []}; pid = 0
    for r in range(n):
        t = rnd.uniform(0, 6) if staggered else rnd.uniform(0, 0.01); a = t; prev_block = None
        for turn in range(T + 1):
            s = t + rnd.uniform(0.01, 0.3); e = s + rnd.uniform(0.8, 3.0); props = []
            if turn < T:
                for j in range(k):
                    props.append((f"id{pid:03d}", TOOLS[turn], {"q": "X" if same_args else f"X{r}", "turn": turn, "j": 0 if same_args else j})); pid += 1
            text = "" if turn < T else ("ANSWER" if same_answer else f"ANSWER-{r}")
            ev["exchanges"].append({"owner": r, "start": s, "end": e, "emitted": props, "text": text, "block": prev_block, "echo": list(prev_block) if prev_block else None})
            if turn == T: t = e; break
            c0 = e; ends = []
            for (x, name, args) in props:
                cs = c0 + rnd.uniform(0.005, 0.2); ce = cs + 2.0 + rnd.uniform(0, 0.3); ev["calls"].append({"owner": r, "proposal": x, "start": cs, "result": ce, "name": name, "args": args}); ends.append(ce)
                if rnd.random() < 0.5: c0 = ce                      # serial send; otherwise the next send overlaps
            t = max(ends); prev_block = [x for x, _, _ in props]
        ev["requests"].append({"owner": r, "t0": a, "t1": t + rnd.uniform(0.01, 0.2), "answer": text})
    return ev
def observe(ev):
    """O: ownership deleted, events ordered by time; request identity is the client connection (kept), nothing links it to B events."""
    tasks = [{"flow": f"r{q['owner']}", "t0": q["t0"], "t1": q["t1"], "raw": q["answer"], "values": {q["answer"]}} for q in ev["requests"]]
    ms = sorted(ev["exchanges"], key=lambda m: m["start"]); models = [{"flow": f"m{i}", "start": m["start"], "end": m["end"], "emitted": list(m["emitted"]), "text": m["text"], "block": m["block"], "echo": m["echo"], "tool_in": m["block"][-1] if m["block"] else None} for i, m in enumerate(ms)]
    cs = sorted(ev["calls"], key=lambda c: c["start"]); calls = [{"flow": f"c{i}", "port": 9700, "start": c["start"], "result": c["result"], "end": c["result"], "name": c["name"], "args": c["args"]} for i, c in enumerate(cs)]
    return calls, tasks, models, [c["owner"] for c in cs]
def valid_relabelled(ev, calls, tasks, models, own):
    """generator-side validity of the execution in which call i belongs to request own[i] via an admissible joint map (checked by the enumerator's maps)."""
    jm = E.joint_maps(calls, tasks, models, limit=20000)
    return jm is not None and any(list(m[2]) == list(own) for m in jm[2])
def main(out, per_cell="60", seed="17093"):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); per_cell = int(per_cell); rows = []; wit = None; LIM = 20000
    for n, k, T, sa, sn, st in itertools.product((2, 3, 4), (1, 2, 3), (1, 2, 3), (True, False), (True, False), (False, True)):
        rnd = random.Random(f"{seed}-{n}-{k}-{T}-{sa}-{sn}-{st}"); agg = C.Counter()
        for s in range(per_cell):
            ev = execution(rnd, n, k, T, sa, sn, st); calls, tasks, models, truth = observe(ev)
            comps = M.R.components(calls, tasks, models); agg["executions"] += 1; agg["calls"] += len(calls); agg["groups"] += len(comps)
            idx = {c["flow"]: i for i, c in enumerate(calls)}
            for cs, ts, ms in comps:
                gt = [int(tasks[truth[idx[c["flow"]]]]["flow"][1:]) for c in cs]; tix = {t["flow"]: j for j, t in enumerate(ts)}
                dec, info, _ = M.multi_proposal_consensus(cs, ts, ms, "all")
                for i, d in enumerate(dec):
                    agg["impl_unique"] += d[0] == "assigned"; agg["impl_wrong"] += d[0] == "assigned" and ts[d[1]]["flow"] != f"r{gt[i]}"; agg["impl_multiple"] += d[0] == "ambiguous"; agg["impl_other"] += d[0] not in ("assigned", "ambiguous")
                for mode in ("full", "no_reply", "no_grouping", "window"):
                    r = E.analyse(cs, ts, ms, mode, limit=LIM)
                    for i in range(len(cs)):
                        cl = r["class"][i]; agg[f"{mode}_{cl}"] += 1; agg[f"{mode}_by_existence_tests"] += r["reason"] == "existence_tests"; S = [int(ts[j]["flow"][1:]) for j in r["S"][i]]
                        if cl in ("unique", "multiple"): agg[f"{mode}_truth_in_S"] += gt[i] in S; agg[f"{mode}_sumS"] += len(S)
                        if cl == "unique": agg[f"{mode}_false_consensus"] += S[0] != gt[i]
                    if mode == "full" and r["complete"]:
                        for i, d in enumerate(dec):
                            same = (d[0] == "assigned" and r["class"][i] == "unique" and [d[1]] == r["S"][i]) or (d[0] == "ambiguous" and r["class"][i] == "multiple" and sorted(d[2]) == r["S"][i]) or (d[0] not in ("assigned", "ambiguous") and r["class"][i] not in ("unique", "multiple"))
                            agg["impl_vs_enum_checked"] += 1; agg["impl_vs_enum_differ"] += not same
                        if wit is None and "multiple" in r["class"] and len(cs) <= 6:
                            jm = E.joint_maps(cs, ts, ms); i = r["class"].index("multiple"); a = next(m for m in jm[2] if list(m[2]) == [tix[f"r{g}"] for g in gt]); b = next(m for m in jm[2] if m[2][i] != a[2][i])
                            wit = (ev, (n, k, T, sa, sn, st), i, list(a[2]), list(b[2]))
        rows.append({"requests": n, "proposals_per_reply": k, "turns": T, "arguments": "identical" if sa else "distinct", "final_answers": "identical" if sn else "distinct", "start": "staggered" if st else "common", **agg})
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "synthetic_cells.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, restval=0); w.writeheader(); w.writerows(rows)
    tot = C.Counter()
    for r in rows:
        for k2, v in r.items():
            if isinstance(v, int) and k2 not in ("requests", "proposals_per_reply", "turns"): tot[k2] += v
    (out / "synthetic_totals.json").write_text(json.dumps(dict(sorted(tot.items())), indent=1)); print(json.dumps(dict(sorted(tot.items()))))
    return wit
if __name__ == "__main__": main(*sys.argv[1:4])
