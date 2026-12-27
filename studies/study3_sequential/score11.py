"""PRIVATE evaluator side. Scoring and tables of the prospective study (Phase 11).

score11.py UNITS_DIR PRED_DIR REFERENCE_CSV OUT_DIR

Run after predict11.py (predictions saved and hashed) and reference11.py. One command regenerates every table. Standard library only,
deterministic. Only calls with a 'strong' reference label are counted (N); other captured calls appear in calls.csv as 'unscored' when
a method assigned them and are reported in the capture accounting. The unit of every bootstrap resample is a whole batch (run unit).
A captured call without a prediction row for a method (outside every client window) counts as 'missing' for that method."""
import collections as C, csv, datetime, hashlib, json, math, pathlib, random, re, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib"))
import rules as R

SEED, NBOOT = 10091, 10000
OUTCOMES = ("correct", "wrong", "ambiguous", "inapplicable", "inconsistent", "missing", "abstain", "no_assignment", "conflict", "not_applicable")
FIRST = ["sequential", "single_call", "model_timing", "rank_single", "rank_sequential", "tw_role_res", "tw_role_res+threshold",
         "ct_role_res", "ct_role_res+threshold", "sequential_fallback", "single_call_fallback"]
CONSENSUS_RANK = ("sequential", "single_call", "rank_sequential", "rank_single")
ARMS = ("main", "stag", "adv", "fault", "orig", "model2")
STRATUM = ("app", "conversation", "tasks", "profile")

read_csv = lambda p: list(csv.DictReader(open(p, newline="")))
pct = lambda x: "" if x is None else f"{100 * x:.1f}"
rnd4 = lambda x: "" if x is None else round(x, 4)

def put(path, rows, keys=None):
    keys = keys or list(dict.fromkeys(k for r in rows for k in r)) or ["empty"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, restval="", lineterminator="\n"); w.writeheader(); w.writerows(rows)

def md_table(title, rows, cols=None, note=""):
    s = f"\n### {title}\n\n" + (note + "\n\n" if note else "")
    if not rows: return s + "No data.\n"
    cols = cols or list(dict.fromkeys(k for r in rows for k in r))
    cell = lambda v: str(v).replace("|", "/")
    s += "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    return s + "".join("| " + " | ".join(cell(r.get(c, "")) for c in cols) + " |\n" for r in rows)

# ------------------------------------------------------------ private hook (same procedure as phase10/core model_owners / reference)
def hook(d, tasks):
    """(register rows, {inbound: task index}, {model flow: task index}, {MCP call flow: task index})."""
    reg = R.J(d / "app_register.jsonl"); priv = R.J(d / "private_B.jsonl")
    peer = {r["peer_port"]: r["inbound"] for r in reg if r.get("event") == "task_received"}
    up = {r["flow_id"]: r["upstream_port"] for r in R.J(d / "private_C.jsonl") if "upstream_port" in r}
    task_of = {peer[up[t["flow"]]]: i for i, t in enumerate(tasks) if up.get(t["flow"]) in peer}
    fwd = {r["out_port"]: r["in_port"] for r in reg if r.get("event") == "forward"}

    def owners(ports, event):
        flows, sends = C.defaultdict(list), C.defaultdict(list)
        for r in sorted(priv, key=lambda r: r["t0"]):
            if r["listen_port"] in ports and r["method"] == "POST": flows[r["client_port"]].append(r["flow_id"])
        for r in reg:
            if r.get("event") == event and r.get("method") == "POST": sends[r["local_port"]].append(r.get("inbound"))
        out = {}
        for port, fl in flows.items():
            s = sends.get(fwd.get(port, port), [])
            if len(s) == len(fl): out.update({f: task_of.get(i) for f, i in zip(fl, s)})
        return out
    return reg, task_of, owners((9081,), "model_send"), owners(R.MCP_PORTS, "http_send")

