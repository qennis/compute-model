"""A16: sensitivity tornado and value-of-information ranking for the FY27 NDAA package's end-2030 China delay
(D-RS-ARTFIG2-01 item 1). Light re-run on ndaa_fy27_final; no model change.

Output: China's own installed-AI-compute delay (months) at end-2030 under ndaa_fy27_final, no retaliation (R0), default config plus the
package's cfg_model; grid.build's setup / batch_P / bseries.series, seeds 1-5 x n draws (the grid's 10,000 at n 2,000). End-2030 = model step 16 (the end of 2030Q4, China's
start-of-quarter levels: step s is the end of label s - 1), read at column 16 - cut of each draw (grid.build export_arrays' placement).

  (a) variance share of every drawn row (pipeline.validation.evppi.evppi_estimation / Var(y)); 40-permutation floor for the top 40;
  (b) tornado: the top 10 learnable rows above floor, pinned at grid.build.probe_pins' low / high, all else as drawn (same draws);
  (c) VOI: claim 'the package delays China's installed AI compute at end-2030 by more than X months', X in 1/3/6/12, losses 9/1 (the
      plan's claim decision, D139), EVPPI by pipeline.validation.voi.evppi_claim, compound share of EVPI, 20-permutation floor (top 40).

Usage (from the repo root): PYTHONPATH=$PWD OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python \
    validation/restructure/artfig2/src/a16_sensitivity.py --n 2000 --out <dir>
Writes <dir>/A16_variance_share.csv, A16_tornado.csv, A16_voi.csv, A16_base.csv (per-draw y), A16_meta.json.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

POLICY = "ndaa_fy27_final"
SEEDS = (1, 2, 3, 4, 5)  # grid.build's seeds (D-RS-ARTFIG2-01b)
END2030_STEP = 16
THRESHOLDS = (1, 3, 6, 12)
FA, MA = 9.0, 1.0
TOP_FLOOR = 40
FORCED = ("scenario.cut_effectiveness.service", "scenario.cut_effectiveness.tool", "hbm.headroom", "conv.chip_growth_q")
_V: dict = {}


def _setup():
    from grid import build as gb
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    mi = gb._mi(lib, POLICY)
    cfg = dict(
        cfg0,
        model=dict(cfg0["model"], **mi.cfg_model),
        phase2={"headline": POLICY, "allied": {POLICY: dict(mi.c_A)}, "retaliation": {"R0": {}}, "report": {"grid": [[POLICY, "R0"]]}},
    )
    return gb, cfg, table, grid


def end2030(P, cfg, grid):
    """Per-draw China delay (months) at end-2030 under the package, R0."""
    from model import bseries

    ser, _ = bseries.series(P, cfg, grid, [(POLICY, "R0")])
    d = ser[(POLICY, "R0")]["delay_china_installed"]
    cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
    n = d.shape[0]
    return d[np.arange(n), END2030_STEP - cut], cut


def _vs(task):
    from pipeline.validation.evppi import evppi_estimation

    name, perm = task
    x = _V["P"][name]
    if perm is not None:
        x = x[np.random.default_rng(perm).permutation(len(x))]
    return evppi_estimation(np.asarray(x, float), _V["y"])


def _claim(task):
    from model import ties
    from pipeline.validation.voi import TIE_TOL, evppi_claim

    name, perm = task
    x = np.asarray(_V["P"][name], float)
    if perm is not None:
        x = x[np.random.default_rng(perm).permutation(len(x))]
    return [evppi_claim(x, ties.gt(_V["y"], m, TIE_TOL), FA, MA) for m in THRESHOLDS]


def _init(P, y):
    _V.update(P=P, y=y)


def main():
    """Run the variance shares, the tornado and the VOI ranking, and write the A16 files."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    gb, cfg, table, grid = _setup()
    from model.core import ranged
    from model import ties
    from pipeline.validation.voi import TIE_TOL, kind

    Ps = [gb.batch_P(table, cfg, sd, a.n) for sd in SEEDS]  # grid.build's draws: seeds 1-5, rows stacked in seed order
    yc = [end2030(P_, cfg, grid) for P_ in Ps]
    y, cut = np.concatenate([v[0] for v in yc]), np.concatenate([v[1] for v in yc])
    N = len(y)
    print(f"base run {time.time() - t0:.0f}s  y p05/p50/p95 {np.percentile(y, [5, 50, 95]).round(2)}", flush=True)
    pd.DataFrame({"seed": np.repeat(SEEDS, a.n), "draw": np.tile(np.arange(a.n), len(SEEDS)), "cut_q": cut, "delay_china_end2030_months": y}).to_csv(
        out / "A16_base.csv", index=False
    )
    names = [k for k in Ps[0] if all(np.ndim(P_.get(k)) == 1 and len(P_[k]) == a.n for P_ in Ps)]
    Pn = {k: np.concatenate([np.asarray(P_[k], float) for P_ in Ps]) for k in names}
    names = [k for k in names if len(np.unique(Pn[k])) > 2]
    Pn = {k: Pn[k] for k in names}
    var = float(np.var(y))
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(Pn, y)) as ex:
        vs = dict(zip(names, ex.map(_vs, [(k, None) for k in names], chunksize=16)))
        top = sorted(names, key=lambda k: -vs[k])[:TOP_FLOOR]
        fl = list(ex.map(_vs, [(k, 1000 + i) for k in top for i in range(40)], chunksize=8))
        floor = {k: float(np.quantile(fl[j * 40 : (j + 1) * 40], 0.95)) for j, k in enumerate(top)}
        print(f"variance shares {time.time() - t0:.0f}s", flush=True)
        ev = dict(zip(names, ex.map(_claim, [(k, None) for k in names], chunksize=16)))
        evpi = [float(min(FA * (1 - p), MA * p)) for p in (ties.gt(y, m, TIE_TOL).mean() for m in THRESHOLDS)]
        comp = {k: sum(min(v, e) for v, e in zip(ev[k], evpi)) / max(sum(evpi), 1e-300) for k in names}
        topv = sorted([k for k in names if kind(k) == "learnable"], key=lambda k: -comp[k])[:TOP_FLOOR]
        cf = list(ex.map(_claim, [(k, 2000 + i) for k in topv for i in range(20)], chunksize=4))
        cfloor = {
            k: float(np.quantile([sum(min(v, e) for v, e in zip(cf[j * 20 + i], evpi)) / max(sum(evpi), 1e-300) for i in range(20)], 0.95))
            for j, k in enumerate(topv)
        }
    print(f"voi {time.time() - t0:.0f}s", flush=True)
    vsd = pd.DataFrame(
        {
            "param": names,
            "first_order_variance_months2": [vs[k] for k in names],
            "variance_share": [vs[k] / var for k in names],
            "kind": [kind(k) for k in names],
            "noise_floor_95_share": [floor.get(k, np.nan) / var for k in names],
        }
    )
    vsd["above_noise"] = vsd.param.map(lambda k: (vs[k] > floor[k]) if k in floor else np.nan)
    vsd = vsd.sort_values("variance_share", ascending=False)
    vsd.to_csv(out / "A16_variance_share.csv", index=False, float_format="%.6g")
    voi = pd.DataFrame(
        {
            "param": names,
            "kind": [kind(k) for k in names],
            "share_of_evpi": [comp[k] for k in names],
            **{f"evppi_gt{m}m": [ev[k][i] for k in names] for i, m in enumerate(THRESHOLDS)},
            "noise_floor_95": [cfloor.get(k, np.nan) for k in names],
        }
    )
    voi["above_noise"] = voi.param.map(lambda k: (comp[k] > cfloor[k]) if k in cfloor else np.nan)
    voi["counted"] = np.where(voi.above_noise == True, voi.share_of_evpi, 0.0)  # noqa: E712
    voi = voi.sort_values(["counted", "share_of_evpi"], ascending=False)
    voi.to_csv(out / "A16_voi.csv", index=False, float_format="%.6g")
    # tornado
    R_ = ranged(table)
    # candidates: the top 40 learnable rows by variance share above floor and the top 40 by counted VOI; each is pinned, and only a
    # row whose pins move the output (|paired swing| p95 > 0.01 months) is ranked (a row the output does not read scores zero, FIX-047)
    # D-RS-ARTFIG2-01d: the variance candidates of any kind, and the four FORCED rows, always pinned
    cand = vsd[vsd.above_noise == True].param.tolist()[:TOP_FLOOR]  # noqa: E712
    cand += [k for k in voi[(voi.kind == "learnable") & (voi.counted > 0)].param.tolist()[:TOP_FLOOR] if k not in cand]
    cand += [k for k in FORCED if k not in cand]
    from pipeline.restructure import policy_run as pr

    mt = pr.module_table()
    rows = []
    for prm in cand:
        lo, hi, pk = gb.probe_pins(prm, table, R_)
        if pk == "" and prm in mt.index and float(mt.value_low[prm]) != float(mt.value_high[prm]):  # a module row (library/params)
            lo, hi, pk = float(mt.value_low[prm]), float(mt.value_high[prm]), "module_range"
        if pk == "":
            continue
        got = {}
        vec = {}
        if prm == "scenario.cut_start_q":  # D-RS-ARTFIG2-11a: no pin before the run's statutory floor (D-RS-CUTSTART-01)
            from model import core as _core

            for i, P_ in enumerate(Ps):
                if "ndaa10323.enact_q" not in P_:
                    raise SystemExit("D-RS-ARTFIG2-11a: batch_P has no ndaa10323.enact_q column")
                fq = _core.statutory_floor_q(np.asarray(P_["ndaa10323.enact_q"], float) + _core.statute_after_q(table))
                vec[i] = (np.maximum(lo, fq - 0.49), np.maximum(hi, fq))
                if np.any(np.asarray(P_[prm], float) < vec[i][0] - 1e-9):
                    raise SystemExit("D-RS-ARTFIG2-11a: a drawn cut start lies below its run's floor")
            flo = np.concatenate([v_[0] for v_ in vec.values()])
            print(f"cut_start_q low pin: run floor - 0.49, min {flo.min():.2f} median {np.median(flo):.2f} max {flo.max():.2f}", flush=True)
        for tag, v in (("low", lo), ("high", hi)):
            parts = []
            for i, P_ in enumerate(Ps):
                Pp = dict(P_)
                Pp[prm] = vec[i][0 if tag == "low" else 1] if vec else np.full(a.n, v)
                parts.append(end2030(Pp, cfg, grid)[0])
            got[tag] = np.concatenate(parts)
        sw = got["high"] - got["low"]
        if vec:
            lo = float(np.median(np.concatenate([v_[0] for v_ in vec.values()])))
            pk = "range, low at the run's statutory floor (median shown; D-RS-ARTFIG2-11a)"
        rows.append(
            {
                "param": prm,
                "pin_kind": pk,
                "low": lo,
                "high": hi,
                "central": float(table.value_central[prm]) if prm in table.index else float(mt.value_central[prm]) if prm in mt.index else np.nan,
                "variance_share": float(vsd.set_index("param").variance_share.get(prm, np.nan)),
                "p50_at_low": float(np.median(got["low"])),
                "p50_at_high": float(np.median(got["high"])),
                "p05_at_low": float(np.quantile(got["low"], 0.05)),
                "p95_at_low": float(np.quantile(got["low"], 0.95)),
                "p05_at_high": float(np.quantile(got["high"], 0.05)),
                "p95_at_high": float(np.quantile(got["high"], 0.95)),
                "swing_p05": float(np.quantile(sw, 0.05)),
                "swing_p25": float(np.quantile(sw, 0.25)),
                "swing_p50": float(np.median(sw)),
                "swing_p75": float(np.quantile(sw, 0.75)),
                "swing_p95": float(np.quantile(sw, 0.95)),
                "abs_swing_p50": float(abs(np.median(sw))),
                "swing_abs_p95": float(np.quantile(np.abs(sw), 0.95)),
                "n_draws": N,
            }
        )
        print(f"pinned {prm} {time.time() - t0:.0f}s", flush=True)
    T_ = pd.DataFrame(rows)
    T_["moves_output"] = [bool(r.swing_abs_p95 > 0.01) for r in T_.itertuples()]
    T_["voi_share_of_evpi"] = T_.param.map(voi.set_index("param").share_of_evpi)
    T_["voi_counted"] = T_.param.map(voi.set_index("param").counted)
    T_ = T_.sort_values("abs_swing_p50", ascending=False)
    T_["tornado_rank"] = np.where(T_.moves_output, np.cumsum(T_.moves_output), 0)
    T_.to_csv(out / "A16_tornado.csv", index=False, float_format="%.6g")
    # the VOI ranking counts only rows whose pins move the output (FIX-047's rule: a row the output does not read scores zero)
    mv = T_.set_index("param").moves_output
    voi["moves_output"] = voi.param.map(mv)
    voi["ranked"] = np.where(voi.moves_output == True, voi.counted, 0.0)  # noqa: E712
    voi = voi.sort_values(["ranked", "counted"], ascending=False)
    voi["voi_rank"] = np.where(voi.ranked > 0, np.cumsum(voi.ranked > 0), 0)
    voi.to_csv(out / "A16_voi.csv", index=False, float_format="%.6g")
    head = subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True).stdout.strip()
    meta = {
        "policy": POLICY,
        "retaliation": "R0",
        "seeds": list(SEEDS),
        "n_per_seed": a.n,
        "n": N,
        "output": "delay_china_installed at end-2030 (step 16), months",
        "y_p05_p25_p50_p75_p95": [float(np.quantile(y, q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)],
        "evpi": dict(zip(map(str, THRESHOLDS), evpi)),
        "git_head": head,
        "decision": "D-RS-ARTFIG2-01",
        "seconds": round(time.time() - t0),
    }
    (out / "A16_meta.json").write_text(json.dumps(meta, indent=1))
    print("done", meta["seconds"], flush=True)


if __name__ == "__main__":
    main()
