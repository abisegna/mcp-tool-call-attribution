"""Synthetic offline checks of the translation (run with venv_tw). All attempts are reported, including failures."""
import json, pathlib, sys
sys.dont_write_bytecode = True; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tw_adapter as T, crosstrace as C
def batch(k, t0, gap=0.0, dur=None, extra=0):
    ev = []
    for i in range(k):
        s = t0 + i * gap; d = dur[i] if dur else 1000
        ev += [{"id": f"i{t0}{i}", "kind": "ingress", "start": s, "end": s + 100_000 + d},
               {"id": f"a{t0}{i}", "kind": "model", "start": s + 100, "end": s + 20_000, "finish": s + 19_000, "after_tool": False},
               {"id": f"m{t0}{i}", "kind": "mcp", "start": s + 21_000, "end": s + 50_000 + d, "result": s + 50_000 + d - 50},
               {"id": f"z{t0}{i}", "kind": "model", "start": s + 52_000 + d, "end": s + 99_000 + d, "finish": s + 98_000 + d, "after_tool": True}]
    return ev
CASES = {"unique_sequential": sum((batch(1, 10**7 * n) for n in range(1, 13)), []),
         "distinct_offsets": sum((batch(2, 10**7 * n, gap=30_000, dur=[1000, 1000]) for n in range(1, 9)), []),
         "symmetric_simultaneous": sum((batch(2, 10**7 * n) for n in range(1, 9)), []),
         "result_before_stream_end": sum((batch(1, 10**7 * n) for n in range(1, 9)), [])}
for name, ev in CASES.items():
    truth = {("i" + e["id"][1:]): e["id"] for e in ev if e["kind"] == "mcp"}
    for mod, var in ((T, "tw_mcp_res"), (T, "tw_role_res"), (T, "tw_pool_res"), (C, "ct_mcp_res"), (C, "ct_role_res"), (C, "ct_pool_res")):
        try:
            r = mod.run(ev, var); got = r.get("ingress_to_mcp", {})
            print(name, var, f"correct {sum(got.get(i) == m for i, m in truth.items())}/{len(truth)} assigned {len(got)}", r.get("error", ""))
        except Exception as e: print(name, var, "FAILED", type(e).__name__, e)
