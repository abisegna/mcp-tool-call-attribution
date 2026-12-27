"""Rebuild the score tables of Phase 10 from the elementary call-level CSVs. Python 3 standard library only; no Docker, network, model or run.
python3 reproduce_tables.py [OUT_DIR]     exit status 0 = every rebuilt table is byte-identical to the shipped one.
This reproduces SCORES. It does not regenerate predictions or the reference: those need the private package (captured traffic)."""
import collections as C, csv, json, math, pathlib, sys, tempfile
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "core"))
import score as S
R_ = lambda p: list(csv.DictReader(open(p)))
SETS = {"results/10A": "cv", "results/10B": "tenB/tau_frozen.json", "posthoc/10B_results": "tenB/tau_frozen.json",
        "posthoc/S2_results": "tenB/tau_frozen.json", "posthoc/10B_weak_results": "tenB/tau_frozen.json"}
TABLES = ("metrics.csv", "paired_deltas.csv", "paired_matrix.csv", "where_R_abstains.csv", "risk_coverage.csv", "calls.csv")

def put(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def main(out):
    out = pathlib.Path(out); bad = 0
    for name, tau in SETS.items():
        calls = R_(H / name / "calls.csv"); work = out / name; (work / "in").mkdir(parents=True, exist_ok=True)
        ids = {r["unit"]: r["identity"] for r in calls}; S.identity = lambda units, u: ids[u]
        put(work / "in/predictions.csv", [{"batch": r["unit"], "call_flow": r["call_flow"], "method": r["method"], "decision": r["decision"], "task_flow": r["task_flow"],
                                          "margin": r["margin"], "n_candidates": r["n_candidates"]} for r in calls])
        (work / "in/private_map.json").write_text(json.dumps({u: u for u in ids}))
        ref = {(r["unit"], r["call_flow"]): r for r in calls if r["reference"] != "none"}
        put(work / "in/reference.csv", [{"unit": u, "flow_id": c, "true_task_flow_id": r["true_task_flow"], "reference": r["reference"]} for (u, c), r in ref.items()])
        S.main(work / "in", work / "in/reference.csv", "", work, tau if tau == "cv" else H / tau)
        for t in TABLES:
            same = (work / t).read_bytes() == (H / name / t).read_bytes(); bad += not same
            if not same: print("DIFFERS", name, t)
    print("tables checked:", len(SETS) * len(TABLES), "different:", bad)
    return bad

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()) and 1)
