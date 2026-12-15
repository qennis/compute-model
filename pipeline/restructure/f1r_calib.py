"""Calibration check (D-RS-F1R-01b item 4): every non-fab share and concession row still hits its calibration target in observable terms.

Each row was calibrated to an observable in M H100e (its evidence divided by nonfab.x_unit_mh100e = 0.30M H100e a quarter, B9b / Q6):
a flow row (nonfab.<k>.share*) to M H100e a quarter at 2027Q1, the cap (nonfab.licensed.cap) to cumulative M H100e, a concession row
(concession.licensed_add*) to an addition of M H100e a quarter once ramped. Per draw (the effect's lead slice, seed 1 x 1,000, plus the
centrals) the model is run (china.simulate) and the observable is read back from its own outputs through pipeline.levels' conversion
(x / chip_rate[0] x conv.output_mh100e_q), under model.nonfab_unit output (the default) and x_unit (the rule before), against the target
row value x 0.30 (the cap: its M H100e). Isolation settings, so a row's own observable is what is read: no lever reach (import_cut false),
no remote-access rule, no demand response, the licensed state set (fill, ration, or uniform for nonfab.licensed.share), the licensed cap
off except for the cap's own check, and the stockpile's end year past t=0 (its flow is otherwise off at t=0 in most draws).

  python -m pipeline.restructure.f1r_calib [--n 1000] [--seed 1] [--csv validation/restructure/f1rebase/F1R_CALIB.csv]
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
X = 0.3  # nonfab.x_unit_mh100e, the unit the rows are written in (checked against the table below)


def _with(cfg, **flags):
    return cfg | {"model": cfg["model"] | flags}


def main(argv=None) -> None:
    """Write each share and concession row's calibration check (F1R_CALIB.csv)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--csv", default=str(ROOT / "validation/restructure/f1rebase/F1R_CALIB.csv"))
    a = ap.parse_args(argv)
    from model import batch, china, core, phase2
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    names, Xd = core.sample(table, a.n, a.seed, *core.sampling_args(c))
    P = batch.values_batch(table, names, Xd)
    draws = [("central", core.values(table))] + [(str(i), batch.draw(P, i)) for i in range(a.n)]
    assert all(float(p["nonfab.x_unit_mh100e"]) == X for _, p in draws[:2])
    iso = _with(c, import_cut=False, rented_rule="none", demand_response="off", licensed_cap=False)
    T, dt = grid.n, grid.dt_q
    rec = []  # (row, draw, unit_mode, observable, target, unit)
    binds = {"output": 0, "x_unit": 0}  # draws (centrals included) where the cap binds, by mode

    def mh(z, k, t, p):  # stream k at step t in M H100e a quarter (pipeline.levels: x / chip_rate[0] x output)
        return z["nonfab"][k][t] / z["chip_rate"][0] * p["conv.output_mh100e_q"]

    for d, p0 in draws:
        p = dict(p0, **{"nonfab.stockpile.end_yr": 2030.0})  # the stockpile's flow on at t=0 (its share is what is checked)
        for mode in ("output", "x_unit"):
            ci = _with(iso, nonfab_unit=mode)
            # flows at t=0 (no growth yet), each state set
            for state, row in (("fill", "nonfab.licensed.share_fill"), ("ration", "nonfab.licensed.share_ration"), ("uniform", "nonfab.licensed.share")):
                z = china.simulate(p, _with(ci, licensed_state=state), grid)
                rec.append((row, d, mode, mh(z, "licensed", 0, p), p[row] * X, "M H100e a quarter at 2027Q1"))
            z = china.simulate(p, _with(ci, licensed_state="ration"), grid)
            for k in ("smuggled", "rented", "stockpile", "compliant"):
                rec.append((f"nonfab.{k}.share", d, mode, mh(z, k, 0, p), p[f"nonfab.{k}.share"] * X, "M H100e a quarter at 2027Q1"))
            # concessions: the addition once ramped (last step), net of the state's own growth, in M H100e a quarter
            for state, row in (("fill", "concession.licensed_add_fill"), ("ration", "concession.licensed_add_ration"), ("uniform", "concession.licensed_add")):
                cs = _with(ci, licensed_state=state)
                b = china.simulate(p, cs, grid)
                s = china.simulate(p, cs, grid, {"US": 1.0, "concession_q": 0, "licensed_add": "concession.licensed_add"}, base=b)
                lic = p["nonfab.licensed.share_fill" if state == "fill" else "nonfab.licensed.share_ration" if state == "ration" else "nonfab.licensed.share"]
                grow = b["nonfab"]["licensed"][T - 1] / b["nonfab"]["licensed"][0]  # the state's growth to the last step
                add = (mh(s, "licensed", T - 1, p) - mh(b, "licensed", T - 1, p)) / grow
                rec.append((row, d, mode, add, p[row] * X, "M H100e a quarter added once ramped"))
                assert lic > 0
            # the cap: the fill state's cumulative licensed imports over the horizon, in M H100e, where the cap binds
            cc = _with(ci, licensed_state="fill", licensed_cap="all", licensed_cap_rise="none")
            z = china.simulate(p, cc, grid)
            cum = float(np.sum(z["nonfab"]["licensed"]) * dt / z["chip_rate"][0] * p["conv.output_mh100e_q"])
            # the fill state's flow without the cap is flat at share_fill (no growth: a step to the cap), so its horizon total in
            # M H100e is share_fill x 0.30 x T x dt in the rows' own unit (licensed_cap false would read nonfab.licensed.growth_q instead)
            uncapped = p["nonfab.licensed.share_fill"] * X * T * dt
            # target: the cap (M H100e) where the uncapped flow would pass it, else the uncapped flow (the cap does not bind)
            rec.append(("nonfab.licensed.cap", d, mode, cum, min(p["nonfab.licensed.cap"], uncapped), "M H100e cumulative (fill state)"))
            binds[mode] += int(uncapped > p["nonfab.licensed.cap"])
    df = pd.DataFrame(rec, columns=["row", "draw", "mode", "observable", "target", "unit"])
    df["abs_dev"] = df["observable"] - df["target"]
    df["rel_dev"] = np.where(df["target"] != 0, df["abs_dev"] / df["target"].where(df["target"] != 0, 1.0), 0.0)
    out = []
    for (row, mode), g in df.groupby(["row", "mode"], sort=False):
        i = g["abs_dev"].abs().idxmax()
        j = g["rel_dev"].abs().idxmax()
        cen = g[g["draw"] == "central"].iloc[0]
        out.append(
            dict(
                row=row,
                unit=g["unit"].iloc[0],
                mode=mode,
                draws=len(g) - 1,
                max_abs_dev=float(g["abs_dev"].abs().max()),
                max_abs_dev_draw=g.loc[i, "draw"],
                max_rel_dev=float(g["rel_dev"].abs().max()),
                max_rel_dev_draw=g.loc[j, "draw"],
                central_observable=float(cen["observable"]),
                central_target=float(cen["target"]),
                central_rel_dev=float(cen["rel_dev"]),
                cap_binds_draws=binds[mode] if row == "nonfab.licensed.cap" else "",
            )
        )
    res = pd.DataFrame(out)
    tol = 1e-9
    res["verdict"] = np.where(res["mode"] == "output", np.where(res["max_rel_dev"] <= tol, "PASS", "FAIL"), "rule before (drift shown)")
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    res = res.assign(tolerance=tol, seed=a.seed, git=sha + ("+wt" if dirty else ""))
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(a.csv, index=False, float_format="%.6g")
    print(res[["row", "mode", "max_abs_dev", "max_rel_dev", "central_rel_dev", "verdict"]].to_string(index=False))


if __name__ == "__main__":
    main()
