"""Archive the bill texts as govinfo XML (or the best available official text), hashed.

The four texts the model's scenarios read (docs/history/TEXT_DIFF.csv, sourcing/B1.md): S. 4281 as introduced, SA 6691 sec. 6040 (Congressional
Record), the House substitute to H.R. 8170 (committee documents; no reported print exists) and H.R. 8170 as introduced, plus
their bill-status records. Written to raw/bills/ (committed: small files) with raw/bills/MANIFEST.csv.

Usage: python -m pipeline.raw.bills
"""
from __future__ import annotations

import csv
import hashlib
from datetime import UTC, datetime
from pathlib import Path

from .fetch_sources import _get, _warc, wayback

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "raw" / "bills"
GOV = "https://www.govinfo.gov/content/pkg"
DOCS = [
    # (file name, url, what)
    ("S4281-is.xml", f"{GOV}/BILLS-119s4281is/xml/BILLS-119s4281is.xml", "S. 4281 as introduced in the Senate (13 Apr 2026), USLM XML"),
    ("S4281-is.pdf", f"{GOV}/BILLS-119s4281is/pdf/BILLS-119s4281is.pdf", "S. 4281 as introduced, PDF"),
    ("S4281-is.htm", f"{GOV}/BILLS-119s4281is/html/BILLS-119s4281is.htm", "S. 4281 as introduced, HTML"),
    ("BILLSTATUS-119s4281.xml", "https://www.govinfo.gov/bulkdata/BILLSTATUS/119/s/BILLSTATUS-119s4281.xml", "S. 4281 bill status"),
    ("HR8170-ih.xml", f"{GOV}/BILLS-119hr8170ih/xml/BILLS-119hr8170ih.xml", "H.R. 8170 as introduced in the House (2 Apr 2026), USLM XML"),
    ("HR8170-ih.pdf", f"{GOV}/BILLS-119hr8170ih/pdf/BILLS-119hr8170ih.pdf", "H.R. 8170 as introduced, PDF"),
    ("HR8170-ih.htm", f"{GOV}/BILLS-119hr8170ih/html/BILLS-119hr8170ih.htm", "H.R. 8170 as introduced, HTML"),
    ("BILLSTATUS-119hr8170.xml", "https://www.govinfo.gov/bulkdata/BILLSTATUS/119/hr/BILLSTATUS-119hr8170.xml", "H.R. 8170 bill status"),
    ("SA6691-CREC-2026-07-14-pt1-PgS3947.htm", f"{GOV}/CREC-2026-07-14/html/CREC-2026-07-14-pt1-PgS3947.htm",
     "SA 6691 (Wicker) to S. 4784, Congressional Record 14 Jul 2026, text of amendments incl. Division E sec. 6040"),
    ("SA6691-CREC-2026-07-14-pt1-PgS3947.pdf", f"{GOV}/CREC-2026-07-14/pdf/CREC-2026-07-14-pt1-PgS3947.pdf", "the same, PDF"),
    ("BILLSTATUS-119s4784.xml", "https://www.govinfo.gov/bulkdata/BILLSTATUS/119/s/BILLSTATUS-119s4784.xml", "S. 4784 (FY2027 NDAA) bill status"),
    ("HR8170-ANS-ih-U1.pdf", "https://docs.house.gov/meetings/FA/FA00/20260422/119191/BILLS-1198170ANSih-U1.pdf",
     "House substitute: Baumgartner amendment in the nature of a substitute to H.R. 8170 (HFAC markup 22 Apr 2026)"),
    ("HR8170-ANS-Amdt-1.pdf", "https://docs.house.gov/meetings/FA/FA00/20260422/119191/BILLS-119-8170-B001322-Amdt-1.pdf",
     "Baumgartner amendment no. 1 to the substitute (adopted by voice)"),
]


def main() -> None:
    """Fetch the listed bill texts into the raw layer and write their manifest."""
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, url, what in DOCS:
        when = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        r, body, err = _get(url)
        status = r.status_code if r is not None else None
        ok = bool(body) and status == 200
        if ok and r is not None:
            (OUT / name).write_bytes(body)
            _warc(OUT / (name + ".warc.gz"), r, body)
        wb = wayback(url)
        rows.append(dict(file=f"raw/bills/{name}" if ok else "", url=url, what=what, retrieved_at=when, http_status=status,
                         content_type=r.headers.get("Content-Type", "") if r is not None else "", bytes=len(body) if ok else 0,
                         sha256=hashlib.sha256(body).hexdigest() if ok else "", error=err, wayback_url=wb["wayback_url"]))
        print(name, status, len(body), err)
    with open(OUT / "MANIFEST.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
