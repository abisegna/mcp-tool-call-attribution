"""Metriche E1–E5 (phase2_design/analysis/metrics.md). Funzioni pure; denominatore nullo -> None (NA).

Riga di valutazione (L4): {app, model, scenario, replica, run_id, view, category, identity, verdict (correct|incorrect|
unverifiable|missed), versions[], ref_version, version_applicable, baseline_version, in_B0..in_B3, is_lab_infrastructure,
declarants[]}. Chiave identità = (category, identity). Le righe con solo declarant experiment_driver sono escluse.

L2 (app, identita): regola primaria "prudent" (contraddizione verificata > successo > irrisolto > mancata), con flag
mixed_outcomes (successo e contraddizione) e has_unresolved (almeno un'osservazione senza prova decisiva: un caso corretto
resta corretto, il flag lo rende visibile). "best" solo come sensibilita. exclude_lab=True di default sull'inventario e G/A. Delta di versione solo sulle identita corrette in entrambe le condizioni."""
from __future__ import annotations

import hashlib
import json
import random
import re

_RANK = {"correct": 0, "incorrect": 1, "unverifiable": 2, "missed": 3}
_PRUDENT = {"incorrect": 0, "correct": 1, "unverifiable": 2, "missed": 3}
_RULES = {"prudent": _PRUDENT, "pessimistic": _PRUDENT, "best": _RANK}
DEFAULT_RULE = "prudent"
SOURCES = ("P", "D", "K", "J")


def ratio(n, d):
    return None if not d else n / d


def key(r):
    return (r["category"], r["identity"])


def included(rows):
    return [r for r in rows if not (r.get("declarants") and set(r["declarants"]) == {"experiment_driver"})]


def norm_version(v) -> str:
    """Regole congelate: 'v' iniziale; revisione Debian/Ubuntu (-N~debXuY, +deb…, -NubuntuM) e metadati '+build'."""
    s = str(v).strip()
    s = s[1:] if s[:1] in "vV" and s[1:2].isdigit() else s
    s = re.sub(r"^\d+:", "", s)
    s = re.sub(r"(-\d+)?([~+](deb|ubuntu)[\w.+~]*)$|-\d+ubuntu[\w.]*$", "", s)
    return s.split("+", 1)[0]


def versions_match(a, b) -> bool:
    return norm_version(a) == norm_version(b)


# --- aggregazione L1..L4 -------------------------------------------------------
_LEVELS = {"L1": (), "L2": ("app",), "L2M": ("app", "model"), "L3": ("app", "model", "scenario"), "L4": ("run_id",)}


def _membership(values) -> int | None:
    """Presenza attestata > indeterminata > assenza."""
    return 1 if any(v == 1 for v in values) else None if any(v is None for v in values) else 0


def _merge(group: list, rank: dict) -> dict:
    """Unisce le righe di una stessa chiave; il risultato non dipende dal loro ordine."""
    group = sorted(group, key=lambda r: json.dumps(r, sort_keys=True, default=str))
    verdicts = [r["verdict"] for r in group]
    out = dict(group[0], verdict=min(verdicts, key=rank.__getitem__),
               versions=sorted({v for r in group for v in r.get("versions") or []}),
               mixed_outcomes="correct" in verdicts and "incorrect" in verdicts, has_unresolved="unverifiable" in verdicts)
    sets = {}
    for r in group:
        values = r.get("ref_versions") or ([r["ref_version"]] if r.get("ref_version") else [])
        if values:
            sets.setdefault(frozenset(norm_version(v) for v in values), sorted(values))
    ambiguous = len(sets) > 1 or any(r.get("version_ambiguous") for r in group)     # attribuzioni discordanti
    chosen = [] if ambiguous or not sets else next(iter(sets.values()))
    bases = {r.get("verification_basis") for r in group} - {None}
    if bases:
        out["verification_basis"] = next(b for b in ("register", "blind_review", "reference", "none") if b in bases)
    out["ref_version"], out["version_ambiguous"] = (chosen[0] if len(chosen) == 1 else None), ambiguous
    out["ref_versions"] = chosen
    for f in [f"in_B{k}" for k in range(4)] + [f"in_{s}" for s in SOURCES]:
        if any(f in r for r in group):
            out[f] = _membership([r.get(f, 0) for r in group])
    for k in range(4):
        f = f"baseline_version_B{k}"
        if any(f in r for r in group):
            out[f] = min((r[f] for r in group if r.get(f)), default=None)
        f = f"baseline_complete_B{k}"
        if any(f in r for r in group):
            out[f] = all(r.get(f, True) for r in group)
    return out


