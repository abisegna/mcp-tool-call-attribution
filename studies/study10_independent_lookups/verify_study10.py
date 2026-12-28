#!/usr/bin/env python3
"""Independent verification of Study 10 (Phase 19) from the public, anonymised material only. Standard library only; no API, no Docker, no network.
1. Re-scores every corroborated call from the sealed prediction table (data/pred/predictions.csv), the Study 2 threshold and the reference owner
   of the call (data/calls.csv, column true_task_flow), with the rule of the frozen scorer, and compares with the delivered per-call outcomes.
2. Recomputes counts per policy and application, the gain of strict over sequential, and the 95% percentile interval with the original bootstrap:
   10,000 paired resamples of whole batches within application x concurrency, seed 31091, Python's random.Random, same draw order as code/score.py.
3. Recomputes request classes, grouped replies and the ranking outcomes on strict-ambiguous calls, and checks the values reported in the manuscript.
Writes out/verification.csv, out/primary_recomputed.csv, out/call_scores_recomputed.csv. Exit code 1 if any check fails."""
import collections as C, csv, json, pathlib, random, sys
H = pathlib.Path(__file__).resolve().parent; D = H / "data"; OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H / "out"; OUT.mkdir(parents=True, exist_ok=True)
rd = lambda p: list(csv.DictReader(open(p))); SEED, NB = 31091, 10000; TAU = float(json.load(open(D / "threshold_study2.json"))["threshold"])
man = {r["unit"]: r for r in rd(D / "manifest19.csv")}; calls = rd(D / "calls.csv"); S = [c for c in calls if c["reference"] == "strong"]
P = C.defaultdict(dict)
for r in rd(D / "pred" / "predictions.csv"): P[r["batch"], r["call_flow"]][r["method"]] = r
POL = {"sequential": ("sequential_hist", None), "strict": ("mpc_all", None), "rank_strict_forced": ("rank_mpc_all", None), "rank_strict_threshold": ("rank_mpc_all", TAU)}
def cat(c, meth, thr):
    r = P.get((c["unit"], c["call_flow"]), {}).get(meth)
    if r is None: return "failure"
    if r["decision"] != "assigned": return r["decision"]
    if thr is not None and not float(r["margin"]) >= thr: return "threshold_abstention"
    return "correct" if r["task_flow"] == c["true_task_flow"] else "wrong"
checks = []; rec = []
def check(name, got, want): checks.append(dict(check=name, recomputed=got, expected=want, status="PASS" if str(got) == str(want) else "FAIL"))
mism = 0
for c in S:
    row = dict(unit=c["unit"], application={"V07": "Chat UI", "V08": "Flowise"}[c["app"]], concurrent_requests=c["tasks"], call=c["call_flow"], tool=c["tool"])
    for k, (m, thr) in POL.items():
        row[k] = cat(c, m, thr); mism += row[k] != c[k]
    rec.append(row)
check("per-call outcomes re-scored from sealed predictions equal the delivered ones (mismatches over 241 calls x 4 policies)", mism, 0)
# bootstrap: same construction as the frozen scorer
strat = {u: (m["app"], m["tasks"], m["steps"]) for u, m in man.items()}; cells = C.defaultdict(list)
for u in sorted(man): cells[strat[u]].append(u)
units = sorted(man); uix = {u: i for i, u in enumerate(units)}; rnd = random.Random(SEED); W = []
for _ in range(NB):
    w = [0] * len(units)
    for c in cells.values():
        for _x in c: w[uix[rnd.choice(c)]] += 1
    W.append(w)
def ci(rows):
    num = [0.0] * len(units); den = [0.0] * len(units)
    for r in rows: den[uix[r["unit"]]] += 1; num[uix[r["unit"]]] += (r["strict"] == "correct") - (r["sequential"] == "correct")
    v = sorted(100 * sum(a * b for a, b in zip(w, num)) / d for w in W for d in [sum(a * b for a, b in zip(w, den))] if d > 0)
    return round(v[int(.025 * len(v))], 1), round(v[int(.975 * len(v)) - 1], 1), NB - len(v)
