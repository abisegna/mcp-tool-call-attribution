"""model_app.py OUT_CSV SPEC...  with SPEC = label|model|app|phase|results_dir|manifest_csv
One row per model x application x phase (screening or collection) from the scorer's tables; nothing is pooled. Percentages with a zero denominator are "n.d.".
Primary quantity: 100 x (strict correct - sequential correct) / N on all strongly referenced calls, with the scorer's paired batch bootstrap interval when present."""
import csv, sys, collections, pathlib
rd = lambda p: list(csv.DictReader(open(p))) if pathlib.Path(p).exists() else []
pct = lambda a, b: round(100 * a / b, 1) if b else "n.d."
rows = []
for spec in sys.argv[2:]:
    label, model, app, phase, rdir, man = spec.split("|"); R = pathlib.Path(rdir)
    plan = [m for m in rd(man) if m["app"] == app]; B = [b for b in rd(R / "batches.csv") if b["app"] == app]; C = [c for c in rd(R / "calls.csv") if c["app"] == app]
    T = [t for t in rd(R / "tasks.csv") if t["app"] == app]; U = [u for u in rd(R / "turns.csv") if u["app"] == app]; S = [c for c in C if c["reference"] == "strong"]; N = len(S)
    k = lambda m: collections.Counter(c[m] for c in S); ks, kq = k("strict"), k("sequential"); multi = [u for u in U if int(u["proposals"]) > 1]
    apps = {b["app"] for b in rd(R / "batches.csv")}; scope = "all" if len(apps) == 1 else f"app={app}"
    pr = next((p for p in rd(R / "paired.csv") if p["scope"] == scope and p["a"] == "strict" and p["b"] == "sequential" and p["quantity"].startswith("correct")), None)
    dec = lambda kk: kk["correct"] + kk["wrong"]
    rows.append(dict(label=label, model=model, application=app, phase=phase, batches_planned=len(plan), batches_started=len(B), batches_completed=sum(b["status"] == "completed" for b in B),
        batches_failed=sum(b["status"] != "completed" for b in B) + (len(plan) - len(B)), requests=sum(int(b["tasks"]) for b in B), requests_with_client_error=sum(int(b["task_errors"] or 0) for b in B),
        requests_expected_sequence=sum(t["expected_sequence_realised"] == "True" for t in T), requests_without_calls=sum((t["tool_sends"] or "0") == "0" for t in T),
        calls_captured=len(C), reference_strong=N, reference_weak=sum(c["reference"] == "weak" for c in C), reference_conflict=sum(c["reference"] == "conflict" for c in C), reference_none=sum(c["reference"] in ("none", "") for c in C),
        replies_with_proposals=len(U), replies_multi=len(multi), multi_complete=sum(u["return_type"] == "complete" for u in multi), multi_partial=sum(u["return_type"] == "partial" for u in multi),
        multi_none=sum(u["return_type"] == "none" for u in multi), multi_several_followups=sum(u["return_type"] == "several_followups" for u in multi),
        multi_share_pct=pct(len(multi), len(U)), complete_share_of_multi_pct=pct(sum(u["return_type"] == "complete" for u in multi), len(multi)),
        strict_correct=ks["correct"], strict_wrong=ks["wrong"], strict_ambiguous=ks["ambiguous"], strict_missing=ks["missing"], strict_inapplicable=ks["inapplicable"], strict_inconsistent=ks["inconsistent"], strict_failure=ks["failure"],
        sequential_correct=kq["correct"], sequential_wrong=kq["wrong"], sequential_ambiguous=kq["ambiguous"], sequential_missing=kq["missing"], sequential_inapplicable=kq["inapplicable"], sequential_inconsistent=kq["inconsistent"],
        strict_coverage_pct=pct(dec(ks), N), sequential_coverage_pct=pct(dec(kq), N), strict_risk_pct=pct(ks["wrong"], dec(ks)), sequential_risk_pct=pct(kq["wrong"], dec(kq)),
        strict_minus_sequential_calls=ks["correct"] - kq["correct"], strict_minus_sequential_points=pct(ks["correct"] - kq["correct"], N), interval_lo=pr["lo"] if pr else "n.d.", interval_hi=pr["hi"] if pr else "n.d.",
        bootstrap_seed=pr["seed"] if pr else "n.d.", batches_with_strict_decision=len({c["unit"] for c in S if c["strict"] in ("correct", "wrong")}), batches_with_strict_wrong=len({c["unit"] for c in S if c["strict"] == "wrong"}),
        batches_with_zero_calls=sum((b["calls"] or "0") == "0" for b in B), requests_all_calls_correct_strict=sum(t["all_calls_correct_strict"] == "True" for t in T),
        requests_all_calls_correct_sequential=sum(t["all_calls_correct_sequential"] == "True" for t in T), requests_sequence_and_all_correct_strict=sum(t["expected_sequence_realised"] == "True" and t["all_calls_correct_strict"] == "True" for t in T)))
if rows:
    with open(sys.argv[1], "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writerow({k: k for k in rows[0]}); w.writerows(rows)
for r in rows: print(r["label"], r["phase"], "N", r["reference_strong"], "multi", r["replies_multi"], "/", r["replies_with_proposals"], "complete", r["multi_complete"], "strict", r["strict_correct"], "seq", r["sequential_correct"], "wrong", r["strict_wrong"], r["sequential_wrong"], "diff", r["strict_minus_sequential_points"], r["interval_lo"], r["interval_hi"])
