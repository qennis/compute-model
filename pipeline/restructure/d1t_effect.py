"""D-RS-D1T-01: the effect of dating China's starting stock at the model's t=0 (end-2026) instead of the end of 2027Q1.

Old = the six starting-stock rows at their values before (Q4's end-of-2027Q1 readings), new = params/ as committed. The draws are
paired: core.sample maps the same quantile stream through each row's range, so draw (seed, i) is the same draw in both arms but
for the six rows. Writes to validation/restructure/d1t/:
- levels.csv: China's baseline levels (M H100e, p10 / p50 / p90) at labels 2027Q1, 2027Q2, 2027Q4 and 2028Q1 (a level at label L is
  the stock at the start of L), by stock (fu: the counted stock; all: every chip) and reading (counted; Q4's scope: in China, every
  chip, less the compliant cards), old and new;
- gate.csv: pipeline.levels.extract.gate on the new arm (t=0 against Q4's end-2026, step 1 against Q4's 2027Q1) and on the old;
- months.csv: the headline months (China / West / relative delay_installed, q8 / q16 / q28 since the cut) at the phase-6 lead slice
  (p central, defect-limited) for M x TC and M-fold x TCf, old and new, and the paired per-draw difference (p05 / p50 / p95), with the
  share of draws whose sign flips.

Usage: python -m pipeline.restructure.d1t_effect [--seed 1 --n 1000 --gate-n 2000 --block 500]
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "d1t"
OLD = {
    "conv.N_Z0_quarters": ("5", "16", "40"),
    "conv.N_Z0_quarters.in_china": ("7", "12", "22"),
    "conv.fu.N_Z0_quarters.T1k": ("6", "11", "22"),
    "conv.fu.N_Z0_quarters.T2k": ("5", "10", "20"),
    "conv.fu.N_Z0_quarters.T10k": ("4", "8", "15"),
    "conv.fu.N_Z0_quarters.T2k.in_china": ("3", "6", "13"),
}
PAIRS = [("M", "TC"), ("M-fold", "TCf")]
QS = (8, 16, 28)
LABELS = ("2027Q1", "2027Q2", "2027Q4", "2028Q1")


def tables(cfg):
    """The params table as it is (new) and with the old values restored (old)."""
    from model.core import apply_overrides, load_params

    new = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    old = new.copy()
    for k, v in OLD.items():
        old.loc[k, ["value_low", "value_central", "value_high"]] = list(v)
    return {"old": old, "new": new}


def levels_gate(cfg, grid, T, seed, n, block):
    """The levels gate and level summaries for each arm."""
    from pipeline.levels.china import load_rows
    from pipeline.levels.extract import draws, gate, levels_for

    rows = load_rows()
    lev, gates = [], []
    for arm, table in T.items():
        acc: dict = {}
        Ls = []
        for s0 in range(0, n, block):
            P, ids = draws(cfg, table, seed, s0, min(n, s0 + block), n_total=2000)
            L = levels_for(P, cfg, grid, [], ids, rows)
            Ls.append(L)
            for stock in L:
                b = L[stock]["baseline"]["baseline"]["installed"]
                scope = b["total"] - b["rented_abroad"] - b["compliant"]
                for lab in LABELS:
                    j = grid.labels.index(lab)
                    acc.setdefault((stock, "counted", lab), []).append(b["total"][:, j])
                    acc.setdefault((stock, "Q4 scope", lab), []).append(scope[:, j])
        for (stock, reading, lab), xs in acc.items():
            x = np.concatenate(xs)
            p10, p50, p90 = np.percentile(x, [10, 50, 90])
            lev.append(dict(arm=arm, stock=stock, reading=reading, label=lab, p10=p10, p50=p50, p90=p90, n=len(x)))
        # the gate on the whole block set: concatenate the baseline installed arrays the gate reads
        merged = {
            stock: {
                "baseline": {
                    "baseline": {
                        "installed": {
                            k: np.concatenate([L[stock]["baseline"]["baseline"]["installed"][k] for L in Ls])
                            for k in Ls[0][stock]["baseline"]["baseline"]["installed"]
                        }
                    }
                }
            }
            for stock in Ls[0]
        }
        gates.append(gate(merged).assign(arm=arm))
    return pd.DataFrame(lev), pd.concat(gates, ignore_index=True)


def months(cfg, grid, T, seed, n, block):
    """The lead slice's China months for each arm, block by block."""
    from model import batch, bseries, core, phase2
    from model.p6out import LEAD, slice_cfg

    lead = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    acc: dict = {}
    for arm, table in T.items():
        phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
        for s0 in range(0, n, block):
            names, X = core.sample(table, 2000, seed, *core.sampling_args(lead), rows=(s0, min(n, s0 + block)))
            P = batch.values_batch(table, names, X)
            ser, _ = bseries.series(P, lead, grid, PAIRS)
            for al, r in PAIRS:
                s = ser[al, r]
                for side, key in (("china", "delay_china_installed"), ("west", "delay_west_installed"), ("relative", "relative_installed")):
                    acc.setdefault((arm, f"{al} x {r}", side), []).append(s[key][:, list(QS)])
            print(f"months {arm} draws {s0}-{min(n, s0 + block)} done", flush=True)
    rows = []
    for (arm, pair, side), xs in acc.items():
        if arm != "new":
            continue
        new, old = np.concatenate(xs), np.concatenate(acc["old", pair, side])
        for j, q in enumerate(QS):
            d = new[:, j] - old[:, j]
            flip = (np.sign(np.round(new[:, j], 6)) != np.sign(np.round(old[:, j], 6))) & (np.abs(old[:, j]) > 0.01)
            rows.append(
                dict(
                    pair=pair,
                    side=side,
                    q=q,
                    old_p50=np.median(old[:, j]),
                    new_p50=np.median(new[:, j]),
                    old_mean=old[:, j].mean(),
                    new_mean=new[:, j].mean(),
                    diff_p05=np.percentile(d, 5),
                    diff_p50=np.median(d),
                    diff_p95=np.percentile(d, 95),
                    median_move=np.median(new[:, j]) - np.median(old[:, j]),
                    flag_over_0p3=abs(np.median(new[:, j]) - np.median(old[:, j])) > 0.3,
                    share_sign_flip=float(flip.mean()),
                    n=len(d),
                )
            )
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    """Run both arms and write the effect table."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--gate-n", type=int, default=2000)
    ap.add_argument("--block", type=int, default=500)
    ap.add_argument("--skip-months", action="store_true")
    a = ap.parse_args(argv)
    from model.core import make_grid

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    grid = make_grid(cfg["horizon"])
    T = tables(cfg)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    lev, g = levels_gate(cfg, grid, T, a.seed, a.gate_n, a.block)
    lev.assign(seed=a.seed, git=sha).to_csv(OUT / "levels.csv", index=False, float_format="%.6g")
    g.assign(seed=a.seed, git=sha).to_csv(OUT / "gate.csv", index=False, float_format="%.6g")
    with pd.option_context("display.width", 250):
        print(lev.pivot_table(index=["stock", "reading", "label"], columns="arm", values="p50").round(3).to_string())
        print(g[["arm", "stock", "date", "reading", "p10", "p50", "p90", "q4_p50", "p50_within_q4_p10_p90"]].round(3).to_string(index=False))
    if not a.skip_months:
        m = months(cfg, grid, T, a.seed, a.n, a.block)
        m.assign(seed=a.seed, slice="lead (p central, defect)", git=sha).to_csv(OUT / "months.csv", index=False, float_format="%.6g")
        with pd.option_context("display.width", 250):
            print(m.drop(columns=["n"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
