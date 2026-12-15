"""Lost payloads (D-RS-PAY-01): the 152 captures in the committed evkit index whose payload is in no store on the mini.

Steps (each a subcommand; run from the worktree root):
  restore     the 125 found in a sync from another machine: each store directory rebuilt as evkit writes a capture (payload, a WARC
              'resource' record, capture.json), WITHOUT touching the hash-chained index; verified with Store.verify_problem;
              exported to the raw layer when the cid has no raw copy (captures.csv rows appended). -> PAY_RESTORE.csv
  recapture   the 27 not found: re-captured through evkit's HttpFetcher (unblock tier after a refusal), each a new
              capture with its own cid. -> PAY_RECAPTURE.csv
  check       quote vs capture for every in-force row citing one of the 152 cids (evkit's locator). -> PAY_ROWS.csv, and the
              superseding claims evidence/provenance/restructure/PAY/claims_pay_*.csv for pipeline.evidence.ingest
  basis       the derivations (and parameters) that cite, through inforce.reach, a row the gate refuses. -> PAY_BASIS_LOST.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from pipeline.paths import data_dir, main_repo, worktrees_dir

ROOT = Path(__file__).resolve().parents[2]
HOME = Path.home()
MISSING = worktrees_dir() / "hygiene" / "validation" / "restructure" / "hygiene" / "MISSING_PAYLOADS.csv"
SYNC = data_dir() / "payload_sync"
STORE = ROOT / "evidence" / "evkit" / "store"
OUT = ROOT / "validation" / "restructure" / "payloads"
CLAIMS = ROOT / "evidence" / "provenance" / "restructure" / "PAY"
CID = re.compile(r"C-[0-9a-f]{16}")
TOOL = "payload restore (D-RS-PAY-01)"
# original store directories that survive elsewhere on the mini (hygiene: payload_elsewhere)
ELSEWHERE = data_dir() / "retal_v2" / "evidence" / "evkit" / "store"


def now() -> str:
    """The current UTC time, ISO 8601 to the second."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def index_lines() -> dict[str, dict]:
    """The store index's first line per capture id."""
    out: dict[str, dict] = {}
    for line in (STORE / "index.jsonl").read_text().splitlines():
        r = json.loads(line)
        out.setdefault(r["cid"], r)
    return out


def content_type(body: bytes, file: str) -> str:
    """A payload's content type from its leading bytes or file extension."""
    if body[:5] == b"%PDF-":
        return "application/pdf"
    ext = file.rsplit(".", 1)[-1].lower()
    return {"html": "text/html", "json": "application/json", "txt": "text/plain", "xml": "application/xml", "csv": "text/csv"}.get(
        ext, "application/octet-stream"
    )


def write_restored(store, cid: str, url: str, t: str, body: bytes, ct: str, extra: dict) -> None:
    """The store directory of a lost capture, as evkit writes one, but with no index line appended (the cid's line exists)."""
    from warcio.warcwriter import WARCWriter

    from pipeline.evkit.capture import Capture, ext_for

    sha = hashlib.sha256(body).hexdigest()
    d = store.dir_for(cid)
    if (d / "capture.json").exists():
        raise FileExistsError(f"{cid}: already in the store")
    d.mkdir(parents=True, exist_ok=True)
    pp = d / f"payload.{ext_for(ct, url)}"
    pp.write_bytes(body)
    buf = io.BytesIO()
    w = WARCWriter(buf, gzip=True, warc_version="WARC/1.1")
    w.write_record(w.create_warc_record(url, "resource", payload=io.BytesIO(body), warc_content_type=ct))
    wp = d / "capture.warc.gz"
    wp.write_bytes(buf.getvalue())
    cap = Capture(
        capture_id=cid,
        url=url,
        url_as_given=url,
        final_url=url,
        tier="import",
        tool=TOOL,
        fetched_at=t,
        http_status=None,
        content_type=ct,
        payload_kind="restored",
        payload_path=str(pp.relative_to(store.root)),
        payload_sha256=sha,
        payload_bytes=len(body),
        warc_path=str(wp.relative_to(store.root)),
        robots="n/a",
        extra=extra,
    )
    (d / "capture.json").write_text(cap.to_json())


