"""Staged claims, second pass (D-RS-STG-02): rulings 6(1)-6(3) and 7, and the second-model check's SG-F02..F05 / SG-U01..U05, as superseding and
new evidence rows for pipeline.evidence.ingest.

Every change to an ingested row is ONE superseding row (<id>-l1, or the next free -lN) carrying all of that row's changes; new rows
are the Korea Customs cell rows (QS-HBM-Cnn), the TWD/USD rows (QS-FX-nnn) and the US$ row of CoAsia's excess (QS-HBM-019d).
Writes
  evidence/provenance/restructure/STG/claims_qs_r2.csv       the rows to ingest (template columns + capture_id)
  validation/restructure/stgingest/STG_R2_ROWS.csv           one line per row built: what it supersedes and why
  validation/restructure/stgingest/STG_HANDATTACH.csv        the scripted check of each locator-failed row (item 3e)
  validation/restructure/stgingest/STG_LOCAL_PDFS_R2.csv     the local-PDF import and each citing row's re-verification (3a)
  validation/restructure/stgingest/STG_EMPTY_CAPTURES.csv    the empty UN Comtrade responses in the store (SG-U04)
Imports the local PDFs into the store given (external captures of local files); reads the FRED DEXTAUS capture
(taken by evkit's HttpFetcher, C-a5661676c5ff41c6). Nothing here writes the evidence tables: the ingest does.

Usage: python -m pipeline.restructure.stg_round2 --store DIR
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import statistics
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from pipeline.evidence.schema import NO_CAPTURE
from pipeline.restructure.stg_ingest import COMMS, TEMPLATE, json_quote
from pipeline.paths import worktrees_dir

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "stgingest"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_r2.csv"
INTEGRATION_STORE = worktrees_dir() / "integration" / "evidence" / "evkit" / "store"
FLAG = "UNVERIFIED (D-RS-STG-01a):"
FRED_CID = "C-a5661676c5ff41c6"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXTAUS&cosd=2024-01-01&coed=2025-12-31"
KCS_URL = "https://tradedata.go.kr/cts/hmpg/retrieveTrade.do"
CONTRA = "QS-HBM-008;QS-HBM-009;QS-HBM-010;QS-HBM-011;QS-HBM-013"

SOURCE_TYPE_R2 = {  # D-RS-STG-02 3(b)
    "QS-USS-023": "news (relay)",
    "QS-USS-026": "government document",
    "QS-CAL-024": "CV / self-published",
    "QS-CAL-025": "CV / self-published",
    "QS-SP-004": "CV / self-published",
    "QS-CAL-035": "academic",
    "QS-FR-036": "academic",
    "QS-FR-021": "company presentation",
    "QS-SP-020": "aggregator profile",
    "QS-SP-030": "tariff database",
}
GRADE_R2 = {  # D-RS-STG-02 1, 7: (grade, reason)
    "RHBM2-004": ("C", "11.4M cumulative: untestable (main's ruling 6(1))"),
    "RHBM2-005": ("C", "13M: a SemiAnalysis China volume (main's ruling 6(1); D-RS-STG-01b 3)"),
    "RHBM2-006": ("C", "13M -> 1.6M 910C (main's ruling 6(1))"),
    "RHBM2-010": ("C", "Epoch's relay of the 13M, one independence group with SemiAnalysis (main's ruling 6(1))"),
    "QS-SEMI-010": ("C", "a figure derived from SemiAnalysis's yield table (D-RS-STG-01b 3(i); SG-U01)"),
    "QS-USS-001": ("C", "cts_dependent: an output of CTS's December model, as QS-USS-002 (SG-U02)"),
    "QS-USS-003": ("C", "cts_dependent: an output of CTS's December model, as QS-USS-002 (SG-U02)"),
    "QS-USS-004": ("C", "cts_dependent: an output of CTS's December model, as QS-USS-002 (SG-U02)"),
    "QS-USS-006": ("C", "cts_dependent: an output of CTS's December model, as QS-USS-002 (SG-U02)"),
}
VENDOR_R2 = {
    "QS-FR-019": "thesis written with ASML on ASML machines (Lamghari-Idrissi)",
    "QS-FR-020": "thesis written with ASML on ASML machines (Lamghari-Idrissi)",
    "QS-FR-029": "thesis written at ASML on ASML machines (Tajerian)",
}
NOTE_R2 = {
    "QS-USS-008": "Independence group: SemiAnalysis + Epoch-Huawei (one source; D-RS-STG-01b 3; SG-U02).",
    "QS-USS-009": "Independence group: SemiAnalysis + Epoch-Huawei (one source; D-RS-STG-01b 3; SG-U02).",
    "QS-USS-010": "Independence group: SemiAnalysis + Epoch-Huawei (one source; D-RS-STG-01b 3; SG-U02).",
    "QS-USS-014": "The >1 GW it relays from SemiAnalysis is facility power, not chips: not used (D-RS-STG-01e; SG-U02).",
}
PAGE_R2 = {  # D-RS-STG-02 3(d): existing row -> (STG id, the staged locator)
    "PT-CTS-101": "STG-CTS-002",
    "RSCN-006": "STG-DR-029",
    "FADE-207-02": "STG-DR-029",
    "FADE-208-02": "STG-PM-018",
    "FADE-208-02-f1": "STG-PM-018",
    "FADE-208-03": "STG-PM-019",
    "FADE-208-03-f1": "STG-PM-019",
    "FADE-208-05": "STG-PM-021",
    "FADE-208-05-f1": "STG-PM-021",
    "RHBM2-004": "STG-SEMI-013",
    "RT20a-001": "STG-SEMI-019",
}
# Korea Customs cells the HBM derivations sum (D-RS-STG-02 2): (file, hsSgn, country, period)
HS6 = "data/kcs_tradedata/kor_exp_CN_HK_TW_hs6_854231_32_39_monthly_{y}.json"
HS10 = "data/kcs_tradedata/kor_exp_CN_HK_TW_hs10_854232_monthly_{y}.json"
CN, HK, TW = "중국", "홍콩", "대만"
CELLS = (
    [(HS6, "854232", c, p) for p in ("2023.10", "2023.11", "2024.07", "2024.08", "2024.09", "2024.10") for c in (CN, HK)]
    + [(HS6, "854232", TW, p) for p in ("2023.10", "2023.11", "2023.12", "2024.10", "2024.11", "2024.12")]
    + [(HS10, "8542323000", TW, p) for p in ("2023.10", "2023.11", "2023.12", "2024.10", "2024.11", "2024.12")]
)
EXISTING_CELLS = {
    ("854232", CN, "2024.12"): "QS-HBM-002",
    ("854232", HK, "2024.12"): "QS-HBM-003",
    ("854232", CN, "2024.11"): "QS-HBM-004",
    ("854232", HK, "2024.11"): "QS-HBM-005",
    ("854232", CN, "2023.12"): "QS-HBM-006",
    ("854232", HK, "2023.12"): "QS-HBM-007",
}
NAME = {CN: "CN", HK: "HK", TW: "TW"}


def norm(s: str) -> str:
    """Text normalised for matching (NFKC, casefold, single spaces)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s or "").casefold()).strip()


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def numbers(text: str) -> set[float]:
    """The number tokens of a text, read as numbers (a thousands comma dropped): '72,000' -> 72000.0, '26.2' -> 26.2."""
    out = set()
    for m in NUMBER.findall(text):
        try:
            out.add(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def _unbracket(quote: str) -> str:
    """D-RS-STG-02d 1: a [bracket] holding letters or digits is read as text (its numbers count); one holding neither (an editor's
    mark such as [€]) is dropped."""
    return re.sub(r"\[([^\]]*)\]", lambda m: f" {m.group(1)} " if re.search(r"\w", m.group(1)) else " ", quote)


# a token that IS a number: an optional currency mark (or the letter e a PDF gives for €) before it, a leading minus, digits with
# , or . separators, and an optional %, x or short unit suffix after (D-RS-STG-02f 2)
NUM_TOKEN = re.compile(r"^[(\[\"'“]*(?:[e€$£¥]|us\$)?([-−–]?\d+(?:[.,]\d+)*)(?:%|x|k|m|bn|nm|pm|mm|h)?[)\]\"'”.,;:]*$")
NUM_GAP = 1  # a number stands next to the quote token before it (at most 1 text token between)
WORD_GAP = 25  # word tokens may be separated by a column break or a line of another column (PDF layout)
SPAN = (3, 30)  # the whole match within 3 x the quote's tokens + 30 text tokens


def _tokens(text: str) -> list[str]:
    t = re.sub(r"(\w)- (\w)", r"\1\2", norm(text))
    return re.sub(r"(?<=[a-z]):(?=[a-z])", ": ", t.replace(" / ", " ")).split()  # 'mmo:measured' (a label run into a word)


def _num(tok: str) -> float | None:
    m = NUM_TOKEN.match(tok)
    if not m:
        return None
    try:
        return float(m.group(1).replace("−", "-").replace("–", "-").replace(",", ""))
    except ValueError:
        return None


def _word(tok: str) -> str:
    return tok.strip(".,;:()[]'\"“”")


def _same(q: str, t: str) -> bool:
    qn = _num(q)
    if qn is not None:
        return _num(t) == qn  # numbers whole, sign read
    if any(ch.isdigit() for ch in q):
        return _word(q) == _word(t)  # a model name or code (nxt:2000i): the whole token
    a, b = _word(q), _word(t)
    return bool(a) and (a == b or (len(a) >= 4 and (b.startswith(a) or a.startswith(b) and len(b) >= 4)))


def token_check(texts: list[tuple[str, str]], quote: str) -> tuple[bool, str]:
    """The quote's tokens found in order in one text (a page, a sheet, the raw HTML), within SPAN of the first (the sentence(s)
    the quote's words locate in, with a margin; D-RS-STG-02f 2). A number token and its neighbours stand together (NUM_GAP);
    word tokens may be WORD_GAP apart (a PDF column break or another column's line). Number tokens match as whole numbers
    (a currency mark before and %, x or a unit after allowed; a leading minus read; a number followed by a bare 3-digit
    group the quote does not have, '72 000', is not read as 72), so '150' never
    matches inside '2150', '1500' or 'nxt:2000i'. [Brackets] with letters or digits are read as text, an editor's mark such as
    [€] is dropped (D-RS-STG-02d 1). (passed, where). A recorded check, not a gate."""
    q = [x for x in _tokens(_unbracket(quote)) if _word(x) or _num(x) is not None]
    if not q:
        return False, ""
    for where, text in texts:
        t = _tokens(text)

        def split_number(j: int, k: int) -> bool:
            """t[j] is a number followed by a bare 3-digit group the quote does not have next ('72 000' read as 72)."""
            return (
                _num(t[j]) is not None  # noqa: B023 (called within the same iteration)
                and j + 1 < len(t)  # noqa: B023 (called within the same iteration)
                and re.fullmatch(r"\d{3}[.,;:)]*", t[j + 1]) is not None  # noqa: B023 (called within the same iteration)
                and not (k + 1 < len(q) and _same(q[k + 1], t[j + 1]))  # noqa: B023 (called within the same iteration)
            )

        for s0 in range(len(t)):
            if not _same(q[0], t[s0]) or split_number(s0, 0):
                continue
            at, ok = s0, True
            for n, k in enumerate(q[1:], start=1):
                tight = _num(k) is not None or _num(q[n - 1]) is not None  # a number and its neighbours stand together
                gap = NUM_GAP if tight else WORD_GAP
                nxt = next(
                    (j for j in range(at + 1, min(len(t), at + 2 + gap, s0 + SPAN[0] * len(q) + SPAN[1])) if _same(k, t[j]) and not split_number(j, n)), None
                )
                if nxt is None:
                    ok = False
                    break
                at = nxt
            if ok:
                return True, where
    return False, ""


class Builder:
    """Builds superseding and new claims against the evidence table and a capture store."""

    def __init__(self, store_root: Path):
        from pipeline.evkit.capture import Store
        from pipeline.evkit.value_check import superseded_ids

        self.store = Store(store_root)
        self.E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
        self.gone = superseded_ids(self.E)
        self.Ei = self.E.set_index("evidence_id")
        self.ids = set(self.E.evidence_id)
        self.rows: list[dict] = []
        self.report: list[dict] = []
        self.changes: dict[str, dict] = {}  # target id -> {fields, notes, why}
        self.taken: set[str] = set()

    # ---- an existing row as an ingest input row
    def as_claim(self, eid: str) -> dict:
        r = self.Ei.loc[eid]
        lf = json.loads(r.legacy_fields) if r.legacy_fields else {}
        c = {k: "" for k in TEMPLATE}
        c.update(
            claim_id=eid,
            quantity=r.quantity,
            item=r["item"],
            value=r.value,
            low=r.low,
            high=r.high,
            unit=r.unit_text,
            uncertainty_type=r.uncertainty_type,
            as_of=r.as_of,
            source_title=r.source_title,
            url=r.url,
            date=lf.get("date", ""),
            page_or_figure=r.locator,
            quote=r.quote,
            quote_en=r.quote_en,
            source_type=r.source_type,
            provenance=r.provenance,
            grade=r.grade,
            derivation=r.derivation,
            depends_on=r.depends_on,
            verifier_status=r.verification_status,
            verifier_notes=r.verifier_notes,
            notes=re.sub(r"^supersedes [^.]+\. ", "", r.notes),
        )
        c["capture_id"] = lf.get("capture_id", "")
        # the ingest's verifier_status vocabulary: verified/upheld -> accepted; a status it has no word for is kept in the notes
        vs = r.verification_status
        c["verifier_status"] = {
            "verified": "accepted",
            "upheld": "upheld",
            "corrected": "corrected",
            "rejected": "rejected",
            "unverified": "unverified",
            NO_CAPTURE: NO_CAPTURE,
        }.get(vs, "unverified")
        if vs not in ("verified", "upheld", "corrected", "rejected", "unverified", NO_CAPTURE, ""):
            c["notes"] = (c["notes"] + f" Verification status of {eid}: {vs}.").strip()
        # depends_on as stored includes the row it superseded; the new row supersedes this one instead
        sup = lf.get("supersedes", "")
        if sup:
            c["depends_on"] = ";".join(d for d in c["depends_on"].split(";") if d and d != sup)
        return c

    def next_id(self, eid: str) -> str:
        n = 1
        while f"{eid}-l{n}" in self.ids or f"{eid}-l{n}" in self.taken:
            n += 1
        self.taken.add(f"{eid}-l{n}")
        return f"{eid}-l{n}"

    def change(self, eid: str, why: str, note: str = "", **fields):
        if eid not in self.Ei.index:
            raise KeyError(eid)
        if eid in self.gone:
            raise ValueError(f"{eid} is already superseded")
        c = self.changes.setdefault(eid, dict(fields={}, notes=[], why=[]))
        c["fields"].update(fields)
        if note:
            c["notes"].append(note)
        c["why"].append(why)

    def ensure_capture(self, cid: str) -> bool:
        if not cid:
            return False
        if self.store.has(cid):
            return True
        src = INTEGRATION_STORE / cid[2:4] / cid
        if (src / "capture.json").exists():
            d = self.store.dir_for(cid)
            if d.exists():
                shutil.rmtree(d)
            shutil.copytree(src, d)
            return True
        return False

    def texts(self, cid: str) -> list[tuple[str, str]]:
        from pipeline.evkit.extract import extract

        cap = self.store.load(cid)
        data = self.store.payload(cap)
        if data[:2] == b"\x1f\x8b":  # a gzip payload (D-RS-STG-02b 4): read decompressed
            import gzip

            data = gzip.decompress(data)
        d = extract(data, cap.content_type, cap.final_url)
        out = [(s.locator or f"segment {i}", s.text) for i, s in enumerate(d.segments)]
        if "html" in (cap.content_type or ""):
            out.append(("raw HTML (tags and meta included)", data.decode("utf-8", "ignore")))
        if cap.payload_path.endswith((".xls", ".xlsx")):
            try:
                for sheet, df in pd.read_excel(self.store.root / cap.payload_path, sheet_name=None, header=None, dtype=str).items():
                    for i, row in df.fillna("").iterrows():
                        out.append((f"sheet {sheet} row {i + 1}", " ".join(str(x) for x in row if str(x).strip())))
            except Exception as exc:  # recorded: the check then rests on evkit's text only
                out.append((f"spreadsheet not read: {exc}", ""))
        return out

    def locate(self, cid: str, quote: str) -> str:
        from pipeline.evkit.extract import extract
        from pipeline.evkit.locate import find_quote

        cap = self.store.load(cid)
        prob = self.store.verify_problem(cap)
        if prob:
            return "capture not intact: " + prob
        qm = find_quote(extract(self.store.payload(cap), cap.content_type, cap.final_url), quote)
        return "" if qm.status in ("exact", "normalised", "fuzzy") else qm.status + (f": {qm.note}" if qm.note else "")


def main() -> None:
    """Write the superseding rows for D-RS-STG-02."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    B = Builder(Path(a.store))
    E, Ei = B.E, B.Ei
    from pipeline.evkit.capture import external_capture

    # ---- 1. ruling 6(1): grades; RHBM2-020 split in two
    for eid, (g, why) in GRADE_R2.items():
        B.change(eid, f"grade {Ei.loc[eid, 'grade']} -> {g}", f"Grade {Ei.loc[eid, 'grade']} -> {g}: {why} (D-RS-STG-02).", grade=g)
        if eid.startswith("QS-USS-"):
            B.changes[eid]["notes"].append("cts_dependent: rests on CTS's December model, not an observation.")
    # ---- 3(d): the 11 page-only superseding rows (those already superseded get theirs through the in-force row)
    S = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted((COMMS / "claims_staged").glob("claims_*.csv"))])
    Si = S.set_index("claim_id")
    page_skipped = []
    for eid, stg in PAGE_R2.items():
        if eid in B.gone:
            page_skipped.append(eid)
            continue
        B.change(
            eid,
            f"locator from {stg}",
            f"Locator from Quinn's {stg} (D-RS-STG-02 3(d)); was '{Ei.loc[eid, 'locator']}'.",
            page_or_figure=Si.loc[stg, "page_or_figure"],
        )
    # ---- 3(b) source types; 6 vendor; 7 notes
    for eid, st in SOURCE_TYPE_R2.items():
        B.change(eid, f"source_type -> {st}", f"Source type '{Ei.loc[eid, 'source_type']}' -> '{st}' (D-RS-STG-02 3(b)).", source_type=st)
    B.changes["QS-USS-023"]["notes"].append("A relay: grade capped at C (it is C).")
    for eid, who in VENDOR_R2.items():
        B.change(eid, "provenance -> vendor", f"Provenance {Ei.loc[eid, 'provenance']} -> vendor: {who} (D-RS-STG-02 6; SG-F04).", provenance="vendor")
    for eid, n in NOTE_R2.items():
        B.change(eid, "note", n)

    # ---- 3(a) local PDFs: import, then re-verify the rows citing them
    L = pd.read_csv(OUT / "STG_LOCAL_PDFS.csv", dtype=str, keep_default_na=False)
    flagged = E[(E.collection == "QS") & E.notes.str.startswith(FLAG) & ~E.evidence_id.isin(B.gone)]
    lp_log, verified_now = [], {}
    for r in L.itertuples():
        if not r.row_ids:
            lp_log.append(dict(file=r.file, sha256=r.sha256, capture_id="", status="not imported: no row cites it", row="", result=""))
            continue
        p = COMMS / r.file
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        retrieved = datetime.fromtimestamp(p.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        from pipeline.evkit.capture import capture_id_for, normalise_url

        have = capture_id_for(normalise_url(r.url), sha)
        cap = (
            B.store.load(have)
            if B.store.has(have)
            else external_capture(
                B.store,
                p,
                r.url,
                sha,
                retrieved,
                "local file supplied by Quinn",
                note="Quinn's local PDF (no capture manifest), D-RS-STG-02 3(a)",
                content_type="application/pdf",
                extra=dict(private=True, sha256_computed_at_import=True, retrieved_is_file_mtime=True, original_filename=r.file),
            )
        )
        stg_ids = r.row_ids.split(";")
        for fr in flagged[flagged.legacy_fields.map(lambda x: json.loads(x).get("stg_id", "") in stg_ids)].itertuples():  # noqa: B023 (called within the same iteration)
            st = B.locate(cap.capture_id, fr.quote)
            ok, where = (True, "evkit locator") if not st else token_check(B.texts(cap.capture_id), fr.quote)
            lp_log.append(
                dict(
                    file=r.file,
                    sha256=sha,
                    capture_id=cap.capture_id,
                    status="imported",
                    row=fr.evidence_id,
                    result="located" if not st else st,
                    token_check="" if not st else ("PASS" if ok else "FAIL"),
                    where=where,
                    verified="yes" if ok else "no",
                )
            )
            if ok:
                verified_now[fr.evidence_id] = (cap.capture_id, f"Quinn's local PDF {r.file} ({where})", not st)
    pd.DataFrame(lp_log).to_csv(OUT / "STG_LOCAL_PDFS_R2.csv", index=False)

    # ---- 3(e) hand-attach: the rows evkit's locator could not place
    U = pd.read_csv(OUT / "STG_UNATTACHED.csv", dtype=str, keep_default_na=False)
    RU = pd.read_csv(OUT / "STG_ROWS_USSITE.csv", dtype=str, keep_default_na=False)
    targets = [(x.house_id, x.capture_file) for x in U.itertuples()] + [(x.house_id, x.capture_file) for x in RU[RU.capture_unattached != ""].itertuples()]
    capfile = {}
    for f in ("STG_CAPTURES.csv", "STG_CAPTURES_USSITE.csv"):
        for x in pd.read_csv(OUT / f, dtype=str, keep_default_na=False).itertuples():
            if x.capture_id:
                capfile[x.file] = x.capture_id
    ha = []
    flagged_ids = set(flagged.evidence_id)
    for hid, cf in targets:
        for eid in hid.split(";"):
            if eid in B.gone or eid not in flagged_ids:
                ha.append(
                    dict(row=eid, capture_file=cf, attached="not needed", reason="not flagged: in force with a capture already (D-RS-STG-01a), or superseded")
                )
                continue
            q = Ei.loc[eid, "quote"]
            cid = capfile.get(cf, "")
            if not cid or not B.ensure_capture(cid):
                ha.append(
                    dict(
                        row=eid,
                        capture_file=cf,
                        capture_id=cid,
                        evkit_locator="",
                        token_check="FAIL",
                        where="",
                        attached="no",
                        reason="capture not in the store",
                    )
                )
                continue
            st = B.locate(cid, q)
            ok, where = (True, "evkit locator") if not st else token_check(B.texts(cid), q)
            sheet_unread = any(w.startswith("spreadsheet not read") for w, _ in B.texts(cid)) if not ok else False
            reason = (
                ""
                if ok
                else (
                    "an image: no text to check"
                    if cf.endswith((".png", ".jpg"))
                    else "an .xls the environment cannot read (no xlrd): not checked"
                    if sheet_unread
                    else "the quote's tokens are not all found in order, within a window, in one page / sheet row / the raw HTML"
                )
            )
            ha.append(
                dict(
                    row=eid,
                    capture_file=cf,
                    capture_id=cid,
                    evkit_locator=st or "located",
                    token_check="PASS" if ok else "FAIL",
                    where=where,
                    attached="yes" if ok else "no",
                    reason=reason,
                )
            )
            if ok:
                verified_now[eid] = (cid, f"Quinn's capture {cf}" + ("" if not st else f", attached by hand after the scripted check ({where})"), not st)
    pd.DataFrame(ha).to_csv(OUT / "STG_HANDATTACH.csv", index=False)

    # ---- 5. the flag: verified rows get their capture; the rest get verification_status NO_CAPTURE
    for fr in flagged.itertuples():
        rest = fr.notes[len(FLAG) :].strip()
        rest = re.sub(r"^.*?cannot move values\.\s*", "", rest, count=1)
        if fr.evidence_id in verified_now:
            cid, how, by_locator = verified_now[fr.evidence_id]
            if by_locator:
                B.change(
                    fr.evidence_id,
                    "capture attached",
                    f"Verified: the quote is in {how}, evkit capture {cid} (D-RS-STG-02 3).",
                    capture_id=cid,
                    notes_base=rest,
                )
            else:  # the ingest's gate (evkit's locator) is not weakened: the capture goes in its own column, kept in legacy_fields
                B.change(
                    fr.evidence_id,
                    "capture attached by hand",
                    f"Verified by hand: the quote is in {how}, capture {cid} (column capture_id_hand_attached, not the gated capture_id); evkit's locator did not place it, the scripted"
                    " check did (STG_HANDATTACH / STG_LOCAL_PDFS_R2; D-RS-STG-02 3(e)).",
                    capture_id_hand_attached=cid,
                    capture_id="",
                    notes_base=rest,
                )
        else:
            B.change(
                fr.evidence_id,
                "flag machine-readable",
                "Unverified: no capture of its source in which the quote was located"
                " (evkit's locator, then the scripted check of D-RS-STG-02 3(e)); see STG_HANDATTACH / STG_LOCAL_PDFS_R2 (D-RS-STG-02 5).",
                verifier_status=NO_CAPTURE,
                notes_base=fr.notes,
            )

    # ---- 4. TWD/USD from the captured FRED DEXTAUS series (Fed H.10)
    B.ensure_capture(FRED_CID)
    fred = list(csv.reader(B.store.payload(B.store.load(FRED_CID)).decode().splitlines()))[1:]
    obs = [(d, float(v)) for d, v in fred if v.strip() not in ("", ".")]

    def mean(a0: str, a1: str) -> tuple[float, int, str, str]:
        x = [(d, v) for d, v in obs if a0 <= d <= a1]
        return round(statistics.fmean(v for _, v in x), 4), len(x), x[0][0], x[-1][0]

    first = obs[0]  # the quote is the header and the first observation (a bare data line is too thin for the locator)
    raw_line = "\n".join(B.store.payload(B.store.load(FRED_CID)).decode().splitlines()[:2])
    stub = {k: "" for k in TEMPLATE}
    fx = [
        dict(
            stub,
            claim_id="QS-FX-001",
            quantity="TWD per USD, Fed H.10 noon buying rate in New York (FRED DEXTAUS), daily: first observation of the captured series",
            item="fx.twd_per_usd.daily",
            value=str(first[1]),
            unit="TWD per USD",
            uncertainty_type="point",
            as_of=first[0],
            source_title="Board of Governors of the Federal Reserve System, H.10 Foreign Exchange Rates, via FRED series DEXTAUS",
            url=FRED_URL,
            date="2026-12-06",
            page_or_figure=f"CSV header and row {first[0]}",
            quote=raw_line,
            source_type="official statistics",
            provenance="official",
            grade="A",
            verifier_status="unverified",
            notes="The series the period means below are computed from (D-RS-STG-02 4: ruling 7).",
            capture_id=FRED_CID,
        )
    ]
    m17, n17, a17, b17 = mean("2025-01-01", "2025-06-30")
    m19, n19, a19, b19 = mean("2025-01-01", "2025-04-30")
    for cid_, m, n, a0, a1, lab in (("QS-FX-002", m17, n17, a17, b17, "Jan-Jun 2025"), ("QS-FX-003", m19, n19, a19, b19, "Jan-Apr 2025")):
        fx.append(
            dict(
                stub,
                claim_id=cid_,
                quantity=f"TWD per USD, mean of the H.10 daily noon buying rates, {lab}",
                item=f"fx.twd_per_usd.mean.{a0[:7]}_{a1[:7]}",
                value=str(m),
                unit="TWD per USD",
                uncertainty_type="point",
                as_of=lab,
                source_title="Computed from FRED DEXTAUS (Fed H.10)",
                date="2026-12-06",
                source_type="official statistics",
                provenance="official",
                grade="A",
                depends_on="QS-FX-001",
                derivation=f"Mean of the {n} daily observations {a0}..{a1} in evkit capture {FRED_CID} (FRED DEXTAUS CSV) = {m}.",
                verifier_status="unverified",
                notes="For the US$ values of QS-HBM-017 and QS-HBM-019d (D-RS-STG-02 4).",
                capture_id="",
            )
        )

    # ---- 2. Korea Customs cell rows, and the HBM derivations' labels and depends_on (SG-F03)
    capby = {}
    for x in pd.read_csv(OUT / "STG_CAPTURES_HBM.csv", dtype=str, keep_default_na=False).itertuples():
        if x.capture_id:
            capby[x.file] = x.capture_id
    from pipeline.evkit.extract import extract

    cells, cell_id = [], dict(EXISTING_CELLS)
    for n, (tmpl, hs, cty, per) in enumerate(CELLS, 1):
        f = tmpl.format(y=per[:4])
        cid = capby[f]
        cap = B.store.load(cid)
        data = B.store.payload(cap)
        rec = next(r for r in json.loads(data)["items"] if r.get("hsSgn") == hs and r.get("cntyNm") == cty and r.get("priodTitle") == per)
        raw = f'"hsSgn":"{hs}","cntyNm":"{cty}"...,"priodTitle":"{per}","expTtwg":"{rec["expTtwg"].strip()}","expUsdAmt":"{rec["expUsdAmt"].strip()}"'
        text = "\n".join(s.text for s in extract(data, cap.content_type, cap.final_url).segments)
        q = json_quote(data, raw, text)
        usd = int(rec["expUsdAmt"].strip().replace(",", "")) * 1000
        eid = f"QS-HBM-C{n:02d}"
        cell_id[(hs, cty, per)] = eid
        cells.append(
            dict(
                stub,
                claim_id=eid,
                quantity=f"Korea exports of HS {hs} {'(MCP) ' if len(hs) == 10 else ''}to {NAME[cty]}, {per}",
                item=f"kcs.exp.{hs}.{NAME[cty]}.{per}",
                value=str(usd),
                unit="USD",
                uncertainty_type="point",
                as_of=per,
                source_title="Korea Customs Service, trade statistics (tradedata.go.kr), exports by HS code and country, monthly",
                url=KCS_URL,
                date="2026-12-06",
                page_or_figure=f"{f} (record {hs} {NAME[cty]} {per})",
                quote=q,
                source_type="customs statistics",
                provenance="official",
                grade="A",
                verifier_status="unverified",
                notes=(
                    "Acceptance-date basis; the source states thousand USD. Quote in evkit's flattened JSON form."
                    " A cell the HBM derivations sum (D-RS-STG-02 2; SG-F03)."
                ),
                capture_id=cid,
            )
        )
    cn_hk = lambda pers: [cell_id[("854232", c, p)] for p in pers for c in (CN, HK)]
    d008 = ";".join(cn_hk(["2024.10", "2024.11", "2024.12", "2024.07", "2024.08", "2024.09", "2023.10", "2023.11", "2023.12"]))
    d012 = ";".join(
        [cell_id[("854232", TW, p)] for p in ("2023.10", "2023.11", "2023.12", "2024.10", "2024.11", "2024.12")]
        + [cell_id[("8542323000", TW, p)] for p in ("2023.10", "2023.11", "2023.12", "2024.10", "2024.11", "2024.12")]
    )
    lab = dict(provenance="official", source_type="customs statistics")
    B.change(
        "QS-HBM-008",
        "labels; depends_on the cells",
        "Provenance and source type: a sum of Korea Customs cells (SG-F03); the full-year totals in the derivation are from the same captured files, not rows.",
        depends_on=d008,
        **lab,
    )
    B.change("QS-HBM-012", "labels; depends_on the cells", "Provenance and source type: a sum of Korea Customs cells (SG-F03).", depends_on=d012, **lab)
    B.change(
        "QS-HBM-009",
        "labels",
        "Provenance and source type: a seasonal adjustment of Korea Customs cells (SG-F03); the 2025 Dec / Nov ratio is from the 2025 file (not rows).",
        **lab,
    )
    B.change("QS-HBM-010", "labels", "Provenance and source type: Korea Customs cells over the claimed 7M (SG-F03).", **lab)
    m17_usd = round(6764e6 / m17)
    B.change(
        "QS-HBM-017",
        "labels; US$ via QS-FX-002",
        f"US$ value (D-RS-STG-02 4): 6,764M TWD / {m17} TWD per USD (QS-FX-002) = US${m17_usd / 1e6:,.1f}M; the author's 32.5 is"
        " dropped. Stacks if all of it were HBM2E at QS-HBM-J01's $120-320: "
        f"{m17_usd / 320 / 1e6:.2f}-{m17_usd / 120 / 1e6:.2f}M (an upper bound).",
        value=str(m17_usd),
        unit="USD",
        provenance="official",
        source_type="company filing (exchange announcement)",
        derivation=(
            f"2024 MP avg = 7,255/4 = 1,814M TWD a quarter; excess = (6,581-1,814)+(3,811-1,814) = 6,764M TWD;"
            f" / {m17} TWD per USD (QS-FX-002, mean of H.10 daily rates Jan-Jun 2025) = US${m17_usd:,}."
        ),
        depends_on="QS-HBM-015;QS-HBM-J01;QS-FX-002",
    )
    m19_usd = round(8016203e3 / m19)
    extra = [
        dict(
            stub,
            claim_id="QS-HBM-019d",
            quantity="CoAsia Electronics (8096) excess revenue Jan-Apr 2025 over Jan-Apr 2024, US$",
            item="coasia.excess_revenue.2025jan_apr.usd",
            value=str(m19_usd),
            unit="USD",
            uncertainty_type="derived",
            as_of="2025-01..04",
            source_title="Computed from TPEx monthly revenue (MOPS) and FRED DEXTAUS",
            date="2026-12-06",
            source_type="company filing (exchange announcement)",
            provenance="official",
            grade="A",
            derivation=(
                f"(4,871,428-2,440,564)+(4,794,429-2,419,516)+(4,861,049-2,480,248)+(3,590,208-2,760,583) = 8,016,203k TWD"
                f" (QS-HBM-019 and the MOPS monthly-revenue captures) / {m19} TWD per USD (QS-FX-003) = US${m19_usd:,}."
            ),
            depends_on="QS-HBM-019;QS-FX-003",
            verifier_status="unverified",
            notes="The US$ value QS-HBM-019's note gave at the author's 32.5 (D-RS-STG-02 4). Not additive with Faraday.",
            capture_id="",
        )
    ]
    B.change(
        "QS-HBM-019",
        "TWD/USD note",
        "US$ value: QS-HBM-019d at the H.10 mean (QS-FX-003); the 32.5 in the note is the author's, superseded (D-RS-STG-02 4).",
        notes_base=re.sub(r" ?TWD/USD 32\.5 is an author assumption:.*?\(D-RS-STG-01d 3\)\.", "", Ei.loc["QS-HBM-019", "notes"]),
    )
    # ---- 9. SG-U05: QS-HBM-016's quote holds the 150
    q16 = "公司表示，第一季受惠先進封裝業務開始貢獻，營收將季增 150%，創下單季新高"
    cid16 = json.loads(Ei.loc["QS-HBM-016", "legacy_fields"])["capture_id"]
    st16 = B.locate(cid16, q16)
    if not st16:
        B.change(
            "QS-HBM-016",
            "quote holds the 150",
            f"Quote is now the capture's sentence holding the 150 (SG-U05); the stocking remark was: {Ei.loc['QS-HBM-016', 'quote']}",
            quote=q16,
        )
    else:
        B.change(
            "QS-HBM-016",
            "value to notes",
            f"The 150 is not in the quote (SG-U05; {st16}): value moved to notes (150% QoQ guided).",
            value="",
            unit="qualitative",
            uncertainty_type="qualitative",
        )

    # ---- 1. RHBM2-020: the total at C, its 7M part at D (two rows superseding it)
    B.change(
        "RHBM2-020",
        "grade B -> C (total)",
        "Grade B -> C: the 6M + 7M = 13M total is a SemiAnalysis China volume (main's ruling"
        " 6(1)); its 7M-in-the-gap part is the separate row RHBM2-020-l1b at D (D-RS-STG-02 1).",
        grade="C",
    )

    # ---- assemble the superseding rows
    for eid, ch in B.changes.items():
        c = B.as_claim(eid)
        f = dict(ch["fields"])
        base = f.pop("notes_base", None)
        if base is not None:
            c["notes"] = re.sub(r"^supersedes [^.]+\. ", "", base)
        c.update(f)
        if c.get("capture_id"):
            B.ensure_capture(c["capture_id"])
        c["claim_id"] = B.next_id(eid)
        c["supersedes"] = eid
        c["notes"] = (c["notes"] + " " + " ".join(ch["notes"])).strip()
        B.rows.append(c)
        B.report.append(
            dict(
                id=c["claim_id"],
                supersedes=eid,
                changes="; ".join(ch["why"]),
                grade=c["grade"],
                provenance=c["provenance"],
                source_type=c["source_type"],
                capture_id=c["capture_id"] or c.get("capture_id_hand_attached", ""),
                verifier_status=c["verifier_status"],
            )
        )
    old = B.as_claim("RHBM2-020")
    l1b = dict(
        old,
        claim_id="RHBM2-020-l1b",
        supersedes="RHBM2-020",
        value="7000000",
        low="",
        high="",
        grade="D",
        quantity="Samsung HBM stacks shipped to China in the month before the Dec-2024 control (the 7M part of RHBM2-020)",
        depends_on=CONTRA,
        notes=old["notes"]
        + (
            " The 7M-in-the-gap part, grade D: contradicted in its direct-shipment form by"
            " grade-A customs data (as QS-SEMI-014-l1; main's ruling 6(1); D-RS-STG-02 1)."
        ),
    )
    B.ensure_capture(l1b["capture_id"])
    B.rows.append(l1b)
    B.report.append(
        dict(
            id="RHBM2-020-l1b",
            supersedes="RHBM2-020",
            changes="split: the 7M part at D",
            grade="D",
            provenance=l1b["provenance"],
            source_type=l1b["source_type"],
            capture_id=l1b["capture_id"],
            verifier_status=l1b["verifier_status"],
        )
    )
    for x in fx + cells + extra:
        B.rows.append(x)
        B.report.append(
            dict(
                id=x["claim_id"],
                supersedes="",
                changes="new row",
                grade=x["grade"],
                provenance=x["provenance"],
                source_type=x["source_type"],
                capture_id=x["capture_id"],
                verifier_status=x["verifier_status"],
            )
        )

    # new rows first (the superseding rows depend on them), then the superseding rows
    newids = {x["claim_id"] for x in fx + cells + extra}
    ordered = (
        [x for x in B.rows if x["claim_id"] in newids and x["claim_id"] != "QS-HBM-019d"]
        + [x for x in B.rows if x["claim_id"] not in newids]
        + [x for x in B.rows if x["claim_id"] == "QS-HBM-019d"]
    )
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)
    for x in ordered:
        x.setdefault("capture_id_hand_attached", "")
    pd.DataFrame(ordered)[TEMPLATE + ["capture_id", "capture_id_hand_attached"]].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    pd.DataFrame(B.report).to_csv(OUT / "STG_R2_ROWS.csv", index=False)

    # ---- 8. SG-U04: empty UN Comtrade responses in the store
    C = pd.read_csv(OUT / "STG_CAPTURES_HBM.csv", dtype=str, keep_default_na=False)
    empty = []
    for x in C[C.capture_id != ""].itertuples():
        cap = B.store.load(x.capture_id)
        data = B.store.payload(cap)
        if len(data) < 100:
            empty.append(
                dict(
                    capture_id=x.capture_id,
                    file=x.file,
                    url=x.url,
                    bytes=len(data),
                    body=data.decode("utf-8", "ignore"),
                    cited_by_rows=bool((E.legacy_fields.str.contains(x.capture_id)).any()),
                    status="empty response (no data): in the store, cited by no row; not a capture of data",
                )
            )
    pd.DataFrame(empty).to_csv(OUT / "STG_EMPTY_CAPTURES.csv", index=False)
    print(
        f"rows: {len(ordered)} ({len(B.changes) + 1} superseding, {len(fx)} FX, {len(cells)} cells, {len(extra)} other);"
        f" local-PDF rows verified {sum(1 for r in lp_log if r.get('verified') == 'yes')}/{sum(1 for r in lp_log if r['row'])};"
        f" hand-attach {sum(1 for r in ha if r['attached'] == 'yes')}/{sum(1 for r in ha if r['attached'] != 'not needed')}; empty captures {len(empty)};"
        f" page rows skipped (already superseded): {page_skipped}; QS-HBM-016: {'quote' if not st16 else 'value to notes'}"
    )


if __name__ == "__main__":
    main()
