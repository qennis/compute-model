"""Eurostat Comext (DS-045409) cross-check: NL/DE exports to China, CN8, monthly.

National-source check on Comtrade mirror data (lesson from the gallium project:
Comtrade can undercount EU flows). Values in EUR; converted with ECB monthly rates.
"""
from __future__ import annotations

import io

import pandas as pd
from common import CLEAN, cached_get

BASE = ("https://ec.europa.eu/eurostat/api/comext/dissemination/sdmx/3.0/"
        "data/dataflow/ESTAT/ds-045409/1.0/*.*.*.*.*.*")
PRODUCTS = ["84862000", "84869000", "37079020", "37079090", "84141025", "84141081", "84141089"]
ECB = "https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A"


def fetch(year: int) -> pd.DataFrame:
    p = {"c[freq]": "M", "c[reporter]": "NL,DE", "c[partner]": "CN", "c[product]": ",".join(PRODUCTS),
         "c[flow]": "2", "c[indicators]": "QUANTITY_IN_100KG,VALUE_IN_EUROS,SUPPLEMENTARY_QUANTITY",
         "c[TIME_PERIOD]": f"ge:{year}-01+le:{year}-12", "compress": "false", "format": "csvdata",
         "formatVersion": "2.0"}
    txt = cached_get("comext", BASE, p, ext="csv", cache_params={"q": "nl_de_to_cn", "year": year,
                                                                   "products": "+".join(PRODUCTS)})
    if not txt or "OBS_VALUE" not in txt[:300]:
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(txt), dtype=str)


def eurusd() -> pd.Series:
    txt = cached_get("ecb", ECB, {"format": "csvdata", "startPeriod": "2019-01"}, ext="csv",
                     cache_params={"q": "eurusd_monthly_2019_on"})
    d = pd.read_csv(io.StringIO(txt))
    return d.set_index("TIME_PERIOD").OBS_VALUE.astype(float)


def main():
    d = pd.concat([fetch(y) for y in range(2019, 2027)], ignore_index=True)
    d["OBS_VALUE"] = pd.to_numeric(d.OBS_VALUE, errors="coerce")
    w = d.pivot_table(index=["reporter", "partner", "product", "TIME_PERIOD"], columns="indicators",
                      values="OBS_VALUE", aggfunc="sum").reset_index()
    fx = eurusd()
    w["value_usd"] = w.VALUE_IN_EUROS * w.TIME_PERIOD.map(fx)
    w["net_kg"] = w.get("QUANTITY_IN_100KG", 0) * 100
    units = w["product"].eq("84862000")
    w["qty"] = w.SUPPLEMENTARY_QUANTITY.where(units, w.net_kg) if "SUPPLEMENTARY_QUANTITY" in w else w.net_kg
    w["qty_unit"] = units.map({True: "u", False: "kg"})
    out = pd.DataFrame({
        "reporter": w.reporter.map({"NL": "NLD", "DE": "DEU"}), "partner": "CHN", "flow": "X",
        "hs_code": w["product"], "hs_level": 8, "period": w.TIME_PERIOD.str.replace("-", ""),
        "freq": "M", "value_usd": w.value_usd, "qty": w.qty, "qty_unit": w.qty_unit, "net_kg": w.net_kg,
        "source": "eurostat_comext", "value_eur": w.VALUE_IN_EUROS})
    out.to_parquet(CLEAN / "comext_nl_de_to_cn.parquet", index=False)
    out.to_csv(CLEAN / "comext_nl_de_to_cn.csv", index=False)
    print(len(out), out.period.min(), out.period.max())
    print(out[out.hs_code == "84862000"].assign(y=out.period.str[:4]).groupby(["reporter", "y"])[["value_usd", "qty"]].sum().to_string())


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------------------------------------------------
# v2 (corpus agent TR, 2026-10-26): Comext DS-045409, CN8, monthly 2019-01 onward, reporters EU (EU27_2020 aggregate),
# NL and DE; exports (flow 2) to China and Hong Kong for the import-side families, imports (flow 1) from China and Hong
# Kong for the export-side families. The CN8 lines under each family come from one discovery query per year (all
# products, EU <-> CN/HK, annual values; the 2026 one monthly), since the API takes no wildcard on PRODUCT.
REPORTERS_V2 = ["EU", "NL", "DE"]
PARTNERS_V2 = ["CN", "HK"]
YEARS_V2 = list(range(2019, 2027))
LAST_MONTH_2026 = "2026-08"


def _get_v2(params: dict, cache_params: dict, meta: dict) -> pd.DataFrame:
    from common import cached_get_v2
    txt = cached_get_v2("comext", BASE, params, ext="csv", cache_params=cache_params, min_gap=1.5, timeout=600,
                        meta={"reporter": ",".join(REPORTERS_V2), **meta})
    if txt and "<status>SUBMITTED</status>" in txt[:1000]:
        raise RuntimeError("query queued asynchronously by the API (SUBMITTED); not answered")
    if not txt or "OBS_VALUE" not in txt[:400]:
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(txt), dtype=str)


