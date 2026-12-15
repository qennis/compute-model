"""Lost payloads, third step (D-RS-PAY-03): the owner's browser captures, the 32 PASS rows of recapture3_check.csv, the rulings on
RC-020 / RC-003 / RC-024 / RC-005, the QS-CTS-022/023 re-quotes and the corrections.

Steps (run from the worktree root):
  import    every file of manifest_recapture2.csv / manifest_recapture3.csv: sha256 recomputed against the manifest, imported with
            evkit's external_capture (tier import) unless its (url, sha) is already indexed; private files flagged.
            -> validation/restructure/payloads/PAY03_IMPORT.csv
  claims    the superseding / new rows for pipeline.evidence.ingest -> evidence/provenance/restructure/PAY/claims_pay03.csv and
            validation/restructure/payloads/PAY03_ROWS.csv (one line per PASS / FAIL / NOT RECOVERABLE row and per ruling row:
            in-force row, action, evkit locator result, the check's verdict and method, the post-merge verifier command)
  private   after the ingest: the raw-layer copies of private captures removed and their raw/manifests/captures.csv rows dropped
            (the file's bytes before the ingest kept as its prefix). -> PAY03_PRIVATE.csv
  derive    repl.rent.west.2025H1: inputs hi -> RC-003-n1, RC-003-n1 cited, RC-005 to args context_ids (D-RS-PAY-03 3(b), (d))
  sources   source_corrections.csv rows for S-4c7d8d1cce (Wiltshire et al., ASMC 2011)
  status    the in-force payload-lost rows and the 32 PASS rows' in-force status after the ingest -> PAY03_STATUS.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path

import pandas as pd
from pipeline.paths import comms_dir, worktrees_dir

ROOT = Path(__file__).resolve().parents[2]
HOME = Path.home()
COMMS = comms_dir()
CAPS = COMMS / "to_mini" / "captures_2026-12-06"
CHECK = COMMS / "to_main" / "recapture3_check.csv"
RESULTS3 = COMMS / "to_mini" / "recapture3_results.csv"
MANIFESTS = {"recapture2": CAPS / "manifest_recapture2.csv", "recapture3": CAPS / "manifest_recapture3.csv"}
STORE = ROOT / "evidence" / "evkit" / "store"
INTEGRATION_STORE = worktrees_dir() / "integration" / "evidence" / "evkit" / "store"
OUT = ROOT / "validation" / "restructure" / "payloads"
CLAIMS = ROOT / "evidence" / "provenance" / "restructure" / "PAY" / "claims_pay03.csv"
DECISION = "D-RS-PAY-03"
QUINN_CHROME = "Quinn's browser"
WILTSHIRE_CID = "C-0c56afd73d773b87"  # the same bytes as SPIE_wiltshire2011.pdf, indexed with the doi url in lower case
VERIFY_CMD = "python -m pipeline.evidence.verify --set ids --ids {ids} --append"


def sha_file(p: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest_rows() -> list[dict]:
    """Every row of the capture manifests, with its manifest's name, path and sha256."""
    out = []
    for name, path in MANIFESTS.items():
        msha = sha_file(path)
        for r in csv.DictReader(open(path, encoding="utf-8")):
            out.append(
                dict(
                    manifest=name,
                    manifest_path=str(path.relative_to(COMMS)),
                    manifest_sha256=msha,
                    url=r["url"],
                    file=r["file"],
                    sha256=r["sha256"],
                    retrieved=r.get("retrieved") or r.get("retrieved_utc") or "",
                    ids=r.get("ids", ""),
                    note=r.get("note", ""),
                )
            )
    return out


def private_files() -> set[str]:
    """The files of every recapture3_check.csv row marked private (by sha256, from recapture3_results.csv)."""
    priv = {r["id"] for r in csv.DictReader(open(CHECK, encoding="utf-8")) if r["private"].strip().lower() == "y"}
    shas = set()
    for r in csv.DictReader(open(RESULTS3, encoding="utf-8")):
        if r["id"] in priv:
            shas.update(s.strip() for s in r["sha256"].split(";") if s.strip())
    return shas


def captured_by(note: str) -> str:
    """Who made a capture, from its manifest note."""
    return QUINN_CHROME if "Chrome" in note and "headless" not in note else "Quinn (" + note.split(",")[0].strip() + ")"


