"""D-RS-B4W-01: the headline and the paired realloc_cost under model.fleet_wear shared (default) and by_group.

The registered pairs (match_s4281 + retal_tc, match_fold + retal_tcf) x each reallocation response (realloc_none / mix / floor / full),
on the grid's shared draw index (grid.build.batch_P: seeds 1-5 x 2,000, the grid's parameter dirs, the lead slice), run once per
setting with nothing else changed. Per draw: China / West / relative delay_installed at q8 / q16 / q28; realloc_cost by calendar year,
direct (rest_loss - the same scenario's rest_loss_cut) and paired (rest_loss - realloc_none's rest_loss_cut, same regime), in USD
million at econ.cn.rest_value_usd_bn_yr drawn per draw, as the grid prices it (the Chinese-owned basis already: D-RS-B4W-03).

    python validation/restructure/b4w/fleet_wear.py run --scratch DIR [--seeds 1 2 3 4 5] [--n 2000]     # per-draw arrays to DIR
    python validation/restructure/b4w/fleet_wear.py summarise --scratch DIR                            # the CSVs below

Writes validation/restructure/b4w/: FLEET_WEAR_HEADLINE.csv (per combo x side x quarter: p05 / p50 / p95 under each setting and the
per-draw paired difference by_group - shared: median, p05, p95; flags), FLEET_WEAR_REALLOC.csv (the same for realloc_cost by reading,
year and scaling). The per-draw arrays stay in the scratch folder (delete it after summarising).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "validation" / "restructure" / "b4w"
SETTINGS = ("shared", "by_group")
QS = (8, 16, 28)
SIDES = {"china": "delay_china_installed", "west": "delay_west_installed", "relative": "relative_installed"}
REALLOC = ("realloc_none", "realloc_mix", "realloc_floor", "realloc_full")
YEARS = (2027, 2028, 2029, 2030)
THRESH = 0.3


def combos(lib, cfg):
    """The 8 registered combos: (combo id, policy, retaliation, regime, realloc id, c_A, cfg_model)."""
    from grid import build as gb

    P = gb.plan(lib, cfg)
    out = []
    for c in P["core"]:
        if (c["policy"], c["retal"]) in (gb.HEADLINE, gb.FOLD_PAIR) and len(c["responses"]) == 1 and c["responses"][0] in REALLOC:
            regime = "hold" if (c["policy"], c["retal"]) == gb.HEADLINE else "fold"
            out.append(dict(c, regime=regime, realloc=c["responses"][0]))
    assert len(out) == 8, [c["combo"] for c in out]
    return out


def run(scratch: Path, seeds, n):
    """Evaluate the registered combos per setting and seed; save per-draw arrays to the scratch folder."""
    from econ.china_econ import params as cep
    from econ.china_econ import rest
    from grid import build as gb
    from model import bseries
    from model.core import sampling_args
    from pipeline.restructure import policy_run as pr

    scratch.mkdir(parents=True, exist_ok=True)
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    cs = combos(lib, cfg0)
    by_model: dict = {}
    for c in cs:
        by_model.setdefault(json.dumps(c["cfg_model"], sort_keys=True), []).append(c)
    for setting in SETTINGS:
        for seed in seeds:
            f = scratch / f"{setting}_s{seed}.npz"
            if f.exists():
                continue
            store = {}
            P = gb.batch_P(table, cfg0, seed, n)
            E = cep.draws(n, seed, sampling_args(cfg0)[0])
            store["value"] = np.asarray(E["econ.cn.rest_value_usd_bn_yr"], float)
            for grp in by_model.values():
                cfg_model = dict(grp[0]["cfg_model"], fleet_wear=setting)
                allied = {gb._scen(c): c["c_A"] for c in grp}
                retal = {"R0": {}}
                for c in grp:
                    retal[c["retal"]] = dict(gb._mi(lib, c["retal"]).c_Z)
                pairs = list(dict.fromkeys((gb._scen(c), c["retal"]) for c in grp))
                cfg = dict(
                    cfg0,
                    model=dict(cfg0["model"], **cfg_model),
                    phase2={"headline": pairs[0][0], "allied": allied, "retaliation": retal, "report": {"grid": [list(p) for p in pairs]}},
                )
                ser, _ = bseries.series(P, cfg, grid, pairs)
                cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
                store["cut"] = cut
                for c in grp:
                    s = ser[(gb._scen(c), c["retal"])]
                    k = c["combo"]
                    for side, key in SIDES.items():
                        for q in QS:
                            store[f"{k}|{side}|q{q}"] = s[key][:, q]
                    store[f"{k}|rest_loss"] = s["rest_loss"]
                    store[f"{k}|rest_loss_cut"] = s["rest_loss_cut"]
                del ser
            # realloc_cost per draw and year (USD million), direct and paired, at the drawn fab-gate value (the grid's basis)
            for c in cs:
                k = c["combo"]
                none = next(x["combo"] for x in cs if x["regime"] == c["regime"] and x["realloc"] == "realloc_none")
                for reading, share in (
                    ("direct", store[f"{k}|rest_loss"] - store[f"{k}|rest_loss_cut"]),
                    ("paired", store[f"{k}|rest_loss"] - store[f"{none}|rest_loss_cut"]),
                ):
                    for scale, val in (("grid_basis", store["value"]),):
                        yrs, usd, cov = rest.annual_usd(share, val, store["cut"], gb.START_YEAR)
                        for j, y in enumerate(yrs):
                            if int(y) in YEARS and cov[j]:
                                store[f"{k}|realloc|{reading}|{scale}|{int(y)}"] = usd[:, j] * 1e3
            np.savez(f, **store)
            print(f"[b4w] {setting} seed {seed} done", flush=True)


FLIP_MONTHS, FLIP_USD = 0.01, 1.0  # a sign flip counts when both medians are at least this far from zero (months; USD million)


def _flip(a, b, tol):
    return bool(np.sign(a) != np.sign(b) and min(abs(a), abs(b)) >= tol)


def _q(x):
    return np.quantile(x, 0.05), np.quantile(x, 0.5), np.quantile(x, 0.95)


def summarise(scratch: Path, seeds):
    """Summarise the per-draw arrays into FLEET_WEAR_HEADLINE.csv and FLEET_WEAR_REALLOC.csv."""
    from grid import build as gb

    cfg0, _table, _grid, lib = gb.setup()
    cs = combos(lib, cfg0)
    D = {st: [np.load(scratch / f"{st}_s{s}.npz") for s in seeds] for st in SETTINGS}
    cat = lambda st, key: np.concatenate([d[key] for d in D[st]])  # noqa: E731
    n = len(cat("shared", "value"))
    rows = []
    for c in cs:
        k = c["combo"]
        for side in SIDES:
            for q in QS:
                a, b = cat("shared", f"{k}|{side}|q{q}"), cat("by_group", f"{k}|{side}|q{q}")
                d = b - a
                (a05, a50, a95), (b05, b50, b95), (d05, d50, d95) = _q(a), _q(b), _q(d)
                rows.append(
                    dict(
                        combo=k,
                        regime=c["regime"],
                        realloc=c["realloc"],
                        side=side,
                        line="delay_installed",
                        horizon=f"q{q}",
                        shared_p05=a05,
                        shared_p50=a50,
                        shared_p95=a95,
                        by_group_p05=b05,
                        by_group_p50=b50,
                        by_group_p95=b95,
                        diff_p50_of_medians=b50 - a50,
                        paired_diff_median=d50,
                        paired_diff_p05=d05,
                        paired_diff_p95=d95,
                        moves_over_0p3_paired=bool(abs(d50) > THRESH),
                        moves_over_0p3_medians=bool(abs(b50 - a50) > THRESH),
                        median_sign_flip=_flip(a50, b50, FLIP_MONTHS),
                        share_draws_sign_flip=float(np.mean(np.sign(a) * np.sign(b) < 0)),
                        n_draws=n,
                    )
                )
    H = pd.DataFrame(rows)
    rows = []
    for c in cs:
        k = c["combo"]
        for reading in ("direct", "paired"):
            for scale in ("grid_basis",):
                for y in YEARS:
                    key = f"{k}|realloc|{reading}|{scale}|{y}"
                    if key not in D["shared"][0].files:
                        continue
                    a, b = cat("shared", key), cat("by_group", key)
                    d = b - a
                    (a05, a50, a95), (b05, b50, b95), (d05, d50, d95) = _q(a), _q(b), _q(d)
                    rows.append(
                        dict(
                            combo=k,
                            regime=c["regime"],
                            realloc=c["realloc"],
                            line="realloc_cost",
                            reading=reading,
                            scale=scale,
                            year=y,
                            unit="USD million",
                            shared_p05=a05,
                            shared_p50=a50,
                            shared_p95=a95,
                            shared_share_negative=float(np.mean(a < 0)),
                            by_group_p05=b05,
                            by_group_p50=b50,
                            by_group_p95=b95,
                            by_group_share_negative=float(np.mean(b < 0)),
                            paired_diff_median=d50,
                            paired_diff_p05=d05,
                            paired_diff_p95=d95,
                            median_sign_flip=_flip(a50, b50, FLIP_USD),
                            n_draws=n,
                        )
                    )
    R = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    H.to_csv(OUT / "FLEET_WEAR_HEADLINE.csv", index=False, float_format="%.6g")
    R.to_csv(OUT / "FLEET_WEAR_REALLOC.csv", index=False, float_format="%.6g")
    print(
        H[
            [
                "combo",
                "side",
                "horizon",
                "shared_p50",
                "by_group_p50",
                "paired_diff_median",
                "paired_diff_p05",
                "paired_diff_p95",
                "moves_over_0p3_paired",
                "moves_over_0p3_medians",
                "median_sign_flip",
            ]
        ]
        .round(3)
        .to_string()
    )
    print(R[["combo", "reading", "year", "shared_p50", "by_group_p50", "paired_diff_median", "median_sign_flip"]].round(1).to_string())


def main():
    """Command-line entry point: run or summarise."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "summarise"])
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args()
    if a.cmd == "run":
        run(Path(a.scratch), a.seeds, a.n)
    else:
        summarise(Path(a.scratch), a.seeds)


if __name__ == "__main__":
    main()
