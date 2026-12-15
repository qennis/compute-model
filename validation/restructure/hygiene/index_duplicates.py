"""D-RS-HYG-03 (d), report only: cids indexed twice in evidence/evkit/store/index.jsonl. For each: the two line numbers, whether
the sha and url agree (a re-index of the same capture; the cid is content-addressed from url + sha, so a different sha under one cid
would be a broken capture), both times, which time the integration store's capture.json holds, and whether its payload is there.
Also verifies the chain with Store.index(). Writes INDEX_DUPLICATES.csv beside this file. The index is not rewritten.
Usage (from the worktree root): python validation/restructure/hygiene/index_duplicates.py
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from pipeline.evkit.capture import Store
from pipeline.paths import worktrees_dir

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).with_name("INDEX_DUPLICATES.csv")
INTEG = worktrees_dir() / "integration" / "evidence" / "evkit" / "store"

lines = [json.loads(x) for x in (ROOT / "evidence/evkit/store/index.jsonl").read_text().splitlines()]
idx = Store(ROOT / "evidence/evkit/store").index()  # raises if the chain does not verify
at = defaultdict(list)
for i, r in enumerate(lines, 1):
    at[r["cid"]].append(i)
rows = []
for cid, ns in at.items():
    if len(ns) < 2:
        continue
    rs = [lines[n - 1] for n in ns]
    cj = INTEG / cid[2:4] / cid / "capture.json"
    held = json.loads(cj.read_text()) if cj.exists() else {}
    rows.append(
        dict(
            cid=cid,
            lines="; ".join(map(str, ns)),
            same_sha=len({r["sha"] for r in rs}) == 1,
            same_url=len({r["url"] for r in rs}) == 1,
            t_first=rs[0]["t"],
            t_second=rs[1]["t"],
            store_fetched_at=held.get("fetched_at", ""),
            store_payload=any((cj.parent).glob("payload.*")),
            index_dict_sha_matches=idx[cid] == rs[-1]["sha"] == rs[0]["sha"],
            url=rs[0]["url"],
        )
    )
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(
    len(lines),
    "lines;",
    len(at),
    "cids;",
    len(rows),
    "indexed twice; chain verifies;",
    sum(r["same_sha"] for r in rows),
    "same sha;",
    sum(r["store_payload"] for r in rows),
    "payload in the integration store",
)
