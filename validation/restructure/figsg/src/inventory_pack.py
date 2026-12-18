"""Refresh the 'pack' rows of cts_pack/inventory.csv (sha256, bytes) from the files now in the pack; 'repo' rows are left as they are.
Notes are kept for paths that were listed before; withdrawn files are noted as such. Run after every pack change.
usage: inventory_pack.py"""

import csv
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cfg import pack_dir  # noqa: E402  (MATCH_CTS_PACK_DIR; the folder must already hold an inventory.csv)

if any(a in ("-h", "--help") for a in sys.argv[1:]):
    print(__doc__)
    sys.exit(0)
PK = pack_dir()
INV = PK / "inventory.csv"
rows = list(csv.DictReader(open(INV, newline="")))
cols = list(rows[0].keys())
repo = [r for r in rows if r["where"] != "pack"]
note = {r["path"]: r["note"] for r in rows if r["where"] == "pack"}
pack = []
for p in sorted(PK.rglob("*")):
    if not p.is_file() or p.name == "inventory.csv" or p.name.startswith("."):
        continue
    rel = p.relative_to(PK).as_posix()
    n = note.get(rel, "")
    if "/_withdrawn_2026-12-09/" in f"/{rel}" and not n:
        n = "withdrawn 9 Dec (superseded by the build 1857fdc1 pack)"
    pack.append(dict(where="pack", path=rel, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=str(p.stat().st_size), note=n))
with open(INV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(repo + pack)
print(f"repo rows {len(repo)} (unchanged); pack rows {len(pack)} (was {len(rows) - len(repo)})")
