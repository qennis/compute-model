"""The magnet rationing variant's measurement (PLAN.md, hashed before; D347 filed at c2ff1e7): TCB and C1, v1/v2, kint, `new` vs
`new-magnet-value`, 1000 draws, seed 1: year-1 va_direct, magnet loss by country, D346a's essential multiple per missing dollar; beside,
the RB1 2025 replay. Writes results.csv, magnet_by_country.csv, rb1.csv."""
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.retal import backtest as bt
from pipeline.retal import decomp, dollar, params
from pipeline.retal.draws import draw

OUT = Path(__file__).resolve().parent
ESSENTIAL = {"chips", "legacy_chips", "memory", "backend", "magnet", "mlcc", "pcb", "power_supply", "optics_module", "optics", "lasers",
             "tool_parts", "vacuum_pumps", "turbine_parts", "compound_wafers", "si_wafer"}
CORRS = ("new", "new-magnet-value")


def main() -> int:
    sp = params.spec()
    full = params.load(params.PARAMS_DIR)
    rows, mags, rb = [], [], []
    for v in ("v1", "v2"):
        t, _ = params.apply_version(params.headline_table(full), full, v)
        P = draw(t, n=1000, seed=1)
        R = dollar.Rows(P, sp)
        for case in ("TCB", "C1"):
            for corr in CORRS:
                res = dollar.run(case, P, sp, dollar.Opts(method="kint", cells=True, chunk=50, weeks=52, trace=True,
                                                          **dollar.CORRECTIONS[corr]))
                y1 = res.total("va_direct")[:, len(res.years)]
                df = decomp.cell_table(case, v, "kint", sp, P, res)
                an = decomp.anchor(df, P)
                loss = mv = 0.0
                for r in an.itertuples():
                    key = (r.input, r.country, "not_delivered")
                    if r.input not in ESSENTIAL or not (r.china_imports_bn > 0) or key not in res.trace:
                        continue
                    Dd = np.asarray(res.trace[key], dtype=np.float64)[:, :52].sum(axis=1) / 52.0
                    s = np.asarray(R.china_share(r.input, r.country), dtype=np.float64)
                    loss += r.loss_va_bn_y1
                    mv += float(np.mean(Dd * r.china_imports_bn / np.where(s > 0, s, np.nan)))
                rows.append(dict(case=case, version=v, correction=corr, y1_mean=float(y1.mean()), y1_median=float(np.median(y1)),
                                 essential_loss_bn=loss, essential_missing_bn=mv, essential_multiple_per_missing=loss / mv if mv else np.nan,
                                 magnet_loss_bn=float(df[df.input == "magnet"].va_bn_mean.sum())))
                for c, x in df[df.input == "magnet"].groupby("country").va_bn_mean.sum().items():
                    mags.append(dict(case=case, version=v, correction=corr, country=c, magnet_loss_bn=float(x)))
                print(case, v, corr, f"y1 mean {y1.mean():.1f}", flush=True)
        # beside: RB1's 2025 replay (S5's path, magnet2025/run.py), in_sample, `new` vs the variant
        ver = bt.V1 if v == "v1" else bt.V2
        spec = bt.load_spec(ver.spec_file)
        ep = spec["episodes"]["RB1"]
        Pe = P if v == "v1" else None
        if v == "v2":
            Pe, ep = bt.v2_draws(params.headline_table(full), ep, "in_sample", 1000, 1)
        S, case = bt.episode_case(sp, "RB1", ep, "in_sample")
        Pr = bt.replay_draws(Pe if v == "v2" else draw(params.headline_table(full), n=1000, seed=1), ep, "in_sample")
        for corr in CORRS:
            res = dollar.run(case, Pr, S, dollar.Opts(method="kint", trace=True, weeks=int(ep["weeks"]), **dollar.CORRECTIONS[corr]))
            x = bt.observe(res, ep["observable"]["method_output"], int(ep["weeks"]))
            a = bt.assess_with(x, bt.bar_assessment(ep))
            rb.append(dict(version=v, correction=corr, autos_median=float(np.median(x)), autos_q95=float(np.quantile(x, .95)),
                           ceiling_share_at_or_below=a.get("share_at_or_below")))
    pd.DataFrame(rows).to_csv(OUT / "results.csv", index=False, float_format="%.6g")
    pd.DataFrame(mags).to_csv(OUT / "magnet_by_country.csv", index=False, float_format="%.6g")
    pd.DataFrame(rb).to_csv(OUT / "rb1.csv", index=False, float_format="%.6g")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
