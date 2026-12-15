"""The scenario-name path (configs/toy.yaml, lead slice, canonical draws seed 1 n 1000) vs the canonical per-draw table.
usage: canon_pairs.py <p5_draws.csv> <out.csv> A|R ..."""

import sys
import numpy as np
import pandas as pd
import yaml


def main():
    """Compare the scenario-name path with the canonical per-draw table for the given pairs."""
    from model import p6out, phase2
    from model.core import apply_overrides, load_params, make_grid

    p5, out, pairs = sys.argv[1], sys.argv[2], [tuple(p.split("|")) for p in sys.argv[3:]]
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    grid = make_grid(cfg["horizon"])
    c = p6out.slice_cfg(cfg, *p6out.LEAD)
    c = dict(c, phase2=dict(c["phase6"], report={"west": [list(p) for p in pairs]}))
    keep = [f"delay_china_{phase2.HEAD}", f"delay_west_{phase2.HEAD}", f"relative_{phase2.HEAD}"]
    params, X, stack, info = phase2.ensemble(table, c, grid, keep=keep)
    can = pd.read_csv(p5, float_precision="round_trip")
    rows = []
    for a, r in pairs:
        for s in keep:
            cols = [f"{a}|{r}|{s}|{q}" for q in (4, 8, 12, 16, 20, 24, 28)]
            if not all(col in can for col in cols) or (a, r) not in stack:
                rows.append(dict(pair=f"{a}|{r}", series=s, note="not in both"))
                continue
            x = stack[a, r][s][:, [4, 8, 12, 16, 20, 24, 28]]
            y = can[cols].to_numpy()
            d = np.abs(x - y)
            rows.append(
                dict(
                    pair=f"{a}|{r}",
                    series=s,
                    draws=len(x),
                    bit_for_bit=bool(np.array_equal(x, y)),
                    draws_differing=int((d > 0).any(axis=1).sum()),
                    max_abs_diff=float(d.max()),
                    p50_q16_today=float(np.median(x[:, 3])),
                    p50_q16_canon=float(np.median(y[:, 3])),
                )
            )
    df = pd.DataFrame(rows)
    df.to_csv(out, index=False)
    print(df.to_string())


if __name__ == "__main__":
    main()
