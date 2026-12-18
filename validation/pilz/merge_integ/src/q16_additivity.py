"""PILZ-MERGE D-PILZ-MERGE-INTEG-09: is the FY27 NDAA package's q16 China installed-compute cut additive in its parts, and what makes up the excess?

The grid cell china / compute_pct / installed_pct / q16 / diff is 100 (1 - exp d_china[cut + 16]) with d_china = log(shocked / baseline)
installed level (model.bseries.series, HEAD measure). This script recomputes it on the same code path (gb.setup, gb.batch_P,
bseries.derived, bseries._china, bseries._level "installed" at the calendar quarter steps, the draw's cut quarter + 16) for the
package and each part, paired per draw, under three model settings: the defaults; demand_response off; smuggled_fab (the smuggling rule
before: smuggled_anchor fab, smuggled_response share). Two synthetic combos split the excess: the package at the CSA part's reach row
(its own row is drawn at the CSA row's quantile but from another family, so the pair can go either way on a draw), and Sec. 10323 + the
CSA alone (run under Sec. 10323's flags; the package adds licensed_cap_rise none, hence its small residual over this pair).

Usage (worktree root):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/pilz/merge_integ/src/q16_additivity.py --out DIR [--seeds 1] [--n 2000]
Writes DIR/DRAWS.csv (per draw, per variant, per combo cut in %) and DIR/SUMMARY.csv.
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

PKG = "ndaa_fy27_final"
PARTS = ("match_ndaa10323", "overwatch_ndaa10321", "remote_ndaa10321e", "csa_ndaa10301")
VARIANTS = {
    "default": {},
    "dr_off": {"demand_response": "off"},
    "smuggled_fab": {"smuggled_anchor": "fab", "smuggled_response": "share"},
}
H = 16
# Synthetic combos that split the package's excess over its parts (D-PILZ-MERGE-INTEG-09): the package with the CSA part's smuggled
# reach row (the package's own row, nonfab.smuggled.reach.ndaa_fy27_pkg, also carries the Sec. 10322(a) penalty, which is not one of
# the parts), and Sec. 10323 + the CSA alone (the pairwise interaction).
PKG_CSAREACH = "pkg_at_csa_reach"
M_CSA = "match+csa"
SYN = (PKG_CSAREACH, M_CSA)


def inputs(gb, lib, k):
    """(cfg_model, c_A) of a library entry or a synthetic combo."""
    if k == PKG_CSAREACH:
        m, c = gb._mi(lib, PKG), gb._mi(lib, "csa_ndaa10301")
        return dict(m.cfg_model), {**m.c_A, "reach:CHIPS_smuggled": c.c_A["reach:CHIPS_smuggled"]}
    if k == M_CSA:
        m, c = gb._mi(lib, "match_ndaa10323"), gb._mi(lib, "csa_ndaa10301")
        assert not set(m.c_A) & set(c.c_A) - {"sunset"} and dict(c.cfg_model) == {}
        return dict(m.cfg_model), {**m.c_A, **c.c_A}
    m = gb._mi(lib, k)
    return dict(m.cfg_model), dict(m.c_A)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip())
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    D = []
    for seed in a.seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        for v in a.variants:
            for k in (PKG, *PARTS, *SYN):
                cm, cA = inputs(gb, lib, k)
                cfg = dict(cfg0, model=dict(cfg0["model"], **cm, **VARIANTS[v]))
                Pd = bseries.derived(P, cfg)
                cut = bseries.cut_steps(Pd, grid) // grid.spq
                base = bseries._china(Pd, cfg, grid, None, None)
                run = bseries._china(Pd, cfg, grid, cA, base)
                zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
                d = np.log(np.maximum(zs, 1e-9 * z0) / z0)[np.arange(a.n), cut + H]
                cols[f"{v}|{k}"] = 100 * (1 - np.exp(d))
                del base, run
                print(f"seed {seed} {v} {k} ({time.time() - t0:.0f} s)", flush=True)
        D.append(pd.DataFrame(cols))
    df = pd.concat(D, ignore_index=True)
    df.to_csv(out / "DRAWS.csv", index=False)
    rows = []
    for v in a.variants:
        pkg = df[f"{v}|{PKG}"]
        parts = {k: df[f"{v}|{k}"] for k in PARTS}
        ssum = sum(parts.values())
        q = lambda x: {"p05": float(np.quantile(x, 0.05)), "p50": float(np.quantile(x, 0.5)), "p95": float(np.quantile(x, 0.95))}  # noqa: E731
        pc, mc = df[f"{v}|{PKG_CSAREACH}"], df[f"{v}|{M_CSA}"]
        m_, c_ = parts["match_ndaa10323"], parts["csa_ndaa10301"]
        for k, x in [
            (PKG, pkg),
            *parts.items(),
            ("sum_of_parts", ssum),
            ("pkg_minus_sum_paired", pkg - ssum),
            (PKG_CSAREACH, pc),
            ("pkg_reach_effect_paired (pkg - pkg_at_csa_reach)", pkg - pc),
            ("interaction_paired (pkg_at_csa_reach - sum)", pc - ssum),
            (M_CSA, mc),
            ("match_x_csa_interaction_paired (match+csa - match - csa)", mc - m_ - c_),
        ]:
            rows.append({"variant": v, "quantity": k, **q(x)})
        p50s = {k: float(np.median(x)) for k, x in parts.items()}
        rows.append({"variant": v, "quantity": "sum_of_part_p50s", "p05": np.nan, "p50": sum(abs(x) for x in p50s.values()), "p95": np.nan})
        rows.append(
            {"variant": v, "quantity": "share_draws_pkg_gt_sum_x1.1", "p05": np.nan, "p50": float((pkg.abs() > 1.1 * ssum.abs() + 0.05).mean()), "p95": np.nan}
        )
    pd.DataFrame(rows).to_csv(out / "SUMMARY.csv", index=False)
    meta = dict(git_head=head, tree_dirty=dirty, seeds=a.seeds, n=a.n, variants=a.variants, horizon=f"q{H}", seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