def aggregate(rows, level: str, n_replicas: int = 3, rule: str = DEFAULT_RULE) -> dict:
    groups: dict = {}
    for r in included(rows):
        groups.setdefault(tuple(r[f] for f in _LEVELS[level]) + key(r), []).append(r)
    out = {}
    for k, group in groups.items():
        out[k] = _merge(group, _RULES[rule])
        if level == "L3":
            out[k]["replica_stability"] = f"{len({r['replica'] for r in group if r['verdict'] != 'missed'})}/{n_replicas}"
    return out


def _by_identity(rows, l2_rule: str = DEFAULT_RULE) -> dict:
    """Unione per (category, identity) entro il gruppo passato (tipicamente una app: L2).
    Laboratorio: identita di laboratorio solo se lo sono tutte le righe osservate (le missed hanno solo il pattern)."""
    groups: dict = {}
    for r in included(rows):
        groups.setdefault(key(r), []).append(r)
    out = {}
    for k, group in groups.items():
        out[k] = _merge(group, _RULES[l2_rule])
        observed = [bool(r.get("is_lab_infrastructure")) for r in group if r["verdict"] != "missed"]
        out[k]["is_lab_infrastructure"] = all(observed) if observed else any(r.get("is_lab_infrastructure") for r in group)
    return out


def lab_identities(rows) -> set:
    return {k for k, r in _by_identity(rows).items() if r["is_lab_infrastructure"]}


def _without(rows, keys: set) -> list:
    return [r for r in rows if key(r) not in keys]


def correct_set(rows, l2_rule: str = DEFAULT_RULE, exclude_lab: bool = True) -> set:
    return {k for k, r in _by_identity(rows, l2_rule).items()
            if r["verdict"] == "correct" and not (exclude_lab and r["is_lab_infrastructure"])}


def run_counts(rows) -> dict:
    """Conteggi per (run, identita), prima di qualsiasi unione."""
    per: dict = {}
    for r in included(rows):
        run = r.get("run_id") or tuple(r.get(f) for f in ("model", "scenario", "replica", "condition"))
        k = (r.get("app"), run) + key(r)
        if k not in per or _PRUDENT[r["verdict"]] < _PRUDENT[per[k]]:
            per[k] = r["verdict"]
    return {v: sum(1 for x in per.values() if x == v) for v in _RANK}


# --- E1 -----------------------------------------------------------------------
def lab_stratum(rows, r_full: set | None, lab_keys: set, r_all: set | None = None, l2_rule: str = DEFAULT_RULE) -> dict:
    """Precisione e recall dei soli servizi di laboratorio: numeratore e denominatore dello stesso strato."""
    rows = list(rows)
    lab = lab_identities(rows) | set(lab_keys)
    ref = None if r_full is None else set(r_full) & lab
    return identity_metrics([r for r in rows if key(r) in lab], ref, None, l2_rule, exclude_lab=False,
                            r_all=None if r_all is None else set(r_all) & lab)


