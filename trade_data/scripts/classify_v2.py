"""Classification help for the GACC pull (corpus agent TR): where do dicing blades and SiC focus/edge rings travel?

Reads clean_v2/estat_japan_v2.parquet (Japan 9-digit exports to China and Hong Kong) and writes
clean_v2/classification_candidates.csv: per candidate line and year, value (USD), kg, units where the line has them,
USD/kg and USD/unit, plus the China-reported import side for the matching 8-digit lines (Comtrade to 2024, GACC 2025-26)
where pulled. The judgement is written up in docs/data_requests/classification_notes.md.
"""
from __future__ import annotations

import pandas as pd
from common import CLEAN_V2

# Japan export statistical codes (9-digit) and their schedule text (customs.go.jp/yusyutu/2026_01_01, raw/trade_v2/customs_jp)
CANDIDATES = {
    "680421100": ("dicing blade", "68.04 grinding/cutting wheels, of agglomerated diamond: for cutting (切断用のもの); KG"),
    "680421200": ("dicing blade (grinding)", "68.04, agglomerated diamond: for grinding (研削用のもの); KG"),
    "680421900": ("dicing blade (other)", "68.04, agglomerated diamond: other; KG"),
    "680422100": ("dicing blade (non-diamond)", "68.04, other agglomerated abrasives or ceramics: for cutting; KG"),
    "820239000": ("dicing blade", "82.02 circular saw blades, working part not of steel, other (incl. parts); NO, KG"),
    "820790200": ("dicing blade", "82.07.90 other interchangeable tools, working part of diamond; NO, KG"),
    "820790900": ("dicing blade (other)", "82.07.90 other interchangeable tools, other; KG"),
    "848690000": ("SiC ring", "84.86.90 parts and accessories of 84.86 machines (single line); KG"),
    "690912000": ("SiC ring", "69.09.12 ceramic wares for technical uses, Mohs hardness 9 or more; KG"),
    "690919000": ("SiC ring (other)", "69.09.19 ceramic wares for technical uses, other; KG"),
    "690390000": ("SiC ring", "69.03.90 other refractory ceramic goods, other; KG"),
    "691490000": ("SiC ring", "69.14.90 other ceramic articles, not porcelain; KG"),
    "284920000": ("SiC ring (material)", "28.49.20 carbides of silicon; KG"),
}


def table() -> pd.DataFrame:
    j = pd.read_parquet(CLEAN_V2 / "estat_japan_v2.parquet")
    j = j[j.flow.eq("X") & j.hs_code.isin(CANDIDATES)].copy()
    j["year"] = j.period.str[:4]
    g = (j.groupby(["hs_code", "partner", "year"], as_index=False)
         .agg(value_usd=("value_usd", "sum"), kg=("qty2", "sum"), units=("qty1", "sum"), months=("period", "nunique")))
    # e-Stat: Quantity1 is the first unit (NO) where the line has one (else 0), Quantity2 is kilograms
    g["units"] = g.units.where(g.units > 0)
    g["usd_per_kg"] = g.value_usd / g.kg.where(g.kg > 0)
    g["usd_per_unit"] = g.value_usd / g.units.where(g.units > 0)
    g["candidate_for"] = g.hs_code.map(lambda c: CANDIDATES[c][0])
    g["schedule_text"] = g.hs_code.map(lambda c: CANDIDATES[c][1])
    return g


def main() -> None:
    g = table()
    g.to_csv(CLEAN_V2 / "classification_candidates.csv", index=False)
    show = g[g.partner.eq("CHN")].pivot_table(index="hs_code", columns="year", values=["value_usd", "usd_per_kg"])
    pd.set_option("display.width", 250)
    print((show / 1).round(0).to_string())


if __name__ == "__main__":
    main()
