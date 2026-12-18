"""The effect (D-RS-USS-01/01a) of model.rented_us_migration share, per named state of m, on pt_headline's draws.

For each state (quarter 0.25, half 0.5, cts 0.64 by default) and each timing (central: lag and ramp held at their centrals; range: drawn
over their ranges), runs pipeline.restructure.pt_headline with old = rented_us_migration none (stated explicitly since D-PILZ-MERGE-REMOTE-01 made share the default) and new =
--new-model rented_us_migration=share --new-model rented_us_migr_m=<state>, on the same seed and draws, with the nonfab.rented.us_migr.*
rows set in a scratch copy of the parameter table held in memory (never written to params/): from the committed table when its rows
are set (the evidence derived), or from --set row=low|central|high (a scratch value, labelled in the output's `changed` column).
Writes validation/restructure/ussite/ussite_<state>_<timing>.csv (pt_headline's columns: relative, china and west delay in months at
q8/q16/q28, p05/p50/p95/mean per arm and the paired diff; the West core levels) and ussite_levels_<state>_<timing>.csv: China's
baseline stock N_Z and its migrated part rented_us at quarters 8/16/28 (M H100e-equivalent units of the model), old vs new, per draw
quantiles and the paired relative change. Takes an effect slot (~/match_data/locks/effect.slot1 or slot2) and frees it on exit.

--clocks (D-RS-USS-02 item 3): model.rented_us_migr_clock in the new arm, step and/or increment; with more than one clock the files
are tagged ussite_<state>_<timing>_<clock> (one clock, no --clocks: the files as before, the config's clock).

Usage: python -m pipeline.restructure.ussite_effect [--states quarter,half,cts] [--timings central,range] [--clocks step,increment]
       [--n 1000] [--seed 1] [--set nonfab.rented.us_migr.lag_q=0|0.5|1 ...]
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pipeline.paths import data_dir

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "ussite"
LOCKS = data_dir() / "locks"
PREFIX = "nonfab.rented.us_migr."
QS = (8, 16, 28)


def _take_slot() -> Path:
    LOCKS.mkdir(parents=True, exist_ok=True)
    for k in (1, 2):
        d = LOCKS / f"effect.slot{k}"
        try:
            d.mkdir()
            return d
        except FileExistsError:
            continue
    raise SystemExit("both effect slots are taken: try again later")


def scratch_table(table, sets: dict, timing: str):
    """The table with the us_migr rows set (sets wins over the table), lag and ramp as points at their centrals (timing central) or
    over their ranges (range). Refuses a blank row."""
    t = table.copy()
    for row, (lo, c, hi) in sets.items():
        t.loc[row, ["value_low", "value_central", "value_high"]] = [lo, c, hi]
    for row in t.index[t.index.str.startswith(PREFIX)]:
        if t.loc[row, "value_central"] == "":
            raise SystemExit(f"{row} is blank: derive it from the evidence first, or pass --set {row}=low|central|high (a scratch value)")
    if timing == "central":
        for row in (f"{PREFIX}lag_q", f"{PREFIX}ramp_q"):
            t.loc[row, ["value_low", "value_high"]] = ["", ""]
    return t


def main(argv=None) -> None:
    """Run each named state and timing and write the effect table."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--states", default="quarter,half,cts")
    ap.add_argument("--timings", default="central,range")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--clocks", default="", help="model.rented_us_migr_clock settings for the new arm (D-RS-USS-02), e.g. step,increment")
    ap.add_argument("--set", action="append", default=[], help="row=low|central|high: a scratch value for a us_migr row")
    a = ap.parse_args(argv)
    sets = {}
    for spec in a.set:
        row, vals = spec.split("=", 1)
        assert row.startswith(PREFIX), f"--set takes the {PREFIX}* rows only, not {row}"
        sets[row] = tuple(vals.split("|"))
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    os.environ.setdefault("MATCH_WORKERS", "2")
    slot = _take_slot()
    try:
        _run(a, sets)
    finally:
        slot.rmdir()


def _run(a, sets) -> None:
    import yaml

    from model import batch, bchina, core
    from model.p6out import LEAD, slice_cfg
    from pipeline.restructure import pt_headline

    OUT.mkdir(parents=True, exist_ok=True)
    real_load = core.load_params
    clocks = [x for x in a.clocks.split(",") if x] or [None]
    for timing, state, clock in ((t, s, k) for t in a.timings.split(",") for s in a.states.split(",") for k in clocks):
        tag = f"ussite_{state}_{timing}" + (f"_{clock}" if clock else "")
        extra = {"rented_us_migr_clock": clock} if clock else {}
        core.load_params = lambda d, _t=timing: scratch_table(real_load(d), sets, _t)  # the scratch table, in memory only
        try:
            pt_headline.main(
                [
                    "--tag",
                    tag,
                    "--outdir",
                    "ussite",
                    "--n",
                    str(a.n),
                    "--seed",
                    str(a.seed),
                    "--old-model",
                    "rented_us_migration=none",  # D-PILZ-MERGE-REMOTE-01: the config's default is share (drawn) since; old = no migration
                    "--new-model",
                    "rented_us_migration=share",
                    "--new-model",
                    f"rented_us_migr_m={state}",
                ]
                + (["--new-model", f"rented_us_migr_clock={clock}"] if clock else [])
            )
            cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
            cfg["params_dir"] = str(ROOT / cfg["params_dir"])
            c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
            grid = core.make_grid(c["horizon"])
            table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
            arms = {"old": dict(c, model=dict(c["model"], rented_us_migration="none")), "new": dict(c, model=dict(c["model"], rented_us_migration="share", rented_us_migr_m=state, **extra))}
            res = {}
            for which, cc in arms.items():
                names, X = core.sample(table, a.n, a.seed, *core.sampling_args(cc))
                b = bchina.simulate(batch.values_batch(table, names, X), cc, grid)
                res[which] = {"N_Z": b["N_Z"], "rented": b["rented"], "rented_us": b.get("rented_us", np.zeros_like(b["N_Z"]))}
        finally:
            core.load_params = real_load
        rows = []
        for k in ("N_Z", "rented", "rented_us"):
            for q in QS:
                s = grid.quarter_steps[q]
                r = dict(series=k, q=q, state=state, timing=timing, clock=clock or c["model"]["rented_us_migr_clock"])
                for which in ("old", "new"):
                    v = res[which][k][:, s]
                    r.update({f"{which}_p05": np.percentile(v, 5), f"{which}_p50": np.median(v), f"{which}_p95": np.percentile(v, 95)})
                d = res["new"][k][:, s] - res["old"][k][:, s]
                rel = np.divide(d, res["old"][k][:, s], out=np.full_like(d, np.nan), where=res["old"][k][:, s] > 0)
                r.update(
                    paired_diff_p50=np.median(d),
                    paired_diff_p05=np.percentile(d, 5),
                    paired_diff_p95=np.percentile(d, 95),
                    paired_rel_p50=np.nanmedian(rel) if np.isfinite(rel).any() else np.nan,
                )
                rows.append(r)
        sc = "; ".join(f"{k}={'|'.join(v)} (scratch)" for k, v in sets.items())
        pd.DataFrame(rows).assign(scratch=sc, seed=a.seed, draws=a.n).to_csv(
            OUT / f"ussite_levels_{tag[len('ussite_') :]}.csv", index=False, float_format="%.6g"
        )
        print(f"[{tag}] levels written", file=sys.stderr)


if __name__ == "__main__":
    main()