def identity_metrics(rows, r_full: set | None, r_runtime: set | None, l2_rule: str = DEFAULT_RULE, exclude_lab: bool = True,
                     lab_keys: set = frozenset(), r_all: set | None = None,
                     recall_keep: set = frozenset()) -> dict:
    """r_full = sottoinsieme che parla HTTP (per ruolo); r_all = tutti i ruoli del riferimento curato.
    lab_keys: chiavi di laboratorio del riferimento senza righe (evalrows: lab_keys). r_full None = riferimento NA."""
    rows = list(rows)
    if exclude_lab:
        lab = lab_identities(rows) | set(lab_keys)
        kept_found = correct_set([x for x in rows if key(x) in recall_keep], l2_rule, exclude_lab=False)
        lab_recall = lab - set(recall_keep)                      # escluse dal recall; precisione e G/A: tutte le lab
        rows, r_full = _without(rows, lab), None if r_full is None else set(r_full) - lab_recall
        r_runtime = None if r_runtime is None else set(r_runtime) - lab
    if r_all is not None and exclude_lab:
        r_all = set(r_all) - lab_recall
    ids = _by_identity(rows, l2_rule)
    n = {v: sum(1 for r in ids.values() if r["verdict"] == v) for v in _RANK}
    cp = {k for k, r in ids.items() if r["verdict"] == "correct"}
    found = cp | (kept_found if exclude_lab else set())
    C, E, U = n["correct"], n["incorrect"], n["unverifiable"]
    runs = run_counts(rows)
    pess = [r["verdict"] for r in _by_identity(rows, "pessimistic").values()]
    Cp, Ep = pess.count("correct"), pess.count("incorrect")
    return {"C_plus": C, "E": E, "U": U, "N": C + E, 
            "missed": None if r_full is None else len(set(r_full) - found), "R_full": None if r_full is None else len(r_full),
            "recall_full": None if r_full is None else ratio(len(found & set(r_full)), len(r_full)),
            "R_all_roles": None if r_all is None else len(r_all),
            "recall_all_roles": None if r_all is None else ratio(len(found & set(r_all)), len(r_all)),
            "mixed": sum(1 for r in ids.values() if r["mixed_outcomes"]),
            "correct_with_unresolved": sum(1 for r in ids.values() if r["verdict"] == "correct" and r["has_unresolved"]),
            "R_runtime": None if r_runtime is None else len(r_runtime),
            "recall_runtime": None if r_runtime is None else ratio(len(cp & r_runtime), len(r_runtime)),
            "precision_verified": ratio(C, C + E), "precision_conservative": ratio(C, C + E + U),
            "unverifiable_rate": ratio(U, C + E + U),
            "l2_rule": l2_rule, "C_runs": runs["correct"], "E_runs": runs["incorrect"], "U_runs": runs["unverifiable"],
            "precision_verified_runs": ratio(runs["correct"], runs["correct"] + runs["incorrect"]),
            "E_any_L2": Ep, "precision_verified_L2_pessimistic": ratio(Cp, Cp + Ep)}


def version_verdict(versions, references) -> str:
    """references: insieme delle versioni coesistenti attribuite (gia prive di ambiguita).
    exact = insiemi uguali; una parte soltanto delle coesistenti non e attribuibile a un'istanza."""
    got, ref = {norm_version(v) for v in versions}, {norm_version(v) for v in references}
    if not got or not ref:
        return "unverifiable"
    return "exact" if got == ref else "unverifiable" if got < ref else "incorrect"


def reference_set(r) -> list:
    if r.get("version_ambiguous"):
        return []
    if r.get("ref_version"):
        return [r["ref_version"]]
    return list(r.get("ref_versions") or [])


def _version_counts(ids: list) -> dict:
    declared = [r for r in ids if r["versions"]]
    judged = [(r, version_verdict(r["versions"], reference_set(r))) for r in declared]
    ver = [r for r, v in judged if v != "unverifiable"]
    strict = sum(1 for _, v in judged if v == "exact")
    any_ = sum(1 for r in ver if any(versions_match(v, c) for v in r["versions"] for c in reference_set(r)))
    unv = len(declared) - len(ver)
    return {"applicable": len(ids), "declared": len(declared), "verifiable": len(ver), "exact_strict": strict,
            "exact_any": any_, "VA": ratio(len(declared), len(ids)), "VAcc_strict": ratio(strict, len(ver)),
            "VAcc_any": ratio(any_, len(ver)), "VAcc_conservative": ratio(strict, len(ver) + unv),
            "unverifiable_version_share": ratio(unv, len(declared))}