def cmd_import() -> None:
    """Import the manifest files into the store as external captures (sha256 checked first)."""
    from pipeline.evkit.capture import Store, capture_id_for, external_capture, normalise_url

    store = Store(STORE)
    indexed = {json.loads(l)["cid"] for l in open(STORE / "index.jsonl", encoding="utf-8")}
    priv = private_files()
    log = []
    for m in manifest_rows():
        p = (CAPS / m["file"]).resolve()
        sha = sha_file(p)
        row = dict(manifest=m["manifest"], file=m["file"], url=m["url"], sha256=sha, manifest_sha256_ok=sha == m["sha256"], private=sha in priv, ids=m["ids"])
        if sha != m["sha256"]:
            log.append({**row, "capture_id": "", "action": "refused: sha256 differs from the manifest"})
            continue
        cid = capture_id_for(normalise_url(m["url"]), sha)
        if sha == "de9efc981a60316f44626d90feb2fc8ab35057851988c035c03a41ae99dc380e":
            cid = WILTSHIRE_CID  # D-RS-PAY-03 1: already indexed (doi url in lower case); no duplicate
        if cid in indexed:
            action = "already indexed (same bytes)"
            if not store.has(cid):
                src = INTEGRATION_STORE / cid[2:4] / cid
                if not (src / "capture.json").exists():
                    log.append({**row, "capture_id": cid, "action": "already indexed; store directory in no store on the mini"})
                    continue
                shutil.copytree(src, store.dir_for(cid))
                action += "; store directory copied from the integration store"
            prob = store.verify_problem(store.load(cid))
            log.append({**row, "capture_id": cid, "action": action + ("" if not prob else f"; NOT INTACT: {prob}")})
            continue
        extra = dict(
            captured_by=captured_by(m["note"]),
            manifest=m["manifest_path"],
            manifest_sha256=m["manifest_sha256"],
            manifest_file_sha256=m["sha256"],
            method_note=m["note"],
            private=sha in priv,
            decision=DECISION,
        )
        if m["file"] == "958ff5d90a44ea1f.pdf":
            extra["fetched_from"] = "https://disclosure2dl.edinet-fsa.go.jp/searchdocument/pdf/S100YK9N.pdf"
        cap = external_capture(
            store,
            p,
            m["url"],
            sha,
            m["retrieved"],
            m["note"].split(";")[0][:80],
            note=f"Quinn's capture ({m['manifest']}, captures_2026-12-06), {DECISION}: {m['note']}",
            extra=extra,
        )
        indexed.add(cap.capture_id)
        log.append({**row, "capture_id": cap.capture_id, "action": "imported (external capture, tier import)"})
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(OUT / "PAY03_IMPORT.csv", index=False)
    print(pd.DataFrame(log)[["manifest", "file", "capture_id", "private", "action"]].to_string())


