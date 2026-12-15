"""The size (D-RS-USS-01c item 3) of the ramp-clock simplification of model.rented_us_migration share.

The model clocks the lag and ramp from the rule's step: compute removed later (a grandfathered cohort leaving at its term's end, a new
lease barred later) migrates at once at m. The alternative clocks each increment of removed compute on its own lag and ramp:
    migrated_alt(t) = m x sum_s dR(s) x w(t; step s),  dR(s) = removed(s) - removed(s - 1),  clipped to [0, removed(t)]
(signed increments: what retires from the removed pool leaves the migrated part on the same clock). Baseline (the lead slice, configs/
toy.yaml), the committed rows, m at the half state, 1,000 draws seed 1 (pt_headline's sample). removed = the no-rule run's leased
compute (rented_rule none) less the rule run's. Writes validation/restructure/ussite/ussite_clock.csv: at q8/q16/q28 the medians and
p05/p95 of migrated (model clock), migrated_alt and their difference, also as a share of China's N_Z. Takes an effect slot.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.restructure.ussite_effect import OUT, _take_slot

ROOT = Path(__file__).resolve().parents[2]
QS = (8, 16, 28)


def main() -> None:
    """Run both ramp clocks and write their effect."""
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    os.environ.setdefault("MATCH_WORKERS", "2")
    slot = _take_slot()
    try:
        _run()
    finally:
        slot.rmdir()


def _run() -> None:
    import yaml

    from model import batch, bchina, core, us_migration
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    on = dict(c, model=dict(c["model"], rented_us_migration="share", rented_us_migr_m="half"))
    names, X = core.sample(table, 1000, 1, *core.sampling_args(on))
    P = batch.values_batch(table, names, X)
    N, T, dt = batch.size(P), grid.n, grid.dt_q
    run = bchina.simulate(P, on, grid)
    rule = bchina.simulate(P, c, grid)
    norule = bchina.simulate(P, dict(c, model=dict(c["model"], rented_rule="none")), grid)
    m, lag, ramp = us_migration.rows(P, on["model"])
    vec = lambda x: np.broadcast_to(np.asarray(x, dtype=float).reshape(-1), (N,))
    lag, ramp = vec(lag), vec(ramp)
    removed = np.maximum(norule["rented"] - rule["rented"], 0.0)
    dR = np.diff(removed, axis=1, prepend=0.0)
    alt = np.zeros((N, T))
    for s in range(T):
        alt += dR[:, s : s + 1] * us_migration.weight(T, np.full(N, s), lag, ramp, dt)
    alt = np.clip(float(m) * alt, 0.0, removed)
    mig = run["rented_us"]
    assert np.allclose(mig, float(m) * us_migration.weight(T, _rule_step(P, grid, N), lag, ramp, dt) * removed, rtol=1e-9, atol=1e-12)
    rows = []
    for q in QS:
        s = grid.quarter_steps[q]
        nz = run["N_Z"][:, s]
        for name, v in (
            ("migrated_model", mig[:, s]),
            ("migrated_alt", alt[:, s]),
            ("diff_model_minus_alt", mig[:, s] - alt[:, s]),
            ("diff_share_of_N_Z", (mig[:, s] - alt[:, s]) / nz),
        ):
            p05, p50, p95 = np.percentile(v, [5, 50, 95])
            rows.append(dict(q=q, series=name, p05=p05, p50=p50, p95=p95, mean=v.mean()))
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    df = pd.DataFrame(rows).assign(state="half", seed=1, draws=N, git=sha)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "ussite_clock.csv", index=False, float_format="%.6g")
    print(df.round(4).to_string(index=False))


def _rule_step(P, grid, N):
    q = np.asarray(P["nonfab.rented.rule_enact_q"], dtype=float) + np.asarray(P["nonfab.rented.cut_lag_q"], dtype=float)
    return np.broadcast_to(np.rint(q.reshape(-1) * grid.spq).astype(int), (N,))


if __name__ == "__main__":
    main()
