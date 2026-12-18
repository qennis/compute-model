"""Phase 7, block Q4/Q6 (research/Q4/model_handoff.md, research/Q4/Q6/model_handoff.md; docs/phase7/deviations/q4q6.yaml): the chip
stock (the frontier-usable definition, physical and economic retirement, a young starting stock) and the non-fab flows (two growth
phases, the licensed cap, the remote-access rule, lease terminations).

- With every Q4/Q6 flag at its old value the China block is the phase-6 code's, bit for bit: the snapshot
  tests/snapshots/phase7_q4q6_china_p6.npz holds the outputs of the code before the block (commit ad18dec) on the phase-6 parameter
  table, under the first step of the phase-7 chain (variant chain7_phase6) and a few old settings beside it. Made with
  `python -m tests.test_phase7_q4q6 <dir>`, <dir> holding that commit's `model` package copied as `model_old`.
- Each new mechanism's invariants: zero-effect limits, nesting in the old rule, monotonicity, the cap.
- The block's proposals check clean (pipeline.evidence.proposals)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import china
from model.core import load_params, make_grid, sample, used, values
from model.p7out import reference_table
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "tests" / "snapshots" / "phase7_q4q6_china_p6.npz"
KEYS = ("N_Z", "C", "C_used", "C_used_flat", "C_used_trend", "made", "inflow", "rented", "P_Z", "power_bound", "chip_rate", "eta", "slip")
# old settings beside the phase-6 defaults (each on top of chain7_phase6): the code paths of the chip-stock half
OLD = {
    "p6": {},
    "constant": {"retire_mode": "constant", "scarce_life": "none"},
    "young_cost": {"stock_age": "young", "old_power": "cost"},
    "fill": {"licensed_state": "fill"},
    "uniform": {"licensed_state": "uniform", "use_trend": False},
    "leased": {"import_rental": "access", "nonfab": "merged", "eta_mode": "stock"},
}
# scenarios written out here (not read from the config's blocks, which later changes may edit): a full cut with the chip lever, a
# partial one, a licensing concession at once
SCEN = {
    "cut": {"US": 1.0, "NL": 1.0, "JP": 1.0, "CHIPS": 1.0, "sunset": False},
    "partial": {"US": 1.0, "NL": 0.3, "CHIPS": 0.5},
    "conc": {"US": 1.0, "CHIPS": 0.5, "concession_q": 0, "licensed_add": "concession.licensed_add"},
}


def _cfg():
    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    # D-PILZ-MERGE-ALLCOMPUTE-01: the phase-7 block's tests exercise the frontier-usable stock (the default before; variant stock_fu_t2k)
    return variant_cfg(cfg, "stock_fu_t2k")


def _old_runs(simulate, cfg, table, grid):
    """name -> array: the China block's outputs under each old setting, draw and scenario (the snapshot's content)."""
    names, X = sample(table, 2, 23)
    draws = [values(table)] + [values(table, dict(zip(names, x))) for x in X]
    # D-RS-INT-38: chain7_phase6 holds every later change at its old setting; the fade switch (D-RS-FADE-07, ruling 0a) came later,
    # so its rule before (fade_form continuous, variant fade_form_continuous) is pinned here too
    base_cfg = variant_cfg(variant_cfg(cfg, "chain7_phase6"), "fade_form_continuous")
    base_cfg = variant_cfg(base_cfg, "us_site_migration_none")  # D-PILZ-MERGE-REMOTE-01 came later too: its rule before (no migration)
    out = {}
    for o, flags in OLD.items():
        c = base_cfg | {"model": base_cfg["model"] | flags}
        for i, p in enumerate(draws):
            b = simulate(p, c, grid)
            for s, c_a in {"base": None, **SCEN}.items():
                z = b if c_a is None else simulate(p, c, grid, c_a, base=b)
                for k in KEYS:
                    if k in z:
                        out[f"{o}|{i}|{s}|{k}"] = np.asarray(z[k], dtype=float)
                for k, x in z.get("nonfab", {}).items():
                    out[f"{o}|{i}|{s}|nonfab.{k}"] = np.asarray(x, dtype=float)
    return out


@pytest.fixture(scope="module")
def default():
    cfg = _cfg()
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


@pytest.fixture(scope="module")
def draws(default):
    _, table, _ = default
    names, X = sample(table, 8, 41)
    return [values(table)] + [values(table, dict(zip(names, x))) for x in X]


def _with(cfg, **flags):
    return cfg | {"model": cfg["model"] | flags}


# --- (a) the old flags are the old code ------------------------------------------------------------------------------------------


def test_old_flags_reproduce_the_phase6_china_block_bit_for_bit():
    """chain7_phase6 (the phase-7 chain's first step: every later change's setting at its old value) and old settings beside it, on
    the phase-6 parameter table: every output of the China block equals the code before the block (bit for bit on the platform the
    snapshot was made on, macOS; to a relative 1e-12 elsewhere: FIX-017)."""
    cfg = _cfg()
    assert all(cfg["variants"]["chain7_phase6"].get(k) == v for k, v in cfg["variants"]["chip_stock_p6"].items())
    snap = np.load(SNAP)
    old = dict(zip(snap["names"].tolist(), snap["values"]))
    new = _old_runs(china.simulate, cfg, reference_table(cfg), make_grid(cfg["horizon"]))
    assert sorted(new) == sorted(old)
    # FIX-017: to a relative 1e-12, not bit for bit: the snapshot was made on macOS, and SciPy's quantile functions (beta.ppf for the
    # PERT draws) differ by up to 12 ulps on linux/aarch64; on the snapshot's own platform the values are still equal bit for bit
    bad = [k for k in old if not np.allclose(new[k], old[k], rtol=1e-12, atol=0, equal_nan=True)]
    assert not bad, bad[:10]


def test_old_variants_name_the_rule_before(default):
    cfg, _, _ = default
    v, m = cfg["variants"], cfg["model"]
    old = {
        "stock_all": ("stock_def", "all"),
        "retire_lifetime": ("retire_mode", "lifetime"),
        "stock_even": ("stock_age", "even"),
        "nonfab_growth_single": ("nonfab_growth", "single"),
        "licensed_cap_off": ("licensed_cap", False),
        "rented_rule_none": ("rented_rule", "none"),
        "rented_termination_off": ("rented_termination", False),
    }
    for name, (flag, value) in old.items():
        assert v[name] == {flag: value} and m[flag] != value and v["chip_stock_p6"][flag] == value, name
    assert (m["stock_def"], m["fu_threshold"], m["retire_mode"], m["stock_age"], m["stock_idc"]) == ("fu", "T2k", "split", "young", "none")


# --- (b) the frontier-usable stock -----------------------------------------------------------------------------------------------


def _fu_as_all(p, tier="T2k"):
    """A draw in which the frontier-usable stock is every chip: FU starting stock = the all-chips one, every FU share 1, the FU use
    rows equal to the all-chips ones and nothing from the scattered pool."""
    return dict(
        p,
        **{
            f"conv.fu.N_Z0_quarters.{tier}": p["conv.N_Z0_quarters"],
            f"conv.fu.share_new.{tier}": 1.0,
            f"nonfab.licensed.fu_share.{tier}": 1.0,
            f"nonfab.smuggled.fu_share.{tier}": 1.0,
            "nonfab.rented.fu_share": 1.0,
            f"nonfab.compliant.fu_share.{tier}": 1.0,  # block CC's stream (model.compliant stream)
            "conv.fu.use_share": p["conv.use_share"],
            "conv.fu.idle_usable": p["conv.idle_usable"],
            "conv.fu.use_share_end": p["conv.use_share_end"],
            "conv.scattered_usable": 0.0,
        },
    )


@pytest.mark.parametrize(
    "flags", [{}, {"retire_mode": "lifetime"}, {"retire_mode": "constant", "scarce_life": "none"}, {"stock_idc": "high", "fu_threshold": "T10k"}]
)
def test_fu_with_every_share_one_and_the_all_chips_stock_is_the_all_chips_model(default, draws, flags):
    cfg, _, grid = default
    fu, al = _with(cfg, **flags), _with(cfg, **flags, stock_def="all")
    tier = fu["model"]["fu_threshold"]
    for p in draws[:5]:
        q = _fu_as_all(p, tier)
        bf, ba = china.simulate(q, fu, grid), china.simulate(q, al, grid)
        assert np.all(bf["C_scattered"] == 0.0)
        for s, c_a in {"base": None, **SCEN}.items():
            zf = bf if c_a is None else china.simulate(q, fu, grid, c_a, base=bf)
            za = ba if c_a is None else china.simulate(q, al, grid, c_a, base=ba)
            for k in ("N_Z", "C", "C_used", "C_used_flat", "C_used_trend", "rented", "made", "inflow"):
                assert np.array_equal(zf[k], za[k]), (flags, s, k)


def test_fu_counts_what_enters_at_its_share_and_keeps_every_chip_in_the_flows(default, draws):
    """Under fu the counted stock starts at the FU row and grows by each stream at its FU share; made, inflow and the non-fab streams
    stay every chip (what China adds). The threshold switch reads its own rows."""
    cfg, _, grid = default
    off = _with(
        cfg, stock_def="all", retire_mode="constant", scarce_life="none", rented_rule="none", rented_termination=False, compliant_stock0="none"
    )  # block DR: the starting stock as the two rows give it
    on = _with(off, stock_def="fu")
    for p in draws[:4]:
        q = dict(p, **{"conv.rho": 0.0})
        a, f = china.simulate(q, off, grid), china.simulate(q, on, grid)
        assert np.array_equal(a["made"], f["made"]) and np.array_equal(a["inflow"], f["inflow"])
        assert all(np.array_equal(a["nonfab"][k], f["nonfab"][k]) for k in china.nonfab_keys(on["model"]))
        out0 = a["N_Z"][0] / q["conv.N_Z0_quarters"]
        assert np.isclose(f["N_Z"][0], q["conv.fu.N_Z0_quarters.T2k"] * out0, rtol=1e-12)
        w = {
            "licensed": q["nonfab.licensed.fu_share.T2k"],
            "smuggled": q["nonfab.smuggled.fu_share.T2k"],
            "stockpile": q["conv.fu.share_new.T2k"],
            "rented": q["nonfab.rented.fu_share"],
            "compliant": q["nonfab.compliant.fu_share.T2k"],
        }
        adds = q["conv.fu.share_new.T2k"] * f["made"] + sum(w[k] * f["nonfab"][k] for k in china.nonfab_keys(on["model"]))
        assert np.allclose(np.diff(f["N_Z"]), adds[:-1] * grid.dt_q, rtol=1e-9)  # no retirement (rho 0): growth is what enters
        t1 = china.simulate(q, _with(on, fu_threshold="T1k"), grid)
        assert np.isclose(t1["N_Z"][0], q["conv.fu.N_Z0_quarters.T1k"] * out0, rtol=1e-12)


def test_scattered_pool_stands_in_only_up_to_demand_and_zero_is_the_plain_fu_reading(default, draws):
    cfg, _, grid = default
    for p in draws[:5]:
        base = china.simulate(p, cfg, grid)
        assert np.all(base["C_scattered"] >= 0)
        z = china.simulate(p, cfg, grid, SCEN["cut"], base=base)
        use = np.interp(
            grid.year, [grid.year[0], p["conv.use_share_end_yr"]], [p["conv.fu.use_share"], max(p["conv.fu.use_share"], p["conv.fu.use_share_end"])]
        )
        plain = used(z["C"], base["C"], use, p["conv.fu.idle_usable"])
        assert np.all(z["C_used"] >= plain - 1e-12) and np.all(z["C_used"] <= use * base["C"] * (1 + 1e-12))
        q = dict(p, **{"conv.scattered_usable": 0.0})
        z0 = china.simulate(q, cfg, grid, SCEN["cut"], base=china.simulate(q, cfg, grid))
        assert np.allclose(z0["C_used"], used(z0["C"], base["C"], use, p["conv.fu.idle_usable"]), rtol=1e-12, atol=0)
        assert np.allclose(base["C_used"], use * base["C"], rtol=1e-12)  # the baseline uses its use share, whatever the pool


def test_idc_upside_raises_the_starting_stock_by_its_quarters(default, draws):
    cfg, _, grid = default
    for flags, n0, share in (({}, "conv.fu.N_Z0_quarters.T2k", "nonfab.licensed.fu_share.T2k"), ({"stock_def": "all"}, "conv.N_Z0_quarters", None)):
        c = _with(cfg, compliant_stock0="none", **flags)  # block DR's compliant cards add to the same stock (tests/test_demand_response.py)
        for p in draws[:3]:
            p = dict(p, **{"nonfab.rented.rule_prob": 0.0})  # no drawn rule: since D-HC-69 it cuts the leased pool at step 0
            lo, hi = china.simulate(p, c, grid), china.simulate(p, _with(c, stock_idc="high"), grid)
            extra = p["conv.idc_extra"] / p["conv.output_mh100e_q"] * (p[share] if share else 1.0)
            assert np.isclose(hi["N_Z"][0] / lo["N_Z"][0], (p[n0] + extra) / p[n0], rtol=1e-12)  # in quarters of t=0 output


# --- (b) retirement split into physical and economic ---------------------------------------------------------------------------


def test_split_with_no_physical_loss_and_an_endless_economic_life_retires_nothing(default, draws):
    """rho_phys 0, an economic life (and a maximum age) far beyond the horizon, keep_share 0: the stock is the constant rule's at
    rho 0, a stock that retires nothing."""
    cfg, _, grid = default
    # rented_runoff none (v3, D-HC-61): under the run-off a grandfathered cohort reads its age under split and a geometric run-off under
    # constant, which differ by design (tests/test_v3_runoff.py); the retirement rules are compared on the step
    c = _with(cfg, rented_termination=False, rented_rule="none", rented_runoff="none")
    for p in draws[:4]:
        q = dict(p, **{"conv.rho_phys": 0.0, "conv.life_econ_q": 1e9, "conv.life_max_q": 1e6, "conv.keep_share": 0.0, "conv.rho": 0.0})
        s, k = china.simulate(q, c, grid), china.simulate(q, _with(c, retire_mode="constant"), grid)
        assert np.allclose(s["N_Z"], k["N_Z"], rtol=1e-6) and np.allclose(s["C"], k["C"], rtol=1e-6)
        for c_a in SCEN.values():
            zs = china.simulate(q, c, grid, c_a, base=s)
            zk = china.simulate(q, _with(c, retire_mode="constant"), grid, c_a, base=k)
            assert np.allclose(zs["N_Z"], zk["N_Z"], rtol=1e-6)


def test_split_retires_by_age_physical_loss_at_every_age_and_nothing_past_the_maximum(default, draws):
    cfg, _, grid = default
    c = _with(cfg, rented_termination=False, rented_rule="none", stock_age="even")
    p = dict(draws[0], **{"conv.life_econ_q": 1e9, "conv.life_max_q": 1e6, "conv.rho_phys": 0.01})
    s = china.simulate(p, c, grid)
    k = china.simulate(dict(p, **{"conv.rho": 0.01}), _with(c, retire_mode="constant"), grid)
    assert np.allclose(s["N_Z"], k["N_Z"], rtol=1e-6)  # physical loss alone is the constant rule at rho_phys
    young = dict(p, **{"conv.life_econ_q": 30.0, "conv.life_max_q": 35.0, "conv.rho_phys": 0.0})
    a = china.simulate(young, c, grid)
    b = china.simulate(dict(young, **{"conv.life_econ_q": 60.0}), c, grid)
    assert np.all(a["N_Z"] <= b["N_Z"] * (1 + 1e-12)) and a["N_Z"][-1] < b["N_Z"][-1]  # a shorter life retires more
    # nothing older than conv.life_max_q is left: with an economic life of 10 quarters (SD 2.5) a maximum age of 20 removes only the
    # logistic's thin tail past 20 quarters, which a maximum far away keeps
    m = dict(p, **{"conv.life_econ_q": 10.0, "conv.rho_phys": 0.0})
    short = china.simulate(dict(m, **{"conv.life_max_q": 20.0}), c, grid)["N_Z"]
    far = china.simulate(dict(m, **{"conv.life_max_q": 1e6}), c, grid)["N_Z"]
    assert np.all(short <= far * (1 + 1e-12)) and short[-1] < far[-1] and np.allclose(short, far, rtol=1e-2)


def test_scarcity_stretches_a_scenarios_economic_life_only(default, draws):
    """The baseline is the same whatever keep_share (no scarcity in the baseline); a scenario short of chips keeps more of them
    with a larger keep_share, never more than the baseline has; physical loss is not stretched; scarce_life none is no stretch."""
    cfg, _, grid = default
    for p in draws:
        lo, hi = dict(p, **{"conv.keep_share": 0.0}), dict(p, **{"conv.keep_share": 0.6})
        b_lo, b_hi = china.simulate(lo, cfg, grid), china.simulate(hi, cfg, grid)
        assert np.array_equal(b_lo["N_Z"], b_hi["N_Z"]) and np.array_equal(b_lo["C"], b_hi["C"])
        for name, c_a in SCEN.items():
            z_lo, z_hi = china.simulate(lo, cfg, grid, c_a, base=b_lo), china.simulate(hi, cfg, grid, c_a, base=b_hi)
            # D-PILZ-MERGE-SMUGGLING-02: under smuggled_anchor world (the default) the demand response's smuggled channel, a share of a
            # larger stream, can restore a little more for the shorter life (measured at most 0.066% of the stock on these draws, 0
            # under fab or with the response off); exact under the rule before (fab), bounded under the default
            assert np.all(z_hi["N_Z"] >= z_lo["N_Z"] * (1 - 1e-3))
            f = _with(cfg, smuggled_anchor="fab")
            fb_lo, fb_hi = china.simulate(lo, f, grid), china.simulate(hi, f, grid)
            assert np.all(china.simulate(hi, f, grid, c_a, base=fb_hi)["N_Z"] >= china.simulate(lo, f, grid, c_a, base=fb_lo)["N_Z"] * (1 - 1e-12))
            if name != "conc":  # a licensing concession adds imports, so its stock can pass the baseline's with or without scarcity
                assert np.all(z_hi["N_Z"] <= b_hi["N_Z"] * (1 + 1e-12)) and np.all(z_hi["C"] <= b_hi["C"] * (1 + 1e-12))
            fixed = china.simulate(hi, _with(cfg, scarce_life="none"), grid, c_a, base=b_hi)
            assert np.array_equal(fixed["N_Z"], z_lo["N_Z"])
        phys = {"conv.life_econ_q": 1e9, "conv.life_max_q": 1e6}
        lo, hi = dict(lo, **phys), dict(hi, **phys)
        b = china.simulate(lo, cfg, grid)
        z_lo = china.simulate(lo, cfg, grid, SCEN["cut"], base=b)
        z_hi = china.simulate(hi, cfg, grid, SCEN["cut"], base=china.simulate(hi, cfg, grid))
        assert np.allclose(z_lo["N_Z"], z_hi["N_Z"], rtol=1e-9)  # only physical loss left: nothing to stretch


def test_cohort_efficiency_under_split_is_the_spec_when_efficiency_never_degrades(default, draws):
    """eta_mode cohort under retire_mode split: efficiency acts only through the power limit, so with gamma 0 compute is the
    one-efficiency rule's exactly, power-bound or not."""
    cfg, _, grid = default
    stock = _with(cfg, eta_mode="stock")
    for i, p in enumerate(draws[:6]):
        p = dict(p, **{"conv.gamma": 0.0, "conv.P_Z_margin": -0.1 if i % 2 else p["conv.P_Z_margin"]})
        bc, bs = china.simulate(p, cfg, grid), china.simulate(p, stock, grid)
        assert np.array_equal(bc["C"], bs["C"])
        for c_a in SCEN.values():
            assert np.array_equal(china.simulate(p, cfg, grid, c_a, base=bc)["C"], china.simulate(p, stock, grid, c_a, base=bs)["C"])


