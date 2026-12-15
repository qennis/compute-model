"""D-RS-B4A-01: the registered parity test of model.fleet_wear anchored, the batch engine against china.simulate.

On the grid's draw index (grid.build.setup / batch_P, seed 1, 200 draws, the lead slice, policy_run.set_cut_high as the grid does),
model.fleet_wear anchored, the registered pairs (match_s4281 + retal_tc, match_fold + retal_tcf) x realloc_none / mix / floor / full:
  (i)  china: every leaf of bchina.simulate (full=True; the baseline and each of the 8 scenarios' China runs: util, U, N, chips, the
       parts' series, realloc, rest, C, N_Z ...) against china.simulate on each draw (scenarios on that draw's per-draw baseline);
  (ii) series: every series of every pair (model.bseries.series: China / West / relative delay_installed and the rest) with the batch
       China block against the same with the per-draw stand-in (bseries' own fallback, china.simulate draw by draw).
Tolerance: exact (bit for bit, NaN equal to NaN; tests/test_batch_china.py's bar). Writes validation/restructure/b4a/PARITY_ANCHORED.csv
(one row per run and part: draws, leaves, values compared, leaves differing, the largest difference, status).

    python validation/restructure/b4a/parity.py [--seed 1] [--n 200] [--jobs 4]
"""

from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "validation" / "restructure" / "b4a"
REALLOC = ("realloc_none", "realloc_mix", "realloc_floor", "realloc_full")


def _cmp(b, r, path, acc):
    """Walk the per-draw output r against the batch output b (tests.test_batch_china._diff's rule, counted): acc gets
    [leaves, values, differing leaves, largest |difference|, first differing paths, per-draw keys the batch output lacks]. A key
    the batch output lacks is listed (acc[5]), not skipped silently (D-RS-B4A-03 item 6)."""
    if isinstance(r, dict):
        if not isinstance(b, dict):
            acc[2] += 1
            acc[4].append(f"{path}: not a dict")
            return
        for k in r:
            if k == "_runs":
                continue
            if k in b:
                _cmp(b[k], r[k], f"{path}.{k}", acc)
            elif not (r[k] is None or callable(r[k])) and f"{path}.{k}" not in acc[5]:
                acc[5].append(f"{path}.{k}")
        return
    if r is None or callable(r):
        return
    r, b = np.asarray(r), np.asarray(b)
    acc[0] += 1
    acc[1] += r.size
    if b.shape != r.shape:
        acc[2] += 1
        acc[4].append(f"{path}: shape {b.shape} != {r.shape}")
        return
    if r.dtype.kind in "biuf":
        x, y = b.astype(float), r.astype(float)
        same = (x == y) | (np.isnan(x) & np.isnan(y))
        if not same.all():
            acc[2] += 1
            acc[3] = max(acc[3], float(np.nanmax(np.abs(x - y)[~same])) if np.isfinite(np.abs(x - y)[~same]).any() else np.inf)
            acc[4].append(path)
    elif not np.all(b.astype(str) == r.astype(str)):
        acc[2] += 1
        acc[4].append(path)


def _setup(seed, n, fw="anchored"):
    from grid import build as gb
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    P_ = gb.plan(lib, cfg0)
    cs = [c for c in P_["core"] if (c["policy"], c["retal"]) in (gb.HEADLINE, gb.FOLD_PAIR) and len(c["responses"]) == 1 and c["responses"][0] in REALLOC]
    assert len(cs) == 8
    by = {}
    for c in cs:
        by.setdefault(json.dumps(c["cfg_model"], sort_keys=True), []).append(c)
    groups = []
    for grp in by.values():
        allied = {gb._scen(c): c["c_A"] for c in grp}
        retal = {"R0": {}}
        for c in grp:
            retal[c["retal"]] = dict(gb._mi(lib, c["retal"]).c_Z)
        pairs = list(dict.fromkeys((gb._scen(c), c["retal"]) for c in grp))
        cfg = dict(
            cfg0,
            model=dict(cfg0["model"], **grp[0]["cfg_model"], fleet_wear=fw),
            phase2={"headline": pairs[0][0], "allied": allied, "retaliation": retal, "report": {"grid": [list(p) for p in pairs]}},
        )
        groups.append((cfg, allied, pairs, {gb._scen(c): c["combo"] for c in grp}))
    return gb.batch_P(table, cfg0, seed, n), grid, groups


_G: dict = {}


def _init(seed, n, fw="anchored"):
    """A pool worker's own copy of the setup (macOS spawns workers: nothing is inherited); the same inputs, so the same draws."""
    P, grid, groups = _setup(seed, n, fw)
    _G.update(P=P, grid=grid, groups=groups)


