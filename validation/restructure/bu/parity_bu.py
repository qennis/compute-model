"""D-RS-BU-01 item 4: parity of model.bu_calib reported, the three engines, on the grid's draw index.

On grid.build.setup / batch_P (seed 1, the lead slice, policy_run.set_cut_high as the grid does), the registered pairs
(match_s4281 + retal_tc, match_fold + retal_tcf) x realloc_none / mix / floor / full (validation/restructure/b4a/parity.py's _setup),
model.fleet_wear <fw> with model.bu_calib <mode>:
  (i)   kernel: bchina.simulate with the numba kernel against bchina's numpy path (full=True; the baseline and the 8 scenarios), every leaf;
  (ii)  scalar: the kernel's output against china.simulate draw by draw (not for by_group, which china.simulate refuses);
  (iii) identity: a scenario with no measures (c_A {}) on the baseline wears exactly as the baseline (wear_util, every group and step).
Tolerance exact (NaN equal to NaN). Writes validation/restructure/bu/PARITY_BU_<fw>_<mode>.csv.

    python validation/restructure/bu/parity_bu.py [--fleet-wear consistent] [--bu-calib reported] [--n 200] [--scalar-n 200]
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "validation" / "restructure" / "bu"
_spec = importlib.util.spec_from_file_location("b4a_parity", ROOT / "validation/restructure/b4a/parity.py")
b4a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4a)


def _acc():
    return [0, 0, 0, 0.0, [], []]


def _row(part, gi, run, n, acc):
    return dict(
        part=part,
        group=gi,
        run=run,
        draws=n,
        leaves=acc[0],
        values=acc[1],
        leaves_differ=acc[2],
        largest_diff=acc[3],
        status="exact" if acc[2] == 0 else "DIFFERS",
        first_paths="; ".join(acc[4][:5]),
        keys_missing="; ".join(acc[5][:5]),
    )


def main():
    """Run the kernel, scalar and identity checks and write PARITY_BU_<fw>_<mode>.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--scalar-n", type=int, default=200)
    ap.add_argument("--fleet-wear", default="consistent", choices=("consistent", "anchored", "shared", "by_group"))
    ap.add_argument("--bu-calib", default="reported", choices=("reported", "reported_group", "off"))
    a = ap.parse_args()
    from model import batch, bchina, china
    from model import bchina_jit as jit
    from tests.test_batch_china import _take

    P, grid, groups = b4a._setup(a.seed, a.n, a.fleet_wear)
    rows = []
    for gi, (cfg, allied, _pairs, names) in enumerate(groups):
        cfg["model"]["bu_calib"] = a.bu_calib
        runs = {}
        for eng in ("kernel", "numpy"):
            jit.ON = eng == "kernel"
            bb = bchina.simulate(P, cfg, grid, full=True)
            sb = {a_: bchina.simulate(P, cfg, grid, c_A, base=bb, full=True) for a_, c_A in allied.items()}
            sb["_noshock"] = bchina.simulate(P, cfg, grid, {}, base=bb, full=True)
            runs[eng] = (bb, sb)
        jit.ON = True
        kb, ks = runs["kernel"]
        nb, ns = runs["numpy"]
        acc = _acc()
        b4a._cmp(kb, nb, "", acc)
        rows.append(_row("kernel_vs_numpy", gi, "baseline", a.n, acc))
        for k in ks:
            acc = _acc()
            b4a._cmp(ks[k], ns[k], "", acc)
            rows.append(_row("kernel_vs_numpy", gi, names.get(k, k), a.n, acc))
        acc = _acc()  # (iii) the no-shock identity
        b4a._cmp(kb["wear_util"], ks["_noshock"]["wear_util"], "wear_util", acc)
        rows.append(_row("noshock_identity", gi, "wear_util", a.n, acc))
        print(*rows[-len(ks) - 2 :], sep="\n", flush=True)
        if a.fleet_wear != "by_group" and a.scalar_n:
            res = {}
            for i in range(min(a.scalar_n, a.n)):
                d = batch.draw(P, i)
                base = china.simulate(d, cfg, grid)
                b4a._cmp(_take(kb, i), base, "", res.setdefault("baseline", _acc()))
                for a_, c_A in allied.items():
                    b4a._cmp(_take(ks[a_], i), china.simulate(d, cfg, grid, c_A, base=base), "", res.setdefault(names[a_], _acc()))
            for k, acc in res.items():
                rows.append(_row("kernel_vs_china.simulate", gi, k, min(a.scalar_n, a.n), acc))
                print(rows[-1], flush=True)
        runs = None
    d = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / f"PARITY_BU_{a.fleet_wear}_{a.bu_calib}.csv", index=False)
    print(d[["part", "group", "run", "leaves", "values", "leaves_differ", "largest_diff", "status"]].to_string())
    print("PARITY", "PASS" if (d.leaves_differ == 0).all() else "FAIL", f"({int(d['values'].sum()):,} values)")


if __name__ == "__main__":
    main()
