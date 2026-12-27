"""ingest14.py TAG SRC_DIR SHA256 : verify a worker archive, keep it under incoming/TAG, move its units to study/units (never overwrites)."""
import hashlib, pathlib, shutil, sys, tarfile
H = pathlib.Path(__file__).resolve().parent; tag, src, want = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
data = b"".join(p.read_bytes() for p in sorted(src.glob(f"{tag}.part*.bin"))); assert hashlib.sha256(data).hexdigest() == want, "sha mismatch"
inc = H / "incoming" / tag; inc.mkdir(parents=True, exist_ok=False); (inc / f"{tag}.tar.xz").write_bytes(data); (inc / "SHA256.txt").write_text(f"{want}  {tag}.tar.xz\n")
with tarfile.open(inc / f"{tag}.tar.xz") as t:
    for m in t.getmembers(): assert not m.name.startswith(("/", "..")) and ".." not in pathlib.PurePath(m.name).parts and (m.isfile() or m.isdir()), m.name
    t.extractall(inc / "x", filter="data")
dst = H / "study" / "units"; dst.mkdir(parents=True, exist_ok=True); n = 0
for u in sorted((inc / "x/study/units").iterdir()):
    assert not (dst / u.name).exists(), u.name; shutil.move(str(u), str(dst / u.name)); n += 1
print(tag, "units", n, "total", len(list(dst.iterdir())), "smoke", [p.name for p in (inc / "x/wsmoke/units").iterdir()] if (inc / "x/wsmoke/units").exists() else [])