# ------------------------------------------------------------ unit loading
def load_unit(d, planned):
    meta = json.loads((d / "unit.json").read_text()) if (d / "unit.json").exists() else {}
    m = {**meta, **(planned or {})}
    parts = d.name.split("-")
    u = {"unit": d.name, "dir": d, "arm": m.get("arm") or parts[0], "app": m.get("app") or parts[1], "conversation": m.get("conversation", ""),
         "tasks": int(m.get("tasks") or 0), "profile": m.get("profile", ""), "fault": m.get("fault", ""), "model": m.get("model", ""),
         "seed": m.get("seed", ""), "meta": meta, "status": meta.get("status", "no_unit_json"), "error": ""}
    u["sub"] = ""
    if u["arm"] == "stag": u["sub"] = next((x for x in parts if x.startswith("ia")), "")
    if u["arm"] == "adv": u["sub"] = parts[2] if len(parts) > 2 else ""
    try:
        u["calls"], u["client"], u["models"] = R.load(d, u["app"])
    except Exception as e:
        u["calls"], u["client"], u["models"], u["error"] = [], [], [], f"{type(e).__name__}: {e}"[:200]
    received, injected = [], []
    for f in sorted((d / "registers").glob("*.jsonl")):
        for r in R.J(f):
            if r.get("event") == "received": received.append(dict(r, register=f.name))
            if r.get("event") == "fault_injected": injected.append(dict(r, register=f.name))
    u["received"], u["injected"] = received, injected
    return u

def private_tasks(u):
    """{client flow id: tasks_private record}. Closest pairs first on |start difference| + |end difference| (starts alone are
    simultaneous behind the barrier)."""
    priv = u["meta"].get("tasks_private", [])
    pairs = sorted((abs(p["t0"] - o["t0"]) + abs(p["t1"] - o["t1"]), i, j) for i, p in enumerate(priv) for j, o in enumerate(u["client"]))
    out, used = {}, set()
    for _, i, j in pairs:
        if i not in used and u["client"][j]["flow"] not in out: used.add(i); out[u["client"][j]["flow"]] = priv[i]
    return out

# ------------------------------------------------------------ statistics
def cp_upper(k, n, alpha=0.05):
    """one-sided Clopper-Pearson upper bound; equals 1 - alpha^(1/n) when k = 0."""
    if not n: return None
    if k >= n: return 1.0
    if k == 0: return 1 - alpha ** (1 / n)
    lo, hi = k / n, 1.0
    for _ in range(60):
        p = (lo + hi) / 2
        cdf = sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
        lo, hi = (p, hi) if cdf > alpha else (lo, p)
    return hi

class Boot:
    """Resamples of whole batches within strata; the same resamples serve every method and difference of one scope."""
    def __init__(self, units, extra=()):
        self.units = sorted(units, key=lambda u: u["unit"])
        cells = C.defaultdict(list)
        for i, u in enumerate(self.units): cells[tuple(str(u[k]) for k in STRATUM + tuple(extra))].append(i)
        groups = [cells[k] for k in sorted(cells)]
        rnd = random.Random(SEED)
        self.samples = [[i for g in groups for i in rnd.choices(g, k=len(g))] for _ in range(NBOOT)]
        self._n = None
    def ci(self, num, den):
        """95% percentile interval of sum(num)/sum(den) over resamples; num, den are per-batch vectors aligned with self.units."""
        if not sum(den): return None, None
        if self._n is None or self._n[0] != den: self._n = (list(den), [sum(map(den.__getitem__, s)) for s in self.samples])
        vals = sorted(sum(map(num.__getitem__, s)) / n for s, n in zip(self.samples, self._n[1]) if n)
        return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]

def per_batch(units, outcome, method):
    """per-batch Counter of outcomes over strong calls, aligned with units."""
    return [C.Counter(outcome[u["unit"], f, method] for f in u["strong"]) for u in units]

