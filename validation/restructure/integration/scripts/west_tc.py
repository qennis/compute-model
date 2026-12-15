"""West delay (installed) for M|TC at the lead slice on the current tree's configs/toy.yaml, vs the canonical p5_draws."""

import sys
import numpy as np
import pandas as pd
import yaml
from model import p6out, phase2
from model.core import apply_overrides, load_params, make_grid


def main():
    """Compare the West installed delay for M|TC with the canonical p5_draws."""
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    if len(sys.argv) > 2 and sys.argv[2] == "gate0old":
        pass
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    if "gate0old" in sys.argv:
        table.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    grid = make_grid(cfg["horizon"])
    c = p6out.slice_cfg(cfg, *p6out.LEAD)
    pc = dict(c["phase6"], report={"west": [["M", "TC"]]})
    c = dict(c, phase2=pc)
    params, X, stack, info = phase2.ensemble(table, c, grid, keep=[f"delay_west_{phase2.HEAD}"])
    x = stack["M", "TC"][f"delay_west_{phase2.HEAD}"]
    can = pd.read_csv(sys.argv[1], float_precision="round_trip")
    cols = [f"M|TC|delay_west_installed|{q}" for q in (4, 8, 12, 16, 20, 24, 28)]
    y = can[cols].to_numpy()
    xx = x[:, [4, 8, 12, 16, 20, 24, 28]]
    print("draws", len(xx), "differing", int((np.abs(xx - y) > 0).any(axis=1).sum()), "max", np.abs(xx - y).max())


if __name__ == "__main__":
    main()
