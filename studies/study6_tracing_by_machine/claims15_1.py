"""claim_map.csv and an independent recount for Phase 15.1 (reads results/calls.csv and the derived tables)."""
import collections as C, csv, json, pathlib
H = pathlib.Path(__file__).resolve().parent; R = H / "results"; rd = lambda p: list(csv.DictReader(open(p)))
S = [r for r in rd(R / "calls.csv") if r["reference"] == "strong"]; M = {(r["scope"], r["method"], r["pooling"][-11:]): r for r in rd(R / "methods_by_pooling.csv")}
TR = ("tw_role_res", "tw_role_res+threshold", "ct_role_res", "ct_role_res+threshold"); NAME = {"tw_role_res": "TraceWeaver adaptation, native", "tw_role_res+threshold": "TraceWeaver adaptation, Study 1 threshold", "ct_role_res": "CrossTrace adaptation, native", "ct_role_res+threshold": "CrossTrace adaptation, Study 1 threshold"}
ok = len(S) == 469; cl = []
def claim(text, value, formula, file, flt): cl.append({"claim": text, "value": value, "formula": formula, "file": file, "row_or_filter": flt})
for k in TR:
    for ver, tag, lab in (("old", " (Phase 15)", "pooled by application"), ("new", "Phase 15.1)", "pooled by application and machine")):
        n = C.Counter(r[f"{k}|{ver}"] for r in S); t = M["all", k, tag]; ok &= int(t["correct"]) == n["correct"] and int(t["wrong"]) == n["wrong"]
        claim(f"{NAME[k]}, {lab}: correct / wrong / not decided", f'{t["correct"]} / {t["wrong"]} / {t["no_decision_total"]}', "counts over 469 scored calls", "results/methods_by_pooling.csv", f"scope=all, method={k}, pooling={t['pooling']}")
        claim(f"{NAME[k]}, {lab}: coverage %, risk % (denominator)", f'{t["coverage_pct"]}, {t["risk_pct"]} ({t["risk_denominator"]})', "(C+W)/469; W/(C+W)", "results/methods_by_pooling.csv", f"scope=all, method={k}, pooling={t['pooling']}")
for r in rd(R / "intervals.csv"):
    if r["scope"] == "all": claim(f"{NAME[r['method']]}: {r['quantity']}", f'{r["estimate"]} [{r["lo"]}, {r["hi"]}]', "difference of rates on 469 calls; batch bootstrap seed 14091, adapters not refitted", "results/intervals.csv", f"scope=all, method={r['method']}")
for r in rd(R / "old_cross_machine_links_fate.csv"): claim(f"{NAME[r['method']]}: old cross-machine links -> now correct / still wrong / no decision", f'{r["old_cross_machine_links_scored"]} -> {r["now_correct"]} / {r["now_wrong_other_request"]} / {r["now_no_decision"]}', "calls scored with a cross-machine link in Phase 15, by Phase 15.1 outcome", "results/old_cross_machine_links_fate.csv", f"method={r['method']}")
for r in rd(R / "transition_matrix.csv"):
    if r["subset"] == "all_469": claim(f"{NAME[r['method']]}: new errors / errors removed / correct lost / correct gained", f'{r["new_errors"]} / {r["errors_removed"]} / {r["correct_lost"]} / {r["correct_gained"]}', "old -> new transitions on 469 calls", "results/transition_matrix.csv", f"method={r['method']}, subset=all_469")
for r in rd(R / "ambiguous_59_and_strict.csv"):
    if r["pooling"] in ("old", "new"): claim(f"{NAME[r['method']]} ({'Phase 15' if r['pooling'] == 'old' else 'Phase 15.1'}) on the 59 calls ambiguous for strict: correct / wrong / none; contradictions of strict's 374 links", f'{r["correct"]} / {r["wrong"]} / {r["no_decision"]}; {r["strict_correct_wrong"]}', "counts among strict = ambiguous; strict = correct and method wrong", "results/ambiguous_59_and_strict.csv", f"method={r['method']}, pooling={r['pooling']}")
for r in rd(R / "requests_by_pooling.csv"):
    if r["scope"] == "all": claim(f"{NAME.get(r['method'], 'strict consensus')} [{r['pooling']}]: requests with a correct link and no observed wrong link", r["correct_link_and_no_observed_wrong"], "count over 180 requests", "results/requests_by_pooling.csv", f"scope=all, method={r['method']}, pooling={r['pooling']}")
ctl = json.loads((R / "controls.json").read_text()); ok &= ctl["phase15_controls_reproduced"] and not any(ctl["new_cross_machine_links"].values())
claim("native cross-batch links in Phase 15 / distinct calls", f'{ctl["native_cross_batch_links"]} / {ctl["distinct_calls_in_native_cross_batch_links"]}', "TraceWeaver + CrossTrace native links to a request of another batch, scored calls", "results/controls.json", "native_cross_batch_links")
claim("structural ceiling: at most one call per request", "180 of 469 (38.4%)", "requests / scored calls", "phase15/results/structural_limits.csv", "unchanged")
with open(H / "claim_map.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cl[0])); w.writeheader(); w.writerows(cl)
(R / "check_counts.json").write_text(json.dumps({"consistent": bool(ok)}, indent=1)); print("consistent", ok, "claims", len(cl))
