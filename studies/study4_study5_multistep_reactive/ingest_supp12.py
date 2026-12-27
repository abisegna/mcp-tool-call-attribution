"""ingest_supp12.py APP ARM FILE SHA256 : add the evaluator-side files of a worker's batches (deviation D8)."""
import hashlib, pathlib, shutil, sys, tarfile, tempfile
H = pathlib.Path(__file__).resolve().parent; app, arm, f, want = sys.argv[1:5]; f = pathlib.Path(f)
assert hashlib.sha256(f.read_bytes()).hexdigest() == want, "sha mismatch"
inc = H / "incoming" / f"P12-{app}-{arm}"; shutil.copy(f, inc / f.name); n = 0
with tarfile.open(f) as t, tempfile.TemporaryDirectory(dir=inc) as tmp:
    for m in t.getmembers(): assert m.isfile() and m.name.startswith("study/units/") and ".." not in m.name, m.name
    t.extractall(tmp, filter="data")
    for p in sorted(pathlib.Path(tmp, "study/units").glob("*/*")):
        dst = H / "study" / arm / "units" / p.parent.name; assert dst.is_dir() and app in p.parent.name and not (dst / p.name).exists(), p
        shutil.move(str(p), str(dst / p.name)); n += 1
print(app, arm, "files added", n)
