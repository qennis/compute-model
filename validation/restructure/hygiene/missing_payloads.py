"""D-RS-HYG-03 (e), report only: captures in the committed evkit index (evidence/evkit/store/index.jsonl) whose payload is in no
store on the build machine, with the evidence rows that cite each. Writes MISSING_PAYLOADS.csv beside this file.

A payload counts as present if any directory <cid>/ holding a payload.* file exists under one of ROOTS (the evkit stores of
~/MATCH, the worktrees under ~/match_wt, ~/match_data, and the raw/sources/*/captures copies); raw/filings symlinks are not followed.
"Cites" = the cid appears in any field of an evidence row, or in any field of the row's source (source_id or source_ids_extra).
In force = the row is not named in another row's legacy_fields "supersedes". Separately (url_match_in_force), the in-force rows
whose url, or whose source's url / url_as_cited, equals the capture's url with no cid named: they may rest on the same page.
Usage (from the worktree root): python validation/restructure/hygiene/missing_payloads.py
"""

from __future__ import annotations

import csv
import json
import os
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

from pipeline.paths import data_dir, main_repo, worktrees_dir

ROOT = Path(__file__).resolve().parents[3]
HOME = Path.home()
ROOTS = [main_repo(), worktrees_dir(), data_dir()]
OUT = Path(__file__).with_name("MISSING_PAYLOADS.csv")
CID = re.compile(r"C-[0-9a-f]{16}")


def payload_dirs() -> dict[str, list[str]]:
    """cid -> the store directories that hold a payload for it."""
    out: dict[str, list[str]] = defaultdict(list)
    for r in ROOTS:
        for dp, dns, fns in os.walk(r):  # followlinks=False: raw/filings and other symlinked dirs are not entered
            if dp.endswith("/raw/filings"):
                dns[:] = []
                continue
            name = os.path.basename(dp)
            if CID.fullmatch(name) and any(f.startswith("payload.") for f in fns):
                out[name].append(str(Path(dp).relative_to(HOME)))
    return out


def main() -> None:
    """List the indexed captures with no payload anywhere and write MISSING_PAYLOADS.csv."""
    idx: dict[str, dict] = {}
    for line in (ROOT / "evidence/evkit/store/index.jsonl").read_text().splitlines():
        r = json.loads(line)
        idx.setdefault(r["cid"], r)  # the first line of a cid indexed twice (same sha, D-RS-HYG-03 (d))
    have = payload_dirs()
    integ = "match_wt/integration/evidence/evkit/store/"
    E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
    S = pd.read_csv(ROOT / "evidence/tables/sources.csv", dtype=str, keep_default_na=False)
    superseded = set()
    for lf in E.legacy_fields:
        try:
            s = json.loads(lf).get("supersedes", "") if lf.startswith("{") else ""
        except ValueError:
            s = ""
        superseded.update(x.strip() for x in str(s or "").split(";") if x.strip())
    src_cids = {r.source_id: set(CID.findall("|".join(r))) for r in S.itertuples(index=False)}
    cites: dict[str, list[str]] = defaultdict(list)
    for r in E.itertuples(index=False):
        found = set(CID.findall("|".join(r)))
        for sid in [r.source_id, *[x for x in r.source_ids_extra.split(";") if x]]:
            found |= src_cids.get(sid, set())
        for c in found:
            cites[c].append(r.evidence_id)
    src_url = {r.source_id: {r.url, r.url_as_cited} - {""} for r in S.itertuples(index=False)}
    by_url: dict[str, set[str]] = defaultdict(set)
    for r in E.itertuples(index=False):
        if r.evidence_id in superseded:
            continue
        for u in {r.url} | src_url.get(r.source_id, set()):
            if u:
                by_url[u].add(r.evidence_id)
    rows = []
    for c, r in idx.items():
        where = have.get(c, [])
        if any(p.startswith(integ) for p in where):
            continue
        ev = sorted(set(cites.get(c, [])))
        inf = [e for e in ev if e not in superseded]
        rows.append(
            dict(
                cid=c,
                url=r["url"],
                t=r["t"],
                sha=r["sha"],
                payload_in_no_store=not where,
                payload_elsewhere="; ".join(sorted(where)),
                n_evidence_rows=len(ev),
                n_in_force=len(inf),
                evidence_ids="; ".join(ev),
                in_force_ids="; ".join(inf),
                url_match_in_force="; ".join(sorted(by_url.get(r["url"], set()) - set(ev))),
            )
        )
    rows.sort(key=lambda x: (x["t"], x["cid"]))
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        len(idx),
        "cids;",
        len(rows),
        "with no payload in the integration store;",
        sum(r["payload_in_no_store"] for r in rows),
        "in no store;",
        sum(r["n_evidence_rows"] > 0 for r in rows),
        "cited by evidence;",
        sum(r["n_in_force"] > 0 for r in rows),
        "cited by a row in force;",
        sum(bool(r["url_match_in_force"]) and not r["n_in_force"] for r in rows),
        "others with an in-force row on the same url",
    )


if __name__ == "__main__":
    main()