def cid_sources(E: pd.DataFrame) -> dict[str, list[str]]:
    """Capture id -> the source ids of the evidence rows that cite it."""
    out: dict[str, list[str]] = {}
    for r in E.itertuples(index=False):
        for c in set(CID.findall("|".join(r))):
            if r.source_id.startswith("S-"):
                out.setdefault(c, []).append(r.source_id)
    return out


def source_for(cid: str, url: str, by_cid: dict[str, list[str]], S: pd.DataFrame) -> str:
    """The source id for a capture: from the rows citing it, else the sources table by URL, else the project's id for the URL."""
    from pipeline.evkit.project import project_source_id

    if by_cid.get(cid):
        return by_cid[cid][0]
    hit = S[(S.url == url) | (S.url_as_cited == url)]
    return hit.source_id.iloc[0] if len(hit) else project_source_id(url)


def raw_copy_exists(cid: str) -> str:
    """The path of a raw-layer copy of the capture's payload, or empty when there is none."""
    for base in (ROOT / "raw" / "sources", worktrees_dir() / "integration" / "raw" / "sources", main_repo() / "raw" / "sources"):
        hits = list(base.glob(f"*/captures/{cid}/payload.*")) if base.exists() else []
        if hits:
            return str(hits[0])
    return ""


def append_capture_rows(rows: list[dict]) -> int:
    """Append rows to raw/manifests/captures.csv (existing bytes kept as the prefix; a (source, capture) already listed is skipped)."""
    from pipeline.evkit.project import CAPTURE_COLUMNS

    p = ROOT / "raw" / "manifests" / "captures.csv"
    with open(p, newline="") as fh:
        have = {(r["source_id"], r["capture_id"]) for r in csv.DictReader(fh)}
    new = [r for r in rows if (r["source_id"], r["capture_id"]) not in have]
    raw = p.read_bytes()
    with open(p, "a", newline="") as fh:
        if raw and not raw.endswith(b"\n"):
            fh.write("\r\n" if b"\r\n" in raw else "\n")
        csv.DictWriter(fh, fieldnames=CAPTURE_COLUMNS, lineterminator="\r\n" if b"\r\n" in raw[:4096] else "\n").writerows(new)
    return len(new)


def cmd_restore() -> None:
    """Restore lost payloads from the synced copies whose bytes match the index sha256."""
    from pipeline.evkit.capture import Store, capture_id_for
    from pipeline.evkit.project import export_to_raw_layer

    store = Store(STORE)
    idx = index_lines()
    chain = store.index()  # raises if the chain is broken
    M = pd.read_csv(SYNC / "manifest.csv", dtype=str, keep_default_na=False)
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    S = pd.read_csv(ROOT / "evidence" / "tables" / "sources.csv", dtype=str, keep_default_na=False)
    by_cid = cid_sources(E)
    rep, cap_rows = [], []
    for r in M.itertuples(index=False):
        if r.laptop_path == "NOT_FOUND" or not r.file:
            continue
        line = idx[r.cid]
        row = dict(
            cid=r.cid,
            url=line["url"],
            t=line["t"],
            index_sha=line["sha"],
            laptop_path=r.laptop_path,
            how="",
            verify="",
            source_id="",
            raw_copy="",
            raw_exported="",
        )
        body = (SYNC / r.file).read_bytes()
        sha = hashlib.sha256(body).hexdigest()
        if sha != r.sha256 or sha != line["sha"] or chain.get(r.cid) != sha or capture_id_for(line["url"], sha) != r.cid:
            row.update(how="REFUSED", verify="hash or content address differs")
            rep.append(row)
            continue
        orig = ELSEWHERE / r.cid[2:4] / r.cid
        if store.has(r.cid):
            row["how"] = "already in the store"
        elif (orig / "capture.json").exists() and Store(ELSEWHERE).load(r.cid).payload_sha256 == sha:
            shutil.copytree(orig, store.dir_for(r.cid))
            row["how"] = f"original directory copied from {orig.relative_to(HOME)}"
        else:
            write_restored(
                store,
                r.cid,
                line["url"],
                line["t"],
                body,
                content_type(body, r.file),
                dict(
                    restored_from=r.laptop_path,
                    restored_at=now(),
                    decision="D-RS-PAY-01",
                    note="payload restored by sha from the laptop copy (main's sync); the original capture.json and WARC "
                    "were lost, so the original tier, tool, HTTP status and headers are unknown; fetched_at is the "
                    "index line's time",
                ),
            )
            row["how"] = "rebuilt from the synced payload"
        cap = store.load(r.cid)
        row["verify"] = store.verify_problem(cap) or "ok"
        sid = source_for(r.cid, line["url"], by_cid, S)
        row["source_id"] = sid
        row["raw_copy"] = raw_copy_exists(r.cid)
        if row["verify"] == "ok" and not row["raw_copy"]:
            cap_rows.append(export_to_raw_layer(store, cap, ROOT, sid))
            row["raw_exported"] = f"raw/sources/{sid}/captures/{r.cid}/"
        rep.append(row)
    if store.index() != chain:
        raise SystemExit("the index changed during the restore")
    n = append_capture_rows(cap_rows)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rep).to_csv(OUT / "PAY_RESTORE.csv", index=False)
    D = pd.DataFrame(rep)
    print(len(D), "synced;", D.how.value_counts().to_dict(), "verify:", D.verify.value_counts().to_dict(), "raw rows appended:", n)


