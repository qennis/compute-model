"""model.rented_us_migration (D-RS-USS-01/01a/01b; model/us_migration.py): rule-removed rented compute migrating to US-located sites.

The committed rows are derived from QS-USS-* (D-RS-USS-01b); every model test here sets its own TEST values for m, the lag
and the ramp in its own copy of the table (never in params/). Checked: the lag and ramp shape; migrated <= removed at every step, and
with m = 1 and no lag or ramp the leased compute equals the pool with no rule (what the rule removed is exactly what it cut); no
migration where the rule removes nothing (rule_reach 0: the US-located share already outside the rule never migrates; the rule not
drawn; stock_scope in_china); m = 0 and the flag off give the same outputs bit for bit; blank rows refuse to run; engine parity with the
flag on (china.simulate per draw against bchina's numpy path and its kernel path, bit for bit, baseline and scenarios).
D-RS-USS-02 item 3: every model check runs under both clocks (model.rented_us_migr_clock step | increment);
the increment clock equals its definition (each removed increment on its own lag and ramp, summed with us_migration.weight from the
increment's own step), and differs from the step clock only where removals arrive after the rule's step.
"""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, us_migration
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg

TEST_ROWS = {
    "nonfab.rented.us_migr.m_zero": 0.0,
    "nonfab.rented.us_migr.m_quarter": 0.25,
    "nonfab.rented.us_migr.m_half": 0.5,
    "nonfab.rented.us_migr.m_cts": 0.64,
    "nonfab.rented.us_migr.lag_q": [0, 1, 2],
    "nonfab.rented.us_migr.ramp_q": [0, 3, 6],
}


@functools.cache
def _base():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _cfg(spec="default", **model):
    """The config (a variant of it), with migration OFF unless the test asks for it: D-PILZ-MERGE-REMOTE-01 made share at the drawn m
    the default, and these tests compare the flag's states against none (the rule before) explicitly."""
    cfg, _, _ = _base()
    c = variant_cfg(dict(cfg, phase2=cfg["phase6"]), spec)
    return dict(c, model=dict(c["model"], **dict({"rented_us_migration": "none"}, **model)))


def _P(c, n=4, seed=29, rows=None, put=None):
    _, table, _ = _base()
    t = apply_overrides(table, dict(TEST_ROWS, **(rows or {})))
    names, X = sample(t, n, seed, *sampling_args(c))
    X = X.copy()
    col = {k: j for j, k in enumerate(names)}
    X[:, col["nonfab.rented.rule_u"]] = 0.0  # the rule drawn in every draw (its prob is 1; u at 0 for the edges too)
    for k, v in (put or {}).items():
        if k in col:
            X[:, col[k]] = v
    P = batch.values_batch(t, names, X)
    for k, v in (put or {}).items():
        if k not in col:
            P[k] = v
    return P


def _bit_equal(a, b, path=""):
    if isinstance(a, dict):
        return all(_bit_equal(a[k], b[k], f"{path}.{k}") for k in a if k in b and k != "rented_us")
    if a is None or callable(a):
        return True
    x, y = np.asarray(a), np.asarray(b)
    if x.dtype.kind in "biuf":
        return x.shape == y.shape and bool(np.all((x == y) | (np.isnan(x.astype(float)) & np.isnan(y.astype(float)))))
    return bool(np.all(x.astype(str) == y.astype(str)))


# --- the lag and the ramp ---------------------------------------------------------------------------------------------------------


