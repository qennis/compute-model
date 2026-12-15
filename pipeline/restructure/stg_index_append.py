"""The evkit index lines the staged-claims ingest appended (D-RS-STG-01c/d/e), in order, to re-append to the shared chain at merge
(Store._index_append), and the captures it reused because the store already held them (same URL and bytes: neither re-appended nor
copied). Compares this worktree's index with the one at the base commit.
Writes validation/restructure/stgingest/STG_INDEX_APPEND.csv. Usage: python -m pipeline.restructure.stg_index_append"""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BASE = "8a05c8b3"
OUT = ROOT / "validation" / "restructure" / "stgingest"
BATCH = {"": "D-RS-STG-01c", "_HBM": "D-RS-STG-01d", "_USSITE": "D-RS-STG-01e"}


def main() -> None:
    """Write the index lines appended since the base commit and the captures reused."""
    from pipeline.evkit.capture import Store

    old = subprocess.run(["git", "show", f"{BASE}:evidence/evkit/store/index.jsonl"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    now = (ROOT / "evidence" / "evkit" / "store" / "index.jsonl").read_text().splitlines()
    assert now[: len(old)] == old, "the base chain was changed"
    Store(ROOT / "evidence" / "evkit" / "store").index()  # raises if the chain does not verify
    batch_of, used = {}, {}
    for sfx, d in BATCH.items():
        p = OUT / f"STG_CAPTURES{sfx}.csv"
        if p.exists():
            c = pd.read_csv(p, dtype=str, keep_default_na=False)
            for cid in c[c.status == "imported"].capture_id:
                batch_of.setdefault(cid, d)
                used.setdefault(cid, d)
    old_ids = {json.loads(x)["cid"] for x in old}
    with open(OUT / "STG_INDEX_APPEND.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["batch", "order", "capture_id", "payload_sha256", "url", "fetched_at", "worktree_line", "worktree_h", "action_at_merge"])
        for i, x in enumerate(now[len(old) :], 1):
            r = json.loads(x)
            w.writerow(
                [
                    batch_of.get(r["cid"], ""),
                    i,
                    r["cid"],
                    r["sha"],
                    r["url"],
                    r["t"],
                    len(old) + i,
                    r["h"],
                    "re-append via Store._index_append; copy payload dir",
                ]
            )
        for cid, d in used.items():
            if cid in old_ids:
                w.writerow([d, "", cid, "", "", "", "", "", "already in integration's index and store (same URL and bytes): do NOT re-append or copy"])
    print(len(now) - len(old), "lines appended;", sum(c in old_ids for c in used), "captures reused; chain verifies,", len(now), "lines")


if __name__ == "__main__":
    main()
