"""Fill (D-RS-ARTFIG2-07): rental_per_tenth_2028 (reach sweep) and realloc_cost_{pp,usd}_y2 / cut_share_nonAI_y2 at each run's
cut + 8 quarters. China only, R0, seeds 1-5, one process; the loaded library and inputs are never changed.

Usage (repo root at the model build):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/restructure/artfig2/src/fill_a2.py --part {rental,realloc} --build <B> \
      --qexport ~/match_data/qexport/grid-<run> --grid-csv <realloc GRID.csv> --out DIR [--n 2000]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a23_a27_states as st  # noqa: E402
from addendum6 import LEAK_ROW, PKG, check_qexport, delays  # noqa: E402

SEEDS = (1, 2, 3, 4, 5)
H = 8  # quarters after each run's own cut
STATES = ("none", "floor", "mix", "full")


def q(x):
    """p05, p25, p50, p75 and p95 of x."""
    x = np.asarray(x, float)
    return {k: float(np.quantile(x, v)) for k, v in (("p05", 0.05), ("p25", 0.25), ("p50", 0.5), ("p75", 0.75), ("p95", 0.95))}


def run_rental(gb, cfg0, table, grid, lib, a, checks):
    """rental_per_tenth_2028: the reach sweep on the package's rented-compute row."""
    from model import bseries

    mi = gb._mi(lib, PKG)
    assert mi.c_A.get("reach:CHIPS_rented") == LEAK_ROW
    cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
    frames = []
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        r0 = np.asarray(P[LEAK_ROW], float)
        out = {}
        for tag, dv in (("lo", -0.1), ("mid", 0.0), ("hi", 0.1)):
            r = np.clip(r0 + dv, 0.0, 1.0)
            Pd = bseries.derived(dict(P, **{LEAK_ROW: r}), cfg)
            assert np.allclose(np.asarray(Pd[LEAK_ROW], float), r)
            base = bseries._china(Pd, cfg, grid, None, None)
            out[tag] = (r, delays(bseries._china(Pd, cfg, grid, dict(mi.c_A), base), base, cfg, grid))
        check_qexport(a.qexport, f"{PKG}+retal_tc", seed, a.n, out["mid"][1], checks)
        dr = out["hi"][0] - out["lo"][0]
        slope = (out["hi"][1]["2028"] - out["lo"][1]["2028"]) / dr * 0.1
        frames.append(pd.DataFrame({"seed": seed, "draw": np.arange(a.n), "reach": r0, "delay_2028": out["mid"][1]["2028"], "slope_2028_per_tenth": slope}))
        print(f"seed {seed} slope median {np.median(slope):.3f}", flush=True)
    D = pd.concat(frames, ignore_index=True)
    K = [
        dict(
            key="rental_per_tenth_2028",
            unit="months of end-2028 China delay per +0.1 of rented-compute reach (per run)",
            stat="median+5-95",
            **q(D.slope_2028_per_tenth),
            n=len(D),
        )
    ]
    return D, K