prim = []; exp = {"Chat UI": ("43.0", "30.9", "55.0"), "Flowise": ("73.3", "60.0", "86.7"), "both applications (descriptive)": ("58.1", "49.0", "66.9")}
for label, sel in (("Chat UI", lambda r: r["application"] == "Chat UI"), ("Flowise", lambda r: r["application"] == "Flowise"), ("both applications (descriptive)", lambda r: True)):
    X = [r for r in rec if sel(r)]; n = len(X); cs = sum(r["strict"] == "correct" for r in X); cq = sum(r["sequential"] == "correct" for r in X); lo, hi, und = ci(X); d = round(100 * (cs - cq) / n, 1)
    row = dict(application=label, N=n, correct_strict=cs, wrong_strict=sum(r["strict"] == "wrong" for r in X), correct_sequential=cq, wrong_sequential=sum(r["sequential"] == "wrong" for r in X), delta_points=d, ci95_low=lo, ci95_high=hi, undefined_resamples=und,
               resamples=NB, seed=SEED, resampling_unit="whole batch, within application x concurrency", strict_ambiguous=sum(r["strict"] == "ambiguous" for r in X), strict_missing_evidence=sum(r["strict"] == "missing" for r in X),
               forced_correct_on_strict_ambiguous=sum(r["strict"] == "ambiguous" and r["rank_strict_forced"] == "correct" for r in X), forced_wrong_on_strict_ambiguous=sum(r["strict"] == "ambiguous" and r["rank_strict_forced"] == "wrong" for r in X),
               threshold_decisions_on_strict_ambiguous=sum(r["strict"] == "ambiguous" and r["rank_strict_threshold"] in ("correct", "wrong") for r in X), batches=len({r["unit"] for r in X}), batches_with_a_strict_decision=len({r["unit"] for r in X if r["strict"] in ("correct", "wrong")}))
    prim.append(row); e = exp[label]
    check(f"{label}: gain of strict, points", f"{d:.1f}", e[0]); check(f"{label}: 95% interval low", f"{lo:.1f}", e[1]); check(f"{label}: 95% interval high", f"{hi:.1f}", e[2])
pd = {(r["scope"]): r for r in rd(D / "paired.csv") if r["a"] == "strict" and r["b"] == "sequential" and r["quantity"].startswith("correct")}
for label, sc in (("Chat UI", "app=V07"), ("Flowise", "app=V08"), ("both applications (descriptive)", "all")):
    r = next(x for x in prim if x["application"] == label); check(f"{label}: interval equals the frozen scorer's output (paired.csv)", f'{r["ci95_low"]:.1f}-{r["ci95_high"]:.1f}', f'{float(pd[sc]["lo"]):.1f}-{float(pd[sc]["hi"]):.1f}')
allr = prim[2]; req = rd(D / "requests.csv"); turns = rd(D / "turns.csv")
check("requests executed exactly (two operations, two valid results)", f'{sum(r["completion_class"] == "exact_two" for r in req)}/{len(req)}', "118/120")
check("model replies with proposals that carry two proposals", f'{sum(int(t["proposals"]) == 2 for t in turns)}/{len(turns)}', "120/120")
check("groups returned completely", f'{sum(t["return_type"] == "complete" for t in turns)}/{len(turns)}', "120/120")
check("strict abstentions classified ambiguous", allr["strict_ambiguous"], 92); check("strict calls with missing evidence (also not decided)", allr["strict_missing_evidence"], 9)
check("forced ranking on the 92 ambiguous calls: correct", allr["forced_correct_on_strict_ambiguous"], 48); check("forced ranking on the 92 ambiguous calls: wrong", allr["forced_wrong_on_strict_ambiguous"], 44)
check("threshold ranking: decisions on the 92 ambiguous calls", allr["threshold_decisions_on_strict_ambiguous"], 0); check("wrong links of strict", allr["wrong_strict"], 0); check("wrong links of sequential", allr["wrong_sequential"], 0)
check("corroborated calls (N) / all calls", f"{len(S)}/{len(calls)}", "241/242"); check("batches / requests", f"{len(man)}/{sum(int(m['tasks']) for m in man.values())}", "40/120")
check("strict correct, Chat UI / Flowise", f'{prim[0]["correct_strict"]}/{prim[1]["correct_strict"]}', "52/88")
m = {(r["scope"], r["method"]): r for r in rd(D / "methods.csv")}
for label, sc in (("Chat UI", "app=V07"), ("Flowise", "app=V08")):
    r = next(x for x in prim if x["application"] == label); t = m[sc, "strict"]; check(f"{label}: counts equal the frozen scorer's methods.csv (N, correct, wrong, ambiguous, missing)", f'{r["N"]},{r["correct_strict"]},{r["wrong_strict"]},{r["strict_ambiguous"]},{r["strict_missing_evidence"]}', f'{t["N"]},{t["correct"]},{t["wrong"]},{t["ambiguous"]},{t["missing"]}')
    B = r["batches_with_a_strict_decision"]; check(f"{label}: one-sided 95% bound on batches with a wrong strict link (%)", round(100 * (1 - 0.05 ** (1 / B)), 1), {"Chat UI": 18.1, "Flowise": 17.1}[label])
for name, rows in (("verification.csv", checks), ("primary_recomputed.csv", prim), ("call_scores_recomputed.csv", rec)):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
bad = [c for c in checks if c["status"] != "PASS"]
for c in checks: print(f'{c["status"]}  {c["check"]}: {c["recomputed"]} (expected {c["expected"]})')
print(f"{len(checks) - len(bad)} of {len(checks)} checks passed"); sys.exit(1 if bad else 0)
