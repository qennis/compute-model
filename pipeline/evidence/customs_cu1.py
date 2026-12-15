"""China's customs counts of front-end tool imports (HS 8486.20, 8-digit lines, unit 'u' = machines), from the raw layer, as
the evidence rows of collection CU1 (D-HC-07).

Sources (raw layer, hashes in raw/manifests/trade.csv):
- UN Comtrade tariff-line data, reporter China (156), imports: raw/trade/comtrade_tl/tl_A-HS_156_<year>_8486+...json (annual,
  2019-2025) and tl_M-HS_156_<months>_8486+...json (monthly, 2019-01 to 2024-12).
- China customs (GACC) portal exports saved by hand: raw/trade/gacc/gacc_import_A_<year>.csv (84862031/39, 2024-01 to 2026-08) and
  gacc_import_D_<year>.csv (every other 8486.20 line, 2025-01 to 2025-11 and 2026-01 to 2026-08). GB18030, USD.

Every count sums the line's units over partners, leaving out partner China itself (re-imports of goods made in China; Hong Kong and
Taiwan are partners like any other). Comtrade gives the calendar years 2019-2025 and the quarters to 2024Q4; GACC gives the months of
2025 and 2026 (2025Q4 for the D lines is Comtrade's 2025 total less GACC's January-September). Nothing is fetched.

Usage: python -m pipeline.evidence.customs_cu1 [--write evidence/hillclimb/cu1_claims.csv]   (prints the tables; --write the claims)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "trade"

# The model's groups' customs lines (HS 8486.20, China's 8-digit lines; descriptions from trade_data/HS_MAPPING.md)
LINES: dict[str, tuple[list[str], str]] = {
    "litho": (
        ["84862031", "84862039"],
        "lithography machines (steppers 84862031 + other lithography 84862039, summed: the 2023 reclassification moved scanners between them)",
    ),
    "dry_etch": (["84862041"], "plasma dry etch"),
    "other_etch": (["84862049"], "other etch and strip"),
    "cvd": (["84862021"], "CVD deposition"),
    "pvd": (["84862022"], "PVD deposition"),
    "other_dep": (["84862029"], "other deposition"),
    "thermal": (["84862010"], "oxidation, diffusion, annealing and other thermal"),
    "implant": (["84862050"], "ion implanters"),
    "other": (["84862090"], "other 8486.20 machines (holds coater/developers, which have no line of their own)"),
}
# Lithography from the Netherlands (ASML's DUV scanners, immersion and dry, and its i-line): the front-end scanner subset of "litho"
GROUPS = [*LINES, "litho_nl"]
YEARS = list(range(2019, 2026))


def _comtrade() -> pd.DataFrame:
    """Comtrade tariff-line records of China's 8486.20 imports: line, partner ISO, freq, period (YYYY or YYYYMM), units, USD, file."""
    rows = []
    for f in sorted((RAW / "comtrade_tl").glob("tl_[AM]-HS_156_*_8486+841410+848180+90261_M_true_*.json")):
        for r in json.loads(f.read_text())["data"]:
            if str(r["cmdCode"]).startswith("848620") and r["flowCode"] == "M":
                rows.append(
                    dict(
                        line=str(r["cmdCode"]),
                        partner=r["partnerISO"],
                        freq=r["freqCode"],
                        period=str(r["period"]),
                        units=float(r["qty"] or 0),
                        usd=float(r["primaryValue"] or 0),
                        unit=r["qtyUnitAbbr"],
                        file=f.name,
                    )
                )
    # A file holds several records per partner and period (China files them by month even in the annual series), and the files do
    # not overlap (one per year, one per three months; the extra 2025 file 848620+370790 is not matched): every record is summed.
    return pd.DataFrame(rows)


