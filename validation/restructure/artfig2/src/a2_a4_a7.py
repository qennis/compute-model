"""A2 gap (standalone calendar delays) and A4 / A7 binding data, China only (D-RS-ARTFIG2-04).

Usage (repo root at the model build):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -W ignore validation/restructure/artfig2/src/a2_a4_a7.py \
      --build <BUILD> --qexport ~/match_data/qexport/grid-<run> --out DIR [--n 2000]
Writes DIR/A2_draws.csv, A2_keys.csv, A4_bind_by_quarter.csv, A4_A7_keys.csv, A4_A7_draws.csv, A2_A4_A7_meta.json.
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

SEEDS = (1, 2, 3, 4, 5)
STEPS = {"2028": 8, "2030": 16}  # calendar steps: end-2028Q4, end-2030Q4 (grid.build.export_columns 'delay')
ENTRIES = {
    "overwatch_ndaa10321": "overwatch10321",
    "remote_ndaa10321e": "remote10321e",
    "csa_ndaa10301": "csa10301",
    "match_ndaa10323": "match10323",
    "ndaa_fy27_final": "ndaa",
}
CHECK = ("ndaa_fy27_final", "match_ndaa10323")  # against the qexport <entry>+retal_tc arrays
PKG = "ndaa_fy27_final"
NQ = 16  # quarters 2027Q1 .. 2030Q4
QS = (0.05, 0.25, 0.5, 0.75, 0.95)
TOL = 1e-9


def stock_basis(qexport=None) -> str:
    """The stock words of the delay unit (packid / stockdef): 'frontier-usable installed' under a frontier-usable export (the 9 Dec
    wording), 'all installed AI chips' under the all-chips definition, read from the export the run is checked against."""
    import sys  # noqa: PLC0415

    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.append(here)
    import packid  # noqa: PLC0415

    return packid.stock_words("{short} installed", "{short}", qexport or None)


def quant(x, method="linear"):
    """Quantiles (p05..p95) and the count of the non-NaN values."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return {f"p{int(round(q * 100)):02d}": float(np.quantile(x, q, method=method)) for q in QS} | {"n": int(len(x))}


