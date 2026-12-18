"""D-RS-LAGFIX-06 / -06a / -06b: the delay lookup (bseries.lag, phase2.lag) reads a level gap under a flat reference continuously:
(i) every below-the-start level is dated t - (x0[t] - x) / g_back; (ii'') a lag reading that spans a near-flat reference quarter
(a pause the reference recovers from) is at most the level gap / g_avg. Bars (1)-(3) of D-RS-LAGFIX-06."""

from pathlib import Path

import numpy as np
import pytest

from model import bseries, phase2

FIX = Path(__file__).parent / "fixtures" / "lagfix06_spikers_7cb3c624.npz"


def _spikes(d, cut):
    """One-quarter spikes (D-RS-LAGFIX-06 bar (1)): delay at s (cut <= s <= 16) more than 2 months above s - 1 and reversed by more
    than half that rise at s + 1. d in months, rows x quarter steps."""
    d = np.where(np.arange(d.shape[1])[None, :] >= np.asarray(cut)[:, None], d, np.nan)[:, :17]
    a, b = d[:, 1:-1] - d[:, :-2], d[:, 1:-1] - d[:, 2:]
    return ((a > 2) & (b > 0.5 * a)).any(axis=1)


def _old_bseries_lag(cs, c0, basis="level"):
    """bseries.lag as of 7cb3c624 (D-RS-LAGFIX-01 + -02) on references that are non-decreasing (always so under falls_out)."""
    x0, xs = np.log(c0), np.log(cs)
    N, n = x0.shape
    gb0 = bseries._pymax((x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)
    off = bseries.falls_out(x0, gb0) if basis == "falls_out" else None
    if off is not None:
        x0, xs = x0 + off, xs + off
    g_back = bseries._pymax((x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)
    M = np.maximum.accumulate(x0, axis=1)
    out = np.zeros((N, n))
    for i in range(N):
        for t in range(n):
            x = xs[i, t]
            if abs(x - x0[i, t]) <= 1e-12:
                continue
            if x < x0[i, t]:
                hit = np.flatnonzero(M[i, :t] <= x)
                if hit.size:
                    s = hit[-1]
                    tp = s + (x - M[i, s]) / (M[i, s + 1] - M[i, s])
                else:  # the reference is non-decreasing under falls_out
                    tp = (x - x0[i, 0]) / g_back[i]
            else:
                hit = np.flatnonzero(x0[i, t + 1 :] >= x)
                if hit.size:
                    s = t + 1 + hit[0]
                    tp = s - (x0[i, s] - x) / (x0[i, s] - x0[i, s - 1])
                else:
                    tp = n - 1 + (x - x0[i, -1]) / max((x0[i, -1] - x0[i, -5]) / 4.0, 1e-3)
            out[i, t] = t - tp
    return np.clip(out, -bseries.CAP_Q, bseries.CAP_Q)


# --- bar (1): the spikers ------------------------------------------------------------------------------------------------------


def test_the_42_spikers_of_the_export():
    """The 42 s1 spikers of ndaa_fy27_final+retal_tc (export grid-20261209-7cb3c624; full paths rebuilt with bseries.series): the
    frozen old lag reproduces all 42 spikes; the new lag leaves two, draw 59 (a genuine late delay: its reading is unchanged) and
    draw 221 (a +4.8% reference quarter at the 0.5 g_avg edge, not a pause; recorded in D-RS-LAGFIX-06c). D-RS-RCREG-02 (fix B):
    draw 1282, whose cut is at t = 1 in this pre-floor export, reads its below-the-start level from x0[0] and spikes again (as
    D-RS-RCREG-01a found); under the statutory floor no draw reaches that branch."""
    z = np.load(FIX)
    x0, xs, cut, idx = z["x0"], z["xs"], z["cut"], z["idx"]
    old = 3 * _old_bseries_lag(xs, x0, "falls_out")
    assert _spikes(old, cut).all() and len(idx) == 42
    new, _ = bseries.lag(xs, x0, "falls_out")
    left = set(idx[_spikes(3 * new, cut)].tolist())
    assert left == {59, 221, 1282}  # D-RS-RCREG-02: 1282 is fix B's (pre-floor cut at t = 1)
    for i in (59, 221):
        j = int(np.flatnonzero(idx == i)[0])
        assert np.allclose(3 * new[j], old[j], rtol=0, atol=1e-9)  # both read as before: the rule did not touch them
    j = int(np.flatnonzero(idx == 142)[0])  # spike240's example: 0.33 -> 3.83 -> 0.71 months
    assert old[j, 1] > 3.5 and 3 * new[j, 1] < 1.1  # D-RS-RCREG-02 (fix B): 0.87 -> 1.02 months at this pre-floor cut
    for i in range(len(idx)):  # scalar twin, exact
        p, _ = phase2.lag(xs[i], x0[i], "falls_out")
        assert np.array_equal(p, new[i])


def _flat_case(gap=0.02, first=0.001, n=36):
    """A reference flat for its first year (+first, then +0.5% a quarter for three quarters), ~10% a quarter after; the package
    gap below it from quarter 1."""
    g = np.r_[first, 0.005, 0.005, 0.005, np.full(n - 5, 0.10)]
    x0 = np.r_[0.0, np.cumsum(g)]
    return np.exp(x0 - gap * (np.arange(n) >= 1)), np.exp(x0)


def test_flat_reference_has_no_spike():
    for basis in ("falls_out", "level"):
        for gap in (0.01, 0.02, 0.03):
            for first in (0.001, -0.001, 0.003):
                cs, c0 = _flat_case(gap, first)
                d, _ = phase2.lag(cs, c0, basis)
                bd, _ = bseries.lag(cs[None, :], c0[None, :], basis)
                assert np.array_equal(bd[0], d)
                assert not _spikes(3 * d[None, :], [0]).any()
                x0 = np.log(c0)  # a 1-3% gap reads at most gap / g_avg (+ the shift's rounding)
                assert np.all(d[1:17] <= gap / ((x0[-1] - x0[0]) / 35) + 0.01) and np.all(3 * d[1:17] < 1.1)
    cs, c0 = _flat_case(0.02, 0.001)
    assert _spikes(3 * _old_bseries_lag(cs[None, :], c0[None, :], "falls_out"), [0]).any()  # the old lookup spiked here


# --- bar (2): continuity in the sign of the first step ------------------------------------------------------------------------


def _pair(sign, gaps, n=36):
    g = np.r_[sign * 0.001, 0.005, 0.005, 0.005, np.full(n - 5, 0.10)]
    x0 = np.r_[0.0, np.cumsum(g)]
    gap = np.r_[0.0, np.linspace(gaps[0], gaps[1], 4), gaps[1] + (gaps[2] - gaps[1]) * np.minimum(np.arange(1, n - 4) / 4, 1)]
    return np.exp(x0 - gap), np.exp(x0)


def test_first_step_sign_is_continuous():
    for gaps in ((0.01, 0.03, 0.05), (0.02, 0.05, 0.05), (0.01, 0.01, 0.03)):
        (cp, c0p), (cm, c0m) = _pair(+1, gaps), _pair(-1, gaps)
        for basis in ("falls_out", "level"):
            dp, dm = 3 * phase2.lag(cp, c0p, basis)[0], 3 * phase2.lag(cm, c0m, basis)[0]
            assert np.abs(dp - dm).max() <= 0.25, (gaps, basis)
            bp, bm = 3 * bseries.lag(np.vstack((cp, cm)), np.vstack((c0p, c0m)), basis)[0]
            assert np.array_equal(bp, dp) and np.array_equal(bm, dm)
        old_p = 3 * _old_bseries_lag(cp[None, :], c0p[None, :], "falls_out")[0]
        old_m = 3 * _old_bseries_lag(cm[None, :], c0m[None, :], "falls_out")[0]
        assert np.abs(old_p - old_m).max() > 0.25  # the old lookup fails it (the test bites)


# --- bar (3): scalar == vector, flat and dipping references -------------------------------------------------------------------


def test_parity_flat_and_dipping_references():
    rng = np.random.default_rng(20261210)
    N, n = 300, 36
    g = rng.normal(0.08, 0.03, (N, n - 1))
    g[rng.random((N, n - 1)) < 0.15] = rng.uniform(-0.03, 0.01)  # pauses and dips
    g[:, :4] *= (rng.random((N, 1)) < 0.5) * 0.1 + (rng.random((N, 1)) >= 0.5)  # half the rows: a flat first year
    c0 = np.exp(np.concatenate((np.zeros((N, 1)), np.cumsum(g, axis=1)), axis=1))
    cs = c0 * np.exp(-np.abs(rng.normal(0.03, 0.08, (N, n))) * (np.arange(n) >= rng.integers(0, 6, (N, 1))))
    cs[rng.random((N, n)) < 0.05] *= 1.05  # some leads
    for basis in ("level", "falls_out"):
        bd, bb = bseries.lag(cs, c0, basis)
        for i in range(N):
            pd_, pb = phase2.lag(cs[i], c0[i], basis)
            assert np.array_equal(bd[i], pd_) and np.array_equal(bb[i], pb), (basis, i)


def test_smooth_late_slowdown_keeps_the_horizontal_reading():
    """-06b: a reference whose growth decays smoothly (no pause it recovers from) is read horizontally, as before."""
    n = 36
    g = 0.2 * 0.93 ** np.arange(n - 1)  # 0.20 a quarter decaying to ~0.02
    x0 = np.r_[0.0, np.cumsum(g)]
    xs = x0 - 0.6 * (np.arange(n) >= 3) * np.minimum(np.arange(n) / 20, 1)
    cs, c0 = np.exp(xs), np.exp(x0)
    for basis in ("level", "falls_out"):
        d, _ = phase2.lag(cs, c0, basis)
        assert np.allclose(d, _old_bseries_lag(cs[None, :], c0[None, :], basis)[0], rtol=0, atol=1e-12)


# --- the rule before, kept for pins (D-RS-LAGFIX-06c) ---------------------------------------------------------------------------


def test_rule_lagfix02_is_the_lookup_before():
    z = np.load(FIX)
    x0, xs = z["x0"], z["xs"]
    old = _old_bseries_lag(xs, x0, "falls_out")
    d, _ = bseries.lag(xs, x0, "falls_out", "lagfix02")
    assert np.allclose(d, old, rtol=0, atol=1e-12)
    for i in range(len(x0)):
        assert np.array_equal(phase2.lag(xs[i], x0[i], "falls_out", "lagfix02")[0], d[i])


def test_the_config_names_the_rule_and_the_pins_restore_the_one_before():
    import yaml
    from pipeline.runs import pins

    cfg = yaml.safe_load((Path(__file__).parents[1] / "configs" / "toy.yaml").read_text())
    assert phase2.lag_rule(cfg) == "lagfix06" and cfg["variants"]["lag_rule_lagfix02"] == {"lag_rule": "lagfix02"}
    assert phase2.lag_rule(dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "lag_rule"})) == "lagfix06"
    for pin in ("pre_0a0b", "pre_lagfix06"):
        assert phase2.lag_rule(pins.apply_cfg(cfg, pin)) == "lagfix02"
    c = pins.apply_cfg(cfg, "pre_lagfix06")
    # D-RS-A5COMBO-01: pre_lagfix06 is the _cov239c state, before LAGFIX-06 and the cut-start floor: those two keys and nothing else
    assert c["model"]["cut_start_floor"] == "none"
    two = ("lag_rule", "cut_start_floor", *pins.PILZ_BEFORE)  # D-PILZ-MERGE-SMUGGLING-01, -03, -INTEG-06: the PILZ flips came after both states
    assert c["model"]["smuggled_anchor"] == "fab" and c["model"]["smuggled_response"] == "share"
    assert all(c["model"][k] == v for k, v in pins.PILZ_BEFORE.items())
    assert {k: v for k, v in c["model"].items() if k not in two} == {k: v for k, v in cfg["model"].items() if k not in two}


@pytest.mark.snapshot
def test_pre_lagfix06_reproduces_the_default_snapshot_before():
    """The default's snapshot before LAGFIX-06 (replicate_headline_40_cov239c.csv, kept) under --pin pre_lagfix06."""
    import subprocess
    import sys

    root = Path(__file__).parents[1]
    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--check", "--pin", "pre_lagfix06"], cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
