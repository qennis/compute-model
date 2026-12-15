"""Hill-climb block GR (D212, D213; docs/hillclimb/readings/GR.md): a process group whose import pace is observed on its own has an own
rate. model.import_rate own (default): a group with a <group>.rate_q row (etch, from China's customs counts) imports rate_q x N_W0 a
quarter; relative (variant import_rate_relative, the rule before): M0_rel x litho.M0 / litho.N_W0 x N_W0 for every group without an
absolute M0 (china.import_pace).

(a) the switch, its variant, the robustness set, the chains and the backtests; (b) relative reproduces the rule before exactly, and own
without a rate row is relative; (c) own: etch's pace is rate_q x N_W0, no longer moved by lithography's rows, and every other group is
unchanged; (d) the batch twin equals the per-draw code on both settings."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bchina, china
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]


def _after_hb(cfg):
    """The variants of block HB's chain step and every step after it (hill-climb MT's rule steps and D-HC-42's values follow HB's)."""
    chain = cfg["phase8b"]["chain"]
    return tuple(dict.fromkeys(st["variant"] for st in chain[[st["step"] for st in chain].index("hbm binding headroom") :]))


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _draws(c, table, n=4, seed=51):
    names, X = sample(table, n, seed, *sampling_args(c))
    return batch.values_batch(table, names, X)


def _groups(p, c, grid):
    """china._groups' constants in the baseline (no cut)."""
    return china._groups(p, china.active(c), grid, lambda lever, item, kind=None: np.zeros(grid.n))


def _old_m0(p, g, n_acq):
    """The code before the block (china._groups, phase 8b): an absolute M0, else M0_rel x litho's rate x N_W0."""
    get = lambda key: china._get(p, g, key, "group")
    return p[f"{g}.M0"] if f"{g}.M0" in p else get("M0_rel") * p["litho.M0"] / p["litho.N_W0"] * n_acq


# --- (a) the switch ---------------------------------------------------------------------------------------------------------------


def test_switch_variant_robustness_chains_and_backtests(setup):
    cfg, table, _ = setup
    assert cfg["model"]["import_rate"] == "own"
    assert cfg["variants"]["import_rate_relative"] == {"import_rate": "relative"}
    assert "import_rate_relative" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "import_rate_relative" in plan["robustness_rule"]["specs"]
    # every earlier chain step keeps its run; chain8b_gr is the import rate's own step (D-HC-13, hill-climb RS, at its rule before), and
    # chain8b_rs D-HC-13's (block TS's split at its rule before), chain8b_ts block TS's (block MG's split at its rule before), chain8b_mg
    # block MG's (block DY's split at its rule before)
    for k in (
        k
        for k in cfg["variants"]
        if k.startswith(("chain7_", "chain8_", "chain8b_"))
        and k not in ("chain8b_gr", "chain8b_rs", "chain8b_ts", "chain8b_mg", "chain8b_dy", "chain8b_fix051", "chain8b_so", "chain8b_cs") + _after_hb(cfg)
    ):
        assert variant_cfg(cfg, k)["model"]["import_rate"] == "relative", k
    rate = [st for st in cfg["phase8b"]["chain"] if st["step"] == "import rate"]
    assert rate == [{"step": "import rate", "variant": "chain8b_gr", "changes": ["import rate"]}]
    assert variant_cfg(cfg, "chain8b_gr")["model"]["import_rate"] == "own"
    for f in ("smic", "ymtc", "lightsrc"):  # the backtests carry no key: the relative rule (SMIC's etch inflow is B20's relative row)
        assert "import_rate" not in yaml.safe_load(open(ROOT / f"configs/{f}.yaml"))["model"], f
    rates = [r for r in table.index if r.endswith(".rate_q")]
    assert rates == ["etch.rate_q"]  # only etch's pace is observed on its own (CU1); track and the HBM groups are not
    assert [float(table.loc["etch.rate_q", c]) for c in ("value_low", "value_central", "value_high")] == [0.024, 0.033, 0.05]


# --- (b) relative is the rule before ----------------------------------------------------------------------------------------------