def cn8_lines(year: int, prefixes: tuple[str, ...]) -> list[str]:
    if year < 2026:
        freq, tp = "A", f"ge:{year}+le:{year}"
    else:
        # an all-product query over Jan-Aug is queued asynchronously by the API (a stored SUBMITTED envelope);
        # one month answers synchronously, and the 2025 lines are added in case a line had no January trade
        freq, tp = "M", f"ge:{year}-01+le:{year}-01"
    p = {"c[freq]": freq, "c[reporter]": "EU", "c[partner]": ",".join(PARTNERS_V2), "c[flow]": "1,2",
         "c[indicators]": "VALUE_IN_EUROS", "c[TIME_PERIOD]": tp, "compress": "false", "format": "csvdata",
         "formatVersion": "2.0"}
    try:
        d = _get_v2(p, {"q": "discovery_eu_cn_hk_all_products", "freq": freq, "period": tp},
                    {"flow": "M,X", "period": str(year), "doc_type": "comext discovery (all products, EU<->CN/HK)"})
    except RuntimeError:
        d = pd.DataFrame()
        if year < 2026:
            raise
    if not len(d):
        return sorted(cn8_lines(year - 1, prefixes)) if year >= 2026 else []
    prods = d["product"].astype(str)
    out = {c for c in prods if len(c) == 8 and c.isdigit() and c.startswith(prefixes)}
    if year >= 2026:
        out |= set(cn8_lines(year - 1, prefixes))
    return sorted(out)


def pull_v2(log: list | None = None) -> pd.DataFrame:
    import codes_v2
    from common import wait_for_load
    log = [] if log is None else log
    frames = []
    for flow, side in (("2", "import"), ("1", "export")):
        prefixes = tuple(codes_v2.side_prefixes(side))
        for year in YEARS_V2:
            wait_for_load()   # CORPUS_COMMON: load check before each batch (one year)
            lines = cn8_lines(year, prefixes)
            tp = f"ge:{year}-01+le:{year}-12" if year < 2026 else f"ge:{year}-01+le:{LAST_MONTH_2026}"
            got = 0
            for i in range(0, len(lines), 120):
                chunk = lines[i:i + 120]
                p = {"c[freq]": "M", "c[reporter]": ",".join(REPORTERS_V2), "c[partner]": ",".join(PARTNERS_V2),
                     "c[product]": ",".join(chunk), "c[flow]": flow,
                     "c[indicators]": "QUANTITY_IN_100KG,VALUE_IN_EUROS,SUPPLEMENTARY_QUANTITY",
                     "c[TIME_PERIOD]": tp, "compress": "false", "format": "csvdata", "formatVersion": "2.0"}
                cp = {"q": f"v2_{side}_side", "flow": flow, "year": year, "products": "+".join(chunk)}
                try:
                    d = _get_v2(p, cp, {"flow": "X" if flow == "2" else "M", "period": str(year),
                                        "doc_type": "comext ds-045409 cn8 monthly"})
                except RuntimeError as e:
                    log.append({"source": "comext", "flow": flow, "period": str(year), "rows": 0,
                                "status": f"failed: {str(e)[:100]}"})
                    continue
                got += len(d)
                if len(d):
                    frames.append(d)
            log.append({"source": "comext", "flow": flow, "side": side, "period": str(year), "cn8_lines": len(lines),
                        "rows": got, "status": "ok" if got else "empty"})
    d = pd.concat(frames, ignore_index=True)
    d["OBS_VALUE"] = pd.to_numeric(d.OBS_VALUE, errors="coerce")
    w = d.pivot_table(index=["reporter", "partner", "product", "flow", "TIME_PERIOD"], columns="indicators",
                      values="OBS_VALUE", aggfunc="sum").reset_index()
    fx = _eurusd_v2()
    w["value_usd"] = w.VALUE_IN_EUROS * w.TIME_PERIOD.map(fx)
    fams = codes_v2.families()
    out = pd.DataFrame({
        "reporter": w.reporter.map({"NL": "NLD", "DE": "DEU", "EU": "EU27"}), "partner": w.partner.map({"CN": "CHN", "HK": "HKG"}),
        "flow": w.flow.map({"1": "M", "2": "X"}), "hs_code": w["product"], "hs_level": 8,
        "period": w.TIME_PERIOD.str.replace("-", ""), "freq": "M", "value_usd": w.value_usd,
        "value_eur": w.VALUE_IN_EUROS, "net_kg": w.get("QUANTITY_IN_100KG") * 100,
        "supp_qty": w.get("SUPPLEMENTARY_QUANTITY"), "source": "eurostat_comext"})
    out["family"] = out.hs_code.map(lambda c: codes_v2.family_of(c, fams))
    return out


def _eurusd_v2() -> pd.Series:
    from common import cached_get_v2
    txt = cached_get_v2("ecb", ECB, {"format": "csvdata", "startPeriod": "2019-01"}, ext="csv",
                        cache_params={"q": "eurUSD_2019_on", "asof": "2026-10-26"}, meta={"doc_type": "ECB exchange rate"})
    d = pd.read_csv(io.StringIO(txt))
    return d.set_index("TIME_PERIOD").OBS_VALUE.astype(float)
