"""China's share of US imports of sintered NdFeB magnets (HTS 8505.11.0070) by VALUE, by year, and the unit values
of the Chinese and the non-Chinese magnets, from the raw layer's US Census copies, as the evidence rows of collection DY1 (the observable
that bears on the grade mix behind west.dy_magnet.origin_share: the share of the dysprosium-grade magnets that are Chinese-made;
D221).

Collection MG1 (pipeline/evidence/census_mg1.py) reads the same files by weight. No Census line splits sintered NdFeB by
grade; a share by value weights each kilogram by its price, and dysprosium- and terbium-bearing (high-coercivity) grades cost more a
kilogram, so the value share leans toward the high grades. It is a proxy (price also follows size, shape, coating and tolerance), not
a measurement of the Dy-grade share.

Source (raw layer, hashes in raw/manifests/trade.csv): US Census international trade API, general imports by country, HS10, one
response a year: raw/trade/census/CTY_CODE+CTY_NAME+I_COMM_<year>_HS10_850511*_<hash>.json (2023-2025 whole years, 2026 January-August).

Formulas, declared over the files' rows (I_COMMODITY = 8505110070; GEN_VAL_MO in US dollars, GEN_QY2_MO in KG):
  china_v(y) = sum over the months of y of GEN_VAL_MO where CTY_CODE = 5700 (CHINA); all_v(y) the same for CTY_CODE '-' (TOTAL)
  share(y)   = china_v(y) / all_v(y)
  uv_china(y) = china_v(y) / china_kg(y); uv_other(y) = (all_v(y) - china_v(y)) / (all_kg(y) - china_kg(y))   ($ a kg)
Nothing is fetched.

Usage: python -m pipeline.evidence.census_dy1 [--write evidence/hillclimb/dy1_claims.csv]   (prints the table; --write the claims)
"""

from __future__ import annotations

import argparse
import json

import pandas as pd

from .census_mg1 import CHINA, LINE, TOTAL, YEARS, _file, _raw_rows


def monthly(years: list[str] = YEARS) -> pd.DataFrame:
    """Value ($) and weight (kg) from China and from all countries by month (index YYYY-MM), with the file each month was read from."""
    rows = []
    for y in years:
        f = _file(y)
        data = json.loads(f.read_text())
        h = data[0]
        ix = {k: h.index(k) for k in ("CTY_CODE", "I_COMMODITY", "GEN_VAL_MO", "GEN_QY2_MO", "UNIT_QY2", "time")}
        for r in data[1:]:
            if r[ix["I_COMMODITY"]] != LINE or r[ix["CTY_CODE"]] not in (CHINA, TOTAL):
                continue
            if r[ix["UNIT_QY2"]] != "KG":
                raise ValueError(f"unexpected unit {r[ix['UNIT_QY2']]} in {f.name}")
            who = "china" if r[ix["CTY_CODE"]] == CHINA else "all"
            rows.append(dict(month=r[ix["time"]], who=who, usd=float(r[ix["GEN_VAL_MO"]]), kg=float(r[ix["GEN_QY2_MO"]]), file=f.name))
    d = pd.DataFrame(rows)
    m = d.pivot_table(index="month", columns="who", values=["usd", "kg"], aggfunc="sum")
    m.columns = [f"{who}_{x}" for x, who in m.columns]
    m["file"] = d.groupby("month").file.first()
    return m.sort_index()


def annual(m: pd.DataFrame) -> pd.DataFrame:
    """By year: China's share by value and by weight, the unit values ($/kg) of the Chinese and the non-Chinese magnets, months counted."""
    y = m.assign(year=m.index.str[:4]).groupby("year")
    s = y[["china_usd", "all_usd", "china_kg", "all_kg"]].sum()
    a = pd.DataFrame(
        {
            "months": y.size(),
            "share_value": s.china_usd / s.all_usd,
            "share_weight": s.china_kg / s.all_kg,
            "uv_china": s.china_usd / s.china_kg,
            "uv_other": (s.all_usd - s.china_usd) / (s.all_kg - s.china_kg),
            "china_musd": s.china_usd / 1e6,
            "all_musd": s.all_usd / 1e6,
        }
    )
    a["uv_ratio"] = a.uv_other / a.uv_china
    return a


