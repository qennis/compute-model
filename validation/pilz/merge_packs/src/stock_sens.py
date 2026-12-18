"""Stock-definition sensitivities on the FINAL model (packs2 item 10; D-PILZ-MERGE-PACKS-02).

China under every named stock definition and the US counted on the same definition (model.us_stock_mirror on), paired per draw on
the grid's own draws. Reuses the lane code paths:
  China   validation/pilz/merge_allc/src/stock_definitions.py (DEFS: toy.yaml variants; grid.build.setup / batch_P, bseries._china,
          pipeline.levels.china.china_levels), entry ndaa_fy27_final (FY27 NDAA package, static China): nnc = baseline, pkg = shocked.
  US      validation/pilz/merge_mirror/src/mirror.py: the export's US (us_installed_end2026_baseline + us_installed_baseline of
          ndaa_fy27_final, the NO-RETALIATION US the NDAA article's A15 uses) x west_core.mirror_factor under the definition's config
          (us_stock_mirror on); years behind allcompute.years_behind_us (D-ART-A15-YB-01), as A15; metrics = mirror.metrics.
  fu_1k / fu_10k: west_core.mirror_factor has no US large-cluster rows at T1k / T10k (it raises): their mirrored-US numbers are not
  computed (written as rows with status 'no US rows at this threshold'); China's levels are.
Checks (stop on failure): the headline definition's China arrays equal the export's ndaa_fy27_final china_installed_total_{baseline,
shocked} (max abs <= 1e-9, every seed); its mirror factor is 1; draw ids match the export.

Usage (worktree root): PYTHONPATH=$PWD MATCH_QEXPORT=<export> python validation/pilz/merge_packs/src/stock_sens.py --out DIR
       [--n 2000] [--seeds 1,2,3,4,5] [--defs headline,stock_fu_t2k,...]
Writes DIR/RESULTS.csv (definition, arm, key, date, p05 / p50 / p95, n_draws, status), DIR/draws_end2030.csv.gz, DIR/meta.json.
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
PILZ = HERE.parents[2]


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SDEF = _mod("stock_definitions", PILZ / "merge_allc/src/stock_definitions.py")
MIR = _mod("mirror", PILZ / "merge_mirror/src/mirror.py")
AC = MIR.AC
ENTRY = "ndaa_fy27_final"
STEP = {"2026": 0, "2028": 8, "2030": 16}
T17 = MIR.T17
DEFAULT_DEFS = "headline,stock_fu_t2k,fu_1k,fu_10k,stock_pen_s1,stock_pen_s2,stock_pen_s3,stock_in_china"
TOL = 1e-9


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--defs", default=DEFAULT_DEFS)
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries, west_core
    from model.scenarios import variant_cfg
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    QX = Path(os.environ["MATCH_QEXPORT"]).expanduser()
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in a.seeds.split(",")]
    names = a.defs.split(",")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "model", "pipeline", "params", "configs", "grid",
                            "library", "validation/pilz/merge_allc/src", "validation/pilz/merge_mirror/src", "validation/pilz/merge_packs/src"],
                           capture_output=True, text=True).stdout.strip()
    head += "+dirty" if dirty else ""
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    rows_lv = lv.load_rows()
    mi = gb._mi(lib, ENTRY)
    acc: dict = {}
    checks, defs_used, nomirror = {}, {}, {}
    for seed in seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        with np.load(QX / ENTRY / f"s{seed}.npz") as zz:  # rows 0..n-1 (development runs at n < the export's 2,000)
            z = {k: zz[k][: a.n] for k in ("draw_ids", "us_installed_end2026_baseline", "us_installed_baseline",
                                            "china_installed_total_baseline", "china_installed_total_shocked")}
        assert np.array_equal(z["draw_ids"], ids), f"draw ids differ at seed {seed}"
        us_all = np.column_stack([z["us_installed_end2026_baseline"], z["us_installed_baseline"]])[:, :17]
        for nm in names:
            var, extra = SDEF.DEFS[nm]
            c = variant_cfg(cfg0, var) if var else cfg0
            cfg = dict(c, model=dict(c["model"], **mi.cfg_model, **extra, us_stock_mirror="on"))
            defs_used[nm] = {k: cfg["model"].get(k) for k in ("stock_def", "fu_threshold", "stock_scope", "small_cluster_d", "us_stock_mirror")}
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
            cn = {"nnc": L["baseline"]["installed"]["total"][:, :17], "pkg": L["shocked"]["installed"]["total"][:, :17]}
            acc.setdefault((nm, "china_installed_nnc_q"), []).append(cn["nnc"])
            acc.setdefault((nm, "china_installed_pkg_q"), []).append(cn["pkg"])
            try:
                f = west_core.mirror_factor(Pd, cfg, a.n, T17)
            except ValueError as e:
                nomirror[nm] = str(e)
                f = None
            if nm == "headline":
                checks[f"s{seed}"] = dict(
                    nnc=float(np.max(np.abs(z["china_installed_total_baseline"][:, :17] - cn["nnc"]))),
                    pkg=float(np.max(np.abs(z["china_installed_total_shocked"][:, :17] - cn["pkg"]))),
                    factor_minus_1=float(np.max(np.abs(f - 1.0))) if f is not None else float("nan"),
                )
            if f is None:
                continue
            acc.setdefault((nm, "factor_q"), []).append(f)
            for k, x in MIR.metrics(cn, us_all * f).items():
                acc.setdefault((nm, k), []).append(x)
            print(f"seed {seed} {nm} ({time.time() - t0:.0f} s)", flush=True)
    bad = {k: c for k, c in checks.items() if not max(c.values()) <= TOL}
    if bad:
        raise SystemExit(f"headline check FAILED (China arrays vs export {ENTRY}, or mirror factor != 1): {bad}")
    D = {k: np.concatenate(x) for k, x in acc.items()}
    rows = []
    for (nm, k), x in D.items():
        if x.ndim == 2:
            for y, j in STEP.items():
                rows.append(dict(definition=nm, key=k.replace("_q", f"_{y}"), date=f"end-{y}", status="ok", **MIR.q(x[:, j])))
                if k.startswith("china_installed_") and nm != "headline":
                    r = x[:, j] / D[("headline", k)][:, j]
                    rows.append(dict(definition=nm, key=k.replace("_q", f"_{y}") + "_ratio_to_headline", date=f"end-{y}", status="ok", **MIR.q(r)))
        else:
            rows.append(dict(definition=nm, key=k, date="end-2030", status="ok", **MIR.q(x)))
    for nm, why in nomirror.items():
        rows.append(dict(definition=nm, key="mirrored_us_metrics", date="", status=f"not computed: no US rows at this threshold ({why})",
                         p05=np.nan, p50=np.nan, p95=np.nan, n_draws=0))
    R = pd.DataFrame(rows)
    R["run"] = f"seeds {a.seeds} x n {a.n} at code {head}; US = {QX.name}/{ENTRY} us_installed_baseline (no retaliation) x mirror factor"
    R.to_csv(out / "RESULTS.csv", index=False)
    keep = {f"{k}|{nm}": x[:, 16] if x.ndim == 2 else x for (nm, k), x in D.items()}
    pd.DataFrame(keep).to_csv(out / "draws_end2030.csv.gz", index=False)
    meta = dict(head=head, n=a.n, seeds=seeds, defs=defs_used, entry=ENTRY, qexport=str(QX), checks=checks, no_mirror=nomirror,
                seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print("checks OK; done", meta["seconds"], "s", flush=True)


if __name__ == "__main__":
    main()
