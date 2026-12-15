"""China's share of US imports of sintered NdFeB magnets (HTS 8505.11.0070) by year, from the raw layer's US Census copies, as the
evidence rows of collection MG1 (the measured factor of west.nd_magnet.china_share: west.nd_magnet.origin_share; D219).

Source (raw layer, hashes in raw/manifests/trade.csv): US Census international trade API, general imports by country, HS10, one
response a year: raw/trade/census/CTY_CODE+CTY_NAME+I_COMM_<year>_HS10_850511*_<hash>.json (2022-2025 whole years, 2026 January-August).
The project's own table of the same series, trade_data/out/C1_census_ndfeb_tonnes_monthly.csv (trade_data/scripts/analysis.py, census()),
is the cross-check: its monthly tonnes are these files' (tests/test_census_mg1.py).

Formulas, declared over the files' rows (I_COMMODITY = 8505110070, quantity GEN_QY2_MO in KG):
  china_t(y) = sum over the months of y of GEN_QY2_MO where CTY_CODE = 5700 (CHINA), / 1000
  all_t(y)   = sum over the months of y of GEN_QY2_MO where CTY_CODE = '-' (TOTAL FOR ALL COUNTRIES), / 1000
  share(y)   = china_t(y) / all_t(y); the months' shares china_t(m) / all_t(m) give the year's least and greatest month.
Nothing is fetched.

Usage: python -m pipeline.evidence.census_mg1 [--write evidence/hillclimb/mg1_claims.csv]   (prints the table; --write the claims)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "trade" / "census"
LINE = "8505110070"
CHINA, TOTAL = "5700", "-"
YEARS = ["2023", "2024", "2025", "2026"]  # 2026: January-August (the last month in the raw layer)


def _file(year: str) -> Path:
    found = sorted(RAW.glob(f"CTY_CODE+CTY_NAME+I_COMM_{year}_HS10_850511*_*.json"))
    if len(found) != 1:
        raise FileNotFoundError(f"expected one Census 850511 file for {year}, found {len(found)}")
    return found[0]


def monthly(years: list[str] = YEARS) -> pd.DataFrame:
    """Tonnes from China and from all countries by month (index YYYY-MM), with the file each month was read from."""
    rows = []
    for y in years:
        f = _file(y)
        data = json.loads(f.read_text())
        h = data[0]
        ix = {k: h.index(k) for k in ("CTY_CODE", "I_COMMODITY", "GEN_QY2_MO", "UNIT_QY2", "time")}
        for r in data[1:]:
            if r[ix["I_COMMODITY"]] != LINE or r[ix["CTY_CODE"]] not in (CHINA, TOTAL):
                continue
            if r[ix["UNIT_QY2"]] != "KG":
                raise ValueError(f"unexpected unit {r[ix['UNIT_QY2']]} in {f.name}")
            rows.append(dict(month=r[ix["time"]], who="china" if r[ix["CTY_CODE"]] == CHINA else "all", t=float(r[ix["GEN_QY2_MO"]]) / 1000, file=f.name))
    d = pd.DataFrame(rows)
    m = d.pivot_table(index="month", columns="who", values="t", aggfunc="sum")
    m["share"] = m.china / m["all"]
    m["file"] = d.groupby("month").file.first()
    return m.sort_index()


def annual(m: pd.DataFrame) -> pd.DataFrame:
    """By year: tonnes from China and from all, the share, the months counted and the least and greatest month's share."""
    y = m.assign(year=m.index.str[:4]).groupby("year")
    a = pd.DataFrame(
        {
            "china_t": y.china.sum(),
            "all_t": y["all"].sum(),
            "months": y.share.size(),
            "min_month": y.share.idxmin(),
            "min_share": y.share.min(),
            "max_month": y.share.idxmax(),
            "max_share": y.share.max(),
        }
    )
    a["share"] = a.china_t / a.all_t
    return a


def _raw_rows(file: str, month: str) -> str:
    """The China and all-countries records of the line for one month, exactly as the raw file writes them (for the quote)."""
    text = (RAW / file).read_text()
    out = []
    for code in (CHINA, TOTAL):
        lines = [ln.rstrip(",") for ln in text.splitlines() if ln.startswith(f'["{code}",') and f'"{LINE}"' in ln and f'"{month}"' in ln]
        hit = [ln[:-1] if ln.endswith("]]") else ln for ln in lines]  # the file's last record closes the outer list too
        if len(hit) != 1:
            raise KeyError((file, code, month))
        if hit[0] not in text:
            raise ValueError(f"record not written verbatim in {file}")
        out.append(hit[0])
    return "\n".join(out)


SOURCE = (
    "US Census Bureau international trade API, general imports by country of origin, HS10 8505.11.0070 (sintered "
    "neodymium-iron-boron permanent magnets), monthly, 2023 to August 2026 (raw copies raw/trade/census/CTY_CODE+CTY_NAME+"
    "I_COMM_<year>_HS10_850511*.json, pulled 2026-10-08; the project's table trade_data/out/C1_census_ndfeb_tonnes_monthly.csv "
    "holds the same monthly tonnes)"
)
SCOPE = (
    "Bare magnets imported as such (general imports, second quantity in kg); magnets that arrive inside imported motors, fans, "
    "compressors and other goods are not in this line."
)


def claims(m: pd.DataFrame) -> list[dict]:
    """The MG1 claims (template rows) from the monthly series."""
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
                "claim_id": f"MG1-{i:03d}",
                "item": f"customs / US / sintered NdFeB magnets (HTS {LINE}) / China share {span}",
                "quantity": f"China's share of US general imports of sintered NdFeB magnets (HTS 8505.11.0070) by weight, {span}: "
                f"{r.china_t:,.1f} t from China of {r.all_t:,.1f} t from all countries = {r.share:.3f} ({int(r.months)} months; "
                f"least month {r.min_month} {r.min_share:.3f}, greatest {r.max_month} {r.max_share:.3f})",
                "value": f"{r.share:.3f}",
                "as_of": last,
                "source_title": SOURCE,
                "page_or_figure": f"I_COMMODITY={LINE}, CTY_CODE in [5700 CHINA, '-' TOTAL FOR ALL COUNTRIES], GEN_QY2_MO (KG), "
                f"time {y}-01 to {last}; file {m.loc[last, 'file']}",
                "quote": _raw_rows(str(m.loc[last, "file"]), last),
                "derivation": "share = sum of the months' GEN_QY2_MO for CTY_CODE 5700 (CHINA) / sum for CTY_CODE '-' (TOTAL FOR ALL "
                "COUNTRIES), I_COMMODITY 8505110070, over the year's months in the raw file; least and greatest month = the months' "
                "own ratios. Script: pipeline/evidence/census_mg1.py (monthly, annual). Quote: the China and all-countries records "
                "of the year's last month.",
                "notes": "Hill-climb MG (west.nd_magnet.china_share split into exposure x origin_share). "
                + SCOPE
                + " Agrees with TD-017 (89% in 2024, 82% in 2026) and B2-005 (0.889, 0.903, 0.824) on the same series.",
            }
        )
    return out


def main() -> None:
    """Print the annual series and, with --write, write the MG1 claims CSV."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", default="", help="write the MG1 claims CSV here")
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