SOURCE = (
    "US Census Bureau international trade API, general imports by country of origin, HS10 8505.11.0070 (sintered "
    "neodymium-iron-boron permanent magnets), monthly, 2023 to August 2026, general imports value (GEN_VAL_MO) and second quantity "
    "(GEN_QY2_MO, kg) (raw copies raw/trade/census/CTY_CODE+CTY_NAME+I_COMM_<year>_HS10_850511*.json, pulled 2026-10-08)"
)
SCOPE = (
    "Bare magnets imported as such; magnets inside imported motors, fans, compressors and other goods are not in this line. The "
    "line does not split grades: the share by value weights each kilogram by its customs value, so it leans toward the costlier "
    "(dysprosium- and terbium-bearing, high-coercivity) grades, but price also follows size, shape, coating and tolerance."
)


def claims(m: pd.DataFrame) -> list[dict]:
    """The DY1 claims (template rows) from the monthly series."""
    a = annual(m)
    base = dict(
        low="",
        high="",
        uncertainty_type="point",
        quote_en="",
        source_type="official statistics",
        provenance="official",
        grade="A",
        depends_on="",
        verifier_status="unverified",
        verifier_notes="",
        supersedes="",
        unit="share",
        url="local:raw/trade/census",
        date="2026-10-08",
    )
    out = []
    for i, y in enumerate(YEARS, start=1):
        r = a.loc[y]
        last = m[m.index.str[:4] == y].index.max()
        span = y if int(r.months) == 12 else f"{y} January-{pd.Timestamp(last + '-01').month_name()}"
        out.append(
            {
                **base,
                "claim_id": f"DY1-{i:03d}",
                "item": f"customs / US / sintered NdFeB magnets (HTS {LINE}) / China share by value {span}",
                "quantity": f"China's share of US general imports of sintered NdFeB magnets (HTS 8505.11.0070) by customs value, {span}: "
                f"${r.china_musd:,.1f}m from China of ${r.all_musd:,.1f}m from all countries = {r.share_value:.3f} (by weight "
                f"{r.share_weight:.3f}; {int(r.months)} months). Unit value: China ${r.uv_china:.1f}/kg, all other countries "
                f"${r.uv_other:.1f}/kg ({r.uv_ratio:.2f} times China's)",
                "value": f"{r.share_value:.3f}",
                "as_of": last,
                "source_title": SOURCE,
                "page_or_figure": f"I_COMMODITY={LINE}, CTY_CODE in [5700 CHINA, '-' TOTAL FOR ALL COUNTRIES], GEN_VAL_MO (USD) and "
                f"GEN_QY2_MO (KG), time {y}-01 to {last}; file {m.loc[last, 'file']}",
                "quote": _raw_rows(str(m.loc[last, "file"]), last),
                "derivation": "share = sum of the months' GEN_VAL_MO for CTY_CODE 5700 (CHINA) / sum for CTY_CODE '-' (TOTAL FOR ALL "
                "COUNTRIES), I_COMMODITY 8505110070, over the year's months in the raw file; unit values = the sums of GEN_VAL_MO over "
                "the sums of GEN_QY2_MO, for China and for the total less China. Script: pipeline/evidence/census_dy1.py (monthly, "
                "annual). Quote: the China and all-countries records of the year's last month.",
                "notes": "Hill-climb DY (west.dy_magnet.china_share split into exposure x origin_share). "
                + SCOPE
                + " The same files by weight are MG1; B10-032 gives the HS6 850511 value shares (75.2%, 72.4%, 67.5%), a wider line.",
            }
        )
    return out


def main() -> None:
    """Print the annual series and, with --write, write the DY1 claims CSV."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", default="", help="write the DY1 claims CSV here")
    args = ap.parse_args()
    m = monthly()
    pd.set_option("display.width", 200)
    print(annual(m).round(3).to_string())
    if args.write:
        from .ingest import TEMPLATE_COLUMNS

        rows = claims(m)
        pd.DataFrame(rows)[TEMPLATE_COLUMNS].to_csv(args.write, index=False)
        print(f"\nwrote {len(rows)} claims to {args.write}")


if __name__ == "__main__":
    main()
