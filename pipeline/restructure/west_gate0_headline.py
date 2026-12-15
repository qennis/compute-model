"""Deviation D-RS-C2-G0: the registered headline before and after west.gate0's high end widens (0.20 -> 0.34).

The registered headline: run p6-26d4113353cf, lead slice (p central, defect-limited operating point), pair M x TC, 1,000 draws of
seed 1, months at q16 (and the other claim quarters). Before: phase2's batch series for the pair on the run's draws on this code
(both sides), beside the run's own headline_grid6.csv quantiles (its per-draw file p5_draws.csv predates the run's table and is not
used). After: the West recomputed on the same draws with gate0 on the new range (core.sample: each row its own stream, so only
gate0's draws move, at their own quantiles) (west.gate0 is a West row: China's delays do not read it, so they are the run's;
relative = China - West per draw, as phase2.series takes it).

Usage: python -m pipeline.restructure.west_gate0_headline --run <runs/p6-26d4113353cf> [--old 0.08 0.13 0.2] [--new 0.08 0.13 0.34]
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "c2"
QS = (4, 8, 12, 16, 20, 24, 28)


def _sample(table, cfg, n, seed):
    from model import batch, core, phase2

    phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    names, X = core.sample(table, n, seed, *core.sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _table(cfg, vals):
    from model import core

    table = core.apply_overrides(core.load_params(cfg["params_dir"]), cfg.get("overrides"))
    table.loc["west.gate0", ["value_low", "value_central", "value_high"]] = [f"{v:g}" for v in vals]
    return table


def main(argv=None) -> None:
    """Run the headline with the old and new west.gate0 range and write the table."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--old", type=float, nargs=3, default=[0.08, 0.13, 0.2])
    ap.add_argument("--new", type=float, nargs=3, default=[0.08, 0.13, 0.34])
    a = ap.parse_args(argv)
    from model import bseries, core, phase2
    from model.p6out import LEAD, slice_cfg

    run = Path(a.run)
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    from model.scenarios import variant_cfg

    cfg = variant_cfg(cfg, "west_core_buildout")  # the build-out rows (before / after); the core's row uses west_core.config (D-RS-C2-14)
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    n, seed = int(c["stochastic"]["draws"]), int(c["stochastic"]["seed"])
    grid = core.make_grid(c["horizon"])
    # before: the pair through phase2's batch series on the run's draws (both sides), as the run computes it
    P0 = _sample(_table(c, a.old), c, n, seed)
    ser, _ = bseries.series(P0, c, grid, [("M", "TC")])
    ks = [q for q in QS]
    china = ser["M", "TC"]["delay_china_installed"][:, ks]
    west0 = ser["M", "TC"]["delay_west_installed"][:, ks]
    rel0 = ser["M", "TC"]["relative_installed"][:, ks]
    # after: the West on the same draws with gate0's draw on the new range (each row its own stream: only gate0 moves)
    P1 = _sample(_table(c, a.new), c, n, seed)
    moved = [k for k in P0 if isinstance(P0[k], np.ndarray) and not np.array_equal(P0[k], P1[k])]
    assert moved == ["west.gate0"], moved
    Pd, cstep, cut, K = bseries._prep(P1, c, grid)
    _, R, _ = phase2.specs(c)
    west1 = (
        bseries.west_delays(Pd, c, grid, {("TC", False): R["TC"]}, ("installed",), bseries._picker(cut, K, ks))[("TC", False)]["installed"] * 3
    )  # quarters -> months (D-RS-C2-16)
    # after, under the West core (model.west_core: stockflow, west_core_paths min, D-RS-C2-09): same draws, the core's rows added
    from model import west_core

    cc = west_core.config(c)
    t2 = core.apply_overrides(core.load_params(cc["params_dir"]), cc.get("overrides"))
    t2.loc["west.gate0", ["value_low", "value_central", "value_high"]] = [f"{v:g}" for v in a.new]
    P2 = _sample(t2, cc, n, seed)
    assert all(np.array_equal(P1[k], P2[k]) for k in P1 if isinstance(P1[k], np.ndarray))
    Pd2, _, cut2, K2 = bseries._prep(P2, cc, grid)
    west2 = bseries.west_delays(Pd2, cc, grid, {("TC", False): R["TC"]}, ("installed",), bseries._picker(cut2, K2, ks))[("TC", False)]["installed"] * 3
    reg = pd.read_csv(run / "headline_grid6.csv")
    reg = (
        reg[
            (reg.regime == "hold") & (reg.policy == "none") & (reg.allied == "M") & (reg.retaliation == "TC") & (reg.p == "central") & (reg.smic_op == "defect")
        ]
        .drop_duplicates(["series", "q_since_cut"])
        .set_index(["series", "q_since_cut"])
    )
    rows = []
    for tag, west, rel in (("before", west0, rel0), ("after", west1, china - west1), ("after, West core min", west2, china - west2)):
        for j, q in enumerate(QS):
            for side, x, sname in (
                ("china", china[:, j], "delay_china_installed"),
                ("west", west[:, j], "delay_west_installed"),
                ("relative", rel[:, j], "relative_installed"),
            ):
                p05, p50, p95 = np.percentile(x, [5, 50, 95])
                r = reg.loc[(sname, q)] if (sname, q) in reg.index else None
                rows.append(
                    dict(
                        gate0=tag,
                        gate0_range="|".join(f"{v:g}" for v in (a.old if tag == "before" else a.new)),
                        side=side,
                        q=q,
                        p05=p05,
                        p50=p50,
                        p95=p95,
                        mean=x.mean(),
                        share_over_1m=float((x > 1 + 1e-9).mean()),
                        n=len(x),
                        registered_p05=None if r is None else r.p05,
                        registered_p50=None if r is None else r.p50,
                        registered_p95=None if r is None else r.p95,
                    )
                )
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    df = pd.DataFrame(rows).assign(run=run.name, pair="M x TC", slice="p central / defect (hold, none)", git=sha)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "gate0_headline.csv", index=False, float_format="%.6g")
    print(
        df[df.q == 16][["gate0", "side", "p05", "p50", "p95", "mean", "share_over_1m", "registered_p05", "registered_p50", "registered_p95"]].to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()
