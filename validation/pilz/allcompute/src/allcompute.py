"""PILZ-1234 lane 3 (allcompute, D-PILZ-ALLCOMPUTE-01..): the article's headline numbers under each China stock definition, paired
per draw on the same draws.

Variants (model.stock_def, model overrides only; everything else is the checkout's config):
  fu   the frontier-usable stock at model.fu_threshold T2k (the config's default; the published basis)
  all  every chip (stock_def all; no cluster threshold)
  pen  stock_def fu_pen (D-PILZ-ALLCOMPUTE-02): the frontier-usable stock plus the small-cluster remainder at the per-draw
       discount conv.small_cluster_value (only when --variants names it)
The code path is the article's own: grid.build.setup / batch_P (draws: seeds 1-5 x 2,000), bseries._china for the no-new-controls
baseline and the entry's run, bseries.lag on the installed level for the delay (validation/restructure/artfig2/src/a2_a4_a7.py), and
pipeline.levels.china.china_levels for the installed stock in M H100e (grid.build.core_job; the export's china_installed_total).
The US side (installed, all chips in the US; C2 core, unchanged by the stock definition and by the package alone, D-RS-NORETAL-01) is read
from the run's per-draw export (~/match_data/qexport/grid-20261209-bb59b233, the same draws); years behind the US is
validation/restructure/artfig/src/grid_figs.years_behind_us (copied below, checked against phase2.lag's lagfix02 lookup as there).
Check: under fu the delay and the installed stock equal the export's arrays (to 1e-9) for the entries the export holds.

Usage (worktree root): PYTHONPATH=$PWD python validation/pilz/allcompute/src/allcompute.py --out DIR [--n 2000] [--seeds 1,2,3,4,5]
  [--variants fu,all,pen] [--entries ndaa_fy27_final,match_ndaa10323]
Writes DIR/draws_<entry>.csv.gz (per draw, every key and variant) and DIR/RESULTS.csv (p05/p50/p95 per key and variant, and the
paired per-draw move variant - fu).
"""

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

QX = Path(os.environ.get("MATCH_QEXPORT", str(Path.home() / "match_data/qexport/grid-20261209-bb59b233")))
RUN = QX.name
STEP = {"2026": 0, "2027": 4, "2028": 8, "2029": 12, "2030": 16}  # China level step s = end of label s - 1 (step 0 = end-2026)
VARIANT_MODEL = {"fu": {"stock_def": "fu", "fu_threshold": "T2k"}, "all": {"stock_def": "all"}, "pen": {"stock_def": "fu_pen", "fu_threshold": "T2k"}}
EXPORT_OF = {"ndaa_fy27_final": "ndaa_fy27_final+retal_tc", "match_ndaa10323": "match_ndaa10323+retal_tc"}
SHORT = {"ndaa_fy27_final": "ndaa", "match_ndaa10323": "match10323"}
TOL = 1e-9
US_SHARES = (0.9, 0.75, 0.5)  # assumed US share in large frontier-class clusters (the symmetric sensitivity; an assumption)


