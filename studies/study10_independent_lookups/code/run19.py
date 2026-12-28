#!/usr/bin/env python
"""Phase 19 launcher: model id M9 = hosted snapshot behind gateway19.py, which is started in place of llama-server by the unchanged runner
(phase12/run12.py). Per-machine caps come from the environment (P19_CAP_REQUESTS, P19_CAP_USD); counters persist in P19_STATE."""
import os, pathlib, runpy, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P12 = H.parent / "phase12"; P11 = H.parent / "phase11"
sys.path.insert(0, str(P11)); sys.path.insert(0, str(P12))
import run8base
L = run8base.L; ALIAS = "m9-gpt-5.4-mini"; L.MODELS["M9"] = {"file": H / "gateway19.py", "alias": ALIAS}; orig = L.command
def command(model, log_file, ctx=8192, port=L.PORT, binary=L.BIN):
    if model != "M9": return orig(model, log_file, ctx, port, binary)
    log = pathlib.Path(str(log_file)).parent / "gateway_private.jsonl"
    return [sys.executable, str(H / "gateway19.py"), "--port", str(port), "--alias", ALIAS, "--log", str(log), "--parallel", "1", "--seed", "1",
            "--cap-requests", os.environ.get("P19_CAP_REQUESTS", "100"), "--cap-usd", os.environ.get("P19_CAP_USD", "1.0"), "--state", os.environ.get("P19_STATE", str(H / "gateway_state_private.json"))]
L.command = command
sys.argv[0] = str(P12 / "run12.py")
runpy.run_path(str(P12 / "run12.py"), run_name="__main__")
