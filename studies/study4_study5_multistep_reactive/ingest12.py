"""ingest12.py TAG SLUG_DIR EXPECTED_SHA256 : verify a worker archive, extract it into incoming/TAG, link its units under study/<B|C>/units."""
import hashlib, pathlib, shutil, sys, tarfile
H = pathlib.Path(__file__).resolve().parent; tag, src, want = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
parts = sorted(src.glob(f"{tag}.part*.bin")); data = b"".join(p.read_bytes() for p in parts)
assert hashlib.sha256(data).hexdigest() == want, "sha mismatch"
inc = H / "incoming" / tag; inc.mkdir(parents=True, exist_ok=False); (inc / f"{tag}.tar.xz").write_bytes(data)
(inc / "SHA256.txt").write_text(f"{want}  {tag}.tar.xz\n")
for extra in src.glob("*.tar.xz.bin"): shutil.copy(extra, inc / extra.name)
with tarfile.open(inc / f"{tag}.tar.xz") as t:
    for m in t.getmembers(): assert not m.name.startswith(("/", "..")) and ".." not in pathlib.PurePath(m.name).parts and (m.isfile() or m.isdir()), m.name
    t.extractall(inc / "x", filter="data")
arm = tag.split("-")[-1]; dst = H / "study" / arm / "units"; dst.mkdir(parents=True, exist_ok=True); n = 0
for u in sorted((inc / "x/study/units").iterdir()):
    assert not (dst / u.name).exists(), u.name; shutil.move(str(u), str(dst / u.name)); n += 1
print(tag, "units", n, "total", len(list(dst.iterdir())), [p.name for p in (inc / "x").rglob("host_*")])