def test_weight_lag_and_ramp_shape():
    w = us_migration.weight(20, 4, 2.0, 4.0, 1.0)
    assert np.array_equal(w[:6], np.zeros(6))
    assert np.allclose(w[6:11], [0.25, 0.5, 0.75, 1.0, 1.0]) and np.all(w[10:] == 1.0)
    step = us_migration.weight(20, 4, 2.0, 0.0, 1.0)  # no ramp: a step at the lag's end
    assert np.array_equal(step, (np.arange(20) >= 6).astype(float))
    assert not us_migration.weight(20, 20, 0.0, 0.0, 1.0).any()  # the rule never in force: nothing
    lag0 = us_migration.weight(20, 4, 0.0, 2.0, 1.0)
    assert lag0[3] == 0 and lag0[4] == 0.5 and lag0[5] == 1.0
    frac = us_migration.weight(12, 2, 0.5, 0.0, 1.0)  # a fractional lag: from the first step at or after it
    assert np.array_equal(frac, (np.arange(12) >= 3).astype(float))
    W = us_migration.weight(10, np.array([2, 10]), np.array([1.0, 0.0]), np.array([2.0, 0.0]), 1.0)  # per draw
    assert np.allclose(W[0], [0, 0, 0, 0.5, 1, 1, 1, 1, 1, 1]) and not W[1].any()
    assert np.all(np.diff(us_migration.weight(40, 3, 1.5, 7.0, 1.0)) >= 0)  # monotone, in [0, 1]


def test_migrate_guard():
    rented, R = np.array([1.0, 0.5, 0.2]), np.array([1.0, 1.0, 1.0])
    mig, removed = us_migration.migrate(rented, R, np.array([0.0, 0.5, 1.0]), 1.0)
    assert np.allclose(removed, [0.0, 0.5, 0.8]) and np.allclose(mig, [0.0, 0.25, 0.8]) and np.all(mig <= removed)
    mig, removed = us_migration.migrate(np.array([1.0 + 1e-15]), np.array([1.0]), np.array([1.0]), 1.0)  # R below rented: none
    assert mig[0] == 0.0 and removed[0] == 0.0


# --- the model ----------------------------------------------------------------------------------------------------------------------


def test_blank_rows_refuse_to_run():
    """A blank row (as the rows were before D-RS-USS-01b derived them from QS-USS-*) refuses to run under share."""
    cfg, table, grid = _base()
    table = table.copy()
    table.loc["nonfab.rented.us_migr.m_quarter", ["value_low", "value_central", "value_high"]] = ["", "", ""]
    c = _cfg(rented_us_migration="share", rented_us_migr_m="quarter")
    names, X = sample(table, 2, 3, *sampling_args(c))
    with pytest.raises(AssertionError, match="not set"):
        bchina.simulate(batch.values_batch(table, names, X), c, grid)


@pytest.mark.parametrize("clock", us_migration.CLOCKS)
def test_flag_off_and_m_zero_change_nothing(clock):
    """none and share at m = 0: every output bit for bit (the flag's only trace under m = 0 is the zero rented_us series), both clocks."""
    _, _, grid = _base()
    P = _P(_cfg())
    off = bchina.simulate(P, _cfg(), grid)
    z = bchina.simulate(P, _cfg(rented_us_migration="share", rented_us_migr_m="zero", rented_us_migr_clock=clock), grid)
    assert "rented_us" not in off and not z["rented_us"].any()
    assert _bit_equal(off, z)


@pytest.mark.parametrize("clock", us_migration.CLOCKS)
@pytest.mark.parametrize("spec", ["default", "retire_constant", "retire_lifetime", "rented_runoff_none"])
def test_full_migration_restores_the_pool_with_no_rule(spec, clock):
    """m = 1, no lag, no ramp: the leased compute is the pool with no rule (rented_rule none), so the migrated compute is exactly what
    the rule removed; at m = 0.5 it is half of it, never more, at every step and draw."""
    _, _, grid = _base()
    rows = {"nonfab.rented.us_migr.m_cts": 1.0, "nonfab.rented.us_migr.lag_q": 0.0, "nonfab.rented.us_migr.ramp_q": 0.0}
    P = _P(_cfg(spec), rows=rows)
    rule = bchina.simulate(P, _cfg(spec), grid)
    norule = bchina.simulate(P, _cfg(spec, rented_rule="none"), grid)
    full = bchina.simulate(P, _cfg(spec, rented_us_migration="share", rented_us_migr_m="cts", rented_us_migr_clock=clock), grid)
    half = bchina.simulate(P, _cfg(spec, rented_us_migration="share", rented_us_migr_m="half", rented_us_migr_clock=clock), grid)
    removed = norule["rented"] - rule["rented"]
    assert removed.max() > 0, "the rule removes something in these draws"
    assert np.allclose(full["rented"], norule["rented"], rtol=1e-12, atol=0)
    assert np.allclose(full["rented_us"], removed, rtol=1e-9, atol=1e-15)
    assert np.all(half["rented_us"] <= full["rented_us"]) and np.allclose(half["rented_us"], 0.5 * full["rented_us"], rtol=1e-12)
    assert np.all(full["rented"] <= norule["rented"] * (1 + 1e-12))
    assert np.allclose(full["N_Z"] - rule["N_Z"], full["rented_us"], rtol=1e-9, atol=1e-15)