def test_default_never_beats_the_baseline_and_a_zero_cut_is_the_baseline(default, draws):
    cfg, _, grid = default
    for p in draws:
        base = china.simulate(p, cfg, grid)
        zero = china.simulate(p, cfg, grid, {lever: 0.0 for lever in ("US", "NL", "JP", "CHIPS")}, base=base)
        # D-PILZ-MERGE-REMOTE-01: under US-site migration (the default) the baseline adds the migrated compute after its loop and a
        # scenario reads it with its leased compute, so N_Z and C agree to rounding (about 1e-14), not bit for bit
        assert all(np.allclose(zero[k], base[k], rtol=1e-12, atol=1e-12) for k in ("N_Z", "C", "C_used", "rented"))
        for c_a in (SCEN["cut"], SCEN["partial"]):
            z = china.simulate(p, cfg, grid, c_a, base=base)
            for k in ("N_Z", "C", "C_used", "C_used_flat", "C_used_trend"):
                assert np.all(z[k] <= base[k] * (1 + 1e-12)), k


# --- (b) the non-fab flows ---------------------------------------------------------------------------------------------------------


def test_two_phase_growth_with_one_rate_is_the_single_rate(default, draws):
    cfg, _, grid = default
    for p in draws[:4]:
        q = dict(p, **{f"nonfab.{k}.growth_q_{ph}": p[f"nonfab.{k}.growth_q"] for k in ("rented", "smuggled") for ph in ("near", "late")})
        two, one = china.simulate(q, cfg, grid), china.simulate(q, _with(cfg, nonfab_growth="single"), grid)
        for k in china.NONFAB:
            assert np.allclose(two["nonfab"][k], one["nonfab"][k], rtol=1e-12, atol=0), k
        assert np.allclose(two["N_Z"], one["N_Z"], rtol=1e-12)
    p = dict(draws[0], **{"nonfab.rented.growth_q_near": 0.1, "nonfab.rented.growth_q_late": 0.0})
    r = china.simulate(p, _with(cfg, rented_rule="none"), grid)["nonfab"]["rented"]
    assert np.allclose(r[4:], r[4]) and np.isclose(r[4] / r[0], 1.1**4)  # four quarters near, flat after


