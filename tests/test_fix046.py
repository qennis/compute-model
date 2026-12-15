"""FIX-046 (docs/reorg/FIX_LOG.md; china.import_backlog): under model.import_qual pipeline the imports already in the pipeline at t=0
are part of <group>.N_W0 (the fleet acquired by 2027Q1), not additional. import_backlog once (default): the working fleet at t=0 is
N_W0 less the backlog the pipeline releases, so every tool enters production once; twice (variant fix046_old): the rule before.

(a) the switch, its variant and the chains; (b) once: the working fleet plus the backlog still to come equals N_W0 plus the new imports
that have entered production, at every step, and the per-tool throughput is calibrated on the working fleet; twice: the backlog on top;
(c) twice is the old code's rule (the constants it read), and without the pipeline the two settings are the same; (d) the batch twin
equals the per-draw code on both settings, a capped draw included.

Block HIP (D277; FX15): under hbm_import_pace buildout (default) an HBM group's imports are sized on its working fleet at t=0
(china.buildout_pace), so under once they are those of the arrival run (pipe 0, sized on N_W0) x n0 / N_W0, with
n0 = N_W0 / (1 + the backlog's quarters x the arrival rate at t=0 / N_W0) (uncapped); every check of (b) and (c) runs on both paces,
and the cap holds under both (hbm_import_flat: M0_rel at its corner; buildout: build_rel and hbm.growth_q past theirs)."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _draws(c, table, n=3, seed=46):
    names, X = sample(table, n, seed, *sampling_args(c))
    return batch.values_batch(table, names, X)


def _cap(gs):
    """D345 (D339 tied, the default): the domestic stock d n0 / tau_D_rel starts in vintage D, so the identities hold on the
    capacity-equivalent fleet: the W count plus tau_D_rel x the D stock (the stock's own constant). Without the stock it is the W count."""
    return gs["tau"]["D"] / gs["tau"]["W"] * gs.get("n0_D", 0.0)


def _groups(p, c, grid):
    """china._groups' constants in the baseline (no cut)."""
    return china._groups(p, china.active(c), grid, lambda lever, item, kind=None: np.zeros(grid.n))


# the HBM groups' corner where the backlog passes BACKLOG_CAP x N_W0 under import_qual_all: hbm_import_flat reads M0_rel and
# lithography's rate; buildout reads build_rel x the path's increment at t=0 (hbm.growth_q) over 1 + A_rel_start (x = 8 x 5 x 0.6 = 24,
# beyond the ranges, where x is at most 9 x 2 x 0.22 = 3.96)
CORNER = {
    "fleet.import_qual_lag_q": 8.0,
    "litho.M0": 30.0,
    "litho.N_W0": 330.0,
    "hbm_bond.M0_rel": 2.0,
    "hbm_thin.M0_rel": 2.0,
    "hbm.growth_q": 0.6,
    "hbm_bond.build_rel": 5.0,
    "hbm_thin.build_rel": 5.0,
    "hbm_bond.A_rel_start": 0.0,
    "hbm_thin.A_rel_start": 0.0,
}


def _capped(c, table):
    """Three draws, the last at the ranges' joint corner where the HBM groups' backlog passes BACKLOG_CAP x N_W0 under import_qual_all."""
    names, X = sample(table, 3, 7, *sampling_args(c))
    col = {k: j for j, k in enumerate(names)}
    X = X.copy()
    for k, v in CORNER.items():
        X[2, col[k]] = v
    return batch.values_batch(table, names, X)


def _sized(p, c, gc, g, m0, n0):
    """The imports by step under config c: an HBM group on the build-out pace (china.buildout_on) sizes them on its working fleet at
    t=0 (n0), the arrival run's (`m0`) on N_W0; any other group's are the arrival run's."""
    return m0 * n0 / p[f"{gc.get('params', g)}.N_W0"] if china.buildout_on(p, c["model"], gc, gc.get("params", g)) else m0


# --- (a) the switch ---------------------------------------------------------------------------------------------------------------


def test_switch_variant_and_chains(setup):
    cfg, _, _ = setup
    assert cfg["model"]["import_backlog"] == "once" and cfg["model"]["import_qual"] == "pipeline"
    assert cfg["variants"]["fix046_old"] == {"import_backlog": "twice"}
    chains = [k for k in cfg["variants"] if k.startswith(("chain7_", "chain8_"))]
    assert len(chains) == 16
    for k in chains:  # every phase-7 and phase-8 chain step runs the rule before, so each keeps reproducing its run
        assert variant_cfg(cfg, k)["model"]["import_backlog"] == "twice", k
    smic = yaml.safe_load(open(ROOT / "configs/smic.yaml"))["model"]
    assert (smic["import_qual"], smic["import_backlog"]) == ("pipeline", "twice")  # N_W0 there is the working count (B20-001)
    for f in ("ymtc", "lightsrc"):  # no pipeline: the switch is not read
        assert yaml.safe_load(open(ROOT / f"configs/{f}.yaml"))["model"].get("import_qual", "arrival") == "arrival", f


# --- (b) each tool enters production once -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("pace", ["buildout", "flat"])
@pytest.mark.parametrize("spec", ["default", "import_qual_all", "pullforward"])
def test_every_tool_enters_production_once(setup, spec, pace):
    cfg, table, grid = setup
    c = variant_cfg(cfg, spec)
    c = variant_cfg(c, "hbm_import_flat") if pace == "flat" else c
    arrival = dict(c, model=dict(c["model"], import_qual="arrival"))
    dt = grid.dt_q
    for i in range(3):
        p = batch.draw(_draws(c, table), i)
        k = min(grid.steps(p["fleet.import_qual_lag_q"]), grid.n)
        assert k > 0
        m0s = {g: gs["M"] for g, gs in _groups(p, arrival, grid).items()}  # the imports by step (productive on arrival: M is m0)
        for rule in ("once", "twice"):
            cr = dict(c, model=dict(c["model"], import_backlog=rule))
            out = china.simulate(p, cr, grid)
            for g, gs in _groups(p, cr, grid).items():
                gc = china.active(cr)["china"]["groups"][g]
                n_acq = p[f"{gc.get('params', g)}.N_W0"]
                q = china.ai_import_share(p, g, gc["chain"], cr["model"])
                m0 = m0s[g]
                if rule == "once" and china.buildout_on(p, cr["model"], gc, gc.get("params", g)):
                    # the build-out's imports are sized on the working fleet, which is N_W0 less their own backlog (closed form)
                    assert china.buildout_on(p, c["model"], gc, gc.get("params", g)) == (pace == "buildout")
                    m0 = _sized(p, cr, gc, g, m0, n_acq / (1 + q * dt * k * m0[0] / n_acq))
                new = china._pipeline(m0, 0.0, k, q)  # the new imports entering production (none from the backlog)
                entered = np.concatenate(([0.0], np.cumsum(new * dt)[:-1]))  # by the start of each step
                backlog = q * m0[0] * dt * k
                released = q * m0[0] * dt * np.minimum(np.arange(grid.n), k)  # of the backlog, by the start of each step
                N = out["N"][g]["W"] + _cap(gs)  # D345: the capacity-equivalent fleet (the D stock's share of n0 added back)
                n0 = gs["n0"] + _cap(gs)
                if rule == "once":
                    assert n0 == pytest.approx(n_acq - backlog, rel=1e-12)
                    assert np.allclose(N + (backlog - released), n_acq + entered, rtol=1e-12, atol=1e-9), (spec, i, g)
                    assert np.allclose(N[k:], n_acq + entered[k:], rtol=1e-12, atol=1e-9), (spec, i, g)
                else:  # the rule before: the backlog on top of N_W0
                    assert n0 == pytest.approx(n_acq, rel=1e-12)
                    assert np.allclose(N[k:], n_acq + backlog + entered[k:], rtol=1e-12, atol=1e-9), (spec, i, g)
                # capacity at t=0 is calibrated on the tools working at t=0, under either rule
                assert gs["tau"]["W"] * n0 == pytest.approx(gs["tau"]["W"] * N[0], rel=1e-15)


def test_working_fleet_sizes_the_parts(setup):
    cfg, table, grid = setup
    p = batch.draw(_draws(cfg, table), 0)
    once, twice = _groups(p, cfg, grid), _groups(p, variant_cfg(cfg, "fix046_old"), grid)
    for g in once:
        assert once[g]["n0"] < twice[g]["n0"]
        assert once[g]["tau"]["W"] * once[g]["n0"] == pytest.approx(twice[g]["tau"]["W"] * twice[g]["n0"], rel=1e-12)
    po = china._parts(p, china.active(cfg), grid, once, lambda lever, item, kind=None: np.zeros(grid.n), None)
    pt = china._parts(p, china.active(cfg), grid, twice, lambda lever, item, kind=None: np.zeros(grid.n), None)
    for a, b in zip(po, pt):
        key = "n0" if a["vintage"] == "W" else "n0_D"  # D345: a D part's slots follow the D stock (0 without one: ratio 1)
        r = once[a["group"]][key] / twice[a["group"]][key] if twice[a["group"]].get(key, 0.0) else 1.0
        assert a["S"] == pytest.approx(b["S"] * r, rel=1e-12) and a["D"] == pytest.approx(b["D"] * r, rel=1e-12), a["name"]
        if not a["flow"]:
            assert np.allclose(a["inst"], b["inst"] * r, rtol=1e-12, atol=0), a["name"]


@pytest.mark.parametrize("pace", ["buildout", "flat"])
def test_the_cap(setup, pace):
    cfg, table, grid = setup
    c = variant_cfg(cfg, "import_qual_all")
    c = variant_cfg(c, "hbm_import_flat") if pace == "flat" else c
    p = batch.draw(_capped(c, table), 2)
    gs = _groups(p, c, grid)
    k = min(grid.steps(p["fleet.import_qual_lag_q"]), grid.n)
    for g in ("hbm_bond", "hbm_thin"):
        assert gs[g]["n0"] == pytest.approx((1 - china.BACKLOG_CAP) * p[f"{g}.N_W0"], rel=1e-12)
        if pace == "buildout":  # the build-out's imports are sized on that working fleet (FX15; china.buildout_pace)
            q = np.arange(grid.n) * grid.dt_q
            G = china._grown(p, c, grid, p["hbm.growth_q"], q + grid.dt_q) - china._grown(p, c, grid, p["hbm.growth_q"], q)
            a_rel = china.ramp(q, 0.0, china._get(p, g, "A_ramp_q", "group"), p[f"{g}.A_rel_start"], p[f"{g}.A_rel_end"])
            m0 = p[f"{g}.build_rel"] * G / grid.dt_q * gs[g]["n0"] / (1 + a_rel * china._get(p, g, "A_scale", "group"))
            assert np.allclose(gs[g]["M"][k:], m0[: grid.n - k], rtol=1e-12, atol=0), g  # import_qual_all: every import lagged k steps
    assert china.import_backlog(100.0, 10.0, 4, 0.5, 40, 1.0) == (80.0, 10.0)
    assert china.import_backlog(100.0, 50.0, 4, 1.0, 40, 1.0) == pytest.approx((10.0, 22.5))  # 200 > 90: the rate scaled to 90 / 4
    assert china.import_backlog(100.0, 10.0, 4, 0.5, 2, 1.0) == (90.0, 10.0)  # only the steps inside the horizon


# --- (c) the rule before ----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("pace", ["buildout", "flat"])
def test_twice_is_the_old_codes_rule(setup, pace):
    """Under twice the group constants are the old code's: the working fleet N_W0 and the backlog released at the t=0 rate; under once
    (uncapped) the release is the same and only the working fleet differs, and the HBM groups' build-out imports (buildout) are sized on
    it, the arrivals x n0 / N_W0. Imports that change with time (pullforward; the build-out), so the t=0 rate is not every step's.
    (The old code's outputs themselves: the chains' reproductions of phase 7's and phase 8's runs, run with fix046_old:
    tests/test_phase8_stb.py, test_phase8b_svc.py, test_phase8_chain.py, test_phase7_*.py.)"""
    cfg, table, grid = setup
    c = variant_cfg(cfg, "pullforward")
    c = variant_cfg(c, "hbm_import_flat") if pace == "flat" else c
    arrival = dict(c, model=dict(c["model"], import_qual="arrival"))
    p = batch.draw(_draws(c, table), 1)
    k = grid.steps(p["fleet.import_qual_lag_q"])
    m0s = {g: gs["M"] for g, gs in _groups(p, arrival, grid).items()}
    once, twice = _groups(p, c, grid), _groups(p, variant_cfg(c, "fix046_old"), grid)
    for g, gs in twice.items():
        assert gs["n0"] + _cap(gs) == pytest.approx(p[f"{g}.N_W0"], rel=1e-12)  # D345: the capacity-equivalent fleet
        q = china.ai_import_share(p, g, gs["chain"], c["model"])
        m0 = m0s[g]
        assert not np.all(m0 == m0[0])
        assert np.array_equal(gs["M"], china._pipeline(m0, m0[0], k, q)), g
        gc = china.active(c)["china"]["groups"][g]
        if china.buildout_on(p, c["model"], gc, g):
            assert pace == "buildout" and gs["chain"] == "hbm"
            assert np.allclose(once[g]["M"], gs["M"] * once[g]["n0"] / gs["n0"], rtol=1e-12, atol=0), g
        else:
            assert np.array_equal(once[g]["M"], gs["M"]), g


def test_without_the_pipeline_the_settings_agree(setup):
    cfg, table, grid = setup
    c = variant_cfg(cfg, "import_qual_arrival")
    allied = phase2.specs(c)[0]
    for i in range(2):
        p = batch.draw(_draws(c, table), i)
        a, b = china.simulate(p, c, grid), china.simulate(p, variant_cfg(c, "fix046_old"), grid)
        assert np.array_equal(a["C"], b["C"]) and np.array_equal(a["N_Z"], b["N_Z"])
        sa = china.simulate(p, c, grid, allied["M-full-fold"], base=a)
        sb = china.simulate(p, variant_cfg(c, "fix046_old"), grid, allied["M-full-fold"], base=b)
        assert np.array_equal(sa["C"], sb["C"])


# --- (d) the batch twin -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("spec", ["default", "fix046_old", "import_qual_all"])
def test_batch_twin_equals_the_per_draw_code(setup, spec):
    from tests.test_batch_china import _check

    cfg, table, grid = setup
    c = variant_cfg(cfg, spec)
    assert "fix fix046_old" in {label for label, _, _, _ in bchina.canonical(cfg)}
    bad = _check(c, grid, _capped(c, table), [None, "M", "M-full-fold", "M-fold"])
    assert not bad, "\n".join(bad[:20])