# ---- the rows -------------------------------------------------------------------------------------------------------------------
# PASS id -> (capture id, how the check passed it). A capture the locator places the quote in goes in capture_id; otherwise in
# capture_id_hand_attached (D-RS-STG-02 3(e)).
PASS_CAPTURE = {
    "FADE-207-05-f1": (WILTSHIRE_CID, ""),
    "QS-SEMI-010-l1": ("C-ede3709eb9985b13", "visually verified"),
    "QS-SEMI-011-l1": ("C-f882642bea359a2a", "visually verified"),
    "QS-FR-004a-l1": ("C-4717910ff7882230", ""),
    "QS-FR-004b-l1": ("C-4717910ff7882230", ""),
    "QS-RT-021-l1": ("C-03943befd57edff3", ""),
    "QS-RW-026-l1": ("C-83798d416343004a", ""),
    "QS-SP-010-l1": ("C-9c83048bb793d420", ""),
    "QS-SP-011-l1": ("C-9c83048bb793d420", ""),
    "QS-FR-015-l2": ("C-c56ef91c3295e3af", ""),
    "QS-FR-037-l2": ("C-8ce53b501cae3d30", ""),
    **{f"QS-PAP2-{n}": ("C-97fc793b0355ae78", "") for n in ("004", "005", "013")},
    **{f"QS-PAP2-0{n}": ("C-e3f4a01b7e6fd2c4", "") for n in range(52, 60)},
    "QS-PAP2-078": ("C-5ed3dcbcd736efe4", "visually verified"),
}
HH = [f"QS-HH-0{n:02d}-l1" for n in (2, 3, 5, 7, 9, 11, 13, 15)]
B3 = "B3-J-028"
CTS_HTML = "C-30c06042cf3acd52"
CTS_QUOTE = "ArFi China shipments [8, 10, 13] [66, 85, 111]"
CTS_LOCATOR = (
    "Table 26 'ASML's ArFi revenue and shipments, estimated from public financial disclosures' (print PDF p.81): the "
    "source-data table under it (HTML table class cts-source), row 'ArFi China shipments'; column headers '' | 2026Q1 | "
    "2025 | 2024 | 2023 | 2022 | 2021 | 2020 | 2019 | 2018 | 2017 | 2016 | 2015 | 2014 | 2013 | 2012 | Cumulative; "
    "cells [P10, P50, P90] per the table's caption; the quote is the row label and its first two cells (2026Q1, 2025)"
)
SD_ROW = "| 2025-01 to 2025-05 | $8.73–$9.30(med $8.96) | $2.27–$2.46(med $2.29) | $3.00–$4.19 (med $3.50) |"
SD_LOCATOR = (
    "section 1 table 'H100 Rental Price Over Time (Per GPU-Hour)', row 2025-01 to 2025-05; columns Period | Hyperscaler | "
    "Marketplace | Neocloud | Data-driven context (evkit's table rendering, cells joined by '|')"
)
SD_CID = "C-a0125f21c12993ea"  # evkit's own http capture of the page (D-RS-PAY-01a 2: re-fetched byte-identical)
SD_QUINN = "C-205525a2d1be33a5"
KR_CID = "C-bbdac6d4c53cb8b4"
KR_PDF = "C-98b2cc552bcb99ef"
EPOCH_CID = "C-4779f0618b2c7c1a"
EPOCH_QUOTE = (
    "We find that the trend of all data shows a doubling time of 2.46 years, the trend implied by GPUs used in ML shows a "
    "doubling time of 2.07 years and the trend implied by every month’s top GPU shows a doubling time of 2.95."
)


def locate(store, cid: str, quote: str) -> str:
    """Where a quote sits in a stored capture (the locator's status), or why the capture cannot be read."""
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote

    cap = store.load(cid)
    prob = store.verify_problem(cap)
    if prob:
        return "capture not intact: " + prob
    return find_quote(extract(store.payload(cap), cap.content_type, cap.final_url), quote).status


def strip_flag_notes(n: str) -> str:
    """A row's notes without the unverified / payload-lost flag sentences."""
    n = re.sub(r"\s*UNVERIFIED \(D-RS-STG-01a\):.*?cannot move values\.", "", n, flags=re.S)
    n = re.sub(r"\s*Verification status of \S+: unverified: (no capture|payload lost)\.", "", n)
    n = re.sub(r"\s*Flagged 'unverified: payload lost': .*?\(D-RS-PAY-01\)\.", "", n, flags=re.S)
    return n.strip()