def test_licensed_fill_stops_at_the_cap_and_the_ration_state_grows_at_its_own_rate(default, draws):
    cfg, _, grid = default
    # the cap as phase 7 had it: a concession never raises it (phase 8's Q16: tests/test_phase8_sta.py)
    # FX11: the ration state as phase 7 had it, uncapped (licensed_cap true, the rule before; the cap on both: test_demand_response.py)
    # licensed_hk_stock off: the states' own rules (D-PILZ-MERGE-H200-05's Hong Kong landing replaces 2027's flow by design)
    fill = _with(cfg, licensed_state="fill", licensed_cap_rise="none", licensed_hk_stock="off")
    ration = _with(cfg, licensed_state="ration", licensed_cap=True, licensed_hk_stock="off")
    for p in draws:
        sc, unit = china.nonfab_unit(p, fill)  # D-RS-F1R-01: the streams x sc and the cap / unit in the model's unit
        cap = p["nonfab.licensed.cap"] / unit
        base = china.simulate(p, fill, grid)
        start = base["chip_rate"][0]
        for c_a in (None, SCEN["conc"], {"US": 1.0, "concession_q": 2, "licensed_add": "concession.licensed_add"}):
            z = base if c_a is None else china.simulate(p, fill, grid, c_a, base=base)  # the cap binds a concession too
            assert np.sum(z["nonfab"]["licensed"]) * grid.dt_q / start <= cap * (1 + 1e-9)
        assert np.isclose(base["nonfab"]["licensed"][0], min(p["nonfab.licensed.share_fill"] * sc, cap / grid.dt_q) * start)
        flat = p["nonfab.licensed.share_fill"] * sc * start  # the fill state is a step to the cap: flat until it is reached
        assert np.all(base["nonfab"]["licensed"] <= flat * (1 + 1e-12))
        before = np.cumsum(base["nonfab"]["licensed"]) * grid.dt_q / start < cap * (1 - 1e-9)
        assert np.allclose(base["nonfab"]["licensed"][before], flat, rtol=1e-12)
        r = china.simulate(p, ration, grid)["nonfab"]["licensed"]
        assert np.allclose(r, p["nonfab.licensed.share_ration"] * sc * (1 + p["nonfab.licensed.growth_q_ration"]) ** (np.arange(grid.n) * grid.dt_q) * start)
    p = dict(draws[0], **{"nonfab.licensed.share_fill": 0.5, "nonfab.licensed.cap": 0.6, "nonfab.x_unit_mh100e": 0.3, "conv.output_mh100e_q": 0.3})
    lic = china.simulate(p, fill, grid)["nonfab"]["licensed"]
    assert np.isclose(np.sum(lic) * grid.dt_q / lic[0] * 0.5, 2.0) and lic[-1] == 0.0  # the cap of 2 quarters is reached, then nothing