def _gacc() -> pd.DataFrame:
    """GACC portal records of China's 8486.20 imports by month: line, partner (Chinese name), period YYYYMM, units, USD, file."""
    out = []
    for f in sorted((RAW / "gacc").glob("gacc_import_[AD]_202*.csv")):
        d = pd.read_csv(f, encoding="gb18030", dtype=str)
        d = d[d["商品编码"].str.startswith("848620")]
        out.append(
            pd.DataFrame(
                dict(
                    line=d["商品编码"],
                    partner=d["贸易伙伴名称"],
                    freq="M",
                    period=d["数据年月"],
                    units=d["第一数量"].str.replace(",", "").astype(float),
                    usd=d["美元"].str.replace(",", "").astype(float),
                    unit=d["第一计量单位"],
                    file=f.name,
                )
            )
        )
    return pd.concat(out, ignore_index=True)


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(Comtrade records, GACC records), partner China (re-imports) left out of both; GACC's Netherlands is written NLD."""
    c, g = _comtrade(), _gacc()
    g["partner"] = g.partner.replace({"荷兰": "NLD"})
    return c[c.partner != "CHN"], g[g.partner != "中国"]


def _codes(grp: str) -> list[str]:
    return LINES["litho" if grp == "litho_nl" else grp][0]


def _rows(d: pd.DataFrame, grp: str) -> pd.DataFrame:
    """The records of a group's lines (litho_nl: the lithography lines, partner the Netherlands)."""
    d = d[d.line.isin(_codes(grp))]
    return d[d.partner == "NLD"] if grp == "litho_nl" else d


def annual(c: pd.DataFrame, g: pd.DataFrame) -> pd.DataFrame:
    """Units a year by group (rows) for 2019-2025 (Comtrade) and '2026H' = 2026 January-August (GACC)."""
    out = {}
    for grp in GROUPS:
        a = _rows(c[c.freq == "A"], grp).groupby("period").units.sum()
        row = {str(y): float(a.get(str(y), 0.0)) for y in YEARS}
        row["2026H"] = float(_rows(g[g.period.str.startswith("2026")], grp).units.sum())
        out[grp] = row
    return pd.DataFrame(out).T


