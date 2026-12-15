"""UN Comtrade pulls (D-RS-SEMIP-01 5) for HS 847150, China imports from Taiwan ("Other Asia, nes", 490) and the
Taiwan side, captured with a manifest (url without the key, file, sha256, retrieved). The key is read from the environment
(COMTRADE_API_KEY, set by the caller's wrapper) and sent only in the request header; it is never printed, logged or written.

Usage (wrapper sources the env file): python -m pipeline.restructure.semip_comtrade
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAP = ROOT / "validation" / "restructure" / "semip" / "captures_2026-12-07"
BASE = "https://comtradeapi.un.org/data/v1/get/C/{freq}/HS"
UA = "MATCH research (contact penkey850@gmail.com)"
YEARS = "2021,2022,2023,2024,2025"
MONTHS_2026 = ",".join(f"2026{m:02d}" for m in range(1, 13))
MONTHS_2025 = ",".join(f"2025{m:02d}" for m in range(1, 13))
# (name, freq, reporter, partner, flow, period)
QUERIES = [
    ("cn_imp_from_490_A", "A", "156", "490", "M", YEARS),
    ("cn_exp_to_490_A", "A", "156", "490", "X", YEARS),
    ("r490_exp_to_cn_A", "A", "490", "156", "X", YEARS),
    ("r490_imp_from_cn_A", "A", "490", "156", "M", YEARS),
    ("cn_imp_from_490_M2026", "M", "156", "490", "M", MONTHS_2026),
    ("cn_imp_from_490_M2025", "M", "156", "490", "M", MONTHS_2025),
    ("r490_exp_to_cn_M2026", "M", "490", "156", "X", MONTHS_2026),
    ("cn_imp_from_842_A", "A", "156", "842", "M", YEARS),
    ("us_exp_to_cn_A", "A", "842", "156", "X", YEARS),
]


def main() -> None:
    """Pull the UN Comtrade series and write them with a sha256 manifest."""
    key = os.environ.get("COMTRADE_API_KEY", "")
    if not key:
        raise SystemExit("COMTRADE_API_KEY is not set (run through the wrapper that sources the env file)")
    CAP.mkdir(parents=True, exist_ok=True)
    man = CAP / "manifest.csv"
    rows = list(csv.DictReader(open(man))) if man.exists() else []
    for name, freq, rep, par, flow, period in QUERIES:
        q = dict(reporterCode=rep, partnerCode=par, cmdCode="847150", flowCode=flow, period=period, includeDesc="true")
        url = BASE.format(freq=freq) + "?" + urllib.parse.urlencode(q)
        req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": key, "User-Agent": UA})
        retrieved = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body, status = r.read(), r.status
        except urllib.error.HTTPError as e:
            body, status = e.read(), e.code
        if key.encode() in body:
            raise SystemExit("response echoes the key; not written")
        sha = hashlib.sha256(body).hexdigest()
        f = f"{name}_{sha[:12]}.json"
        (CAP / f).write_bytes(body)
        try:
            n = len(json.loads(body).get("data") or [])
        except Exception:
            n = -1
        rows.append(
            dict(
                name=name,
                url=url,
                file=f,
                sha256=sha,
                http=status,
                records=n,
                retrieved=retrieved,
                method="urllib GET, key in the Ocp-Apim-Subscription-Key header (not in the url)",
            )
        )
        print(name, status, n)
        time.sleep(1.5)
    with open(man, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