def test_rented_rule_with_probability_zero_changes_nothing_and_cuts_its_reach_when_drawn(default, draws):
    cfg, _, grid = default
    cfg = _with(cfg, rented_us_migration="none")  # D-PILZ-MERGE-REMOTE-01: the rule's own cut, without US-site migration (tested apart)
    none = _with(cfg, rented_rule="none")
    for p in draws[:5]:
        q = dict(p, **{"nonfab.rented.rule_prob": 0.0})
        b, b0 = china.simulate(q, cfg, grid), china.simulate(q, none, grid)
        assert all(np.array_equal(b[k], b0[k]) for k in ("N_Z", "C", "C_used", "rented"))
        z, z0 = china.simulate(q, cfg, grid, SCEN["cut"], base=b), china.simulate(q, none, grid, SCEN["cut"], base=b0)
        assert all(np.array_equal(z[k], z0[k]) for k in ("N_Z", "C", "C_used", "rented"))
        drawn = dict(
            p,
            **{
                "nonfab.rented.rule_u": 0.0,
                "nonfab.rented.rule_prob": 0.5,
                "nonfab.rented.rule_enact_q": 1.0,
                "nonfab.rented.cut_lag_q": 3.0,
                "nonfab.rented.rule_reach": 0.4,
            },
        )
        # the step at the rule's reach is the rule before v3's run-off (rented_runoff none; the run-off: tests/test_v3_runoff.py)
        step = _with(cfg, rented_runoff="none")
        r, r0 = china.simulate(drawn, step, grid), china.simulate(drawn, none, grid)
        t = grid.steps(4.0)
        assert np.array_equal(r["rented"][:t], r0["rented"][:t]) and np.allclose(r["rented"][t:], 0.6 * r0["rented"][t:], rtol=1e-9)
        assert np.allclose(r["nonfab"]["rented"][t:], 0.6 * r0["nonfab"]["rented"][t:], rtol=1e-12)
        zr = china.simulate(drawn, step, grid, SCEN["cut"], base=r)  # a scenario reads the pool from its baseline
        assert np.all(zr["N_Z"] <= r["N_Z"] * (1 + 1e-12))
        ro = china.simulate(drawn, cfg, grid)  # the default's run-off: between the step and no rule
        assert np.array_equal(ro["rented"][:t], r0["rented"][:t])
        assert np.all(ro["rented"][t:] >= r["rented"][t:] * (1 - 1e-12)) and np.all(ro["rented"][t:] <= r0["rented"][t:] * (1 + 1e-12))