def test_no_double_count_with_the_us_located_share():
    """rule_reach 0 (the rule removes nothing: what stays in reach, the US-located share inside 1 - scope included, is all of it): no
    migration and no change. Likewise the rule not drawn, and stock_scope in_china (no rented compute counted)."""
    _, _, grid = _base()
    on = dict(rented_us_migration="share", rented_us_migr_m="cts")
    for put, spec in (
        ({"nonfab.rented.rule_reach": 0.0}, "default"),
        ({"nonfab.rented.rule_prob": 0.0, "nonfab.rented.rule_u": 0.5}, "default"),
        ({}, "stock_in_china"),
    ):
        P = _P(_cfg(spec), put=put)
        if "nonfab.rented.rule_u" in put:  # _P sets u to 0 first: put it back above the probability
            P["nonfab.rented.rule_u"] = np.full(batch.size(P), 0.5)
        off, mig = bchina.simulate(P, _cfg(spec), grid), bchina.simulate(P, _cfg(spec, **on), grid)
        assert not mig["rented_us"].any(), (spec, put)
        assert _bit_equal(off, mig)


def test_lag_and_ramp_in_the_model():
    """The migrated share follows w(t) on the step clock: nothing before the rule's step + lag; the ramp's share of the removed compute
    after it."""
    _, _, grid = _base()
    rows = {"nonfab.rented.us_migr.m_cts": 1.0, "nonfab.rented.us_migr.lag_q": 2.0, "nonfab.rented.us_migr.ramp_q": 4.0}
    c = _cfg(rented_us_migration="share", rented_us_migr_m="cts", rented_us_migr_clock="step")
    P = _P(c, rows=rows)
    out = bchina.simulate(P, c, grid)
    rule, norule = bchina.simulate(P, _cfg(), grid), bchina.simulate(P, _cfg(rented_rule="none"), grid)
    q = np.asarray(P["nonfab.rented.rule_enact_q"]) + np.asarray(P["nonfab.rented.cut_lag_q"])
    rs = np.broadcast_to(np.rint(q * grid.spq), (batch.size(P),)).astype(int)
    w = us_migration.weight(grid.n, rs, 2.0, 4.0, grid.dt_q)
    assert np.allclose(out["rented_us"], w * np.maximum(norule["rented"] - rule["rented"], 0), rtol=1e-9, atol=1e-15)
    for i in range(batch.size(P)):
        assert not out["rented_us"][i, : rs[i] + int(2 / grid.dt_q)].any()


