"""Funzioni pure condivise: sanificazione dei segreti, percorsi, destinazioni, versioni, dizionario (derivato dal pilota flowmin.py)."""
from __future__ import annotations

import hashlib
import os
import re
from typing import Any, Iterable

import yaml

BODY_LIMIT = 1024 * 1024        # corpi testuali/JSON (REQ-E02)
PREFIX_LIMIT = 64 * 1024        # JS/CSS (REQ-E07)
SSE_LIMIT = 256 * 1024          # eventi SSE / righe NDJSON analizzati
MAX_SSE_EVENTS = 60
MAX_SSE_INFORMATIVE = 500
MAX_LIST = 50
MAX_HTML_ASSETS = 500
RAW_MAX = 120
HEADER_MAX = 200
REDACTED = "<redacted>"
PRESENT = "<present>"

REDACT_HEADERS = {
    "authorization", "proxy-authorization", "x-api-key", "api-key", "cookie", "set-cookie", "x-auth-token", "x-csrf-token",
    "x-xsrf-token", "x-amz-security-token", "x-goog-api-key", "openai-api-key", "anthropic-api-key", "x-litellm-api-key",
    "x-gitea-otp", "x-wp-nonce", "x-access-token", "x-refresh-token", "x-secret", "secret", "token", "private-token"}
PRESENCE_ONLY_HEADERS = {
    "mcp-session-id", "x-request-id", "x-correlation-id", "x-litellm-call-id", "x-amzn-trace-id", "x-litellm-key-spend",
    "x-litellm-key-max-budget", "x-litellm-key-remaining-requests", "x-litellm-key-remaining-tokens", "etag",
    "if-none-match", "last-event-id", "x-litellm-response-cost", "x-litellm-key-rpm-limit", "x-litellm-key-tpm-limit"}
URL_HEADERS = {"referer", "origin", "location", "link", "content-location", "x-litellm-model-api-base", "http-referer"}

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-+/=]{6,}"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{4,}"),
    re.compile(r"\b[0-9a-fA-F]{32,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[abpr]-[A-Za-z0-9\-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)(?:password|passwd|pwd|secret|token|api_?key)=[^&\s\"]+"),
]


def looks_like_secret(v: str) -> bool:
    return bool(v) and any(p.search(v) for p in SECRET_PATTERNS)


def clean(v: Any, n: int = RAW_MAX) -> str:
    """Stringa sicura: redatta se somiglia a un segreto, senza a capo, troncata a n caratteri."""
    if v is None:
        return ""
    s = str(v)
    if looks_like_secret(s):
        return REDACTED
    s = s.replace("\r", " ").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def scalar(v: Any, n: int = RAW_MAX) -> Any:
    if v is None or isinstance(v, (bool, int, float)):
        return v
    return clean(v, n)


def header_value(name: str, value: str) -> str:
    if name in REDACT_HEADERS:
        return REDACTED
    if name in PRESENCE_ONLY_HEADERS:
        return PRESENT
    if name in URL_HEADERS:
        value = re.sub(r"<([^>]*)>", lambda m: "<" + m.group(1).split("?")[0] + ">", value)
        if name != "link":
            value = value.split("?")[0].split("#")[0]
    return clean(value, HEADER_MAX)


HEX32 = re.compile(r"[0-9a-fA-F]{32,}")


def cookie_name(name: str) -> str | None:
    name = HEX32.sub("{hash}", (name or "").strip())
    if not name or looks_like_secret(name):
        return None
    return name[:80]


def sanitize_headers(items: Iterable[tuple[str, str]]) -> tuple[dict[str, str], list[str], list[str]]:
    """-> (intestazioni, nomi dei cookie inviati, nomi dei cookie impostati)."""
    out: dict[str, str] = {}
    sent: list[str] = []
    set_: list[str] = []
    for name, value in items:
        n, value = str(name).lower(), str(value)
        if n == "cookie":
            sent += [c for c in (cookie_name(p.split("=", 1)[0]) for p in value.split(";")) if c]
        elif n == "set-cookie":
            c = cookie_name(value.split(";", 1)[0].split("=", 1)[0])
            if c:
                set_.append(c)
        sv = header_value(n, value)
        if n in out:
            if n not in ("cookie", "set-cookie"):
                out[n] = clean(out[n] + ", " + sv, 2 * HEADER_MAX) if sv != REDACTED else out[n]
        else:
            out[n] = sv
    return out, list(dict.fromkeys(sent))[:MAX_LIST], list(dict.fromkeys(set_))[:MAX_LIST]


