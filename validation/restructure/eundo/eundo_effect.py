"""D-RS-EUNDO-01: effect of the E undo against the frozen grid's table (42e3ce37 = grid-20261207-8904cb49's inputs).

pipeline/restructure/pt_headline.py's computation (lead slice, pair M x TC, configs/toy.yaml, core.sample per seed, bseries delays
china / west / relative at q8 / q16 / q28, the West core's levels), pooled over seeds 1-5 x 2,000 draws (10,000 paired draws). Old =
this worktree's table with west_core.sales.2022-2027 set back to 42e3ce37's params/west_core.csv; new = this worktree's table.
--check-seed1: also runs pt_headline.main for seed 1 x 2,000 (outdir eundo, tag eundo_pt_seed1) so the pooled code's seed-1 slice can
be compared with the registered tool's output. Writes validation/restructure/eundo/EUNDO_EFFECT.csv. Run from the worktree root."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
QS = (8, 16, 28)
PAIR = ("M", "TC")
SEEDS = (1, 2, 3, 4, 5)
N = 2000
BASE = "42e3ce37"
ROWS = [f"west_core.sales.{y}" for y in range(2022, 2028)]


def main():
    """Compare old and new tables on the pooled draws and write EUNDO_EFFECT.csv."""
    from model import batch, bseries, core, phase2, west_core
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    new = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    base = pd.read_csv(
        io.StringIO(subprocess.check_output(["git", "show", f"{BASE}:params/west_core.csv"], cwd=ROOT).decode()), dtype=str, keep_default_na=False
    ).set_index("param")
    old = new.copy()
    changed = []
    for p in ROWS:
        ov = [base.loc[p, k] for k in ("value_low", "value_central", "value_high")]
        changed.append(f"{p}: {'|'.join(ov)} -> {'|'.join(new.loc[p, ['value_low', 'value_central', 'value_high']].fillna('').astype(str))}")
        old.loc[p, ["value_low", "value_central", "value_high"]] = ov
    labels = [grid.labels[s] for s in grid.quarter_steps]
    j27 = labels.index("2027Q4")
    out = {"old": {k: [] for k in ("china", "west", "relative")}, "new": {k: [] for k in ("china", "west", "relative")}}
    lev = {"old": {}, "new": {}}
    for seed in SEEDS:
        for which, table in (("old", old), ("new", new)):
            phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
            names, X = core.sample(table, N, seed, *core.sampling_args(c))
            P = batch.values_batch(table, names, X)
            ser, _ = bseries.series(P, c, grid, [PAIR])
            s = ser[PAIR]
            out[which]["china"].append(s["delay_china_installed"][:, list(QS)])
            out[which]["west"].append(s["delay_west_installed"][:, list(QS)])
            out[which]["relative"].append(s["relative_installed"][:, list(QS)])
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
                    lev[which].setdefault(k, []).append(v)
            del P, ser, wc
        print("seed", seed, "done", flush=True)
    rows = []
    for side in ("china", "west", "relative"):
        o, n_ = np.vstack(out["old"][side]), np.vstack(out["new"][side])
        for j, q in enumerate(QS):
            r = dict(pair="M x TC", q=q, side=side)
            for which, v in (("old", o[:, j]), ("new", n_[:, j])):
                p05, p50, p95 = np.percentile(v, [5, 50, 95])
                r.update({f"{which}_p05": p05, f"{which}_p50": p50, f"{which}_p95": p95, f"{which}_mean": v.mean()})
            d = n_[:, j] - o[:, j]
            r.update(
                paired_diff_p50=float(np.median(d)),
                paired_diff_p05=float(np.percentile(d, 5)),
                paired_diff_p95=float(np.percentile(d, 95)),
                share_draws_changed=float((np.abs(d) > 1e-9).mean()),
            )
            rows.append(r)
    for k in lev["new"]:
        reg, what, unit = k.split("|")
        o, n_ = np.concatenate(lev["old"][k]), np.concatenate(lev["new"][k])
        r = dict(pair="M x TC", q=what, side="level", region=reg, unit=unit)
        for which, v in (("old", o), ("new", n_)):
            p05, p50, p95 = np.percentile(v, [5, 50, 95])
            r.update({f"{which}_p05": p05, f"{which}_p50": p50, f"{which}_p95": p95, f"{which}_mean": v.mean()})
        d = n_ / o - 1
        r.update(
            paired_diff_p50=float(np.median(d)), paired_diff_p05=float(np.percentile(d, 5)), paired_diff_p95=float(np.percentile(d, 95)), paired_unit="relative"
        )
        rows.append(r)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    df = pd.DataFrame(rows).assign(changed="; ".join(changed), old=BASE, seeds="1-5", draws_per_seed=N, git=sha + ("+wt" if dirty else ""))
    df.to_csv(ROOT / "validation/restructure/eundo/EUNDO_EFFECT.csv", index=False, float_format="%.6g")
    print(df[["q", "side", "region", "old_p50", "new_p50", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95"]].round(4).to_string(index=False))
    for side in ("china", "west", "relative"):  # the seed-1 slice, for comparison with pt_headline's own seed-1 output
        o1, n1 = out["old"][side][0], out["new"][side][0]
        print(
            "seed1",
            side,
            [
                (q, round(float(np.median(o1[:, j])), 6), round(float(np.median(n1[:, j])), 6), round(float(np.median(n1[:, j] - o1[:, j])), 6))
                for j, q in enumerate(QS)
            ],
        )
    if "--check-seed1" in sys.argv:
        from pipeline.restructure import pt_headline

        pt_headline.main(
            ["--tag", "eundo_pt_seed1", "--outdir", "eundo", "--n", str(N), "--seed", "1"]
            + [f"--old={p}={'|'.join(base.loc[p, k] for k in ('value_low', 'value_central', 'value_high'))}" for p in ROWS]
        )


if __name__ == "__main__":
    main()