def main(argv=None):
    """Run the A2 standalone delays and the A4 / A7 binding series, and write their files."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--qexport", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag_basis
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    labels = [grid.labels[s] for s in qs][:NQ]
    groups = cfg0["china"]["groups"]
    lg = cfg0["china"]["litho_group"]
    cls_of = {g: ("litho" if g == lg else "hbm" if spec["chain"] == "hbm" else "other_logic") for g, spec in groups.items()}

    def delay(run, base, cfg, step):
        zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
        return 3 * bseries.lag(zs, z0, lag_basis(cfg))[0][:, step]

    A2, A47, BQ, checks = [], [], [], {}
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        bases = {}
        for e, short in ENTRIES.items():
            mi = gb._mi(lib, e)
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
            Pd = bseries.derived(P, cfg)
            ck = json.dumps(cfg["model"], sort_keys=True, default=str)
            if ck not in bases:
                bases[ck] = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), bases[ck])
            for y, s in STEPS.items():
                cols[f"delay_{short}_{y}"] = delay(run, bases[ck], cfg, s)
            if e in CHECK:
                z = np.load(Path(a.qexport).expanduser() / f"{e}+retal_tc" / f"s{seed}.npz")
                assert np.array_equal(z["draw_ids"][:, 1], np.arange(a.n)) and np.all(z["draw_ids"][:, 0] == seed)
                gap = max(float(np.nanmax(np.abs(z["delay_china_installed"][:, s] - cols[f"delay_{short}_{y}"]))) for y, s in STEPS.items())
                checks[f"{e} s{seed}"] = gap
                if not gap <= TOL:
                    raise SystemExit(f"A2 check: {e} seed {seed} differs from the qexport by {gap:g}")
            if e == PKG:
                # A4 / A7: binding by quarter, no new controls and the package; the HBM-cap lift
                runs = {"nnc": bases[ck], "ndaa": run}
                cfg_off = dict(cfg, model=dict(cfg["model"], hbm_cap="off"))
                Pd_off = bseries.derived(P, cfg_off)
                b_off = bseries._china(Pd_off, cfg_off, grid, None, None)
                off = {"nnc": b_off, "ndaa": bseries._china(Pd_off, cfg_off, grid, dict(mi.c_A), b_off)}
                rows = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
                for st, r in runs.items():
                    b = np.asarray(r["bind"])[:, qs][:, :NQ]
                    c = np.vectorize(cls_of.get)(b)
                    for j, lab in enumerate(labels):
                        for k in ("litho", "hbm", "other_logic"):
                            BQ.append({"state": st, "quarter": lab, "class": k, "seed": seed, "count": int((c[:, j] == k).sum()), "n": a.n})
                    il = c == "litho"
                    rows[f"litho_bind_qidx_{st}"] = np.where(il.any(axis=1), il.argmax(axis=1), np.inf)
                    for y, lab in (("2027", "2027Q4"), ("2028", "2028Q4"), ("2030", "2030Q4")):
                        rows[f"hbm_binds_{y}_{st}"] = (c[:, labels.index(lab)] == "hbm").astype(float)
                    on_r, off_r = np.asarray(r["chip_rate"])[:, qs], np.asarray(off[st]["chip_rate"])[:, qs]
                    rows[f"hbm_cap_lift_chip_rate_2030Q4_{st}"] = off_r[:, NQ - 1] / np.maximum(on_r[:, NQ - 1], 1e-300) - 1
                    ci, co = bseries._level(r, "installed")[:, qs], bseries._level(off[st], "installed")[:, qs]
                    rows[f"hbm_cap_lift_installed_2030_{st}"] = co[:, 16] / np.maximum(ci[:, 16], 1e-300) - 1
                A47.append(pd.DataFrame(rows))
        A2.append(pd.DataFrame(cols))
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    D2, D47 = pd.concat(A2, ignore_index=True), pd.concat(A47, ignore_index=True)
    run_id = f"artfig2-a2a4a7 seeds 1-5 n {len(D2)} (scripts {head}, model {a.build}, R0, China only)"
    unit = f"months behind China's no-new-controls path ({stock_basis(a.qexport)})"
    K2 = [
        dict(key=f"delay_{short}_{y}", entry=e, date=f"end-{y}Q4", unit=unit, **quant(D2[f"delay_{short}_{y}"])) for e, short in ENTRIES.items() for y in STEPS
    ]
    K47 = []
    for st in ("nnc", "ndaa"):
        x = D47[f"litho_bind_qidx_{st}"].to_numpy()
        q = quant(x, "inverted_cdf")
        lab = lambda v: labels[int(v)] if np.isfinite(v) else "not by 2030Q4"  # noqa: E731
        K47.append(
            dict(
                key=f"litho_bind_q_{st}",
                state=st,
                date="2027Q1-2030Q4",
                unit="quarter litho first binds (per run)",
                **{k: (lab(v) if k != "n" else v) for k, v in q.items()},
                share_runs_never=float(np.mean(~np.isfinite(x))),
            )
        )
        for y in ("2027", "2028", "2030"):
            K47.append(
                dict(
                    key=f"hbm_bind_share_{y}_{st}",
                    state=st,
                    date=f"{y}Q4",
                    unit="share of model runs, not a probability",
                    p50=float(D47[f"hbm_binds_{y}_{st}"].mean()),
                    n=len(D47),
                )
            )
        for nm, u in (
            ("chip_rate_2030Q4", "AI-chip output rate during 2030Q4, hbm_cap off / on - 1"),
            ("installed_2030", "installed compute end-2030Q4, hbm_cap off / on - 1"),
        ):
            K47.append(dict(key=f"hbm_cap_lift_{nm}_{st}", state=st, date="2030Q4", unit=u, **quant(D47[f"hbm_cap_lift_{nm}_{st}"])))
    B = pd.DataFrame(BQ).groupby(["state", "quarter", "class"], sort=False)[["count", "n"]].sum().reset_index()
    B["share_of_runs"] = B["count"] / B["n"]
    for df, nm in ((D2, "A2_draws"), (pd.DataFrame(K2), "A2_keys"), (D47, "A4_A7_draws"), (pd.DataFrame(K47), "A4_A7_keys"), (B, "A4_bind_by_quarter")):
        if nm.endswith("keys"):
            df["run_id"] = run_id
        df.to_csv(out / f"{nm}.csv", index=False)
    meta = {
        "build": a.build,
        "git_head": head,
        "run_id": run_id,
        "n": len(D2),
        "seeds": list(SEEDS),
        "decision": "D-RS-ARTFIG2-04",
        "qexport_checks_max_abs": checks,
        "classes": cls_of,
        "quarter_labels": labels,
        "seconds": round(time.time() - t0),
    }
    (out / "A2_A4_A7_meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']}", flush=True)


if __name__ == "__main__":
    main()
