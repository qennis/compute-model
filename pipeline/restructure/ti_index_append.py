"""The evkit index lines The Information ingest appended (D-RS-TI-01 1), in order, to re-append to the shared chain at merge
(Store._index_append), as stg_index_append does. Compares this worktree's index with the one at the
base (integration d685328a, merged at 0d9c42fa). Writes validation/restructure/theinfo/TI_INDEX_APPEND.csv.
Usage: python -m pipeline.restructure.ti_index_append"""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BASE = "d685328a"
OUT = ROOT / "validation" / "restructure" / "theinfo"
KCS = "C-a3fbee4e670effd4"
KCS_ATT = {"C-29e4925bcb74f6b4": "pdf", "C-0ea2e360b0e08bb2": "hwpx"}


def main() -> None:
    """Write the index lines appended since the base commit."""
    from pipeline.evkit.capture import Store

    old = subprocess.run(["git", "show", f"{BASE}:evidence/evkit/store/index.jsonl"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    now = (ROOT / "evidence" / "evkit" / "store" / "index.jsonl").read_text().splitlines()
    assert now[: len(old)] == old, "the base chain was changed"
    Store(ROOT / "evidence" / "evkit" / "store").index()  # raises if the chain does not verify
    caps = pd.read_csv(OUT / "TI_CAPTURES.csv", dtype=str, keep_default_na=False)
    imported = set(caps[caps.status == "imported"].capture_id)
    with open(OUT / "TI_INDEX_APPEND.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["batch", "order", "capture_id", "payload_sha256", "url", "fetched_at", "worktree_line", "worktree_h", "private", "action_at_merge"])
        for i, x in enumerate(now[len(old) :], 1):
            r = json.loads(x)
            how = (
                "D-RS-TI-01 (external capture, Quinn's archive.ph file)"
                if r["cid"] in imported
                else "D-RS-TI-01 (evkit HttpFetcher, project UA)"
                if r["cid"] == KCS
                else "D-RS-TI-01b 6 (evkit HttpFetcher, project UA: KCS attachment)"
                if r["cid"] in KCS_ATT
                else ""
            )
            w.writerow(
                [
                    how,
                    i,
                    r["cid"],
                    r["sha"],
                    r["url"],
                    r["t"],
                    len(old) + i,
                    r["h"],
                    r["cid"] in imported,
                    "re-append via Store._index_append; copy payload dir",
                ]
            )
    print(len(now) - len(old), "lines appended; chain verifies,", len(now), "lines")


if __name__ == "__main__":
    main()
