"""Hill-climb D-HC-12 (block TD; deviation D210): the depth slices of retal.TC.depth (model.depthslices, step hcdepth). Holding the depth
moves no other parameter's draw (common random numbers); the settings are the drawn depth and each reported and grid depth once; the
policy choice and its flip depth follow the expected delay against the plan's threshold; and the step runs end to end on a few draws."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import depthslices as ds
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def test_the_config_reports_the_decisions_depths_inside_the_range(setup):
    cfg, table, _ = setup
    dc = cfg["depth_slices"]
    assert dc["param"] == "retal.TC.depth" and [float(x) for x in dc["depths"]] == [0.5, 0.75, 0.9]
    lo, hi = float(table.loc[dc["param"], "value_low"]), float(table.loc[dc["param"], "value_high"])
    # D-HC-12's central; the low widened by the corpus re-derivation (blocks SC and GA, D-HC-42/43: 0.5 -> 0.25 -> 0.15)
    assert (lo, float(table.loc[dc["param"], "value_central"]), hi) == (0.15, 0.75, 1.0)
    assert all(lo <= float(d) <= hi for d in list(dc["depths"]) + dc["flip_grid"])
    assert set(map(float, dc["depths"])) <= set(map(float, dc["flip_grid"]))  # each reported depth is on the grid
    s = ds.settings(dc)
    assert s[0] is None and s[1:] == sorted(set(s[1:])) and len(s) == 1 + len(dc["flip_grid"])
    assert all(r in ("TC", "TCf") for _, r in ds.pairs_of(dc, ds.plan_decisions()))
    plan = ds.plan_decisions()["policy_choice"]
    assert {tuple(p) for p in plan["pairs"]} <= set(ds.pairs_of(dc, ds.plan_decisions()))


def test_holding_the_depth_moves_no_other_draw(setup):
    cfg, table, _ = setup
    ec = cfg["stochastic"]
    names, X = sample(table, 50, ec["seed"], *sampling_args(cfg))
    held = apply_overrides(table, {"retal.TC.depth": 0.75})
    names2, X2 = sample(held, 50, ec["seed"], *sampling_args(cfg))
    assert "retal.TC.depth" in names and "retal.TC.depth" not in names2
    A = pd.DataFrame(X, columns=names).drop(columns="retal.TC.depth")
    B = pd.DataFrame(X2, columns=names2)[A.columns]
    assert np.array_equal(A.to_numpy(), B.to_numpy())


def test_flips_interpolate_the_margins_zero():
    assert ds.flips([0.5, 0.6, 0.7], [-1.0, -0.5, 0.5]) == [pytest.approx(0.65)]
    assert ds.flips([0.5, 0.6], [1.0, 2.0]) == []
    assert ds.flips([0.5, 0.6, 0.7], [-1.0, 0.0, 1.0]) == [pytest.approx(0.6)]  # a margin of 0 is "no bill": the zero is there, once
    assert ds.flips([0.5, 0.6, 0.7, 0.8], [1.0, -1.0, -1.0, 3.0]) == [pytest.approx(0.55), pytest.approx(0.725)]


def test_tables_read_the_decisions_off_the_draws(setup):
    cfg, _, _ = setup
    cfg = dict(cfg, depth_slices=dict(cfg["depth_slices"], depths=[0.5, 0.9], flip_grid=[0.5, 0.7, 0.9], pairs=[["M", "TC"]], quarters=[16]))
    pairs = [("M", "TC"), ("M-full", "TC"), ("M-fold", "TCf")]
    T = 29

    def series(v):
        x = np.zeros((4, T))
        x[:, 16] = v
        return x

    got = {
        None: {p: series([1, 2, 3, 4]) for p in pairs},  # mean 2.5
        0.5: {p: series([-4, -2, -2, 0]) for p in pairs},  # mean -2
        0.7: {p: series([-1, 0, 0, 1]) for p in pairs},  # mean 0: no bill
        0.9: {p: series([2, 2, 2, 2]) for p in pairs},
    }  # mean 2
    S, D, F = ds.tables(got, pairs, cfg)
    assert set(S.setting) == {"drawn", "depth=0.5", "depth=0.9"}  # the grid-only depth 0.7 is not reported
    pol = D[(D.decision == "policy") & (D.allied == "M") & (D.retaliation == "TC")].set_index("setting")
    assert pol.loc["depth=0.5", "choice"] == "no bill" and pol.loc["depth=0.9", "choice"] == "enact"
    assert pol.loc["drawn", "expected_delay"] == 2.5
    cl = D[(D.decision == "claim") & (D.allied == "M") & (D.threshold_months == 1)].set_index("setting")
    assert cl.loc["depth=0.9", "probability"] == 1.0 and cl.loc["depth=0.9", "choice"] == "assert"
    assert cl.loc["drawn", "probability"] == 0.75 and cl.loc["drawn", "choice"] == "withhold"
    f = F[(F.allied == "M") & (F.retaliation == "TC")].iloc[0]
    assert f.flips == 1 and f.flip_depth == pytest.approx(0.7) and f.choice_at_low == "no bill" and f.choice_at_high == "enact"
    assert f.drawn_choice == "enact"


@pytest.mark.slow
def test_the_step_runs_on_a_few_draws(setup, tmp_path):
    cfg, table, grid = setup
    cfg = dict(
        cfg,
        stochastic=dict(cfg["stochastic"], draws=6),
        morris=dict(cfg["morris"], workers=2),
        depth_slices=dict(cfg["depth_slices"], flip_grid=[0.5, 0.75, 0.9, 1.0], pairs=[["M", "TC"], ["M-fold", "TCf"]]),
    )
    S, D, F = ds.write(table, cfg, grid, tmp_path)
    for f in ("depth_slices.csv", "depth_decisions.csv", "depth_flip.csv"):
        assert (tmp_path / f).exists()
    assert set(S.setting) == {"drawn", "depth=0.5", "depth=0.75", "depth=0.9"} and set(S.q_since_cut) == {8, 16, 28}
    pol = D[D.decision == "policy"]
    assert ((pol.expected_delay > pol.threshold_months) == (pol.choice == "enact")).all()
    assert len(F) == len(ds.plan_decisions()["policy_choice"]["pairs"])
    # the same draws: the drawn setting's draws at the depth they drew are the run's own (a depth held at 1 differs from 0.5)
    m = S[(S.allied == "M") & (S.retaliation == "TC") & (S.q_since_cut == 16)].set_index("setting")["mean"]
    assert m.notna().all()
