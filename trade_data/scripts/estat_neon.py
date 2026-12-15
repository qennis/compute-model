"""Japan's imports of HS 2804.29 (rare gases other than argon) by origin, 9-digit, monthly, 2016-2026 (NFG block, L7).

Reuses estat.call_v2 / classes_v2 / _tidy_v2 (key read by common.env_key, never printed; requests rate-limited and
cached in the v2 raw layer). Does not change estat.py. Writes trade_data/clean/estat_japan_280429.csv.
Run from trade_data/scripts: python estat_neon.py
"""
from __future__ import annotations

import pandas as pd
from common import CLEAN
from estat import MONTHS, TABLE_YEARS, _tidy_v2, call_v2, classes_v2

IMPORT_TABLES = ["0003313966", "0003425294", "0004049326"]   # 2016-2020, 2021-2025, 2026
PREFIX = "280429"


def fetch_all_areas(table: str, codes: list[str]) -> pd.DataFrame:
    rows, start = [], 1
    while start:
        p = {"statsDataId": table, "lang": "E", "cdCat01": ",".join(codes), "metaGetFlg": "N",
             "limit": 100000, "startPosition": start}
        d = call_v2("getStatsData", p, {"flow": "M", "period": "-".join(map(str, TABLE_YEARS[table])),
                                        "doc_type": "e-stat trade 9-digit by country"})["GET_STATS_DATA"]
        sd = d.get("STATISTICAL_DATA", {})
        v = sd.get("DATA_INF", {}).get("VALUE", [])
        rows += v if isinstance(v, list) else [v]
        start = int(sd.get("RESULT_INF", {}).get("NEXT_KEY", 0) or 0)
    return pd.DataFrame(rows)


def main():
    frames = []
    for t in IMPORT_TABLES:
        cl = classes_v2(t)
        codes = [c for c in cl["cat01"] if c.startswith(PREFIX)]
        print(t, "codes:", {c: cl["cat01"][c] for c in codes})
        if not codes:
            continue
        d = fetch_all_areas(t, codes)
        if len(d):
            w = _tidy_v2(d, cl, "M")
            w["table"] = t
            frames.append(w)
    a = pd.concat(frames, ignore_index=True)
    for c in ("Quantity1", "Quantity2", "Value"):
        a[c] = pd.to_numeric(a.get(c), errors="coerce")
    a["period"] = a.year + a.month.map({m: f"{i + 1:02d}" for i, m in enumerate(MONTHS)})
    a = a[a[["Quantity1", "Quantity2", "Value"]].fillna(0).sum(axis=1) > 0].drop_duplicates(["@cat01", "@area", "period"])
    out = a.rename(columns={"@cat01": "hs_code", "@area": "area_code"})[
        ["hs_code", "description", "area_code", "partner", "period", "Quantity1", "Quantity2", "Value", "table"]]
    out = out.rename(columns={"Value": "value_jpy_k"})
    f = CLEAN / "estat_japan_280429.csv"
    out.to_csv(f, index=False)
    print(len(out), out.period.min(), out.period.max(), f)


if __name__ == "__main__":
    main()
