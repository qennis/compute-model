"""Optional: US Census International Trade API (HS10, monthly, value + two quantities).

Needs CENSUS_API_KEY in the environment or the project .env (moved from censusapikey.txt, 2026-10-16). General imports, customs value.
Writes clean/census_us_imports.parquet. The main thing it adds over
Comtrade is the second quantity (kg) for lines whose first unit is "No." (8505.11 magnets,
8507.60 Li-ion, 8504.21-23 transformers).
"""
from __future__ import annotations

import json

import pandas as pd
from common import CLEAN, cached_get
from pull import B_CODES, C_CODES

URL = "https://api.census.gov/data/timeseries/intltrade/imports/hs"
FIELDS = "CTY_CODE,CTY_NAME,I_COMMODITY,GEN_VAL_MO,CON_VAL_MO,GEN_QY1_MO,UNIT_QY1,GEN_QY2_MO,UNIT_QY2"


def census_key() -> str:
    """Read at runtime; never logged or written to the cache (cache key excludes it)."""
    from common import env_key
    return env_key("CENSUS_API_KEY")


def main():
    key = census_key()
    if not key:
        raise SystemExit("No Census key (CENSUS_API_KEY in .env); skipping.")
    frames = []
    for code in sorted(set(B_CODES + C_CODES)):
        for year in range(2022, 2027):
            p = {"get": FIELDS, "time": str(year), "COMM_LVL": "HS10", "I_COMMODITY": f"{code}*"}
            txt = cached_get("census", URL, {**p, "key": key}, cache_params=p, min_gap=0.3)
            if not txt or not txt.lstrip().startswith("["):
                continue
            rows = json.loads(txt)
            d = pd.DataFrame(rows[1:], columns=rows[0])
            frames.append(d.loc[:, ~d.columns.duplicated()])
    d = pd.concat(frames, ignore_index=True)
    d = d[(d.CTY_CODE == "-") | d.CTY_CODE.str.match(r"^[1-9]\d{3}$")]  # countries + world total; drop regional aggregates
    num = lambda c: pd.to_numeric(d[c], errors="coerce")
    out = pd.DataFrame({
        "reporter": "USA", "partner": d.CTY_NAME.where(d.CTY_CODE != "-", "WORLD"), "partner_code": d.CTY_CODE, "flow": "M",
        "hs_code": d.I_COMMODITY, "hs_level": 10, "period": d.time.str.replace("-", ""), "freq": "M",
        "value_usd": num("GEN_VAL_MO"), "qty": num("GEN_QY1_MO"), "qty_unit": d.UNIT_QY1,
        "qty2": num("GEN_QY2_MO"), "qty2_unit": d.UNIT_QY2, "cons_value_usd": num("CON_VAL_MO"), "source": "us_census"})
    out.to_parquet(CLEAN / "census_us_imports.parquet", index=False)
    out.to_csv(CLEAN / "census_us_imports.csv", index=False)
    print(len(out), out.period.min(), out.period.max())


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------------------------------------------------
# v2 (corpus agent TR, 2026-10-26): US exports to China and Hong Kong (Schedule B 10-digit) for the import-side families,
# and US imports from China and Hong Kong (HTS 10-digit) for the export-side families, monthly 2019-01 to the latest month.
# Raw responses in raw/trade_v2/census/ (manifest raw/manifests/trade_v2.csv). A code-year the v1 pull already stored
# (raw/trade/census/, all countries) is read from there, not fetched again.
EXP_URL = "https://api.census.gov/data/timeseries/intltrade/exports/hs"
EXP_FIELDS = "CTY_CODE,CTY_NAME,E_COMMODITY,E_COMMODITY_SDESC,ALL_VAL_MO,QTY_1_MO,UNIT_QY1,QTY_2_MO,UNIT_QY2"
IMP_FIELDS_V2 = FIELDS + ",I_COMMODITY_SDESC"
CN_HK = ["5700", "5820"]   # Census country codes: China, Hong Kong
YEARS_V2 = list(range(2019, 2027))


