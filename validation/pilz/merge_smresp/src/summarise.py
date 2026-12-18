"""PILZ-MERGE lane smresp: RESULTS.csv from run_smresp.py's DRAWS.csv (world run, and the fab check run).

Usage (worktree root): python validation/pilz/merge_smresp/src/summarise.py --world DIR --fab DIR --out validation/pilz/merge_smresp
Quantiles 5th / 50th / 95th per draw; differences paired per draw (never median minus median)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = {
    "delay_ndaa_2028": ("end-2028Q4", "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)"),
    "delay_ndaa_2030": ("end-2030Q4", "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)"),
    "delay_q16": ("cut + 16 q", "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)"),
    "delay_q28": ("cut + 28 q", "China installed delay, FY27 NDAA package (ndaa_fy27_final, R0)"),
}
UNIT = "months behind China's no-new-controls path (frontier-usable installed)"


def rows(d, anchor, meta):
    out = []
    src = f"pilz-merge-smresp seeds {'-'.join(map(str, meta['seeds']))} x {meta['n']} at {meta['git_head']}{' (tree dirty)' if meta['tree_dirty'] else ''}"
    for k, (date, q) in KEYS.items():
        series = {v: d[f"{k}_{v}"] for v in ("share", "replace", "off")}
        series["diff_replace_minus_share"] = d[f"{k}_replace"] - d[f"{k}_share"]
        series["response_share_minus_off"] = d[f"{k}_share"] - d[f"{k}_off"]
        series["response_replace_minus_off"] = d[f"{k}_replace"] - d[f"{k}_off"]
        for v, x in series.items():
            x = np.asarray(x, float)
            p = np.percentile(x, [5, 50, 95])
            note = "paired per draw" if "minus" in v else ""
            if v == "diff_replace_minus_share":
                note += f"; mean {x.mean():.3f}, max {x.max():.2f}, min {x.min():.2f}, share of draws moved {(np.abs(x) > 1e-9).mean():.3f}"
            out.append(dict(key=k, quantity=q, anchor=anchor, variant=v, date=date, unit=UNIT, p05=p[0], p50=p[1], p95=p[2], mean=x.mean(),
                            n_draws=len(x), run=src, note=note))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--fab", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    R = []
    for anchor, dd in (("world", a.world), ("fab", a.fab)):
        d = pd.read_csv(Path(dd) / "DRAWS.csv")
        meta = json.loads((Path(dd) / "meta.json").read_text())
        R += rows(d, anchor, meta)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    pd.DataFrame(R).to_csv(Path(a.out) / "RESULTS.csv", index=False)


if __name__ == "__main__":
    main()
