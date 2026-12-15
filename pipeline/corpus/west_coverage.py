"""WF corpus pull: the coverage record (docs/corpus/coverage_west.csv).

One row per (firm, document class, period) that SHOULD exist in the window 2019-01-01 to today, with found (1/0), n_files, the
sources that supplied it, and the reason when 0. Expected classes follow each firm's market (configs/corpus_ir_west.yaml):

* annual          every market (10-K / 20-F / 有価証券報告書 / annual or integrated report / business report)
* quarterly       us (10-Q), jp (四半期報告書, quarters ending up to 2023-12: abolished after), kr (분기보고서), ca (MD&A),
                  au (quarterly activities report)
* interim         jp (半期報告書, half-years ending from 2024-09), eu, hk, kr, au, tw-less: half-year reports
* results_release every firm that reports quarterly: the results press release / 決算短信 / earnings exhibit, per fiscal quarter
                  (half-yearly for calls: h firms)
* call_text       firms that hold results calls: transcript, prepared remarks, CFO commentary or Q&A summary, per quarter/half
* investor_day    one row per firm (optional class): any investor / capital-markets / IR-day / medium-term-plan document
* prospectus      firms listed in the window (listing documents)

A document is placed on a period by its period end (EDGAR reportDate, EDINET periodEnd, an IR label such as 2024Q3 / FY2025Q1
read as fiscal), or, for releases without one, by the latest expected period end before its filing date. Months match with a
one-month tolerance (52/53-week fiscal calendars).
"""

from __future__ import annotations

import csv
import re
from datetime import date, timedelta

from .west_common import ROOT, read_manifest

OUT = ROOT / "docs" / "corpus" / "coverage_west.csv"
WINDOW = (date(2019, 1, 1), date(2026, 10, 26))
FIELDS = ["firm_id", "name", "tier", "market", "doc_class", "period_end", "fiscal_label", "found", "n_files", "sources", "reason", "source_tried"]

CLASS_GROUP = {
    "annual": "annual",
    "annual_report": "annual",
    "quarterly": "quarterly",
    "quarterly_report": "quarterly",
    "semiannual": "interim",
    "interim_report": "interim",
    "earnings_release": "results_release",
    "tanshin": "results_release",
    "earnings_exhibit": "results_release",
    "call_transcript": "call_text",
    "call_remarks": "call_text",
    "qa_summary": "call_text",
    "earnings_slides": "results_slides",
    "investor_day": "investor_day",
    "prospectus": "prospectus",
}
LAG_DAYS = {"annual": 120, "quarterly": 60, "interim": 75, "results_release": 50, "call_text": 50, "results_slides": 50}


def _month_end(y: int, m: int) -> date:
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return nxt - timedelta(days=1)


def _add_months(y: int, m: int, k: int) -> tuple[int, int]:
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def fiscal_quarter_ends(fye: int, start: date, end: date) -> list[tuple[date, str]]:
    """(period end, fiscal label) for every fiscal quarter ending in [start, end]; label FY<year of FY end>Q<n>."""
    out = []
    for fy in range(start.year - 1, end.year + 2):
        for q in range(1, 5):
            y, m = _add_months(fy, fye, -3 * (4 - q))
            d = _month_end(y, m)
            if start <= d <= end:
                out.append((d, f"FY{fy}Q{q}"))
    return sorted(out)


def _parse_date(s: str) -> date | None:
    m = re.search(r"(20\d{2})[-/](\d{1,2})[-/](\d{1,2})", s or "")
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def doc_period_end(row: dict, fye: int) -> date | None:
    """Period end of a manifest row (see the module docstring), or None when it cannot be placed by its own label."""
    src, period = row.get("source", ""), row.get("period", "") or ""
    if src == "edgar" and row.get("doc_class") in ("annual", "quarterly", "prospectus"):
        return _parse_date(period)
    if src == "edinet":
        if row.get("doc_class") == "semiannual":
            return None  # EDINET's period fields give the fiscal year for a 半期報告書; placed by filing date instead
        ends = re.findall(r"\d{4}-\d{2}-\d{2}", period)
        return _parse_date(ends[-1]) if ends else None
    if src in ("ir", "logmi", "hkex", "dart") or src.startswith("ir-"):  # UB adds ir-unblock, ir-browser, logmi, hkex, dart
        m = re.fullmatch(r"(?:FY)?(20\d{2})(Q[1-4]|H[12])?", period)
        if not m:
            return None
        fy, part = int(m.group(1)) + int(row.get("fy_label_offset") or 0), m.group(2)
        if not part:
            if row.get("doc_class") == "interim_report":
                part = "H1"  # a half-year report labelled only by its fiscal year
            elif period.startswith("FY") or row.get("doc_class") == "annual_report":
                return _month_end(fy, fye)
            else:
                return None
        k = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4, "H1": 2, "H2": 4}[part]
        y, mth = _add_months(fy, fye, -3 * (4 - k))
        return _month_end(y, mth)
    return None


