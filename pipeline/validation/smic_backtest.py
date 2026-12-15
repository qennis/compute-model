"""The SMIC backtest with scanner slack, from the script smic6.py (archived verbatim at
archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/smic6.py; its run is runs/20261015-smic-p6).

Replays the controls in force from 2023 (configs/smic.yaml: params_smic overrides, scenario `replay`) on the backtest's 1,000 draws and
scores the share of draws whose 2023Q4->2025Q4 growth of advanced output falls in the record's range (B20: 1.3 low, about 2.7
central, 5 high), by variant on the same draws. The logic is smic6.py's, with an output-folder argument, module state set up in each
worker by an initializer, and the variant import_qual_arrival added. Writes <out>/smic_backtest6_draws.csv and
<out>/smic_backtest6_scores.csv.

Usage: python -m pipeline.validation.smic_backtest OUT_DIR [--workers N]
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import yaml

from model import china
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ["default", "no_slack", "phase5", "p_low", "p_high", "gate_fails", "smic_op_litho", "import_qual_arrival"]  # the last: D140
KEYS = ("litho.N_W0", "litho.M0", "etch.M0_rel", "smic.litho.headroom", "etch.headroom")
_S: dict = {}


def _init() -> None:
    cfg0 = yaml.safe_load(open(ROOT / "configs" / "smic.yaml"))
    dirs = cfg0["params_dir"] if isinstance(cfg0["params_dir"], list) else [cfg0["params_dir"]]
    t = apply_overrides(load_params([ROOT / d for d in dirs]), cfg0["overrides"])
    ec = cfg0["stochastic"]
    names, X = sample(t, ec["draws"], ec["seed"], *sampling_args(cfg0))
    _S.update(cfg0=cfg0, t=t, g=make_grid(cfg0["horizon"]), names=names, X=X, c_A=cfg0["scenarios"]["allied"]["replay"])


def one(i: int) -> list[dict]:
    """The SMIC backtest's rows for one draw, one per variant."""
    t, g, names, X, c_A, cfg0 = _S["t"], _S["g"], _S["names"], _S["X"], _S["c_A"], _S["cfg0"]
    p = values(t, dict(zip(names, X[i])))
    rows = []
    for v in VARIANTS:
        cfg = variant_cfg(cfg0, v)
        base = china.simulate(p, cfg, g)
        y = china.simulate(p, cfg, g, c_A=c_A, base=base)["made"]
        rows.append(dict(variant=v, draw=i, growth_2325=y[12] / max(y[4], 1e-12), stall=y[12] <= y[0], **{k: p[k] for k in KEYS if k in p}))
    return rows


def score(x: pd.DataFrame) -> pd.Series:
    """Shares of draws in each band of 2023-25 growth, and the share with no stall."""
    gr = x.growth_2325
    return pd.Series(
        dict(
            n=len(x),
            no_stall=(~x.stall).mean(),
            below_low_1_3=(gr < 1.3).mean(),
            low_to_central_1_3_2_7=((gr >= 1.3) & (gr < 2.7)).mean(),
            central_to_high_2_7_5=((gr >= 2.7) & (gr <= 5)).mean(),
            above_high_5=(gr > 5).mean(),
            within_record_1_3_5=((gr >= 1.3) & (gr <= 5)).mean(),
            at_central_2_7_or_more=(gr >= 2.7).mean(),
            near_central_2_2_to_3_2=((gr >= 2.2) & (gr <= 3.2)).mean(),
            growth_p05=gr.quantile(0.05),
            growth_p50=gr.median(),
            growth_p95=gr.quantile(0.95),
        )
    )


def main() -> None:
    """Command line: run the SMIC backtest."""
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _init()
    n = len(_S["X"])
    with ProcessPoolExecutor(a.workers, initializer=_init) as ex:
        d = pd.DataFrame([r for rows in ex.map(one, range(n), chunksize=10) for r in rows])
    d.to_csv(out / "smic_backtest6_draws.csv", index=False)
    s = d.groupby("variant", sort=False).apply(score)
    s.to_csv(out / "smic_backtest6_scores.csv")
    print(s.round(3).T.to_string())
    for v in ("default", "no_slack"):
        dd = d[d.variant == v]
        print(v, dd[["growth_2325"] + [k for k in KEYS if k in dd]].corr(method="spearman").growth_2325.round(2).to_dict())


if __name__ == "__main__":
    main()