SCRATCH = data_dir() / "scratch_payloads" / "store"
RETAL_ENV = data_dir() / "retal_v2" / ".env"
BD_CAP = 300  # cap on Bright Data requests for these recaptures


def load_unblock_env() -> None:
    """The Bright Data credentials from the retal_v2 .env (approved for scripts; never printed). Only BRIGHTDATA_* names are read."""
    import os

    if not RETAL_ENV.exists():
        return
    for line in RETAL_ENV.read_text().splitlines():
        k, _, v = line.strip().partition("=")
        if k.startswith("BRIGHTDATA_") and v and k not in os.environ:
            os.environ[k] = v.strip().strip('"').strip("'")


def robots_names_claude(url: str, ua: str) -> bool:
    """Whether the host's robots.txt mentions Claude."""
    from urllib.parse import urlsplit

    import requests

    p = urlsplit(url)
    try:
        r = requests.get(f"{p.scheme}://{p.netloc}/robots.txt", timeout=15, headers={"User-Agent": ua})
        return "claude" in r.text.lower()
    except requests.RequestException:
        return False


def cmd_recapture() -> None:
    """D-RS-PAY-01 2: each lost cid's url re-captured into a scratch store; a good capture (status < 400, not a refusal page, bytes
    different from the lost ones) is written into the worktree store by Store.write (its own cid; the index line appended)."""
    from pipeline.evkit.capture import HttpFetcher, Politeness, Store
    from pipeline.evkit.cli import live_user_agent, load_config, refused
    from pipeline.evkit.unblock import UnblockUnavailable, allowed, unblock_capture

    load_unblock_env()
    cfg = load_config(str(ROOT / "evkit.toml"))
    ua = live_user_agent(cfg)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    scratch, store = Store(SCRATCH), Store(STORE)
    f = HttpFetcher(scratch, ua, Politeness(ua, cfg["default_gap_s"], cfg["host_gaps"]), accept_encoding=cfg.get("accept_encoding"))
    idx = index_lines()
    M = pd.read_csv(SYNC / "manifest.csv", dtype=str, keep_default_na=False)
    lost = [r.cid for r in M.itertuples(index=False) if r.laptop_path == "NOT_FOUND"]
    rep, bd = [], 0
    for cid in lost:
        url, old_sha = idx[cid]["url"], idx[cid]["sha"]
        row = dict(old_cid=cid, url=url, old_t=idx[cid]["t"], new_cid="", tier="", http_status="", bytes="", fetched_at="", robots="", result="", note="")
        override, cap, blocked = "", None, False
        try:
            try:
                cap = f.fetch(url, retries=2)
            except PermissionError:
                if robots_names_claude(url, ua):
                    blocked = True
                    row["note"] = "robots.txt disallows and names Claude: not fetched"
                else:
                    override = "robots.txt does not name Claude (brief: robots binds only if it names Claude)"
                    cap = f.fetch(url, robots_override=override, retries=2)
        except Exception as exc:  # recorded, the unblock tier may still get it
            row["note"] = f"http failed: {type(exc).__name__}: {exc}"[:300]
        bad = cap is None or (cap.http_status or 200) >= 400 or refused(scratch, cap)
        if bad and not blocked and allowed(cfg, url) and bd < BD_CAP:
            bd += 1
            try:
                cap = unblock_capture(f, cfg, url, override or "robots.txt does not name Claude (brief rule)", raw=url.lower().endswith(".pdf"))
            except (UnblockUnavailable, Exception) as exc:
                row["note"] = (row["note"] + f"; unblock failed: {type(exc).__name__}: {exc}")[:500].lstrip("; ")
        if cap is None:
            row["result"] = "not captured"
        else:
            row.update(tier=cap.tier, http_status=cap.http_status, bytes=cap.payload_bytes, fetched_at=cap.fetched_at, robots=cap.robots)
            if (cap.http_status or 200) >= 400 or refused(scratch, cap):
                row["result"] = f"refused or error (HTTP {cap.http_status})"
            elif cap.payload_sha256 == old_sha:
                row["result"] = "identical bytes: the lost payload itself (restore, D-RS-PAY-01 2)"
            else:
                payload = scratch.payload(cap)
                warc = (scratch.root / cap.warc_path).read_bytes()
                new = store.write(cap, payload, warc)
                row["new_cid"] = new.capture_id
                row["result"] = "captured" if not store.verify_problem(new) else "captured, verify FAILED: " + store.verify_problem(new)
        rep.append(row)
        print(cid, row["result"], row["new_cid"], row["note"][:120], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rep).to_csv(OUT / "PAY_RECAPTURE.csv", index=False)
    store.index()
    print("bright data requests:", bd)


