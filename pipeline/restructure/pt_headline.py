"""The registered headline (D-RS-PT-01 item 5) old vs new for parameters re-rated by primary-source tracing.

Lead slice (p central, defect-limited operating point), pair M x TC, installed compute, configs/toy.yaml (the West core, model.west_core
stockflow, is the default), seed 1 x 1,000 draws (core.sample: each row its own stream, so only the changed rows' draws move). Old =
the current parameter table with the named rows set back to their values before (--old param=low|central|high, as many as needed); new
= the current table. China, West and relative (China - West) delay in months at quarters 8 / 16 / 28, per draw; p05 / p50 / p95 / mean.

Levels (D-RS-PT-04): the baseline West core (model.west_core.simulate_batch, same draws) per region (us, west): installed and powered
H100e at 2027Q4 and installed at end-2026 (M H100e), and the end-2026 stock in B300e (installed_end2026 / h100e_per_b300e, the CTS
comparison's unit); rows with side = "level". The git column is the commit the run started from, marked "+wt" when the working
tree held uncommitted changes (the values then land in the next commit).

Writes validation/restructure/pt/<tag>.csv (--outdir px: validation/restructure/px/). Usage:
  python -m pipeline.restructure.pt_headline --tag west --old "west_core.h100e_per_b300e=|2.5|" --old "west_core.sales_scale=0.6875|1|1.3125"
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "pt"
PAIR = ("M", "TC")
QS = (8, 16, 28)


def main(argv=None) -> None:
    """Run the headline with the old and new values, paired, and write the table."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--old", action="append", default=[], help="param=low|central|high (the values before)")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--outdir", default="pt", help="validation/restructure/<outdir> (lane PX: px)")
    ap.add_argument(
        "--old-model",
        action="append",
        default=[],
        help="key=value: a model flag for the old arm (a code change behind a flag, D-RS-F1R-01); the same table and draws in both arms",
    )
    ap.add_argument("--new-model", action="append", default=[], help="key=value: a model flag for the new arm (default: the config's)")
    a = ap.parse_args(argv)
    from model import batch, bseries, core, phase2
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    new = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    old = new.copy()
    changed = []
    for spec in a.old:
        p, vals = spec.split("=", 1)
        lo, mid, hi = vals.split("|")
        if p not in old.index:
            raise SystemExit(f"{p} is not in the parameter table")
        changed.append((p, "|".join(new.loc[p, ["value_low", "value_central", "value_high"]].fillna("").astype(str)), vals))
        old.loc[p, ["value_low", "value_central", "value_high"]] = [lo, mid, hi]

    def with_model(specs, arm):
        if not specs:
            return c
        cm = dict(c, model=dict(c["model"]))
        for spec in specs:
            k, v = spec.split("=", 1)
            if k not in cm["model"]:
                raise SystemExit(f"model.{k} is not in the config")
            cm["model"][k] = yaml.safe_load(v)
            changed.append((f"model.{k}", str(c["model"][k]), str(v)) if arm == "old" else (f"model.{k}", str(v), str(c["model"][k])))
        return cm

    n_changed = len(changed)
    cfgs = {"old": with_model(a.old_model, "old"), "new": with_model(a.new_model, "new")}
    # one entry per model key, old arm -> new arm (D-RS-F1R-01c, F1R-C18): a key set in both arms reads once
    arms = {}
    for k, _newv, _oldv in changed[n_changed:]:
        arms.setdefault(k, [None, None])
    for k in arms:
        key = k.split(".", 1)[1]
        arms[k] = [str(cfgs["old"]["model"][key]), str(cfgs["new"]["model"][key])]
    changed[n_changed:] = [(k, nv, ov) for k, (ov, nv) in arms.items()]
    out, lev = {}, {}
    from model import west_core

    labels = [grid.labels[s] for s in grid.quarter_steps]
    j27 = labels.index("2027Q4")
    for which, table in (("old", old), ("new", new)):
        phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
        names, X = core.sample(table, a.n, a.seed, *core.sampling_args(cfgs[which]))
        P = batch.values_batch(table, names, X)
        ser, _ = bseries.series(P, cfgs[which], grid, [PAIR])
        s = ser[PAIR]
        out[which] = {
            "china": s["delay_china_installed"][:, list(QS)],
            "west": s["delay_west_installed"][:, list(QS)],
            "relative": s["relative_installed"][:, list(QS)],
        }
        wc = west_core.simulate_batch(P, cfgs[which], grid)["west_core"]
        hb = np.broadcast_to(np.asarray(P["west_core.h100e_per_b300e"], dtype=float), (a.n,))
        d = {}
        for reg in west_core.REGIONS:
            r_ = wc[reg]
            col = j27 if r_["installed"].shape[1] == len(labels) else grid.quarter_steps[j27]
            d[f"{reg}|installed_2027Q4|M H100e"] = r_["installed"][:, col] / 1e6
            d[f"{reg}|powered_2027Q4|M H100e"] = r_["powered"][:, col] / 1e6
            d[f"{reg}|installed_end2026|M H100e"] = np.asarray(r_["installed_end2026"], dtype=float) / 1e6
            d[f"{reg}|installed_end2026|M B300e"] = np.asarray(r_["installed_end2026"], dtype=float) / hb / 1e6
        lev[which] = d
    rows = []
    for side in ("china", "west", "relative"):
        for j, q in enumerate(QS):
            r = dict(pair=f"{PAIR[0]} x {PAIR[1]}", q=q, side=side)
            for which in ("old", "new"):
                v = out[which][side][:, j]
                p05, p50, p95 = np.percentile(v, [5, 50, 95])
                r.update({f"{which}_p05": p05, f"{which}_p50": p50, f"{which}_p95": p95, f"{which}_mean": v.mean()})
            d = out["new"][side][:, j] - out["old"][side][:, j]
            r.update(paired_diff_p50=float(np.median(d)), paired_diff_p05=float(np.percentile(d, 5)), paired_diff_p95=float(np.percentile(d, 95)))
            rows.append(r)
    for k in lev["new"]:
        reg, what, unit = k.split("|")
        r = dict(pair=f"{PAIR[0]} x {PAIR[1]}", q=what, side="level", region=reg, unit=unit)
        for which in ("old", "new"):
            v = lev[which][k]
            p05, p50, p95 = np.percentile(v, [5, 50, 95])
            r.update({f"{which}_p05": p05, f"{which}_p50": p50, f"{which}_p95": p95, f"{which}_mean": v.mean()})
        d = lev["new"][k] / lev["old"][k] - 1
        r.update(
            paired_diff_p50=float(np.median(d)), paired_diff_p05=float(np.percentile(d, 5)), paired_diff_p95=float(np.percentile(d, 95)), paired_unit="relative"
        )
        rows.append(r)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    sha += "+wt" if dirty else ""
    df = pd.DataFrame(rows).assign(changed="; ".join(f"{p}: {o} -> {n}" for p, n, o in changed), seed=a.seed, draws=a.n, git=sha)
    out_dir = OUT.parent / a.outdir
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / f"{a.tag}.csv", index=False, float_format="%.6g")
    print(
        df[["q", "side", "old_p50", "new_p50", "old_mean", "new_mean", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95"]].round(4).to_string(index=False)
    )


if __name__ == "__main__":
    main()
