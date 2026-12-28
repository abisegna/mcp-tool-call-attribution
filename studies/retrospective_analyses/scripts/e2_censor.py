"""E2 condition C3: controlled censoring of recorded traces (a projection of the capture, not a real fault). Blind step.
e2_censor.py NAME UNITS_DIR OUT_DIR [PREFIX]   -> decisions.jsonl.gz (one line per censored view) + SEALED.txt
Families: C0 (nothing removed); C3a every single event; C3b every unordered pair; C3c outage at B (model and MCP exchanges starting in
an interval) and C3d outage at B and C, durations 1, 2, 5, 10 s, 20 offsets per batch and duration (seed 17092).
Methods: strict, sequential, strict_guard (strict + continuity guard), rank_threshold and rank_forced on the strict histories."""
import gzip, hashlib, itertools, json, pathlib, random, sys, datetime
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib")); sys.path.insert(0, str(H))
import rules13 as M, enum_e1 as E
R = M.R; THR = float(json.loads((X / "study4_study5_multistep_reactive/calibration/threshold.json").read_text())["threshold"]) if True else None
def guard(ts, ms):
    """continuity guard, fields of O only: every client response must contain the final text of a captured model reply, or an
    identifier proposed by a captured reply. Returns the reason to abstain, or ''."""
    ids = [e[0] for m in ms for e in m["emitted"]]; texts = [m["text"] for m in ms if m["text"] and not m["emitted"]]
    for t in ts:
        if not (any(x in t["raw"] for x in ids) or any(x in t["values"] for x in texts)): return "client_answer_without_captured_reply"
    return ""
def decide(calls, tasks, models):
    out = {}
    comps = R.components(calls, tasks, models); inside = {c["flow"] for cs, _, _ in comps for c in cs}
    for c in calls:
        if c["flow"] not in inside: out[c["flow"]] = {m: ["missing", None, [], ""] for m in ("strict", "sequential", "strict_guard", "rank_threshold", "rank_forced")}
    for cs, ts, ms in comps:
        dec, info, _ = M.multi_proposal_consensus(cs, ts, ms, "all"); seq, sinfo = R.sequential(cs, ts, ms); g = guard(ts, ms)
        ok = isinstance(info, tuple) and dec and dec[0][0] in ("assigned", "ambiguous"); rk = R.ranking_sequential(cs, ts, info) if ok else None
        for i, c in enumerate(cs):
            f = lambda d, why="": [d[0], None if d[1] is None else ts[d[1]]["flow"], [ts[t]["flow"] for t in d[2]], why]
            o = {"strict": f(dec[i], info if isinstance(info, str) else ""), "sequential": f(seq[i], sinfo if isinstance(sinfo, str) else "")}
            o["strict_guard"] = ["guard_abstention", None, o["strict"][2], g] if g and dec[i][0] == "assigned" else o["strict"]
            if rk:
                o["rank_forced"] = ["assigned", ts[rk[i][0]]["flow"], [], ""]
                o["rank_threshold"] = o["strict"] if dec[i][0] == "assigned" else (["assigned", ts[rk[i][0]]["flow"], [], ""] if rk[i][1] >= THR else ["threshold_abstention", None, o["strict"][2], ""])
            else: o["rank_forced"] = o["rank_threshold"] = [dec[i][0] if dec[i][0] not in ("assigned", "ambiguous") else "inconsistent", None, [], ""]
            out[c["flow"]] = o
    return out
def views(calls, tasks, models, unit):
    ev = [("call", c["flow"], c["start"]) for c in calls] + [("model", m["flow"], m["start"]) for m in models] + [("request", t["flow"], t["t0"]) for t in tasks]
    yield "C0", "none", ()
    for e in ev: yield "C3a", e[0], (e[:2],)
    for a, b in itertools.combinations(ev, 2): yield "C3b", "+".join(sorted((a[0], b[0]))), (a[:2], b[:2])
    lo = min(e[2] for e in ev); hi = max([e[2] for e in ev] + [t["t1"] for t in tasks]); rnd = random.Random(f"17092-{unit}")
    for dur in (1, 2, 5, 10):
        for k in range(20):
            s = rnd.uniform(lo - dur, hi)
            yield "C3c", f"B_{dur}s", tuple(e[:2] for e in ev if e[0] != "request" and s <= e[2] < s + dur)
            yield "C3d", f"BC_{dur}s", tuple(e[:2] for e in ev if s <= e[2] < s + dur)
def apply(calls, tasks, models, removed):
    rm = set(removed)
    return [c for c in calls if ("call", c["flow"]) not in rm], [t for t in tasks if ("request", t["flow"]) not in rm], [m for m in models if ("model", m["flow"]) not in rm]
def main(name, units, out, prefix=""):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); n = 0; h = hashlib.sha256()
    with gzip.open(out / "decisions.jsonl.gz", "wt", compresslevel=6) as f:
        for d in sorted(pathlib.Path(units).iterdir()):
            if not d.name.startswith(prefix) or not (d / "raw_B.jsonl").exists(): continue
            app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08")); calls, tasks, models = M.load13(d, app)
            for fam, kind, removed in views(calls, tasks, models, d.name):
                if fam in ("C3c", "C3d") and not removed: continue
                cs, ts, ms = apply(calls, tasks, models, removed)
                line = json.dumps({"dataset": name, "unit": d.name, "app": app, "family": fam, "kind": kind, "removed": [list(x) for x in removed], "decisions": decide(cs, ts, ms) if cs and ts else {}}, sort_keys=True)
                f.write(line + "\n"); h.update(line.encode()); n += 1
    (out / "SEALED.txt").write_text(f"{h.hexdigest()}  decisions (sha256 over the lines)\n{n} views\n{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\n"); print(name, "views", n, h.hexdigest()[:16])
if __name__ == "__main__": main(*sys.argv[1:5])
