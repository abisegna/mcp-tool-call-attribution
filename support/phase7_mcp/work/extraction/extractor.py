#!/usr/bin/env python3
"""flows.jsonl -> evidence.jsonl. Funzione pura extract(flow_record, rules).

Modello dati (separazione): identità (proposed_identity) / versione (declared_version + version_source) / attributo (attributes)
/ fonte (evidence_family, evidence_locator, declarant, direction) / contatto (record.contact) / invocazione (assertion
invoked|model_tool_call, mcp_events) / esecuzione (MAI da HTTP: model.executed=null, solo dai registri indipendenti).
assertion ∈ identity, contact, listed, exposed_to_model, model_tool_call, invoked, completed, error, model_requested, model_declared.
Legge solo il dizionario congelato. Nessun punteggio di confidenza; i conflitti sono conservati.

CLI: extractor.py flows.jsonl -o evidence.jsonl [--rules config/normalization.yaml]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
from common import canonical, clean, valid_version  # noqa: E402

CODE_FILES = ("common.py", "decode.py", "parsers.py", "body.py", "record.py", "extractor.py", "addon.py")
_PRODUCT = re.compile(r"([A-Za-z@][A-Za-z0-9_.+\-]*)(?:/\s?([0-9A-Za-z][0-9A-Za-z.\-+_~]*))?")
_VISIBLE = (common.REDACTED, common.PRESENT, "")


def extractor_version(rules: dict) -> str:
    h = hashlib.sha256()
    here = os.path.dirname(os.path.abspath(__file__))
    for f in CODE_FILES:
        with open(os.path.join(here, f), "rb") as fh:
            h.update(fh.read())
    h.update(rules["_hash"].encode())
    return h.hexdigest()


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def dest_class(d: str) -> str:
    d = d or ""
    if d.startswith("lab.gateway."):
        return "gateway"
    if d == "lab.model-server":
        return "model_server"
    if d.startswith("lab.mcp"):
        return "mcp_server"
    if d.startswith("lab.app."):
        return "application"
    return "remote_service"


class Ctx:
    def __init__(self, rec, rules):
        self.rec, self.rules = rec, rules
        self.out: list[dict] = []
        self.conflicts: list[dict] = []
        self.mcp_events: list[dict] = []
        self.revisions: list[str] = []
        self.dest = rec.get("destination_id") or ""
        self.cls = dest_class(self.dest)
        view = rec.get("observation_point")
        self.req_decl = "experiment_driver" if view == "C" else "client_library"
        self.resp_decl = {"gateway": "gateway", "model_server": "model_server", "mcp_server": "mcp_server",
                          "application": "application"}.get(self.cls, "upstream_server")

    def add(self, entity_type, identity, family, locator, direction, *, raw=None, version=None, version_source=None,
            assertion="identity", declarant=None, attributes=None, declarative=True, canon=True):
        ident = canonical(identity, self.rules) if canon else clean(identity, 120)
        if not ident:
            return None
        attrs = dict(attributes or {})
        ver = valid_version(version)
        if version not in (None, "") and ver is None:
            attrs["version_rejected"] = clean(version, 40)
        ev = {"entity_type": entity_type, "proposed_identity": ident, "raw_value": clean(identity if raw is None else raw),
              "declared_version": ver, "version_source": version_source if ver else None, "evidence_family": family,
              "evidence_locator": clean(locator, 160), "declarant": declarant or (self.req_decl if direction == "request" else self.resp_decl),
              "direction": direction, "assertion": assertion, "is_declarative": declarative, "attributes": attrs,
              "destination_id": self.dest}
        self.out.append(ev)
        return ev

    def software(self, name, family, locator, direction, **kw):
        return self.add("package_or_server", name, family, locator, direction, **kw)

    def conflict(self, ctype, values):
        c = {"type": ctype, "values": sorted({clean(v, 80) for v in values})}
        if c not in self.conflicts:
            self.conflicts.append(c)


def products(value: str, rules: dict):
    if value in _VISIBLE:
        return []
    ignore = set(rules["ua_ignore"])
    out = []
    for m in _PRODUCT.finditer(re.sub(r"\([^)]*\)", " ", value)):
        name = m.group(1).lower().strip(".-+")
        if len(name) < 2 or name in ignore:
            continue
        ver = None if name in rules["protocol_suffix_products"] else m.group(2)
        out.append((name, ver, m.group(0).strip()))
    return out


def split_versioned(text: str):
    t = re.sub(r"\(.*?\)|https?://\S+", " ", str(text)).strip()
    m = re.match(r"^([A-Za-z][A-Za-z0-9_.\-]*(?:\s+[A-Za-z][A-Za-z0-9_.\-]*)?)\s*(?:version\s+|v(?=\d))?[/ ]?\s*(\d[0-9A-Za-z.\-+_]*)?$", t)
    return (m.group(1).strip().lower(), m.group(2)) if m else (t.lower()[:80], None)


# --- intestazioni e cookie ----------------------------------------------------
def headers(c: Ctx):
    r = c.rules
    resp, req = c.rec.get("response_headers") or {}, c.rec.get("request_headers") or {}
    for h in r["product_headers"]:
        val = resp.get(h)
        if val in _VISIBLE or val is None:
            continue
        loc = f"response.header.{h}"
        if h == "x-generator":
            name, ver = split_versioned(val)
            c.software(name, "header", loc, "response", raw=val, version=ver, version_source="header")
        elif h in ("x-aspnet-version", "x-aspnetmvc-version"):
            c.software(h[2:-8], "header", loc, "response", raw=val, version=val, version_source="header")
        else:
            prods = products(val, r)
            for name, ver, raw in prods:
                c.software(name, "header", loc, "response", raw=raw, version=ver, version_source="header")
            if len({canonical(p[0], r) for p in prods}) > 1:
                c.conflict("multiple_identities", [p[2] for p in prods])
    for h, val in resp.items():
        m = re.match(r"^x-([a-z0-9\-]+?)-version$", h)
        if m and h not in r["product_headers"] and m.group(1) not in r["version_header_excluded"] and val not in _VISIBLE:
            c.software(m.group(1), "header", f"response.header.{h}", "response", raw=val, version=val, version_source="header")
    for hop in (resp.get("via") or "").split(","):
        toks = hop.split()
        if len(toks) >= 2:
            for name, ver, _ in products(" ".join(toks[1:]), r):
                c.software(name, "header", "response.header.via", "response", raw=hop.strip(), version=ver,
                           version_source="header", declarant="gateway")
    for h, ident in r["presence_headers"].items():
        if h in resp:
            c.software(ident, "header", f"response.header.{h}", "response", raw=f"{h}: present",
                       declarant="gateway" if ident in r["gateway_presence"] else None)
    for h in r["ai_service_presence"]:
        if h in resp:
            c.add("ai_service", "openai-compatible-api", "header", f"response.header.{h}", "response", raw=f"{h}: present")
    for marker, ident in r["link_markers"].items():
        if marker in resp.get("link", ""):
            c.software(ident, "header", "response.header.link", "response", raw=resp["link"])
    ua = req.get("user-agent")
    if ua and ua not in _VISIBLE:
        ua = re.sub(r"(?i)\b(?:async)?openai/(python|js|node)\s+(\d[0-9A-Za-z.\-+_]*)",
                    lambda m: f"openai-{m.group(1).lower()}/{m.group(2)}", ua)
        browser = "mozilla/" in ua.lower()
        known = set(r["ua_known_unversioned"])
        for name, ver, raw in products(ua, r):
            if browser and name != "lab-scenario-driver":
                continue
            if name in known or ver is not None:
                c.software(name, "header", "request.header.user-agent", "request", raw=raw, version=ver, version_source="ua")
    if req.get("x-stainless-package-version") not in (None, *_VISIBLE):
        lang = req.get("x-stainless-lang", "").lower()
        name = {"python": "openai-python", "js": "openai-node"}.get(lang, "openai-sdk")
        v = req["x-stainless-package-version"]
        c.software(name, "header", "request.header.x-stainless-package-version", "request", raw=v, version=v, version_source="header")
    if req.get("x-stainless-runtime") not in (None, *_VISIBLE):
        v = req.get("x-stainless-runtime-version")
        c.software(req["x-stainless-runtime"], "header", "request.header.x-stainless-runtime", "request", version=v, version_source="header")


def cookies(c: Ctx):
    for names, loc, direction in ((c.rec.get("set_cookie_names") or [], "response.set_cookie", "response"),
                                  (c.rec.get("cookie_names") or [], "request.cookie", "request")):
        for n in names:
            for pat, ident in c.rules["cookies"]:
                if pat.search(n):
                    c.software(ident, "cookie_name", f"{loc}.{n[:60]}", direction, raw=n, declarative=False,
                               declarant=c.resp_decl)
                    break


# --- HTML / JS / feed / endpoint di versione ----------------------------------
def assets(c: Ctx, ex: dict):
    r = c.rules
    platforms = {}                      # piattaforma -> versione dichiarata nella stessa pagina
    for g in ex.get("meta_generator") or []:
        name, ver = split_versioned(g)
        if valid_version(ver):
            platforms[canonical(name, r)] = valid_version(ver)
    items = []
    for a in ex.get("assets") or []:
        pc, base = a.get("path_class") or "", a.get("basename") or ""
        stem = re.sub(r"\.min$", "", base.rsplit(".", 1)[0] if "." in base else base).lower()
        lib = r["asset_libs"].get(stem)
        if not lib:
            m = re.search(r"/wp-includes/js/(?!dist/)([^/]+)/(?:([^/]+)/)?", pc)
            if m:
                lib = "jquery-ui" if m.group(1) == "jquery" and m.group(2) == "ui" else r["asset_libs"].get(m.group(1).lower())
        plat = next((p for pat, p in r["platform_assets"] if pat.search(pc)), None)
        items.append((a, stem, lib, plat))
        if plat and not lib and valid_version(a.get("ver")):
            platforms.setdefault(plat, valid_version(a.get("ver")))
    seen = set()
    for a, stem, lib, plat in items:
        ver, pc = a.get("ver"), a.get("path_class") or ""
        good = valid_version(ver)
        attrs, ident, version = {}, None, ver
        wp = re.search(r"/wp-content/(plugins|themes|mu-plugins)/([^/]+)", pc)
        if wp:
            ident = f"wp-{wp.group(1)[:-1]}:{re.sub(r'(\.min)?\.(js|css)$', '', wp.group(2).lower())}"
        elif lib:
            ident = lib
            hint = next((p for p in platforms.values() if p == good), None)
            if hint:
                attrs["platform_version_hint"], version = hint, None
        elif plat:
            ident = plat if good else None
        elif good and stem and stem not in r["generic_stems"] and not re.search(r"[-_.][0-9a-z_]{6,}$", stem):
            ident = stem
        if not ident or (ident, version, stem) in seen:
            continue
        seen.add((ident, version, stem))
        c.software(ident, "body", f"response.body.asset.{a.get('basename')}", "response",
                   raw=f"{a.get('basename')}?ver={ver}" if ver else a.get("basename"), version=version,
                   version_source="query_ver", attributes=attrs)


def body_documents(c: Ctx):
    ex = c.rec.get("response_body_excerpt") or {}
    for key, loc in (("meta_generator", "generator"), ("meta_application_name", "application-name")):
        for g in ex.get(key) or []:
            name, ver = split_versioned(g)
            c.software(name, "body", f"response.body.meta.{loc}", "response", raw=g, version=ver, version_source="meta_generator")
    assets(c, ex)
    for b in ex.get("banners") or []:
        c.software(b["name"], "body", "response.body.banner", "response", raw=f"{b['name']} v{b['version']}",
                   version=b["version"], version_source="literal", declarant="application")
    for g in ex.get("feed_generator") or []:
        c.software(g["name"], "body", "response.body.feed.generator", "response", version=g.get("version"),
                   version_source="literal", raw=f"{g['name']} {g.get('version', '')}".strip())
    bi = ex.get("buildInfo") or {}
    commit = ex.get("commit") or bi.get("commit")
    for loc, v in (("version", ex.get("version")), ("pkgVersion", ex.get("pkgVersion")), ("buildInfo.version", bi.get("version"))):
        if not valid_version(v) or ex.get("jsonrpc") or not re.search(c.rules["version_endpoint"], c.rec.get("path_class") or ""):
            continue
        if c.dest and not c.dest.startswith("unmapped:"):
            ident = c.dest[len("lab.app."):] if c.cls == "application" and c.dest != "lab.app.target" else c.dest
            c.software(ident, "structured_metadata", f"response.body.{loc}", "response", raw=v, version=str(v),
                       version_source="json_field", attributes={"commit": commit} if commit else None)


# --- modello ------------------------------------------------------------------
def messages(rec) -> list[tuple[str, dict]]:
    out = []
    ex = rec.get("response_body_excerpt") or {}
    if ex:
        out += [(f"response.body", m) for m in ex.get("batch") or [ex]]
    for i, e in enumerate(rec.get("sse_events") or []):
        out += [(f"sse.event[{i}]", m) for m in e.get("batch") or [e]]
    return out


def model_and_tools(c: Ctx) -> dict:
    q = c.rec.get("request_body_excerpt") or {}
    req_model = q.get("model") if isinstance(q.get("model"), str) else None
    declared: list[str] = []
    if req_model:
        c.add("ai_model", req_model, "ai_json", "request.body.model", "request", assertion="model_requested")
    seen_tools, ai_service, fingerprint = set(), False, None
    for loc, m in messages(c.rec):
        model = m.get("model")
        if isinstance(model, str):
            if model not in declared:
                declared.append(model)
                c.add("ai_model", model, "sse" if loc.startswith("sse") else "ai_json", f"{loc}.model", "response",
                      assertion="model_declared")
        for n in m.get("tool_call_names") or []:
            if n not in seen_tools:
                seen_tools.add(n)
                tool(c, n, f"{loc}.choices[].tool_calls[].function.name", "response", "model_tool_call")
        fingerprint = fingerprint or m.get("system_fingerprint")
        ai_service = ai_service or "usage" in m or str(m.get("object", "")).startswith(("chat.completion", "text_completion", "embedding"))
        for mid in m.get("data_model_ids") or []:
            c.add("ai_model", mid, "ai_json", f"{loc}.data[].id", "response", assertion="listed")
    for n in q.get("tools_function_names") or []:
        tool(c, n, "request.body.tools[].function.name", "request", "exposed_to_model")
    attrs = {}
    if fingerprint:
        if re.match(r"^b\d+-[0-9a-f]+$", fingerprint):      # llama.cpp: build del motore, mai versione (D-FP)
            c.software("llama.cpp", "ai_json", "response.body.system_fingerprint", "response",
                       raw=fingerprint, attributes={"build_id": fingerprint}, declarant="model_server")
        attrs["system_fingerprint"] = clean(fingerprint, 80)
    if ai_service or fingerprint or (req_model and declared):
        c.add("ai_service", c.dest, "ai_json", "response.body", "response", canon=False, attributes=attrs,
              declarative=False)
    if len(declared) > 1:
        c.conflict("model_changed_in_stream", declared)
    if req_model and declared and any(canonical(d, c.rules) != canonical(req_model, c.rules) for d in declared):
        c.conflict("model_mismatch", [req_model, *declared])
    return {"configured": None, "requested": req_model, "declared": declared, "executed": None}


def tool(c: Ctx, name, locator, direction, assertion, family="ai_json"):
    """Identità = corrispondenza esatta (dizionario). Una regola generale produce solo un candidato, mai sul filo MCP;
    lo applica resolve_tool_names quando è univoco."""
    canon = c.rules["tool_aliases"].get(str(name).lower())
    attrs = {"tool_alias": clean(name, 120)} if canon else None
    if canon is None and family == "ai_json":
        cands = {(m.group(1), rule_id) for rule_id, pat in c.rules.get("tool_name_rules") or []
                 if (m := pat.match(str(name)))}
        if len({n for n, _ in cands}) == 1:
            cand, rule = sorted(cands)[0]
            attrs = {"tool_name_candidate": cand, "tool_name_rule": rule}
    c.add("mcp_tool", canon or name, family, locator, direction, raw=name, assertion=assertion,
          attributes=attrs, canon=False, declarative=False)


def resolve_tool_names(records: list[dict], rules: dict) -> list[dict]:
    """Passo per run (records = flussi di UN run). Restituisce copie; il candidato sostituisce il nome esatto solo se
    esiste sul filo MCP e un solo nome lato modello vi corrisponde. attributes.tool_name_match: exact | rule_unique |
    ambiguous | unconfirmed."""
    out = copy.deepcopy(records)
    items = [e for r in out for e in r.get("evidence") or [] if e["entity_type"] == "mcp_tool"]
    wire = {e["proposed_identity"] for e in items if str(e["evidence_family"]).startswith("mcp")}
    model = [e for e in items if e["evidence_family"] == "ai_json"]
    target = lambda e: (e.get("attributes", {}).get("tool_name_candidate")
                        if e["proposed_identity"] not in wire else None) or e["proposed_identity"]
    sources: dict = {}
    for e in model:
        sources.setdefault(target(e), set()).add(str(e.get("raw_value", e["proposed_identity"])).lower())
    for e in model:
        name, t = e["proposed_identity"], target(e)
        if name in wire:
            match = "exact"
        elif t == name or t not in wire:
            match = "unconfirmed"
        elif len(sources[t]) > 1:
            match = "ambiguous"
        else:
            match, e["proposed_identity"] = "rule_unique", t
        e.setdefault("attributes", {})["tool_name_match"] = match
    return out


# --- MCP ----------------------------------------------------------------------
MCP_METHODS = {
    "initialize": "initialize", "notifications/initialized": "initialized", "server/discover": "discover",
    "tools/list": "tools_list", "tools/call": "tool_invoked", "subscriptions/listen": "listen", "ping": "ping",
    "resources/list": "resources_list", "resources/read": "resource_read", "resources/templates/list": "resources_list",
    "prompts/list": "prompts_list", "prompts/get": "prompt_get", "completion/complete": "completion",
    "logging/setLevel": "logging", "resources/subscribe": "subscribe", "resources/unsubscribe": "unsubscribe"}


def mcp(c: Ctx):
    rec = c.rec
    qh, rh = rec.get("request_headers") or {}, rec.get("response_headers") or {}
    q = rec.get("request_body_excerpt") or {}
    requests = q.get("batch") or ([q] if q.get("method") else [])
    hm, hn = qh.get("mcp-method"), qh.get("mcp-name")
    hp = qh.get("mcp-protocol-version")
    session = "mcp-session-id" in qh or "mcp-session-id" in rh
    is_mcp = (c.cls == "mcp_server" or bool(hm or hp or session)
              or any(m.get("jsonrpc") == "2.0" and (m.get("method") in MCP_METHODS or str(m.get("method")).startswith("notifications/"))
                     for m in requests))
    if not is_mcp:
        return
    method_http = rec.get("method")
    items = []                                      # (metodo, fonte del metodo, messaggio richiesta)
    for m in requests:
        if m.get("method"):
            items.append((m["method"], "body", m))
    if hm and not items and method_http == "POST":
        items.append((hm, "header", {}))
    if hm and items and items[0][1] == "body" and items[0][0] != hm:
        c.conflict("mcp_method_mismatch", [hm, items[0][0]])

    revisions = []

    def rev(value, locator, direction):
        if value:
            revisions.append(clean(value, 40))
    rev(hp, "request.header.mcp-protocol-version", "request")
    for _, _, m in items:
        p = m.get("params") or {}
        rev(p.get("protocolVersion"), "params.protocolVersion", "request")
        rev(p.get("_meta_protocolVersion"), "params._meta.protocolVersion", "request")

    server = None
    responses = []
    for loc, m in messages(rec):
        res = m.get("result")
        if isinstance(res, dict) or "error" in m:
            responses.append((loc, m))
        if isinstance(res, dict):
            rev(res.get("protocolVersion"), f"{loc}.result.protocolVersion", "response")
            for key in ("serverInfo", "_meta_serverInfo"):
                if res.get(key, {}).get("name"):
                    server = (loc, key, res[key])
    distinct = sorted(set(revisions))
    c.revisions = distinct
    if len(distinct) > 1:
        c.conflict("mcp_protocol_mismatch", distinct)
    base = {"mcp_protocol_revisions": distinct, "mcp_transport": "streamable-http"}

    if server:
        loc, key, info = server
        c.add("mcp_server", info["name"], "mcp_jsonrpc", f"{loc}.result.{key}", "response", version=info.get("version"),
              version_source="jsonrpc", declarant="mcp_server", attributes=base)
    # contatto: sempre la destinazione (il legame con il nome serverInfo lo fa il riferimento di deployment)
    c.add("mcp_server", c.dest, "mcp_jsonrpc", "flow.destination", "request", assertion="contact",
          attributes=base, declarative=False, canon=False)

    def event(name, **kw):
        c.mcp_events.append({"event": name, "destination_id": c.dest, **kw})

    if method_http == "DELETE" and session:
        event("session_delete", method_source="http")
    elif method_http == "GET" and (session or hp or "text/event-stream" in qh.get("accept", "")):
        event("listen", method_source="http")
    elif not items:
        event("contact", method_source="none")

    for method, source, m in items:
        p = m.get("params") or {}
        name = MCP_METHODS.get(method) or ("notification" if method.startswith("notifications/") else "unknown_method")
        event(name, method=clean(method, 60), method_source=source)
        info = p.get("clientInfo") or p.get("_meta_clientInfo")
        if info and info.get("name"):
            c.software(info["name"], "mcp_jsonrpc", "request.body.params.clientInfo", "request",
                       raw=f"{info['name']}/{info.get('version', '')}", version=info.get("version"), version_source="jsonrpc")
        if method != "tools/call":
            continue
        body_tool = p.get("name")
        head_tool = hn if hn and hn not in _VISIBLE else None
        attrs_tool = body_tool or head_tool
        if body_tool:
            tool(c, body_tool, "request.body.params.name", "request", "invoked", "mcp_jsonrpc")
        if head_tool:
            tool(c, head_tool, "request.header.mcp-name", "request", "invoked", "header")
        if body_tool and head_tool and body_tool != head_tool:
            c.conflict("mcp_name_mismatch", [body_tool, head_tool])
        if p.get("synthetic_args"):
            c.mcp_events[-1]["synthetic_args"] = p["synthetic_args"]
        # risposta corrispondente: per id; se unica richiesta, l'unica risposta
        match = [(loc, r) for loc, r in responses if m.get("id_ref") and r.get("id_ref") == m.get("id_ref")]
        if not match and len(items) == 1:
            match = responses
        if not match:
            if (rec.get("status_code") or 0) >= 400:
                event("tool_error", tool=clean(attrs_tool, 80), status=rec["status_code"])
                tool(c, attrs_tool or "unknown-tool", "response.status", "response", "error", "mcp_jsonrpc")
            continue
        loc, r = match[-1]
        res = r.get("result")
        if "error" in r or (res or {}).get("isError") is True:
            outcome, assertion = "tool_error", "error"
        elif (res or {}).get("resultType") == "input_required":
            outcome, assertion = "tool_input_required", None
        elif (res or {}).get("resultType") == "task":
            outcome, assertion = "tool_task_created", None
        else:
            outcome, assertion = "tool_completed", "completed"
        event(outcome, tool=clean(attrs_tool, 80))
        if assertion:
            tool(c, attrs_tool or "unknown-tool", f"{loc}.{'error' if 'error' in r else 'result'}", "response", assertion, "mcp_jsonrpc")

    for loc, m in responses:
        res = m.get("result") or {}
        for t in res.get("tools") or []:
            tool(c, t["name"], f"{loc}.result.tools[].name", "response", "listed", "mcp_jsonrpc")


# --- funzione principale ------------------------------------------------------
def _run(rec: dict, rules: dict) -> tuple[Ctx, dict]:
    c = Ctx(rec, rules)
    model = {"configured": None, "requested": None, "declared": [], "executed": None}
    blocked = bool(rec.get("blocked_by_policy"))
    if not blocked:
        headers(c)
        cookies(c)
        body_documents(c)
        model = model_and_tools(c)
        mcp(c)
    if c.dest and c.cls != "application":
        c.add("remote_service", c.dest, "structured_metadata", "flow.destination", "request", canon=False, assertion="contact",
              declarant="unknown", declarative=False, attributes={"contact_outcome": rec.get("contact_outcome")})
    # conflitti di versione nello stesso flow
    versions: dict = {}
    for e in c.out:
        if e["declared_version"]:
            versions.setdefault((e["entity_type"], e["proposed_identity"]), set()).add(e["declared_version"])
    for (_, ident), vs in sorted(versions.items()):
        if len(vs) > 1:
            c.conflict("version_mismatch", [f"{ident}={v}" for v in vs])
    if c.cls == "gateway":
        for e in c.out:
            if e["is_declarative"] and e["proposed_identity"] not in ("nginx", "litellm"):
                e["attributes"]["attribution_ambiguous"] = True
    unique: dict = {}
    for e in c.out:
        unique.setdefault(dumps(e), e)
    c.out = list(unique.values())
    return c, model


def extract(flow_record: dict, rules: dict) -> list[dict]:
    return _run(flow_record, rules)[0].out


def build_evidence_record(rec: dict, rules: dict, version: str | None = None) -> dict:
    c, model = _run(rec, rules)
    state = rec.get("processing_state") or "fully_processed"
    return {
        **{k: rec.get(k) for k in ("run_id", "app_id", "scenario", "replica", "condition", "observation_point", "flow_id",
                                   "destination_id")},
        "extraction_status": {"fully_processed": "ok", "partially_processed": "partial"}.get(state, "error"),
        "processing_state": state, "processing_reason": rec.get("processing_reason"),
        "request_processing_reason": (rec.get("request_processing") or {}).get("processing_reason"),
        "cookie_names_truncated": bool(rec.get("cookie_names_truncated")),
        "extractor_version_hash": version or extractor_version(rules),
        "contact": {"destination_id": rec.get("destination_id"),
                    "outcome": rec.get("contact_outcome") or (f"responded:{rec['status_code']}" if rec.get("status_code") else None)},
        "evidence": c.out, "conflicts": c.conflicts, "mcp_events": c.mcp_events, "mcp_protocol_revisions": c.revisions,
        "model": model,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("flows")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--rules")
    a = ap.parse_args(argv)
    rules = common.load_rules(a.rules)
    version = extractor_version(rules)
    with open(a.flows, encoding="utf-8") as fi, open(a.output, "w", encoding="utf-8") as fo:
        for line in fi:
            if line.strip():
                fo.write(dumps(build_evidence_record(json.loads(line), rules, version)) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