def cmd_claims() -> None:
    """Write the superseding claims for the rows whose capture now verifies."""
    from pipeline.evidence.inforce import resolve, steps
    from pipeline.evkit.capture import Store
    from pipeline.restructure.stg_round2 import Builder

    B = Builder(STORE)
    store = Store(STORE)
    st = steps(B.E)
    check = {r["id"]: r for r in csv.DictReader(open(CHECK, encoding="utf-8"))}
    res3 = {r["id"]: r for r in csv.DictReader(open(RESULTS3, encoding="utf-8"))}
    out, log = [], []

    def add(c: dict, **meta):
        c.setdefault("capture_id_hand_attached", "")
        out.append(c)
        log.append(dict(claim_id=c["claim_id"], supersedes=c.get("supersedes", ""), **meta))

    for pid, r in check.items():
        inf = resolve(pid, st)
        base = dict(check_id=pid, in_force=";".join(inf), verdict=r["verdict"], check_method=r["quote_present"], visual=r["visual"], private=r["private"])
        if r["verdict"] != "PASS":
            if pid.startswith("QS-CTS-"):
                continue  # item 4 below
            log.append(dict(claim_id="", supersedes="", action="kept: flag / fallback stays (" + r["verdict"] + ")", locator="", verify_after_merge="", **base))
            continue
        if pid in HH:
            (eid,) = inf
            loc = B.Ei.loc[eid, "locator"]
            lf = json.loads(B.Ei.loc[eid, "legacy_fields"])
            log.append(
                dict(
                    claim_id="",
                    supersedes="",
                    action=f"no row: in force {eid} (D-RS-XLS-01) already cites capture "
                    f"{lf.get('capture_id')} with no flag; its locator names the 数量 cell C3: {'C3 *数量' in loc}",
                    locator="",
                    verify_after_merge=VERIFY_CMD.format(ids=eid),
                    **base,
                )
            )
            continue
        if pid == B3:
            log.append(
                dict(
                    claim_id="",
                    supersedes="",
                    action="no row: re-quoted on lane verifypass as B3-J-028-v1 (D-RS-VER-04a); "
                    "capture imported only (PAY03_IMPORT.csv); same bytes as its corpus copy (sha 958ff5d9...)",
                    locator="",
                    verify_after_merge=VERIFY_CMD.format(ids="B3-J-028-v1"),
                    **base,
                )
            )
            continue
        (eid,) = inf
        cid, how = PASS_CAPTURE[pid]
        c = B.as_claim(eid)
        loc = locate(store, cid, c["quote"])
        placed = loc in ("exact", "normalised") and not how
        c.update(claim_id=B.next_id(eid.rsplit("-l", 1)[0] if re.search(r"-l\d+$", eid) else eid), supersedes=eid, labels_from="", verifier_status="unverified")
        c["notes"] = strip_flag_notes(c["notes"])
        method = f"{r['quote_present']} in the capture" + ("; visually verified on the rendered image / page" if r["visual"] == "y" else "")
        note = (
            f" {DECISION}: the 'unverified: no capture' flag of {eid} is lifted: Quinn's capture {res3.get(pid, {}).get('file', '')} "
            f"(sha256 recomputed = manifest) is capture {cid}; independent check (recapture3_check.csv) PASS, {method}"
            f" ({r['reason'][:160].rstrip()}...)."
        )
        if placed:
            c["capture_id"] = cid
            note += f" evkit's locator places the quote ({loc})."
        else:
            c["capture_id"] = ""
            c["capture_id_hand_attached"] = cid
            note += f" evkit's locator result: {loc}; attached by hand (column capture_id_hand_attached, D-RS-STG-02 3(e))" + (
                ": visually verified." if how else "."
            )
        if r["private"] == "y":
            note += " Private capture (licensed / paywalled): store only, never committed."
        if pid == "QS-FR-015-l2":
            note += " The source says 'well above 95%': 95 is a floor, not a point estimate (uncertainty_type lower bound); no value change."
        if pid == "FADE-207-05-f1":
            c["source_type"] = "peer-reviewed conference paper (IEEE/SEMI ASMC)"
            note += (
                " Source: Wiltshire et al., 'Advanced overlay control in volume manufacturing', 2011 IEEE/SEMI Advanced Semiconductor"
                " Manufacturing Conference (ASMC), doi 10.1109/ASMC.2011.5898173 (Crossref; title page and IEEE footer"
                " 978-1-61284-409-1); Quinn's file name SPIE_wiltshire2011.pdf is a misnomer (not SPIE). source_type"
                " 'journal article' -> 'peer-reviewed conference paper (IEEE/SEMI ASMC)'."
            )
        c["notes"] = (c["notes"] + note).strip()
        add(c, action="superseded: flag lifted", locator=loc, verify_after_merge=VERIFY_CMD.format(ids=c["claim_id"]), **base)

    # ---- item 4: QS-CTS-022-l2 / -023-l2 re-quoted with the exact row
    for eid in ("QS-CTS-022-l2", "QS-CTS-023-l2"):
        (inf,) = resolve(eid, st)
        c = B.as_claim(inf)
        loc = locate(store, CTS_HTML, CTS_QUOTE)
        c.update(claim_id=B.next_id(inf.rsplit("-l", 1)[0]), supersedes=inf, labels_from="", quote=CTS_QUOTE, page_or_figure=CTS_LOCATOR)
        old_q = B.Ei.loc[inf, "quote"]
        c["notes"] = strip_flag_notes(c["notes"]) + (
            f" {DECISION} 4: re-quoted. The earlier quote '{old_q}' reordered the cells (Cumulative first) and is not verbatim in"
            f" the page (recapture3_check.csv FAIL); the new quote is the row as written in the capture's source-data table."
            f" Values unchanged ({c['value']} / {c['low']} / {c['high']}: the {'2025' if '022' in eid else '2026Q1'} cell, [P10, P50, P90])."
        )
        if loc in ("exact", "normalised"):
            c.update(capture_id=CTS_HTML, verifier_status="unverified")
            c["notes"] += f" evkit's locator places the quote in capture {CTS_HTML} ({loc}); the flag is lifted."
        else:
            c["notes"] += f" evkit's locator: {loc}; the flag stays."
        r = check[eid]
        add(
            c,
            action="superseded: re-quoted (item 4)" + ("; flag lifted" if loc in ("exact", "normalised") else "; flag kept"),
            locator=loc,
            verify_after_merge=VERIFY_CMD.format(ids=c["claim_id"]),
            check_id=eid,
            in_force=inf,
            verdict=r["verdict"],
            check_method=r["quote_present"],
            visual=r["visual"],
            private=r["private"],
        )

    # ---- item 3: the rulings via debate
    # (a) RC-020
    c = B.as_claim("RC-020-l1")
    loc = locate(store, KR_CID, c["quote"])
    c.update(
        claim_id=B.next_id("RC-020"),
        supersedes="RC-020-l1",
        labels_from="",
        verifier_status="unverified",
        capture_id=KR_CID if loc in ("exact", "normalised") else "",
    )
    c["notes"] = strip_flag_notes(c["notes"]) + (
        f" {DECISION} 3(a) (main's ruling via debate, 23:03): the basis is restored. Quinn's browser capture of the page"
        f" (manifest_recapture2.csv, retrieved 2026-12-07T04:01:40Z; passes the bot check) is evkit capture {KR_CID} (html; print PDF"
        f" {KR_PDF}); the quote is located ({loc}); the 'payload lost' flag is lifted and 'basis lost (bot challenge)' lapses. Grade C"
        " with the reading stated: the sentence before the quote reads 英伟达H100，一般以8卡为一个节点的形式出租 (H100s are rented as 8-card"
        " nodes); a per-card reading of 12-18万/月 gives about $22.8 an hour, implausible, so the rows read 120,000-180,000 (start of"
        " 2024) and 75,000 (Oct 2024) CNY a month per 8-GPU node (5840 = 8 x 730 GPU-hours a month in the derivations). Values unchanged."
    )
    add(
        c,
        action="superseded: payload-lost flag lifted (ruling 3a)",
        locator=loc,
        verify_after_merge=VERIFY_CMD.format(ids=c["claim_id"]),
        check_id="RC-020",
        in_force="RC-020-l1",
        verdict="PASS (main 23:03)",
        check_method="",
        visual="n",
        private="n",
    )
    # (b) RC-003 re-quoted, and RC-003-n1
    c = B.as_claim("RC-003")
    loc = locate(store, SD_CID, SD_ROW)
    c.update(
        claim_id=B.next_id("RC-003"),
        supersedes="RC-003",
        labels_from="",
        quote=SD_ROW,
        page_or_figure=SD_LOCATOR,
        capture_id=SD_CID if loc in ("exact", "normalised") else "",
        verifier_status="unverified",
    )
    c["notes"] = (
        c["notes"] + f" {DECISION} 3(b) (main's ruling via debate, 23:03): re-quoted with the table row, which holds the"
        " values (the earlier quote 'Marketplace continues lower (~$2.3)...' did not). Column mapping confirmed: Marketplace"
        f" 2.27-2.46 (median 2.29) = low / high / value. Located in {SD_CID} ({loc}); Quinn's browser copy {SD_QUINN} holds the"
        " same row. The Neocloud cell of the same row is RC-003-n1. Values unchanged."
    ).strip()
    add(
        c,
        action="superseded: re-quoted (ruling 3b)",
        locator=loc,
        verify_after_merge=VERIFY_CMD.format(ids=c["claim_id"]),
        check_id="RC-003",
        in_force="RC-003",
        verdict="PASS (main 23:03)",
        check_method="",
        visual="n",
        private="n",
    )
    n1 = dict(B.as_claim("RC-003"))
    n1.update(
        claim_id="RC-003-n1",
        supersedes="",
        labels_from="",
        depends_on="",
        quote=SD_ROW,
        page_or_figure=SD_LOCATOR,
        value="3.5",
        low="3.0",
        high="4.19",
        capture_id=SD_CID if loc in ("exact", "normalised") else "",
        verifier_status="unverified",
        quantity="H100 rental price, Neocloud tier, 2025-01 to 2025-05, USD per GPU-hour: 3.00-4.19 (median 3.50)",
        notes=(
            f"{DECISION} 3(b) (main's ruling via debate, 23:03): the Neocloud cell of RC-003's table row, '$3.00–$4.19 (med"
            " $3.50)': value 3.5 = the median, low 3.0, high 4.19. It carries repl.rent.west.2025H1's high 3.5, which was cited"
            " only through RC-003's interpretation text. Same source, capture and grade as RC-003. No value change."
        ),
    )
    add(
        n1,
        action="new row (ruling 3b)",
        locator=loc,
        verify_after_merge=VERIFY_CMD.format(ids="RC-003-n1"),
        check_id="RC-003",
        in_force="",
        verdict="PASS (main 23:03)",
        check_method="",
        visual="n",
        private="n",
    )
    # (c) RC-024 re-quoted
    c = B.as_claim("RC-024-l2")
    loc = locate(store, EPOCH_CID, EPOCH_QUOTE)
    c.update(
        claim_id=B.next_id("RC-024"),
        supersedes="RC-024-l2",
        labels_from="",
        quote=EPOCH_QUOTE,
        page_or_figure="Conclusion, first sentence",
        capture_id=EPOCH_CID if loc in ("exact", "normalised") else "",
        verifier_status="unverified",
    )
    c["notes"] = re.sub(r"\s*Reading: value 2\.46 .*$", "", strip_flag_notes(c["notes"]), flags=re.S) + (
        f" {DECISION} 3(c) (main's ruling via debate, 22:58): re-quoted with Epoch's conclusion sentence, which states all three doubling"
        " times: 2.46 years (all data) = value, ML GPUs 2.07 years = low, every month's top GPU 2.95 = high (the article's own"
        f" sub-group fits; its 95% CIs 1.54-3.13 and 2.54-3.52 are in the same page). Located in {EPOCH_CID} ({loc}). 'Value reading"
        " unexplained' is withdrawn. Values unchanged; repl.decline_yr unchanged (C)."
    )
    add(
        c,
        action="superseded: re-quoted (ruling 3c)",
        locator=loc,
        verify_after_merge=VERIFY_CMD.format(ids=c["claim_id"]),
        check_id="RC-024",
        in_force="RC-024-l2",
        verdict="ruling (main 22:58)",
        check_method="",
        visual="n",
        private="n",
    )
    # (d) RC-005 low 2.4
    c = B.as_claim("RC-005-l2")
    loc = locate(store, "C-abd714b47b81c2af", c["quote"])
    c.update(claim_id=B.next_id("RC-005"), supersedes="RC-005-l2", labels_from="", low="2.4", capture_id="C-abd714b47b81c2af", verifier_status="unverified")
    c["notes"] = re.sub(r"\s*low 2\.3 is not in the quote.*?debate list\.", "", strip_flag_notes(c["notes"]), flags=re.S) + (
        f" {DECISION} 3(d) (main's ruling via debate, 22:58): low 2.3 -> 2.4, the bottom of the quote's '$2.40 per hour to $2.60 per"
        " hour'; 'value reading unexplained' is withdrawn. Context only for repl.rent.west.2025H1 (not an input of it)."
    )
    add(
        c,
        action="superseded: low 2.3 -> 2.4 (ruling 3d)",
        locator=loc,
        verify_after_merge=VERIFY_CMD.format(ids=c["claim_id"]),
        check_id="RC-005",
        in_force="RC-005-l2",
        verdict="ruling (main 22:58)",
        check_method="",
        visual="n",
        private="n",
    )

    from pipeline.restructure.stg_ingest import TEMPLATE

    cols = TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]
    cols = list(dict.fromkeys(cols))
    CLAIMS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out)[cols].to_csv(CLAIMS, index=False, quoting=csv.QUOTE_NONNUMERIC)
    L = pd.DataFrame(log)
    L.to_csv(OUT / "PAY03_ROWS.csv", index=False)
    print(L[["check_id", "in_force", "verdict", "claim_id", "action", "locator"]].to_string())


