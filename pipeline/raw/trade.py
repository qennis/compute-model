"""Register the raw trade-data responses in the raw layer and move them to raw/trade/.

The trade pull (trade_data/scripts, 2026-10-08) cached every API response under trade_data/raw/<source>/ via
common.cached_get, which writes `requests`' decoded response text (r.text) - not the byte stream - or the sentinel
"__NODATA__" for a 204/404. GACC files were downloaded by hand from the customs portal. This step:
1. hashes every file and writes raw/manifests/trade.csv (committed; the payload is gitignored, about 1 GB);
2. moves trade_data/raw to raw/trade (one rename) and re-verifies every hash at the new place;
3. trade_data/scripts/common.py points RAW at raw/trade, so reruns read the same cache.

Usage: python -m pipeline.raw.trade
"""
from __future__ import annotations

import csv
import hashlib
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "trade_data" / "raw"
NEW = ROOT / "raw" / "trade"
MANIFEST = ROOT / "raw" / "manifests" / "trade.csv"
API = {"comtrade_tl": "UN Comtrade tariff-line API", "comtrade_final": "UN Comtrade final-data API", "census": "US Census international trade API",
       "comext": "Eurostat Comext API", "estat": "Japan e-Stat API", "hts": "USITC HTS REST API", "ecb": "ECB data portal API",
       "gacc": "China customs (GACC) statistics portal, downloaded by hand"}


def sha256(p: Path) -> str:
    """SHA-256 of a file, read in 4 MB chunks."""
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    """Write the manifest of the trade pull's cached API responses (raw/trade)."""
    base = OLD if OLD.exists() else NEW
    rows: list[dict[str, Any]] = []
    for f in sorted(p for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store"):
        rel = f.relative_to(base)
        src = rel.parts[0]
        body_head = f.read_bytes()[:16]
        rows.append(dict(path=f"raw/trade/{rel}", legacy_path=f"trade_data/raw/{rel}", source=src, origin=API.get(src, src),
                         kind="hand-downloaded file" if src == "gacc" else ("no-data sentinel (HTTP 204/404)" if body_head == b"__NODATA__" else "API response text (requests r.text)"),
                         query=f.stem, bytes=f.stat().st_size, sha256=sha256(f),
                         retrieved_at=datetime.fromtimestamp(f.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                         retrieved_at_basis="file modification time (written when the response arrived)"))
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} files, {sum(r['bytes'] for r in rows) / 1e6:.0f} MB hashed -> {MANIFEST.relative_to(ROOT)}")
    if base == OLD:
        NEW.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(OLD), str(NEW))
        print(f"moved {OLD.relative_to(ROOT)} -> {NEW.relative_to(ROOT)}")
    bad = [r["path"] for r in rows if sha256(ROOT / r["path"]) != r["sha256"]]
    assert not bad, f"hash mismatch after the move: {bad[:5]}"
    print("all hashes verified at", NEW.relative_to(ROOT))


if __name__ == "__main__":
    main()