def version_metrics(rows, l2_rule: str = DEFAULT_RULE, exclude_lab: bool = True) -> dict:
    if exclude_lab:
        rows = _without(rows, lab_identities(rows))
    return _version_counts([r for r in _by_identity(rows, l2_rule).values()
                            if r["verdict"] == "correct" and r.get("version_applicable", True)])


# --- E2 -----------------------------------------------------------------------
def _to_review(r) -> bool:
    """Identita osservata senza verifica cieca ne attestazione di registro. G e definitivo solo se non ne restano."""
    basis = r.get("verification_basis")
    return r["verdict"] != "missed" and basis in ("reference", "none")


def incremental_value(rows, r_full_size: int | None, baseline_status: dict | None = None) -> dict:
    """G_k, A_k per B0..B3 su identità L2 di UNA app; laboratorio escluso. G_k/A_k sono None se un caso resta indeterminato
    (fonte non completa): G_k_confirmed e G_k_unresolved lo quantificano."""
    ids = [r for r in _by_identity(rows).values() if r["verdict"] == "correct" and not r.get("is_lab_infrastructure")]
    out = {}
    for k in range(4):
        new = [r for r in ids if r.get(f"in_B{k}", 0) == 0]
        unknown = [r for r in ids if r.get(f"in_B{k}", 0) is None]
        lacking = [r for r in ids if r.get(f"in_B{k}", 0) == 1 and r["versions"]
                   and not r.get(f"baseline_version_B{k}", r.get("baseline_version"))]
        enr = [r for r in lacking if r.get(f"baseline_complete_B{k}", True)]
        attr_unknown = len(lacking) - len(enr) + sum(1 for r in unknown if r["versions"])
        if baseline_status is not None and any(baseline_status.get(s) not in ("completed", "complete")
                                               for s in SOURCES[:k + 1]):
            out[f"G{k}_confirmed"], out[f"G{k}_unresolved"] = 0, len(new) + len(unknown)
            out[f"G{k}"] = out[f"G{k}_norm"] = out[f"A{k}"] = None
            out[f"G{k}_pending_review"] = out[f"A{k}_confirmed"] = out[f"A_unverifiable{k}"] = 0
            out[f"A{k}_unresolved"] = 0
            continue
        undetermined = bool(unknown) or len(enr) < len(lacking)
        out[f"G{k}_confirmed"], out[f"G{k}_unresolved"] = len(new), len(unknown)
        out[f"G{k}_pending_review"] = sum(1 for r in _by_identity(rows).values()
                                          if not r.get("is_lab_infrastructure") and r.get(f"in_B{k}", 0) == 0
                                          and _to_review(r))
        out[f"G{k}"] = None if unknown else len(new)
        out[f"G{k}_norm"] = None if unknown else ratio(len(new), r_full_size)
        confirmed = sum(1 for r in enr if r.get("ref_version")
                        and all(versions_match(v, r["ref_version"]) for v in r["versions"]))
        out[f"A{k}_confirmed"], out[f"A{k}_unresolved"] = confirmed, attr_unknown
        out[f"A{k}"] = None if undetermined else confirmed
        out[f"A_unverifiable{k}"] = sum(1 for r in enr if not r.get("ref_version"))
    return out