def quarterly(c: pd.DataFrame, g: pd.DataFrame) -> pd.DataFrame:
    """Units a quarter by group, 2023Q1-2026Q2, one source per line and month: GACC's month where its export has the line's month
    (the A lines from 2024-01, the D lines from 2025-01), else Comtrade's (its months run to 2024-12); never both (FIX-052: the A lines'
    2024 months were counted from both). A 2025 quarter GACC lacks a month of (2025Q4 for the D lines, whose export stops at 2025-11)
    is Comtrade's 2025 total less GACC's other 2025 quarters."""
    cm = c[(c.freq == "M") & (c.period < "202501")]
    have = set(zip(g.line, g.period))
    m = pd.concat([cm[[(x, p) not in have for x, p in zip(cm.line, cm.period)]], g])
    m = m[(m.period >= "202301") & (m.period <= "202606")].copy()
    m["q"] = m.period.str[:4] + "Q" + ((m.period.str[4:6].astype(int) - 1) // 3 + 1).astype(str)
    months = m.groupby(["line", "q"]).period.nunique()
    quarters = sorted(m.q.unique())
    out = {}
    for grp in GROUPS:
        s = _rows(m, grp).groupby("q").units.sum()
        full = {q: float(s.get(q, 0.0)) for q in quarters}
        short = [q for q in full if q.startswith("2025") and 0 < min(months.get((code, q), 0) for code in _codes(grp)) < 3]
        if len(short) > 1:
            raise ValueError(f"{grp}: more than one 2025 quarter incomplete: {short}")
        if short:
            total = _rows(c[(c.freq == "A") & (c.period == "2025")], grp).units.sum()
            full[short[0]] = float(total - sum(v for k, v in full.items() if k.startswith("2025") and k not in short))
        out[grp] = full
    return pd.DataFrame(out).T


def rate(series: dict[str, float], pace_years: list[str], fleet_years: list[str]) -> float:
    """A line's import pace relative to its fleet proxy, a year: the mean annual units over `pace_years` ('2026H', January-August, is
    annualised x 12/8) over the units imported in `fleet_years` (imports since the first of them; retirements are not observed)."""
    pace = sum(series[y] * (12.0 / 8.0 if y == "2026H" else 1.0) for y in pace_years) / len(pace_years)
    return pace / sum(series[y] for y in fleet_years)


# pace window -> (pace years, fleet years): each pace over the imports since 2019 to the end of its window (2025 for 2026H)
WINDOWS = {
    "2023": (["2023"], YEARS[:5]),
    "2024": (["2024"], YEARS[:6]),
    "2025": (["2025"], YEARS),
    "2024-25": (["2024", "2025"], YEARS),
    "2026H": (["2026H"], YEARS),
}
DENOMINATORS = {"model": "the model's litho.M0 / litho.N_W0", "litho_nl": "Dutch lithography's", "litho": "all lithography's"}


def ratios(a: pd.DataFrame, litho_model_rate: float) -> pd.DataFrame:
    """M0_rel readings: a group's customs pace-to-cumulative over three lithography rates, a year: the model's own (litho.M0 /
    litho.N_W0, ArFi at Chinese-owned fabs), lithography from the Netherlands (ASML's scanners) and all lithography, the last two from
    customs over the same windows."""
    ser = {grp: {k: float(v) for k, v in a.loc[grp].items()} for grp in a.index}
    rows = []
    for grp in a.index:
        for w, (p, f) in WINDOWS.items():
            fy = [str(y) for y in f]
            r = rate(ser[grp], p, fy)
            den = {"model": litho_model_rate, "litho_nl": rate(ser["litho_nl"], p, fy), "litho": rate(ser["litho"], p, fy)}
            rows.append(dict(group=grp, window=w, rate=r, **{f"over_{k}": r / den[k] for k in DENOMINATORS}))
    return pd.DataFrame(rows)


# --- the claims ---------------------------------------------------------------------------------------------------------------


def _raw_record(file: str, line: str, partner: str, period: str) -> str:
    """The largest-units Comtrade record of a line, partner and period exactly as the raw file writes it (compact JSON), for the quote."""
    text = (RAW / "comtrade_tl" / file).read_text()
    recs = [r for r in json.loads(text)["data"] if str(r["cmdCode"]) == line and r["partnerISO"] == partner and str(r["period"]) == period]
    if not recs:
        raise KeyError((file, line, partner, period))
    s = json.dumps(max(recs, key=lambda r: r["qty"] or 0), separators=(",", ":"), ensure_ascii=False)
    if s not in text:
        raise ValueError(f"record not written verbatim in {file}")
    return s


def _raw_gacc_line(file: str, line: str, period: str, partner: str = "") -> str:
    """The first GACC row of a line and month (and partner), as the raw file writes it (decoded from GB18030), for the quote."""
    for row in (RAW / "gacc" / file).read_bytes().decode("gb18030").splitlines():
        if f'"{period}","{line}"' in row and (not partner or f'"{partner}"' in row):
            return row.rstrip(",")
    raise KeyError((file, line, period, partner))


SOURCE = (
    "UN Comtrade tariff-line data, reporter China (156), imports, HS 8486.20 8-digit lines, 2019-2025 (raw copies "
    "raw/trade/comtrade_tl/tl_[AM]-HS_156_*_8486+841410+848180+90261_M_true_*.json); China customs (GACC) statistics portal exports, "
    "2024-01 to 2026-08 (raw/trade/gacc/gacc_import_A_*.csv, gacc_import_D_*.csv)"
)
SCOPE = (
    "Imports for every fab in China (foreign-owned included) and every node and device type (logic, memory, power, LED, MEMS), new "
    "and used; partner China (re-imports) left out. Units are machines (Comtrade 'u', GACC 台)."
)
NOTES = {
    "cvd": " 2019's 30,328 CVD units (US$1.94bn, about $64k a machine against $1-3m in 2020-25) is a quantity error in the statistic, so "
    "CVD's cumulative count is not usable.",
    "implant": " 2022's 2,423 implanters (170-553 in the other years) is a quantity error in the statistic, so implant's cumulative count is not usable.",
    "litho": " The lines hold every lithography machine: in 2025 the Netherlands sent 207 at $47m each, Japan 279 at $2.4m, Germany 116 at "
    "$0.6m; most of the count is not front-end scanners.",
    "litho_nl": " ASML's scanners of every kind (immersion and dry DUV, i-line), for every fab in China.",
}
ROLES = {
    "dry_etch": "The model's etch group (plasma chambers and RF: china.subsystems etch) is read as this line.",
    "other_etch": "Context only: wet etch and strip, not the model's etch group.",
    "other": "Context only: a superset of the model's track group (coater/developers) with every other 8486.20 machine.",
}


def claims(c: pd.DataFrame, g: pd.DataFrame, litho_model_rate: float) -> list[dict]:
    """The CU1 claims (template rows): annual and quarterly units and the M0_rel readings."""
    a, q = annual(c, g), quarterly(c, g)
    r = ratios(a, litho_model_rate)
    base = dict(
        low="",
        high="",
        uncertainty_type="",
        quote_en="",
        source_type="official statistics",
        provenance="official",
        verifier_status="unverified",
        verifier_notes="",
        supersedes="",
        depends_on="",
    )
    out: list[dict] = []
    ids: dict[str, str] = {}
    for grp in GROUPS:
        cid = ids[grp] = f"CU1-{len(out) + 1:03d}"
        codes = _codes(grp)
        desc = "lithography machines from the Netherlands (ASML)" if grp == "litho_nl" else LINES[grp][1]
        s = a.loc[grp]
        tfile, tline, tpartner = _rows(c[(c.freq == "A") & (c.period == "2025")], grp).groupby(["file", "line", "partner"]).units.sum().idxmax()
        gfile = "gacc_import_A_2026.csv" if grp.startswith("litho") else "gacc_import_D_2026.csv"
        quote = (
            _raw_record(str(tfile), str(tline), str(tpartner), "2025") + "\n" + _raw_gacc_line(gfile, codes[-1], "202601", "荷兰" if grp == "litho_nl" else "")
        )
        cum = sum(s[str(y)] for y in YEARS)
        per_litho = "; ".join(f"{y} {s[y] / a.loc['litho', y]:.2f} / {s[y] / a.loc['litho_nl', y]:.2f}" for y in ("2023", "2024", "2025", "2026H"))
        qs = q.loc[grp]
        lit = grp.startswith("litho")  # GACC's A export (the lithography lines) starts at 2024-01, the D export at 2025-01
        q_mean = qs[[k for k in qs.index if k[:4] in ("2023", "2024", "2025")]].mean()
        out.append(
            {
                **base,
                "claim_id": cid,
                "item": f"customs / CN_ALL / {grp} ({'+'.join(codes)})",
                "quantity": f"China's imports of {desc}, tariff line(s) {'+'.join(codes)}, machines a year: 2019-2025 "
                + "/".join(f"{s[str(y)]:.0f}" for y in YEARS)
                + f"; 2026 January-August {s['2026H']:.0f}; cumulative 2019-2025 "
                f"{cum:.0f}. By quarter 2023Q1-2026Q2: "
                + ", ".join(f"{k} {v:.0f}" for k, v in qs.items())
                + f" (mean 2023-2025 {q_mean:.1f} a quarter). Machines per lithography machine imported (all / from the Netherlands), "
                "2023, 2024, 2025, 2026 January-August: " + per_litho,
                "value": f"{s['2025']:.0f}",
                "unit": "units/yr (customs)",
                "as_of": "2026-08",
                "source_title": SOURCE,
                "url": "local:raw/trade/comtrade_tl",
                "date": "2026-10-08",
                "page_or_figure": f"Comtrade records reporterCode=156 flowCode=M cmdCode in {codes}"
                + (" partnerISO=NLD" if grp == "litho_nl" else "")
                + f" (freqCode A for the years, M for the {'2023' if lit else '2023-2024'} quarters); "
                f"GACC rows 商品编码 in {codes}"
                + (" 贸易伙伴名称=荷兰" if grp == "litho_nl" else "")
                + (", 2024-01 to 2026-08" if lit else ", 2025-01 to 2026-08"),
                "quote": quote,
                "grade": "A",
                "derivation": "sums of units over partner records (partner China left out): years from Comtrade's annual records "
                "(2019-2025) and GACC's months (2026 January-August); quarters from "
                + (
                    "GACC's months where its export has the line's month (2024-2026), else Comtrade's (2023), never both (FIX-052; "
                    if lit
                    else "Comtrade's months (2023-2024) and GACC's (2025-2026; "
                )
                + "a 2025 quarter GACC lacks a month of is Comtrade's 2025 total less GACC's other 2025 quarters); cumulative = sum of "
                f"2019-2025; per lithography machine = the year's units over litho's ({ids.get('litho', cid)}) and over litho_nl's "
                "(the Dutch row of this collection). Script: pipeline/evidence/customs_cu1.py (annual, quarterly). Quote: the "
                "largest-units 2025 Comtrade record of the largest partner, and the first GACC row of 2026-01.",
                "notes": "Hill-climb CU (D-HC-07). " + SCOPE + NOTES.get(grp, ""),
            }
        )
    for grp in ROLES:
        rr = r[r.group == grp].set_index("window")
        vals = rr[[f"over_{k}" for k in DENOMINATORS]]
        readings = " ".join(f"Over {label} rate: " + ", ".join(f"{w} {rr.loc[w, f'over_{k}']:.2f}" for w in WINDOWS) + "." for k, label in DENOMINATORS.items())
        out.append(
            {
                **base,
                "claim_id": f"CU1-{len(out) + 1:03d}",
                "item": f"customs / CN_ALL / {grp} M0_rel readings",
                "quantity": f"{grp} ({'+'.join(_codes(grp))}): import pace a year over imports since 2019, divided by a lithography "
                f"rate, as <group>.M0_rel is written (the model's litho rate = {litho_model_rate:.3f} a year). {readings} Own rate: "
                + ", ".join(f"{w} {rr.loc[w, 'rate']:.3f}" for w in WINDOWS)
                + " a year.",
                "value": f"{rr.loc['2024-25', 'over_model']:.2f}",
                "low": f"{vals.min().min():.2f}",
                "high": f"{vals.max().max():.2f}",
                "unit": "ratio",
                "as_of": "2026-08",
                "uncertainty_type": "derived",
                "source_title": SOURCE,
                "url": "local:raw/trade/comtrade_tl",
                "date": "2026-10-08",
                "page_or_figure": "",
                "quote": "",
                "grade": "C",
                "depends_on": f"{ids[grp]};{ids['litho']};{ids['litho_nl']}",
                "derivation": "rate = mean annual units of the pace window / units imported from 2019 to the end of the window (2025 for "
                "2026 January-August, annualised x 12/8); reading = rate / a lithography rate: the model's (4 x litho.M0 / litho.N_W0, "
                "the params' centrals 16 and 390), Dutch lithography's or all lithography's over the same window. value = over the "
                "model's rate, 2024-25; low and high = the least and greatest of the 15 readings (5 windows x 3 denominators). Script: "
                "pipeline/evidence/customs_cu1.py (ratios).",
                "notes": "Hill-climb CU (D-HC-07). Grade C: the counts are grade A, but a reading rests on a fleet proxy (imports since "
                "2019; earlier imports, domestic tools and retirements are not observed) and covers every fab and node in China, while "
                "the model's group is the fleet serving the ArFi scanners at Chinese-owned fabs. The denominators bracket that scope: "
                "the model's ArFi rate, ASML's scanners (front-end, all nodes), all lithography (most of it back-end, mask and mature "
                "machines). " + ROLES[grp],
            }
        )
    return out


def main() -> None:
    """Print the customs tables and, with --write, write the CU1 claims CSV."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", default="", help="write the CU1 claims CSV here")
    ap.add_argument("--litho-rate", type=float, default=4 * 16 / 390, help="the model's litho.M0 / litho.N_W0, a year (the centrals)")
    args = ap.parse_args()
    c, g = load()
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    a = annual(c, g)
    print("Units a year (partner China left out); 2026H = 2026 January-August\n", a.round(0))
    print("\nUnits a quarter\n", quarterly(c, g).round(0))
    print("\nM0_rel readings\n", ratios(a, args.litho_rate).round(3).to_string())
    if args.write:
        from .ingest import TEMPLATE_COLUMNS

        rows = claims(c, g, args.litho_rate)
        pd.DataFrame(rows)[TEMPLATE_COLUMNS].to_csv(args.write, index=False)
        print(f"\nwrote {len(rows)} claims to {args.write}")


if __name__ == "__main__":
    main()
