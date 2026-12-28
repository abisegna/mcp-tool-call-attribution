#!/usr/bin/env python
"""Phase 19 gateway = Phase 18 arm C gateway (phase18/C/gateway18C.py) plus one addition that does not touch any request or response: --state FILE keeps the
request and cost counters on disk, so the caps hold for the whole collection of a machine even if the gateway process is restarted.
Original description. Phase 18, arm C: local gateway that stands where llama-server stands (port 8081, behind capture point B) and forwards model requests to the hosted API.
Changes made to a POST .../chat/completions body, and nothing else: "model" -> the fixed snapshot; "max_tokens" renamed "max_completion_tokens" (the snapshot
rejects the old name; same value); "parallel_tool_calls": true. Messages, tools, temperature, stream flag and the response are forwarded unchanged.
GET /health -> 200; GET /v1/models -> the local alias (as llama-server does); any other path -> 404. No built-in tool, no web search, no stored state.
Budget: refuses further model requests (HTTP 429, logged) once --cap-requests or --cap-usd (upper-bound estimate) is reached on this machine.
Private log, one line per model request: time, stream flag, status, latency, token usage when the API returns it, byte sizes, estimated cost - no payload.
The key is never read here: the environment's network proxy injects it."""
import argparse, http.server, json, socketserver, threading, time, urllib.error, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int); ap.add_argument("--alias"); ap.add_argument("--log"); ap.add_argument("--parallel"); ap.add_argument("--seed")
ap.add_argument("--snapshot", default="gpt-5.4-mini-2026-03-17"); ap.add_argument("--cap-requests", type=int, default=100); ap.add_argument("--cap-usd", type=float, default=1.0); ap.add_argument("--state", default=""); A = ap.parse_args()
PIN, POUT = 0.75e-6, 4.50e-6; LOCK = threading.Lock(); ST = {"n": 0, "usd": 0.0}
try: ST.update(json.load(open(A.state))) if A.state else None
except (OSError, ValueError): pass
def save():
    if A.state: open(A.state, "w").write(json.dumps(ST))
def log(d):
    with LOCK, open(A.log, "a") as fh: fh.write(json.dumps(d) + "\n")
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def js(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/health": return self.js(200, {"status": "ok"})
        if p.endswith("/models"): return self.js(200, {"object": "list", "data": [{"id": A.alias, "object": "model", "owned_by": "gateway"}]})
        self.js(404, {"error": {"message": "not served by the gateway"}})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); body = self.rfile.read(n)
        if not self.path.split("?")[0].endswith("/chat/completions"): return self.js(404, {"error": {"message": "not served by the gateway"}})
        with LOCK:
            if ST["n"] >= A.cap_requests or ST["usd"] >= A.cap_usd: stop = True
            else: stop = False; ST["n"] += 1; save()
        if stop:
            log({"t": time.time(), "refused": "budget cap reached", "requests": ST["n"], "usd_upper": round(ST["usd"], 4)}); return self.js(429, {"error": {"message": "experiment budget cap reached", "type": "gateway_cap"}})
        j = json.loads(body); changed = {"model": [j.get("model"), A.snapshot], "max_tokens_renamed": "max_tokens" in j, "parallel_tool_calls_before": j.get("parallel_tool_calls", "absent")}
        j["model"] = A.snapshot; j["parallel_tool_calls"] = True
        if "max_tokens" in j: j["max_completion_tokens"] = j.pop("max_tokens")
        out = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode(); t0 = time.time(); usage = None; nb = 0
        req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=out, headers={"Content-Type": "application/json", "Authorization": "Bearer proxy-injected"})
        try: r = urllib.request.urlopen(req, timeout=600); code = r.status
        except urllib.error.HTTPError as e: r = e; code = e.code
        except OSError as e:
            log({"t": t0, "error": type(e).__name__}); return self.js(502, {"error": {"message": "gateway upstream error"}})
        self.send_response(code); ct = r.headers.get("Content-Type", "application/json"); self.send_header("Content-Type", ct)
        if j.get("stream") and code == 200:
            self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            while True:
                b = r.read1(65536)
                if not b: break
                nb += len(b); self.wfile.write(b"%x\r\n" % len(b) + b + b"\r\n"); self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n"); self.wfile.flush()
        else:
            b = r.read(); nb = len(b); self.send_header("Content-Length", str(nb)); self.end_headers(); self.wfile.write(b); self.wfile.flush()
            try: usage = json.loads(b).get("usage")
            except ValueError: pass
        cost = (usage["prompt_tokens"] * PIN + usage["completion_tokens"] * POUT) if usage else (len(out) / 3 * PIN + nb / 3 * POUT)
        with LOCK: ST["usd"] += cost; save()
        log({"t": t0, "status": code, "stream": bool(j.get("stream")), "latency_s": round(time.time() - t0, 3), "changed": changed, "usage": {k: usage[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens") if k in usage} if usage else None,
             "bytes_request": len(out), "bytes_response": nb, "cost_usd": round(cost, 6), "cost_basis": "usage" if usage else "upper bound from bytes", "requests_so_far": ST["n"], "usd_upper_so_far": round(ST["usd"], 4)})
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
if __name__ == "__main__": S(("127.0.0.1", A.port), H).serve_forever()
