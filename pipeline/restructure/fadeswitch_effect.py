"""The effect table (D-RS-FADE-SW-01 item 3) of the post-freeze fade switch, pooled over seeds.

pipeline.restructure.pt_headline's slice, pair, outputs and columns (lead slice, M x TC, installed compute, configs/toy.yaml; China,
West and relative delay in months at quarters 8 / 16 / 28), but pooled over several seeds (seeds 1-5 x 2,000 draws, the grid's draws)
and with the per-draw outputs saved, so that the old arm can be checked draw by draw against a run of the frozen commit:

  python -m pipeline.restructure.fadeswitch_effect --old-model fade_form=continuous --save DIR      # this tree: old and new arms
  python -m pipeline.restructure.fadeswitch_effect --arms new --save DIR                            # a copy of 42e3ce37: its default

Old arm = the current table and config with the --old-model flags; new arm = the current config. Each seed draws its own sample
(core.sample(table, n, seed)), the same in both arms. Writes the pooled table to --out (pt_headline's columns plus `seeds`), and with
--save one npz per seed and arm (per-draw outputs; scratch only, never committed).
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
PAIR = ("M", "TC")
QS = (8, 16, 28)


def run_arm(c, table, n, seed):
    """The lead slice's months for one arm's params and model flags."""
    from model import batch, bseries, core, phase2

    grid = core.make_grid(c["horizon"])
    phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    names, X = core.sample(table, n, seed, *core.sampling_args(c))
    P = batch.values_batch(table, names, X)
    s = bseries.series(P, c, grid, [PAIR])[0][PAIR]
    return {"china": s["delay_china_installed"][:, list(QS)], "west": s["delay_west_installed"][:, list(QS)], "relative": s["relative_installed"][:, list(QS)]}


def main(argv=None) -> None:
    """Run both arms over the seeds and write the pooled effect table."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--old-model", action="append", default=[], help="key=value: a model flag for the old arm")
    ap.add_argument("--arms", default="old,new")
    ap.add_argument("--save", default="", help="directory for per-draw npz files (scratch)")
    ap.add_argument("--out", default="", help="the pooled CSV (needs both arms)")
    a = ap.parse_args(argv)
    from model import core
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"]) if isinstance(cfg["params_dir"], str) else [str(ROOT / d) for d in cfg["params_dir"]]
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    cold = dict(c, model=dict(c["model"]))
    for spec in a.old_model:
        k, v = spec.split("=", 1)
        if k not in cold["model"]:
            raise SystemExit(f"model.{k} is not in the config")
        cold["model"][k] = yaml.safe_load(v)
    cfgs = {"old": cold, "new": c}
    arms = a.arms.split(",")
    seeds = [int(s) for s in a.seeds.split(",")]
    out = {w: {s: [] for s in ("china", "west", "relative")} for w in arms}
    for seed in seeds:
        for w in arms:
            r = run_arm(cfgs[w], table, a.n, seed)
            if a.save:
                Path(a.save).mkdir(parents=True, exist_ok=True)
                np.savez(Path(a.save) / f"{w}_s{seed}.npz", **r)
            for side in r:
                out[w][side].append(r[side])
            print(f"seed {seed} arm {w} done", flush=True)
    if not a.out or arms != ["old", "new"]:
        return
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    rows = []
    for side in ("china", "west", "relative"):
        for j, q in enumerate(QS):
            r = dict(pair=f"{PAIR[0]} x {PAIR[1]}", q=q, side=side)
            v = {w: np.concatenate(out[w][side])[:, j] for w in arms}
            for w in arms:
                p05, p50, p95 = np.percentile(v[w], [5, 50, 95])
                r.update({f"{w}_p05": p05, f"{w}_p50": p50, f"{w}_p95": p95, f"{w}_mean": v[w].mean()})
            d = v["new"] - v["old"]
            r.update(paired_diff_p50=float(np.median(d)), paired_diff_p05=float(np.percentile(d, 5)), paired_diff_p95=float(np.percentile(d, 95)))
            rows.append(r)
    changed = "; ".join(f"model.{s.split('=', 1)[0]}: {s.split('=', 1)[1]} (old arm) -> {c['model'][s.split('=', 1)[0]]} (new arm)" for s in a.old_model)
    df = pd.DataFrame(rows).assign(changed=changed, seeds=a.seeds.replace(",", " "), draws=a.n, git=sha + ("+wt" if dirty else ""))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out, index=False, float_format="%.6g")
    print(df[["q", "side", "old_p50", "new_p50", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