def cmd_restore_identical() -> None:
    """D-RS-PAY-01 2: a re-capture whose bytes are the lost payload's is that capture (same content-addressed cid): its scratch
    directory (the new WARC with request and response) is copied into the store with no index line added (the cid's line exists,
    with the original time), verified, and exported to the raw layer."""
    from pipeline.evkit.capture import Store
    from pipeline.evkit.project import export_to_raw_layer

    store, scratch = Store(STORE), Store(SCRATCH)
    chain = store.index()
    R = pd.read_csv(OUT / "PAY_RECAPTURE.csv", dtype=str, keep_default_na=False)
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    S = pd.read_csv(ROOT / "evidence" / "tables" / "sources.csv", dtype=str, keep_default_na=False)
    by_cid = cid_sources(E)
    cap_rows, rep = [], []
    for i, r in R.iterrows():
        if not r.result.startswith("identical bytes"):
            continue
        cid = r.old_cid
        if not store.has(cid):
            shutil.copytree(scratch.dir_for(cid), store.dir_for(cid))
            cap = store.load(cid)
            cap.extra.update(
                decision="D-RS-PAY-01 2",
                note=f"re-fetched {cap.fetched_at}: the bytes are the lost payload's (same sha256),"
                f" so this is the original capture's content; its index line (time {r.old_t}) is unchanged",
            )
            (store.dir_for(cid) / "capture.json").write_text(cap.to_json())
        cap = store.load(cid)
        v = store.verify_problem(cap) or "ok"
        sid = source_for(cid, cap.url, by_cid, S)
        raw = raw_copy_exists(cid)
        if v == "ok" and not raw:
            cap_rows.append(export_to_raw_layer(store, cap, ROOT, sid))
        R.loc[i, "new_cid"] = ""
        R.loc[i, "result"] = f"identical bytes: restored as {cid} (verify {v})"
        rep.append((cid, v, sid))
    if store.index() != chain:
        raise SystemExit("the index changed")
    n = append_capture_rows(cap_rows)
    R.to_csv(OUT / "PAY_RECAPTURE.csv", index=False)
    print(rep, "raw rows appended:", n)


