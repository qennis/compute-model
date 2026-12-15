"""Year-1 decomposition of a case's dollar loss by input x country x industry (main's 075-reply: TAI's size; TCB beside it).

For one case, version and method, on the dollar step's own draws (1,000, seed 1; the same draws as validation/results/retal/<version>),
each industry's year-1 lost output is split over the inputs that hit it by the log-share rule of dollar._cells: industry j's loss
f_j = 1 - prod_i (1 - h_ij) is split week by week in proportion to -log(1 - h_ij), the inputs' additive parts of -log(1 - f_j). The
split is exact (an industry's cells add up to its loss), symmetric in the inputs, and the same throughout. Values: direct value added
(va_direct), USD bn at 2025 prices, year 1, means over the draws (shares of the case total are ratios of means, so they add up).

Each cell carries: its share of the case total; the input's cut depth (the case's depth rows, centrals); k_i (central); the shortfall
share the industry faced (mean over draws and year-1 weeks); the end-use share u_ij (mean); whether the industry holds the named AI /
data-centre buyers (cases.yaml named_industries n: BEA 518200, 334111, 334413, 334418, 33441A; MIC 593101, 594101, 342102, 321101,
321102, 329902; ICIO J62_63, C26, the last a whole electronics industry); the industry's gross output and value added (USD bn 2025).

Anchor (075-reply item 3): the inputs' China-sourced import value by country = imports from all partners (RT2b's trade_values.csv,
from RT3's claims; HS6 lines mapped to inputs below) x China's import share (rc.import_share.<input>.<country>, central). Inputs with no
import value on record are listed as such.

Usage: python -m pipeline.retal.decomp --case TAI --version v1 [--method registered] [--out DIR]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import dollar, params, value
from .draws import draw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S6" / "decomp"
TRADE = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "RT2b" / "build" / "out" / "trade_values.csv"
# HS6 lines of RT2b's trade_values.csv that are the input itself (the builder's mapping; ambiguous lines are left out and said so)
HS = {"mlcc": ["853224"], "pcb": ["853400"], "power_supply": ["850440"], "ccl": ["741021"], "magnet": ["850511"],
      "transformer": ["850421", "850422", "850423", "850433", "850434"], "switchgear": ["853521", "853529", "853590", "853720"],
      "hv_cable": ["854460"], "genset": ["850211", "850212", "850213"], "chiller": ["841869"], "storage_cell": ["850760"],
      "graphite_natural": ["250410", "250490"], "graphite_synthetic": ["380110", "380190"], "antimony": ["811010"],
      "tungsten": ["810110", "810194"], "fluorspar": ["252921", "252922"], "hf": ["281111"], "neon": ["280429"], "si_wafer": ["381800"],
      "yttrium": ["284690"]}
HS_NOTE = ("8112.92 / 8112.99 hold gallium, germanium, indium and others together and 2805.30 / 2846.90 mix rare earths: not split to "
           "inputs; chips, legacy chips, memory, back-end, optics, optical modules, lasers, vacuum pumps, tool parts, turbine parts, "
           "compound wafers, glass fabric, phosphoric acid, WF6, ceria, tantalum: no import value in RT2b's trade_values.csv")
TOP = 30
POST_HOC = "POST HOC corrected (D336, D337: designed after the anchor bar failed)"


def at_end(t: pd.DataFrame, end: str, prefix: str = "rc.pline.") -> pd.DataFrame:
    """Every `prefix` row held at its low or high end (D336's safeguard (ii): the anchor with the bands at their ends)."""
    t = t.copy()
    rows = [k for k in t.index if k.startswith(prefix)]
    col = {"low": "value_low", "high": "value_high"}[end]
    for k in rows:
        v = t.loc[k, col]
        t.loc[k, "value_central"] = v if str(v) != "" else t.loc[k, "value_central"]
        t.loc[k, ["value_low", "value_high"]] = ""
    return t


def run_case(case: str, version: str, method: str = "registered", n: int = 1000, seed: int = 1, correction: str = "",
             pline_end: str | None = None):
    sp = params.spec()
    full = params.load(params.PARAMS_DIR)
    t, _ = params.apply_version(params.headline_table(full), full, version)
    if pline_end:
        t = at_end(t, pline_end)
    P = draw(t, n=n, seed=seed)
    sw: dict = dollar.CORRECTIONS[correction] if correction else {}
    res = dollar.run(case, P, sp, dollar.Opts(method=method, cells=True, chunk=50, weeks=52, **sw))
    return sp, P, res


def cell_table(case: str, version: str, method: str, sp, P, res) -> pd.DataFrame:
    named = {t: set(v) for t, v in sp.cases.get("named_industries", {}).get("n", {}).items()}
    depth: dict[str, list[str]] = {}
    for _, cs in dollar.layers(sp, case):           # a stacked case (D331, D332): every layer's instruments
        for name in cs["instruments"]:
            ins = sp.cases["instruments"][name]
            inputs = dollar._inputs(sp, dollar.Rows(P, sp), ins["inputs"])
            for i in inputs:
                d = f"{ins['depth_row']}={P.centrals.get(ins['depth_row'], float('nan')):g}" + (" x rc.own_abroad" if ins.get("times") else "")
                if d not in depth.get(i, []):
                    depth.setdefault(i, []).append(d)
    rows = []
    for (c, i, j), go_mn in res.cells.items():
        lc, lj = c.lower(), j.lower()
        va = go_mn * P[f"rc.vago.{lc}.{lj}"] * value.factor(P, c, "va") / 1000
        info = res.cell_info.get((c, i, j), {})
        go_ind = P.centrals.get(f"rc.go.{lc}.{lj}", float("nan"))
        tbl = params.table_of(c)
        rows.append(dict(case=case, version=version, method=method, country=c, input=i, table=tbl, industry=j,
                         industry_name=sp.names.get(tbl, {}).get(j, ""), va_bn_mean=float(np.mean(va)), va_bn_median=float(np.median(va)),
                         depth="; ".join(depth.get(i, [])) or ("magnet pool (the elements' magnet use and imported magnets)"
                                                               if i == "magnet" else ""),
                         k=P.centrals.get(f"rc.k.{i}", float("nan")), shortfall_share=info.get("shortfall", float("nan")),
                         use_share=info.get("use_share", float("nan")), ai_dc_industry=j in named.get(tbl, set()),
                         industry_go_bn=float(np.mean(go_ind * value.factor(P, c, "go") / 1000)),
                         industry_va_bn=float(np.mean(go_ind * P[f"rc.vago.{lc}.{lj}"] * value.factor(P, c, "va") / 1000))))
    df = pd.DataFrame(rows)
    tot = df.va_bn_mean.sum()
    df["share_of_case"] = df.va_bn_mean / tot if tot else 0.0
    return df.sort_values("va_bn_mean", ascending=False).reset_index(drop=True)


def anchor(case_cells: pd.DataFrame, P) -> pd.DataFrame:
    """Year-1 loss by input and country against the inputs' China-sourced import value (all partners x China's import share)."""
    tv = pd.read_csv(TRADE, dtype={"hs6": str})
    loss = case_cells.groupby(["input", "country"]).va_bn_mean.sum().reset_index()
    rows = []
    for r in loss.itertuples():
        hs = HS.get(r.input, [])
        imp = tv[(tv.hs6.isin(hs)) & (tv.country == r.country)].imports_all_partners_usd.sum() / 1e9 if hs else float("nan")
        sh_row = f"rc.import_share.{r.input}.{r.country.lower()}"
        sh = P.centrals.get(sh_row, float("nan"))
        cn = imp * sh if hs and not np.isnan(sh) else float("nan")
        rows.append(dict(input=r.input, country=r.country, loss_va_bn_y1=r.va_bn_mean, imports_all_bn=imp if hs else float("nan"),
                         china_import_share=sh, china_imports_bn=cn, loss_to_china_imports=(r.va_bn_mean / cn) if cn and cn > 0 else
                         float("nan"), hs6=";".join(hs)))
    return pd.DataFrame(rows).sort_values("loss_va_bn_y1", ascending=False).reset_index(drop=True)


GAPS_NOTE = ("covered: inputs with an HS6 line of their own in trade_values.csv and a China import-share row; not covered: inputs with no "
             "import value on record, mixed HS lines, and rows whose all-partner imports are 0 in the file (a data gap, not a zero)")


def anchor_summary(anchor_df: pd.DataFrame, case: str, version: str, method: str) -> dict:
    """S7's plausibility bar (main's 077-reply item 4): the year-1 loss over the China-sourced import value of the covered inputs, per
    case, version and method, with the coverage gaps named. A cell is covered where its China-sourced import value is above 0."""
    a = anchor_df
    cov = a[a.china_imports_bn.fillna(0) > 0]
    loss_all, loss_cov, imp = float(a.loss_va_bn_y1.sum()), float(cov.loss_va_bn_y1.sum()), float(cov.china_imports_bn.sum())
    gaps = a[~a.index.isin(cov.index)]
    return dict(case=case, version=version, method=method, loss_y1_bn=loss_all, loss_covered_bn=loss_cov,
                covered_share_of_loss=(loss_cov / loss_all) if loss_all else 0.0, china_imports_covered_bn=imp,
                multiple=(loss_cov / imp) if imp > 0 else float("nan"),
                uncovered_inputs=";".join(sorted(set(gaps.input))), zero_import_rows=";".join(
                    sorted(f"{r.input}.{r.country}" for r in gaps.itertuples() if r.hs6 and r.hs6 == r.hs6 and (r.imports_all_bn or 0) == 0)),
                note=GAPS_NOTE)


ANCHOR_BAR = 5.0          # main's 079-reply: above about 5x, the top 10 cells are justified one by one, or the case is flagged


def flag_cells(cells: pd.DataFrame, summary: dict, bar: float = ANCHOR_BAR, top: int = 10) -> pd.DataFrame:
    """Main's 079 bar: where a case's year-1 anchor multiple is above `bar`, its top `top` cells, each with the facts a one-line
    justification needs and a justification column that starts as UNEXPLAINED (a person fills it, or FINAL flags the case). Empty
    when the multiple is at or below the bar (or not defined). No number is tuned to it."""
    m = summary.get("multiple")
    if m is None or not np.isfinite(m) or m <= bar:
        return pd.DataFrame()
    t = cells.sort_values("va_bn_mean", ascending=False).head(top).copy()
    t["anchor_multiple"] = m
    t["facts"] = [f"k {r.k:g}; shortfall {r.shortfall_share:.2f}; end-use share {r.use_share:.3g}; AI/DC industry {r.ai_dc_industry}; "
                  f"industry VA {r.industry_va_bn:.1f}bn" for r in t.itertuples()]
    t["justification"] = "UNEXPLAINED: justify in one line or flag the case in FINAL (main's 079)"
    return t[["case", "version", "method", "country", "input", "industry", "industry_name", "va_bn_mean", "share_of_case",
              "anchor_multiple", "facts", "justification"]]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--version", choices=params.VERSIONS, default="v1")
    ap.add_argument("--method", default="registered")
    ap.add_argument("--correction", choices=sorted(dollar.CORRECTIONS), default=None, help="the S6 corrections (D326, D328); default none")
    ap.add_argument("--pline-end", choices=["low", "high"], default=None, help="D336's bands (rc.pline.*) held at their low or high end")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    sp, P, res = run_case(a.case, a.version, a.method, correction=a.correction or "", pline_end=a.pline_end)
    df = cell_table(a.case, a.version, a.method, sp, P, res)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{a.case}_{a.version}_{a.method}" + (f"_{a.correction}" if a.correction else "") + (f"_pline{a.pline_end}" if a.pline_end else "")
    df.to_csv(out / f"cells_{stem}.csv", index=False, float_format="%.6g")
    df.head(TOP).to_csv(out / f"top30_{stem}.csv", index=False, float_format="%.6g")
    by_in = df.groupby(["input"]).agg(va_bn_mean=("va_bn_mean", "sum"), share=("share_of_case", "sum")).sort_values("va_bn_mean", ascending=False)
    by_in.to_csv(out / f"by_input_{stem}.csv", float_format="%.6g")
    ai = df.groupby("ai_dc_industry").share_of_case.sum()
    an = anchor(df, P)
    an.to_csv(out / f"anchor_{stem}.csv", index=False, float_format="%.6g")
    summ = anchor_summary(an, a.case, a.version, a.method)
    summ["correction"] = a.correction or ""
    summ["pline_end"] = a.pline_end or ""
    summ["label"] = POST_HOC if dollar.post_hoc(a.correction or "") else ""
    summ["status"] = "FAILING" if summ["multiple"] > ANCHOR_BAR else "passes"
    pd.DataFrame([summ]).to_csv(out / f"anchor_summary_{stem}.csv", index=False, float_format="%.6g")
    fl = flag_cells(df, summ)
    if not fl.empty:
        fl.to_csv(out / f"anchor_top10_{stem}.csv", index=False, float_format="%.6g")
    total = float(np.mean(res.total("va_direct")[:, len(res.years)]))
    print(f"{stem}: year-1 va_direct mean {total:.1f}bn; cells {df.va_bn_mean.sum():.1f}bn; AI/DC-industry share {ai.get(True, 0):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
