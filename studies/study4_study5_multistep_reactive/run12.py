#!/usr/bin/env python
"""Phase 12 runner = Phase 11 runner (generated from phase11/run11.py by make_run12.py; lab files stay in phase11/work) plus the
12C client schedule (arm "pair": context tasks, focal task, participant copy; open-loop control or reactive policy).
run12.py MANIFEST OUT [--only UNIT ...] [--app APP].
A scientific batch is never repeated: an existing unit directory is skipped whatever its status."""
import argparse, concurrent.futures as cf, csv, hashlib, json, os, pathlib, shutil, subprocess, sys, threading, time, traceback, urllib.parse, uuid
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P11 = H.parent / "phase11"; W = P11 / "work"
sys.path.insert(0, str(P11)); sys.path.insert(0, str(H))
import client12
import run8base as B8
from run8base import http, drive, new_conv, send, Engine, meminfo, cputime, now, L, capture, config, P3, PY, STATE, REG, TEMPERATURE
NAMES = {"V06": "lab-v06-anythingllm", "V07": "lab-v07-chatui", "V08": "lab-v08-flowise", "V09": "lab-v09-ragflow"}
jl = lambda p: [json.loads(l) for l in open(p) if l.endswith("\n")] if p.exists() else []
rbody = lambda r: "".join(c[1] for c in r.get("request_chunks", []))

