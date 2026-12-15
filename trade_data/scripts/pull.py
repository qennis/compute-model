"""Bulk Comtrade tariff-line pulls for MATCH sections A/B/C. Cached in raw/; safe to rerun.

Writes clean/comtrade_tl.parquet (+csv) in the tidy schema.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import comtrade as ct
from common import CLEAN

M = ct.M49
LAST = {"CHN": "202412", "KOR": "202512", "VNM": "202312", "SGP": "202603", "THA": "202605",
        "MYS": "202608"}  # last monthly period on Comtrade as of 2026-10-08; default 202607
DEFAULT_LAST = "202607"

# --- HS code groups (prefixes; the tariff-line endpoint returns every national line under each)
A_CODES = ["8486", "841410", "848180", "902610", "903289", "850440", "854370", "854320",
           "6909", "6903", "6914", "702000", "401693", "370790"]
B_CODES = ["850421", "850422", "850423", "850431", "850432", "850433", "850434", "850440",
           "853710", "853720", "850760"]
C_CODES = ["850511", "280530", "284690", "811292", "811299", "8534", "853224", "847330",
           "847150", "847180", "853669", "841459", "841370"]
SUB_CODES = ["8534", "853224", "850511"]


# Tariff-line flow codes differ by reporter: the US files exports as DX (domestic) + RX (re-exports),
# Thailand files FM/RM and DX/RX. tidy() folds them back into M and X.
FLOW_ALIAS = {("USA", "X"): "DX,RX", ("THA", "M"): "FM,RM", ("THA", "X"): "DX,RX"}


def months(start: str, end: str) -> list[str]:
    out, (y, m) = [], (int(start[:4]), int(start[4:]))
    while f"{y}{m:02d}" <= end:
        out.append(f"{y}{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def jobs() -> list[tuple]:
    """(freq, periods, reporter, codes, flow, partner)"""
    j = []

    def add(rep, codes, flow, start, partner=None, per_call=3, end=None):
        end = end or LAST.get(rep, DEFAULT_LAST)
        flow = FLOW_ALIAS.get((rep, flow), flow)
        for ch in chunks(months(start, end), per_call):
            j.append(("M", ",".join(ch), M[rep], ",".join(codes), flow, M[partner] if partner else None))

    # A: China imports (all origins) monthly to 2024-12, annual 2019-2025; China exports of sub-tier lines
    add("CHN", A_CODES, "M", "201901")
    for y in range(2019, 2026):
        j.append(("A", str(y), M["CHN"], ",".join(A_CODES), "M", None))
        j.append(("A", str(y), M["CHN"], ",".join(SUB_CODES), "X", None))
    add("CHN", SUB_CODES, "X", "202301", per_call=6)
    # A mirror: exports to China
    for rep in ["JPN", "NLD", "USA", "KOR", "DEU", "SGP", "MYS"]:
        add(rep, A_CODES, "X", "201901", partner="CHN", per_call=12)
    # B + C: US imports, all origins
    add("USA", sorted(set(B_CODES + C_CODES)), "M", "202301", per_call=1)
    # B extras
    add("MEX", ["722511", "722519", "722611", "850423"], "M", "202201", per_call=12)
    add("KOR", ["850423"], "X", "202201", per_call=12)
    for y in range(2022, 2026):
        j.append(("A", str(y), M["MEX"], "722511,722519,722611,850423", "M", None))
        j.append(("A", str(y), M["KOR"], "850423", "X", None))
    # C sub-tier: assembly hubs' imports (by origin) and exports (by destination)
    for rep in ["MEX", "THA", "VNM", "MYS"]:
        for flow in ("M", "X"):
            add(rep, SUB_CODES, flow, "202301", per_call=6)
            for y in range(2023, 2026):
                j.append(("A", str(y), M[rep], ",".join(SUB_CODES), FLOW_ALIAS.get((rep, flow), flow), None))
    # B1 baseline: 2022 US transformer imports (the Bloomberg/WoodMac claim compares 2022 with 2025)
    add("USA", [c for c in B_CODES if c < "850440"], "M", "202201", per_call=3, end="202212")
    # A4 benchmark: Korea splits semiconductor photoresist at HSK 10 digits
    add("KOR", ["370790"], "M", "201901", per_call=12)
    # A4 check: 3707.10 (sensitising emulsions), in case resist is declared there instead of 3707.90
    for y in range(2019, 2026):
        j.append(("A", str(y), M["CHN"], "370710", "M", None))
    add("JPN", ["370710"], "X", "201901", partner="CHN", per_call=12)
    add("CHN", ["370710"], "M", "201901", per_call=12)
    add("KOR", ["370710"], "M", "201901", per_call=12)
    # C Japan REE imports
    add("JPN", ["280530", "284690"], "M", "202301", per_call=12)
    return j


def run_one(job) -> pd.DataFrame:
    freq, per, rep, codes, flow, partner = job
    try:
        return ct.tariffline(freq, per, rep, codes, flow, partner)
    except Exception as e:  # noqa: BLE001
        print("FAIL", freq, per[:13], rep, flow, partner, str(e)[:160])
        return pd.DataFrame()


def tidy(raw: pd.DataFrame) -> pd.DataFrame:
    d = raw.copy()
    d["reporter"] = d.reporterISO
    d["partner"] = d.partnerISO.where(d.partnerCode != 490, "TWN")
    d.loc[d.partnerCode == 0, "partner"] = "WLD"
    d["flow"] = d.flowCode.map({"M": "M", "FM": "M", "RM": "M", "X": "X", "DX": "X", "RX": "X"})
    # where a reporter files a total X alongside RX (Malaysia), X already includes it
    has_x = d[d.flowCode == "X"][["reporterISO", "period", "freqCode"]].drop_duplicates().assign(_hx=True)
    d = d.merge(has_x, on=["reporterISO", "period", "freqCode"], how="left")
    d = d[~(d.flowCode.isin(["RX", "DX"]) & d._hx.eq(True))]
    d["hs_code"] = d.cmdCode.astype(str)
    d["hs_level"] = d.hs_code.str.len()
    d["period"] = d.period.astype(str)
    d["qty_unit"] = d.qtyUnitAbbr.fillna("N/A")
    for c in ("qty", "netWgt", "primaryValue"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    g = (d.groupby(["reporter", "partner", "flow", "hs_code", "hs_level", "period", "freqCode"], as_index=False)
         .agg(value_usd=("primaryValue", "sum"), qty=("qty", lambda s: s.sum(min_count=1)),
              qty_unit=("qty_unit", "first"), net_kg=("netWgt", lambda s: s.sum(min_count=1))))
    g["source"] = "comtrade_tariffline"
    return g.rename(columns={"freqCode": "freq"})


def final_baseline():
    """HS6 'final' data for US transformer imports: the 2022 tariff-line files carry no quantities."""
    codes = ",".join(c for c in B_CODES if c < "850440")
    frames = [ct.final("A", "2021,2022,2023,2024,2025", M["USA"], codes, "M", p) for p in (M["CHN"], 0)]
    d = pd.concat(frames, ignore_index=True)
    out = pd.DataFrame({"reporter": "USA", "partner": d.partnerISO.replace({"W00": "WLD"}), "flow": "M",
                        "hs_code": d.cmdCode.astype(str), "hs_level": 6, "period": d.period.astype(str), "freq": "A",
                        "value_usd": d.primaryValue, "qty": d.qty, "qty_unit": d.qtyUnitAbbr, "net_kg": d.netWgt,
                        "source": "comtrade_final", "qty_estimated": d.isQtyEstimated})
    out.to_csv(CLEAN / "comtrade_final_us_transformers.csv", index=False)


def main():
    final_baseline()
    js = jobs()
    print(f"{len(js)} queries")
    with ThreadPoolExecutor(8) as ex:
        frames = [f for f in ex.map(run_one, js) if len(f)]
    raw = pd.concat(frames, ignore_index=True)
    raw = raw.drop_duplicates()
    t = tidy(raw)
    t.to_parquet(CLEAN / "comtrade_tl.parquet", index=False)
    t.to_csv(CLEAN / "comtrade_tl.csv", index=False)
    print(len(raw), "raw rows ->", len(t), "tidy rows")
    print(t.groupby(["reporter", "flow", "freq"]).period.agg(["min", "max", "nunique"]).to_string())


if __name__ == "__main__":
    main()
