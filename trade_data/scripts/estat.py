"""Japan trade statistics from e-Stat (statsCode 00350300), 9-digit, monthly, by country.

Fills what Comtrade lacks for Japan: the missing April 2026 import file, August 2026, and
gallium/germanium lines. Key is read from ESTAT_API_KEY (the project .env; moved from estatapikey.txt, 2026-10-16) and never cached or logged.
Values are thousand yen at source; USD uses ECB monthly average rates.
"""
from __future__ import annotations

import io
import json

import pandas as pd
from common import CLEAN, cached_get

API = "https://api.e-stat.go.jp/rest/3.0/app/json/"
# table ids: (flow, years covered)
TABLES = {"0004049326": ("M", [2026]), "0003425294": ("M", [2021, 2022, 2023, 2024, 2025]),
          "0004049306": ("X", [2026]), "0003425293": ("X", [2021, 2022, 2023, 2024, 2025])}
IMPORT_PREFIX = ("280530", "284690", "811292", "811299")
EXPORT_PREFIX = ("8486", "370790", "370710", "841410", "848180", "902610", "903289", "850440", "854370",
                 "854320", "6909", "6903", "6914", "702000", "401693")
CHINA = "50105"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


def key() -> str:
    from common import env_key
    return env_key("ESTAT_API_KEY")


def call(endpoint: str, params: dict) -> dict:
    txt = cached_get("estat", API + endpoint, {"appId": key(), **params}, cache_params={"ep": endpoint, **params},
                     min_gap=0.5, timeout=300)
    return json.loads(txt)


def classes(table: str) -> dict:
    m = call("getMetaInfo", {"statsDataId": table, "lang": "E"})["GET_META_INFO"]["METADATA_INF"]["CLASS_INF"]["CLASS_OBJ"]
    out = {}
    for c in m:
        cl = c["CLASS"] if isinstance(c["CLASS"], list) else [c["CLASS"]]
        out[c["@id"]] = {x["@code"]: x["@name"] for x in cl}
    return out


def fetch(table: str, codes: list[str], area: str | None) -> pd.DataFrame:
    rows = []
    for i in range(0, len(codes), 40):
        start = 1
        while start:
            p = {"statsDataId": table, "lang": "E", "cdCat01": ",".join(codes[i:i + 40]), "metaGetFlg": "N",
                 "limit": 100000, "startPosition": start}
            if area:
                p["cdArea"] = area
            d = call("getStatsData", p)["GET_STATS_DATA"]["STATISTICAL_DATA"]
            v = d.get("DATA_INF", {}).get("VALUE", [])
            rows += v if isinstance(v, list) else [v]
            start = int(d["RESULT_INF"].get("NEXT_KEY", 0) or 0)
    return pd.DataFrame(rows)


def fx() -> pd.Series:
    """USD per JPY, monthly average, via ECB EUR crosses."""
    def one(cur):
        txt = cached_get("ecb", f"https://data-api.ecb.europa.eu/service/data/EXR/M.{cur}.EUR.SP00.A",
                         {"format": "csvdata", "startPeriod": "2021-01"}, ext="csv", cache_params={"q": f"eur{cur}_2021_on"})
        d = pd.read_csv(io.StringIO(txt))
        return d.set_index("TIME_PERIOD").OBS_VALUE.astype(float)
    return one("USD") / one("JPY")


def main():
    frames = []
    for table, (flow, _years) in TABLES.items():
        cl = classes(table)
        pref = IMPORT_PREFIX if flow == "M" else EXPORT_PREFIX
        codes = [c for c in cl["cat01"] if c.startswith(pref)]
        d = fetch(table, codes, None if flow == "M" else CHINA)
        if not len(d):
            continue
        d["measure"] = d["@cat02"].map(cl["cat02"])
        d["partner"] = d["@area"].map(cl["area"])
        d["year"] = d["@time"].str[:4]
        d["val"] = d["$"]
        d = d[d.measure.str.contains("-") & ~d.measure.str.endswith("Year")]
        d[["kind", "month"]] = d.measure.str.split("-", expand=True)
        w = d.pivot_table(index=["@cat01", "partner", "year", "month"], columns="kind", values="val", aggfunc="first").reset_index()
        units = d[d["@cat02"].isin(["100", "110"])]
        w["flow"] = flow
        frames.append(w)
    a = pd.concat(frames, ignore_index=True)
    for c in ("Quantity1", "Quantity2", "Value"):
        a[c] = pd.to_numeric(a[c], errors="coerce")
    a["period"] = a.year + a.month.map({m: f"{i + 1:02d}" for i, m in enumerate(MONTHS)})
    a = a[a[["Quantity1", "Quantity2", "Value"]].fillna(0).sum(axis=1) > 0]
    rate = fx()
    a["value_usd"] = a.Value * 1000 * (a.period.str[:4] + "-" + a.period.str[4:]).map(rate)
    out = pd.DataFrame({"reporter": "JPN", "partner": a.partner, "flow": a.flow, "hs_code": a["@cat01"], "hs_level": 9,
                        "period": a.period, "freq": "M", "value_usd": a.value_usd, "qty": a.Quantity2,
                        "qty_unit": "unit2 (KG for these lines; NO for 8486.20 machines)", "qty1": a.Quantity1,
                        "value_jpy_k": a.Value, "source": "estat_japan_customs"})
    out.to_parquet(CLEAN / "estat_japan.parquet", index=False)
    out.to_csv(CLEAN / "estat_japan.csv", index=False)
    print(len(out), out.period.min(), out.period.max())


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------------------------------------------------
# v2 (corpus agent TR, 2026-10-26): Japan 9-digit, monthly 2019-01 onward, exports to China and Hong Kong for the
# import-side families and imports from China and Hong Kong for the export-side families. 2019-2020 come from the
# "Yearly Fixed Commodity by Country" tables (2016-2020). A (table, code, area) cell the v1 pull already stored in
# raw/trade/estat/ is read from there; everything else is fetched into raw/trade_v2/estat/.
TABLES_V2 = {"X": ["0003313965", "0003425293", "0004049306"], "M": ["0003313966", "0003425294", "0004049326"]}
TABLE_YEARS = {"0003313965": (2016, 2020), "0003313966": (2016, 2020), "0003425293": (2021, 2025),
               "0003425294": (2021, 2025), "0004049306": (2026, 2026), "0004049326": (2026, 2026)}


