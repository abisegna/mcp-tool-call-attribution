"""Phase 11 fault BADJSON: corrupts the arguments of the first tool call emitted by the model after state/badjson is armed.
Runs in its own mitmdump BETWEEN the model and the observer, so the observer sees exactly what the application receives."""
import pathlib, os, json, time
S = pathlib.Path(os.environ["BADJSON_STATE"])
LOG = pathlib.Path(os.environ["BADJSON_LOG"])
MARK = b'"arguments":"'

def responseheaders(flow):
    if not flow.request.path.endswith("/chat/completions"): return
    def edit(chunk: bytes) -> bytes:
        if S.exists() and MARK + b"{" in chunk:
            S.unlink()
            LOG.write_text(json.dumps({"t": time.time(), "path": flow.request.path}) + "\n")
            return chunk.replace(MARK + b"{", MARK + b"%", 1)      # same length: Content-Length stays valid
        return chunk
    flow.response.stream = edit