def leave_one_source_out(rows) -> dict:
    """G rispetto all'unione delle tre fonti restanti (l'attribuzione dipende dall'ordine P, D, K, J)."""
    ids = [r for r in _by_identity(rows).values() if r["verdict"] == "correct" and not r["is_lab_infrastructure"]]
    out = {}
    for left in SOURCES:
        member = [_membership([r.get(f"in_{s}") for s in SOURCES if s != left]) for r in ids]
        out[left] = {"G_confirmed": member.count(0), "G_unresolved": member.count(None),
                     "G": None if None in member else member.count(0)}
    return out


def g_candidates(rows, aliases: dict | None = None) -> list[dict]:
    """Candidati a G3: corretti, non di laboratorio, non attestati in B3. status: candidate | indeterminate."""
    out = []
    for k, r in sorted(_by_identity(rows).items()):
        pending = _to_review(r)
        if r["is_lab_infrastructure"] or r.get("in_B3", 0) == 1 or not (
                r["verdict"] == "correct" or (r["verdict"] != "missed" and "verification_basis" in r)):
            continue
        out.append({"app": r["app"], "category": k[0], "identity": k[1],
                    "aliases": sorted(a for a, c in (aliases or {}).items() if c == k[1]),
                    **{f"in_{s}": r.get(f"in_{s}") for s in SOURCES},
                    "status": "indeterminate" if r.get("in_B3", 0) is None else "to_review" if pending else "candidate",
                    "evidence": {f: r.get(f) for f in ("declarants", "assertions", "evidence_families", "versions")},
                    "decision_reason": f"esito {r['verdict']}; " + ("procedura non completata" if r.get("in_B3", 0) is None
                                                                  else "assente in P, D, K, J completati")})
    return out


def blind_sheets(candidates: list, controls: list, seed: int) -> tuple[list, list]:
    """(scheda cieca, chiave). La scheda non contiene provenienza, fonti, evidenza HTTP né esito atteso."""
    cases = [dict(c, origin="candidate", expected="") for c in candidates]
    cases += [dict(c, origin=f"control_{c['control']}", expected={"present": "yes", "absent": "no"}[c["control"]])
              for c in controls]
    for c in cases:
        c["case_id"] = hashlib.sha256(f"{seed}|{c['app']}|{c['category']}|{c['identity']}".encode()).hexdigest()[:10]
    cases.sort(key=lambda c: c["case_id"])
    random.Random(seed).shuffle(cases)
    blank = {"present (yes/no/unresolved)": "", "evidence": "", "reason": "", "reviewer": ""}
    sheet = [{**{f: c[f] for f in ("case_id", "app", "category", "identity")}, **blank} for c in cases]
    key_ = [{f: c[f] for f in ("case_id", "app", "category", "identity", "origin", "expected")} for c in cases]
    return sheet, key_


def second_review(key_: list, decisions: dict) -> dict:
    """decisions: {case_id: yes|no|unresolved}. Distinta dal denominatore: non modifica R_full."""
    out = {"confirmed": 0, "rejected": 0, "unresolved": 0, "control_errors": 0}
    for c in key_:
        d = decisions.get(c["case_id"])
        if c["origin"] == "candidate":
            out[{"yes": "confirmed", "no": "rejected"}.get(d, "unresolved")] += 1
        elif d in ("yes", "no") and d != c["expected"]:
            out["control_errors"] += 1
    return out


def operational(http: set, register: set) -> dict:
    """Insiemi di (app, destinazione/strumento/modello, run_id). O = osservato via HTTP e attestato nello stesso run."""
    both = http & register
    return {"O_L4": len(both), "O_L2": len({x[:2] for x in both}), "attested_L4": len(register),
            "unconfirmed_http_L4": len(http - register), "operational_recall": ratio(len(both), len(register))}


# --- E3 -----------------------------------------------------------------------
def operational_split(http: set, register: set, controlled: set) -> dict:
    """Servizi controllati (chiavi di laboratorio) riportati a parte dagli altri."""
    def part(lab):
        return operational({x for x in http if (x[1] in controlled) == lab}, {x for x in register if (x[1] in controlled) == lab})
    return {"controlled": part(True), "other": part(False)}