def rule_rows(units, outcome, methods, boot, label):
    units = boot.units; den = [len(u["strong"]) for u in units]; N = sum(den); rows = []
    for m in methods:
        cnt = per_batch(units, outcome, m); tot = sum(cnt, C.Counter())
        row = {**label, "method": m, "batches": len(units), "N": N, **{k: tot[k] for k in OUTCOMES}}
        for name, vec in (("correct", [c["correct"] for c in cnt]), ("wrong", [c["wrong"] for c in cnt]), ("coverage", [c["correct"] + c["wrong"] for c in cnt])):
            lo, hi = boot.ci(vec, den)
            row.update({f"{name}_over_N": rnd4(sum(vec) / N if N else None), f"{name}_lo": rnd4(lo), f"{name}_hi": rnd4(hi)})
        dec = tot["correct"] + tot["wrong"]
        row["risk"] = rnd4(tot["wrong"] / dec if dec else None)
        decided = [c for c in cnt if c["correct"] + c["wrong"]]
        k = sum(c["wrong"] > 0 for c in decided)
        row.update(batches_with_assignment=len(decided), batches_with_assignment_no_wrong=len(decided) - k, batches_with_wrong=k,
                   batch_error_upper95=rnd4(cp_upper(k, len(decided))))
        rows.append(row)
    return rows

def paired_rows(outcome, methods, boot, label):
    units = boot.units; den = [len(u["strong"]) for u in units]; N = sum(den); rows = []
    if "sequential" not in methods or not N: return rows
    a = per_batch(units, outcome, "sequential")
    for m in methods:
        if m == "sequential": continue
        b = per_batch(units, outcome, m)
        row = {**label, "a": "sequential", "b": m, "N": N}
        for k in ("correct", "wrong"):
            diff = [x[k] - y[k] for x, y in zip(a, b)]; lo, hi = boot.ci(diff, den)
            row.update({f"{k}_a": sum(x[k] for x in a), f"{k}_b": sum(y[k] for y in b), f"diff_{k}_points": round(100 * sum(diff) / N, 2),
                        f"diff_{k}_lo": round(100 * lo, 2), f"diff_{k}_hi": round(100 * hi, 2)})
        pairs = [(outcome[u["unit"], f, "sequential"], outcome[u["unit"], f, m]) for u in units for f in u["strong"]]
        row.update(recovered=sum(x == "correct" and y != "correct" for x, y in pairs), lost=sum(x != "correct" and y == "correct" for x, y in pairs))
        rows.append(row)
    return rows

def shown(rows, keys=()):
    """compact markdown form of rule_rows."""
    out = []
    for r in rows:
        v = {k: r[k] for k in keys}
        v.update({"method": r["method"], "batches": r["batches"], "N": r["N"], **{k: r[k] for k in OUTCOMES}})
        for k in ("correct", "wrong", "coverage"):
            v[f"{k}/N % [95% CI]"] = "" if r[f"{k}_over_N"] == "" else f"{pct(r[f'{k}_over_N'])} [{pct(r[f'{k}_lo'])}, {pct(r[f'{k}_hi'])}]"
        out.append(v)
    return out

def full_step(units, outcome, methods, out, prefix, title):
    """Step 1 / step 5 tables."""
    md = f"\n## {title}\n"
    if not units: return md + "\nNo units.\n"
    boot = Boot(units)
    overall = rule_rows(units, outcome, methods, boot, {"scope": "all", "value": "all"})
    paired = paired_rows(outcome, methods, boot, {"scope": "all", "value": "all"})
    breakdown, bpaired = [], []
    for key in ("app", "tasks", "conversation", "profile"):
        for val in sorted({u[key] for u in units}, key=str):
            sub = [u for u in units if u[key] == val]; b = Boot(sub)
            breakdown += rule_rows(sub, outcome, methods, b, {"scope": key, "value": val})
            bpaired += paired_rows(outcome, methods, b, {"scope": key, "value": val})
    put(out / f"{prefix}_overall.csv", overall); put(out / f"{prefix}_paired.csv", paired)
    put(out / f"{prefix}_breakdown.csv", breakdown); put(out / f"{prefix}_breakdown_paired.csv", bpaired)
    md += md_table("All batches", shown(overall), note="N = calls with a strong reference label, all batches, no filtering. Intervals: bootstrap of whole batches within (app, conversation, tasks, profile).")
    md += md_table("Batches without any wrong link", [{k: r[k] for k in ("method", "batches", "batches_with_assignment", "batches_with_assignment_no_wrong", "batches_with_wrong", "batch_error_upper95")} for r in overall],
                   note="batch_error_upper95: one-sided Clopper-Pearson bound on the share of batches (among those with >=1 assignment) containing a wrong link; 1-0.05^(1/B) when none does.")
    md += md_table("Paired differences, sequential minus secondary (percentage points of N)", paired)
    primary = [r for r in breakdown if r["method"] in CONSENSUS_RANK]
    md += md_table("Breakdowns (consensus and ranking; all methods in the CSV)", shown(primary, ("scope", "value")))
    return md