def years_behind_us(cn: np.ndarray, us: np.ndarray, rate: str = "first_year") -> np.ndarray:
    """validation/restructure/artfig/src/grid_figs.years_behind_us (D-ART-A15-YB-01), verbatim: years since the US alone held
    China's level, per quarter end (17 points, end-2026Q4..end-2030Q4)."""
    x, x0 = np.log(cn), np.log(us)
    assert np.all(np.diff(x0) >= 0), "years_behind_us: the US path is not non-decreasing"
    n = len(x0)
    g_first, g_avg = (x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / (n - 1)
    g = max(g_first, g_avg, 1e-3) if rate == "first_year" else max(g_avg, 1e-3)
    out = np.zeros(n)
    for t in range(n):
        assert x[t] < x0[t], "years_behind_us: China at or above the US"
        hit = np.flatnonzero(x0[:t] <= x[t])
        tp = hit[-1] + (x[t] - x0[hit[-1]]) / (x0[hit[-1] + 1] - x0[hit[-1]]) if hit.size else (x[t] - x0[0]) / g
        out[t] = t - tp
    return out / 4.0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--variants", default="fu,all")
    ap.add_argument("--entries", default="ndaa_fy27_final,match_ndaa10323")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag as plag
    from model.phase2 import lag_basis
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in a.seeds.split(",")]
    variants = a.variants.split(",")
    entries = a.entries.split(",")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "model", "pipeline", "params", "configs", "grid", "library", "validation/pilz/allcompute/src"],
                           capture_output=True, text=True).stdout.strip()
    head = head + ("+dirty" if dirty else "")
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    rows_lv = lv.load_rows()
    checks: dict = {}
    frames = {e: [] for e in entries}
    for seed in seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        us = None
        if (QX / "baseline" / f"s{seed}.npz").exists() and a.n == 2000:
            zb = np.load(QX / "baseline" / f"s{seed}.npz")
            assert np.array_equal(zb["draw_ids"], ids)
            us = np.column_stack([zb["us_installed_end2026_baseline"], zb["us_installed_baseline"]])  # 17 dates, end-2026..end-2030
        for e in entries:
            mi = gb._mi(lib, e)
            cols = {"seed": ids[:, 0], "draw": ids[:, 1]}
            for v in variants:
                cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **VARIANT_MODEL[v]))
                Pd = bseries.derived(P, cfg)
                base = bseries._china(Pd, cfg, grid, None, None)
                run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
                zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
                d = 3 * bseries.lag(zs, z0, lag_basis(cfg))[0]
                cut = bseries.cut_steps(Pd, grid) // grid.spq
                L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
                cn = {"nnc": L["baseline"]["installed"]["total"][:, :17], "pkg": L["shocked"]["installed"]["total"][:, :17]}
                for y in ("2028", "2030"):
                    cols[f"delay_{y}|{v}"] = d[:, STEP[y]]
                for h in (8, 16):
                    j = cut + h
                    cols[f"delay_q{h}|{v}"] = np.where(j < d.shape[1], d[np.arange(a.n), np.minimum(j, d.shape[1] - 1)], np.nan)
                for y in ("2026", "2027", "2028", "2030"):
                    cols[f"china_installed_nnc_{y}|{v}"] = cn["nnc"][:, STEP[y]]
                    cols[f"china_installed_pkg_{y}|{v}"] = cn["pkg"][:, STEP[y]]
                if us is not None:
                    for k, c in cn.items():
                        yrs = np.array([years_behind_us(c[i], us[i]) for i in range(a.n)])
                        if v == "fu" and seed == seeds[0]:
                            ref = np.array([plag(c[i], us[i], "level", "lagfix02")[0] / 4.0 for i in range(a.n)])
                            assert np.abs(yrs - ref).max() < 1e-9, "years_behind_us differs from the lagfix02 lookup"
                        for y in ("2026", "2027", "2030"):
                            cols[f"lead_years_{k}_{y}|{v}"] = yrs[:, STEP[y]]
                        cols[f"multiple_{k}_2030|{v}"] = us[:, 16] / c[:, 16]
                        cols[f"multiple_{k}_2027|{v}"] = us[:, 4] / c[:, 4]
                    cols[f"lead_years_added_pkg_2030|{v}"] = cols[f"lead_years_pkg_2030|{v}"] - cols[f"lead_years_nnc_2030|{v}"]
                    # D-PILZ-ALLCOMPUTE-03 item 3: the symmetric sensitivity (ASSUMPTION, no evidence row): the US counted on China's
                    # definition, its all-chips count x an assumed share sh in large frontier-class clusters (US_SHARES); under fu the
                    # US counts sh of its chips, under fu_pen sh + d(1 - sh), d the draw's conv.small_cluster_value (the same discount)
                    if v in ("fu", "pen"):
                        dd = np.broadcast_to(np.asarray(Pd["conv.small_cluster_value"], float), (a.n,)) if v == "pen" else np.zeros(a.n)
                        for sh in US_SHARES:
                            us_s = us * (sh + dd * (1 - sh))[:, None]
                            for k, c in cn.items():
                                cols[f"multiple_{k}_2030_us{int(sh * 100)}|{v}"] = us_s[:, 16] / c[:, 16]
                                cols[f"lead_years_{k}_2030_us{int(sh * 100)}|{v}"] = np.array([years_behind_us(c[i], us_s[i])[16] for i in range(a.n)])
                if v == "fu" and e in EXPORT_OF and a.n == 2000 and (QX / EXPORT_OF[e] / f"s{seed}.npz").exists():
                    z = np.load(QX / EXPORT_OF[e] / f"s{seed}.npz")
                    g1 = float(np.nanmax(np.abs(np.nan_to_num(z["delay_china_installed"][:, [8, 16]], nan=0.0) - d[:, [8, 16]])))
                    g2 = float(np.max(np.abs(z["china_installed_total_baseline"] - cn["nnc"])))
                    g3 = float(np.max(np.abs(z["china_installed_total_shocked"] - cn["pkg"])))
                    checks[f"{e} s{seed}"] = dict(delay=g1, installed_nnc=g2, installed_pkg=g3)
            frames[e].append(pd.DataFrame(cols))
            print(f"seed {seed} {e} ({time.time() - t0:.0f} s)", flush=True)
    rows = []
    for e in entries:
        D = pd.concat(frames[e], ignore_index=True)
        D.to_csv(out / f"draws_{SHORT.get(e, e)}.csv.gz", index=False)
        keys = sorted({c.split("|")[0] for c in D.columns if "|" in c})
        for k in keys:
            for v in variants:
                if f"{k}|{v}" not in D:  # the symmetric sensitivity has no all-chips column (d = 1 leaves the US unscaled)
                    continue
                x = D[f"{k}|{v}"].to_numpy(float)
                rows.append(dict(entry=e, key=k, variant=v, **_q(x)))
                if v != "fu":
                    rows.append(dict(entry=e, key=k, variant=f"diff_{v}_minus_fu", **_q(x - D[f"{k}|fu"].to_numpy(float))))
                    with np.errstate(divide="ignore", invalid="ignore"):
                        rows.append(dict(entry=e, key=k, variant=f"ratio_{v}_over_fu", **_q(x / D[f"{k}|fu"].to_numpy(float))))
    R = pd.DataFrame(rows)
    R["run_or_sha"] = f"pilz-allcompute seeds {a.seeds} n {a.n} (code at commit {head}; US from {RUN})"
    R.to_csv(out / "RESULTS_raw.csv", index=False)
    meta = dict(head=head, n=a.n, seeds=seeds, variants=variants, entries=entries, qexport=str(QX), checks=checks, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    bad = {k: v for k, v in checks.items() if max(v.values()) > TOL}
    print("checks", "OK" if not bad else bad, flush=True)
    print("done", meta["seconds"], flush=True)


def _q(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return dict(p05=np.nan, p50=np.nan, p95=np.nan, n_draws=0)
    p = np.percentile(x, (5, 50, 95))
    return dict(p05=p[0], p50=p[1], p95=p[2], n_draws=len(x))


if __name__ == "__main__":
    main()
