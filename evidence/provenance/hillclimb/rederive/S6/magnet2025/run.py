"""The magnet 2025 cross-check (PLAN.md, hashed before this ran): S5's RB1 replay under the current method (kint, the `new` correction
set; beside: registered_old, new-without-D336), v1 and v2, in_sample and loo, 1000 draws, seed 1. Writes results.csv, by_industry.csv.
Usage: python evidence/provenance/hillclimb/rederive/S6/magnet2025/run.py [--n 1000]"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.retal import backtest as bt
from pipeline.retal import decomp, dollar, params
from pipeline.retal.draws import draw

OUT = Path(__file__).resolve().parent
RUNS = (("kint", "new"), ("registered", "new"), ("kint", "new-without-D336"))


def replay(ep, P, sp, method, corr, sample):
    S, case = bt.episode_case(sp, "RB1", ep, sample)
    Pr = bt.replay_draws(P, ep, sample)
    res = dollar.run(case, Pr, S, dollar.Opts(method=method, trace=True, cells=True, weeks=int(ep["weeks"]), chunk=250,
                                              **dollar.CORRECTIONS[corr]))
    return S, case, Pr, res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)
    sp = params.spec()
    full = params.load(params.PARAMS_DIR)
    rows, inds = [], []
    for ver in (bt.V1, bt.V2):
        spec = bt.load_spec(ver.spec_file)
        for sample in bt.SAMPLES:
            ep = spec["episodes"]["RB1"]
            if ver is bt.V2:
                P, ep = bt.v2_draws(params.headline_table(full), ep, sample, a.n, 1)
            else:
                P = draw(params.headline_table(full), n=a.n, seed=1)
            for method, corr in RUNS:
                S, case, Pr, res = replay(ep, P, sp, method, corr, sample)
                W = int(ep["weeks"])
                bar = bt.observe(res, ep["observable"]["method_output"], W)
                ass = bt.assess_with(bar, bt.bar_assessment(ep))
                allus = bt.observe(res, dict(kind="va", countries=["US"], line="va_direct", industries="all"), W)
                beside = {b["name"]: bt.observe(res, b["method_output"], W) for b in ep.get("beside", []) or []
                          if b.get("method_output", {}).get("kind", "none") != "none"}
                cells = decomp.cell_table(case, ver.name, method, S, Pr, res)
                mag = cells[cells.input == "magnet"]
                q = lambda x: (float(np.quantile(x, .05)), float(np.median(x)), float(np.quantile(x, .95)), float(np.mean(x)))  # noqa: E731
                r = dict(version=ver.name, sample=sample, method=dollar.METHOD_LABEL[method], correction=corr,
                         auto_q05=q(bar)[0], auto_median=q(bar)[1], auto_q95=q(bar)[2], auto_mean=q(bar)[3],
                         ceiling_share_at_or_below=ass.get("share_at_or_below"), ceiling_passed=ass.get("passed"),
                         median_over_ceiling=q(bar)[1] / 1.96, median_over_central=q(bar)[1] / 0.09,
                         us_all_median=q(allus)[1], us_all_mean=q(allus)[3], us_all_q95=q(allus)[2],
                         magnet_cells_mean=float(mag.va_bn_mean.sum()), all_cells_mean=float(cells.va_bn_mean.sum()))
                for nm, x in beside.items():
                    r[f"{nm}_median"] = float(np.median(x))
                rows.append(r)
                for x in cells.head(15).itertuples():
                    inds.append(dict(version=ver.name, sample=sample, method=r["method"], correction=corr, input=x.input,
                                     industry=x.industry, name=x.industry_name, va_bn_mean=x.va_bn_mean, va_bn_median=x.va_bn_median,
                                     use_share=x.use_share, shortfall_share=x.shortfall_share))
                print(ver.name, sample, r["method"], corr, f"autos median {r['auto_median']:.3f} (q95 {r['auto_q95']:.3f}); "
                      f"US all mean {r['us_all_mean']:.3f}; magnet cells {r['magnet_cells_mean']:.3f}", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "results.csv", index=False, float_format="%.6g")
    pd.DataFrame(inds).to_csv(OUT / "by_industry.csv", index=False, float_format="%.6g")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
