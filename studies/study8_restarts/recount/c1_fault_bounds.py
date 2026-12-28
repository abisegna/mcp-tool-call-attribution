"""C1. Independent recount of the confirmatory live fault study from live_fault_per_unit.csv (no traffic read).
Excludes fault=none (controls); the pilot is in another file and is not read. Two denominators:
 (a) fault batches with at least one strongly referenced call (ref_strong > 0): the quantity fixed by the protocol;
 (b) fault batches in which strict consensus decided at least one scored call (correct + false_consensus > 0): conditional on a decision, post hoc.
One-sided 95% bound with zero batches in error: 1 - 0.05**(1/b), assuming independent batches with a common risk. It is a bound per batch, not per link."""
import csv, collections, pathlib, sys
H = pathlib.Path(__file__).resolve().parent
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H.parent / "results/per_unit.csv"
R = list(csv.DictReader(open(src))); I = lambda r, k: int(float(r[k] or 0))
ctrl = [r for r in R if r["fault"] == "none"]; F = [r for r in R if r["fault"] != "none"]
out = []
def line(name, rows, basis):
    b = len(rows); err = sum(I(r, "false_consensus") > 0 for r in rows)
    out.append(dict(population=name, basis=basis, batches=b, batches_with_wrong=err, scored_calls=sum(I(r, "ref_strong") for r in rows), correct=sum(I(r, "correct") for r in rows),
                    wrong=sum(I(r, "false_consensus") for r in rows), upper95_batch_pct=round(100 * (1 - 0.05 ** (1 / b)), 1) if b and not err else "NA",
                    by_app=" ".join(f"{a}:{n}" for a, n in sorted(collections.Counter(r["app"] for r in rows).items())),
                    by_fault=" ".join(f"{a}:{n}" for a, n in sorted(collections.Counter(r["fault"] for r in rows).items()))))
line("all rows in the file", R, "none"); line("controls (fault=none)", ctrl, "excluded from the bounds"); line("fault batches", F, "all started")
line("fault batches with a scored call", [r for r in F if I(r, "ref_strong") > 0], "protocol (ref_strong > 0)")
line("fault batches with a strict decision", [r for r in F if I(r, "correct") + I(r, "false_consensus") > 0], "post hoc, conditional on a decision")
line("controls with a strict decision", [r for r in ctrl if I(r, "correct") + I(r, "false_consensus") > 0], "description")
fi = sum(1 for r in R if str(r.get("fault_injected", "")).lower() in ("1", "true", "yes"))
with open(pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else H / "c1_fault_bounds.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
for o in out: print(o)
print("rows with fault_injected set:", fi, "of", len(R), "(the field alone does not separate controls)" if fi != len(F) else "")
