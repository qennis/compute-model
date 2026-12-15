"""Re-check the quotes of the evidence rows that read a source against a new, complete capture of it.

For a list of (source id, evkit capture id) pairs, every evidence row whose source (or one of whose extra sources) is that source is
checked twice against the capture's bytes, and once against the copy the quote check read before:
- `old_status`: the project's quote check (pipeline.evidence.quote_check.find) on the raw layer's first copy (raw/manifests/
  sources.csv: a truncated page, a Wayback copy or nothing);
- `new_status`: the same check on the new capture;
- `gate_status`: evkit's locator (pipeline.evkit.locate.find_quote, the gate's G2), which forgives no changed number, scale word or
  negation; the status ingest's `--capture-id` requires (exact, normalised or fuzzy).
`verdict` sums them up: `confirmed` (the gate locates the quote in the new capture), `confirmed (project check only)` (the project's
check finds it, the gate does not: a changed number or word the fuzzy match forgave, to be read), `not in capture` (neither finds it:
read the row), `no quote` (nothing to check), `extra source` (the row cites the source beside another, where its quote may be).
A row already superseded by a later row is listed with `superseded_by` and not acted on.

`claims` turns the results into claims that supersede each re-checked row, naming the capture (`build_claims`), for
`python -m pipeline.evidence.ingest --no-fetch` (which checks each quote against its capture again before writing anything).
`numbers_missing` lists the row's own numbers the capture does not print in any form (a pointer for reading; derived values are
listed too).

Usage: python -m pipeline.evkit.recheck [--store DIR] check PAIRS.csv OUT.csv
       python -m pipeline.evkit.recheck [--store DIR] claims RECHECK.csv... --overrides YAML --out CLAIMS.csv --report REPORT.csv --date D
       (PAIRS.csv: columns source_id, capture_id; the store defaults to evkit.toml's)
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
GATE_OK = ("exact", "normalised", "fuzzy")
PROJECT_OK = ("exact", "normalised", "fuzzy")


def capture_text(store, cid: str) -> tuple[str, Any]:
    """(the project's extracted text of the capture's payload, evkit's Document of it)."""
    from pipeline.evidence.quote_check import extract as project_extract

    from .extract import extract

    cap = store.load(cid)
    payload = next(store.dir_for(cid).glob("payload.*"))
    return project_extract(payload), extract(store.payload(cap), cap.content_type, cap.final_url)


def old_text(root: Path, archive_path: str) -> str:
    """The text of a source's archived copy, extracted as the project's quote check does ("" when there is none)."""
    from pipeline.evidence.quote_check import extract as project_extract

    p = root / archive_path if archive_path else None
    return project_extract(p) if p and p.exists() else ""


def superseders(E: pd.DataFrame) -> dict[str, str]:
    """{superseded evidence id: the id of the row that supersedes it}."""
    out = {}
    for r in E.itertuples():
        for old in str(json.loads(r.legacy_fields or "{}").get("supersedes", "")).split(";"):
            if old.strip():
                out[old.strip()] = r.evidence_id
    return out


NUM = re.compile(r"(?<![A-Za-z0-9_.])-?\d[\d,]*(?:\.\d+)?")  # Chinese and Japanese write a number against its unit (1000吨)


def forms(x: float) -> set[str]:
    """Ways a number may be printed: as is, with thousands separators, and a share as a percent (0.298 -> 29.8)."""
    out = set()
    for v in {x, x * 100} if 0 < abs(x) < 1 else {x}:
        for d in range(0, 4):
            t = f"{v:.{d}f}"
            if abs(float(t) - v) < 1e-9 * max(1, abs(v)):
                out |= {t, f"{float(t):,.{d}f}"}
    return out


def numbers_missing(row, text: str) -> list[str]:
    """The row's own numbers (value, low, high, and those written in its value text) that the text does not print in any form."""
    vals = [row.value, row.low, row.high] + NUM.findall(row.value_text)
    have = set(NUM.findall(text))
    have |= {h.replace(",", "") for h in have}
    miss = []
    for v in dict.fromkeys(x for x in vals if x):
        try:
            x = float(v.replace(",", ""))
        except ValueError:
            continue
        if not forms(x) & have:
            miss.append(v)
    return miss


def verdict(quote: str, new: str, gate: str, extra: bool) -> str:
    """The re-check verdict for one row from the quote and the two checks' results."""
    if not quote.strip():
        return "no quote"
    if gate in GATE_OK:
        return "confirmed"
    if new in PROJECT_OK:
        return "confirmed (project check only)"
    return "extra source" if extra else "not in capture"


def recheck(pairs: pd.DataFrame, E: pd.DataFrame, A: pd.DataFrame, store, root: Path = ROOT) -> pd.DataFrame:
    """Re-check each evidence row's quote against its (source, capture) pair with both quote checks."""
    from pipeline.evidence.quote_check import MARKED, find

    from .locate import find_quote

    sup = superseders(E)
    apath = dict(zip(A.source_id, A.archive_path)) if len(A) else {}
    out = []
    for sid, cid in zip(pairs.source_id, pairs.capture_id):
        rows = E[(E.source_id == sid) | E.source_ids_extra.str.contains(sid, regex=False)]
        if rows.empty:
            continue
        new_text, doc = capture_text(store, cid)
        before = old_text(root, apath.get(sid, ""))
        for r in rows.itertuples():
            q = r.quote
            extra = r.source_id != sid
            if not q.strip() or MARKED.match(q):
                o = n = g = "no quote" if not q.strip() else "not a verbatim quote"
                note = ""
            else:
                o = find(q, before)[0] if before.strip() else "no archived text"
                n = find(q, new_text)[0]
                qm = find_quote(doc, q)
                g, note = qm.status, qm.note
            out.append(
                dict(
                    evidence_id=r.evidence_id,
                    source_id=sid,
                    capture_id=cid,
                    role="extra source" if extra else "source",
                    grade=r.grade,
                    superseded_by=sup.get(r.evidence_id, ""),
                    old_status=o,
                    new_status=n,
                    gate_status=g,
                    gate_note=note,
                    verdict=verdict(q if not MARKED.match(q) else "", n, g, extra),
                    numbers_missing=";".join(numbers_missing(r, new_text)),
                    value_text=r.value_text,
                    quote=q[:300],
                )
            )
    return pd.DataFrame(
        out,
        columns=[
            "evidence_id",
            "source_id",
            "capture_id",
            "role",
            "grade",
            "superseded_by",
            "old_status",
            "new_status",
            "gate_status",
            "gate_note",
            "verdict",
            "numbers_missing",
            "value_text",
            "quote",
        ],
    )


STATUS = {
    "verified": "accepted",
    "upheld": "accepted",
    "added by verifier": "accepted",
    "corrected": "corrected",
    "downgraded": "corrected",
    "rejected": "rejected",
    "retracted": "rejected",
    "unverified": "unverified",
    "contested": "unverified",
}
CLAIM_FIELDS = [
    "claim_id",
    "quantity",
    "item",
    "value",
    "low",
    "high",
    "unit",
    "uncertainty_type",
    "as_of",
    "source_title",
    "url",
    "date",
    "page_or_figure",
    "quote",
    "quote_en",
    "source_type",
    "provenance",
    "grade",
    "derivation",
    "depends_on",
    "verifier_status",
    "verifier_notes",
    "supersedes",
    "notes",
    "capture_id",
]


def next_id(eid: str, taken: set[str]) -> str:
    """The correcting row's id: the original id with the next free -cN (Q4-3-006-c1 -> Q4-3-006-c2)."""
    base = re.sub(r"-c\d+$", "", eid)
    n = int(m.group(1)) if (m := re.search(r"-c(\d+)$", eid)) else 0
    while f"{base}-c{n + 1}" in taken:
        n += 1
    return f"{base}-c{n + 1}"


def build_claims(R: pd.DataFrame, E: pd.DataFrame, store, overrides: dict, date: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Claims (the claims template plus `capture_id`) that supersede each re-checked row with the capture its quote was re-checked
    against, and the report of what was done with every row. A row whose quote the gate locates keeps it; one whose quote differs from
    the capture only in whitespace (cells run together, copier's notes) gets the capture's own text (pipeline.evkit.requote); an
    override (overrides[evidence id]) sets fields, a quote or another capture by hand, or skips the row with its reason. A row left
    unresolved is reported, not written."""
    from pipeline.evidence.quote_check import MARKED
    from pipeline.validation.census import restate as as_claim
    from pipeline.validation.census import value_text

    from .locate import find_quote
    from .requote import restate, squeeze

    Ei = E.set_index("evidence_id")
    taken = set(E.evidence_id)
    claims, report = [], []
    cache: dict[str, tuple] = {}

    def text_of(cid: str) -> tuple:
        if cid not in cache:
            cache.clear()
            t, d = capture_text(store, cid)
            cache[cid] = (t, d, squeeze(t))
        return cache[cid]

    todo = R[(R.role == "source") & (R.superseded_by == "")]
    todo = todo.assign(capture_id=[(overrides.get(e) or {}).get("capture_id", c) for e, c in zip(todo.evidence_id, todo.capture_id)])
    for r in todo.sort_values(["capture_id", "evidence_id"]).itertuples():
        e = Ei.loc[r.evidence_id]
        ov = dict(overrides.get(r.evidence_id) or {})
        rep = dict(evidence_id=r.evidence_id, capture_id=r.capture_id, gate_before=r.gate_status, claim_id="", action="", change="")
        if ov.get("skip"):
            report.append(dict(rep, action="skipped", change=ov["skip"].strip()))
            continue
        if not e.quote.strip() or MARKED.match(e.quote):
            report.append(dict(rep, action="no quote", change=""))
            continue
        text, doc, sq = text_of(r.capture_id)
        cap = store.load(r.capture_id)
        quote = ov.pop("quote", None)
        change = ov.pop("change", "").strip()
        if quote is None:
            st = find_quote(doc, e.quote).status
            again = restate(e.quote, text, sq=sq) if st == "fuzzy" else None  # a fuzzy match that is only whitespace
            if st in GATE_OK and not (again and find_quote(doc, again).status in ("exact", "normalised")):
                quote, action = e.quote, "re-checked"
            else:
                quote = restate(e.quote, text, sq=sq)
                if quote is None or find_quote(doc, quote).status not in GATE_OK:
                    quote = restate(e.quote, text, contiguous=2500, sq=sq)
                if quote is None or find_quote(doc, quote).status not in GATE_OK:
                    report.append(dict(rep, action="unresolved", change="the quote differs from the capture in more than whitespace"))
                    continue
                action = "quote restated"
                change = change or (
                    "quote restated as the capture's own text (whitespace between table cells, the copier's notes and "
                    "separators left out); every number and word as before"
                )
        else:
            action = "corrected by hand"
        qm = find_quote(doc, quote)
        if qm.status not in GATE_OK:
            raise SystemExit(f"{r.evidence_id}: the quote given is not in capture {r.capture_id} ({qm.status}: {qm.note})")
        c = as_claim(e)
        cid = next_id(r.evidence_id, taken)
        taken.add(cid)
        vt = value_text(e)
        old_notes = e.notes.strip()
        said = f"Corrects {r.evidence_id}: {change}. " if change else f"Corrects {r.evidence_id}: nothing (its quote re-checked against a complete capture). "
        c.update(
            claim_id=cid,
            quote=quote,
            supersedes=r.evidence_id,
            capture_id=r.capture_id,
            verifier_status="corrected" if change else STATUS.get(e.verification_status, "unverified"),
            verifier_notes=((e.verifier_notes.strip() + " ") if e.verifier_notes.strip() else "")
            + f"EVKIT 3.1 re-check ({date}): the quote is located by evkit's locator ({qm.status}) in capture {r.capture_id} "
            f"({cap.tier} tier, {cap.fetched_at[:10]}, HTTP {cap.http_status}, {cap.payload_bytes:,} bytes, complete).",
            notes=said
            + (f"Value as written in {r.evidence_id}: '{vt}'. " if vt else "")
            + (f"Notes of {r.evidence_id}: {old_notes}" if old_notes else "").strip(),
        )
        for k, v in ov.items():
            if k not in CLAIM_FIELDS or k in ("claim_id", "supersedes"):
                raise SystemExit(f"{r.evidence_id}: unknown override field {k}")
            c[k] = str(v)
        c["notes"] = c["notes"].strip()
        claims.append(c)
        report.append(dict(rep, claim_id=cid, action=action, change=change or "none", gate_after=qm.status))
    C = pd.DataFrame(claims, columns=CLAIM_FIELDS)
    X = pd.DataFrame(report, columns=["evidence_id", "capture_id", "gate_before", "claim_id", "action", "change", "gate_after"])
    return C, X


def main() -> None:
    """Command line: re-check rows, or write the claims that supersede the re-checked rows."""
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("check", help="re-check the rows reading each (source, capture) pair")
    s.add_argument("pairs")
    s.add_argument("out")
    s = sub.add_parser("claims", help="claims superseding the re-checked rows, with their captures")
    s.add_argument("rechecks", nargs="+")
    s.add_argument("--overrides", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--report", required=True)
    s.add_argument("--date", required=True)
    ap.add_argument("--store", default="")
    a = ap.parse_args()
    import yaml

    from .capture import Store
    from .cli import load_config

    store = Store(Path(a.store) if a.store else Path(load_config(str(ROOT / "evkit.toml"))["store"]))
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    if a.cmd == "check":
        A = pd.read_csv(ROOT / "raw" / "manifests" / "sources.csv", dtype=str, keep_default_na=False)
        X = recheck(pd.read_csv(a.pairs, dtype=str, keep_default_na=False), E, A, store)
        X.to_csv(a.out, index=False)
        cur = X[X.superseded_by == ""]
        print(f"{len(X)} rows ({len(cur)} current) on {X.source_id.nunique()} sources; current rows by verdict: {cur.verdict.value_counts().to_dict()}")
        return
    R = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in a.rechecks]).drop_duplicates(["evidence_id", "source_id"])
    ov = (yaml.safe_load(Path(a.overrides).read_text()) or {}).get("rows") or {}
    C, X = build_claims(R, E, store, ov, a.date)
    C.to_csv(a.out, index=False)
    X.to_csv(a.report, index=False)
    print(f"{len(C)} claims; rows by action: {X.action.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
