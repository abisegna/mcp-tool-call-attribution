#!/usr/bin/env python3
"""Righe di valutazione: evidenze di un run + ground_truth/*.csv (gt.py) + baseline -> righe per metrics.py.

Baseline: CSV `app_id,component,entity_type,entity_name,version`, component in P|D|K|J (B0=P, B1=+D, B2=+K, B3=+J).
GT: build/deployment/runtime.csv (colonne di ground_truth/gt.py) + runtime.meta.json (completezza dei registri).
Chiave identità (categoria, identità): package | remote_service | model | mcp. Viste C, B, CuB.

Verdetto: correct se nel riferimento (runtime SOLO dello stesso run). Altrimenti incorrect solo se una fonte DICHIARATA
completa può contraddire (registro completo del destinatario; build/deployment con completezza in coverage.json): la sola
presenza di righe non basta. missed = in R_full della vista, o attestata dal registro del run, e non osservata.

coverage.json (cartella GT): {"apps": {app_id: {"build": {"complete": bool}, "deployment": {"complete": bool},
"curated_criterion": str, "baseline": {"P"|"D"|"K"|"J": "complete"|"partial"|"missing"}}}}. Assente = nulla è completo:
in_Bk resta None se il candidato non compare e una fonte <= k non è completa; R_full è NA o R_curated.

Nomi di destinazione: refmap.py (stessa mappa per riferimento, baseline e osservazioni; porte di strumentazione scartate).
R_full: solo build/deployment, per vista secondo ground_truth/perimeter.py (--include-runtime-in-rfull: lettura alternativa).
Gateway (--gateway-mode primary): lab.gateway.* escluso, traffico attribuito ad app (C) o model-server; con --r3-pairing
(implicito se condition=R3) nginx e escluso da R e osservazioni anche nel lato R0.

CLI: evalrows.py --run-dir <tentativo> --gt <cartella> --baseline <csv> --app-name <nome> -o rows.json
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ground_truth"))
import extractor  # noqa: E402
import common  # noqa: E402
import metrics  # noqa: E402
import perimeter  # noqa: E402
import procedure  # noqa: E402
import refmap  # noqa: E402

CATEGORY = {"package_or_server": "package", "library": "package", "application": "package", "framework": "package",
            "operating-system": "package", "package": "package", "platform": "package", "container": "package",
            "remote_service": "remote_service", "ai_service": "remote_service", "service": "remote_service",
            "ai_model": "model", "model": "model", "machine-learning-model": "model",
            "mcp_server": "mcp", "mcp_tool": "mcp"}
STATE_RANK = {"none": 0, "referenced": 1, "contacted": 2, "loaded": 3, "invoked": 4, "executed": 5}
ATTESTED = ("contacted", "loaded", "invoked", "executed")
CONTACT_ASSERTIONS = {"contact", "invoked", "completed", "error", "model_requested", "model_declared"}
COMPONENTS = ("P", "D", "K", "J")
LEVELS = ("build", "deployment", "runtime")
TARGET = "lab.app.target"
MODEL_SERVER = "lab.model-server"


PARTIAL_REASONS = ("list_items_truncated", "js_prefix_only", "sse_events_truncated")


def map_target(record: dict, app_name: str) -> dict:
    """lab.app.target (vista C con etichette cieche) -> applicazione."""
    app_id = f"lab.app.{app_name}"

    def ident(e):
        out = dict(e)
        if out.get("destination_id") == TARGET:
            out["destination_id"] = app_id
        if out.get("proposed_identity") == TARGET:
            out["proposed_identity"] = app_name.lower()
        return out
    rec = ident(record)
    rec["evidence"] = [ident(e) for e in record.get("evidence") or []]
    return rec


def canon(etype: str, name: str, rules: dict) -> str:
    n = str(name)
    if etype == "mcp_tool":
        n = n.rsplit("/", 1)[-1]
        return rules["tool_aliases"].get(n.lower(), n)
    return common.canonical(n, rules)


def resolve_destinations(record: dict, app_name: str, rules: dict, gateway_mode: str) -> dict:
    """Allinea destination_id/proposed_identity alla mappa unica; R3 primaria: riattribuisce il traffico del gateway."""
    primary = gateway_mode == "primary"
    gateway_ids = set(perimeter.config()["gateway"]["identities"])

    def one(e):
        out = dict(e)
        ident, dest = e.get("proposed_identity") or "", e.get("destination_id") or ""
        if dest.startswith(("unmapped:", "lab.")):
            dest = refmap.destination(dest, rules)
            if dest is None:
                return None                                   # proxy o porta C: strumentazione
        if ident.startswith(("unmapped:", "lab.")):
            ident = refmap.destination(ident, rules)
            if ident is None:
                return None
        if primary and dest.startswith("lab.gateway."):
            if e.get("entity_type") != "remote_service" and ident in gateway_ids:
                return None                                   # auto-dichiarazione del gateway
            target = "lab.model-server" if dest == "lab.gateway.model" else f"lab.app.{app_name}"
            if ident.startswith("lab.gateway."):
                ident = target if dest == "lab.gateway.model" else app_name.lower()
            dest, out["_via_gateway"] = target, True
        out.update(destination_id=dest, proposed_identity=ident)
        return out
    return dict(record, evidence=[x for x in map(one, record.get("evidence") or []) if x is not None])


def gt_entity(row: dict, rules: dict):
    """Riga GT -> (categoria, identità) | None. Gli asset (URL) valgono solo se lo stem è una libreria del dizionario."""
    etype, name = row["entity_type"], row["entity_name"]
    if etype == "asset":
        base = name.split("?")[0].rstrip("/").rsplit("/", 1)[-1]
        stem = re.sub(r"\.min$", "", base.rsplit(".", 1)[0]).lower()
        lib = rules["asset_libs"].get(stem)
        return ("package", lib) if lib else None
    cat = CATEGORY.get(etype, "package")
    if cat == "remote_service" and refmap.is_address(name):
        dest = refmap.destination(name, rules)
        if dest is None:
            return None
        server = (rules.get("destination_servers") or {}).get(dest)
        return ("mcp", server) if server else ("remote_service", dest)
    if cat == "mcp":
        name = perimeter.config()["server_aliases"].get(str(name).lower(), name)
    return cat, canon(etype, name, rules)


def _lab_destination(d: str) -> bool:
    return d.startswith("lab.") and not d.startswith("lab.app.")


def _entity(e: dict, rules: dict):
    """Evidenza -> (categoria, identità) | None. Le destinazioni MCP lab confluiscono nel server (contate una volta)."""
    etype, ident = e["entity_type"], e["proposed_identity"]
    servers = rules.get("destination_servers") or {}
    if etype in ("remote_service", "ai_service", "mcp_server") and ident in servers:
        return "mcp", servers[ident]
    if ident == "unknown-tool":
        return None
    return CATEGORY[etype], ident


def build_rows(ctx: dict, evidence: dict, gt_rows: list[dict], baseline_rows: list[dict], register_complete: dict,
               rules: dict, include_unplanned: bool = True, gateway_mode: str = "primary", r3_pairing: bool | None = None,
               include_runtime_in_rfull: bool = False,
               coverage: dict | None = None, decisions: dict | None = None) -> dict:
    """decisions: {(categoria, identita): yes|no|unresolved} della verifica cieca (ANALYSIS_RULES 1-2)."""
    decisions = decisions or {}
    app, run_id = ctx["app_id"], ctx["run_id"]
    patterns = [re.compile(p) for p in rules.get("lab_identity_patterns") or []]
    servers = rules.get("destination_servers") or {}
    server_dest = {v: k for k, v in servers.items()}
    primary = gateway_mode == "primary"
    r3_pairing = ctx.get("condition") == "R3" if r3_pairing is None else r3_pairing
    # Il gateway si esclude per PROVENIENZA (destinazione osservata, flag gateway_instance nella GT), mai per solo nome.
    confounded = {("package", n) for n in perimeter.config()["gateway"]["identities"]} if primary and r3_pairing else set()
    coverage = coverage or {}
    build_complete = bool((coverage.get("build") or {}).get("complete"))
    deploy_complete = bool((coverage.get("deployment") or {}).get("complete"))
    base_status = coverage.get("baseline") or {}
    no_role: set = set()

    def excluded(k):
        return primary and k[1].startswith("lab.gateway.")

    # --- riferimento ----------------------------------------------------------
    ref: dict = {}          # chiave -> {levels, versions{level:set}, state, per}
    has_runtime = False

    def entry(k):
        return ref.setdefault(k, {"levels": set(), "versions": {}, "state": "none", "views": set(), "rt_views": set(), "planned": True})

    for row in gt_rows:
        if row["app_id"] != app:
            continue
        level = row["level"]
        if level == "runtime":
            if row["run_id"] != run_id:
                continue
            if row["scenario"] != ctx["scenario"]:
                raise ValueError(f"runtime di {run_id}: scenario {row['scenario']} diverso da {ctx['scenario']}")
            has_runtime = True
        k = gt_entity(row, rules)
        if k is None or excluded(k) or (primary and "gateway_instance" in (row.get("flags") or "")):
            continue
        value, rule = perimeter.classify(row, rules, ctx["app_name"])
        in_views = perimeter.views(value) or set()
        if rule == "unclassified" and level != "runtime":
            no_role.add(k)
        items = [(k, row.get("version") or "")]
        if level == "runtime" and row["state"] in ATTESTED:      # il registro attesta anche la destinazione
            if k[0] == "model":
                items.append((("remote_service", MODEL_SERVER), ""))
        for key, version in items:
            r = entry(key)
            r["levels"].add(level)
            if row.get("role"):
                r["curated"] = row["role"]
            if "lab" in (row.get("flags") or "").split(";"):     # perimetro dichiarato dal riferimento curato
                r["lab"] = True
            if "ambiguous" in (row.get("flags") or ""):
                r["ambiguous_version"] = True
            if version:
                r["versions"].setdefault(level, set()).add(version)
            if level == "runtime":
                unplanned = "unplanned" in (row.get("flags") or "")
                r["planned"] = r["planned"] and not unplanned
                r["rt_views"] |= in_views
                if STATE_RANK.get(row["state"], 0) > STATE_RANK[r["state"]]:
                    r["state"] = row["state"]
                if include_runtime_in_rfull and row["state"] in ATTESTED and (include_unplanned or not unplanned):
                    r["views"] |= in_views
            else:
                r["views"] |= in_views
    r_view = {v: {k for k, r in ref.items() if v in r["views"]} for v in ("C", "B")}
    r_view["CuB"] = r_view["C"] | r_view["B"]
    r_full = r_view["CuB"]
    curated_all = {k for k, r in ref.items() if r.get("curated")}        # tutti i ruoli, anche non HTTP
    keep = {k for k, r in ref.items() if r.get("curated") in procedure.MODEL_MCP_ROLES} \
        if perimeter.config().get("recall_lab_model_mcp") else set()
    if build_complete and deploy_complete:
        reference_kind, limits = "R_full", ""
    elif coverage.get("curated_criterion") and r_full:
        reference_kind, limits = "R_curated", coverage["curated_criterion"]
    else:
        reference_kind, limits = "NA", "completezza di build/deployment non attestata e nessun criterio di selezione"
    r_runtime = None
    if has_runtime:
        r_runtime = {k for k, r in ref.items() if r["state"] in ATTESTED and (include_unplanned or r["planned"])}

    lab_ref = {k for k, r in ref.items() if r.get("lab")} | {k for k in ref if any(p.search(k[1]) for p in patterns)}

    # --- baseline -------------------------------------------------------------
    base: dict = {}         # componente -> {chiave: versione|None}; una fonte parziale attesta presenze, non assenze
    for row in baseline_rows:
        if row["app_id"] != app:
            continue
        k = gt_entity(row, rules)
        if k:
            d = base.setdefault(row["component"], {})
            versions = [v for v in (d.get(k), row.get("version")) if v]
            d[k] = min(versions) if versions else None

    # --- osservazioni ---------------------------------------------------------
    obs: dict = {}
    partial: dict = {"C": {}, "B": {}}
    for view in ("C", "B"):
        records = extractor.resolve_tool_names(evidence.get(view) or [], rules)     # flussi di un run, per vista
        for record in records:
            for reason in partial_reasons(record):
                partial[view][reason] = partial[view].get(reason, 0) + 1
            rec = map_target(resolve_destinations(record, ctx["app_name"], rules, gateway_mode), ctx["app_name"])
            for e in rec["evidence"]:
                k = _entity(e, rules)
                if k is None or excluded(k):
                    continue
                for v in (view, "CuB"):
                    obs.setdefault((v,) + k, []).append(e)

    def dest_of(k, evs):
        if k[0] == "remote_service":
            return k[1]
        if k[1] in server_dest:
            return server_dest[k[1]]
        if k[0] == "model":
            return MODEL_SERVER
        dests = sorted({e["destination_id"] for e in evs if e["destination_id"] in register_complete})
        return dests[0] if dests else None

    def complete(dest):
        return bool(register_complete.get(dest))

    def verdict_for(k, evs, level):
        r = ref.get(k)
        if r and (level is None or level in r["levels"]):
            if not (level is None and r["levels"] == {"runtime"} and r["state"] == "none"):
                return "correct"
        category = k[0]
        if category == "package":
            own = any((e["direction"] == "response" and e["destination_id"].startswith("lab.app."))
                      or (e["direction"] == "request" and e["declarant"] == "client_library") for e in evs)
            return "incorrect" if own and build_complete and level in (None, "build") else "unverifiable"
        if category == "model":
            return "incorrect" if deploy_complete and level in (None, "deployment") else "unverifiable"
        # contatti e invocazioni: solo il registro completo del destinatario può contraddire
        acted = any(e["assertion"] in ("contact", "invoked", "completed", "error") for e in evs)
        dest = dest_of(k, evs)
        if category == "mcp" and k[1] not in server_dest:          # strumento
            dests = {e["destination_id"] for e in evs if e["assertion"] in ("invoked", "completed", "error")}
            ok = bool(dests) and all(complete(d) for d in dests)
        else:
            ok = complete(dest)
        return "incorrect" if acted and ok and level in (None, "runtime") else "unverifiable"

    def attested_by_register(k):
        r = ref.get(k)
        return bool(r and "runtime" in r["levels"] and r["state"] in ATTESTED)

    def basis_of(k, verdict):
        if attested_by_register(k):
            return "register"
        if k in decisions:
            return "blind_review"
        return "reference" if verdict == "correct" else "none"

    def decided(k, verdict):
        if attested_by_register(k) or k not in decisions:          # il registro indipendente non si sovrascrive
            return verdict
        return {"yes": "correct", "no": "incorrect"}.get(decisions[k], "unverifiable")

    def row_for(view, k, evs, verdict):
        r = ref.get(k)
        versions = sorted({e["declared_version"] for e in evs if e["declared_version"]})
        # versione attribuita dal solo riferimento, prima e indipendentemente dalla predizione HTTP
        by_level = r["versions"] if r else {}
        ref_versions = sorted(set().union(*by_level.values())) if by_level else []
        # piu versioni nello stesso livello = coesistenti; livelli discordi o flag "ambiguous" = attribuzione ambigua
        level_sets = {frozenset(metrics.norm_version(v) for v in s) for s in by_level.values()}
        ambiguous = len(level_sets) > 1 or bool(r and r.get("ambiguous_version"))
        ref_version = ref_versions[0] if len(ref_versions) == 1 and not ambiguous else None
        source = "+".join(name for level, name in (("build", "artifact"), ("deployment", "config"), ("runtime", "register"))
                          if by_level.get(level)) or "none"
        applicable = k[0] in ("package", "model") or (k[0] == "mcp" and (
            k[1] in server_dest or any(e["entity_type"] == "mcp_server" for e in evs)))
        compatible = None
        if versions and ref_versions:
            compatible = any(metrics.versions_match(v, c) for v in versions for c in ref_versions)

        def vv(fn):
            if not applicable or verdict != "correct":
                return "NA"
            if not versions:
                return "not_declared"
            refs = [] if ambiguous else ref_versions
            judged = metrics.version_verdict(versions, refs)
            if fn is any and judged != "unverifiable":
                return "exact" if any(metrics.versions_match(v, c) for v in versions for c in refs) else "incorrect"
            return judged
        if evs:
            lab = all(_lab_destination(e["destination_id"]) and (e["direction"] == "response" or e["assertion"] == "contact")
                      for e in evs)
        else:
            lab = False
        # modelli serviti e server/strumenti MCP raggiunti solo sul laboratorio: infrastruttura, anche se richiesti dall'app
        lab = lab or bool(evs and k[0] in ("model", "mcp") and all(_lab_destination(e["destination_id"]) for e in evs))
        lab = lab or k in lab_ref or any(p.search(k[1]) for p in patterns)
        actionable = k[0] in ("remote_service", "model") or k[0] == "mcp"
        contact = "NA"
        said = {e["assertion"] for e in evs}
        if actionable and said & CONTACT_ASSERTIONS:          # identity/listed/exposed non sono un contatto
            tool_use = k[0] == "mcp" and k[1] not in server_dest and said & {"invoked", "completed", "error"}
            attested = bool(r and r["state"] in (("invoked", "executed") if tool_use else ATTESTED))
            contact = "confirmed" if attested else "not_confirmed" if complete(dest_of(k, evs)) else "unverifiable"
        row = {"run_id": run_id, "app": app, "model": ctx.get("model", "NA"), "scenario": ctx["scenario"],
               "replica": ctx["replica"], "condition": ctx["condition"], "view": view, "category": k[0], "identity": k[1],
               "present_http": int(bool(evs)), "verdict": verdict, "verification_basis": basis_of(k, verdict), "versions": versions, "ref_version": ref_version,
               "ref_version_source": source, "version_applicable": applicable, "ref_versions": ref_versions,
               "version_ambiguous": ambiguous, "version_compatible_any": compatible,
               "unplanned": bool(r and not r["planned"]), "gateway_confounded": int(k in confounded),
               "version_verdict_strict": vv(all), "version_verdict_any": vv(any),
               "gt_runtime_state": r["state"] if r else "none", "contact_verdict": contact,
               "in_R_full": int(k in r_view[view]), "in_R_runtime": None if r_runtime is None else int(k in r_runtime),
               "is_lab_infrastructure": lab, "gateway_reattributed": int(any(e.get("_via_gateway") for e in evs)), "declarants": sorted({e["declarant"] for e in evs}),
               "assertions": sorted({e["assertion"] for e in evs}),
               "evidence_families": sorted({e["evidence_family"] for e in evs}),
               "view_partial_extraction": sorted(set().union(*(partial[w] for w in (("C", "B") if view == "CuB" else (view,)))))}
        for level in LEVELS:
            row[f"verdict_{level}"] = verdict_for(k, evs, level) if evs else ("missed" if r and level in r["levels"] else "NA")
        cumulative: dict = {}
        complete_so_far = True
        for i, comp in enumerate(COMPONENTS):
            d = base.get(comp) or {}
            full = base_status.get(comp) in ("completed", "complete")
            row[f"in_{comp}"] = 1 if k in d else 0 if full else None
            complete_so_far = complete_so_far and full
            if k in d:
                cumulative[k] = cumulative.get(k) or d[k]
            row[f"in_B{i}"] = 1 if k in cumulative else 0 if complete_so_far else None
            row[f"baseline_complete_B{i}"] = complete_so_far
            row[f"baseline_version_B{i}"] = cumulative.get(k)
        return row

    rows = [row_for(k[0], k[1:], evs, decided(k[1:], verdict_for(k[1:], evs, None))) for k, evs in sorted(obs.items())]
    for view in ("C", "B", "CuB"):
        rows += [row_for(view, k, [], "missed") for k in sorted(r_view[view]) if (view,) + k not in obs]
    # righe mancate attestate solo dal registro del run
    for k in sorted(r_runtime or set()):
        for view in ("C", "B", "CuB"):
            if (view == "CuB" or view in ref[k]["rt_views"]) and (view,) + k not in obs and k not in r_view[view]:
                rows.append(row_for(view, k, [], "missed"))
    lab_keys = set(lab_ref)
    return {"run_id": run_id, "app": app, "rows": rows, "r_full": r_full, "r_full_view": r_view, "r_runtime": r_runtime,
            "lab_keys": lab_keys, "r_all_roles": curated_all, "recall_keep": keep, "baseline_status": dict(base_status), "partial_extraction": partial, "reference_kind": reference_kind, "reference_limits": limits, "no_role": no_role,
            "runtime_complete": bool(register_complete) and all(register_complete.values())}


def partial_reasons(record: dict) -> set:
    """Motivi per cui l'estrazione da un flusso è incompleta: un'assenza in quella vista non è prova di assenza."""
    found = {record.get("processing_reason"), record.get("request_processing_reason")} & set(PARTIAL_REASONS)
    if record.get("cookie_names_truncated"):
        found.add("cookie_names_truncated")
    return found


# --- H6 e modelli: la predizione HTTP usa solo le evidenze; compito e registro restano fuori ---------------------------
def http_events(records: list, tools: list, rules: dict, app_name: str) -> tuple[dict, list]:
    """Evidenze di una vista -> ({(server, strumento, stato): n. record}, eventi fuori griglia)."""
    servers = rules.get("destination_servers") or {}
    implied = {"listed": ("listed",), "invoked": ("invoked",), "completed": ("invoked", "completed"),
               "error": ("invoked", "error")}
    counts: dict = {}
    off = set()
    for record in extractor.resolve_tool_names(records, rules):
        seen = set()
        for e in resolve_destinations(record, app_name, rules, "primary")["evidence"]:
            if e["entity_type"] != "mcp_tool" or e["assertion"] not in implied:      # proposta del modello: esclusa
                continue
            pair = (servers.get(e["destination_id"]), canon("mcp_tool", e["proposed_identity"], rules))
            if pair in tools:
                seen.update(pair + (state,) for state in implied[e["assertion"]])
            else:
                off.add((e["destination_id"], pair[1], e["assertion"]))
        for key in seen:
            counts[key] = counts.get(key, 0) + 1
    return counts, sorted(off)


def register_events(gt_rows: list, run_id: str, tools: list) -> dict:
    """Righe runtime di un run -> {server: {(strumento, stato): n. eventi}}."""
    out: dict = {server: {} for server, _ in tools}
    for row in gt_rows:
        if row.get("level") != "runtime" or row["run_id"] != run_id:
            continue
        n = int(row.get("count") or 1)
        if row["entity_type"] == "mcp_server" and row.get("detail") == "tools_listed":
            for server, tool in tools:
                if server == row["entity_name"]:
                    out[server][(tool, "listed")] = out[server].get((tool, "listed"), 0) + n
        if row["entity_type"] != "mcp_tool":
            continue
        server, tool = row["entity_name"].split("/", 1)
        state = row["state"]
        if state == "executed":
            state = {"success": "completed", "error": "error"}.get(str(row.get("detail", "")).split(":")[0])
        if server in out and state:
            out[server][(tool, state)] = out[server].get((tool, state), 0) + n
    for events in out.values():
        for tool in {t for t, _ in events}:
            finished = events.get((tool, "completed"), 0) + events.get((tool, "error"), 0)
            if finished > events.get((tool, "invoked"), 0):
                events[(tool, "invoked")] = finished
    return out


def h6_run(plan: dict, required: list, tools: list, gt_rows: list, evidence: dict, register_complete: dict,
           rules: dict) -> dict:
    """Ingresso di metrics.h6a_grid/h6b_rows. R1/R2 passano register_run_id = run R0 di origine."""
    servers = rules.get("destination_servers") or {}
    dest = {name: d for d, name in servers.items()}
    events = register_events(gt_rows, plan.get("register_run_id") or plan["run_id"], tools)
    http, off, truncated = {}, [], {}
    for view in ("C", "B"):
        if view in evidence:
            http[view], extra = http_events(evidence[view], tools, rules, str(plan.get("app", "")).lower())
            off += [(view,) + x for x in extra]
            truncated[view] = sorted({servers[r["destination_id"]] for r in evidence[view] if r.get("destination_id") in servers
                                      and "list_items_truncated" in partial_reasons(r)})
    return dict(plan, required=set(required), http=http, off_grid=off, server_names=dict(servers), http_truncated=truncated,
                register={s: {"complete": bool(register_complete.get(dest.get(s))), "events": ev} for s, ev in events.items()})


def model_states(gt_rows: list, evidence: dict, run_id: str, rules: dict) -> dict:
    """Configurato (deployment), richiesto e dichiarato (HTTP), esecuzione attestata (log per task: prova indiretta)."""
    def names(level, **need):
        return sorted({canon("ai_model", r["entity_name"], rules) for r in gt_rows if r.get("level") == level
                       and r["entity_type"] == "model" and all(r.get(k) == v for k, v in need.items())})

    def seen(assertion):
        return sorted({e["proposed_identity"] for v in evidence.values() for rec in v for e in rec["evidence"]
                       if e["assertion"] == assertion and CATEGORY.get(e["entity_type"]) == "model"})
    return {"configured": names("deployment"), "requested": seen("model_requested"), "declared": seen("model_declared"),
            "attested_execution": names("runtime", run_id=run_id, state="executed"), "attestation": "indiretta (log per task)"}


def operational_sets(result: dict) -> tuple[set, set]:
    """(osservati via HTTP, attestati dal registro) come {(app, (categoria, identità), run_id)} per metrics.operational."""
    app, run = result["app"], result["run_id"]
    acted = {"contact", "invoked", "completed", "error", "model_requested", "model_declared"}
    http = {(app, (r["category"], r["identity"]), run) for r in result["rows"]
            if r["view"] == "CuB" and r["category"] != "package" and set(r["assertions"]) & acted
            and set(r["declarants"]) != {"experiment_driver"}}
    reg = {(app, k, run) for k in (result["r_runtime"] or set()) if k[0] != "package"}
    return http, reg


# --- lettura dei file ---------------------------------------------------------
def register_destinations(meta: dict) -> dict:
    """runtime.meta.json -> {destination_id: completo}."""
    out = {}
    for path, info in (meta.get("registers") or {}).items():
        stem = os.path.basename(path).rsplit(".", 1)[0]
        m = re.match(r"^mcp_([ab])_register$", stem)
        out[f"lab.mcp-{m.group(1)}" if m else stem] = bool(info.get("complete"))
    return out


def load_coverage(gt_dir: str, app_id: str) -> dict:
    path = os.path.join(gt_dir, "coverage.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return (json.load(fh).get("apps") or {}).get(app_id) or {}


def _jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def _csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_run(run_dir: str, app_name: str) -> tuple[dict, dict]:
    """Il contesto (app, scenario, replica, modello) viene dal piano in run.json: le evidenze sono cieche."""
    with open(os.path.join(run_dir, "run.json"), encoding="utf-8") as fh:
        run = json.load(fh)
    if run.get("dry_run") or str(run.get("run_id", "")).startswith("DRY-"):
        raise ValueError(f"{run.get('run_id')}: prova a secco, esclusa dall'analisi")
    plan = run["plan"]
    model = plan.get("model_id")
    ctx = {"run_id": run["run_id"], "app_id": plan.get("application_id") or plan.get("app_id"), "app_name": app_name,
           "scenario": plan["scenario"], "replica": int(plan.get("replica") or 0),
           "model": "NA" if model in (None, "", "none") else model, "condition": plan.get("condition") or "R0"}
    return ctx, {v: _jsonl(os.path.join(run_dir, f"evidence_{v}.jsonl")) for v in ("C", "B")}


def load_gt(gt_dir: str) -> tuple[list[dict], dict]:
    rows = [dict(r, level=level) for level in LEVELS for r in _csv(os.path.join(gt_dir, f"{level}.csv"))]
    meta_path = os.path.join(gt_dir, "runtime.meta.json")
    meta = {}
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
    return rows, register_destinations(meta)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    for flag in ("run-dir", "gt", "baseline", "app-name"):
        ap.add_argument(f"--{flag}", required=True)
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--rules")
    ap.add_argument("--curated", help="cartella del riferimento curato")
    ap.add_argument("--decisions", help="CSV app_id,category,identity,decision (verifica cieca)")
    ap.add_argument("--gateway-mode", choices=["primary", "deployment"], default="primary")
    ap.add_argument("--r3-pairing", action="store_true", help="lato R0 della coppia R0/R3")
    ap.add_argument("--include-runtime-in-rfull", action="store_true")
    a = ap.parse_args(argv)
    ctx, evidence = load_run(a.run_dir, a.app_name)
    gt_rows, complete = load_gt(a.gt)
    cover = load_coverage(a.gt, ctx["app_id"])
    if os.path.isdir(a.baseline):                                   # P/D/K/J + stato della procedura
        baseline_rows, status = procedure.load_baseline(a.baseline, ctx["app_id"])
        cover = dict(cover, baseline=status)
    else:
        baseline_rows = _csv(a.baseline)
    unverifiable_entries = []
    if a.curated:
        curated, unverifiable_entries = procedure.curated_rows(
            procedure.load_curated(a.curated), ctx["app_id"], model=ctx["model"],
            include_lab_services=bool(perimeter.config().get("recall_lab_http_services")))
        gt_rows = gt_rows + curated
        if curated:
            cover = dict(cover, curated_criterion=cover.get("curated_criterion") or "ruoli (ANALYSIS_RULES 6)")
    decisions = {(r["category"], r["identity"]): r["decision"] for r in _csv(a.decisions or "")
                 if r["app_id"] == ctx["app_id"]}
    res = build_rows(ctx, evidence, gt_rows, baseline_rows, complete, common.load_rules(a.rules),
                     gateway_mode=a.gateway_mode, r3_pairing=True if a.r3_pairing else None,
                     include_runtime_in_rfull=a.include_runtime_in_rfull,
                     coverage=cover, decisions=decisions)
    res["curated_unverifiable"] = unverifiable_entries
    for k in ("r_full", "lab_keys", "no_role", "r_all_roles", "recall_keep"):
        res[k] = sorted(res[k])
    res["r_full_view"] = {v: sorted(s) for v, s in res["r_full_view"].items()}
    res["r_runtime"] = None if res["r_runtime"] is None else sorted(res["r_runtime"])
    with open(a.output, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
