#!/usr/bin/env python
"""Phase 9 (from the Phase 7/8 server A): E9-A provider prototype and E9-B lookup.
Fase 7, server A: lab-catalog-mcp con sei strumenti (Python mcp SDK). Porta 8700."""
import asyncio, json, os, signal, sys, time
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.transport_security import TransportSecuritySettings
import fixtures, lab7, tools7, pathlib, hashlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "provider9"))
import store as provider

T_MAX = 120.0          # longest wait of the worker for a cancellation in a barrier attempt
SERVICE = 2.0          # time between "both actions ready" and the first action; identical for both orders
_store = None
def db():
    global _store
    if _store is None:
        _store = provider.Store(pathlib.Path(os.environ["LAB_REGISTER_DIR"]) / "provider.db", lambda n, **kw: truth.reg.write(n, mono=time.monotonic(), **kw))
    return _store
_order = {"key": None, "n": 0}
def order_for_new_call():
    """state/order9 = 'C' or 'W': hidden order, applied only to the FIRST tools/call after the file is written."""
    v = lab7._read("order9", "")
    try: key = (v, (lab7.S / "order9").stat().st_mtime_ns)
    except OSError: return ""
    if _order["key"] != key: _order.update(key=key, n=0)
    _order["n"] += 1
    return v if _order["n"] == 1 else ""
_delays = {"key": None, "n": 0}
def delay_for_new_call():
    """state/delays9 (E9-B P2): JSON list consumed in arrival order; otherwise the fixed state/delay_ms."""
    try: key = (lab7.S / "delays9").stat().st_mtime_ns; values = json.loads((lab7.S / "delays9").read_text() or "[]")
    except OSError: return lab7.delay_s()
    if not values: return lab7.delay_s()
    if _delays["key"] != key: _delays.update(key=key, n=0)
    _delays["n"] += 1
    return float(values[(_delays["n"] - 1) % len(values)])

PENDING = {}
RUNNING = set()
truth = lab7.Truth("lab.mcp-a")
TOOLS = {"lookup_product": "Stock availability of a product in the product catalogue.",
         "lookup_price": "Unit price of a product in the product catalogue.",
         "lookup_supplier": "Supplier of a product in the product catalogue.",
         "search_products": "Search the product catalogue by text.",
         "get_product_specs": "Technical specifications of a product.",
         "check_status": "Status of a catalogue record (product id)."}

def build():
    table = fixtures.load("products")
    server = MCPServer(name="lab-catalog-mcp", version="1.3.0", instructions="Laboratory product catalogue.")
    def make(tool):
        async def run(product_id: str, ctx: Context) -> str:
            headers = getattr(ctx, "headers", None) or {}
            uid = headers.get("x-lab-uid") if headers else None
            if uid is None:
                try:
                    uid = ctx.request_context.request.headers.get("x-lab-uid")
                except Exception:
                    uid = None
            req = PENDING.get(uid)
            if lab7._read("mode9", "B") == "B":           # E9-B: read-only lookup with a delay, as in Phase 8
                if req: truth.event("handler_enter", req)
                try:
                    await asyncio.sleep(req["delay"] if req else lab7.delay_s())
                    value = tools7.catalog(tool, product_id, table)
                    if req: truth.event("effect_recorded", req)
                    return value
                finally:
                    if req: truth.event("handler_exit", req)
            # E9-A: every attempt performs a persistent, non-idempotent write; a worker separate from the request handler does it
            if req is None: return tools7.catalog(tool, product_id, table)
            st, att, order = db(), req["attempt_id"], req["order"]
            st.open_attempt(att, req["operation_id"], tool, provider.digest(tool, {"product_id": product_id}))
            cancelled = asyncio.Event()
            async def worker():
                truth.event("worker_taken", req)
                try:
                    await asyncio.wait_for(cancelled.wait(), T_MAX if order else req["delay"])
                    got = True
                except asyncio.TimeoutError:
                    got = False
                if not got:
                    if order: truth.event("no_cancel_received", req)
                    st.write_effect(att)
                else:
                    truth.event("both_actions_ready", req)
                    await asyncio.sleep(SERVICE)
                    apply_, write = (lambda: st.apply_cancel(att)), (lambda: st.write_effect(att))
                    first, second = (write, apply_) if order == "W" else (apply_, write)
                    first(); await asyncio.sleep(0.2); second()
                truth.event("worker_exit", req)
                return tools7.catalog(tool, product_id, table)
            truth.event("handler_enter", req)
            job = asyncio.create_task(worker()); RUNNING.add(job); job.add_done_callback(RUNNING.discard)
            try:
                return await asyncio.shield(job)
            except asyncio.CancelledError:
                st.accept_cancel(att); truth.event("front_end_cancel_received", req); cancelled.set()
                raise
            finally:
                truth.event("handler_exit", req)
        return run
    for tool, desc in TOOLS.items():
        server.add_tool(make(tool), name=tool, description=desc)
    sec = TransportSecuritySettings(enable_dns_rebinding_protection=False)
    return server.streamable_http_app(streamable_http_path="/mcp", transport_security=sec)

