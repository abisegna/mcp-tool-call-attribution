#!/usr/bin/env python
"""Perimetro HTTP per vista delle righe build/deployment: regole in config/perimeter.yaml.

classify(riga) -> (in_perimeter "C" | "B" | "C|B" | "0", perimeter_rule_id). Prima regola che si applica:
  manual                in_perimeter gia compilato (1/true = C|B; 0/false; C; B; C|B)
  configured_disabled   detail o flags contengono "disabled"
  instrumentation       destinazione = proxy o porta C
  gateway               destinazione lab.gateway.* (lettura primaria R3)
  internal_no_http      porta di protocollo non HTTP
  backend_dependency    servizio remoto, server/strumento MCP, modello -> B
  application           l'applicazione stessa -> C
  server_software / http_client / model_server   ruolo per identita (tabella)
  frontend_library      js_library, asset, inventario JS, stem di asset_libs -> C
  unclassified          nessun ruolo: escluso (opzione unclassified: include -> C|B)

CLI: perimeter.py build.csv [--app-name nome]  (riscrive il file compilando le due colonne vuote)
"""
from __future__ import annotations

import argparse
import csv
import functools
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "extraction"))
import common  # noqa: E402
import refmap  # noqa: E402

BACKEND = {"remote_service", "ai_service", "service", "mcp_server", "mcp_tool", "ai_model", "model",
           "machine-learning-model"}


@functools.lru_cache(maxsize=None)
def config() -> dict:
    return yaml.safe_load((ROOT / "config" / "perimeter.yaml").read_text(encoding="utf-8"))


def views(value) -> set | None:
    """in_perimeter -> {"C","B"}; None = non compilato."""
    s = str(value or "").strip().lower()
    if not s:
        return None
    if s in ("1", "true", "yes"):
        return {"C", "B"}
    return {v for v in ("C", "B") if v.lower() in s.split("|")}


def classify(row: dict, rules: dict, app_name: str | None = None) -> tuple[str, str]:
    cfg = config()
    manual = views(row.get("in_perimeter"))
    if manual is not None:
        return "|".join(v for v in ("C", "B") if v in manual) or "0", row.get("perimeter_rule_id") or "manual"
    etype, raw = row["entity_type"], str(row["entity_name"])
    if "disabled" in f"{row.get('detail', '')} {row.get('flags', '')}".lower():
        return "0", "configured_disabled"
    if etype in ("remote_service", "ai_service", "service"):
        if refmap.is_address(raw):
            dest = refmap.destination(raw, rules)
            if dest is None:
                return "0", "instrumentation"
            if dest.startswith("lab.gateway."):
                return "0", "gateway"
            if refmap.split(raw)[1] in cfg["non_http_ports"]:
                return "0", "internal_no_http"
        return "B", "backend_dependency"
    if etype in BACKEND:
        return "B", "backend_dependency"
    name = common.canonical(raw, rules)
    if app_name and name == app_name.lower():
        return "C", "application"
    for role, spec in cfg["roles"].items():
        if name in spec["names"]:
            return spec["view"], role
    if (etype in ("js_library", "asset") or str(row.get("source_type", "")).startswith("js")
            or name in set(rules["asset_libs"].values())):
        return "C", "frontend_library"
    return ("C|B" if cfg["unclassified"] == "include" else "0"), "unclassified"


def fill(row: dict, rules: dict | None = None, app_name: str | None = None) -> dict:
    rules = rules or common.load_rules()
    value, rule = classify(row, rules, app_name)
    return dict(row, in_perimeter=value, perimeter_rule_id=rule)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--app-name")
    a = ap.parse_args(argv)
    path = pathlib.Path(a.csv)
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        head, rows = reader.fieldnames, list(reader)
    rules = common.load_rules()
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=head)
        w.writeheader()
        w.writerows(fill(r, rules, a.app_name) for r in rows)


if __name__ == "__main__":
    main()