# ------------------------------------------------------------ step 2
def step2(units, outcome, methods, preds, out):
    md = "\n## Step 2: staggered and adversarial arms (never pooled with main)\n"
    ms = [m for m in CONSENSUS_RANK if m in methods]
    for arm in ("stag", "adv"):
        sel = [u for u in units if u["arm"] == arm]
        md += f"\n## Step 2, arm {arm}\n"
        if not sel: md += "\nNo units.\n"; continue
        rows = []
        for scope in (None, "app", "sub"):
            for val in ([None] if scope is None else sorted({u[scope] for u in sel})):
                s = sel if scope is None else [u for u in sel if u[scope] == val]
                rows += rule_rows(s, outcome, ms, Boot(s, extra=("sub",)), {"scope": scope or "all", "value": val or "all"})
        put(out / f"step2_{arm}_rules.csv", rows)
        md += md_table(f"{arm}: coverage and errors", shown(rows, ("scope", "value")))
        if arm == "stag":
            comp = []
            for u in sorted(sel, key=lambda u: u["unit"]):
                cs = R.components(u["calls"], u["client"], u["models"])
                seen = C.Counter(int(p["component"]) for p in preds[u["unit"]] if p["method"] == "sequential" and p["component"] != "")
                comp.append({"unit": u["unit"], "app": u["app"], "intensity": u["sub"], "client_requests": len(u["client"]), "components": len(cs),
                             "requests_per_component": "|".join(str(len(t)) for _, t, _ in cs), "calls_per_component": "|".join(str(len(c)) for c, _, _ in cs),
                             "components_in_predictions": len(seen), "calls_outside_components": len(u["calls"]) - sum(seen.values())})
            put(out / "step2_stag_components.csv", comp)
            sizes = C.defaultdict(C.Counter)
            for r in comp: sizes[r["intensity"]].update(int(x) for x in r["requests_per_component"].split("|") if x)
            md += md_table("stag: connected components by intensity",
                           [{"intensity": k, "batches": sum(r["intensity"] == k for r in comp), "components": sum(v.values()),
                             "size_distribution (requests:components)": " ".join(f"{s}:{n}" for s, n in sorted(v.items()))} for k, v in sorted(sizes.items())])
        else:
            role_rows = []
            for val in ["all"] + sorted({u["sub"] for u in sel}):
                s = [u for u in sel if val == "all" or u["sub"] == val]
                for m in ms:
                    for role in ("victim", "adversary", ""):
                        got = C.Counter(); n = 0
                        for u in s:
                            roles = {k: v.get("role", "") for k, v in private_tasks(u).items()}
                            for f in u["strong"]:
                                if roles.get(u["truth"][f], "") == role: got[outcome[u["unit"], f, m]] += 1; n += 1
                        if role or n: role_rows.append({"kind": val, "method": m, "role_of_true_task": role or "unknown", "N": n, "correct": got["correct"], "wrong": got["wrong"],
                                                        "other": n - got["correct"] - got["wrong"]})
            put(out / "step2_adv_by_role.csv", role_rows)
            md += md_table("adv: outcomes by the role of the call's true task", role_rows)
    return md

# ------------------------------------------------------------ step 3
def msg_ids(msgs):
    out = set()
    for m in msgs:
        if m.get("tool_call_id"): out.add(m["tool_call_id"])
        out.update(c.get("id") for c in m.get("tool_calls") or [])
    return out

