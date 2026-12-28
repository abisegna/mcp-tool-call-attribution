"""Witness pairs on recorded traces (Study 6). For every call with several admissible origins: two joint reconstructions of C(O) that
differ on its owner. Blind (no label). Identifiers are replaced by per-group ordinals. e1_witness.py UNITS_DIR OUT_DIR
Each file holds the observation of the group (times relative to the group start, tool names, argument hashes, proposal identifiers as
ordinals, return blocks, client windows, reply-test outcome) and the two reconstructions; scripts/check_witness.py re-verifies them."""
import hashlib, json, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib")); sys.path.insert(0, str(H))
import rules13 as M, enum_e1 as E
R = M.R
def main(units, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); n = 0; idx = []
    for d in sorted(pathlib.Path(units).iterdir()):
        app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08")); calls, tasks, models = M.load13(d, app)
        for k, (cs, ts, ms) in enumerate(R.components(calls, tasks, models)):
            jm = E.joint_maps(cs, ts, ms)
            if not jm: continue
            slot_ids, hs, maps = jm; t0 = min([t["t0"] for t in ts] + [m["start"] for m in ms]); rel = lambda x: None if x is None else round(x - t0, 6)
            ido = {x: f"p{i}" for i, x in enumerate(sorted({e[0] for m in ms for e in m["emitted"]}, key=lambda x: (next(m["start"] for m in ms if any(e[0] == x for e in m["emitted"])), x)))}
            ah = lambda a: hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest()[:8]
            T, _ = E.build_turns(ms); owner, follow, back, prods = T
            hits = [sorted(E.reply_hits(ts, [x for _, b in h for x in b], ms[follow[h[-1][0]]]["text"])) for h in hs]
            obs = {"requests": [{"r": i, "start": rel(t["t0"]), "end": rel(t["t1"])} for i, t in enumerate(ts)],
                   "model_exchanges": [{"m": i, "start": rel(m["start"]), "end": rel(m["end"]), "proposals": [{"id": ido[e[0]], "tool": e[1].split("-")[-1], "args": ah(e[2])} for e in m["emitted"]], "returns": [ido.get(x, "?") for x in (m.get("block") or [])]} for i, m in enumerate(ms)],
                   "tool_calls": [{"c": i, "start": rel(c["start"]), "result": rel(c["result"]), "tool": c["name"], "args": ah(c["args"])} for i, c in enumerate(cs)],
                   "histories": [{"h": j, "proposals": [ido[x] for _, b in h for x in b], "first_exchange": h[0][0], "last_exchange": follow[h[-1][0]], "requests_passing_reply_test": hits[j]} for j, h in enumerate(hs)], "tolerance_s": E.EPS}
            for i in range(len(cs)):
                owners = sorted({m[2][i] for m in maps})
                if len(owners) < 2: continue
                a = next(m for m in maps if m[2][i] == owners[0]); b = next(m for m in maps if m[2][i] == owners[1])
                w = {"unit_ordinal": len({x[0] for x in idx} | {d.name}), "app": app, "group": k, "call": i, "admissible_owners": owners, "joint_reconstructions": len(maps), "observation": obs,
                     "H1": {"call_to_proposal": [ido[slot_ids[s]] for s in a[0]], "history_to_request": list(a[1]), "owner_of_each_call": list(a[2])},
                     "H2": {"call_to_proposal": [ido[slot_ids[s]] for s in b[0]], "history_to_request": list(b[1]), "owner_of_each_call": list(b[2])}}
                n += 1; (out / f"real_w{n:03d}.json").write_text(json.dumps(w, indent=1)); idx.append((d.name, k, i))
    (out / "INDEX_real.txt").write_text(f"{n} witness pairs from {len({x[0] for x in idx})} batches and {len({x[:2] for x in idx})} groups\n"); print(n, "witness pairs", len({x[0] for x in idx}), "batches")
if __name__ == "__main__": main(*sys.argv[1:3])