def url_date(url: str) -> date | None:
    """A release date carried in a document URL: /20241030/ or _20260724_ (YYYYMMDD), else a /2026/07/ upload folder
    (day taken as the 28th: only used to find the latest period end before it)."""
    for m in re.finditer(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)", url or ""):
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
    folder = re.search(r"/(20\d{2})/(0[1-9]|1[0-2])/", url or "")
    return date(int(folder.group(1)), int(folder.group(2)), 28) if folder else None


def _snap(d: date, ends: list[date]) -> date | None:
    for e in ends:
        if abs((e.year * 12 + e.month) - (d.year * 12 + d.month)) <= 1 and abs((e - d).days) <= 45:
            return e
    return None


def _before(filing: date, ends: list[date]) -> date | None:
    prior = [e for e in ends if e <= filing - timedelta(days=5)]
    return prior[-1] if prior else None


def expected_rows(f: dict, today: date) -> list[dict]:
    """The documents a firm should have per fiscal period in the window (filings and call material), as coverage rows."""
    fye, market, calls = int(f.get("fye", 12)), f.get("market", ""), f.get("calls", "q")
    listed = _parse_date(f.get("listed", "")) if f.get("listed") else None
    start = max(WINDOW[0] - timedelta(days=120), listed or date(1900, 1, 1))
    qs = fiscal_quarter_ends(fye, start, today)
    rows = []

    def add(cls, d, label):
        rows.append({"doc_class": cls, "period_end": d, "fiscal_label": label})

    for d, lab in qs:
        q = int(lab[-1])
        fy_label = lab[:-2]
        if q == 4:
            add("annual", d, fy_label)
        if market == "us" and q != 4:
            add("quarterly", d, lab)
        if market == "jp":
            if q != 4 and d <= date(2023, 12, 31):
                add("quarterly", d, lab)
            if q == 2 and d >= date(2024, 4, 1):
                add("interim", d, lab)
        if market in ("kr", "ca") and q != 4:
            add("quarterly", d, lab)
        if market == "au":
            add("quarterly", d, lab)
        if market in ("eu", "hk", "au", "kr") and q == 2:
            add("interim", d, lab)
        if calls == "h":
            if q in (2, 4):
                add("results_release", d, lab)
                add("call_text", d, lab)
                add("results_slides", d, lab)
        else:
            add("results_release", d, lab)
            if calls == "q":
                add("call_text", d, lab)
                add("results_slides", d, lab)
    rows = [r for r in rows if r["period_end"] >= WINDOW[0] - timedelta(days=95)]
    rows.append({"doc_class": "investor_day", "period_end": None, "fiscal_label": "2019-2026"})
    if listed and listed >= WINDOW[0]:
        rows.append({"doc_class": "prospectus", "period_end": listed, "fiscal_label": "listing"})
    return rows


def _sources_tried(f: dict, cfg: dict, cls: str) -> str:
    tried = []
    if f.get("cik"):
        tried.append(f"EDGAR CIK {f['cik']}")
    if f.get("edinet"):
        tried.append(f"EDINET {f['edinet']}")
    if (cfg.get("ir") or {}).get(f["id"]):
        tried.append("IR site (configs/corpus_ir_west.yaml)")
    return "; ".join(tried) or "none configured"