def cmd_private(prefix_file: str) -> None:
    """Remove the raw-layer copies of private captures the ingest exported and drop their captures.csv rows; the manifest's bytes
    before the ingest (prefix_file) are kept as its prefix and the non-private new rows appended."""
    imp = pd.read_csv(OUT / "PAY03_IMPORT.csv", dtype=str, keep_default_na=False)
    priv = set(imp[imp.private == "True"].capture_id)
    man = ROOT / "raw" / "manifests" / "captures.csv"
    before = Path(prefix_file).read_bytes()
    now_rows = list(csv.DictReader(open(man, encoding="utf-8")))
    old_keys = {(r["source_id"], r["capture_id"]) for r in csv.DictReader(before.decode("utf-8").splitlines())}
    new_rows = [r for r in now_rows if (r["source_id"], r["capture_id"]) not in old_keys]
    log = []
    keep = []
    for r in new_rows:
        if r["capture_id"] in priv:
            d = ROOT / "raw" / "sources" / r["source_id"] / "captures" / r["capture_id"]
            if d.exists():
                shutil.rmtree(d)
            log.append(dict(capture_id=r["capture_id"], source_id=r["source_id"], action="private: raw-layer copy removed, row dropped"))
        else:
            keep.append(r)
            log.append(dict(capture_id=r["capture_id"], source_id=r["source_id"], action="appended"))
    import io

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(now_rows[0].keys()) if now_rows else [], lineterminator="\r\n" if b"\r\n" in before[:4000] else "\n")
    for r in keep:
        w.writerow(r)
    man.write_bytes(before + buf.getvalue().encode("utf-8"))
    # also any private capture exported earlier by a raw-layer copy with no new row
    for cid in sorted(priv):
        for d in (ROOT / "raw" / "sources").glob(f"*/captures/{cid}"):
            if not any(l["capture_id"] == cid for l in log):
                log.append(dict(capture_id=cid, source_id=d.parent.parent.name, action="private: raw-layer copy present before PAY-03; left"))
    pd.DataFrame(log).to_csv(OUT / "PAY03_PRIVATE.csv", index=False)
    print(pd.DataFrame(log).to_string())


