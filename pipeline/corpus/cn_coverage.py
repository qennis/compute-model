"""CN corpus: the coverage record docs/corpus/coverage_cn.csv (one row per firm x document class x period that should exist).

Built from the manifest (what is on disk), the failure log (what was tried and why it is missing) and the pull state (which
steps ran). A missing row would be a silent gap, so every expected (firm, class, period) gets a row, found or not.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from pipeline.corpus.cn_net import FAILURES, MANIFEST, ROOT

OUT = ROOT / "docs" / "corpus" / "coverage_cn.csv"
COLS = ["firm_id", "tier", "doc_class", "period", "found", "n_files", "reason", "source_tried"]

# Statutory deadlines (CSRC): Q1 by 30 Apr, H1 by 31 Aug, Q3 by 31 Oct, annual by 30 Apr of the next year.
DUE = {"Q1": (4, 30), "H1": (8, 31), "Q3": (10, 31)}

# What was tried for classes no automated step covers, and what was found (written by hand after the attempts; see
# evidence/provenance/hillclimb/readings/CN.md). Keys: (firm_id, doc_class) -> (reason, source_tried).
MANUAL = {
    ("ymtc", "bond_prospectus"): (
        "not located: no YMTC bond in the exchanges' or ChinaBond's public disclosure lists found by "
        "name search; YMTC's financing is bank loans and equity rounds",
        "SSE/SZSE review sites; cninfo",
    ),
    ("smee", "bond_prospectus"): ("not located: SMEE has no public bond or listing filing found", "SSE/SZSE review sites; cninfo"),
    ("huawei", "bond_prospectus"): (
        "not pulled: Huawei's MTN/SCP offering circulars sit on chinamoney.com.cn (interbank market), whose disclosure search was not automated in this pull",
        "chinamoney.com.cn (not tried)",
    ),
}

PERIODIC = {"annual_report": "FY", "half_year_report": "H1", "q1_report": "Q1", "q3_report": "Q3"}

# Tier 2 periodic reports were pulled in passes by class and period (the 4 GB disk budget): the earliest period year each
# class was pulled from, read off the state keys `<firm>:periodic:<code>:<class>:since<year>`; a firm pulled whole (old
# single `periodic:<code>` step) has no limit.


def tier2_since(state: dict, fid: str, doc_type: str) -> int | None:
    """Earliest year pulled for this tier-2 firm and class; None = class not pulled at all; 0 = pulled whole."""
    best = None
    for k, v in state.items():
        if not k.startswith(fid + ":periodic:") or not v.get("ok"):
            continue
        parts = k.split(":")
        if len(parts) == 3:
            return 0
        if parts[3] != doc_type:
            continue
        y = int(parts[4][5:]) if len(parts) > 4 and parts[4].startswith("since") else 0
        best = y if best is None else min(best, y)
    return best


HK = {"hk_annual_report": "FY", "hk_interim_report": "H1"}


def expected_periods(prefix: str, today: date, start_year: int = 2019) -> list[str]:
    """Periods that have ended inside the window (FY2018, published in 2019, included), newest first."""
    if prefix == "FY":
        return [f"FY{y}" for y in range(today.year - 1, start_year - 2, -1)]
    end_month = {"Q1": 3, "H1": 6, "Q3": 9}[prefix]
    return [f"{prefix}-{y}" for y in range(today.year, start_year - 1, -1) if (y, end_month) < (today.year, today.month)]


def period_key(p: str) -> tuple:
    """Sort key for a period label ("FY2024", "Q1-2024", "H1-2024"): (year, quarter)."""
    if p.startswith("FY"):
        return (int(p[2:]), 4)
    head, y = p.split("-")
    return (int(y), {"Q1": 1, "H1": 2, "Q2": 2, "Q3": 3, "Q4": 4}[head])


def not_due_yet(period: str, today: date) -> bool:
    """True when the period's statutory filing deadline has not passed by `today`."""
    if period.startswith("FY"):
        return date(int(period[2:]) + 1, 4, 30) >= today
    head, y = period.split("-")
    m, d = DUE[head]
    return date(int(y), m, d) >= today