# ----------------------------------------------------------------
def run_unit(u, out):
    uid, app = u["unit"], u["app"]; d = out / "units" / uid
    (d / "registers").mkdir(parents=True)
    meta = {**u, "started": now(), "mono0": time.monotonic(), "temperature_requested": float(TEMPERATURE), "tasks_private": []}
    (STATE / "mode9").write_text("B"); (STATE / "delay_ms").write_text(str(u["delay_ms"])); (STATE / "delays9").write_text(u["delays"] or "[]")
    (STATE / "order9").write_text(""); (STATE / "fault7").write_text("F0"); (STATE / "receipt8").write_text("0")
    (STATE / "badjson").unlink(missing_ok=True)
    alias = L.MODELS[u["model"]]["alias"]; capture.ensure_ca()
    env = {"PYTHONDONTWRITEBYTECODE": "1", "LAB_FIXTURE_SET": "validation", "LAB_ALLOW_VALIDATION": "1", "LAB_REGISTER_DIR": str(d / "registers"),
           "LAB_TEMPERATURE": TEMPERATURE, "LAB_SEED": str(u["seed"]), "LAB_APP_ID": app, "LAB_MODEL_ALIAS": alias, "LAB_MODEL_ID": u["model"],
           "LAB_MODEL_URL": "http://127.0.0.1:9081/v1", "LAB_MCP_A_URL": "http://127.0.0.1:9700/mcp", "LAB_MCP_B_URL": "http://127.0.0.1:9710/mcp",
           "LAB_ARTIFACTS_DIR": str(d), "ORCH_PYTHON": PY, "LAB_NO_PROXY": "localhost,127.0.0.1,::1",
           "LAB_CA_FILE": str(capture.confdir() / "lab-ca-public.pem")}
    os.environ.update(env)
    cfg = config.load_app(app)
    base = f"http://127.0.0.1:{cfg['ports']['c_listen']}"
    os.environ["LAB_PUBLIC_URL"] = base
    procs, views, low = [], [], [meminfo()]
    stop = threading.Event()
    def sample():
        while not stop.wait(1): low.append(meminfo())
    threading.Thread(target=sample, daemon=True).start()
    c0, w0 = cputime(), time.time()
    staging = d / "capture"; staging.mkdir()
    status = "setup_failed"
    try:
        for i, sv in enumerate(("synthetic_services/mcp_a9.py", "synthetic_services/mcp_b7.py")):
            procs.append(subprocess.Popen([PY, sv], cwd=W, stdout=open(d / f"svc_{i}.log", "w"), stderr=subprocess.STDOUT))
        for port in (8700, 8710):
            if not capture.wait_port(port, 30): raise RuntimeError(f"service not listening {port}")
        if app != "control":
            Engine.ensure(u["model"], u["slots"], u["seed"], d / "llama.log")
        model_up = 8082 if u["fault"] == "BADJSON" else 8081
        b = ["regular@9900", f"reverse:http://127.0.0.1:{model_up}@9081", "reverse:http://127.0.0.1:8700@9700", "reverse:http://127.0.0.1:8710@9710"]
        specs = [("B", b), ("C", [f"reverse:http://127.0.0.1:{cfg['ports']['app']}@{cfg['ports']['c_listen']}"])]
        t0 = time.time()
        for obs, modes in specs:
            v = capture.View(obs, modes)
            venv = capture.clean_env({"RUN_ID": "obs-" + uuid.uuid4().hex[:8], "APP_ID": "NA", "SCENARIO": "NA", "REPLICA": "0", "CONDITION": "NA", "OBS_POINT": obs,
                                      "OUT_DIR": str(staging), "T0": f"{t0:.6f}", "LAB_ALIASES": json.dumps(capture.aliases_for(cfg, condition="R0")),
                                      "LAB_ALLOW": "[]", "EGRESS_ALLOW": "loopback", "DEST_MAP": ""})
            I = W / "instrumentation"
            addons = [W / "orchestration/egress_addon.py", capture.extractor_addon(), I / "adapter_addon.py", I / "private_addon.py", I / "raw_addon.py"]
            v.start(venv, addons, d / f"mitmdump_{obs}.log"); views.append(v)
        if u["fault"] == "BADJSON":                       # injector between model and observer
            benv = dict(os.environ, BADJSON_STATE=str(STATE / "badjson"), BADJSON_LOG=str(d / "registers/badjson.json"))
            procs.append(subprocess.Popen([capture.mitmdump_bin(), "-q", "--set", f"confdir={capture.confdir()}", "--mode", "reverse:http://127.0.0.1:8081@8082",
                                           "-s", str(P11 / "lab/badjson_addon.py")], env=benv, stdout=open(d / "injector.log", "w"), stderr=subprocess.STDOUT))
            if not capture.wait_port(8082, 30): raise RuntimeError("injector not listening")
        register = REG / "app_register.jsonl"; register.write_text(""); register.chmod(0o666)
        if app != "control":
            ad = next((W / "applications").glob(f"{app}_*"))
            def sh(script, *a, interp="bash"):
                r = subprocess.run([interp, str(ad / script), *a], cwd=ad, env=dict(os.environ), capture_output=True, text=True, timeout=900)
                (d / f"{script}.log").write_text(r.stdout[-20000:] + r.stderr[-20000:])
                if r.returncode: raise RuntimeError(f"{script} rc={r.returncode}: {(r.stdout + r.stderr)[-300:]}")
            sh("reset.sh"); sh("up.sh")
            sh("ready.py", "--base-url", f"http://127.0.0.1:{cfg['ports']['app']}", "--timeout", "600", interp=PY)
            time.sleep(12)
        status = "completed"
        if u["fault"] in ("E500", "TMO"): (STATE / "fault7").write_text(u["fault"])
        if u["fault"] == "BADJSON": (STATE / "badjson").write_text("armed")
        meta["window_t0"] = time.time()
        def one(task_id, prompt, fn, barrier=None):
            rec = {"task_uid": f"{uid}-{task_id}", "task_id": task_id, "prompt": prompt}
            if barrier: barrier.wait()
            rec["t0"] = time.time(); rec["mono_t0"] = time.monotonic()
            try:
                fn(prompt, rec); rec["status"] = "ok"
            except Exception as e:
                rec["status"] = "task_error"; rec["error"] = f"{type(e).__name__}: {e}"[:300]
            rec["t1"] = time.time(); rec["mono_t1"] = time.monotonic()
            return rec
        n = u["tasks"]; nconv = 1 if u["conversation"] == "shared" else n
        prompts = json.loads(u["prompts"]); convs = [new_conv(app, base) for _ in range(nconv)]
        if u["arm"] in ("pair", "smokepair"):
            meta["tasks_private"], meta["policy_log"] = client12.drive_pair(u, app, base, convs, prompts, send)
        else:
            bar = threading.Barrier(n); offs = json.loads(u["arrivals"]) if u["arrivals"] else [0.0] * n
            roles = json.loads(u["roles"]) if u["roles"] else [""] * n
            def go(i):
                def fn(p, r):
                    time.sleep(offs[i]); r["t0"] = time.time(); r["mono_t0"] = time.monotonic(); r["role"] = roles[i]
                    send(app, base, convs[i % nconv], p, r)
                return one(f"T{i}", prompts[i], fn, bar)
            with cf.ThreadPoolExecutor(n) as ex:
                meta["tasks_private"] = list(ex.map(go, range(n)))
        for i, t in enumerate(meta["tasks_private"]): t["conversation_index"] = i % nconv
        time.sleep(6)
        meta["window_t1"] = time.time()
    except Exception as e:
        meta["error"] = f"{type(e).__name__}: {e}"[:600]; meta["traceback"] = traceback.format_exc()[-1500:]
        status = "setup_failed" if status == "setup_failed" else "run_failed"
    finally:
        for v in views: v.stop()
        if True:
            if (REG / "app_register.jsonl").exists(): shutil.copy(REG / "app_register.jsonl", d / "app_register.jsonl")
            subprocess.run(f"docker logs {NAMES[app]} > '{d}/app_stdout.log' 2>&1", shell=True, timeout=120)
            ad = next((W / "applications").glob(f"{app}_*"))
            subprocess.run(["bash", str(ad / "down.sh")], cwd=ad, env=dict(os.environ), capture_output=True, timeout=600)
        for p in procs: p.terminate()
        for p in procs:
            try: p.wait(10)
            except subprocess.TimeoutExpired: p.kill()
        stop.set()
        (STATE / "fault7").write_text("F0"); (STATE / "badjson").unlink(missing_ok=True)
        for f in staging.iterdir(): shutil.move(str(f), str(d / f.name))
        staging.rmdir(); (STATE / "order9").write_text(""); (STATE / "delays9").write_text("[]")
    meta.update(status=status, finished=now(), duration_s=round(time.time() - w0, 1), cpu_s=round(cputime() - c0, 1),
                mem_available_min_gib=round(min(low), 2), disk_free_gib=round(shutil.disk_usage("/").free / 2**30, 2))
    (d / "unit.json").write_text(json.dumps(meta, indent=1))
    return meta

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("manifest"); ap.add_argument("out"); ap.add_argument("--only", nargs="*"); ap.add_argument("--app"); ap.add_argument("--arm", nargs="*")
    a = ap.parse_args(); out = pathlib.Path(a.out).resolve(); bad = 0
    for u in csv.DictReader(open(a.manifest)):
        for k in ("order", "tasks", "seed", "slots", "delay_ms"): u[k] = int(u[k])
        if (a.only and u["unit"] not in a.only) or (a.app and u["app"] != a.app) or (a.arm and u["arm"] not in a.arm): continue
        if (out / "units" / u["unit"]).exists(): continue
        m = run_unit(u, out)
        errs = sum(t.get("status") != "ok" for t in m["tasks_private"])
        print(f"{now()[11:19]} {u['unit']} {m['status']} {m['duration_s']}s task_err={errs} mem={m['mem_available_min_gib']}", flush=True)
        if m["status"] != "completed":
            with open(out / "setup_failures.jsonl", "a") as fh: fh.write(json.dumps({"unit": u["unit"], "status": m["status"], "error": m.get("error")}) + "\n")
            Engine.stop(); bad += 1
            if bad >= 3: print("STOP three consecutive units not completed", flush=True); sys.exit(2)
        else: bad = 0
    Engine.stop()

if __name__ == "__main__":
    try: main()
    finally: Engine.stop()