def run_realloc(gb, cfg0, table, grid, lib, a, checks):
    """realloc_cost_{pp,usd}_y2 and cut_share_nonAI_y2 at each run's cut + H quarters, checked against the realloc grid."""
    from econ.china_econ import params as cep
    from econ.china_econ import rest
    from model import bseries
    from model.core import sampling_args

    G = pd.read_csv(Path(a.grid_csv).expanduser(), low_memory=False)
    frames, cal = [], {s: [] for s in STATES}
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        E = cep.draws(a.n, seed, sampling_args(cfg0)[0])
        val = np.asarray(E["econ.cn.rest_value_usd_bn_yr"], float)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n), "rest_value_usd_bn_yr": val}
        for s in STATES:
            c_A, cfg = st.state_inputs(gb, lib, cfg0, PKG, f"realloc_{s}", None, None)
            ref = f"{PKG}+realloc_{s}"
            cfg_s = dict(cfg, phase2={"headline": ref, "allied": {ref: c_A}, "retaliation": {"R0": {}}, "report": {"grid": [[ref, "R0"]]}})
            ser, _ = bseries.series(P, cfg_s, grid, [(ref, "R0")])
            z = ser[(ref, "R0")]
            share = np.asarray(z["rest_loss"], float) - np.asarray(z["rest_loss_cut"], float)
            cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
            yrs, usd, cov = rest.annual_usd(share, val, cut, gb.START_YEAR)
            cal[s].append(pd.DataFrame(usd * 1e3, columns=yrs))
            cols[f"realloc_pp_y2_{s}"] = 100 * share[:, H]
            cols[f"realloc_usd_bn_y2_{s}"] = share[:, H] * val
            cols[f"cut_share_nonAI_y2_{s}"] = np.asarray(z["rest_loss_cut"], float)[:, H]
            print(f"seed {seed} {s}", flush=True)
        frames.append(pd.DataFrame(cols))
    D = pd.concat(frames, ignore_index=True)
    for s in STATES:  # the registered check: calendar realloc_cost against the realloc grid's cells
        C = pd.concat(cal[s], ignore_index=True)
        for y in (2028, 2030):
            r = G[
                (G.combo == f"{PKG}+retal_tc+realloc_{s}")
                & (G.side == "china")
                & (G.axis == "usd")
                & (G.line == "realloc_cost")
                & (G.horizon.astype(str) == str(y))
            ].iloc[0]
            mine = {"p05": float(np.quantile(C[y], 0.05)), "p95": float(np.quantile(C[y], 0.95))}
            gap = max(abs(mine[k] - float(r[k])) / max(abs(float(r[k])), 1e-9) if float(r[k]) != 0 else abs(mine[k]) for k in mine)
            checks[f"realloc_{s} {y}"] = gap
            if not gap <= 1e-6:
                raise SystemExit(f"check: realloc_{s} {y} {mine} vs grid {r.p05} / {r.p95} (gap {gap:g})")
    K = []
    for s in ("floor", "mix", "full"):
        K.append(
            dict(
                key=f"realloc_cost_pp_y2_{s}",
                unit="percentage points of China's non-AI fab output, cut + 8 quarters",
                stat="5-95 range only",
                **{k: v for k, v in q(D[f"realloc_pp_y2_{s}"]).items() if k in ("p05", "p95")},
                n=len(D),
            )
        )
        K.append(
            dict(
                key=f"realloc_cost_usd_y2_{s}",
                unit="USD bn a year (Chinese-owned fleet basis), cut + 8 quarters",
                stat="5-95 range only",
                **{k: v for k, v in q(D[f"realloc_usd_bn_y2_{s}"]).items() if k in ("p05", "p95")},
                n=len(D),
            )
        )
    K.append(
        dict(
            key="cut_share_nonAI_y2",
            unit="share of China's non-AI fab output the package's cut takes, cut + 8 quarters (static China)",
            stat="median+5-95",
            **q(D["cut_share_nonAI_y2_none"]),
            n=len(D),
        )
    )
    return D, K


def main(argv=None):
    """Command line: run one part and write its outputs."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--part", choices=("rental", "realloc"), required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--qexport", default="")
    ap.add_argument("--grid-csv", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    gb, cfg0, table, grid, lib = st.setup()
    checks = {}
    D, K = {"rental": run_rental, "realloc": run_realloc}[a.part](gb, cfg0, table, grid, lib, a, checks)
    run_id = f"artfig2-fill-{a.part} seeds 1-5 n {len(D)} (scripts {head}, model {a.build}, R0, China only)"
    K = pd.DataFrame(K)
    K["run_id"] = run_id
    D.to_csv(out / f"FILL_{a.part.upper()}_draws.csv", index=False)
    K.to_csv(out / f"FILL_{a.part.upper()}_keys.csv", index=False)
    meta = {
        "part": a.part,
        "build": a.build,
        "git_head": head,
        "run_id": run_id,
        "n": len(D),
        "decision": "D-RS-ARTFIG2-07",
        "checks": checks,
        "seconds": round(time.time() - t0),
    }
    (out / f"FILL_{a.part.upper()}_meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']}", flush=True)


if __name__ == "__main__":
    main()