def test_termination_zero_changes_nothing_and_drains_the_leased_pool(default, draws):
    cfg, _, grid = default
    off = _with(cfg, rented_termination=False, rented_rule="none")
    on = _with(off, rented_termination=True)
    for p in draws[:5]:
        q = dict(p, **{"nonfab.rented.termination_yr": 0.0})
        a, b = china.simulate(q, on, grid), china.simulate(q, off, grid)
        assert all(np.array_equal(a[k], b[k]) for k in ("N_Z", "C", "C_used", "rented"))
        q = dict(p, **{"nonfab.rented.termination_yr": 0.1})
        a = china.simulate(q, on, grid)
        assert np.all(a["rented"][1:] < b["rented"][1:]) and np.array_equal(a["rented"][:1], b["rented"][:1])


# --- (c) the proposals ----------------------------------------------------------------------------------------------------------


def test_the_blocks_proposals_check_clean():
    from pipeline.evidence import proposals

    problems = [x for x in proposals.check() if x.startswith(("Q4", "Q6"))]
    assert problems == [], problems
    statuses = {p["id"]: p.get("status") for p in proposals.specs() if p["block"] in ("Q4", "Q6")}
    assert all(s in ("adopted", "rejected", "deferred") for s in statuses.values()), [k for k, s in statuses.items() if s is None]