@pytest.mark.parametrize("clock", us_migration.CLOCKS)
@pytest.mark.parametrize("spec", ["default", "retire_constant", "retire_lifetime", "rented_runoff_none"])
def test_engine_parity_flag_on(spec, clock):
    """china.simulate per draw against bchina (numpy path and kernel path): equal bit for bit, the baseline and three allied texts,
    under both clocks."""
    _, _, grid = _base()
    c = _cfg(spec, rented_us_migration="share", rented_us_migr_m="half", rented_us_migr_clock=clock)
    P = _P(c, n=3, seed=41)
    allied = phase2.specs(c)[0]
    scen = [a for a in ("M", "TC", "M-fold") if a in allied] or list(allied)[:3]
    runs = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            runs[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in scen]
    finally:
        bchina_jit.ON = True
    for x, y in zip(runs[True], runs[False]):
        assert _bit_equal(x, y) and np.array_equal(x.get("rented_us", 0), y.get("rented_us", 0))
    assert runs[True][0]["rented_us"].any()
    for i in range(batch.size(P)):
        base = china.simulate(batch.draw(P, i), c, grid)
        assert np.array_equal(base["rented_us"], runs[False][0]["rented_us"][i])
        bi = {k: (v[i] if isinstance(v, np.ndarray) else v) for k, v in runs[False][0].items() if k in ("N_Z", "rented", "P_Z", "C")}
        assert all(np.array_equal(base[k], bi[k]) for k in bi)
        for a, sb in zip(scen, runs[False][1:]):
            s = china.simulate(batch.draw(P, i), c, grid, allied[a], base=base)
            assert all(np.array_equal(s[k], sb[k][i]) for k in ("N_Z", "rented", "C")), (spec, a, i)


# --- the clock (D-RS-USS-02 item 3) -------------------------------------------------------------------------------------------------


def test_increment_clock_in_the_model_equals_its_definition():
    """increment: migrated(t) = clip(m x sum_s dR(s) x w(t; step s), 0, removed(t)), each increment summed with us_migration.weight
    from its own step (as pipeline/restructure/ussite_clock.py measured it), with removed held at 0 before the rule's step; nothing
    before the rule's step + lag; never more than the step clock's migrated compute where removals only grow after the ramp is done."""
    _, _, grid = _base()
    rows = {"nonfab.rented.us_migr.m_half": 0.5, "nonfab.rented.us_migr.lag_q": 1.0, "nonfab.rented.us_migr.ramp_q": 4.0}
    on = dict(rented_us_migration="share", rented_us_migr_m="half")
    P = _P(_cfg(**on), n=5, seed=7, rows=rows)
    inc = bchina.simulate(P, _cfg(**on, rented_us_migr_clock="increment"), grid)
    stp = bchina.simulate(P, _cfg(**on, rented_us_migr_clock="step"), grid)
    rule, norule = bchina.simulate(P, _cfg(), grid), bchina.simulate(P, _cfg(rented_rule="none"), grid)
    N, T, dt = batch.size(P), grid.n, grid.dt_q
    q = np.asarray(P["nonfab.rented.rule_enact_q"]) + np.asarray(P["nonfab.rented.cut_lag_q"])
    rs = np.broadcast_to(np.rint(q * grid.spq), (N,)).astype(int)
    removed = np.where(np.arange(T) >= rs[:, None], np.maximum(norule["rented"] - rule["rented"], 0.0), 0.0)
    dR = np.diff(removed, axis=1, prepend=0.0)
    want = np.zeros((N, T))
    for s in range(T):
        want += dR[:, s : s + 1] * us_migration.weight(T, np.full(N, s), 1.0, 4.0, dt)
    want = np.clip(0.5 * want, 0.0, removed)
    assert np.allclose(inc["rented_us"], want, rtol=1e-9, atol=1e-12)
    assert inc["rented_us"].any() and not np.array_equal(inc["rented_us"], stp["rented_us"]), "the clocks differ in these draws"
    for i in range(N):
        assert not inc["rented_us"][i, : rs[i] + int(1 / dt)].any()
    assert np.allclose(inc["N_Z"] - rule["N_Z"], inc["rented_us"], rtol=1e-9, atol=1e-15)