def in_force_citing(E: pd.DataFrame, S: pd.DataFrame, cids: set[str]) -> dict[str, list[str]]:
    """In-force evidence id -> the cids among `cids` it cites (named in any field of the row or of its source rows: the hygiene
    rule)."""
    from pipeline.evkit.value_check import superseded_ids

    gone = superseded_ids(E)
    src = {r.source_id: set(CID.findall("|".join(r))) for r in S.itertuples(index=False)}
    out: dict[str, list[str]] = {}
    for r in E.itertuples(index=False):
        if r.evidence_id in gone:
            continue
        found = set(CID.findall("|".join(r)))
        for sid in [r.source_id, *[x for x in r.source_ids_extra.split(";") if x]]:
            found |= src.get(sid, set())
        hit = sorted(found & cids)
        if hit:
            out[r.evidence_id] = hit
    return out


def values_of(r) -> list[float]:
    """The numeric value, low and high of a row (fields that do not parse are skipped)."""
    import math

    out = []
    for k in ("value", "low", "high"):
        try:
            v = float(r[k])
        except (TypeError, ValueError):
            continue
        if not math.isnan(v):
            out.append(v)
    return out


def locate_row(store, cid: str, r) -> dict:
    """evkit's locator on the capture: the quote's category, the locator's own status, and the value in the quote."""
    import gzip

    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import DECLARED_SCALES, find_quote, value_in_quote

    quote = (r["quote"] or "").strip()
    vals = values_of(r)
    vq = "no value"
    if vals:
        q = " ".join(x for x in (r["quote"], r["quote_en"]) if x)
        fit = next((sc for sc in DECLARED_SCALES if value_in_quote(q, vals, sc).status != "missing"), "")
        vq = f"in quote ({fit})" if fit else "not in quote"
    if not quote or re.fullmatch(r"\[.*\]", quote, re.S):
        return dict(category="no quote", locator_status="", locator_note="", value_in_quote=vq)
    cap = store.load(cid)
    data = store.payload(cap)
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    doc = extract(data, cap.content_type, cap.final_url)
    qm = find_quote(doc, quote)
    cat = qm.status if qm.status in ("exact", "normalised", "fuzzy") else "missing"
    return dict(category=cat, locator_status=qm.status, locator_note=(qm.note or "")[:200], locator=qm.locator or "", value_in_quote=vq)


def claim_from(B, eid: str, **over) -> dict:
    """A superseding claim built from evidence row eid, with the fields given in over."""
    c = B.as_claim(eid)
    c.update(over)
    c["claim_id"] = B.next_id(eid)
    c["supersedes"] = eid
    c["labels_from"] = ""
    return c


