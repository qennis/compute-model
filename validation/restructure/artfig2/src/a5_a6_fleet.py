"""A5 (servicing fade) and A6 (spares) on the FY27 NDAA package (ndaa_fy27_final) (D-RS-ARTFIG2-01 item 2). No model change.

The Dec 8 exports (grid-20261208-f247787f-qx*) carry no tool-fleet series, so this reads the model's own arrays on grid.build's draws
(setup / batch_P, seeds 1-5, n draws each, stacked: the grid's 10,000 at n 2,000): bchina.simulate(full=True) for the no-new-controls baseline and for the package, default config plus
the package's cfg_model, in four named states (model overrides): headline (the config: fade_form reach, cal_reach_F all, O none, parts
drawn), fade_all (cal_reach_F all, O all: every calibration fab-run), fade_none (F none, O none: about the continuous fade) and
parts_dry (parts_supply dry: no leakage on the scanner parts).

A5: each group's AI-subfleet service multiplier svc['ai'] (bchina._groups: 1 - the servicing loss of the unserviced Western tools, with
the litho parts clock's repair_down under fade_form reach); read by wrapping bchina._groups and returning its result unchanged (the
script checks the wrapped run's chip output equals the unwrapped one). The scanner's Chinese recalibration cover by quarter since the
draw's cut: clip(min(service.scanner.cover + cover_growth_q x k, max(cover_max, cover)), 0, 1) (bchina._groups' coverage(); config
service_local false, fleet_takeover false, no reallocation response).
A6: the share of the Western tools installed that are up (runnable) in the package run, U[g]['W'] / N[g]['W'] (the parts layer:
a tool runs only with every part slot filled; china.py's cannibalisation rule), by group.

Model step s is the quarter grid.labels[s] (step 0 = 2027Q1). Per-draw statistics only.
Usage (repo root): PYTHONPATH=$PWD python validation/restructure/artfig2/src/a5_a6_fleet.py --n 2000 --out <dir>
Writes <dir>/A5_A6_series.csv (state, series, group, quarter, p05..p95, n), A5_A6_keys.csv (per-draw keys), A5_A6_meta.json.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

POLICY = "ndaa_fy27_final"
SEEDS = (1, 2, 3, 4, 5)  # grid.build's seeds (D-RS-ARTFIG2-01b)
COVER = ("service.scanner.cover", "service.scanner.cover_growth_q", "service.scanner.cover_max")
STATES = {
    "headline": {},
    "fade_all": {"fade_form": "reach", "cal_reach_F": "all", "cal_reach_O": "all"},
    "fade_none": {"fade_form": "reach", "cal_reach_F": "none", "cal_reach_O": "none"},
    "parts_dry": {"fade_form": "reach", "parts_supply": "dry"},
}
GROUPS = ("litho", "etch")
Q = (0.05, 0.25, 0.5, 0.75, 0.95)


def qs(x):
    """NaN-aware quantiles at Q of a per-draw array."""
    return [float(np.nanquantile(x, q)) for q in Q]


def main():
    """Run the four states and write the A5 / A6 series, keys and meta files."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    from grid import build as gb
    from model import bchina, bseries
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    mi = gb._mi(lib, POLICY)
    labels = list(grid.labels)
    orig = bchina._groups
    seen: list = []

    def wrapped(p, cfg, grid_, X, c_A, N, memo=None):
        r = orig(p, cfg, grid_, X, c_A, N, memo)
        if c_A:
            seen.append(
                {
                    g: {"svc_ai": np.array(np.broadcast_to(r[g]["svc"]["ai"], (N, grid_.n))), "fade": np.array(np.broadcast_to(r[g]["fade"], (N, grid_.n)))}
                    for g in GROUPS
                }
            )
        return r

    rows, keys, meta = [], [], {}
    for st, over in STATES.items():
        cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **over))
        parts = []
        for seed in SEEDS:  # grid.build's draws: batch_P(seed, n) for each seed, rows stacked in seed order
            P = gb.batch_P(table, cfg, seed, a.n)
            Pd = bseries.derived(P, cfg)
            seen.clear()
            bchina._groups = wrapped
            try:
                b = bchina.simulate(Pd, cfg, grid, full=True)
                z = bchina.simulate(Pd, cfg, grid, dict(mi.c_A), base=b, full=True)
            finally:
                bchina._groups = orig
            if st == "headline":  # parity: the wrapper changes nothing
                z0 = bchina.simulate(Pd, cfg, grid, dict(mi.c_A), base=b)
                meta[f"parity_chip_rate_max_abs_diff_seed{seed}"] = float(np.max(np.abs(z0["chip_rate"] - z["chip_rate"])))
            parts.append(
                {
                    "cut": bseries.cut_steps(Pd, grid) // grid.spq,
                    "cap": seen[-1],
                    "up": {g: z["U"][g]["W"] / np.maximum(z["N"][g]["W"], 1e-12) for g in GROUPS},
                    "upb": {g: b["U"][g]["W"] / np.maximum(b["N"][g]["W"], 1e-12) for g in GROUPS},
                    "pd": {c_: np.broadcast_to(np.asarray(Pd[c_], float), (a.n,)).copy() for c_ in COVER},
                }
            )
            cut = np.concatenate([x["cut"] for x in parts])
        cap = {g: {k_: np.concatenate([x["cap"][g][k_] for x in parts]) for k_ in ("svc_ai", "fade")} for g in GROUPS}
        UP = {g: np.concatenate([x["up"][g] for x in parts]) for g in GROUPS}
        UPB = {g: np.concatenate([x["upb"][g] for x in parts]) for g in GROUPS}
        Pd = {c_: np.concatenate([x["pd"][c_] for x in parts]) for c_ in COVER}
        n = len(cut)
        T = grid.n
        k = np.arange(T)[None, :] - cut[:, None]  # quarters since the draw's cut
        pre = k < 0
        for g in GROUPS:
            svc = cap[g]["svc_ai"]
            up, upb = UP[g], UPB[g]
            for name, arr in (
                ("service_multiplier_ai", svc),
                ("fade_ai", cap[g]["fade"]),
                ("western_tools_up_share", up),
                ("western_tools_up_share_baseline", upb),
            ):
                for s_ in range(min(T, labels.index("2030Q4") + 1)):
                    rows.append(
                        {
                            "state": st,
                            "series": name,
                            "group": g,
                            "quarter": labels[s_],
                            "step": s_,
                            **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(arr[:, s_]))),
                            "share_draws_cut_started": float((~pre[:, s_]).mean()),
                            "n": n,
                        }
                    )
            # per-draw keys: output lost at 4 / 8 quarters after the draw's cut and at end-2030 (2030Q4); spares
            j30 = labels.index("2030Q4")
            for kk, lab in ((4, "1yr_after_cut"), (8, "2yr_after_cut")):
                ix = np.minimum(cut + kk, T - 1)
                lost = 1 - svc[np.arange(n), ix]
                keys.append(
                    {
                        "state": st,
                        "group": g,
                        "key": f"service_loss_{lab}",
                        "unit": "share of the unserviced Western AI-subfleet output",
                        **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(lost))),
                        "n": n,
                    }
                )
            keys.append(
                {
                    "state": st,
                    "group": g,
                    "key": "service_loss_end2030",
                    "unit": "share of the unserviced Western AI-subfleet output",
                    **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(1 - svc[:, j30]))),
                    "n": n,
                }
            )
            keys.append(
                {
                    "state": st,
                    "group": g,
                    "key": "tools_up_share_end2030",
                    "unit": "share of Western tools installed",
                    **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(up[:, j30]))),
                    "n": n,
                }
            )
            # the quarter spares first bind: the first step the Western up-share falls below 0.99 (per draw; none = after 2030Q4)
            below = up[:, : j30 + 1] < 0.99
            first = np.where(below.any(axis=1), np.argmax(below, axis=1), np.inf)  # inf: not by 2030Q4 (kept in the quantiles)
            fq = [float(np.quantile(first, q, method="inverted_cdf")) for q in Q]
            keys.append(
                {
                    "state": st,
                    "group": g,
                    "key": "spares_bind_step",
                    "unit": "model step (0 = 2027Q1); inf: not by 2030Q4",
                    **dict(zip(("p05", "p25", "p50", "p75", "p95"), fq)),
                    "share_draws_bind_by_2030Q4": float(below.any(axis=1).mean()),
                    "n": n,
                }
            )
            mn = np.nanmin(np.where(k[:, : j30 + 1] >= 0, up[:, : j30 + 1], np.nan), axis=1)
            keys.append(
                {
                    "state": st,
                    "group": g,
                    "key": "tools_up_share_trough_to_2030",
                    "unit": "share of Western tools installed",
                    **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(mn))),
                    "n": n,
                }
            )
        if st == "headline":
            cv = np.clip(
                np.minimum(
                    Pd["service.scanner.cover"][:, None] + Pd["service.scanner.cover_growth_q"][:, None] * np.maximum(k, 0),
                    np.maximum(Pd["service.scanner.cover_max"], Pd["service.scanner.cover"])[:, None],
                ),
                0,
                1,
            )
            cv = np.where(pre, np.nan, cv)
            for kk in range(0, 17):
                x = np.asarray(Pd["service.scanner.cover"]) + np.asarray(Pd["service.scanner.cover_growth_q"]) * kk
                x = np.clip(np.minimum(x, np.maximum(Pd["service.scanner.cover_max"], Pd["service.scanner.cover"])), 0, 1)
                rows.append(
                    {
                        "state": st,
                        "series": "scanner_cn_recal_cover_by_k",
                        "group": "litho",
                        "quarter": f"k{kk}",
                        "step": kk,
                        **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(x))),
                        "n": n,
                    }
                )
            for s_ in range(labels.index("2030Q4") + 1):
                rows.append(
                    {
                        "state": st,
                        "series": "scanner_cn_recal_cover",
                        "group": "litho",
                        "quarter": labels[s_],
                        "step": s_,
                        **dict(zip(("p05", "p25", "p50", "p75", "p95"), qs(cv[:, s_]) if (~pre[:, s_]).any() else [np.nan] * 5)),
                        "share_draws_cut_started": float((~pre[:, s_]).mean()),
                        "n": n,
                    }
                )
            meta["cut_quarter_counts"] = {labels[int(c)]: int((cut == c).sum()) for c in np.unique(cut)}
        print(f"{st} {time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(rows).to_csv(out / "A5_A6_series.csv", index=False, float_format="%.6g")
    pd.DataFrame(keys).to_csv(out / "A5_A6_keys.csv", index=False, float_format="%.6g")
    meta.update(
        policy=POLICY,
        seeds=list(SEEDS),
        n_per_seed=a.n,
        n=a.n * len(SEEDS),
        states=STATES,
        decision="D-RS-ARTFIG2-01",
        git_head=subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True).stdout.strip(),
        seconds=round(time.time() - t0),
    )
    (out / "A5_A6_meta.json").write_text(json.dumps(meta, indent=1))
    print("done", meta, flush=True)


if __name__ == "__main__":
    main()