def cookie_names_truncated(items: Iterable[tuple[str, str]]) -> bool:
    """True se i nomi distinti (inviati o impostati) superano MAX_LIST e l'elenco salvato è quindi incompleto."""
    sent, set_ = set(), set()
    for name, value in items:
        n, value = str(name).lower(), str(value)
        if n == "cookie":
            sent.update(cookie_name(p.split("=", 1)[0]) for p in value.split(";"))
        elif n == "set-cookie":
            set_.add(cookie_name(value.split(";", 1)[0].split("=", 1)[0]))
    return max(len(sent - {None}), len(set_ - {None})) > MAX_LIST


_UUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")
_ID = re.compile(r"^(\d+|[0-9a-fA-F]{16,}|(?=.*\d)(?=.*[A-Za-z])[A-Za-z0-9_\-=]{20,})$")


def path_class(path: str) -> str:
    out = []
    for seg in (path or "/").split("?", 1)[0].split("#", 1)[0].split("/"):
        base, dot, ext = seg.rpartition(".")
        has_ext = bool(dot and base and ext.isalpha() and len(ext) <= 5)
        core = base if has_ext else seg
        if seg and (_UUID.match(core) or _ID.match(core) or looks_like_secret(seg)):
            seg = "{id}" + ("." + ext if has_ext else "")
        out.append(seg[:120])
    return "/".join(out)[:300] or "/"


_IPV4 = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def is_loopback(host: str) -> bool:
    h = (host or "").strip("[]").lower()
    return h in ("localhost", "::1") or (bool(_IPV4.match(h)) and h.startswith("127."))


def destination_id(host: str, port: int | None, rules: dict) -> str:
    h = (host or "unknown").lower().strip("[]")
    m = rules["destination_ids"]
    for key in (f"{h}:{port}", h):
        if key in m:
            return m[key]
    if is_loopback(h):
        return f"unmapped:{h}:{port}"
    if _IPV4.match(h) or ":" in h:
        return "unmapped:external-ip"
    return f"unmapped:{h}"


# --- versioni (REQ-E16) ------------------------------------------------------
_VERSION = re.compile(r"^\d+(?:\.\d+)+(?:[-+._~][0-9A-Za-z][0-9A-Za-z.+\-_~]*)?$")


def valid_version(v: Any) -> str | None:
    """Solo semver-like / numerica con separatori: esclusi hash, timestamp, interi, build id del motore."""
    if v is None or isinstance(v, bool):
        return None
    s = str(v).strip()
    if s[:1] in "vV" and s[1:2].isdigit():
        s = s[1:]
    if len(s) > 40 or not _VERSION.match(s) or looks_like_secret(s):
        return None
    return s


# --- dizionario ---------------------------------------------------------------
def default_rules_path() -> str:
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "normalization.yaml"))


def load_rules(path: str | None = None) -> dict:
    path = path or os.environ.get("RULES_PATH") or default_rules_path()
    with open(path, "rb") as fh:
        raw = fh.read()
    r = yaml.safe_load(raw)
    r["_hash"] = hashlib.sha256(raw).hexdigest()
    for k in ("destination_ids", "aliases", "tool_aliases", "asset_libs", "banner_names", "presence_headers", "link_markers"):
        r[k] = {str(a).lower(): b for a, b in (r.get(k) or {}).items()}
    r["cookies"] = [(re.compile(p), i) for p, i in r.get("cookies") or []]
    r["platform_assets"] = [(re.compile(p), i) for p, i in r.get("platform_assets") or []]
    r["tool_name_rules"] = [(i, re.compile(p)) for i, p in r.get("tool_name_rules") or []]
    return r


def canonical(identity: Any, rules: dict) -> str:
    """Solo il dizionario (minuscolo, spazi ai bordi): nessuna regola implicita o fuzzy."""
    s = str(identity or "").strip().lower()
    return clean(rules["aliases"].get(s, s), 120)