def cmd_check() -> None:
    """D-RS-PAY-01 2 and 4: PAY_ROWS.csv, and the superseding claims (capture moved / flagged)."""
    from pipeline.evidence.schema import NO_CAPTURE, PAYLOAD_LOST
    from pipeline.evkit.capture import Store
    from pipeline.restructure.stg_round2 import Builder

    store = Store(STORE)
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    S = pd.read_csv(ROOT / "evidence" / "tables" / "sources.csv", dtype=str, keep_default_na=False)
    miss = pd.read_csv(MISSING, dtype=str, keep_default_na=False)
    R = pd.read_csv(OUT / "PAY_RECAPTURE.csv", dtype=str, keep_default_na=False).set_index("old_cid")
    cites = in_force_citing(E, S, set(miss.cid))
    Ei = E.set_index("evidence_id")
    B = Builder(STORE)
    rows, moved, flagged = [], [], []
    for eid, cl in sorted(cites.items()):
        r = Ei.loc[eid]
        for cid in cl:
            lost = cid in R.index and not store.has(cid)
            new = R.loc[cid, "new_cid"] if lost else ""
            use = new if lost else cid
            how = "lost" if lost else ("re-fetched, identical bytes" if cid in R.index else "restored from the laptop sync")
            rec = dict(
                evidence_id=eid, cid=cid, payload=how, checked_capture=use, grade=r.grade, verification_status=r.verification_status, quote=r.quote[:160]
            )
            if use and store.has(use):
                rec.update(locate_row(store, use, r))
            else:
                rec.update(category="missing", locator_status="no capture (payload lost, not re-captured)", locator_note="", value_in_quote="")
            if not lost:
                action = "kept" if rec["category"] in ("exact", "normalised", "fuzzy", "no quote") else "flag NO_CAPTURE"
            elif rec["category"] in ("exact", "normalised") and not rec["value_in_quote"].startswith("not"):
                action = f"capture moved to {use}"
            else:
                action = "flag PAYLOAD_LOST"
            rec["action"] = action
            rows.append(rec)
    P = pd.DataFrame(rows)
    # a row citing several of the cids: kept when its quote is located in any of them (D-RS-PAY-01a)
    order = ("kept", "capture moved", "flag NO_CAPTURE", "flag PAYLOAD_LOST")
    P["cid_action"] = P.action
    P["action"] = P.groupby("evidence_id").cid_action.transform(lambda a: min(a, key=lambda x: next(i for i, o in enumerate(order) if x.startswith(o))))
    for eid, act in P.groupby("evidence_id").action.first().items():
        lf_note = lambda s: re.sub(r"\bevkit capture (C-[0-9a-f]{16})", r"capture \1", s)
        r = Ei.loc[eid]
        cids = ", ".join(cites[eid])
        if act.startswith("capture moved"):
            new = act.split()[-1]
            c = claim_from(B, eid, capture_id=new)
            c["notes"] = (
                lf_note(c["notes"]) + f" Capture reference moved from {cids} (payload lost: in no store; D-RS-PAY-01 2) to"
                f" {new}, re-captured 2026-12-06: the quote is located there ("
                f"{P[P.evidence_id == eid].category.iloc[0]}) and "
                + (
                    "the row has no value."
                    if P[P.evidence_id == eid].value_in_quote.iloc[0] == "no value"
                    else f"its value is written in the quote ({P[P.evidence_id == eid].value_in_quote.iloc[0]})."
                )
            ).strip()
            moved.append(c)
        elif act.startswith("flag"):
            status = PAYLOAD_LOST if "PAYLOAD_LOST" in act else NO_CAPTURE
            sub = P[P.evidence_id == eid].iloc[0]
            why = (
                f"The payload of capture {cids} is lost (in no store on the mini or the laptop) and "
                + (
                    (
                        f"the re-capture {sub.checked_capture} holds the quote ({sub.locator_status}) but not the row's value"
                        f" verbatim (value / low / high {sub.value_in_quote}: the row's own reading of the quote), so the capture"
                        f" reference is not moved (main's rule: quote AND value verbatim)"
                        if sub.category in ("exact", "normalised")
                        else f"the re-capture {sub.checked_capture} does not hold the quote (evkit locator: {sub.locator_status})"
                    )
                    if sub.checked_capture
                    else "the page could not be re-captured (a bot-challenge page through the http and unblock tiers)"
                )
                if status == PAYLOAD_LOST
                else f"The quote is not located in its restored capture {cids} (evkit locator: {sub.locator_status}"
                + (f"; {sub.locator_note}" if sub.locator_note else "")
                + ")"
            )
            c = claim_from(B, eid, capture_id="", verifier_status=status)
            c["notes"] = (lf_note(c["notes"]) + f" Flagged {status!r}: {why} (D-RS-PAY-01).").strip()
            flagged.append(c)
    OUT.mkdir(parents=True, exist_ok=True)
    P.to_csv(OUT / "PAY_ROWS.csv", index=False)
    CLAIMS.mkdir(parents=True, exist_ok=True)
    for name, cl in (("claims_pay_moved.csv", moved), ("claims_pay_flagged.csv", flagged)):
        pd.DataFrame(cl).to_csv(CLAIMS / name, index=False) if cl else (CLAIMS / name).unlink(missing_ok=True)
    print(
        len(cites),
        "in-force rows;",
        len(P),
        "row x cid;",
        P.category.value_counts().to_dict(),
        P.action.str.split().str[:2].str.join(" ").value_counts().to_dict(),
        f"claims: {len(moved)} moved, {len(flagged)} flagged",
    )


# D-RS-PAY-02 2: the label for the VER-02 (ii) judgement fallback, by the refused rows; and the readings kept unexplained
FALLBACK = {("RC-020-l1",): "basis lost (bot challenge)"}
CONVERSION_ONLY = {"RC-023"}  # FRED DEXCHUS: the CNY/USD rate the rent derivations convert with, not a rent
UNEXPLAINED = {
    "RC-024-l2": "low / high 2.07 / 2.95 are not the quote's 95% CI 2.24-2.72 (kept, widen-only)",
    "RC-005-l2": "low 2.3 is not in the quote's $2.40-$2.60 range (kept, widen-only)",
}