def _china_block(args):
    """Draws i0..i1-1: the batch China runs (sliced to the draws) against china.simulate, per run label."""
    gi, i0, i1 = args
    from model import batch, bchina, china

    P, grid, groups = _G["P"], _G["grid"], _G["groups"]
    cfg, allied, _pairs, names = groups[gi]
    Pi = {k: (np.ascontiguousarray(v[i0:i1]) if isinstance(v, np.ndarray) else v) for k, v in P.items()}  # batch.draw's indexing
    Pi["_N"] = i1 - i0
    bb = bchina.simulate(Pi, cfg, grid, full=True)
    sb = {a: bchina.simulate(Pi, cfg, grid, c_A, base=bb, full=True) for a, c_A in allied.items()}
    from tests.test_batch_china import _take

    res = {}
    for i in range(batch.size(Pi)):
        d = batch.draw(Pi, i)
        base = china.simulate(d, cfg, grid)
        acc = res.setdefault("baseline", [0, 0, 0, 0.0, [], []])
        _cmp(_take(bb, i), base, "", acc)
        for a, c_A in allied.items():
            acc = res.setdefault(names[a], [0, 0, 0, 0.0, [], []])
            _cmp(_take(sb[a], i), china.simulate(d, cfg, grid, c_A, base=base), "", acc)
    return gi, res


def main():
    """Run the parity check over all runs and write PARITY_ANCHORED.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--block", type=int, default=25)
    ap.add_argument("--fleet-wear", default="anchored", choices=("anchored", "consistent"))
    a = ap.parse_args()
    from model import batch, bseries

    P, grid, groups = _setup(a.seed, a.n, a.fleet_wear)
    _G.update(P=P, grid=grid, groups=groups)
    N = batch.size(P)
    assert N == a.n
    rows = []
    # (i) the China block, draw by draw
    tasks = [(gi, i0, min(N, i0 + a.block)) for gi in range(len(groups)) for i0 in range(0, N, a.block)]
    with Pool(a.jobs, initializer=_init, initargs=(a.seed, a.n, a.fleet_wear)) as pool:
        done = pool.map(_china_block, tasks)
    tot: dict = {}
    for gi, res in done:
        for k, acc in res.items():
            t = tot.setdefault((gi, k), [0, 0, 0, 0.0, [], []])
            t[0] += acc[0]
            t[1] += acc[1]
            t[2] += acc[2]
            t[3] = max(t[3], acc[3])
            t[4] += acc[4][:5]
            t[5] += [x for x in acc[5] if x not in t[5]]
    for (gi, k), t in sorted(tot.items()):
        rows.append(
            dict(
                part="china_leaves",
                group=gi,
                run=k,
                draws=N,
                leaves=t[0],
                values=t[1],
                leaves_differ=t[2],
                largest_diff=t[3],
                status="exact" if t[2] == 0 else "DIFFERS",
                first_paths="; ".join(t[4][:5]),
                keys_missing_in_batch="; ".join(t[5]),
            )
        )
        print(rows[-1], flush=True)
    # (ii) the series, batch China block against the per-draw stand-in
    orig = bseries._module
    for gi, (cfg, _allied, pairs, names) in enumerate(groups):
        bseries._MODULES.clear()
        ser_b, info_b = bseries.series(P, cfg, grid, pairs)
        bseries._module = lambda name: None if name == "bchina" else orig(name)  # noqa: E731
        try:
            ser_r, info_r = bseries.series(P, cfg, grid, pairs)
        finally:
            bseries._module = orig
        for (sc, rt), s in ser_r.items():
            acc = [0, 0, 0, 0.0, [], []]
            _cmp(ser_b[(sc, rt)], s, "", acc)
            rows.append(
                dict(
                    part="series",
                    group=gi,
                    run=f"{names.get(sc, sc)} ({sc} x {rt})",
                    draws=N,
                    leaves=acc[0],
                    values=acc[1],
                    leaves_differ=acc[2],
                    largest_diff=acc[3],
                    status="exact" if acc[2] == 0 else "DIFFERS",
                    first_paths="; ".join(acc[4][:5]),
                    keys_missing_in_batch="; ".join(acc[5]),
                )
            )
            print(rows[-1], flush=True)
        acc = [0, 0, 0, 0.0, [], []]
        _cmp({c: info_b[c].to_numpy() for c in info_b.columns}, {c: info_r[c].to_numpy() for c in info_r.columns}, "", acc)
        rows.append(
            dict(
                part="series_info",
                group=gi,
                run="info",
                draws=N,
                leaves=acc[0],
                values=acc[1],
                leaves_differ=acc[2],
                largest_diff=acc[3],
                status="exact" if acc[2] == 0 else "DIFFERS",
                first_paths="; ".join(acc[4][:5]),
                keys_missing_in_batch="; ".join(acc[5]),
            )
        )
    d = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / f"PARITY_{a.fleet_wear.upper()}.csv", index=False)
    print(d[["part", "run", "leaves", "values", "leaves_differ", "largest_diff", "status"]].to_string())
    miss = sorted({x for v in d.keys_missing_in_batch.fillna("") for x in v.split("; ") if x})
    print("per-draw keys absent from the batch output (listed, not compared):", miss or "none")
    print("PARITY", "PASS" if (d.leaves_differ == 0).all() else "FAIL", f"({int(d['values'].sum()):,} values)")


if __name__ == "__main__":
    main()