def main(old_dir):
    """Write the snapshot from the code before the block: `old_dir` holds that code's `model` package copied as `model_old`."""
    sys.path.insert(0, str(old_dir))
    from model_old import china as old_china

    cfg = _cfg()
    runs = _old_runs(old_china.simulate, cfg, reference_table(cfg), make_grid(cfg["horizon"]))
    np.savez_compressed(SNAP, names=np.array(list(runs)), values=np.stack(list(runs.values())))
    print(f"snapshot written: {SNAP.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1])


def test_nonfab_unit_puts_the_whole_block_in_the_draws_unit(default, draws):
    """D-RS-F1R-01 / -01a: nonfab_unit output (default) multiplies every non-fab stream by nonfab.x_unit_mh100e / conv.output_mh100e_q
    and converts the licensed cap at conv.output_mh100e_q, on the draw; cap (variant nonfab_unit_cap, F1UNIT's slice) converts
    the cap alone; x_unit (variant nonfab_unit_x) and a config without the key are the rule before, bit for bit. At levels, a stream
    of share s then reads s x 0.30 M H100e a quarter, as its evidence does, whatever the draw's output."""
    cfg, _, grid = default
    assert cfg["model"]["nonfab_unit"] == "output"
    assert cfg["variants"]["nonfab_unit_x"] == {"nonfab_unit": "x_unit"} and cfg["variants"]["nonfab_unit_cap"] == {"nonfab_unit": "cap"}
    q = {"conv.output_mh100e_q": 0.19, "nonfab.x_unit_mh100e": 0.3}
    assert china.nonfab_unit(q, cfg) == (0.3 / 0.19, 0.19)
    assert china.nonfab_unit(q, _with(cfg, nonfab_unit="cap")) == (1.0, 0.19)
    absent = cfg | {"model": {k: v for k, v in cfg["model"].items() if k != "nonfab_unit"}}
    assert china.nonfab_unit(q, absent) == (1.0, 0.3) == china.nonfab_unit(q, _with(cfg, nonfab_unit="x_unit"))
    assert china.nonfab_unit({}, absent) == (1.0, None)  # a phase-6 table has no x_unit row: the rule before does not read it
    plain = _with(cfg, licensed_state="ration", licensed_cap=False, rented_rule="none", demand_response="off")
    for p in draws:
        bx, ba = china.simulate(p, _with(cfg, nonfab_unit="x_unit"), grid), china.simulate(p, absent, grid)
        assert all(np.array_equal(bx[k], ba[k]) for k in ("N_Z", "C", "made", "inflow"))
        assert all(np.array_equal(bx["nonfab"][k], ba["nonfab"][k]) for k in bx["nonfab"])
        # uncapped, no rule, no response: each stream under output is the rule before's x the draw's scale, exactly
        o, x = china.simulate(p, plain, grid), china.simulate(p, _with(plain, nonfab_unit="x_unit"), grid)
        sc = p["nonfab.x_unit_mh100e"] / p["conv.output_mh100e_q"]
        assert np.isclose(o["chip_rate"][0], x["chip_rate"][0], rtol=1e-12)
        for k in o["nonfab"]:
            assert np.allclose(o["nonfab"][k], x["nonfab"][k] * sc, rtol=1e-12, atol=0), k
        # in M H100e (pipeline.levels: x / chip_rate[0] x conv.output_mh100e_q), a baseline stream at t=0 (no reach) is its share x 0.30
        # (the smuggled share row is the stream under smuggled_anchor fab; world, the default, is a share of world volume:
        # tests/test_pilz_smuggling.py, D-PILZ-MERGE-SMUGGLING-01)
        of = china.simulate(p, _with(plain, smuggled_anchor="fab"), grid)
        for k in ("smuggled", "rented", "compliant"):
            z = of if k == "smuggled" else o
            mh = z["nonfab"][k][0] / z["chip_rate"][0] * p["conv.output_mh100e_q"]
            assert np.isclose(mh, p[f"nonfab.{k}.share"] * p["nonfab.x_unit_mh100e"], rtol=1e-12), k
