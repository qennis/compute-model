"""Lane PILZ bandwidth (D-PILZ-BANDWIDTH-01..04): old (model.nonhbm_count tier) vs new (full) on the NDAA package (ndaa_fy27_final,
static China, the article's reference path: grid.build setup, bseries._china, lag on installed compute as validation/restructure/
artfig2/src/a2_a4_a7.py), paired per draw; China and West memory bandwidth (pipeline.levels.bandwidth); the H1 comparison runs.

Usage (repo root): PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/pilz/bandwidth/src/run_bandwidth.py --out DIR [--n 2000]
[--seeds 1,2,3,4,5]. Writes DIR/draws_s<seed>.parquet (one row per draw) and DIR/meta.json."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PKG = "ndaa_fy27_final"
YEARS = {"2026": 0, "2027": 4, "2028": 8, "2029": 12, "2030": 16}  # China level index j on qs (start of quarter j = end of j - 1)
WEST_T = {"2027": 3, "2028": 7, "2029": 11, "2030": 15}  # the West core's end-of-quarter index (2027Q4 ...)
NOCAP = 1e6  # M chips a year: no demand limit


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag_basis
    from pipeline.levels import bandwidth as bw
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip())
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = np.asarray(grid.quarter_steps)
    rows = lv.load_rows()
    dist = cfg0.get("stochastic", {}).get("distribution", "pert")
    mi = gb._mi(lib, PKG)
    checks = {}
    for seed in [int(s) for s in a.seeds.split(",")]:
        n = a.n
        ids = np.stack([np.full(n, seed), np.arange(n)], axis=1)
        P = gb.batch_P(table, cfg0, seed, n)
        split = lv.stock0_split(rows, ids, dist, N=n)
        cols = {"seed": np.full(n, seed), "draw": np.arange(n)}

        def lag(zs, z0, cfg):
            return 3 * bseries.lag(zs[:, qs], z0[:, qs], lag_basis(cfg))[0]

        for flag in ("tier", "full"):
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, nonhbm_count=flag))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            dC = lag(np.asarray(run["C"]), np.asarray(base["C"]), cfg)  # the headline: installed compute (C)
            Hb, Bb, gb_ = bw.china_stock(Pd, cfg, grid, base, base, rows, True, split, ids, dist)
            Hs, Bs, gs_ = bw.china_stock(Pd, cfg, grid, run, base, rows, False, split, ids, dist)
            # the rebuild vs N_Z: ~1e-15 in the no-new-controls run; the package run drifts (<= a few e-6) where the response cap
            # removes the youngest licensed/smuggled chips, inherited from pipeline/levels/china.py (D-PILZ-BANDWIDTH-03a)
            checks[f"s{seed} {flag} stock gap baseline"] = gb_
            checks[f"s{seed} {flag} stock gap package"] = gs_
            dH = lag(Hs["total"], Hb["total"], cfg)
            dB = lag(Bs["total"], Bb["total"], cfg)
            for y, s in (("2028", 8), ("2030", 16)):
                cols[f"delay_C_{flag}_{y}"] = dC[:, s]
                cols[f"delay_NZ_{flag}_{y}"] = dH[:, s]
                cols[f"delay_TBs_{flag}_{y}"] = dB[:, s]
            for y, j in YEARS.items():
                s = qs[j]
                for lev, H, B in (("base", Hb, Bb), ("ndaa", Hs, Bs)):
                    cols[f"cn_h100e_{lev}_{flag}_{y}"] = H["total"][:, s]
                    cols[f"cn_tbs_{lev}_{flag}_{y}"] = B["total"][:, s]
                for k in (*bw.STREAMS, "rented_abroad"):
                    cols[f"cn_tbs_base_{flag}_{y}_{k}"] = Bb[k][:, s]
                    cols[f"cn_h100e_base_{flag}_{y}_{k}"] = Hb[k][:, s]
            # made in China (domestic output, every chip, M H100e) during 2027 and 2030, and the non-HBM share of it (physical)
            mh = np.broadcast_to(np.asarray(Pd["conv.output_mh100e_q"], dtype=float), (n,))
            r0 = np.asarray(base["rate0"], dtype=float)
            cols[f"rate0_{flag}"] = r0  # t=0 output in the model unit (FIX-102); full re-reads it (D-PILZ-BANDWIDTH-04a)
            made = np.asarray(base["made"]) / r0[:, None] * mh[:, None] * grid.dt_q
            _, _, ph = bw.china_entries(Pd, cfg, grid, base, base, rows, ids, dist)
            for y, j in (("2027", 0), ("2030", 12)):
                sl = slice(qs[j], qs[j + 4])
                cols[f"cn_made_{flag}_{y}"] = made[:, sl].sum(axis=1)
                tot = (ph["dom_hbm"] + ph["dom_nonhbm"])[:, sl].sum(axis=1)
                cols[f"cn_nonhbm_share_{flag}_{y}"] = np.divide(ph["dom_nonhbm"][:, sl].sum(axis=1), tot, out=np.zeros(n), where=tot > 0)
                fit = np.asarray(base["mem_fitted"])[:, sl].sum(axis=1)
                crs = np.asarray(base["chip_rate"])[:, sl].sum(axis=1)
                cols[f"cn_hbmshort_share_{flag}_{y}"] = fit / np.maximum(crs, 1e-300)
            if flag == "full":  # the demand limit's bite: the same treatment with no limit (baseline)
                Pn = dict(Pd, **{"nonhbm.demand_cap_mcards_yr": np.full(n, NOCAP)})
                bn = bseries._china(Pn, cfg, grid, None, None)
                Hn, _, _ = bw.china_stock(Pn, cfg, grid, bn, bn, rows, True, split, ids, dist)
                madn = np.asarray(bn["made"]) / np.asarray(bn["rate0"])[:, None] * mh[:, None] * grid.dt_q
                for y, j in YEARS.items():
                    cols[f"cn_h100e_base_nocap_{y}"] = Hn["total"][:, qs[j]]
                for y, j in (("2027", 0), ("2030", 12)):
                    cols[f"cn_made_nocap_{y}"] = madn[:, qs[j] : qs[j + 4]].sum(axis=1)
            if flag == "tier":  # the old rule with the HBM cap off (D-RS-HBM-01's export switch): every logic chip counted whole
                co = dict(cfg, model=dict(cfg["model"], hbm_cap="off"))
                Po = bseries.derived(P, co)
                bo = bseries._china(Po, co, grid, None, None)
                Ho, _, _ = bw.china_stock(Po, co, grid, bo, bo, rows, True, split, ids, dist)
                mado = np.asarray(bo["made"]) / np.asarray(bo["rate0"])[:, None] * mh[:, None] * grid.dt_q
                for y, j in YEARS.items():
                    cols[f"cn_h100e_base_hbmcapoff_{y}"] = Ho["total"][:, qs[j]]
                for y, j in (("2027", 0), ("2030", 12)):
                    cols[f"cn_made_hbmcapoff_{y}"] = mado[:, qs[j] : qs[j + 4]].sum(axis=1)
            del base, run
        W = bw.west_stock(Pd, cfg, grid, rows, ids, dist)
        for region, d in W.items():
            checks[f"s{seed} west {region} check"] = d["check"]
            cols[f"{region}_h100e_2026"], cols[f"{region}_tbs_2026"] = d["h100e_end2026"], d["tbs_end2026"]
            for y, t in WEST_T.items():
                cols[f"{region}_h100e_{y}"], cols[f"{region}_tbs_{y}"] = d["h100e"][:, t], d["tbs"][:, t]
        pd.DataFrame(cols).to_parquet(out / f"draws_s{seed}.parquet")
        print(f"seed {seed} done ({time.time() - t0:.0f} s)", flush=True)
    meta = dict(git_head=head, dirty_tracked=dirty, n=a.n, seeds=a.seeds, package=PKG, checks=checks, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
