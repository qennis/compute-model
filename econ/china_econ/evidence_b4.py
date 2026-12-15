"""The claims of collection B4 for idle_stockpile_cost and realloc_cost, in the claims template, for the ingest script
(CONVENTIONS section 1): python -m econ.china_econ.evidence_b4 OUT.csv, then
python -m pipeline.evidence.ingest OUT.csv --collection B4 --extractor "lane B4" --verifier "lane B4 checker" --no-fetch.

Customs rows (CEB4-001..CEB4-008) are computed here from the repository's cleaned customs table (trade_data/clean_v2/
china_monthly_spliced.parquet: UN Comtrade tariff lines 2019-2024, China customs (GACC) portal exports 2025-2026; raw files hashed
in raw/manifests/trade.csv and trade_v2.csv), so the numbers are reproducible from the repository; they carry no web URL and so no
quote (a data series has no sentence to quote); the derivation column says how each is computed. Filing rows (CEB4-010..CEB4-018) are
read from annual reports in the corpus pull (raw/filings/, by payload SHA-256) with verbatim quotes the ingest checks exactly.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TRADE = ROOT / "trade_data" / "clean_v2" / "china_monthly_spliced.parquet"
SRC = "China customs imports by HS code and partner (trade_data/clean_v2/china_monthly_spliced.parquet: UN Comtrade tariff lines 2019-2024, GACC portal 2025-2026)"
CUT_ORIGINS = ("USA", "NLD", "JPN", "KOR", "SGP")  # the mirror M's levers (US, NL, JP, KR, SG)
SMIC25 = dict(
    url="http://static.cninfo.com.cn/finalpage/2026-03-27/1225037057.PDF",
    corpus_sha256="c022cf9323967f66a239ce4f60b30507bc341db6e660a53db9c2966a9ef35531",
    source_title="中芯国际2025年年度报告 (SMIC 2025 annual report, A-share), cninfo 2026-03-27",
    date="2026-03-27",
    source_type="annual report",
    provenance="official",
)
HH25 = dict(
    url="http://static.cninfo.com.cn/finalpage/2026-03-27/1225039291.PDF",
    corpus_sha256="cfa3a9f72f185f97896f3d040bb215cc00688f19f7b23f0fa0c96b705d6b4e04",
    source_title="华虹半导体有限公司2025年年度报告 (Hua Hong Semiconductor 2025 annual report, A-share), cninfo 2026-03-27",
    date="2026-03-27",
    source_type="annual report",
    provenance="official",
)


def _imports():
    """China's import rows of the cleaned customs table, with year (yr) and HS code (h) as strings."""
    d = pd.read_parquet(TRADE)
    d = d[d.flow == "M"].copy()
    d["yr"] = d.period.astype(str).str[:4]
    d["h"] = d.hs_code.astype(str)
    return d