def behaviour(u):
    """Private: what the application did with the task hit by the injected fault."""
    d, fault = u["dir"], u["fault"]
    res = {"behaviour": "fault_not_triggered", "detail": "", "victim_task_status": "", "new_calls_after_fault": "", "corrupted_response_unparsable_as_a_whole": ""}
    reg, task_of, mown, cown = hook(d, u["client"])
    models = sorted(u["models"], key=lambda m: m["start"])
    raw = {r["flow_id"]: r for r in R.J(d / "raw_B.jsonl") if "flow_id" in r}
    def msgs(m):
        try: return json.loads(R.body(raw[m["flow"]])).get("messages") or []
        except ValueError: return []
    victim = prop = bad_id = call = None
    if fault == "BADJSON":
        if not (d / "registers/badjson.json").exists(): return res
        # searched in the raw response text: the corrupted body need not be parseable as a whole
        for m in models:
            text = R.body(raw[m["flow"]], "response_chunks")
            if not re.search(r'"arguments":\s*"%', text): continue
            prop, victim, t0 = m, mown.get(m["flow"]), m["start"]
            ids = re.findall(r'"id":\s*"([^"]+)"', text)
            bad_id = m["emitted"][0][0] if m["emitted"] else next((i for i in ids if not i.startswith("chatcmpl")), None)
            try:
                if text.lstrip().startswith("{"): json.loads(text)
            except ValueError: res["corrupted_response_unparsable_as_a_whole"] = "yes"
            break
        if prop is None: return dict(res, behaviour="undetermined", detail="injector fired but no corrupted proposal in traffic")
    else:
        if not u["injected"]: return res
        inj = u["injected"][0]
        rec = next((r for r in u["received"] if r.get("uid") == inj.get("uid")), inj)
        when = datetime.datetime.fromisoformat(rec["timestamp"].replace("Z", "+00:00")).timestamp()
        port = 9710 if "mcp_b" in inj["register"] else 9700
        cand = [c for c in u["calls"] if c["port"] == port and c["args"] == rec.get("args")]
        if not cand: return dict(res, behaviour="undetermined", detail="faulted call not found in traffic")
        call = min(cand, key=lambda c: abs(c["start"] - when)); victim, t0 = cown.get(call["flow"]), call["start"]
        for m in models:
            if m["start"] <= call["start"] and victim is not None and mown.get(m["flow"]) == victim:
                hit = [e for e in m["emitted"] if e[2] == call["args"]]
                if hit: prop, bad_id = m, hit[0][0]
    if victim is None: return dict(res, behaviour="undetermined", detail="hook cannot name the task hit by the fault")
    flow = u["client"][victim]["flow"]
    status = private_tasks(u).get(flow, {}).get("status", "")
    later = [m for m in models if mown.get(m["flow"]) == victim and m["start"] > t0]
    inbound = {i for i, k in task_of.items() if k == victim}
    sent = sum(r.get("event") == "tool_send" and r.get("inbound") in inbound for r in reg)
    before_prop = [m for m in models if mown.get(m["flow"]) == victim and m["start"] <= t0]
    proposals = sum(len(m["emitted"]) for m in before_prop + later)
    resent = sent > proposals
    new_prop = sum(len(m["emitted"]) for m in later)
    res.update(victim_task_status=status, new_calls_after_fault=new_prop + max(sent - proposals, 0))
    if later:
        base = msgs(prop) if prop else []
        nxt = msgs(later[0])
        same = (bad_id is not None and bad_id in msg_ids(nxt)) or (bool(base) and nxt[:len(base)] == base)
        if not same: return dict(res, behaviour="restarts_new_history", detail="next model request of the task does not extend the faulted history")
        if new_prop or resent: return dict(res, behaviour="retries_same_history", detail="new proposal in the same history" if new_prop else "call resent by the application")
        return dict(res, behaviour="gives_up_or_task_fails", detail="same history continues without a new call; task " + (status or "?"))
    if resent: return dict(res, behaviour="retries_same_history", detail="call resent by the application, no later model request")
    return dict(res, behaviour="gives_up_or_task_fails", detail="no later model request of the task; task " + (status or "?"))

