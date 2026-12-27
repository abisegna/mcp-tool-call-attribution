"""Mappa unica delle destinazioni per l'analisi: host:porta di riferimento, baseline e osservazioni -> lab.* | unmapped:*.

Fonti: config/services.yaml (servizi di laboratorio), destination_ids di normalization.yaml (porte B e gateway),
applications/*/app.yaml (listener reverse e porte C). Solo analisi: la cattura non usa questo modulo.
"""
from __future__ import annotations

import functools
import glob
import os
import re
from urllib.parse import urlsplit

import yaml

import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORWARD_PROXY_PORT, GATEWAY_C_LISTEN = 9900, 9800      # orchestration/config.py
LOOPBACK = ("127.0.0.1", "localhost", "::1")


def _yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@functools.lru_cache(maxsize=None)
def lab_map() -> tuple[dict, frozenset, dict]:
    """(chiave host[:porta] -> lab.*, porte di strumentazione, porta reverse -> porta reale)."""
    hosts, reverse, own = {}, {}, {FORWARD_PROXY_PORT, GATEWAY_C_LISTEN}
    for name, svc in _yaml(os.path.join(ROOT, "config", "services.yaml"))["services"].items():
        model = name.startswith("model-")
        ident, host = ("lab.model-server", "model.lab.test") if model else (f"lab.{name}", f"{name}.lab.test")
        port = svc["port"]
        for key in [f"{h}:{port}" for h in LOOPBACK] + [host, f"{host}:{port}"]:
            if hosts.setdefault(key, ident) != ident:
                raise ValueError(f"services.yaml: {key} -> {hosts[key]} e {ident}")
    for path in glob.glob(os.path.join(ROOT, "applications", "*", "app.yaml")):
        app = _yaml(path)
        own.add((app.get("ports") or {}).get("c_listen"))
        for e in app.get("reverse_destinations") or []:
            if isinstance(e, dict):
                reverse[int(e["listen"])] = int(str(e["target"]).rsplit(":", 1)[1])
    return hosts, frozenset(own - {None}), reverse


def split(name: str) -> tuple[str, int | None]:
    """URL | host:porta | host | unmapped:... -> (host, porta)."""
    s = str(name).strip().lower()
    s = s[len("unmapped:"):] if s.startswith("unmapped:") else s
    try:
        p = urlsplit(s if "://" in s else "//" + s)
        return (p.hostname or s), p.port
    except ValueError:
        return s, None


def is_address(name: str) -> bool:
    s = str(name)
    return s.startswith(("unmapped:", "lab.")) or "://" in s or bool(re.search(r"[.:]", s))


def destination(name: str, rules: dict) -> str | None:
    """Identificativo canonico di una destinazione; None = porta di strumentazione (proxy, porta C)."""
    s = str(name).strip().lower()
    if s.startswith("lab.") and not s.split(":")[0].endswith(".lab.test"):
        return s
    if s == "unmapped:external-ip":
        return s
    hosts, own, reverse = lab_map()
    host, port = split(s)
    if host in LOOPBACK or host.startswith("127."):
        if port in own:
            return None
        port = reverse.get(port, port)
    for key in (f"{host}:{port}", host):
        if key in hosts:
            return hosts[key]
    return common.destination_id(host, port, rules)