def _v1_cache(endpoint: str, params: dict):
    from common import cache_path
    f = cache_path("estat", {"ep": endpoint, **params})
    return f if f.exists() else None


def call_v2(endpoint: str, params: dict, meta: dict | None = None) -> dict:
    """v1 cache if that exact query is stored there, else the v2 raw layer (fetching if needed)."""
    from common import cached_get_v2
    f = _v1_cache(endpoint, params)
    if f is not None:
        return json.loads(f.read_text())
    k = key()
    txt = cached_get_v2("estat", API + endpoint, {"appId": k, **params}, cache_params={"ep": endpoint, **params},
                        min_gap=1.0, timeout=300, meta={"reporter": "JPN", **(meta or {})}, secrets=(k,))
    return json.loads(txt)


def classes_v2(table: str, lang: str = "E") -> dict:
    j = call_v2("getMetaInfo", {"statsDataId": table, "lang": lang}, {"doc_type": "e-stat meta"})
    m = j["GET_META_INFO"]["METADATA_INF"]["CLASS_INF"]["CLASS_OBJ"]
    out = {}
    for c in m:
        cl = c["CLASS"] if isinstance(c["CLASS"], list) else [c["CLASS"]]
        out[c["@id"]] = {x["@code"]: x["@name"] for x in cl}
    return out


def v1_cells() -> set:
    """(table, code, area) cells the v1 pull stored: exports to China (50105) of EXPORT_PREFIX, imports from all areas of
    IMPORT_PREFIX, both in tables 2021-2026, in 40-code chunks."""
    cells = set()
    for table, (flow, _y) in TABLES.items():
        if _v1_cache("getMetaInfo", {"statsDataId": table, "lang": "E"}) is None:
            continue
        cl = classes_v2(table)
        pref = IMPORT_PREFIX if flow == "M" else EXPORT_PREFIX
        codes = [c for c in cl["cat01"] if c.startswith(pref)]
        area = None if flow == "M" else CHINA
        for i in range(0, len(codes), 40):
            p = {"statsDataId": table, "lang": "E", "cdCat01": ",".join(codes[i:i + 40]), "metaGetFlg": "N",
                 "limit": 100000, "startPosition": 1}
            if area:
                p["cdArea"] = area
            if _v1_cache("getStatsData", p) is not None:
                cells |= {(table, c, area or "*") for c in codes[i:i + 40]}
    return cells


def fetch_v2(table: str, codes: list[str], area: str, flow: str) -> pd.DataFrame:
    rows = []
    for i in range(0, len(codes), 40):
        start = 1
        while start:
            p = {"statsDataId": table, "lang": "E", "cdCat01": ",".join(codes[i:i + 40]), "metaGetFlg": "N",
                 "limit": 100000, "startPosition": start, "cdArea": area}
            d = call_v2("getStatsData", p, {"flow": flow, "period": "-".join(map(str, TABLE_YEARS[table])),
                                            "doc_type": "e-stat trade 9-digit by country"})["GET_STATS_DATA"]
            sd = d.get("STATISTICAL_DATA", {})
            v = sd.get("DATA_INF", {}).get("VALUE", [])
            rows += v if isinstance(v, list) else [v]
            start = int(sd.get("RESULT_INF", {}).get("NEXT_KEY", 0) or 0)
    return pd.DataFrame(rows)


def _tidy_v2(d: pd.DataFrame, cl: dict, flow: str) -> pd.DataFrame:
    d = d.copy()
    d["measure"] = d["@cat02"].map(cl["cat02"])
    d["partner"] = d["@area"].map(cl["area"])
    d["year"] = d["@time"].str[:4]
    d["val"] = d["$"]
    d = d[d.measure.str.contains("-") & ~d.measure.str.endswith("Year")]
    d[["kind", "month"]] = d.measure.str.split("-", n=1, expand=True)
    w = d.pivot_table(index=["@cat01", "@area", "partner", "year", "month"], columns="kind", values="val",
                      aggfunc="first").reset_index()
    w["flow"] = flow
    w["description"] = w["@cat01"].map(cl["cat01"])
    return w


