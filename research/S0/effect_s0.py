"""Lane S0 (D-RS-S0-02 item 5): the effect of the new levels.stock0_share rows on China's installed stock by source.

The rows are read only by pipeline/levels/china.py, so the model's runs are identical in both arms; only the split differs. Same draws
as lane PX2b's effect table (configs/toy.yaml, the phase-6 lead slice, seed 1 x 1,000 draws), run once; china_levels is applied twice
on the same runs, with the rows before (0.45|0.61|0.72, 0.14|0.27|0.57, 0.08|0.12|0.21) and after. Pair M x TC: China's allied
entry M (TC acts on the West). Lines: baseline installed by source (stock_def fu, M H100e) at t=0 (label 2027Q1) and at quarters 8 / 16
/ 28 of the grid (labels from grid.quarter_steps), and the M-shocked minus baseline difference by source at q8 / q16 / q28.
Writes validation/restructure/stock0/effect_levels_s0.csv.
Usage: NUMBA_NUM_THREADS=2 python research/S0/effect_s0.py [--n 1000 --block 500]"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OLD = {"domestic": (0.45, 0.61, 0.72), "smuggled": (0.14, 0.27, 0.57), "licensed": (0.08, 0.12, 0.21)}
SRC = ("domestic", "smuggled", "licensed", "total")
QS = (8, 16, 28)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--block", type=int, default=500)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    from model import bseries, core
    from model.p6out import LEAD, slice_cfg
    from model.phase2 import specs
    from pipeline.levels.china import china_levels, load_rows
    from pipeline.levels.extract import draws
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    assert not any(str(i).startswith("levels.") for i in table.index), "the model's table must not hold the levels rows"
    new_rows = load_rows()
    old_rows = dict(new_rows, **{f"levels.stock0_share.{k}": v for k, v in OLD.items()})
    allied, _, _ = specs(c)
    qsteps = {q: grid.quarter_steps[q] for q in QS}
    acc: dict = {}
    for s in range(0, a.n, a.block):
        P, ids = draws(c, table, a.seed, s, min(a.n, s + a.block), n_total=a.n)
        base = bseries._china(P, c, grid)
        shock = bseries._china(P, c, grid, allied["M"], base)
        for arm, rows in (("old", old_rows), ("new", new_rows)):
            L = china_levels(P, c, grid, base, shock, draw_ids=ids, rows=rows)
            for src in SRC:
                b = L["baseline"]["installed"][src]
                acc.setdefault((arm, "baseline installed", src, "t=0 (2027Q1)"), []).append(b[:, 0])
                for q, j in qsteps.items():
                    acc.setdefault((arm, "baseline installed", src, f"q{q} ({grid.labels[j]})"), []).append(b[:, j])
                    acc.setdefault((arm, "M shocked - baseline, installed", src, f"q{q} ({grid.labels[j]})"), []).append(
                        L["diff"]["installed"][src][:, j])
        print(f"draws {s}-{min(a.n, s + a.block)} done", flush=True)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    out = []
    for (arm, line, src, when), xs in acc.items():
        if arm != "new":
            continue
        new, old = np.concatenate(xs), np.concatenate(acc["old", line, src, when])
        d = new - old
        r = dict(pair="M x TC", side="china level", line=line, source=src, when=when, unit="M H100e")
        for k, v in (("old", old), ("new", new)):
            p05, p50, p95 = np.percentile(v, [5, 50, 95])
            r.update({f"{k}_p05": p05, f"{k}_p50": p50, f"{k}_p95": p95, f"{k}_mean": v.mean()})
        r.update(paired_diff_p50=np.median(d), paired_diff_p05=np.percentile(d, 5), paired_diff_p95=np.percentile(d, 95),
                 seed=a.seed, draws=len(d), git=sha + ("+wt" if dirty else ""))
        out.append(r)
    df = pd.DataFrame(out)
    o = ROOT / "validation/restructure/stock0/effect_levels_s0.csv"
    o.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(o, index=False, float_format="%.6g")
    print(df[["line", "source", "when", "old_p50", "new_p50", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