def test_increment_clock_by_hand():
    """A removed pool that steps up twice: on the step clock the later step migrates at once; on the increment clock it waits its own
    lag and ramp. A retirement (a fall in removed) leaves the migrated part on the clock of what retired."""
    T, dt = 12, 1.0
    R_nr, rented = np.full(T, 10.0), np.full(T, 10.0)
    rented[2:] -= 2.0  # 2 removed from step 2
    rented[6:] -= 4.0  # 4 more from step 6 (after the ramp of the first is done)
    stp = us_migration.migrated(rented, R_nr, T, 2, 1.0, 2.0, dt, 1.0, "step")
    inc = us_migration.migrated(rented, R_nr, T, 2, 1.0, 2.0, dt, 1.0, "increment")
    assert np.allclose(stp, [0, 0, 0, 1, 2, 2, 6, 6, 6, 6, 6, 6])
    assert np.allclose(inc, [0, 0, 0, 1, 2, 2, 2, 4, 6, 6, 6, 6])
    assert np.allclose(us_migration.migrated(rented, R_nr, T, 2, 0.0, 0.0, dt, 1.0, "increment"), R_nr - rented)
    with pytest.raises(AssertionError, match="rented_us_migr_clock"):
        us_migration.migrated(rented, R_nr, T, 2, 1.0, 2.0, dt, 1.0, "daily")


def test_config_states_and_clock():
    """The config's stated clock (D-RS-USS-02 item 3) and m_cts computed from CTS's one-fifth net cut at rule_reach's central."""
    cfg, table, _ = _base()
    assert cfg["model"]["rented_us_migration"] == "share" and cfg["model"]["rented_us_migr_m"] == "drawn"  # D-PILZ-MERGE-REMOTE-01
    assert cfg["model"]["rented_us_migr_clock"] in us_migration.CLOCKS
    assert variant_cfg(cfg, "us_site_migration_none")["model"]["rented_us_migration"] == "none"  # the rule before
    r = float(load_params(cfg["params_dir"]).loc["nonfab.rented.rule_reach", "value_central"])
    m = float(load_params(cfg["params_dir"]).loc["nonfab.rented.us_migr.m_cts", "value_central"])
    assert m == round(1 - 0.2 / r, 2) == 0.64


def test_clock_must_be_stated():
    """D-RS-USS-02b: no silent fallback; the config must state the clock."""
    with pytest.raises(AssertionError, match="rented_us_migr_clock is not set"):
        us_migration.clock({"rented_us_migration": "share"})
    with pytest.raises(AssertionError, match="not one of"):
        us_migration.clock({"rented_us_migr_clock": "daily"})
    assert us_migration.clock({"rented_us_migr_clock": "increment"}) == "increment"


@pytest.mark.parametrize("lag,ramp", [(1.0, 2.0), (0.0, 3.0), (2.0, 0.0), (0.5, 5.0)])
def test_increment_clock_falling_removed_pool(lag, ramp):
    """D-RS-USS-02b: a removed pool that rises, then falls (a retirement of removed compute) while earlier increments are
    still ramping, then rises again, per draw: the increment clock equals the explicit definition clip(m x sum_s dR(s) x w(t; s), 0,
    removed(t)), each increment summed with us_migration.weight from its own step, in one draw and in a batch alike."""
    T, dt, m, rs = 16, 1.0, 0.6, 2
    removed = np.array([0, 0, 4, 4, 7, 5, 3, 3, 1, 6, 6, 2, 2, 2, 0, 0], dtype=float)
    R_nr = np.full(T, 10.0)
    rented = R_nr - removed
    dR = np.diff(removed, prepend=0.0)
    want = sum(dR[s] * us_migration.weight(T, s, lag, ramp, dt) for s in range(T))
    want = np.clip(m * want, 0.0, removed)
    got = us_migration.migrated(rented, R_nr, T, rs, lag, ramp, dt, m, "increment")
    assert np.allclose(got, want, rtol=0, atol=1e-12) and np.all(got <= removed) and np.all(got >= 0)
    B = us_migration.migrated(
        np.vstack([rented, rented]),
        np.vstack([R_nr, R_nr]),
        T,
        np.array([rs, rs]),
        np.array([lag, lag]),
        np.array([ramp, ramp]),
        dt,
        np.array([m, m]),
        "increment",
    )
    assert np.array_equal(B[0], got) and np.array_equal(B[1], got)