def pull_v2(log: list | None = None) -> pd.DataFrame:
    import codes_v2
    from common import wait_for_load
    log = [] if log is None else log
    v1 = v1_cells()
    frames = []
    for flow, side in (("X", "import"), ("M", "export")):
        prefixes = tuple(codes_v2.side_prefixes(side))
        for table in TABLES_V2[flow]:
            wait_for_load()   # CORPUS_COMMON: load check before each batch (one table)
            cl = classes_v2(table)
            areas = {n: c for c, n in cl["area"].items()}
            cn, hk = CHINA, areas.get("Hong Kong")
            codes = [c for c in cl["cat01"] if c.startswith(prefixes)]
            for area in (cn, hk):
                if area is None:
                    continue
                todo = [c for c in codes if (table, c, area) not in v1 and (table, c, "*") not in v1]
                done = [c for c in codes if c not in todo]
                parts = []
                if todo:
                    try:
                        parts.append(fetch_v2(table, todo, area, flow))
                    except RuntimeError as e:
                        log.append({"source": "estat", "reporter": "JPN", "flow": flow, "table": table, "area": area,
                                    "rows": 0, "status": f"failed: {str(e)[:100]}"})
                if done:   # read back from the v1 files (same chunking as estat.main)
                    pref = IMPORT_PREFIX if TABLES[table][0] == "M" else EXPORT_PREFIX
                    v1codes = [c for c in cl["cat01"] if c.startswith(pref)]
                    v1area = None if TABLES[table][0] == "M" else CHINA
                    for i in range(0, len(v1codes), 40):
                        p = {"statsDataId": table, "lang": "E", "cdCat01": ",".join(v1codes[i:i + 40]),
                             "metaGetFlg": "N", "limit": 100000, "startPosition": 1}
                        if v1area:
                            p["cdArea"] = v1area
                        f = _v1_cache("getStatsData", p)
                        if f is None:
                            continue
                        v = json.loads(f.read_text())["GET_STATS_DATA"]["STATISTICAL_DATA"].get("DATA_INF", {}).get("VALUE", [])
                        x = pd.DataFrame(v if isinstance(v, list) else [v])
                        if len(x):
                            parts.append(x[(x["@area"] == area) & x["@cat01"].isin(done)])
                d = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else pd.DataFrame()
                log.append({"source": "estat", "reporter": "JPN", "flow": flow, "table": table, "area": area,
                            "codes": len(codes), "codes_from_v1": len(done), "rows": len(d), "status": "ok" if len(d) else "empty"})
                if len(d):
                    frames.append(_tidy_v2(d, cl, flow))
    a = pd.concat(frames, ignore_index=True)
    for c in ("Quantity1", "Quantity2", "Value"):
        a[c] = pd.to_numeric(a.get(c), errors="coerce")
    a["period"] = a.year + a.month.map({m: f"{i + 1:02d}" for i, m in enumerate(MONTHS)})
    a = a[a[["Quantity1", "Quantity2", "Value"]].fillna(0).sum(axis=1) > 0]
    rate = fx_v2()
    a["value_usd"] = a.Value * 1000 * (a.period.str[:4] + "-" + a.period.str[4:]).map(rate)
    fams = codes_v2.families()
    partner = a.partner.where(~a.partner.astype(str).str.contains("Hong Kong"), "HKG").where(a["@area"] != CHINA, "CHN")
    out = pd.DataFrame({"reporter": "JPN", "partner": partner,
                        "flow": a.flow, "hs_code": a["@cat01"], "hs_level": 9, "description": a.description,
                        "period": a.period, "freq": "M", "value_usd": a.value_usd, "qty1": a.Quantity1,
                        "qty2": a.Quantity2, "value_jpy_k": a.Value, "source": "estat_japan_customs"})
    out["family"] = out.hs_code.map(lambda c: codes_v2.family_of(c, fams))
    return out[out.period >= "201901"].drop_duplicates()   # the 2016-2020 table also carries 2016-2018


def fx_v2() -> pd.Series:
    """USD per JPY, monthly average, ECB EUR crosses from 2019-01 (v2 raw layer)."""
    from common import cached_get_v2

    def one(cur):
        txt = cached_get_v2("ecb", f"https://data-api.ecb.europa.eu/service/data/EXR/M.{cur}.EUR.SP00.A",
                            {"format": "csvdata", "startPeriod": "2019-01"}, ext="csv",
                            cache_params={"q": f"eur{cur}_2019_on", "asof": "2026-10-26"},
                            meta={"doc_type": "ECB exchange rate"})
        d = pd.read_csv(io.StringIO(txt))
        return d.set_index("TIME_PERIOD").OBS_VALUE.astype(float)
    return one("USD") / one("JPY")