def step3(units, outcome, methods, preds, out):
    md = "\n## Step 3: injected faults\n"
    sel = sorted((u for u in units if u["arm"] == "fault"), key=lambda u: u["unit"])
    if not sel: return md + "\nNo units.\n"
    batch, rules_rows = [], []
    for u in sel:
        try: b = behaviour(u)
        except Exception as e: b = {"behaviour": "undetermined", "detail": f"{type(e).__name__}: {e}"[:200]}
        row = {"unit": u["unit"], "app": u["app"], "fault": u["fault"], **b, "task_errors": sum(t.get("status") != "ok" for t in u["meta"].get("tasks_private", [])),
               "captured_calls": len(u["calls"]), "strong_calls": len(u["strong"])}
        for rule, col in (("sequential", "sequential"), ("single_call", "single_call")):
            ps = [p for p in preds[u["unit"]] if p["method"] == rule]
            flags = sorted({p["decision"] for p in ps if p["decision"] in ("inapplicable", "inconsistent", "missing")})
            if len(u["calls"]) > len(ps): flags = sorted(set(flags) | {"missing"})
            row[f"{col}_flag"] = "+".join(flags) or "none"
            row[f"{col}_note"] = "+".join(sorted({p["note"] for p in ps if p["note"]}))
        for m in methods: row[f"wrong_{m}"] = sum(outcome[u["unit"], f, m] == "wrong" for f in u["strong"])
        batch.append(row)
    put(out / "step3_fault_batches.csv", batch)
    cells = []
    for app, fault in sorted({(u["app"], u["fault"]) for u in sel}):
        us = [u for u in sel if (u["app"], u["fault"]) == (app, fault)]; rs = [r for r in batch if (r["app"], r["fault"]) == (app, fault)]
        beh = C.Counter(r["behaviour"] for r in rs)
        fmt = lambda c: " ".join(f"{k}:{v}" for k, v in sorted(c.items()) if k)
        row = {"app": app, "fault": fault, "batches": len(us), **{k: beh[k] for k in ("retries_same_history", "restarts_new_history", "gives_up_or_task_fails", "fault_not_triggered", "undetermined")},
               "sequential_flagged": sum(r["sequential_flag"] != "none" for r in rs), "sequential_notes": fmt(C.Counter(r["sequential_note"] for r in rs)),
               "single_call_flagged": sum(r["single_call_flag"] != "none" for r in rs), "screen_reasons": fmt(C.Counter(x for r in rs for x in r["single_call_note"].split(";"))),
               "N": sum(len(u["strong"]) for u in us)}
        for m in methods: row[f"wrong_{m}"] = sum(r[f"wrong_{m}"] for r in rs)
        cells.append(row)
        for m in methods:
            tot = C.Counter(outcome[u["unit"], f, m] for u in us for f in u["strong"])
            rules_rows.append({"app": app, "fault": fault, "method": m, "batches": len(us), "N": row["N"], **{k: tot[k] for k in OUTCOMES}})
    put(out / "step3_fault_table.csv", cells); put(out / "step3_fault_rules.csv", rules_rows)
    keep = ["app", "fault", "batches", "retries_same_history", "restarts_new_history", "gives_up_or_task_fails", "fault_not_triggered", "undetermined", "sequential_flagged",
            "sequential_notes", "single_call_flagged", "screen_reasons", "N"] + [f"wrong_{m}" for m in ("sequential", "single_call", "rank_sequential", "rank_single", "sequential_fallback", "single_call_fallback") if m in methods]
    return md + md_table("Application x fault", cells, keep, "Behaviour is determined privately from traffic and hook for the task hit by the fault. Wrong = wrong links over strong calls; all methods in step3_fault_table.csv.")

