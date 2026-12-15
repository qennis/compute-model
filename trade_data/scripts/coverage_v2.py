"""Coverage record for the v2 customs pull: docs/corpus/coverage_trade.csv.

One row per (source, reporter, partner, flow, code family, period block) that should exist, with found (1/0), rows (tidy
rows: national line x partner x month), value_usd, the raw layer the rows came from, and the reason when found is 0.
Period blocks are calendar years for monthly data and A<year> for annual data.
"""
from __future__ import annotations

import json

import codes_v2
import pandas as pd
from common import CLEAN_V2, PROJECT, RAW_V2

OUT = PROJECT / "docs" / "corpus" / "coverage_trade.csv"
YEARS = list(range(2019, 2027))
COLS = ["source", "reporter", "partner", "flow", "family", "family_label", "family_origin", "period_block", "found", "rows",
        "value_usd", "raw_layer", "last_period_available", "reason"]


def _last(df: pd.DataFrame, **eq) -> str:
    m = pd.Series(True, index=df.index)
    for k, v in eq.items():
        m &= df[k].eq(v)
    s = df.loc[m & df.freq.eq("M"), "period"]
    return str(s.max()) if len(s) else ""


def _count(df: pd.DataFrame, fam: str) -> pd.DataFrame:
    """Rows under a family prefix, by (reporter, partner, flow, block)."""
    d = df[df.hs_code.astype(str).str.startswith(fam)]
    if not len(d):
        return pd.DataFrame(columns=["reporter", "partner", "flow", "block", "rows", "value_usd", "raw_layer"])
    return (d.groupby(["reporter", "partner", "flow", "block"], as_index=False)
            .agg(rows=("hs_code", "size"), value_usd=("value_usd", "sum"),
                 raw_layer=("raw_layer", lambda s: "+".join(sorted(set(s))))))


def load() -> dict[str, pd.DataFrame]:
    out = {}
    for name, src in (("comtrade_tl_v2", "comtrade_tariffline"), ("census_us_v2", "us_census"),
                      ("estat_japan_v2", "estat_japan_customs"), ("comext_v2", "eurostat_comext"),
                      ("gacc_monthly_v2", "gacc_portal")):
        f = CLEAN_V2 / f"{name}.parquet"
        if not f.exists():
            out[src] = pd.DataFrame(columns=["reporter", "partner", "flow", "hs_code", "period", "freq", "value_usd"])
            continue
        d = pd.read_parquet(f)
        d["period"] = d.period.astype(str)
        d["block"] = d.period.str[:4].where(d.freq.eq("M"), "A" + d.period.str[:4])
        if "raw_layer" not in d:
            d["raw_layer"] = "v2"
        d["raw_layer"] = d.raw_layer.fillna("v2")
        out[src] = d
    return out


def expected() -> list[dict]:
    fams = codes_v2.families()
    rows = []

    def add(source, reporter, partner, flow, side_or_all, blocks):
        for f, fam in fams.items():
            if side_or_all != "all" and side_or_all not in fam.sides:
                continue
            for b in blocks:
                rows.append({"source": source, "reporter": reporter, "partner": partner, "flow": flow, "family": f,
                             "family_label": fam.label, "family_origin": " ".join(fam.origins), "period_block": b})

    for flow in ("M", "X"):
        add("comtrade_tariffline", "CHN", "all", flow, "all", [str(y) for y in YEARS] + [f"A{y}" for y in range(2019, 2026)])
    # GACC (China customs portal, hand downloads): the request table's families in their direction, 2025-01 onward,
    # plus 2024 for the lines the v1 hand download covered (counted where found; not expected for the new families)
    for f, fam in fams.items():
        for o in fam.origins:
            if o.startswith("gacc#"):
                flow = "M" if "import" in fam.sides and gacc_direction(o) == "Import" else "X"
                for b in ("2025", "2026"):
                    rows.append({"source": "gacc_portal", "reporter": "CHN", "partner": "all", "flow": flow, "family": f,
                                 "family_label": fam.label, "family_origin": o, "period_block": b})
    for rep in ("KOR", "SGP", "MYS"):
        for part in ("CHN", "HKG"):
            add("comtrade_tariffline", rep, part, "X", "import", [str(y) for y in YEARS])
            add("comtrade_tariffline", rep, part, "M", "export", [str(y) for y in YEARS])
    for src, reps in (("us_census", ["USA"]), ("estat_japan_customs", ["JPN"]), ("eurostat_comext", ["EU27", "NLD", "DEU"])):
        for rep in reps:
            for part in ("CHN", "HKG"):
                add(src, rep, part, "X", "import", [str(y) for y in YEARS])
                add(src, rep, part, "M", "export", [str(y) for y in YEARS])
    return rows