def _reason(f: dict, cfg: dict, cls: str, period_end: date | None, today: date) -> str:
    if period_end and period_end + timedelta(days=LAG_DAYS.get(cls, 60)) > today:
        return "not yet published (inside the usual reporting lag)"
    gaps = (cfg.get("gaps") or {}).get(f["id"], {})
    has_ir = bool((cfg.get("ir") or {}).get(f["id"]))
    key = {"results_slides": "slides", "quarterly": "quarterly", "interim": "quarterly"}.get(cls)
    if key and key in gaps:
        return gaps[key]
    if cls == "call_text":
        if "ir" in gaps:
            return "no free transcript located; " + gaps["ir"]
        if not has_ir and f.get("cik"):
            return (
                "no free transcript located: EDGAR 8-K/6-K exhibits carry no transcript or prepared remarks for this "
                "quarter; IR site not configured for transcripts in this pass (webcast-only is typical)"
            )
        return "no free transcript or Q&A located on the configured sources"
    if "ir" in gaps and not (f.get("cik") or f.get("edinet")):
        return gaps["ir"]
    if not has_ir and not f.get("cik") and not f.get("edinet"):
        return "no source configured in this pass (tier 2 / not located)"
    if not has_ir and cls in ("results_slides", "investor_day", "interim"):
        return "IR site not configured in this pass (filings route only)"
    return "not located on the configured sources"


def write_coverage(firms: list[dict], cfg: dict, today: date | None = None, manifest: list[dict] | None = None) -> int:
    """Write docs/corpus/coverage_west.csv from the expected rows and the manifest; returns the row count."""
    today = today or WINDOW[1]
    man = manifest if manifest is not None else read_manifest()
    by_firm: dict[str, list[dict]] = {}
    for r in man:
        by_firm.setdefault(r["firm_id"], []).append(r)
    out_rows = []
    for f in firms:
        fye = int(f.get("fye", 12))
        exp = expected_rows(f, today)
        q_ends = sorted({e["period_end"] for e in exp if e["period_end"] and e["doc_class"] != "prospectus"})
        placed: dict[tuple[str, date | str | None], list[dict]] = {}  # period end, or 'any' / 'unplaced'
        offset = int(((cfg.get("ir") or {}).get(f["id"]) or {}).get("fy_label_offset", 0))
        for r in by_firm.get(f["id"], []):
            if str(r.get("source", "")).startswith("ir") and offset:
                r = {**r, "fy_label_offset": offset}
            grp = CLASS_GROUP.get(r.get("doc_class", ""))
            if not grp:
                continue
            if grp in ("investor_day",):
                placed.setdefault((grp, None), []).append(r)
                continue
            if grp == "prospectus":
                placed.setdefault((grp, "any"), []).append(r)
                continue
            pe = doc_period_end(r, fye)
            snapped = _snap(pe, q_ends) if pe else None
            if snapped is None:
                fd = (
                    _parse_date(r.get("filing_date", ""))
                    or (_parse_date(r.get("period", "")) if r.get("source") == "edgar" else None)
                    or url_date(r.get("url", ""))
                )
                snapped = _before(fd, q_ends) if fd else None
            if snapped is None:
                placed.setdefault((grp, "unplaced"), []).append(r)
                continue
            placed.setdefault((grp, snapped), []).append(r)
            if grp == "quarterly" and str(r.get("source", "")).startswith("ir") and snapped.month == fye:
                placed.setdefault(("annual", snapped), []).append(r)
        for e in exp:
            cls, pe = e["doc_class"], e["period_end"]
            key: tuple[str, date | str | None] = (cls, "any") if cls == "prospectus" else (cls, pe)
            docs = placed.get(key, [])
            n = len(docs)
            out_rows.append(
                {
                    "firm_id": f["id"],
                    "name": f.get("name", ""),
                    "tier": f.get("tier", ""),
                    "market": f.get("market", ""),
                    "doc_class": cls,
                    "period_end": pe.isoformat() if pe else "",
                    "fiscal_label": e["fiscal_label"],
                    "found": int(n > 0),
                    "n_files": n,
                    "sources": ";".join(sorted({d["source"] for d in docs})),
                    "reason": "" if n else _reason(f, cfg, cls, pe, today),
                    "source_tried": _sources_tried(f, cfg, cls),
                }
            )
        unplaced = placed.get(("results_release", "unplaced"), []) + [
            d for (g, k), v in placed.items() if k == "unplaced" and g != "results_release" for d in v
        ]
        if unplaced:
            out_rows.append(
                {
                    "firm_id": f["id"],
                    "name": f.get("name", ""),
                    "tier": f.get("tier", ""),
                    "market": f.get("market", ""),
                    "doc_class": "unplaced",
                    "period_end": "",
                    "fiscal_label": "",
                    "found": 1,
                    "n_files": len(unplaced),
                    "sources": ";".join(sorted({d["source"] for d in unplaced})),
                    "reason": "stored but not placed on a period (no period label or date)",
                    "source_tried": "",
                }
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out_rows)
    return len(out_rows)
