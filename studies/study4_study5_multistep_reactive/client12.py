"""12C client schedule. Four synthetic requests per batch (roles from the private driver):
  0 p_context  - ordinary request of the participant, sent when the batch opens
  1 o_context  - request of another client, sent when the batch opens
  2 focal      - focal request, sent after the planned focal delay
  3 p_copy     - the participant's copy of the focal text
control : the copy is sent at a time fixed before the batch (copy_time), whatever happens.
adaptive: the bench signals the actual start of the focal request (local event, outside the capture). From that moment:
          if the participant's context request has already shown its first response content -> send 0.20 s later ("available");
          else wait for that content or for wait_max seconds, whichever comes first, and send 0.20 s later ("event" / "timeout").
First response content visible to the client: AnythingLLM and Flowise (non-streaming API) = the complete HTTP response;
Chat UI (NDJSON stream) = first line of type tool, finalAnswer, or stream with a non-empty token (status, keepAlive, title excluded).
The policy reads nothing else: no B traffic, no model, no private log, no candidates, margins or predictions."""
import json, threading, time, uuid
REACT = 0.20
def send_v07(base, conv, prompt, rec, first):
    bnd = uuid.uuid4().hex
    data = json.dumps({"inputs": prompt, "id": conv["root"], "selectedMcpServerNames": ["lab-catalog", "lab-orders"]})
    body = f"--{bnd}\r\nContent-Disposition: form-data; name=\"data\"\r\n\r\n{data}\r\n--{bnd}--\r\n".encode()
    rec["session"] = conv["id"]; errs = []
    with conv["c"].open("POST", f"/chat/conversation/{conv['id']}", body, {**conv["o"], "Content-Type": f"multipart/form-data; boundary={bnd}"}, 1800) as r:
        for line in r:
            line = line.decode("utf-8", "replace").strip()
            if not line: continue
            x = json.loads(line); k = x.get("type")
            if not first.is_set() and (k in ("tool", "finalAnswer") or (k == "stream" and str(x.get("token", "")).strip("\x00 \n"))):
                rec["first_content_t"] = time.time(); rec["first_content_kind"] = k; first.set()
            if k == "status" and x.get("status") == "error": errs.append(str(x.get("message"))[:200])
            if k == "finalAnswer": rec["answer"] = x.get("text", ""); break
    if "answer" not in rec: raise RuntimeError(f"no final answer {errs}")
def drive_pair(u, app, base, convs, prompts, send):
    roles = ["p_context", "o_context", "focal", "p_copy"]; nconv = len(convs)
    focal_started, first, t_open = threading.Event(), threading.Event(), [None]
    log = {"treatment": u["treatment"], "focal_delay_planned": float(u["focal_delay"]), "copy_time_planned": float(u["copy_time"]), "wait_max": float(u["wait_max"])}
    bar = threading.Barrier(4)
    def task(i):
        rec = {"task_uid": f"{u['unit']}-T{i}", "task_id": f"T{i}", "prompt": prompts[i], "role": roles[i]}
        bar.wait()
        if t_open[0] is None: t_open[0] = time.time()
        t_open0 = t_open[0]
        if i == 2: time.sleep(float(u["focal_delay"]))
        if i == 3:
            if u["treatment"] == "control":
                time.sleep(float(u["copy_time"])); log["branch"] = "open_loop"
            else:
                if not focal_started.wait(1200): log["branch"] = "no_focal_signal"; rec.update(status="not_sent", t0=time.time(), t1=time.time()); return rec
                log["signal_t"] = time.time() - t_open0
                if first.is_set(): log["branch"] = "available"
                else: log["branch"] = "event" if first.wait(float(u["wait_max"])) else "timeout"
                log["decision_t"] = time.time() - t_open0
                time.sleep(REACT)
        rec["t0"] = time.time(); rec["mono_t0"] = time.monotonic()
        if i == 2: focal_started.set(); log["focal_start_t"] = rec["t0"] - t_open0
        if i == 3: log["copy_start_t"] = rec["t0"] - t_open0
        try:
            if app == "V07" and i == 0: send_v07(base, convs[i % nconv], prompts[i], rec, first)
            else: send(app, base, convs[i % nconv], prompts[i], rec)
            rec["status"] = "ok"
        except Exception as e:
            rec["status"] = "task_error"; rec["error"] = f"{type(e).__name__}: {e}"[:300]
        rec["t1"] = time.time(); rec["mono_t1"] = time.monotonic()
        if i == 0:
            if not first.is_set(): rec["first_content_t"] = rec["t1"]; rec["first_content_kind"] = "complete_response"; first.set()
            log["first_content_t"] = rec["first_content_t"] - t_open0; log["first_content_kind"] = rec["first_content_kind"]
        return rec
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(4) as ex: out = list(ex.map(task, range(4)))
    log["t_open"] = t_open[0]
    return out, log