def cmd_derive() -> None:
    """Repoint repl.rent.west.2025H1's high input to the superseding row (D-RS-PAY-03)."""
    p = ROOT / "evidence" / "tables" / "derivations.csv"
    raw = p.read_bytes()
    D = pd.read_csv(p, dtype=str, keep_default_na=False)
    r = D[D.param_id == "repl.rent.west.2025H1"].iloc[0]
    a = json.loads(r.args)
    assert r.evidence_ids == "RC-003;RC-005" and a["inputs"]["hi"] == ["RC-003", 3.5], (r.evidence_ids, a)
    a["inputs"]["hi"] = ["RC-003-n1", 3.5]
    a["context_ids"] = ["RC-005"]
    lines = raw.decode("utf-8").split("\n")
    hits = [i for i, l in enumerate(lines) if l.startswith('"repl.rent.west.2025H1",') or l.startswith("repl.rent.west.2025H1,")]
    assert len(hits) == 1, hits
    eol = "\r" if lines[hits[0]].endswith("\r") else ""
    import io

    buf = io.StringIO()
    new = dict(r)
    new.update(
        evidence_ids="RC-003;RC-003-n1",
        args=json.dumps(a, ensure_ascii=False),
        reason=(r.reason + " " if r.reason else "") + f"{DECISION} 3(b)/(d): high read from RC-003-n1 (Neocloud median, RC-003's table"
        " row); RC-005 context only.",
    )
    quoting = csv.QUOTE_ALL if lines[hits[0]].startswith('"') else csv.QUOTE_MINIMAL
    csv.writer(buf, quoting=quoting, lineterminator="").writerow([new[c] for c in D.columns])
    print("old:", lines[hits[0]][:400])
    lines[hits[0]] = buf.getvalue() + eol
    print("new:", lines[hits[0]][:400])
    p.write_bytes("\n".join(lines).encode("utf-8"))


