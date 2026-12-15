"""D-RS-C2-14: the effect of making the West core the default on the registered headline pairs.

Old default = the variant west_core_buildout (the build-out block alone); new default = configs/toy.yaml (model.west_core stockflow:
the min of the power and chip-supply paths). Pairs M x TC and M-fold x TCf at the phase-6 lead slice (p central, defect-limited),
installed compute, quarters 8 / 16 / 28 since the cut; China, West and relative (China - West) months, per draw. Draws: 10,000 of
seed 1 (core.sample, the canonical run's streams), in blocks. China is computed under both configurations on the first block and
checked bit for bit (the China block reads none of the core's settings or rows); the rest of the old default's West comes from the
West side alone (bseries.west_delays), as phase2.series computes it.

Writes validation/restructure/c2/default_effect.csv (pair, q, side, old / new p05, p50, p95, mean, share over 1 month).
Usage: python -m pipeline.restructure.west_core_default_effect [--n 10000 --block 2000 --seed 1]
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
PAIRS = [("M", "TC"), ("M-fold", "TCf")]
QS = (8, 16, 28)


def main(argv=None) -> None:
    """Run the headline with the West core off and on and write the effect."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--block", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    from model import batch, bseries, core, phase2
    from model.p6out import LEAD, slice_cfg
    from model.scenarios import variant_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    new = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    old = slice_cfg(dict(variant_cfg(cfg, "west_core_buildout"), phase2=dict(cfg["phase6"])), *LEAD)
    assert new["model"].get("west_core") == "stockflow" and old["model"].get("west_core") == "buildout"
    table = core.apply_overrides(core.load_params(new["params_dir"]), new.get("overrides"))
    grid = core.make_grid(new["horizon"])
    phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    allied, R, _ = phase2.specs(new)
    acc: dict = {}
    china_checked = None
    for start in range(0, a.n, a.block):
        names, X = core.sample(table, a.n, a.seed, *core.sampling_args(new), rows=(start, min(a.n, start + a.block)))  # type: ignore[misc]
        P = batch.values_batch(table, names, X)
        ser, _ = bseries.series(P, new, grid, PAIRS)
        Pd, cstep, cut, K = bseries._prep(P, old, grid)
        pick = bseries._picker(cut, K, list(QS))
        texts = {(r, bool(allied[al].get("sunset", old["model"].get("sunset")))): R[r] for al, r in PAIRS}
        w_old = bseries.west_delays(Pd, old, grid, texts, ("installed",), pick)
        if start == 0:
            ser_old, _ = bseries.series(P, old, grid, PAIRS)
            china_checked = all(np.array_equal(ser[p]["delay_china_installed"], ser_old[p]["delay_china_installed"]) for p in PAIRS)
            assert china_checked, "China's delays differ between the defaults"
            for (al, r), key in zip(PAIRS, texts):
                assert np.array_equal(ser_old[al, r]["delay_west_installed"][:, list(QS)], 3 * w_old[key]["installed"])
        for (al, r), key in zip(PAIRS, texts):
            ch = ser[al, r]["delay_china_installed"][:, list(QS)]
            wn = ser[al, r]["delay_west_installed"][:, list(QS)]
            wo = 3 * w_old[key]["installed"]  # west_delays gives quarters; series months (D-RS-C2-16)
            for nm, x in (
                ("china|old", ch),
                ("china|new", ch),
                ("west|old", wo),
                ("west|new", wn),
                ("relative|old", ch - wo),
                ("relative|new", ser[al, r]["relative_installed"][:, list(QS)]),
            ):
                acc.setdefault((f"{al} x {r}", nm), []).append(x)
        print(f"draws {start}-{start + a.block}: done", flush=True)
    rows = []
    for (pair, nm), xs in acc.items():
        side, which = nm.split("|")
        x = np.concatenate(xs)
        for j, q in enumerate(QS):
            v = x[:, j]
            p05, p50, p95 = np.percentile(v, [5, 50, 95])
            rows.append(
                dict(pair=pair, q=q, side=side, default=which, p05=p05, p50=p50, p95=p95, mean=v.mean(), share_over_1m=float((v > 1 + 1e-9).mean()), n=len(v))
            )
    df = pd.DataFrame(rows)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    wide = df.pivot_table(index=["pair", "q", "side"], columns="default", values=["p05", "p50", "p95", "mean", "share_over_1m"])
    wide.columns = [f"{b}_{c}" for c, b in wide.columns]
    wide = wide.reset_index().assign(china_bit_for_bit_first_block=china_checked, seed=a.seed, git=sha)
    OUT.mkdir(parents=True, exist_ok=True)
    wide.to_csv(OUT / "default_effect.csv", index=False, float_format="%.6g")
    print(wide[["pair", "q", "side", "old_p50", "new_p50", "old_mean", "new_mean", "old_p95", "new_p95"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