def customs_claims():
    """The customs claim rows CEB4-001..CEB4-008, computed from the cleaned customs table."""
    d = _imports()
    out = []
    tools = d[d.h.str.startswith("848620")]
    parts = d[d.h.str.startswith("848690")]
    by_yr = lambda x: x.groupby("yr").value_usd.sum() / 1e9  # noqa: E731
    ty, py = by_yr(tools), by_yr(parts)
    n26 = tools[tools.yr == "2026"].period.nunique()
    t26, p26 = ty["2026"] * 12 / n26, py["2026"] * 12 / n26
    series = lambda s: "; ".join(f"{y} {v:.2f}" for y, v in s.items())  # noqa: E731
    tc = (ty["2024"] + ty["2025"] + t26) / 3
    out.append(
        dict(
            claim_id="CEB4-001",
            quantity="China's imports of front-end wafer-fab tools (HS 8486.20), annual pace 2024-2026",
            item="china tools / imports",
            value=f"{tc:.2f}",
            low=f"{min(ty['2024'], ty['2025'], t26):.2f}",
            high=f"{max(ty['2024'], ty['2025'], t26):.2f}",
            unit="USD bn / year",
            uncertainty_type="range of annual values",
            as_of=f"2026 (Jan-{n26:02d})",
            grade="A",
            derivation=f"Sum over partners of China-reported imports, HS 848620xx. By year (USD bn): {series(ty)} (2026 = {n26} months; annualised {t26:.2f}). Value: mean of 2024, 2025 and annualised 2026; low/high: their min and max.",
        )
    )
    pc = (py["2024"] + py["2025"] + p26) / 3
    out.append(
        dict(
            claim_id="CEB4-002",
            quantity="China's imports of parts of wafer-fab tools (HS 8486.90), annual pace 2024-2026",
            item="china parts / imports",
            value=f"{pc:.2f}",
            low=f"{min(py['2024'], py['2025'], p26):.2f}",
            high=f"{max(py['2024'], py['2025'], p26):.2f}",
            unit="USD bn / year",
            uncertainty_type="range of annual values",
            as_of=f"2026 (Jan-{n26:02d})",
            grade="A",
            derivation=f"As CEB4-001 for HS 848690xx. By year (USD bn): {series(py)} (2026 annualised {p26:.2f}). Agrees with TD-001 for 2019-2025.",
        )
    )
    for cid, x, what in (("CEB4-003", tools, "front-end tools (HS 8486.20)"), ("CEB4-004", parts, "tool parts (HS 8486.90)")):
        s = x[x.yr == "2025"].groupby("partner").value_usd.sum()
        s = s / s.sum()
        lo = sum(s.get(k, 0.0) for k in CUT_ORIGINS)
        mid = lo + s.get("MYS", 0.0)
        hi = mid + sum(s.get(k, 0.0) for k in ("TWN", "AUT", "DEU"))
        top = ", ".join(f"{k} {v:.3f}" for k, v in s.sort_values(ascending=False).head(10).items())
        out.append(
            dict(
                claim_id=cid,
                quantity=f"Share of China's 2025 imports of {what} from the origins a mirror cut reaches",
                item="china tools / origin shares",
                value=f"{mid:.3f}",
                low=f"{lo:.3f}",
                high=f"{hi:.3f}",
                unit="share",
                uncertainty_type="derived bound",
                as_of="2025",
                grade="C",
                derivation=f"2025 origin shares by value: {top}. Low: US+NL+JP+KR+SG (the mirror's levers); value: plus Malaysia (US toolmakers' plants); high: plus Taiwan, Austria, Germany (made with US content or under the allies' rules). Data A; which origins a cut reaches is my reading (C).",
            )
        )
    cum = tools[tools.yr.between("2019", "2025")]
    by = cum.groupby("yr").value_usd.sum() / 1e9
    v7, v5 = by.sum(), by[by.index >= "2021"].sum()
    out.append(
        dict(
            claim_id="CEB4-005",
            quantity="Gross customs value of the front-end tools China imported over a tool's book life",
            item="china tools / fleet value",
            value=f"{v7:.1f}",
            low=f"{v5:.1f}",
            high=f"{v7 * 10 / 7:.1f}",
            unit="USD bn",
            uncertainty_type="derived bound",
            as_of="end 2025",
            grade="C",
            derivation=f"Sum of HS 8486.20 imports: 2019-2025 {v7:.1f} (seven years, the middle of SMIC's 5-10 year machinery life, CEB4-010); low 2021-2025 {v5:.1f} (five years, Hua Hong's 5-7, CEB4-011); high the seven-year sum scaled to ten years ({v7 * 10 / 7:.1f}). Gross of depreciation, at import value; includes the foreign-owned fabs' imports.",
        )
    )
    hs = cum.groupby("h").value_usd.sum()
    hs = hs / hs.sum()
    lit, etc = hs.get("84862031", 0) + hs.get("84862039", 0), hs.get("84862041", 0) + hs.get("84862049", 0)
    out.append(
        dict(
            claim_id="CEB4-006",
            quantity="Lithography and etch shares of China's 2019-2025 HS 8486.20 imports by value",
            item="china tools / mix",
            value=f"{lit:.4f}",
            low="",
            high="",
            unit="share",
            uncertainty_type="point",
            as_of="2019-2025",
            grade="B",
            derivation=f"By HS8 over 2019-2025: lithography (84862031 steppers + 84862039 other lithography equipment, which holds the scanners) {lit:.4f}; etch (84862041 + 84862049) {etc:.4f}. Etch share in notes.",
            notes=f"etch share {etc:.4f}",
        )
    )
    out.append(
        dict(
            claim_id="CEB4-008",
            quantity="Etch share of China's 2019-2025 HS 8486.20 imports by value",
            item="china tools / mix",
            value=f"{etc:.4f}",
            low="",
            high="",
            unit="share",
            uncertainty_type="point",
            as_of="2019-2025",
            grade="B",
            derivation=f"By HS8 over 2019-2025: etch (84862041 plasma dry etch + 84862049 other etch and strip) {etc:.4f} of the heading's value.",
        )
    )
    surge = ty[["2023", "2024", "2025"]].sum() - 3 * ty[["2021", "2022"]].mean()
    lit25 = d[(d.h == "84862039") & (d.yr == "2025")]
    out.append(
        dict(
            claim_id="CEB4-007",
            quantity="China's 2023-2025 tool import surge: HS 8486.20 imports above the 2021-2022 pace",
            item="china tools / stockpile size",
            value=f"{surge:.1f}",
            low="",
            high="",
            unit="USD bn",
            uncertainty_type="point",
            as_of="2025",
            grade="B",
            derivation=f"2023+2024+2025 = {ty[['2023', '2024', '2025']].sum():.1f} less three times the 2021-2022 mean ({ty[['2021', '2022']].mean():.2f}). An upper bound on a stock built ahead of controls: most of it was installed (capacity growth), and the warehoused part is unobserved (idle.warehoused.share).",
            notes=f"Prices: 2025 unit value of HS 84862039 (other lithography equipment: scanners of every kind, i-line to EUV, and other litho tools) {lit25.value_usd.sum() / lit25.qty.sum() / 1e6:.1f} M USD a unit ({int(lit25.qty.sum())} units); all HS 8486.20 {tools[tools.yr == '2025'].value_usd.sum() / tools[tools.yr == '2025'].qty.sum() / 1e6:.2f} M USD a unit.",
        )
    )
    for c in out:
        c.update(
            source_title=SRC,
            url="",
            date="2026-10-26",
            page_or_figure="computed by econ.china_econ.evidence_b4",
            source_type="customs statistics",
            provenance="official",
            verifier_status="unverified",
        )
    return out


