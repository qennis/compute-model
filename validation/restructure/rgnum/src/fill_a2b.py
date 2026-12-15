"""FILL_A2_runs2 (D-RS-ARTFIG2-08): delay_fold_h200_2030 and west_delay_targeted_2030 from the fabf1bc8 grid exports, and
hbm_logic_growth_ratio from bchina.simulate(full=True) on the grid's draws at fabf1bc8.

Usage (cwd = a checkout at fabf1bc8, PYTHONPATH = that checkout):
    python fill_a2b.py exports EXPORT_DIR OUT_CSV
    python fill_a2b.py hbm OUT_CSV [n_per_seed]
"""

import sys

import numpy as np
import pandas as pd

SEEDS = (1, 2, 3, 4, 5)


def load(exp, combo, key):
    """One export array, seeds concatenated."""
    return np.concatenate([np.load(f"{exp}/{combo}/s{s}.npz")[key] for s in SEEDS])


def exports(exp, out):
    """The export-read keys (fold with H200, targeted West delay and their references) to OUT_CSV."""
    rows = []
    for key, combo, arr, col in [
        ("delay_fold_h200_2030", "match_ndaa10323_fold_h200+retal_tcf", "delay_china_installed", 16),
        ("delay_fold_2030", "match_ndaa10323_fold+retal_tcf", "delay_china_installed", 16),
        ("west_delay_targeted_2030", "ndaa_fy27_final+retal_tai", "delay_west_installed", 15),
        ("west_delay_tc_2030", "ndaa_fy27_final+retal_tc", "delay_west_installed", 15),
    ]:
        x = load(exp, combo, arr)[:, col]
        rows.append(
            dict(
                key=key,
                combo=combo,
                array=arr,
                column=col,
                n=x.size,
                n_nan=int(np.isnan(x).sum()),
                p05=np.nanquantile(x, 0.05),
                median=np.nanmedian(x),
                p95=np.nanquantile(x, 0.95),
                share_zero=float(np.mean(x == 0)),
            )
        )
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows).round(3).to_string())


def hbm(out, n=2000):
    """hbm_logic_growth_ratio from bchina.simulate(full=True), without controls and under the package."""
    from grid import build as gb
    from model import bchina, bseries

    cfg0, table, grid, lib = gb.setup()
    mi = gb._mi(lib, "ndaa_fy27_final")
    cfg_p = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
    res = {"none": [], "package": []}
    for s in SEEDS:
        P = gb.batch_P(table, cfg0, s, n)
        for lab, cfg, c_A in (("none", cfg0, None), ("package", cfg_p, dict(mi.c_A))):
            Pd = bseries.derived(P, cfg)
            b = bchina.simulate(Pd, cfg, grid, full=True)
            r = b if c_A is None else bchina.simulate(Pd, cfg, grid, c_A, base=b, full=True)
            ch = r["chips"]
            hb = np.min([np.asarray(v) for g, v in ch.items() if g.startswith("hbm_")], axis=0)
            lg = np.min([np.asarray(ch[g]) for g in ("litho", "etch", "track")], axis=0)
            gh, gl = hb[:, 15] / hb[:, 0], lg[:, 15] / lg[:, 0]
            res[lab].append(np.c_[np.full(n, s), np.arange(n), gh, gl, gh / gl])
        print("seed", s, "done", flush=True)
    rows = []
    for lab, v in res.items():
        a = np.concatenate(v)
        pd.DataFrame(a, columns=["seed", "draw", "hbm_growth", "logic_growth", "ratio"]).to_csv(out.replace(".csv", f"_{lab}_draws.csv"), index=False)
        for j, k in ((2, "hbm_growth"), (3, "logic_growth"), (4, "ratio")):
            x = a[:, j]
            rows.append(
                dict(
                    state=lab,
                    quantity=k,
                    n=x.size,
                    n_nonfinite=int((~np.isfinite(x)).sum()),
                    p05=np.nanquantile(x, 0.05),
                    median=np.nanmedian(x),
                    p95=np.nanquantile(x, 0.95),
                )
            )
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows).round(3).to_string())


if __name__ == "__main__":
    if sys.argv[1] == "exports":
        exports(sys.argv[2], sys.argv[3])
    else:
        hbm(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2000)