def view_comparison(C: set, B: set, r_full: set | None = None) -> dict:
    union = C | B
    gain = None
    if r_full:
        gain = 100 * (len(union & r_full) - len(C & r_full)) / len(r_full)
    return {"C_only": len(C - B), "B_only": len(B - C), "shared": len(C & B), "union": len(union),
            "backend_exclusive_share": ratio(len(B - C), len(union)), "client_exclusive_share": ratio(len(C - B), len(union)),
            "relative_gain_B": ratio(len(union) - len(C), len(C)), "absolute_gain_pp": gain}


# --- E4 -----------------------------------------------------------------------
def paired_robustness(r0, rk, r_full: set | None, r_full_k: set | None = None, l2_rule: str = DEFAULT_RULE,
                      exclude_lab: bool = True, lab_keys: set = frozenset()) -> dict:
    r_full_k = r_full if r_full_k is None else r_full_k
    if exclude_lab:
        lab = lab_identities(r0) | lab_identities(rk) | set(lab_keys)
        r0, rk = _without(r0, lab), _without(rk, lab)
        r_full, r_full_k = (None if x is None else set(x) - lab for x in (r_full, r_full_k))
    a, b = _by_identity(r0, l2_rule), _by_identity(rk, l2_rule)
    cor0 = {k for k, r in a.items() if r["verdict"] == "correct"}
    lost = {k for k in cor0 if k not in b or b[k]["verdict"] == "missed"}
    kept = {k for k in cor0 if k in b and b[k]["verdict"] == "correct"}
    with_ver = [k for k in kept if a[k]["versions"]]
    m0, mk = identity_metrics(r0, r_full, None, l2_rule), identity_metrics(rk, r_full_k, None, l2_rule)
    # sottoinsieme appaiato: VA su identita corrette in entrambe; VAcc su quelle con versione verificabile in entrambe
    shared = [k for k in sorted(kept) if a[k].get("version_applicable", True) and b[k].get("version_applicable", True)]
    both_ver = [k for k in shared if all(x[k]["versions"] and x[k].get("ref_version") for x in (a, b))]
    va0, vak = (_version_counts([x[k] for k in shared]) for x in (a, b))
    v0, vk = (_version_counts([x[k] for k in both_ver]) for x in (a, b))

    def delta(x, y):
        return None if x is None or y is None else y - x

    def wrong(r):
        return bool(r.get("ref_version")) and not all(versions_match(v, r["ref_version"]) for v in r["versions"])
    cork = {k for k, r in b.items() if r["verdict"] == "correct"}
    return {"gained": len(cork - cor0), "conflicts": sum(1 for r in b.values() if r["mixed_outcomes"]),
            "errors_rk": mk["E"], "unverifiable_rk": mk["U"], "lost": len(lost), "discordant": sum(1 for k in with_ver if b[k]["versions"] and
                                                 set(map(norm_version, a[k]["versions"])) != set(map(norm_version, b[k]["versions"]))),
            "became_incorrect": sum(1 for k in cor0 if k in b and b[k]["verdict"] == "incorrect"),
            "unverifiable_shift": mk["U"] - m0["U"],
            "preserved_without_version": sum(1 for k in kept if not a[k]["versions"]),
            "preserved_version_kept": sum(1 for k in with_ver if b[k]["versions"] and not wrong(b[k])),
            "preserved_version_lost": sum(1 for k in with_ver if not b[k]["versions"]),
            "preserved_version_wrong": sum(1 for k in with_ver if b[k]["versions"] and wrong(b[k])),
            "delta_recall_full": delta(m0["recall_full"], mk["recall_full"]),
            "delta_precision_verified": delta(m0["precision_verified"], mk["precision_verified"]),
            "delta_precision_conservative": delta(m0["precision_conservative"], mk["precision_conservative"]),
            "delta_VA": delta(va0["VA"], vak["VA"]), "delta_VAcc_strict": delta(v0["VAcc_strict"], vk["VAcc_strict"]),
            "delta_VAcc_any": delta(v0["VAcc_any"], vk["VAcc_any"]), "n_paired_VA": len(shared), "n_paired_VAcc": len(both_ver)}