def cmd_sources() -> None:
    """Write the source correction for S-4c7d8d1cce from its captured title page."""
    from pipeline.evidence.source_corrections import COLUMNS, corrected

    p = ROOT / "evidence" / "tables" / "source_corrections.csv"
    S = corrected()
    cur = S.set_index("source_id").loc["S-4c7d8d1cce"]
    ev = (
        "Crossref record of doi 10.1109/ASMC.2011.5898173 and the paper's title page (capture C-0c56afd73d773b87, the bytes of Quinn's"
        " SPIE_wiltshire2011.pdf): title, the 12 authors, IEEE footer 978-1-61284-409-1/11 (recapture3_check.csv, FADE-207-05-f1)"
    )
    rows = [
        dict(
            source_id="S-4c7d8d1cce",
            field="title",
            before=cur.title,
            after=(
                "Timothy Wiltshire et al., Advanced overlay control in volume manufacturing (2011 IEEE/SEMI Advanced Semiconductor"
                " Manufacturing Conference (ASMC), doi 10.1109/ASMC.2011.5898173; private copy, licensed full text)"
            ),
            evidence=ev,
            date="2026-12-07",
            by="lane PAYLOADS (Claude), D-RS-PAY-03",
            reason=(
                "the venue is the IEEE/SEMI ASMC 2011 conference, not a journal; Quinn's copy is filed as SPIE_wiltshire2011.pdf, a"
                " misnomer (not an SPIE paper)"
            ),
        ),
        dict(
            source_id="S-4c7d8d1cce",
            field="source_type",
            before=cur.source_type,
            after="peer-reviewed conference paper (IEEE/SEMI ASMC)",
            evidence=ev,
            date="2026-12-07",
            by="lane PAYLOADS (Claude), D-RS-PAY-03",
            reason="a conference paper (2011 IEEE/SEMI ASMC, pp.1-6), not a journal article",
        ),
    ]
    raw = p.read_bytes()
    import io

    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n" if b"\r\n" in raw else "\n").writerows([[r[c] for c in COLUMNS] for r in rows])
    p.write_bytes(raw + buf.getvalue().encode("utf-8"))
    corrected()
    print(rows)


