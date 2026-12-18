"""PX1 (NVIDIA-primary) US levels with p10/p90, for G7's whiskers.

Same computation as validation/restructure/eundo/eundo_effect.py, levels only: pair M x TC, lead slice, configs/toy.yaml,
seeds 1-5 x 2,000 draws, old = west_core.sales.2022-2027 set back to 42e3ce37's params/west_core.csv, new = the worktree's
table. It skips bseries.series (the delay rows), which the levels don't use. Writes nothing in the worktree.

usage (from the worktree root, with PYTHONPATH set to it):
    python <repo>/validation/restructure/figsg/src/eundo_p10p90.py OUTDIR
writes OUTDIR/EUNDO_LEVELS_P10P90.csv (old_/new_ p05 p10 p50 p90 p95 mean per region x quantity x unit, plus a check
against the frozen EUNDO_EFFECT.csv's old_p05/p50/p95) and OUTDIR/eundo_levels_draws.npz (per-draw arrays)."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path.cwd().resolve()
OUT = Path(sys.argv[1]).expanduser().resolve()
assert (ROOT / "configs/toy.yaml").exists(), "run from the worktree root"
assert ROOT not in OUT.parents and OUT != ROOT, "OUTDIR must be outside the worktree"
sys.path.insert(0, str(ROOT))
SEEDS = (1, 2, 3, 4, 5)
N = 2000
BASE = "42e3ce37"
ROWS = [f"west_core.sales.{y}" for y in range(2022, 2028)]
PCT = (5, 10, 50, 90, 95)


def main():
    """Run both tables on the lead slice and write the level percentiles and the per-draw arrays."""
    from model import batch, core, phase2, west_core
    from model.p6out import LEAD, slice_cfg

    OUT.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    new = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    base = pd.read_csv(
        io.StringIO(subprocess.check_output(["git", "show", f"{BASE}:params/west_core.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
    ).set_index("param")
    old = new.copy()
    for p in ROWS:
        old.loc[p, ["value_low", "value_central", "value_high"]] = [base.loc[p, k] for k in ("value_low", "value_central", "value_high")]
    labels = [grid.labels[s] for s in grid.quarter_steps]
    j27 = labels.index("2027Q4")
    lev = {"old": {}, "new": {}}
    for seed in SEEDS:
        for which, table in (("old", old), ("new", new)):
            phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
            names, X = core.sample(table, N, seed, *core.sampling_args(c))
            P = batch.values_batch(table, names, X)
            wc = west_core.simulate_batch(P, c, grid)["west_core"]
            hb = np.broadcast_to(np.asarray(P["west_core.h100e_per_b300e"], dtype=float), (N,))
            for reg in west_core.REGIONS:
                r_ = wc[reg]
                col = j27 if r_["installed"].shape[1] == len(labels) else grid.quarter_steps[j27]
                for k, v in (
                    (f"{reg}|installed_2027Q4|M H100e", r_["installed"][:, col] / 1e6),
                    (f"{reg}|powered_2027Q4|M H100e", r_["powered"][:, col] / 1e6),
                    (f"{reg}|installed_end2026|M H100e", np.asarray(r_["installed_end2026"], dtype=float) / 1e6),
                    (f"{reg}|installed_end2026|M B300e", np.asarray(r_["installed_end2026"], dtype=float) / hb / 1e6),
                ):
                    lev[which].setdefault(k, []).append(np.array(v, dtype=float))
            del P, wc
        print("seed", seed, "done", flush=True)
    ref = pd.read_csv(ROOT / "validation/restructure/eundo/EUNDO_EFFECT.csv")
    ref = ref[ref.side == "level"].set_index(["region", "q", "unit"])
    rows, arrs = [], {}
    for k in lev["new"]:
        reg, what, unit = k.split("|")
        r = dict(pair="M x TC", q=what, side="level", region=reg, unit=unit)
        for which in ("old", "new"):
            v = np.concatenate(lev[which][k])
            arrs[f"{which}|{k}"] = v
            r.update({f"{which}_p{p:02d}": x for p, x in zip(PCT, np.percentile(v, PCT))}, **{f"{which}_mean": v.mean()})
        e = ref.loc[(reg, what, unit)]
        gap = max(abs(r[f"old_p{p:02d}"] / float(e[f"old_p{p:02d}"]) - 1) for p in (5, 50, 95))
        r.update(check_vs_EUNDO_EFFECT_old_p05_p50_p95_max_rel_gap=gap, draws=len(v), seeds="1-5", draws_per_seed=N, old=BASE)
        rows.append(r)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    df = pd.DataFrame(rows).assign(git=sha, worktree=str(ROOT))
    df.to_csv(OUT / "EUNDO_LEVELS_P10P90.csv", index=False, float_format="%.6g")
    np.savez_compressed(OUT / "eundo_levels_draws.npz", **arrs)
    print(df[["region", "q", "unit", "old_p10", "old_p50", "old_p90", "check_vs_EUNDO_EFFECT_old_p05_p50_p95_max_rel_gap"]].to_string(index=False))


if __name__ == "__main__":
    main()