# --- E5 / H6 -------------------------------------------------------------------
H6_STATES = ("listed", "invoked", "completed", "error")
H6_VIEWS = ("C", "B", "CuB")


def _confusion_summary(outcomes: list) -> dict:
    n = {v: outcomes.count(v) for v in ("TP", "FP", "FN", "TN", "unverifiable")}
    n.update(precision=ratio(n["TP"], n["TP"] + n["FP"]), recall=ratio(n["TP"], n["TP"] + n["FN"]),
             specificity=ratio(n["TN"], n["TN"] + n["FP"]), fpr=ratio(n["FP"], n["FP"] + n["TN"]))
    return n


def _outcome(expected: bool | None, got: bool | None) -> str:
    if expected is None or got is None:
        return "unverifiable"
    return ("TP" if got else "FN") if expected else ("FP" if got else "TN")


def confusion(cells) -> dict:
    """cells: {expected, invoked (registro lato server), register_complete}. Registro incompleto: non verificabile."""
    return _confusion_summary([_outcome(bool(c["expected"]), bool(c["invoked"]) if c.get("register_complete") else None)
                               for c in cells])


def _attested(run: dict, server: str, tool: str, state: str) -> tuple[bool | None, int]:
    reg = (run.get("register") or {}).get(server) or {}
    n = (reg.get("events") or {}).get((tool, state), 0)
    return (bool(n) if reg.get("complete") else None), n           # incompleto = non verificabile (regola 7)


def h6a_grid(runs: list, tools: list) -> list[dict]:
    """HTTP riconosce l'evento? Griglia completa run x server x strumento x vista x stato; verita = registro del server.
    Le celle non sono repliche indipendenti."""
    cells = []
    for run in runs:
        for server, tool in tools:
            for view in H6_VIEWS:
                http = [(run.get("http") or {}).get(v) for v in (("C", "B") if view == "CuB" else (view,))]
                for state in H6_STATES:
                    truth, reg_n = _attested(run, server, tool, state)
                    n = sum((h or {}).get((server, tool, state), 0) for h in http)
                    cut = any(server in (run.get("http_truncated") or {}).get(v, ()) for v in (("C", "B") if view == "CuB" else (view,)))
                    seen = True if n else None if cut or any(h is None for h in http) else False
                    cells.append({"run_id": run["run_id"], "app": run.get("app"), "model": run.get("model"), "server": server,
                                  "tool": tool, "view": view, "state": state, "register_count": reg_n, "http_count": n,
                                  "outcome": _outcome(truth, seen)})
        cells += _off_grid_cells(run, tools)
    return cells


def _off_grid_cells(run: dict, tools: list) -> list[dict]:
    """Eventi fuori piano (decisione 23-12-2026): confermato dal registro = TP (comportamento inatteso dell'app);
    FP solo se un registro completo lo contraddice; altrimenti non verificabile. Solo positivi: nessun TN."""
    implied = {"listed": ("listed",), "invoked": ("invoked",), "completed": ("invoked", "completed"),
               "error": ("invoked", "error")}
    register = run.get("register") or {}
    names = run.get("server_names") or {}
    seen: dict = {}
    for view, dest, tool, assertion in run.get("off_grid") or []:
        for state in implied[assertion]:
            for v in (view, "CuB"):
                seen[(v, names.get(dest, dest), tool, state)] = 1
    for server, reg in register.items():                 # eventi fuori piano nel registro e non visti in HTTP
        for (tool, state), n in (reg.get("events") or {}).items():
            if n and (server, tool) not in tools:
                for v in H6_VIEWS:
                    seen.setdefault((v, server, tool, state), 0)
    cells = []
    for (view, server, tool, state), http in sorted(seen.items(), key=str):
        truth, reg_n = _attested(run, server, tool, state)
        cells.append({"run_id": run["run_id"], "app": run.get("app"), "model": run.get("model"), "server": server,
                      "tool": tool, "view": view, "state": state, "register_count": reg_n, "http_count": http,
                      "outcome": _outcome(truth, bool(http)), "off_grid": 1})
    return cells


