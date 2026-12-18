"""China h100e and gw levels per draw: run the China block on a block of the shared draws, post-process its
outputs with pipeline.levels.china, and write the per-draw arrays for the grid writer, plus the gate against Q4's stock table.

    python -m pipeline.levels.extract --seed 0 --rows 0 1000 --entries S4281 --out <dir>

Writes to <dir>:
- levels_<seed>_<start>_<stop>.npz: `draw_ids` (N, 2: seed, i), `quarters` (labels), and one array (N, quarters) per
  `<stock>/<entry>/<level>/<line>/<source>` (stock fu: the run's own counted stock, the headline; all: every chip, as phase2.series
  reruns it for the all-chips series; entry `baseline` carries the baseline level only; source `total` for the line's total);
- gate_<seed>_<start>_<stop>.csv: the baseline's installed stock at the model's t=0 (label 2027Q1, the START of 2027Q1, i.e.
  end-2026: conv.N_Z0_quarters is dated end-2026 since D-RS-D1T-01, and step 0's inflow is 2027Q1's) against Q4's end-2026 reading
  (P50 4.14M H100e, P10-P90 3.73-4.59M; Q4-D-001-c1: in China, every chip), and at step 1 (label 2027Q2, the end of 2027Q1: t=0
  plus 2027Q1's additions less a quarter's retirement) against Q4's 2027Q1 reading (P50 4.65M, P10-P90 4.23-5.12M), by reading
  (D-RS-D1-04, D-RS-D1T-01). A level at label L is the stock at the start of L (the end of the quarter before).
The npz carries values only: the by-source arrays' status follows the starting split's grade (ok at C or better, D-RS-D1E-01), in-use by
source is allocated and gw derived (pipeline.levels.china.long_table writes those columns).

Draws: draw (seed, i) is row i of core.sample(table, n, seed) under the config's sampling_args, n = --n-total (the shared index's
2,000 a seed, SPEC section 2); --rows start stop draws that block only (core.sample's rows=, the same values as the whole sample's rows).
The model's outputs are not changed: this reads them (tests/test_levels.py).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.phase2 import specs

from .china import SOURCES, check, china_levels, load_rows

Q4_END2026 = {"p10": 3.73, "p50": 4.14, "p90": 4.59}  # Q4-D-001-c1 / research/Q4/work/stock_derivations.txt (in China, every chip)
Q4_2027Q1 = {"p10": 4.23, "p50": 4.65, "p90": 5.12}


def setup(config: str = "configs/toy.yaml"):
    """The config, its parameter table with overrides, and the quarter grid."""
    cfg = yaml.safe_load(open(config))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def draws(cfg, table, seed: int, start: int, stop: int, n_total: int = 2000):
    """The batch parameter set of draws (seed, start..stop-1) of the shared index, and their ids (N, 2)."""
    dist, common, tri, split, tied, uni, floor = sampling_args(cfg)
    names, X = sample(table, n_total, seed, dist, common, tri, split, tied, uni, rows=(start, stop), cut_floor=floor)
    P = bseries.derived(batch.values_batch(table, names, X), cfg)
    ids = np.column_stack([np.full(stop - start, seed), np.arange(start, stop)])
    return P, ids


def levels_for(P, cfg, grid, entries, ids, rows=None):
    """{stock: {entry: levels}}: the baseline and every entry, under the config's own stock (labelled by its stock_def, first) and the
    other of fu / all beside it. Under stock_def fu_pen (D-PILZ-ALLCOMPUTE-02) the config's own stock is labelled fu_pen, with the
    frontier-usable stock (fu) and every chip beside it. Under stock_def all (the default since D-PILZ-MERGE-ALLCOMPUTE-01) the order is
    all, then fu (the frontier-usable stock at the config's model.fu_threshold, the named sensitivity stock_fu_t2k at T2k)."""
    allied, _, _ = specs(cfg)
    out = {}
    own = cfg["model"].get("stock_def", "all")
    fu_cfg, all_cfg = dict(cfg, model=dict(cfg["model"], stock_def="fu")), dict(cfg, model=dict(cfg["model"], stock_def="all"))
    stocks = [("fu", cfg), ("all", all_cfg)]
    if own == "fu_pen":
        stocks = [("fu_pen", cfg), ("fu", fu_cfg), ("all", all_cfg)]
    elif own == "all":
        stocks = [("all", cfg), ("fu", fu_cfg)]
    for stock, c in stocks:
        base = bseries._china(P, c, grid)
        out[stock] = {"baseline": china_levels(P, c, grid, base, draw_ids=ids, rows=rows)}
        for e in entries:
            out[stock][e] = china_levels(P, c, grid, base, bseries._china(P, c, grid, allied[e], base), draw_ids=ids, rows=rows)
    return out


def arrays(levels: dict, grid) -> dict:
    """Flat per-draw arrays by quarter (the first step of each quarter; added_q is by quarter already)."""
    qs = grid.quarter_steps
    flat = {}
    for stock, ents in levels.items():
        for e, levs in ents.items():
            for lev, lines in levs.items():
                for line, d in lines.items():
                    if line.startswith("_"):
                        continue
                    for src, a in d.items():
                        a = np.asarray(a)
                        flat[f"{stock}/{e}/{lev}/{line}/{src}"] = a if a.shape[1] == len(qs) else a[:, qs]
    return flat


def gate(levels: dict) -> pd.DataFrame:
    """The baseline installed stock in M H100e, by reading, against Q4's table date for date (D-RS-D1T-01): the level at step 0 (label
    2027Q1: the start of 2027Q1, end-2026) against Q4's end-2026, the level at step 1 (label 2027Q2: the end of 2027Q1) against Q4's
    2027Q1."""

    def q(x):
        return dict(zip(("p05", "p10", "p50", "p90", "p95", "mean"), [*np.percentile(x, [5, 10, 50, 90, 95]), float(np.mean(x))]))

    rows = []
    for stock in levels:
        b = levels[stock]["baseline"]["baseline"]["installed"]
        for step, date, ref in ((0, "end-2026 (t=0, label 2027Q1)", "Q4 end-2026"), (1, "end of 2027Q1 (step 1, label 2027Q2)", "Q4 2027Q1")):
            readings = {
                "counted stock (with offshore rented)": b["total"][:, step],
                "in China (less rented abroad)": b["total"][:, step] - b["rented_abroad"][:, step],
                "in China, less the compliant cards (Q4's scope)": b["total"][:, step] - b["rented_abroad"][:, step] - b["compliant"][:, step],
            }
            for name, x in readings.items():
                rows.append({"stock": stock, "date": date, "reading": name, "compared_with": ref, **q(x)})
    df = pd.DataFrame(rows)
    end = df.compared_with == "Q4 end-2026"
    for k in ("p10", "p50", "p90"):
        df[f"q4_{k}"] = np.where(end, Q4_END2026[k], Q4_2027Q1[k])
    df["p50_within_q4_p10_p90"] = (df.p50 >= df.q4_p10) & (df.p50 <= df.q4_p90)
    return df


def main(argv=None):
    """Command line: extract the levels for a block of draws."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/toy.yaml")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rows", type=int, nargs=2, default=(0, 200))
    ap.add_argument("--n-total", type=int, default=2000)
    ap.add_argument("--entries", default="S4281")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cfg, table, grid = setup(a.config)
    P, ids = draws(cfg, table, a.seed, *a.rows, n_total=a.n_total)
    rows = load_rows()
    L = levels_for(P, cfg, grid, [e for e in a.entries.split(",") if e], ids, rows)
    gap = max(check(lv) for ents in L.values() for lv in ents.values())
    # exact (rounding) without a held response's removal; with it, the removed chips' ages are this module's reading, not the run's, so
    # under retire_mode split the parts drift from N_Z by up to about 1e-6 of it (D-RS-D1-02; 300 draws x 24 allied entries: 1.4e-6)
    assert gap < 1e-5, f"sources do not sum to the run's stock: {gap:.3e}"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tag = f"{a.seed}_{a.rows[0]}_{a.rows[1]}"
    labels = np.array([grid.labels[s] for s in grid.quarter_steps])
    np.savez_compressed(out / f"levels_{tag}.npz", draw_ids=ids, quarters=labels, sources=np.array(SOURCES), **arrays(L, grid))
    g = gate(L)
    g.to_csv(out / f"gate_{tag}.csv", index=False)
    print(f"sum check {gap:.2e}")
    print(g.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