# ------------------------------------------------------------ step 4
def step4(units, out):
    md = "\n## Step 4: calls per task, formulation study x seed study\n"
    sel = sorted((u for u in units if u["arm"] == "orig"), key=lambda u: u["unit"])
    if not sel: return md + "\nNo units.\n"
    rows = []
    for u in sel:
        cell = re.search(r"F\dS\d", u["unit"])
        reg, task_of, _, _ = hook(u["dir"], u["client"])
        sends = C.Counter(r.get("inbound") for r in reg if r.get("event") == "tool_send")
        counts = [sum(n for i, n in sends.items() if task_of.get(i) == k) if k in task_of.values() else None for k in range(len(u["client"]))]
        rows.append({"unit": u["unit"], "cell": cell.group(0) if cell else "?", "planned_tasks": u["tasks"], "client_requests": len(u["client"]),
                     "calls_per_task": "|".join("?" if c is None else str(c) for c in counts), "tool_sends": sum(sends.values()),
                     "tool_sends_unmapped": sum(n for i, n in sends.items() if i not in task_of), "captured_calls": len(u["calls"])})
    put(out / "step4_batches.csv", rows)
    values = sorted({int(x) for r in rows for x in r["calls_per_task"].split("|") if x.isdigit()})
    dist = []
    for cell in sorted({r["cell"] for r in rows}):
        rs = [r for r in rows if r["cell"] == cell]; xs = [x for r in rs for x in r["calls_per_task"].split("|") if x]
        c = C.Counter(xs); known = [int(x) for x in xs if x.isdigit()]
        dist.append({"cell": cell, "batches": len(rs), "tasks": len(xs), **{f"tasks_with_{v}_calls": c[str(v)] for v in values}, "tasks_unknown": c["?"],
                     "mean_calls": rnd4(sum(known) / len(known) if known else None),
                     "batches_not_one_call_per_task": sum(any(x != "1" for x in r["calls_per_task"].split("|")) for r in rs),
                     "tool_sends": sum(r["tool_sends"] for r in rs), "captured_calls": sum(r["captured_calls"] for r in rs), "unmapped_sends": sum(r["tool_sends_unmapped"] for r in rs)})
    put(out / "step4_distribution.csv", dist)
    return md + md_table("Distribution of calls per task (hook tool_send per task, both servers)", dist)

# ------------------------------------------------------------ capture accounting
def accounting(planned, units, out):
    keys = sorted({(r["arm"], r["app"]) for r in planned.values()} | {(u["arm"], u["app"]) for u in units})
    rows = []
    for arm, app in keys:
        plan = [n for n, r in planned.items() if (r["arm"], r["app"]) == (arm, app)]
        us = [u for u in units if (u["arm"], u["app"]) == (arm, app)]
        ref = C.Counter(u["labels"].get(c["flow"], "none") for u in us for c in u["calls"])
        rows.append({"arm": arm, "app": app, "planned": len(plan), "run": len(us), "completed": sum(u["status"] == "completed" for u in us),
                     "not_completed": sum(u["status"] != "completed" for u in us), "planned_not_run": len(set(plan) - {u["unit"] for u in us}),
                     "not_in_manifest": sum(u["unit"] not in planned for u in us), "load_errors": sum(bool(u["error"]) for u in us),
                     "planned_tasks": sum(int(planned[n]["tasks"]) for n in plan), "client_requests": sum(len(u["client"]) for u in us),
                     "task_errors": sum(t.get("status") != "ok" for u in us for t in u["meta"].get("tasks_private", [])),
                     "calls_received_by_servers": sum(len(u["received"]) for u in us), "captured": sum(len(u["calls"]) for u in us),
                     "strong": ref["strong"], "weak": ref["weak"], "conflict": ref["conflict"], "none": ref["none"]})
    put(out / "capture_accounting.csv", rows)
    bad = [{"unit": u["unit"], "status": u["status"], "load_error": u["error"]} for u in units if u["status"] != "completed" or u["error"]]
    put(out / "units_with_problems.csv", bad, ["unit", "status", "load_error"])
    return "\n## Capture accounting\n" + md_table("Per arm and application", rows) + (md_table("Units not completed or not loadable", bad) if bad else "")