def cmd_status() -> None:
    """Report the verification status of each affected row as it stands in force."""
    from pipeline.evidence.inforce import resolve, steps
    from pipeline.evidence.schema import PAYLOAD_LOST

    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    st = steps(E)
    sup = set(st)
    stat = dict(zip(E.evidence_id, E.verification_status))
    out = []
    for r in csv.DictReader(open(CHECK, encoding="utf-8")):
        for i in resolve(r["id"], st):
            lf = json.loads(E.set_index("evidence_id").loc[i, "legacy_fields"] or "{}")
            out.append(
                dict(
                    check_id=r["id"],
                    verdict=r["verdict"],
                    in_force=i,
                    status=stat[i],
                    capture_id=lf.get("capture_id", ""),
                    capture_id_hand_attached=lf.get("capture_id_hand_attached", ""),
                )
            )
    for i in ("RC-020", "RC-003", "RC-003-n1", "RC-024", "RC-005"):
        for j in resolve(i, st):
            out.append(dict(check_id=i, verdict="ruling", in_force=j, status=stat[j]))
    lost = sorted(i for i in E.evidence_id if i not in sup and stat[i] == PAYLOAD_LOST)
    out.append(dict(check_id="(payload lost, in force)", verdict="", in_force=";".join(lost), status=str(len(lost))))
    O = pd.DataFrame(out)
    O.to_csv(OUT / "PAY03_STATUS.csv", index=False)
    print(O.to_string())


def main() -> None:
    """Dispatch the subcommand."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["import", "claims", "private", "derive", "sources", "status"])
    ap.add_argument("--prefix", default="", help="private: raw/manifests/captures.csv as it was before the ingest")
    a = ap.parse_args()
    if a.cmd == "private":
        cmd_private(a.prefix)
    else:
        {"import": cmd_import, "claims": cmd_claims, "derive": cmd_derive, "sources": cmd_sources, "status": cmd_status}[a.cmd]()


if __name__ == "__main__":
    main()
