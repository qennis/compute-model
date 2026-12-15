"""west_perf embodied2 (D356, the FE10-1 repair, W2-01; the default since D309, variant west_perf_embodied2): vintage accounting on the
running peak of the West's level. Synthetic series, plus the replication snapshot under the default."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from model import bseries, phase2

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
CFG = CFG | {"model": CFG["model"] | CFG["variants"]["west_core_buildout"]}  # D-RS-C2-14: west_perf is the build-out's rule; pinned


def _cfg(mode=None):
    return dict(CFG, model={**CFG["model"], **({"west_perf": mode} if mode else {})})


def _perf(g, n):
    return (1 + g) ** np.arange(n)


# a level that rises, holds (base) or dips and comes back to the same level (dip), then grows again
BASE = np.array([1.0, 1.2, 1.4, 1.4, 1.4, 1.4, 1.4, 1.6, 1.8, 2.0])
DIP = np.array([1.0, 1.2, 1.4, 1.0, 0.7, 1.1, 1.4, 1.6, 1.8, 2.0])


def test_the_default_is_embodied2_and_fleet_is_the_named_variant():
    # D309 (D-HC-87): embodied2 became the default; fleet (the rule before) is the variant west_perf_fleet (was: the default stays fleet)
    assert CFG["model"]["west_perf"] == "embodied2"
    assert CFG["variants"]["west_perf_embodied2"] == {"west_perf": "embodied2"}
    assert CFG["variants"]["west_perf_fleet"] == {"west_perf": "fleet"}


def test_a_dip_and_recovery_to_the_same_level_ends_at_the_compute_of_no_dip_with_no_negative_west_delay():
    perf, cfg = _perf(0.08, len(BASE)), _cfg("embodied2")
    c0, cs = phase2.west_perf(BASE, perf, cfg), phase2.west_perf(DIP, perf, cfg)
    back = DIP >= BASE
    back[:3] = False  # the quarters from the recovery on
    assert np.allclose(cs[6:], c0[6:], rtol=0, atol=1e-12) and back[6:].all()
    assert (cs[3:6] < c0[3:6]).all()  # the dip removes compute
    assert np.isclose(cs[4], 0.7 / 1.4 * c0[4])  # pro rata across the vintages
    for basis in ("level", "falls_out"):
        d, _ = phase2.lag(cs, c0, basis)
        assert (d >= -1e-12).all() and (d[3:6] > 0).all() and np.allclose(d[6:], 0.0), (basis, d)
    # FE10-1 (the existing embodied): the same path ends above the no-dip compute, a negative West delay
    ce, ce0 = phase2.west_perf(DIP, perf, _cfg("embodied")), phase2.west_perf(BASE, perf, _cfg("embodied"))
    assert ce[-1] > ce0[-1] and (phase2.lag(ce, ce0, "level")[0] < 0).any()


def test_with_no_perf_growth_embodied2_is_fleet():
    rng = np.random.default_rng(1)
    x = np.cumsum(rng.normal(0.05, 0.2, (6, 12)), axis=1) + 3.0  # rises and falls
    for perf in (np.ones(12), np.full(12, 1.7), np.full((6, 12), 2.5)):
        assert np.allclose(phase2.west_perf(x, perf, _cfg("embodied2")), phase2.west_perf(x, perf, _cfg("fleet")), rtol=1e-14, atol=0)
    assert np.array_equal(phase2.west_perf(x, 1.0, _cfg("embodied2")), x * 1.0)  # perf off (a scalar): fleet's own branch


def test_under_monotone_growth_embodied2_is_embodied():
    rng = np.random.default_rng(2)
    x = 1.0 + np.cumsum(np.maximum(rng.normal(0.05, 0.1, (6, 12)), 0.0), axis=1)  # non-decreasing, with flat quarters
    perf = (1 + rng.uniform(0.0, 0.1, (6, 1))) ** np.arange(12)
    assert np.array_equal(phase2.west_perf(x, perf, _cfg("embodied2")), phase2.west_perf(x, perf, _cfg("embodied")))


def test_batch_equals_per_draw():
    rng = np.random.default_rng(3)
    n = 12
    x0 = 1.0 + np.cumsum(np.abs(rng.normal(0.05, 0.05, (5, n))), axis=1)
    xs = x0 * np.where((np.arange(n) >= 3) & (np.arange(n) < 7), rng.uniform(0.5, 1.0, (5, 1)), 1.0)  # dips and recoveries
    cfg, grid = _cfg("embodied2"), SimpleNamespace(quarter_steps=np.arange(n))
    for P in ({"west.perf_growth_q": 0.07}, {"west.perf_growth_q": rng.uniform(0.0, 0.12, 5)}):
        perf = bseries._perf(P, dict(cfg, model={**cfg["model"], "west_perf_growth": True}), grid)
        ws, w0 = phase2.west_perf(xs, perf, cfg), phase2.west_perf(x0, perf, cfg)
        prow = np.broadcast_to(perf, xs.shape)
        for i in range(5):
            assert np.array_equal(ws[i], phase2.west_perf(xs[i], prow[i], cfg))
            assert np.array_equal(w0[i], phase2.west_perf(x0[i], prow[i], cfg))
        for basis in ("level", "falls_out"):
            db, _ = bseries.lag(ws, w0, basis)
            for i in range(5):
                assert np.array_equal(db[i], phase2.lag(ws[i], w0[i], basis)[0])


def test_growth_missed_in_the_dip_and_built_later_is_new_hardware_at_the_later_perf():
    """Not FE10-1: a level that recovers onto a GROWING baseline builds, above its own prior peak, the growth the baseline built during
    the dip; embodied2 books it at the later quarter's perf (as embodied does on monotone paths), so after the catch-up the West's
    compute is above the baseline's and its delay is negative. Only a recovery to the same level (above) gives the compute of no dip."""
    x0 = np.array([1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9])
    xs = np.array([1.0, 1.1, 1.2, 1.0, 1.0, 1.0, 1.6, 1.7, 1.8, 1.9])
    perf, cfg = _perf(0.08, 10), _cfg("embodied2")
    cs, c0 = phase2.west_perf(xs, perf, cfg), phase2.west_perf(x0, perf, cfg)
    assert np.isclose(cs[6] - c0[6], sum(0.1 * (perf[6] - perf[k]) for k in (3, 4, 5)))
    assert (phase2.lag(cs, c0, "level")[0][6:] < 0).all()


def test_the_fleet_variant_is_byte_identical():
    """fleet (the variant west_perf_fleet since D309) is the rule before, x x perf, bit for bit."""
    rng = np.random.default_rng(4)
    x = np.abs(rng.normal(2.0, 0.5, (4, 12)))
    perf = _perf(0.06, 12)
    for cfg in (_cfg("fleet"), dict(CFG, model={**CFG["model"], **CFG["variants"]["west_perf_fleet"]})):
        assert phase2.west_perf(x, perf, cfg).tobytes() == (x * perf).tobytes()
        assert phase2.west_perf(x[0], perf, cfg).tobytes() == (x[0] * perf).tobytes()


@pytest.mark.snapshot
def test_the_40_draw_replication_is_unchanged():
    """The default (embodied2 since D309) on the canonical run's first 40 draws equals its snapshot (tests/test_snapshots.py's check)."""
    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