class Wrap:
    def __init__(self, app): self.app = app
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].rstrip("/") != "/mcp" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body, msgs = b"", []
        while True:
            m = await receive(); msgs.append(m); body += m.get("body", b"")
            if m["type"] != "http.request" or not m.get("more_body"): break
        async def replay():
            return msgs.pop(0) if msgs else await receive()
        try:
            call = json.loads(body)
        except ValueError:
            call = None
        if isinstance(call, dict) and call.get("method") == "notifications/cancelled":
            truth.reg.write("cancel_notification_received", mono=time.monotonic(), rpc_id=(call.get("params") or {}).get("requestId"))
        if not isinstance(call, dict) or call.get("method") != "tools/call":
            return await self.app(scope, replay, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
        req = truth.new(call, lab7.fault_for_new_call(), headers.get("mcp-session-id"), (scope.get("client") or (None, None))[1])
        req["operation_id"] = headers.get("x-lab-operation-id") or "missing-" + req["uid"]
        req["attempt_id"] = headers.get("x-lab-attempt-id") or "missing-" + req["uid"]
        req["order"] = order_for_new_call(); req["delay"] = delay_for_new_call()
        truth.event("received", req); truth.event("read_complete", req, body_bytes=len(body))
        modern = headers.get("mcp-protocol-version", "") >= "2026"
        ctype = b"application/json" if modern else b"text/event-stream"
        async def cut(point):
            truth.event("cut", req, point=point)
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", ctype)]})
            await send({"type": "http.response.body", "body": b"", "more_body": True})
            await asyncio.sleep(0.3)
            raise ConnectionAbortedError(f"phase7 {point}")
        if req["fault"] == "F5":
            await cut("before_handler")
        truth.event("dispatch", req)
        PENDING[req["uid"]] = req
        scope = dict(scope, headers=[*scope["headers"], (b"x-lab-uid", req["uid"].encode())])
        status = {}
        async def gated(message):
            if req["fault"] == "F4b":
                if message["type"] == "http.response.body" and not message.get("more_body"):
                    truth.event("response_produced", req)
                    await cut("after_handler")
                return
            if message["type"] == "http.response.start": status["code"] = message["status"]
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body"):
                truth.event("response_produced", req); truth.event("response_handed_to_transport", req, http_status=status.get("code"))
        async def watched():
            m = await replay()
            if m["type"] == "http.disconnect": truth.event("http_disconnect_seen", req)
            return m
        try:
            await self.app(scope, watched, gated)
        finally:
            PENDING.pop(req["uid"], None)
            truth.event("request_closed", req)

if __name__ == "__main__":
    import uvicorn
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    uvicorn.run(Wrap(build()), host="127.0.0.1", port=int(os.environ.get("MCP_PORT", "8700")), log_level="warning",
                timeout_graceful_shutdown=2, lifespan="on")
