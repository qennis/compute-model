"""PILZ-MERGE mirror lane (D-PILZ-MERGE-MIRROR-01..03): every China-vs-US comparison of the article, with the US counted on China's
stock definition (model.us_stock_mirror on) against the published basis (the all-chips US), paired per draw on the same draws.

China: the article's own code path (validation/pilz/allcompute/src/allcompute.py: grid.build.setup / batch_P, bseries._china,
pipeline.levels.china.china_levels), entry ndaa_fy27_final (FY27 NDAA package, static China), no new controls (nnc: the run's
baseline) and the package (pkg: shocked), under each China stock definition (model.stock_def):
  fu   frontier-usable at T2k (the published basis)      US x s, s = west_core.us_fu_share.T2k.<y> (the US large-cluster share)
  pen  fu_pen, small-cluster chips at d                    US x s + d (1 - s), d the SAME draw of conv.small_cluster_value
  all  every chip                                          US x 1
The US: the run's per-draw export (MATCH_QEXPORT, default ~/match_data/qexport/grid-20261209-bb59b233; the same draws), us_installed
(17 quarter ends end-2026..end-2030) under no new controls (us_b, baseline; the public repo's and the re-rendered figures' basis) and
under the package with the truce collapse (us_tc, ndaa_fy27_final+retal_tc shocked; the Dec 9 pack's ARTICLE_NUMBERS basis). The factor
is west_core.mirror_factor with the variant's config and us_stock_mirror on. Years behind: allcompute.years_behind_us (D-ART-A15-YB-01).
Check: under fu the China arrays equal the export's (to 1e-9), as allcompute checks.

Usage (worktree root): PYTHONPATH=$PWD python validation/pilz/merge_mirror/src/mirror.py --out DIR [--n 2000] [--seeds 1,2,3,4,5]
Writes DIR/RESULTS.csv (p05/p50/p95 per key, variant, basis: unmirrored, mirrored and the paired per-draw change), DIR/SERIES.csv (A15:
the 17 quarter-end multiples and years behind, quantiles) and DIR/meta.json.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve()
_spec = importlib.util.spec_from_file_location("allcompute", HERE.parents[2] / "allcompute/src/allcompute.py")
AC = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AC)
QX = AC.QX
STEP = {"2026": 0, "2027": 4, "2028": 8, "2029": 12, "2030": 16}
VARIANT_MODEL = {"fu": {"stock_def": "fu", "fu_threshold": "T2k"}, "pen": {"stock_def": "fu_pen", "fu_threshold": "T2k"}, "all": {"stock_def": "all"}}
ENTRY, EXPORT_TC = "ndaa_fy27_final", "ndaa_fy27_final+retal_tc"
T17 = 2027.0 + 0.25 * np.arange(17)  # end-2026Q4 .. end-2030Q4 (west_core.quarter_end_years)
TOL = 1e-9


def q(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    p = np.percentile(x, (5, 50, 95)) if len(x) else [np.nan] * 3
    return dict(p05=p[0], p50=p[1], p95=p[2], n_draws=len(x))


def metrics(cn: dict, us: np.ndarray) -> dict:
    """Per-draw comparisons of China (nnc, pkg; (N, 17)) against one US path (N, 17)."""
    out = {}
    yb = {}
    for k, c in cn.items():
        yb[k] = np.array([AC.years_behind_us(c[i], us[i]) for i in range(len(c))])
        out[f"multiple_{k}_q"] = us / c
        out[f"lead_years_{k}_q"] = yb[k]
        out[f"lead_years_{k}_2030_avg_rate"] = np.array([AC.years_behind_us(c[i], us[i], "average")[16] for i in range(len(c))])
    out["lead_years_added_pkg_q"] = yb["pkg"] - yb["nnc"]
    out["us_installed_q"] = us
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--variants", default="fu,pen,all")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries, west_core
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in a.seeds.split(",")]
    variants = a.variants.split(",")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "model", "pipeline", "params", "configs", "grid", "validation/pilz/merge_mirror/src"],
                           capture_output=True, text=True).stdout.strip()
    head += "+dirty" if dirty else ""
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    rows_lv = lv.load_rows()
    mi = gb._mi(lib, ENTRY)
    acc: dict = {}  # (key, variant, basis, mirrored) -> list of per-seed arrays
    checks = {}
    for seed in seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        zb = np.load(QX / "baseline" / f"s{seed}.npz")
        zt = np.load(QX / EXPORT_TC / f"s{seed}.npz")
        assert np.array_equal(zb["draw_ids"], ids) and np.array_equal(zt["draw_ids"], ids)
        us = {"b": np.column_stack([zb["us_installed_end2026_baseline"], zb["us_installed_baseline"]])[:, :17],
              "tc": np.column_stack([zt["us_installed_end2026_baseline"], zt["us_installed_shocked"]])[:, :17]}
        west_b = np.column_stack([zb["west_installed_end2026_baseline"], zb["west_installed_baseline"]])[:, :17]
        for v in variants:
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **VARIANT_MODEL[v], us_stock_mirror="on"))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
            cn = {"nnc": L["baseline"]["installed"]["total"][:, :17], "pkg": L["shocked"]["installed"]["total"][:, :17]}
            if v == "fu":
                z = np.load(QX / EXPORT_TC / f"s{seed}.npz")
                checks[f"s{seed}"] = dict(nnc=float(np.max(np.abs(z["china_installed_total_baseline"][:, :17] - cn["nnc"]))),
                                          pkg=float(np.max(np.abs(z["china_installed_total_shocked"][:, :17] - cn["pkg"]))))
            f = west_core.mirror_factor(Pd, cfg, a.n, T17)
            acc.setdefault(("factor_q", v, "-", "mirrored"), []).append(f)
            acc.setdefault(("china_installed_nnc_q", v, "-", "-"), []).append(cn["nnc"])
            acc.setdefault(("china_installed_pkg_q", v, "-", "-"), []).append(cn["pkg"])
            for bk, u in us.items():
                for mk, uu in (("unmirrored", u), ("mirrored", u * f)):
                    for k, x in metrics(cn, uu).items():
                        acc.setdefault((k, v, bk, mk), []).append(x)
            for mk, ww in (("unmirrored", west_b), ("mirrored", west_b * f)):  # GRID relative h100e: China / West, no new controls
                acc.setdefault(("china_over_west_installed_nnc_q", v, "b", mk), []).append(cn["nnc"] / ww)
                acc.setdefault(("china_minus_west_installed_nnc_q", v, "b", mk), []).append(cn["nnc"] - ww)
            print(f"seed {seed} {v} ({time.time() - t0:.0f} s)", flush=True)
    D = {k: np.concatenate(x) for k, x in acc.items()}
    rows, series = [], []
    for (k, v, bk, mk), x in D.items():
        if x.ndim == 2:
            for y, j in STEP.items():
                rows.append(dict(key=k.replace("_q", f"_{y}"), variant=v, us_basis=bk, basis=mk, date=f"end-{y}", **q(x[:, j])))
                if mk == "mirrored" and (k, v, bk, "unmirrored") in D:
                    rows.append(dict(key=k.replace("_q", f"_{y}"), variant=v, us_basis=bk, basis="diff_mirrored_minus_unmirrored", date=f"end-{y}",
                                     **q(x[:, j] - D[(k, v, bk, "unmirrored")][:, j])))
            if k in ("multiple_nnc_q", "multiple_pkg_q", "lead_years_nnc_q", "lead_years_pkg_q"):
                for j in range(17):
                    series.append(dict(key=k, variant=v, us_basis=bk, basis=mk, step=j, date=f"end-{2026 + (j + 3) // 4}Q{(j + 3) % 4 + 1}", **q(x[:, j])))
        else:
            rows.append(dict(key=k, variant=v, us_basis=bk, basis=mk, date="end-2030", **q(x)))
            if mk == "mirrored" and (k, v, bk, "unmirrored") in D:
                rows.append(dict(key=k, variant=v, us_basis=bk, basis="diff_mirrored_minus_unmirrored", date="end-2030", **q(x - D[(k, v, bk, "unmirrored")])))
    R = pd.DataFrame(rows)
    R["run_or_sha"] = f"pilz-merge-mirror seeds {a.seeds} n {a.n} (code at {head}; US from {QX.name})"
    R.to_csv(out / "RESULTS.csv", index=False)
    pd.DataFrame(series).to_csv(out / "SERIES.csv", index=False)
    keep = {f"{k}|{v}|{bk}|{mk}": x[:, 16] if x.ndim == 2 else x for (k, v, bk, mk), x in D.items()}
    pd.DataFrame(keep).to_csv(out / "draws_end2030.csv.gz", index=False)
    meta = dict(head=head, n=a.n, seeds=seeds, variants=variants, qexport=str(QX), checks=checks, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    bad = {k: c for k, c in checks.items() if max(c.values()) > TOL}
    print("checks", "OK" if not bad else bad, "done", meta["seconds"], flush=True)


if __name__ == "__main__":
    main()
