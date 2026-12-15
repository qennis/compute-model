"""Copy the documents the project already held locally into the raw layer (raw/legacy/), with a manifest.

- sourcing/CTS_DUV_2026.pdf (Brown and Khan, CTS, 2026: the DUV report behind B14, B20 and Q3);
- every source excerpt a research agent saved (research/**/work/sources/*.txt: first line "URL accessed DATE", then text).
Copies, not moves: the research folders keep their own record. Writes raw/manifests/legacy.csv with the original path,
SHA-256, and for excerpts the URL and access date on their first line (so the quote check can use them as a fallback text).

Usage: python -m pipeline.raw.legacy
"""
from __future__ import annotations

import csv
import hashlib
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "raw" / "legacy"
MANIFEST = ROOT / "raw" / "manifests" / "legacy.csv"
FIRST = re.compile(r"^(https?://\S+)\s+accessed\s+(\S+)")


def main() -> None:
    """Copy the legacy source excerpts and documents into the raw layer and write their manifest."""
    items = [ROOT / "sourcing" / "CTS_DUV_2026.pdf"] + sorted((ROOT / "research").glob("**/work/sources/*.txt"))
    rows = []
    for src in items:
        rel = src.relative_to(ROOT)
        dest = OUT / ("documents" if src.suffix == ".pdf" else "research_excerpts") / (src.name if src.suffix == ".pdf" else Path(*rel.parts[1:]).as_posix().replace("/work/sources/", "/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(src, dest)
        data = dest.read_bytes()
        assert data == src.read_bytes(), f"copy differs: {rel}"
        url = accessed = ""
        if src.suffix == ".txt":
            m = FIRST.match(data[:600].decode("utf-8", errors="replace").splitlines()[0] if data else "")
            if m:
                url, accessed = m.group(1), m.group(2)
        rows.append(dict(path=str(dest.relative_to(ROOT)), origin_path=str(rel), kind="document" if src.suffix == ".pdf" else "research agent's source excerpt",
                         bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), url=url, accessed=accessed))
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} files -> {OUT.relative_to(ROOT)}; manifest {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