def build_rows(firms: list[dict], manifest: list[dict], failures: list[dict], state: dict, today: date) -> list[dict]:
    """One coverage row per firm x document class x period that should exist, with what was got, failed or is not yet due."""
    got = defaultdict(list)  # (firm, doc_type, period) -> rows
    by_firm_type = defaultdict(list)
    for r in manifest:
        got[(r["firm_id"], r["doc_type"], r["period"])].append(r)
        by_firm_type[(r["firm_id"], r["doc_type"])].append(r)
    fails = defaultdict(list)
    for f in failures:
        fails[(f["firm_id"], f["doc_type"], f["period"])].append(f["reason"])
        fails[(f["firm_id"], f["doc_type"], "*")].append(f["reason"])
    rows: list[dict] = []

    def add(fid, tier, cls, period, n, reason, src):
        rows.append(
            {
                "firm_id": fid,
                "tier": tier,
                "doc_class": cls,
                "period": period,
                "found": int(n > 0),
                "n_files": n,
                "reason": "" if n else reason,
                "source_tried": src,
            }
        )

    for f in firms:
        fid, tier = f["id"], f["tier"]
        listed_codes = [t.split(".")[0] for t in f["a_tickers"]]
        probe = (state.get(f"{fid}:cninfo_name_probe") or {}).get("result") or ""
        if probe.startswith("listed:"):
            listed_codes.append(probe.split(":")[1])
        steps_failed = [v.get("error") for k, v in state.items() if k.startswith(fid + ":") and not v.get("ok")]
        step_note = f" (step error: {steps_failed[0]})" if steps_failed else ""

        # A-share periodic reports
        if listed_codes:
            have = [p for (ff, dt, p) in got if ff == fid and dt in PERIODIC]
            first = min(have, key=period_key) if have else None
            for dt, prefix in PERIODIC.items():
                for p in expected_periods(prefix, today):
                    n = len(got.get((fid, dt, p), []))
                    if n:
                        add(fid, tier, dt, p, n, "", "cninfo")
                        continue
                    fr = fails.get((fid, dt, p)) or fails.get((fid, dt, "*"))
                    since = tier2_since(state, fid, dt) if tier == 2 else 0
                    if fr:
                        reason = fr[0]
                    elif since is None or (since and period_key(p)[0] < since):
                        reason = (
                            "not pulled: CN disk budget (4 GB); tier 2 "
                            + dt.replace("_", " ")
                            + "s "
                            + ("not pulled" if since is None else f"pulled from {since} on")
                            + " (on cninfo, retrievable)"
                        )
                    elif not_due_yet(p, today):
                        reason = "not yet published (statutory deadline not passed)"
                    elif first is None and probe.startswith("listed:"):
                        reason = f"before A-share listing (recent IPO as {probe.split(':')[1]}: no periodic report on cninfo yet; IPO prospectus stored)"
                    elif first and period_key(p) < period_key(first):
                        reason = f"before A-share listing (earliest periodic report on cninfo: {first})"
                    elif prefix == "FY" and first is None:
                        reason = "not located on cninfo" + step_note
                    else:
                        reason = "not located on cninfo (category + title filter)" + step_note
                    add(fid, tier, dt, p, 0, reason, "cninfo")
        else:
            add(
                fid,
                tier,
                "annual_report" if fid != "huawei" else "annual_report_cninfo",
                "*",
                0,
                "not listed: no exchange periodic reports",
                "cninfo name search",
            )

        # HKEX
        for t in f["hk_tickers"]:
            have = [p for (ff, dt, p) in got if ff == fid and dt in HK]
            first = min(have, key=period_key) if have else None
            for dt, prefix in HK.items():
                for p in expected_periods(prefix, today):
                    n = len(got.get((fid, dt, p), []))
                    reason = ""
                    if not n:
                        fr = fails.get((fid, dt, p))
                        reason = (
                            fr[0]
                            if fr
                            else "not yet published"
                            if not_due_yet(p, today)
                            else f"before HK listing (earliest HK report: {first})"
                            if first and period_key(p) < period_key(first)
                            else "not located on HKEXnews" + step_note
                        )
                    add(fid, tier, dt, p, n, reason, f"hkexnews {t}")
            res = by_firm_type.get((fid, "hk_results"), [])
            for p in sorted({r["period"] for r in res}, key=period_key, reverse=True):
                add(fid, tier, "hk_results", p, len(got[(fid, "hk_results", p)]), "", f"hkexnews {t}")
            if not res:
                add(fid, tier, "hk_results", "*", 0, "no results announcement located" + step_note, f"hkexnews {t}")

        # IR records and results-briefing records, per year
        if listed_codes:
            is_sh = any(c.startswith("6") for c in listed_codes)
            src = (
                "cninfo relation feed + title search"
                if not is_sh
                else "cninfo title search (SSE firms file no IR records to the relation feed; SSE does not require them)"
            )
            rs_ran = any(k.startswith(fid + ":roadshow:") for k in state)
            for cls in ("ir_activity_record", "results_briefing"):
                for y in range(today.year, 2018, -1):
                    n = len(got.get((fid, cls, str(y)), []))
                    notices = len(got.get((fid, "briefing_notice", str(y)), []))
                    reason = "none located (not filed to cninfo under these titles, or before listing)"
                    if cls == "results_briefing" and notices:
                        reason = f"briefings held ({notices} notices filed, stored as briefing_notice) but no record or transcript filed to cninfo" + (
                            " nor found on 上证路演中心" if rs_ran else ""
                        )
                    elif cls == "results_briefing" and rs_ran:
                        reason = "none on cninfo or 上证路演中心 (no briefing that year, or before listing)"
                    s2 = src + ("; roadshow.sseinfo.com (上证路演中心 Q&A JSON)" if cls == "results_briefing" and is_sh else "")
                    add(fid, tier, cls, str(y), n, reason, s2)
            qa = by_firm_type.get((fid, "investor_qa"), [])
            is_sz = any(c.startswith(("0", "3")) for c in listed_codes)
            span = sorted({r["period"] for r in qa})
            add(
                fid,
                tier,
                "investor_qa",
                ";".join(span) or "*",
                len(qa),
                "no Q&A returned" + step_note,
                "irm.cninfo.com.cn (public API returns recent months only)"
                if is_sz
                else "sns.sseinfo.com (public feed covers the last month only; history not exposed without login)",
            )

        # prospectus and inquiry replies (registration-system IPO filings, 2019 on), and cninfo-titled ones
        for cls in ("prospectus", "inquiry_reply"):
            rs = by_firm_type.get((fid, cls), [])
            ran = [k for k in state if k.startswith(fid + ":review:") or k.startswith(fid + ":ipo_titles:")]
            if rs:
                for p in sorted({r["period"] for r in rs}, reverse=True):
                    add(fid, tier, cls, p, len(got[(fid, cls, p)]), "", ";".join(sorted({r["source"] for r in rs})))
            elif ran:
                add(
                    fid,
                    tier,
                    cls,
                    "*",
                    0,
                    "none located (listed before 2019 or no registration-system filing)" + step_note,
                    "SSE/SZSE review sites; cninfo title search",
                )

        for cls in ("bond_prospectus",):
            if (fid, cls) in MANUAL:
                reason, src = MANUAL[(fid, cls)]
                add(fid, tier, cls, "*", len(by_firm_type.get((fid, cls), [])), reason, src)

        if fid == "huawei":
            for y in range(today.year - 1, 2017, -1):
                p = f"FY{y}"
                n = len(got.get((fid, "annual_report", p), []))
                fr = fails.get((fid, "annual_report", p))
                add(fid, tier, "annual_report", p, n, fr[0] if fr else "not located", "huawei.com")
    return rows


def main() -> int:
    """Write docs/corpus/coverage_cn.csv from the CN manifest, failure log and pull state."""
    from pipeline.corpus.cn import STATE, load_firms

    def read(p: Path) -> list[dict]:
        if not p.exists():
            return []
        with open(p, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    rows = build_rows(load_firms(), read(MANIFEST), read(FAILURES), state, date.today())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} coverage rows, {sum(r['found'] for r in rows)} found -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