def h6a_summary(cells: list, by: tuple = ("view", "state")) -> dict:
    groups: dict = {}
    for c in cells:
        groups.setdefault(tuple(c[f] for f in by), []).append(c["outcome"])
    return {k: _confusion_summary(v) for k, v in sorted(groups.items(), key=str)}


def h6b_rows(runs: list, tools: list) -> list[dict]:
    """L'agente usa lo strumento richiesto? Una riga per run x server x strumento (non per vista)."""
    rows = []
    for run in runs:
        for server, tool in tools:
            required = (server, tool) in run["required"]
            used, n = _attested(run, server, tool, "invoked")
            outcome = "unverifiable" if used is None else {(True, True): "used_required", (True, False): "omission",
                                                          (False, True): "unexpected", (False, False): "correct_nonuse"}[
                (required, used)]
            rows.append({"run_id": run["run_id"], "app": run.get("app"), "model": run.get("model"), "server": server,
                         "tool": tool, "required": required, "outcome": outcome, "calls": n,
                         "completed": _attested(run, server, tool, "completed")[0],
                         "error": _attested(run, server, tool, "error")[0]})
    return rows


def h6b_summary(rows: list) -> dict:
    """Omissioni, invocazioni inattese e concordanza esatta dell'insieme degli strumenti per compito (run)."""
    tasks: dict = {}
    for r in rows:
        tasks.setdefault(r["run_id"], []).append(r["outcome"])
    exact = [False if {"omission", "unexpected"} & set(v) else None if "unverifiable" in v else True for v in tasks.values()]
    n = [r["outcome"] for r in rows]
    required = n.count("used_required") + n.count("omission")
    other = n.count("unexpected") + n.count("correct_nonuse")
    return {"omissions": n.count("omission"), "unexpected": n.count("unexpected"), "unverifiable": n.count("unverifiable"),
            "omission_rate": ratio(n.count("omission"), required), "unexpected_rate": ratio(n.count("unexpected"), other),
            "tasks_exact": exact.count(True), "tasks_evaluable": len(exact) - exact.count(None),
            "exact_set_agreement": ratio(exact.count(True), len(exact) - exact.count(None))}


# --- aggregati fra app ---------------------------------------------------------
def micro_macro(pairs) -> dict:
    """pairs: (numeratore, denominatore) per app."""
    pairs = list(pairs)
    defined = [(n, d) for n, d in pairs if d and n is not None]
    return {"micro": ratio(sum(n for n, _ in defined), sum(d for _, d in defined)),
            "macro": ratio(sum(n / d for n, d in defined), len(defined)), "n_defined": len(defined),
            "n_missing": len(pairs) - len(defined)}


def paired_bootstrap(per_app: dict, n: int = 2000, seed: int = 0, level: float = 0.95) -> dict:
    """per_app: {app: (valore_a, valore_b)}. Ricampiona le applicazioni (coppie intatte); differenza media b - a."""
    diffs = [b - a for _, (a, b) in sorted(per_app.items()) if a is not None and b is not None]
    if not diffs:
        return {"n_pairs": 0, "n_missing": len(per_app), "diff": None, "low": None, "high": None}
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(n))
    tail = (1 - level) / 2
    return {"n_pairs": len(diffs), "n_missing": len(per_app) - len(diffs), "diff": sum(diffs) / len(diffs),
            "low": means[int(tail * (n - 1))], "high": means[int((1 - tail) * (n - 1))]}