def filing_claims():
    """The filing claim rows CEB4-010..CEB4-018, quoted from the annual reports in the corpus pull."""
    smic = [
        (
            "CEB4-010",
            "SMIC machinery and equipment depreciation life",
            "5",
            "10",
            "years",
            "第九节 五、21 固定资产 (2)折旧方法, p.142",
            "机器设备 年限平均法 5-10 年 0% 10%至 20%",
            "Machinery and equipment: straight line, 5-10 years, residual 0%, 10% to 20% a year.",
        ),
        (
            "CEB4-014",
            "SMIC USD bond coupon (2020, five years)",
            "2.693",
            "",
            "percent",
            "应付债券, p.185",
            "此债券票面固定年利率为 2.693%",
            "The bond's fixed annual coupon is 2.693%.",
        ),
        (
            "CEB4-015",
            "SMIC temporarily idle machinery, gross book value, end 2025",
            "444756",
            "",
            "RMB thousand",
            "固定资产 (2)暂时闲置的固定资产情况, p.170",
            "机器设备 444,756 421,815 22,941 - /",
            "Machinery: gross 444,756; accumulated depreciation 421,815; impairment 22,941; net 0 (RMB thousand).",
        ),
        (
            "CEB4-016",
            "SMIC machinery and equipment, gross book value, end 2025",
            "287152451",
            "",
            "RMB thousand",
            "固定资产 (1)固定资产情况, p.169",
            "4.期末余额 14,999,362 287,152,451 3,829,604 305,981,417",
            "Closing gross value: buildings 14,999,362; machinery 287,152,451; office 3,829,604; total 305,981,417 (RMB thousand).",
        ),
        (
            "CEB4-017",
            "SMIC: when tools under construction become fixed assets (and depreciation starts)",
            "",
            "",
            "",
            "第九节 五、22 在建工程, p.142",
            "机器设备 达到设计要求并完成试生产",
            "Machinery: when it meets the design requirements and has completed trial production.",
        ),
        (
            "CEB4-018",
            "SMIC construction in progress, end 2025",
            "92619139",
            "",
            "RMB thousand",
            "22.在建工程 项目列示, p.170",
            "在建工程 92,619,139 88,275,170",
            "Construction in progress 92,619,139 (end 2025), 88,275,170 (end 2024), RMB thousand.",
        ),
    ]
    hh = [
        (
            "CEB4-011",
            "Hua Hong machinery and equipment depreciation life",
            "5",
            "7",
            "years",
            "固定资产 (2).折旧方法",
            "机器设备 年限平均法 5-7 5.00% 13.60% - 19.00%",
            "Machinery and equipment: straight line, 5-7 years, residual 5%, 13.6% to 19.0% a year.",
        ),
        (
            "CEB4-012",
            "Hua Hong long-term borrowing interest rates, end 2025",
            "1.20",
            "5.35",
            "percent",
            "长期借款, p.151",
            "上述借款利率为 1.20%至 5.35%（2024 年 12 月 31 日：1.20%至 6.40%）",
            "The borrowings above bear interest at 1.20% to 5.35% (end 2024: 1.20% to 6.40%).",
        ),
        (
            "CEB4-013",
            "Hua Hong Wuxi asset group impairment test discount rate",
            "13",
            "",
            "percent",
            "固定资产 (5).固定资产的减值测试情况, p.135-136",
            "折现率：13%",
            "Discount rate 13% (Hua Hong Wuxi asset group, five-year forecast and the stable period).",
        ),
    ]
    out = []
    for src, rows in ((SMIC25, smic), (HH25, hh)):
        for cid, qty, lo_or_v, hi, unit, loc, quote, en in rows:
            two = bool(hi) and unit in ("years", "percent") and cid in ("CEB4-010", "CEB4-011", "CEB4-012")
            out.append(
                dict(
                    claim_id=cid,
                    quantity=qty,
                    item="china fabs / finance",
                    value="" if two else lo_or_v,
                    low=lo_or_v if two else "",
                    high=hi if two else "",
                    unit=unit,
                    uncertainty_type="stated range" if two else "point",
                    as_of="2025 (FY)",
                    page_or_figure=loc,
                    quote=quote,
                    quote_en=en,
                    grade="A",
                    verifier_status="unverified",
                    **src,
                )
            )
    return out


