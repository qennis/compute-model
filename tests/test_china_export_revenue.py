"""Lane B5: econ/china_econ/export_revenue.py (D-RS-B5-01..03). Synthetic tonnes; no engine run."""

from __future__ import annotations


import numpy as np
import pandas as pd
import pytest

from econ.china_econ import export_revenue as er
from pipeline.paths import data_dir

N = 400
SEED = np.repeat([1, 2], N // 2)
I = np.tile(np.arange(N // 2), 2)


def run(state, tonnes, countries, inputs, **kw):
    t = np.tile(np.asarray(tonnes, dtype=float), (N, 1))
    return er.export_revenue(state, t, countries, inputs, SEED, I, **kw)


def test_uniforms_depend_only_on_draw_id():
    a = er.uniforms("k", SEED, I)
    sub = slice(37, 190)
    b = er.uniforms("k", SEED[sub][::-1], I[sub][::-1])[::-1]
    assert np.array_equal(a[sub], b)
    assert not np.array_equal(a, er.uniforms("other", SEED, I))
    assert ((a >= 0) & (a < 1)).all()


def test_zero_tonnes_zero_usd():
    d = run("S4_policed", [0, 0], ["US", "JP"], ["magnets_civil", "graphite"])
    assert (d[er.COMPONENTS].to_numpy() == 0).all()


def test_direct_within_unit_value_range_and_linear():
    phi = np.ones((N, 1))
    d1 = run("S0q_squeezed", [100], ["US"], ["magnets_civil"], phi=phi)
    d2 = run("S0q_squeezed", [200], ["US"], ["magnets_civil"], phi=phi)
    lo, hi, who = er.uv_range("magnets", "US")
    assert who == "US" and 0 < lo <= hi
    assert (d1.direct_usd >= 100e3 * lo - 1e-6).all() and (d1.direct_usd <= 100e3 * hi + 1e-6).all()
    assert np.allclose(d2.direct_usd, 2 * d1.direct_usd)
    assert (d1.extraterritorial_usd == 0).all()


def test_extraterritorial_only_when_phi_zero():
    d = run("S2_policed", [50], ["JP"], ["magnets_DyTb_SmCo"])  # every class foreign-made: phi = 0
    assert (d.direct_usd == 0).all()
    lo, hi, _ = er.uv_range("magnets", "JP")
    assert (d.extraterritorial_usd > 0).all() and (d.extraterritorial_usd <= 50e3 * hi * 0.8 + 1e-6).all()
    assert (d.price_offset_usd == 0).all()  # no direct tonnes, no world-price effect


def test_price_offset_nonnegative_and_absent_without_episode():
    assert er.premium_params("lfp_hd")[0] == 0
    d = run("S4_policed", [500, 1000, 5], ["US", "KR", "US"], ["ann58_hd_lfp", "graphite", "germanium"])
    assert (d.price_offset_usd >= 0).all()
    d0 = run("S4_policed", [500], ["US"], ["ann58_hd_lfp"])
    assert (d0.price_offset_usd == 0).all()
    assert np.allclose(d.net_usd, d.direct_usd + d.extraterritorial_usd - d.price_offset_usd)


def test_by_block_sums_to_total():
    args = ("S4_policed", [3000, 40, 20000], ["US", "JP", "KR"], ["magnets_civil", "yttrium", "graphite"])
    tot = run(*args)
    bb = run(*args, by_block=True)
    s = bb.groupby(["seed", "i"])[er.COMPONENTS].sum().reset_index()
    m = tot.merge(s, on=["seed", "i"], suffixes=("", "_b"))
    for c in er.COMPONENTS:
        assert np.allclose(m[c], m[c + "_b"])


def test_same_draw_same_values_across_states():
    a = run("S0q_squeezed", [100], ["US"], ["gallium"])
    b = run("S4_policed", [100], ["US"], ["gallium"])
    assert np.allclose(a.direct_usd, b.direct_usd)  # phi = 1 in both, common random numbers


def test_guards():
    with pytest.raises(ValueError):
        run("S4_policed", [-1], ["US"], ["graphite"])
    with pytest.raises(ValueError):
        run("S4_policed", [1], ["US"], ["graphite"], window="year_9")
    with pytest.raises(KeyError):
        run("S4_policed", [1], ["FR"], ["graphite"])


def test_class_split_rules():
    cs = pd.read_csv(er.DATA / "class_split.csv")
    assert (cs[cs.input == "magnets_DyTb_SmCo"].phi_direct == 0).all()
    assert (cs[cs.state == "S0q_squeezed"].phi_direct == 1).all()
    assert cs.phi_direct.between(0, 1).all()


def test_customs_matches_ingested_claim():
    c = pd.read_csv(er.DATA / "customs_b5.csv")
    v = c[(c.input == "magnets") & (c.partner == "WLD") & (c.year == 2024)].value_usd.sum()
    assert abs(v / 1e6 - 2866.053) < 0.01  # evidence XB5-001


STEP = data_dir() / "retal_v2_runs/d438/runs_c_z10/seed1/S4_policed/V2_STEP_DRAWS_LINESUB-sub.npz"


@pytest.mark.skipif(not STEP.exists(), reason="reference run not on this machine")
def test_on_reference_step_draws():
    d = er.from_step_draws(STEP, "S4_policed", 1, "year_1")
    assert len(d) == 2000 and np.isfinite(d[er.COMPONENTS].to_numpy()).all()
    assert (d.direct_usd > 0).all()


def test_customs_net_and_excess_flag():
    d = run("S4_policed", [1500, 1], ["US", "US"], ["ann58_hd_lfp", "magnets_civil"])
    assert np.allclose(d.customs_net_usd, d.direct_usd - d.price_offset_usd)
    assert ((d.excess_usd >= 0) & (d.excess_usd <= d.direct_usd + 1e-6)).all()
    assert (d.excess_usd > 0).all()  # 1,500 t of HD-LFP to the US: far above China's record
    small = run("S4_policed", [1], ["US"], ["magnets_civil"])
    assert (small.excess_usd == 0).all()  # 1 t of magnets: well inside China's record


def test_germanium_episode_spans_both_control_steps():
    prem, f_ep, v0, k0 = er.premium_params("germanium")
    assert er.EPISODES["germanium"] == (2025, 2022) and prem > 1.0  # D-RS-B5-05: China's FOB unit value 2025 / 2022 about 2.5
    assert er.premium_params("gallium")[0] == 0  # still below 2022