def gacc_direction(origin: str) -> str:
    no = origin.split("#")[1]
    return next(r["direction"] for r in codes_v2.gacc_rows() if r["no"] == no)


def failures() -> dict:
    """source -> list of failure log entries, and the Comtrade quota/stop state if any."""
    out: dict = {}
    for name, src in (("census_us_v2", "us_census"), ("estat_japan_v2", "estat_japan_customs"), ("comext_v2", "eurostat_comext")):
        f = CLEAN_V2 / f"log_{name}.json"
        if f.exists():
            out[src] = [r for r in json.loads(f.read_text()) if str(r.get("status", "")).startswith("failed")]
    st = RAW_V2 / "comtrade_state.json"
    out["comtrade_state"] = json.loads(st.read_text()) if st.exists() else None
    return out


def reason(r: dict, last: str, fail: dict) -> str:
    y = r["period_block"].lstrip("A")
    src, rep = r["source"], r["reporter"]
    if src == "comtrade_tariffline" and rep == "CHN" and r["period_block"] in ("2025", "2026"):
        return "not published: China's monthly tariff-line series on Comtrade ends 2024-12 (see the gacc_portal rows from 2025-01)"
    if src == "gacc_portal":
        return "no rows in the hand-downloaded GACC files (the portal omits zero-trade months)"
    if last and r["period_block"][0] != "A" and y > last[:4]:
        return f"not yet published (series ends {last})"
    if src == "comtrade_tariffline" and fail.get("comtrade_state"):
        return f"maybe not fetched: Comtrade run stopped ({fail['comtrade_state'].get('reason', '')[:60]}); rerun pull_v2"
    fl = [f for f in fail.get(src, []) if str(f.get("period", "")).startswith(y) or f.get("table")]
    if fl:
        return "query failed: " + str(fl[0].get("status", ""))[:90]
    return "no trade recorded under this family for this reporter/partner/flow in the period (query answered, no rows)"


def build() -> pd.DataFrame:
    data, fail = load(), failures()
    exp = pd.DataFrame(expected())
    counts = []
    for src, d in data.items():
        if not len(d):
            continue
        for f in codes_v2.families():
            c = _count(d, f)
            c["source"], c["family"] = src, f
            counts.append(c)
    cnt = pd.concat(counts, ignore_index=True).rename(columns={"block": "period_block"})
    cnt.loc[cnt.reporter.eq("CHN") & cnt.source.isin(["comtrade_tariffline", "gacc_portal"]), "partner"] = "all"
    cnt = (cnt.groupby(["source", "reporter", "partner", "flow", "family", "period_block"], as_index=False)
           .agg(rows=("rows", "sum"), value_usd=("value_usd", "sum"), raw_layer=("raw_layer", lambda s: "+".join(sorted(set(
               "+".join(s).split("+")))))))
    m = exp.merge(cnt, on=["source", "reporter", "partner", "flow", "family", "period_block"], how="left")
    m["rows"] = m.rows.fillna(0).astype(int)
    m["found"] = (m.rows > 0).astype(int)
    lasts = {}
    for src, d in data.items():
        for rep in m.loc[m.source.eq(src), "reporter"].unique():
            lasts[(src, rep)] = _last(d, reporter=rep) if len(d) else ""
    m["last_period_available"] = [lasts.get((s, r), "") for s, r in zip(m.source, m.reporter)]
    m["reason"] = [("" if f else reason(r, lasts.get((r["source"], r["reporter"]), ""), fail))
                   for f, r in zip(m.found, m.to_dict("records"))]
    extra = []
    for flow in ("M", "X"):
        extra.append({"source": "comtrade_tariffline", "reporter": "TWN", "partner": "CHN+HKG", "flow": flow, "family": "all",
                      "family_label": "all families", "family_origin": "", "period_block": "2019-2026", "found": 0,
                      "rows": 0, "reason": "Taiwan is not a Comtrade reporter (partner code 490 'Other Asia, nes' only); "
                      "Taiwan-China flows are in the China-reported rows with partner TWN. Taiwan's own customs portal "
                      "(portal.sw.nat.gov.tw) has no public API; not attempted"})
    m = pd.concat([m, pd.DataFrame(extra)], ignore_index=True)
    m["value_usd"] = m.value_usd.round(0)
    return m[COLS]


def main() -> None:
    m = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    m.to_csv(OUT, index=False)
    print(len(m), "coverage rows;", int(m.found.sum()), "found")
    print(m.groupby(["source", "reporter", "flow"]).found.agg(["size", "sum"]).to_string())


if __name__ == "__main__":
    main()
