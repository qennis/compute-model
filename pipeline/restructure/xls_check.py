"""D-RS-XLS-01: the 8 Hua Hong tender .xls rows (QS-HH-002..015 in force, flagged "unverified: no capture") checked against
their captures with xlrd, and superseding rows for the rows that verify (for pipeline.evidence.ingest --keep-superseded-labels).

For each in-force flagged row: the capture named in its notes is copied into this worktree's store if missing (from the shared store,
read-only) and its payload's sha256 re-computed (against capture.json and the row's notes); every sheet is read with xlrd; the
row verifies when
  (a) the quoted string is the whole text of one cell;
  (b) that cell's item row (项序号 numbered) has, in the column headed 数量, a number equal to the row's value, and the 产品名称 cell
      of the same row names a lithography tool (光刻机), so the unit (systems, a count of tools) is what the column counts;
  (c) the sheet has one item row only (the quantity is the tender's whole quantity);
  (d) the product name the row's notes give, when they give one, is that 产品名称 cell;
  (e) evkit's extractor and locator (the ingest's gate) place the new quote, the item row's flattened cells, in the capture.
A row that verifies gets a superseding row: capture_id = its capture, the flag lifted (status unverified, as every
capture-attached QS row), the quote = the item row's flattened name / quantity / specification cells (which hold the staged quote
verbatim), the locator = the sheet and cells; everything else kept.

Outputs:
  validation/restructure/xlscheck/XLS_CHECK.csv                  one line per row: capture, sha256, sheet, cells, checks, PASS/FAIL
  evidence/provenance/restructure/XLS/claims_xls.csv             the superseding rows to ingest
Usage: python -m pipeline.restructure.xls_check --store evidence/evkit/store
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

import pandas as pd

from pipeline.evidence.inforce import steps
from pipeline.evidence.schema import NO_CAPTURE
from pipeline.restructure.stg_ingest import TEMPLATE
from pipeline.restructure.stg_round2 import Builder

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "xlscheck" / "XLS_CHECK.csv"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "XLS" / "claims_xls.csv"
TARGETS = [f"QS-HH-{i:03d}" for i in range(2, 16)]
CAP = re.compile(r"capture id (C-[0-9a-f]{16})")
SHA = re.compile(r"\(sha256 ([0-9a-f]{64})\)")
NAMED = re.compile(r"[Pp]roduct name (?:in the (?:same )?row: )?([^\s,;.(]+)")
STALE = [
    re.compile(r"UNVERIFIED \(D-RS-STG-01a\): .*?cannot move values\. "),
    re.compile(r"; the ingest quote check may not text-extract \.xls, so it may need a manual check"),
    re.compile(r" ?Unverified: no capture of its source in which the quote was located .*?\(D-RS-STG-02 5\)\."),
]


def cell_text(book, cell) -> str:
    """A cell's text as evkit's XLS reader gives it."""
    from pipeline.evkit.extract import _xls_value

    return _xls_value(book, cell)


def item_rows(book) -> list[tuple[str, int]]:
    """Every item row of the workbook (D-RS-XLS-01b 2): on every sheet, each row under a header row holding 数量 whose 产品名称 or
    数量 cell is non-empty, whatever its 项序号 (number, text or blank); on a sheet with no such header, each row holding a number
    cell (a possible item table this reader cannot label)."""
    import xlrd

    out = []
    for sh in book.sheets():
        head = next((h for h in range(sh.nrows) if any("数量" in cell_text(book, sh.cell(h, c)) for c in range(sh.ncols))), None)
        if head is None:
            out += [(sh.name, x) for x in range(sh.nrows) if any(sh.cell(x, c).ctype == xlrd.XL_CELL_NUMBER for c in range(sh.ncols))]
            continue
        cols = [c for c in range(sh.ncols) if any(k in cell_text(book, sh.cell(head, c)) for k in ("产品名称", "数量"))]
        out += [(sh.name, x) for x in range(head + 1, sh.nrows) if any(cell_text(book, sh.cell(x, c)).strip() for c in cols)]
    return out


def check_row(eid: str, r: pd.Series, B: Builder, staged_quote: str | None = None) -> dict:
    """Check one flagged row against its XLS capture: sha256, the cell its quote names, and the located quote."""
    import xlrd
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote

    out = dict(
        row=eid,
        capture_id="",
        sha256_ok=False,
        sheet="",
        quote_cell="",
        name_cell="",
        qty_cell="",
        spec_cell="",
        value=r.value,
        unit=r.unit_text,
        named_in_notes="",
        checks="",
        result="FAIL",
        new_quote="",
        locator="",
        why="",
    )
    m = CAP.search(r.notes)
    cid = json.loads(r.legacy_fields or "{}").get("capture_id") or (m.group(1) if m else "")
    if not cid:
        out["why"] = "no capture id in the notes or legacy_fields"
        return out
    out["capture_id"] = cid
    if not B.ensure_capture(cid):
        out["why"] = f"capture {cid} not in the store"
        return out
    cap = B.store.load(cid)
    data = B.store.payload(cap)
    sha = hashlib.sha256(data).hexdigest()
    noted = SHA.search(r.notes)
    out["sha256_ok"] = sha == cap.payload_sha256 and (not noted or noted.group(1) == sha) and not B.store.verify_problem(cap)
    book = xlrd.open_workbook(file_contents=data, logfile=io.StringIO())
    quote = r.quote if staged_quote is None else staged_quote
    hits = [(sh, rx, cx) for sh in book.sheets() for rx in range(sh.nrows) for cx in range(sh.ncols) if cell_text(book, sh.cell(rx, cx)) == quote]
    checks, why = [], []
    checks.append(f"(a) quote is one cell: {len(hits)} cell(s)")
    if len(hits) != 1:
        why.append("the quote is not the text of exactly one cell")
        out.update(checks="; ".join(checks), why="; ".join(why))
        return out
    sh, rx, _ = hits[0]
    out["sheet"] = sh.name
    out["quote_cell"] = f"{sh.name}!{xlrd.cellname(rx, hits[0][2])}"
    head = next((h for h in range(sh.nrows) if any("数量" in cell_text(book, sh.cell(h, c)) for c in range(sh.ncols))), None)
    col = (
        {k: next((c for c in range(sh.ncols) if k in cell_text(book, sh.cell(head, c))), None) for k in ("项序号", "产品名称", "数量", "技术规格")}
        if head is not None
        else {}
    )
    if head is None or None in col.values():
        why.append("no header row with 项序号 / 产品名称 / 数量 / 技术规格")
        out.update(checks="; ".join(checks), why="; ".join(why))
        return out
    items = item_rows(book)
    name, qty = sh.cell(rx, col["产品名称"]), sh.cell(rx, col["数量"])
    spec = sh.cell(rx, col["技术规格"])
    out["name_cell"] = f"{sh.name}!{xlrd.cellname(rx, col['产品名称'])}: {cell_text(book, name)}"
    out["qty_cell"] = f"{sh.name}!{xlrd.cellname(rx, col['数量'])}: {cell_text(book, qty)}"
    out["spec_cell"] = f"{sh.name}!{xlrd.cellname(rx, col['技术规格'])}: {cell_text(book, spec)}"
    ok_b = qty.ctype == xlrd.XL_CELL_NUMBER and r.value != "" and float(qty.value) == float(r.value) and "光刻机" in str(name.value)
    checks.append(f"(b) 数量 cell {out['qty_cell']} = value {r.value} and 产品名称 names a 光刻机: {ok_b}")
    ok_c = items == [(sh.name, rx)]
    checks.append(f"(c) one item row in the workbook ({[f'{n}!row {x + 1}' for n, x in items]}): {ok_c}")
    nm = NAMED.search(r.notes)
    out["named_in_notes"] = nm.group(1) if nm else ""
    ok_d = (not nm) or nm.group(1) == str(name.value)
    checks.append(f"(d) product name in the notes ({out['named_in_notes'] or 'none given'}) is the 产品名称 cell: {ok_d}")
    from pipeline.evkit.extract import xls_escape, xls_sheet

    new_quote = " ".join(
        f"{xls_sheet(sh.name)}!{xlrd.cellname(rx, col[k])}: {xls_escape(cell_text(book, sh.cell(rx, col[k])))}" for k in ("产品名称", "数量", "技术规格")
    )
    qm = find_quote(extract(data, cap.content_type, cap.final_url), new_quote)
    ok_e = qm.status in ("exact", "normalised") and quote in new_quote
    checks.append(f"(e) evkit locates the item row's cells: {qm.status} at {qm.locator}")
    for ok, w in (
        (ok_b, "the quantity cell does not state the row's value / tool"),
        (ok_c, "more than one item row"),
        (ok_d, "the product name differs from the notes"),
        (ok_e, "evkit's locator does not place the new quote"),
        (out["sha256_ok"], "the payload's sha256 does not match"),
    ):
        if not ok:
            why.append(w)
    hdr = lambda k: cell_text(book, sh.cell(head, col[k]))  # noqa: E731
    out.update(
        checks="; ".join(checks),
        why="; ".join(why),
        result="PASS" if not why else "FAIL",
        new_quote=new_quote,
        locator=(
            f"sheet '{sh.name}' (xlrd; {qm.locator}), item row {rx + 1} under header row {head + 1}: "
            f"{xlrd.cellname(rx, col['产品名称'])} {hdr('产品名称')} = {cell_text(book, name)}; "
            f"{xlrd.cellname(rx, col['数量'])} {hdr('数量')} = {cell_text(book, qty)}; "
            f"{xlrd.cellname(rx, col['技术规格'])} {hdr('技术规格')} = {cell_text(book, spec)}"
        ),
    )
    return out


def recheck(B: Builder, st, store: Path) -> None:
    """Re-check the in-force rows that carry a capture with the current code and the ingest's gate."""
    from pipeline.evidence.inforce import resolve
    from pipeline.evidence.ingest import Claim, capture_problems

    Ei = B.Ei

    def lifted(x: str) -> bool:  # an in-force row with a capture that superseded a flagged row (the -l2 rows written here)
        lf = json.loads(Ei.loc[x, "legacy_fields"] or "{}")
        sup = lf.get("supersedes", "")
        return bool(lf.get("capture_id")) and sup in Ei.index and Ei.loc[sup, "verification_status"] == NO_CAPTURE

    rows = list(dict.fromkeys(x for t in TARGETS for x in resolve(t, st) if lifted(x)))
    log = []
    for eid in rows:
        r = Ei.loc[eid]
        lf = json.loads(r.legacy_fields)
        prev = lf.get("supersedes", "")
        res = check_row(eid, r, B, staged_quote=Ei.loc[prev, "quote"])
        c = Claim(**{k: lf.get(k, "") for k in TEMPLATE if k in Claim.model_fields})
        c.capture_id = lf["capture_id"]
        errs, warns = capture_problems(c, store)
        res.update(
            quote_now=r.quote,
            quote_is_new_form=r.quote == res["new_quote"],
            gate="PASS" if not errs and not warns else "FAIL",
            gate_messages="; ".join(errs + warns),
        )
        log.append(res)
    pd.DataFrame(log).to_csv(OUT.with_name("XLS_RECHECK.csv"), index=False)
    print(
        f"re-check of {len(rows)} rows: xls_check {sum(x['result'] == 'PASS' for x in log)} PASS; gate "
        f"{sum(x['gate'] == 'PASS' for x in log)} PASS; quote unchanged in the new form: {sum(x['quote_is_new_form'] for x in log)}"
    )


