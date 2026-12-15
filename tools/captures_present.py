"""Exit 0 when every capture A22 and A24 read is in $MATCH_DATA_DIR/captures_2026-12-09_artfig with its recorded sha256.

The public-domain captures ship in data/; the third-party ones are manifest-only (raw/MANIFEST_MANIFEST_ONLY.csv gives their URLs
and hashes): fetch them into that folder to re-render A22 and A24."""

import csv
import hashlib
import sys

from pipeline.paths import data_dir

d = data_dir() / "captures_2026-12-09_artfig"
missing = []
with open(d / "manifest.csv", newline="") as f:
    for r in csv.DictReader(f):
        p = d / r["file"]
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != r["sha256"]:
            missing.append(r["file"])
if missing:
    print(f"{len(missing)} capture(s) missing or changed: {', '.join(missing)}")
sys.exit(1 if missing else 0)
