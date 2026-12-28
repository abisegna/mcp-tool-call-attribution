#!/usr/bin/env python3
"""Fault controller for the live pilot (runs beside one unit of the unchanged runner; never read by any attribution method).
fault_watch.py UNIT_DIR KIND OFFSET_S APP
Waits for the first tool call executed in the unit (first line of registers/gt7_a.jsonl), sleeps OFFSET_S, injects the fault and writes
fault_log.json (out of band: kind, wall-clock times, what was killed and restarted). When the runner starts its teardown the processes
relaunched here are stopped. KIND: none | app_restart | mcp_restart | capture_restart_B | model_restart"""
import json, os, pathlib, signal, subprocess, sys, time
d, kind, offset, app = pathlib.Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4]
NAMES = {"V06": "lab-v06-anythingllm", "V07": "lab-v07-chatui", "V08": "lab-v08-flowise"}; PAT = {"mcp_restart": "synthetic_services/mcp_a9.py", "capture_restart_B": "reverse:http://127.0.0.1:8700@9700", "model_restart": "llama-server"}
log = {"kind": kind, "offset_s": offset, "app": app, "armed": time.time()}; mine = []
def find(pat):
    for p in pathlib.Path("/proc").iterdir():
        if p.name.isdigit():
            try: cmd = (p / "cmdline").read_bytes().split(b"\0")
            except OSError: continue
            if pat.encode() in b" ".join(cmd) and int(p.name) != os.getpid(): return int(p.name), [c.decode() for c in cmd if c]
    return None, None
def relaunch(pat, down=1.0):
    pid, cmd = find(pat)
    if pid is None: log["error"] = f"process not found: {pat}"; return
    env = dict(x.split("=", 1) for x in (pathlib.Path(f"/proc/{pid}/environ").read_bytes().decode(errors="replace").split("\0")) if "=" in x); cwd = os.readlink(f"/proc/{pid}/cwd")
    log["killed_pid"] = pid; log["t_kill"] = time.time(); os.kill(pid, signal.SIGKILL); time.sleep(down)
    p = subprocess.Popen(cmd, env=env, cwd=cwd, stdout=open(d / f"relaunched_{kind}.log", "a"), stderr=subprocess.STDOUT, start_new_session=True); mine.append(p); log["t_relaunch"] = time.time(); log["relaunched_pid"] = p.pid
reg = d / "registers/gt7_a.jsonl"; t0 = time.time()
while not (reg.exists() and reg.stat().st_size > 0):
    if time.time() - t0 > 1500 or (d / "unit.json").exists(): log["error"] = "no tool call seen"; break
    time.sleep(0.05)
if "error" not in log and kind != "none":
    log["first_tool_call_seen"] = time.time(); time.sleep(offset)
    if kind == "app_restart":
        log["t_kill"] = time.time(); r = subprocess.run(["docker", "restart", "-t", "0", NAMES[app]], capture_output=True, text=True); log["t_relaunch"] = time.time(); log["docker_rc"] = r.returncode
    else: relaunch(PAT[kind])
(d / "fault_log.json").write_text(json.dumps(log, indent=1))
while not ((d / "app_stdout.log").exists() or (d / "unit.json").exists()) and time.time() - t0 < 2400: time.sleep(0.2)
for p in mine:
    try: os.killpg(p.pid, signal.SIGTERM)
    except OSError: pass
log["stopped_relaunched"] = time.time(); (d / "fault_log.json").write_text(json.dumps(log, indent=1))