def test_relative_reproduces_the_rule_before(setup):
    cfg, table, grid = setup
    rel = variant_cfg(cfg, "import_rate_relative")
    P = _draws(cfg, table)
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        for name, gc in cfg["china"]["groups"].items():
            g = gc.get("params", name)
            get = lambda key: china._get(p, g, key, "group")  # noqa: B023
            n = p[f"{g}.N_W0"]
            assert china.import_pace(p, rel["model"], g, "litho", n, get) == _old_m0(p, g, n), (i, g)
            assert china.import_pace(p, {}, g, "litho", n, get) == _old_m0(p, g, n), (i, g)  # no key: relative
        # own with no rate row is relative, through the whole of _groups
        no_rate = {k: v for k, v in p.items() if k != "etch.rate_q"}
        a, b = _groups(no_rate, cfg, grid), _groups(p, rel, grid)
        for g in a:
            for k in ("n0", "M", "A0", "A_qualified"):
                assert np.array_equal(a[g][k], b[g][k]), (i, g, k)


# --- (c) own: etch's own rate -----------------------------------------------------------------------------------------------------


def test_own_uses_the_rate_and_leaves_the_other_groups(setup):
    cfg, table, grid = setup
    rel = variant_cfg(cfg, "import_rate_relative")
    P = _draws(cfg, table)
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        get = lambda key: china._get(p, "etch", key, "group")  # noqa: B023
        n = p["etch.N_W0"]
        assert china.import_pace(p, cfg["model"], "etch", "litho", n, get) == p["etch.rate_q"] * n
        own, old = _groups(p, cfg, grid), _groups(p, rel, grid)
        for g in own:
            if g == "etch":  # the pipeline is linear in the pace: every step's imports scale by own / relative
                ratio = p["etch.rate_q"] * n / _old_m0(p, "etch", n)
                nz = old[g]["M"] != 0
                assert np.allclose(own[g]["M"][nz] / old[g]["M"][nz], ratio, rtol=1e-12, atol=0), i
            else:
                for k in ("n0", "M", "A0", "A_qualified"):
                    assert np.array_equal(own[g][k], old[g][k]), (i, g, k)


def test_own_decouples_etch_from_lithography(setup):
    cfg, table, grid = setup
    rel = variant_cfg(cfg, "import_rate_relative")
    p = batch.draw(_draws(cfg, table, n=1), 0)
    q = dict(p, **{"litho.M0": 2 * p["litho.M0"]})
    assert np.array_equal(_groups(p, cfg, grid)["etch"]["M"], _groups(q, cfg, grid)["etch"]["M"])  # own: unmoved
    assert not np.array_equal(_groups(p, rel, grid)["etch"]["M"], _groups(q, rel, grid)["etch"]["M"])  # relative: moved
    # the groups without a rate row still follow lithography's rate under own: track, and the HBM groups under hbm_import_flat (the rule
    # this was written for); under buildout (block HIP, default; FX15) the HBM groups follow their line's build-out, not lithography's rate
    flat = variant_cfg(cfg, "hbm_import_flat")
    for c, g in ((cfg, "track"), (flat, "track"), (flat, "hbm_tsv")):
        assert not np.array_equal(_groups(p, c, grid)[g]["M"], _groups(q, c, grid)[g]["M"]), g
    for g in ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro"):
        assert np.array_equal(_groups(p, cfg, grid)[g]["M"], _groups(q, cfg, grid)[g]["M"]), g


# --- (d) the batch twin -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("spec", ["default", "import_rate_relative", "pullforward"])
def test_batch_equals_per_draw(setup, spec):
    cfg, table, grid = setup
    c = variant_cfg(cfg, spec)
    assert bchina.supports(c)
    P = _draws(c, table, n=3, seed=6)
    bb = bchina.simulate(P, c, grid, full=True)
    for i in range(batch.size(P)):
        r = china.simulate(batch.draw(P, i), c, grid)
        for g in r["U"]:
            for v in "WD":
                assert np.array_equal(bb["U"][g][v][i], r["U"][g][v]), (spec, i, g, v)
        assert np.array_equal(bb["H"][i], r["H"]), (spec, i)