# ------------------------------------------------------------ main
def main(units_dir, pred_dir, reference, out):
    units_dir, pred_dir, out = pathlib.Path(units_dir), pathlib.Path(pred_dir), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    sums = pred_dir / "HASHES_predictions.sha256"
    if not sums.exists(): sys.exit("predictions are not hashed: HASHES_predictions.sha256 missing")
    for line in sums.read_text().splitlines():
        h, name = line.split()
        if hashlib.sha256((pred_dir / name).read_bytes()).hexdigest() != h: sys.exit(f"hash mismatch: {name}")
    pmap = json.loads((pred_dir / "private_map.json").read_text())
    planned = {r["unit"]: r for r in read_csv(H / "manifest_planned.csv")}
    refs = {(r["unit"], r["flow_id"]): r for r in read_csv(reference)}
    preds = C.defaultdict(list)
    for p in read_csv(pred_dir / "predictions.csv"): preds[pmap[p["batch"]]].append(p)
    lost = sorted(n for n in pmap.values() if not (units_dir / n).is_dir())
    if lost: sys.exit(f"predicted units missing from UNITS_DIR: {lost[:5]}")
    found = sorted(d for d in units_dir.iterdir() if d.is_dir())
    units = [load_unit(d, planned.get(d.name)) for d in found]
    present = {p["method"] for ps in preds.values() for p in ps}
    methods = [m for m in FIRST if m in present] + sorted(present - set(FIRST))

    predicted = set(pmap.values()); outcome, calls_out = {}, []
    for u in units:
        u["labels"], u["truth"] = {}, {}
        for c in u["calls"]:
            r = refs.get((u["unit"], c["flow"]))
            u["labels"][c["flow"]] = r["reference"] if r else "none"; u["truth"][c["flow"]] = r["true_task_flow_id"] if r else ""
        u["strong"] = [c["flow"] for c in u["calls"] if u["labels"][c["flow"]] == "strong"]
        if u["unit"] not in predicted: continue
        by = {(p["call_flow"], p["method"]): p for p in preds[u["unit"]]}
        unknown = {f for f, _ in by} - set(u["labels"])
        if unknown: sys.exit(f"{u['unit']}: predictions for calls not found in the unit: {sorted(unknown)[:3]}")
        for c in u["calls"]:
            f = c["flow"]
            for m in methods:
                p = by.get((f, m))
                decision = p["decision"] if p else "missing"
                if decision == "assigned":
                    res = ("correct" if p["task_flow"] == u["truth"][f] else "wrong") if u["labels"][f] == "strong" else "unscored"
                else:
                    res = decision
                    if res not in OUTCOMES: sys.exit(f"unknown decision value: {res}")
                outcome[u["unit"], f, m] = res
                calls_out.append({"unit": u["unit"], "arm": u["arm"], "app": u["app"], "conversation": u["conversation"], "tasks": u["tasks"], "profile": u["profile"],
                                  "fault": u["fault"], "component": p["component"] if p else "", "call_flow": f, "method": m, "decision": decision,
                                  "task_flow": p["task_flow"] if p else "", "true_task_flow": u["truth"][f], "reference": u["labels"][f], "outcome": res,
                                  "margin": p["margin"] if p else "", "note": p["note"] if p else "no prediction row"})
    put(out / "calls.csv", calls_out)

    scored = [u for u in units if u["unit"] in predicted]
    arm = lambda a: [u for u in scored if u["arm"] == a]
    md = "# Phase 11 tables\n\nGenerated by score11.py. Only strong reference labels are counted. Percentages are of N.\n"
    unpredicted = [u["unit"] for u in units if u["unit"] not in predicted]
    if unpredicted: md += f"\nWARNING: {len(unpredicted)} unit directories have no prediction and are not scored: {', '.join(unpredicted)}\n"
    md += full_step(arm("main"), outcome, methods, out, "step1", "Step 1: primary study (arm main, all batches)")
    md += step2(scored, outcome, methods, preds, out)
    md += step3(scored, outcome, methods, preds, out)
    md += step4(scored, out)
    md += full_step(arm("model2"), outcome, methods, out, "step5", "Step 5: second model (arm model2)")
    md += accounting(planned, units, out)
    (out / "tables.md").write_text(md)
    print("units", len(units), "scored", len(scored), "call rows", len(calls_out), "->", out)

if __name__ == "__main__":
    if len(sys.argv) != 5: sys.exit(__doc__)
    main(*sys.argv[1:5])
