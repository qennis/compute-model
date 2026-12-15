"""Verify the raw layer is intact: every file listed in a raw manifest exists and has its recorded SHA-256.

Manifests: raw/bills/MANIFEST.csv, raw/manifests/trade.csv, raw/manifests/legacy.csv, raw/manifests/sources.csv (payloads and
Wayback copies), raw/manifests/captures.csv (later captures of a source, FIX-039: payload and WARC, each in
raw/sources/<source_id>/captures/<capture_id>/). Payloads that are gitignored (raw/trade, raw/sources) are checked only where present, and reported as
missing otherwise (a fresh clone has the manifests but not the payloads). Writes build/raw_verified.ok on success.

Usage: python -m pipeline.raw.verify [--require-payloads]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFESTS = [("raw/bills/MANIFEST.csv", "file", "sha256"), ("raw/manifests/trade.csv", "path", "sha256"),
             ("raw/manifests/legacy.csv", "path", "sha256"), ("raw/manifests/sources.csv", "archive_path", "sha256"),
             ("raw/manifests/sources.csv", "wayback_path", "wayback_sha256"),
             ("raw/manifests/captures.csv", "archive_path", "sha256"), ("raw/manifests/captures.csv", "warc_path", "warc_sha256")]


def sha256(p: Path) -> str:
    """SHA-256 of a file, read in 4 MB chunks."""
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def check(root: Path, require_payloads: bool = False) -> tuple[int, int, list[str]]:
    """(files verified, payloads not present, problems) for the raw layer under root."""
    checked = missing = 0
    bad: list[str] = []
    mo = root / "raw/MANIFEST_MANIFEST_ONLY.csv"  # release 1.0.0: linked by URL and hash, not redistributed
    not_shipped = {r["path"] for r in csv.DictReader(open(mo, newline=""))} if mo.exists() else set()
    for manifest, path_col, sha_col in MANIFESTS:
        m = root / manifest
        if not m.exists():
            print(f"(no {manifest} yet)")
            continue
        with open(m, newline="") as fh:
            for r in csv.DictReader(fh):
                rel, want = r.get(path_col, ""), r.get(sha_col, "")
                if manifest.endswith("captures.csv") and rel and not rel.startswith(f"raw/sources/{r['source_id']}/captures/{r['capture_id']}/"):
                    bad.append(f"not in its own capture folder: {rel} (source {r['source_id']}, capture {r['capture_id']})")
                    continue
                if not rel or not want:
                    continue
                p = root / rel
                if not p.exists():
                    missing += 1
                    if (require_payloads or not rel.startswith(("raw/sources/", "raw/trade/", "raw/filings/"))) and rel not in not_shipped:
                        bad.append(f"missing: {rel}")
                    continue
                checked += 1
                if sha256(p) != want:
                    bad.append(f"hash differs: {rel}")
    return checked, missing, bad


def main() -> None:
    """Verify the raw layer against its manifests and exit non-zero on any problem."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--require-payloads", action="store_true", help="fail when a gitignored payload is missing")
    args = ap.parse_args()
    checked, missing, bad = check(ROOT, args.require_payloads)
    print(f"raw layer: {checked} files verified, {missing} payloads not present here, {len(bad)} problem(s)")
    for b in bad[:50]:
        print("  " + b)
    if bad:
        sys.exit(1)
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "raw_verified.ok").write_text(f"{checked} files verified\n")


if __name__ == "__main__":
    main()