def main() -> None:
    """Check the flagged rows (or re-check the -l2 rows) and write the reports and superseding rows."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument(
        "--recheck",
        action="store_true",
        help="re-check the in-force rows that carry a capture (the -l2 rows) with the current code: xls_check against "
        "the staged quote of the row each supersedes, and the ingest's gate (capture_problems); XLS_RECHECK.csv",
    )
    a = ap.parse_args()
    B = Builder(Path(a.store))
    E, Ei = B.E, B.Ei
    st = steps(E)
    from pipeline.evidence.inforce import resolve

    if a.recheck:
        recheck(B, st, Path(a.store))
        return
    targets = list(dict.fromkeys(x for t in TARGETS for x in resolve(t, st) if Ei.loc[x, "verification_status"] == NO_CAPTURE))
    log, rows = [], []
    for eid in targets:
        res = check_row(eid, Ei.loc[eid], B)
        log.append(res)
        if res["result"] != "PASS":
            continue
        c = B.as_claim(eid)
        notes = c["notes"]
        for p in STALE:
            notes = p.sub("", notes)
        notes = notes.replace("The quote is a cell of", "The staged quote is a cell of")
        root = eid
        while True:
            sup = (json.loads(Ei.loc[root, "legacy_fields"] or "{}").get("supersedes", "") or "").split(";")[0].strip()
            if not sup or sup not in Ei.index:
                break
            root = sup
        base, n = re.fullmatch(r"(.*?)(?:-l(\d+))?", eid).groups()  # QS-HH-002-l1 -> QS-HH-002-l2
        n = int(n or 0) + 1
        while f"{base}-l{n}" in B.ids:
            n += 1
        c.update(
            claim_id=f"{base}-l{n}",
            supersedes=eid,
            labels_from=root,
            quote=res["new_quote"],
            page_or_figure=res["locator"],
            verifier_status="unverified",
            capture_id=res["capture_id"],
            capture_id_hand_attached="",
            verifier_notes=(
                f"D-RS-XLS-01: read with xlrd 2.0.2 from capture {res['capture_id']} (sha256 re-computed): "
                + res["checks"]
                + ". The staged quote ("
                + Ei.loc[eid, "quote"]
                + ") is the cell "
                + res["quote_cell"]
                + "."
            ),
            notes=(
                notes.strip() + " Checked (D-RS-XLS-01): the flag 'unverified: no capture' is lifted; the quote is the item "
                'row\'s cells as evkit reads an .xls ("<sheet>!<cell>: value"), and holds the staged quote verbatim.'
            ).strip(),
        )
        rows.append(c)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(OUT, index=False)
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]).to_csv(
        CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC
    )
    print(
        f"{len(targets)} in-force flagged rows: {sum(x['result'] == 'PASS' for x in log)} PASS, "
        f"{[x['row'] for x in log if x['result'] != 'PASS']} FAIL; {len(rows)} superseding rows -> {CLAIMS_OUT.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