def cmd_basis() -> None:
    """D-RS-PAY-01 5: every derivation the gate now refuses (each evaluated alone, so the list is complete; generate stops at the
    first), the derivations that copy or shift a refused parameter, and the parameters they write. -> PAY_BASIS_LOST.csv"""
    from pipeline.derivations.generate import load, no_capture_gate
    from pipeline.evidence.inforce import reach
    from pipeline.evidence.schema import REFUSED_STATUSES

    rows, der, ctx = load()
    names = rows.groupby("param_id").agg(name=("name", "first"), files=("file", lambda x: ";".join(sorted(set(x)))))
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    flagged_here = set(E[E.collection.eq("RS-PAY") | E.legacy_fields.str.contains('"amended_in": "RS-PAY"', regex=False)].evidence_id)
    gate: dict = {}
    out, refused = [], set()
    for r in der.itertuples(index=False):
        ids = [i for i in r.evidence_ids.split(";") if i]
        try:
            no_capture_gate(r.param_id, ids, ctx, gate)
        except ValueError as exc:
            hit = sorted(
                {j for i in ids for j in reach(i, gate["dep"], gate["step"], gate["memo"]) if ctx.evidence[j]["verification_status"] in REFUSED_STATUSES}
            )
            new = [j for j in hit if j in flagged_here]
            clean = [
                i for i in ids if not any(ctx.evidence[j]["verification_status"] in REFUSED_STATUSES for j in reach(i, gate["dep"], gate["step"], gate["memo"]))
            ]
            refused.add(r.param_id)
            out.append(
                dict(
                    param_id=r.param_id,
                    how="cites",
                    refused_rows=";".join(hit),
                    refused_by_this_lane=";".join(new),
                    cited_ids=r.evidence_ids,
                    unrefused_basis=";".join(clean),
                    fallback_label="" if set(clean) - CONVERSION_ONLY else FALLBACK.get(tuple(hit), "no unrefused basis: label to be ruled"),
                    note=(
                        "its only other cited row is a conversion input (RC-023, the CNY/USD rate): no unrefused basis for the quantity itself"
                        if clean and not set(clean) - CONVERSION_ONLY
                        else ""
                        if not clean
                        else f"an unrefused basis remains ({';'.join(sorted(set(clean) - CONVERSION_ONLY))}) but the refused"
                        " row supplies the high end (inputs r_oct24): re-cite as context or fall back under D-RS-VER-02"
                        " (lane verifypass); not changed here"
                    ),
                    error=str(exc)[:300],
                )
            )
    for r in der.itertuples(index=False):  # D-RS-PAY-02 1: readings kept but unexplained, for the debate list
        ids = [i for i in r.evidence_ids.split(";") if i]
        for eid, why in UNEXPLAINED.items():
            if any(eid in reach(i, gate.get("dep", {}), gate.get("step", {}), gate.setdefault("memo", {})) for i in ids):
                out.append(
                    dict(
                        param_id=r.param_id,
                        how="value reading unexplained",
                        refused_rows="",
                        refused_by_this_lane="",
                        cited_ids=r.evidence_ids,
                        unrefused_basis="",
                        fallback_label="",
                        note=f"{eid}: {why}",
                        error="",
                    )
                )
    changed = True
    while changed:  # copies and shifts of a refused parameter
        changed = False
        for r in der.itertuples(index=False):
            if r.param_id in refused or not r.args:
                continue
            src = json.loads(r.args).get("parameter", "")
            if src in refused:
                refused.add(r.param_id)
                changed = True
                out.append(
                    dict(
                        param_id=r.param_id,
                        how=f"{r.function.split(':')[-1]} of {src}",
                        refused_rows="",
                        refused_by_this_lane="",
                        cited_ids="",
                        unrefused_basis="",
                        fallback_label="",
                        note="",
                        error="",
                    )
                )
    B = pd.DataFrame(
        out, columns=["param_id", "how", "refused_rows", "refused_by_this_lane", "cited_ids", "unrefused_basis", "fallback_label", "note", "error"]
    )
    B = B.join(names, on="param_id")
    B.to_csv(OUT / "PAY_BASIS_LOST.csv", index=False)
    print(B.drop(columns=["error", "cited_ids"]).to_string())


