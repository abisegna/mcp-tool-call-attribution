#!/usr/bin/env python
"""Read-only audit interface of the provider prototype (port 8720). One response = status fields and, when final, the signed receipt."""
import http.server, json, os, pathlib, sqlite3, sys, time, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import receipt
DB = pathlib.Path(os.environ["LAB_REGISTER_DIR"]) / "provider.db"; KEY = pathlib.Path(os.environ["LAB_RECEIPT_KEY"]); TOKEN = "lab-audit-token"

def status(operation, attempt):
    row = None
    if DB.exists():
        c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=5)
        try:
            row = c.execute("SELECT tool, request_digest, state, cancel_accepted, effect_id, decided FROM attempts WHERE attempt_id=? AND operation_id=?", (attempt, operation)).fetchone()
        except sqlite3.OperationalError:
            row = None
        finally:
            c.close()
    base = {"operation_id": operation, "attempt_id": attempt}
    if not row: return {**base, "state": "UNKNOWN", "cancel_accepted": None, "receipt": None}
    tool, dg, state, cancel, effect, decided = row
    rec = None
    if state in receipt.FINAL:
        rec = receipt.sign({"version": "lab-receipt/1", "provider": "lab.mcp-a", **base, "tool": tool, "request_digest": dg, "state": state,
                            "effect_id": effect, "record_ref": f"attempts/{attempt}@{decided:.6f}", "issued": round(time.time(), 3)}, KEY)
    return {**base, "state": state, "cancel_accepted": bool(cancel), "receipt": rec}

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if self.headers.get("Authorization") != f"Bearer {TOKEN}": code, body = 401, {}
        elif u.path == "/v1/attempts": code, body = 200, status(q.get("operation", ""), q.get("attempt", ""))
        else: code, body = 404, {}
        b = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", 8720), H).serve_forever()
