"""A10 paired servicing-fade loss (D-RS-A10PAIR-01): the non-AI fleet's output the package's servicing cut takes, measured against a
no-service-fade twin of the same package on the same draws, by calendar year, in place of the capped upper reading (D-RS-GRID-27).

Package (FY27 NDAA final text), static China (no reallocation), China only. Each seed's draws are the grid's (grid.build.batch_P,
seeds 1-5 x n). Per draw and quarter: share = rest_loss_cut (service fade on, the model's default) - rest_loss_cut (model.service_mode
none, everything else unchanged); valued at the drawn econ.cn.rest_value_usd_bn_yr and summed by calendar year (econ.china_econ.rest
.annual_usd), exactly as the grid prices realloc_cost and fade_loss. The capped reading is recomputed from the fade-on run and checked
against the reference GRID.csv cells (parity: same draws, same model output).

Usage (repo root):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/restructure/a10pair/src/a10_paired.py --grid-csv REF_GRID.csv --out DIR [--n 2000]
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

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "artfig2" / "src"))
import a23_a27_states as st  # noqa: E402

PKG = "ndaa_fy27_final"
SEEDS = (1, 2, 3, 4, 5)
YEARS = (2027, 2028, 2029, 2030)


def q(x):
    x = np.asarray(x, float)
    return {k: float(np.quantile(x, v)) for k, v in (("p05", 0.05), ("p25", 0.25), ("p50", 0.5), ("p75", 0.75), ("p95", 0.95))}


def run_state(gb, lib, cfg0, grid, P, service_mode):
    """bseries.series of the package (static China, R0) with the given service_mode; returns its series dict and cfg."""
    from model import bseries

    mi = gb._mi(lib, PKG)
    model = dict(cfg0["model"], **mi.cfg_model)
    if service_mode is not None:
        model["service_mode"] = service_mode
    cfg = dict(cfg0, model=model)
    cfg = dict(cfg, phase2={"headline": PKG, "allied": {PKG: dict(mi.c_A)}, "retaliation": {"R0": {}}, "report": {"grid": [[PKG, "R0"]]}})
    ser, _ = bseries.series(P, cfg, grid, [(PKG, "R0")])
    return ser[(PKG, "R0")], cfg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--grid-csv", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    from econ.china_econ import params as cep
    from econ.china_econ import rest
    from model import bseries
    from model.core import sampling_args

    gb, cfg0, table, grid, lib = st.setup()
    seeds = tuple(int(s) for s in a.seeds.split(","))
    print("default service_mode:", cfg0["model"].get("service_mode"), flush=True)
    frames, cal = [], {"paired": [], "capped": [], "on": [], "off": []}
    for seed in seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        E = cep.draws(a.n, seed, sampling_args(cfg0)[0])
        val = np.asarray(E["econ.cn.rest_value_usd_bn_yr"], float)
        z_on, cfg_on = run_state(gb, lib, cfg0, grid, P, None)
        z_off, _ = run_state(gb, lib, cfg0, grid, P, "none")
        cut = bseries.cut_steps(bseries.derived(P, cfg_on), grid) // grid.spq
        on = np.asarray(z_on["rest_loss_cut"], float)
        off = np.asarray(z_off["rest_loss_cut"], float)
        assert np.allclose(np.asarray(z_on["rest_loss"], float), on), "static China: rest_loss should equal rest_loss_cut"
        capped = np.minimum(np.asarray(z_on["fade_loss_rest"], float), np.maximum(on, 0.0))
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n), "cut_q": cut, "rest_value_usd_bn_yr": val}
        for tag, share in (("paired", on - off), ("capped", capped), ("on", on), ("off", off)):
            yrs, usd, cov = rest.annual_usd(share, val, cut, gb.START_YEAR)
            df = pd.DataFrame(usd * 1e3, columns=yrs)
            cal[tag].append(df)
            for y in YEARS:
                cols[f"{tag}_usd_m_{y}"] = df[y].to_numpy()
        frames.append(pd.DataFrame(cols))
        print(f"seed {seed} done ({round(time.time() - t0)} s)", flush=True)
    D = pd.concat(frames, ignore_index=True)
    checks = {}
    if len(seeds) == 5 and a.n == 2000:  # parity with the reference grid's capped cells (same draws, same model output)
        G = pd.read_csv(Path(a.grid_csv).expanduser(), low_memory=False)
        for y in (2028, 2030):
            r = G[(G.combo == f"{PKG}+retal_tc") & (G.side == "china") & (G.axis == "usd") & (G.line == "fade_loss") & (G.horizon.astype(str) == str(y)) & (G.sector.fillna("") == "rest_fleet")].iloc[0]
            mine = q(D[f"capped_usd_m_{y}"])
            gap = max(abs(mine[k] - float(r[k])) / max(abs(float(r[k])), 1e-9) if float(r[k]) != 0 else abs(mine[k]) for k in ("p05", "p50", "p95"))
            checks[f"capped {y} vs reference GRID"] = gap
            print(f"parity {y}: mine {mine['p05']:.1f}/{mine['p50']:.1f}/{mine['p95']:.1f} vs grid {r.p05}/{r.p50}/{r.p95} gap {gap:g}", flush=True)
    K = []
    for y in YEARS:
        for tag in ("paired", "capped"):
            x = D[f"{tag}_usd_m_{y}"]
            K.append(dict(key=f"fade_loss_rest_fleet_usd_{y}_{tag}", unit="USD million in the calendar year (Chinese-owned fleet basis)", **q(x),
                          share_below_zero=float((x < 0).mean()), share_paired_above_capped=float((D[f"paired_usd_m_{y}"] > D[f"capped_usd_m_{y}"] + 1e-6).mean()) if tag == "paired" else None, n=len(x)))
    K = pd.DataFrame(K)
    run_id = f"a10pair seeds {a.seeds} n {len(D)} (scripts {head}, R0, China only, static China)"
    K["run_id"] = run_id
    D.to_csv(out / "A10PAIR_draws.csv", index=False)
    K.to_csv(out / "A10PAIR_keys.csv", index=False)
    meta = {"decision": "D-RS-A10PAIR-01", "git_head": head, "run_id": run_id, "n": len(D), "seeds": list(seeds), "checks": checks,
            "default_service_mode": cfg0["model"].get("service_mode"), "seconds": round(time.time() - t0)}
    (out / "A10PAIR_meta.json").write_text(json.dumps(meta, indent=1))
    print(K.to_string(), flush=True)
    print(f"done {meta['seconds']}", flush=True)


if __name__ == "__main__":
    main()