# D-RS-PAY-02 1: the six rows whose quote is exact in the re-capture, their new capture, and the row's reading of its quote
PAY02 = {
    "YM-001-l1": (
        "C-a66ac97fcbd6b5f4",
        "Reading: value 117.5 is the midpoint of the quote's '115K to 120K' wafers per month (low 115, high 120 as written).",
        "",
    ),
    "RC-025-l1": ("C-258f3ca6497a3da4", "Reading: value 35,000 is the midpoint of the quote's '$30,000 to $40,000' (low 30,000, high 40,000 as written).", ""),
    "S0-P-001-l1": (
        "C-25fa87aaee65a768",
        "Reading: value 0 is the quote's 'We are not assuming any Data Center compute revenue from"
        " China in our outlook' (no China data-center revenue in the outlook = 0 USD).",
        "",
    ),
    "RC-021-l1": (
        "C-e4b348b28ae0f70f",
        "Reading: the quote's Chinese number words 四五万 / 五六万 / 八、九万 read as 40,000-50,000 /"
        " 50,000-60,000 / 80,000-90,000 CNY a month: value 55,000 is the midpoint of 五六万 (the normal rent), low 40,000"
        " (四五万, the lowest), high 90,000 (八、九万, with the cabinet).",
        "",
    ),
    "RC-005-l1": (
        "C-abd714b47b81c2af",
        "Reading: value 2.5 is the quote's '$2.50 per hour'; high 2.6 the top of its '$2.40 per hour to $2.60 per hour' range.",
        "low 2.3 is not in the quote (its range starts at $2.40): value reading unexplained, kept (widen-only), for the debate list.",
    ),
    "RC-024-l1": (
        "C-4779f0618b2c7c1a",
        "Reading: value 2.46 is the quote's doubling time '2.46 years'.",
        "low / high 2.07 / 2.95 are not the quote's 95% CI '2.24 to 2.72 years' (the wider range covers the CI, so it is"
        " not contradicted): value reading unexplained, kept (widen-only), for the debate list.",
    ),
}


def cmd_pay02() -> None:
    """D-RS-PAY-02 1: claims moving the six rows' capture reference to their re-capture (status 'unverified', values unchanged)."""
    from pipeline.restructure.stg_round2 import Builder

    B = Builder(STORE)
    out = []
    for eid, (cid, reading, unexplained) in PAY02.items():
        c = B.as_claim(eid)
        notes = re.sub(r"\s*Verification status of \S+: unverified: payload lost\.", "", c["notes"])
        notes = re.sub(r"\s*Flagged 'unverified: payload lost': .*?\(D-RS-PAY-01\)\.", "", notes, flags=re.S)
        c.update(claim_id=B.next_id(eid.rsplit("-l", 1)[0]), supersedes=eid, labels_from="", capture_id=cid, verifier_status="unverified")
        c["notes"] = (
            notes + f" Capture reference moved to {cid} (re-captured 2026-12-06; the quote is located there exactly);"
            f" the 'payload lost' flag of {eid} is lifted under D-RS-VER-02 as applied by D-RS-PAY-02 (main upheld 22:55)."
            f" {reading}" + (f" {unexplained}" if unexplained else "")
        ).strip()
        out.append(c)
    CLAIMS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out).to_csv(CLAIMS / "claims_pay02_moved.csv", index=False)
    print([c["claim_id"] for c in out])


def main() -> None:
    """Dispatch the subcommand."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["restore", "recapture", "restore-identical", "check", "basis", "pay02"])
    a = ap.parse_args()
    {
        "restore": cmd_restore,
        "recapture": cmd_recapture,
        "check": cmd_check,
        "restore-identical": cmd_restore_identical,
        "basis": cmd_basis,
        "pay02": cmd_pay02,
    }[a.cmd]()


if __name__ == "__main__":
    main()
