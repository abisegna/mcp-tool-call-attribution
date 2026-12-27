"""Procedura di baseline (stato di completamento) e riferimento curato. Regole: rules/ANALYSIS_RULES.md 2, 3, 6."""
from __future__ import annotations

import csv
import glob
import json
import os
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = ("P", "D", "K", "J")
IMAGE_SOURCES = ("P", "K", "J")            # D e letta dalla configurazione effettiva, non per immagine

# ruolo -> (categoria, perimetro HTTP "C"/"B"/"C|B"/"0"); il perimetro e definito per ruolo, non dagli esiti
ROLES = {"application": ("package", "C"), "application_server": ("package", "C"), "web_server": ("package", "C"),
         "proxy": ("package", "C"), "runtime": ("package", "C|B"), "backend_framework": ("package", "C"),
         "frontend_framework": ("package", "C"), "database": ("package", "0"), "broker": ("package", "0"),
         "http_service": ("remote_service", "B"), "model_engine": ("package", "B"), "model": ("model", "B"),
         "mcp_server": ("mcp", "B"), "mcp_tool": ("mcp", "B")}
ROLE_NAMES = {"server applicativo": "application_server", "web server/proxy": "web_server", "runtime": "runtime",
              "framework back-end": "backend_framework", "framework front-end": "frontend_framework", "database": "database",
              "broker": "broker", "servizi http configurati": "http_service", "motore del modello": "model_engine",
              "modelli": "model", "server mcp": "mcp_server", "strumenti mcp": "mcp_tool"}
MODEL_MCP_ROLES = ("model_engine", "model", "mcp_server", "mcp_tool")
ROLE_ENTITY = {"model": "model", "mcp_server": "mcp_server", "mcp_tool": "mcp_tool", "http_service": "remote_service"}


def load_procedure(path=None) -> dict:
    with open(path or ROOT / "baseline" / "procedure.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def coverage(app_id: str, status: dict | None, procedure: dict | None = None) -> dict:
    """{fonte: completed|failed|missing}. I limiti intrinseci dello strumento non contano; conta l'esecuzione."""
    spec = ((procedure or load_procedure()).get("apps") or {}).get(app_id)
    sources = (status or {}).get("sources") or {}
    out = {}
    for comp in SOURCES:
        info = sources.get(comp)
        if not spec or not info:
            out[comp] = "missing"
        elif info.get("status") != "completed":
            out[comp] = "failed"
        elif comp in IMAGE_SOURCES and any((info.get("images") or {}).get(ref) != "completed" for ref in spec["images"]):
            out[comp] = "failed"
        else:
            out[comp] = "completed"
    return out


def load_baseline(path: str, app_id: str, procedure: dict | None = None) -> tuple[list, dict]:
    """Cartella baseline/<app> (P,D,K,J.csv + procedure_status.json) -> (righe, copertura)."""
    rows = []
    for comp in SOURCES:
        f = os.path.join(path, f"{comp}.csv")
        if os.path.exists(f):
            with open(f, newline="", encoding="utf-8") as fh:
                rows += list(csv.DictReader(fh))
    status_path = os.path.join(path, "procedure_status.json")
    status = None
    if os.path.exists(status_path):
        with open(status_path, encoding="utf-8") as fh:
            status = json.load(fh)
    return rows, coverage(app_id, status, procedure)


def curated_rows(entries: list, app_id: str, model: str | None = None, include_lab_services: bool = False) -> tuple[list, list]:
    """Voci curate (schema di curated_reference/README.md) -> (righe GT deployment, voci non usate come prova).
    Modelli M1/M2: solo la riga del modello del run. Servizi HTTP sintetici di supporto (component "lab.*"): fuori
    per default (regola 3). Motore, modelli e MCP restano (regola 6) anche se ospitati in laboratorio."""
    rows, unverifiable = [], []
    for e in entries:
        if e.get("app_id") != app_id:
            continue
        role = ROLE_NAMES.get((e.get("role") or "").strip().lower())
        component, identity = (e.get("component") or "").strip(), (e.get("identity") or "").strip()
        attested = (e.get("status") or "").strip().lower() == "attested" and (e.get("evidence_file_or_url") or "").strip()
        if not role or not component or not identity or not attested:
            unverifiable.append(e)
            continue
        if component in ("M1", "M2"):
            if component != model:
                continue
            alias = (e.get("instance") or "").partition(" alias ")[2].strip()
            name = alias or identity
        elif role == "http_service" and component.startswith("lab."):
            if not include_lab_services:
                continue
            name = component
        else:
            name = identity if " " not in identity else component      # nome breve dell'identita, altrimenti componente
        category = ROLES[role][0]
        view = "0" if (e.get("speaks_http") or "").strip().lower() == "no" else ROLES[role][1]
        if view == "0" and (e.get("speaks_http") or "").strip().lower() == "yes":
            view = "B"                                                  # es. database con API HTTP
        entity = ROLE_ENTITY.get(role, "package")
        if role == "http_service" and not component.startswith("lab."):
            entity, category = "package", "package"                     # software dell'app: riconoscibile per identita
        version = (e.get("version_if_attested") or "").split()
        rows.append({"level": "deployment", "app_id": app_id, "run_id": "", "scenario": "", "state": "configured",
                     "entity_type": entity, "entity_name": name, "version": version[0] if version else "",
                     "detail": "", "flags": "lab" if component.startswith("lab.") or "perimeter=lab" in (e.get("notes") or "") else "", "role": role, "independence": e.get("independence", ""),
                     "in_perimeter": view, "perimeter_rule_id": f"role:{role}"})
    return rows, unverifiable


def load_curated(folder: str) -> list:
    entries = []
    for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        with open(f, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if {"app_id", "role", "component", "identity"} <= set(reader.fieldnames or []):
                entries += list(reader)
    return entries