# Corrections after the check (validation/restructure/CHECK_b4.csv), as superseding rows (the evidence table is append-only): the printed
# page of three SMIC rows, the SMIC bond's repayment in 2025, and the HS 84862039 label. Values unchanged.
CORRECTIONS = {
    "CEB4-010": dict(page_or_figure="第九节 五、21 固定资产 (2)折旧方法, p.141 (printed page n / 232)"),
    "CEB4-014": dict(
        page_or_figure="应付债券, p.184 (printed page n / 232)",
        notes="The bond (2020, five years) was repaid in 2025: the same table books 本期偿还 4,311,584 and no closing balance. "
        "The coupon stands as the cost of SMIC's USD debt when issued, not as a live rate.",
    ),
    "CEB4-015": dict(page_or_figure="固定资产 (2)暂时闲置的固定资产情况, p.169 (printed page n / 232)"),
    "CEB4-006": dict(
        notes="Label corrected: HS 84862039 is 'other lithography equipment' (it holds the scanners, i-line to EUV, and other "
        "litho tools), not scanners alone. etch share in CEB4-008."
    ),
    "CEB4-007": dict(
        notes="Label corrected: HS 84862039 is 'other lithography equipment' (scanners of every kind and other litho tools); its "
        "2025 unit value is an average over that heading, not a scanner price."
    ),
}


def corrections():
    """The superseding rows <id>-c1: the original row (as this module builds it, ids CEB4-...) with the corrected fields."""
    rows = {r["claim_id"]: r for r in customs_claims() + filing_claims()}
    out = []
    for cid, fix in CORRECTIONS.items():
        r = dict(rows[cid])
        note = fix.get("notes", "Page locator corrected to the printed page (lane checker CHECK_b4).")
        r.update(fix, claim_id=f"{cid}-c1", supersedes=cid)
        r["notes"] = (str(rows[cid].get("notes") or "") + " " + note).strip()
        out.append(r)
    return out


def main() -> None:
    """Command line: write the claims (or, with --corrections, the superseding rows) to the last argument."""
    from pipeline.evidence.ingest import TEMPLATE_COLUMNS

    rows = corrections() if "--corrections" in sys.argv else customs_claims() + filing_claims()
    df = pd.DataFrame(rows)
    cols = TEMPLATE_COLUMNS + ["corpus_sha256"]
    for c in cols:
        if c not in df:
            df[c] = ""
    df[cols].fillna("").to_csv(sys.argv[-1], index=False)
    print(f"{len(df)} claims -> {sys.argv[-1]}")


if __name__ == "__main__":
    main()
