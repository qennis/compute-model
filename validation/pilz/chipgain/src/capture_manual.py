"""PILZ-1234 lane 4: register the lane's curl captures (captures_2026-12-17_pilz/chipgain/MANIFEST.csv: url, file, sha256,
retrieved) as evkit manual captures, so that each claim quotes those exact bytes. The sha256 of every file is re-checked against the
manifest first. Writes validation/pilz/chipgain/CAPTURES.csv (url, file, sha256, retrieved_utc, capture_id).

Usage (worktree root): python validation/pilz/chipgain/src/capture_manual.py [--manifest PATH]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MAN = Path.home() / "match_comms/to_mini/captures_2026-12-17_pilz/chipgain/MANIFEST.csv"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=str(MAN))
    a = ap.parse_args(argv)
    from pipeline.evkit.capture import Store, manual_capture
    from pipeline.evkit.cli import load_config

    cfg = load_config(str(ROOT / "evkit.toml"))
    store = Store(Path(cfg["store"]) if Path(cfg["store"]).is_absolute() else ROOT / cfg["store"])
    man = Path(a.manifest)
    out = []
    for r in csv.DictReader(open(man)):
        f = man.parent / r["file"]
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        if sha != r["sha256"]:
            raise SystemExit(f"{f}: sha256 {sha} is not the manifest's {r['sha256']}")
        cap = manual_capture(store, f, r["url"], f"PILZ-1234 chipgain capture {r['file']} (curl {r['retrieved_utc']}; {r.get('note', '')})"[:300])
        out.append({"url": r["url"], "file": str(f), "sha256": sha, "retrieved_utc": r["retrieved_utc"], "capture_id": cap.capture_id})
    dst = ROOT / "validation/pilz/chipgain/CAPTURES.csv"
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(len(out), "captures ->", dst)


if __name__ == "__main__":
    main()
