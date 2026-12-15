"""First sanity check of the v2 pull (corpus agent TR): China-reported imports of 8486.20 and 8486.90 by origin against
the partners' own exports to China (and to Hong Kong, shown separately), 2023-2025.

China side: Comtrade tariff-line monthly to 2024-12, GACC (clean_v2/china_monthly_spliced.parquet) for 2025.
Partner side: Japan e-Stat, US Census (exports, Schedule B), Comext (NL, DE), Comtrade tariff line (KOR, SGP, MYS).
Writes clean_v2/mirror_8486_check.csv with DI = (M - X) / (M + X) per pair, family and year.
"""
from __future__ import annotations

import pandas as pd
from common import CLEAN_V2

FAMS = {"848620": "8486.20 fab machines", "848690": "8486.90 parts"}
PARTNERS = {"JPN": "estat_japan_v2", "USA": "census_us_v2", "NLD": "comext_v2", "DEU": "comext_v2",
            "KOR": "comtrade_tl_v2", "SGP": "comtrade_tl_v2", "MYS": "comtrade_tl_v2"}
YEARS = ["2023", "2024", "2025"]


def china_side() -> pd.DataFrame:
    s = pd.read_parquet(CLEAN_V2 / "china_monthly_spliced.parquet")
    s = s[s.flow.eq("M") & s.period.str[:4].isin(YEARS)]
    s["fam"] = s.hs_code.str[:6]
    s = s[s.fam.isin(FAMS)]
    s["year"] = s.period.str[:4]
    return s.groupby(["partner", "fam", "year"]).agg(china_m_usd=("value_usd", "sum"),
                                                     china_months=("period", "nunique")).reset_index()


def partner_side() -> pd.DataFrame:
    frames = []
    for rep, name in PARTNERS.items():
        d = pd.read_parquet(CLEAN_V2 / f"{name}.parquet")
        d = d[d.reporter.eq(rep) & d.flow.eq("X") & d.freq.eq("M") & d.partner.isin(["CHN", "HKG"])]
        d = d[d.period.str[:4].isin(YEARS)]
        d["fam"] = d.hs_code.astype(str).str[:6]
        d = d[d.fam.isin(FAMS)]
        d["year"] = d.period.str[:4]
        g = d.groupby(["partner", "fam", "year"]).agg(x=("value_usd", "sum"), months=("period", "nunique")).reset_index()
        g = g.pivot_table(index=["fam", "year"], columns="partner", values=["x", "months"]).reset_index()
        g.columns = ["fam", "year"] + [f"{a}_{b}" for a, b in g.columns[2:]]
        g["reporter"] = rep
        frames.append(g)
    return pd.concat(frames, ignore_index=True)


def table() -> pd.DataFrame:
    c = china_side().rename(columns={"partner": "reporter"})
    p = partner_side()
    m = p.merge(c, on=["reporter", "fam", "year"], how="left")
    m = m.rename(columns={"x_CHN": "partner_x_to_chn_usd", "x_HKG": "partner_x_to_hkg_usd",
                          "months_CHN": "partner_months", "reporter": "partner"})
    m["di"] = (m.china_m_usd - m.partner_x_to_chn_usd) / (m.china_m_usd + m.partner_x_to_chn_usd)
    m["ratio_china_over_partner"] = m.china_m_usd / m.partner_x_to_chn_usd
    m["family"] = m.fam.map(FAMS)
    cols = ["family", "partner", "year", "china_m_usd", "china_months", "partner_x_to_chn_usd", "partner_months",
            "partner_x_to_hkg_usd", "ratio_china_over_partner", "di"]
    return m[cols].sort_values(["family", "partner", "year"])


def main() -> None:
    t = table()
    t.to_csv(CLEAN_V2 / "mirror_8486_check.csv", index=False)
    v = t.copy()
    for c in ("china_m_usd", "partner_x_to_chn_usd", "partner_x_to_hkg_usd"):
        v[c] = (v[c] / 1e6).round(0)
    print(v.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