# --- the drawn state (D-PILZ-MERGE-REMOTE-01) ---------------------------------------------------------------------------------------

DRAWN_TEST = {"nonfab.rented.us_migr.m_drawn": [0.1, 0.3, 0.6]}  # a TEST range (the committed row's values are in params/)


def test_drawn_m_is_one_point_state_per_draw():
    """rented_us_migr_m drawn reads nonfab.rented.us_migr.m_drawn per draw: m is (N,), the draws' own values, and each draw's migrated
    compute equals a point-state run at that draw's m (m_cts set to it), bit for bit, on the stated clock."""
    _, _, grid = _base()
    c = _cfg(rented_us_migration="share", rented_us_migr_m="drawn")
    P = _P(c, n=4, seed=43, rows=DRAWN_TEST)
    m, _, _ = us_migration.rows(P, c["model"])
    assert m.shape == (4,) and np.array_equal(m, np.asarray(P["nonfab.rented.us_migr.m_drawn"], dtype=float))
    assert np.all((m >= 0.1) & (m <= 0.6)) and len(set(m)) == 4
    out = bchina.simulate(P, c, grid)
    assert out["rented_us"].any()
    for i in range(4):
        Pi = batch.draw(P, i)
        Pi["nonfab.rented.us_migr.m_cts"] = float(m[i])
        pt = china.simulate(Pi, _cfg(rented_us_migration="share", rented_us_migr_m="cts"), grid)
        assert np.allclose(pt["rented_us"], out["rented_us"][i], rtol=1e-12, atol=1e-15)
        assert np.allclose(pt["N_Z"], out["N_Z"][i], rtol=1e-12, atol=1e-15)


def test_engine_parity_drawn():
    """china.simulate per draw against bchina (numpy and kernel paths) under the drawn state, bit for bit."""
    _, _, grid = _base()
    c = _cfg(rented_us_migration="share", rented_us_migr_m="drawn")
    P = _P(c, n=3, seed=47, rows=DRAWN_TEST)
    runs = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            runs[on] = bchina.simulate(P, c, grid, full=True)
    finally:
        bchina_jit.ON = True
    assert _bit_equal(runs[True], runs[False]) and runs[True]["rented_us"].any()
    for i in range(3):
        s = china.simulate(batch.draw(P, i), c, grid)
        assert all(np.array_equal(s[k], runs[False][k][i]) for k in ("N_Z", "rented", "rented_us", "C"))


def test_drawn_row_read_only_when_selected():
    """core.unread_rows: m_drawn is unread under none and under any other state; read (absent from the map) under share + drawn."""
    from model.core import unread_rows

    cfg, table, _ = _base()
    row = "nonfab.rented.us_migr.m_drawn"
    assert row in table.index and float(table.loc[row, "value_high"]) > float(table.loc[row, "value_low"])  # a ranged row, drawn
    names = list(table.index)
    assert row not in unread_rows(dict(cfg, model=dict(cfg["model"], rented_us_migration="share", rented_us_migr_m="drawn")), names)
    assert row in unread_rows(dict(cfg, model=dict(cfg["model"], rented_us_migration="none")), names)
    assert row in unread_rows(dict(cfg, model=dict(cfg["model"], rented_us_migration="share", rented_us_migr_m="cts")), names)
    assert "nonfab.rented.us_migr.m_quarter" in unread_rows(dict(cfg, model=dict(cfg["model"], rented_us_migr_m="drawn")), names)


@pytest.mark.snapshot
def test_rule_before_reproduces_its_snapshot():
    """The variant us_site_migration_none (the default before D-PILZ-MERGE-REMOTE-01) reproduces the default's snapshot taken before
    it (replicate_headline_40_us_site_migration_none.csv, a byte copy of replicate_headline_40_a5.csv at 1b26f3c4) to 1e-12."""
    import subprocess
    import sys

    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--check", "--variant", "us_site_migration_none"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
