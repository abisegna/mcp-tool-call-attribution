"""Phase 9 E9-A adapter on the observable boundary (ACTIVE: it adds two headers to every MCP POST towards server A before the
request leaves the proxy; loaded before the extractor so that every view sees what is really sent). Ids are random and opaque."""
import uuid
class OpId:
    def requestheaders(self, flow):
        port = flow.client_conn.sockname[1] if flow.client_conn.sockname else None
        if port != 9700 or flow.request.method != "POST": return
        flow.request.headers.setdefault("x-lab-operation-id", uuid.uuid4().hex)
        flow.request.headers.setdefault("x-lab-attempt-id", uuid.uuid4().hex)
addons = [OpId()]