def _frame(txt: str | None) -> pd.DataFrame:
    if not txt or not txt.lstrip().startswith("["):
        return pd.DataFrame()
    rows = json.loads(txt)
    d = pd.DataFrame(rows[1:], columns=rows[0])
    return d.loc[:, ~d.columns.duplicated()]


def v1_import_file(code: str, year: int):
    from common import cache_path
    p = {"get": FIELDS, "time": str(year), "COMM_LVL": "HS10", "I_COMMODITY": f"{code}*"}
    f = cache_path("census", p)
    return f if f.exists() else None


def pull_v2(log: list | None = None) -> pd.DataFrame:
    import codes_v2
    from common import cached_get_v2, wait_for_load
    key = census_key()
    if not key:
        raise SystemExit("No Census key (CENSUS_API_KEY); skipping.")
    log = [] if log is None else log
    frames = []
    for side, flow in (("import", "X"), ("export", "M")):
        for code in codes_v2.side_prefixes(side):
            wait_for_load()   # CORPUS_COMMON: load check before each batch (one family, all years)
            for year in YEARS_V2:
                rec = {"source": "us_census", "reporter": "USA", "flow": flow, "family": code, "period": str(year)}
                if flow == "M" and (f := v1_import_file(code, year)) is not None:
                    d = _frame(f.read_text())
                    d = d[d.CTY_CODE.isin(CN_HK)] if len(d) else d
                    rec["raw_layer"] = "v1"
                else:
                    if flow == "X":
                        url, p = EXP_URL, {"get": EXP_FIELDS, "time": str(year), "COMM_LVL": "HS10",
                                           "E_COMMODITY": f"{code}*", "CTY_CODE": CN_HK}
                    else:
                        url, p = URL, {"get": IMP_FIELDS_V2, "time": str(year), "COMM_LVL": "HS10",
                                       "I_COMMODITY": f"{code}*", "CTY_CODE": CN_HK}
                    try:
                        txt = cached_get_v2("census", url, {**p, "key": key}, cache_params=p, min_gap=1.0,
                                            meta={"reporter": "USA", "flow": flow, "period": str(year),
                                                  "doc_type": f"census intltrade {'exports' if flow == 'X' else 'imports'} hs10"},
                                            secrets=(key,))
                    except RuntimeError as e:
                        rec.update(rows=0, status=f"failed: {str(e)[:100]}")
                        log.append(rec)
                        continue
                    d = _frame(txt)
                    rec["raw_layer"] = "v2"
                rec.update(rows=len(d), status="ok" if len(d) else "empty")
                log.append(rec)
                if len(d):
                    d["flow"] = flow
                    frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    num = lambda c: pd.to_numeric(d[c], errors="coerce") if c in d else pd.Series(float("nan"), index=d.index)  # noqa: E731
    exp = d.flow.eq("X")
    out = pd.DataFrame({
        "reporter": "USA", "partner": d.CTY_CODE.map({"5700": "CHN", "5820": "HKG"}), "flow": d.flow,
        "hs_code": d.E_COMMODITY.where(exp, d.get("I_COMMODITY")), "hs_level": 10,
        "description": d.get("E_COMMODITY_SDESC", pd.Series(index=d.index, dtype=str)).where(
            exp, d.get("I_COMMODITY_SDESC", pd.Series(index=d.index, dtype=str))),
        "period": d.time.str.replace("-", ""), "freq": "M",
        "value_usd": num("ALL_VAL_MO").where(exp, num("GEN_VAL_MO")),
        "qty": num("QTY_1_MO").where(exp, num("GEN_QY1_MO")), "qty_unit": d.UNIT_QY1,
        "qty2": num("QTY_2_MO").where(exp, num("GEN_QY2_MO")), "qty2_unit": d.UNIT_QY2,
        "source": "us_census"})
    fams = codes_v2.families()
    out["family"] = out.hs_code.map(lambda c: codes_v2.family_of(str(c), fams))
    return out.drop_duplicates()
