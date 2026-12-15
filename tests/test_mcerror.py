"""Hill-climb block MC (FIX-054, D233): Monte Carlo error in what the reports state (model.mcerror), and the decision brief's use of it."""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pandas as pd

from model import mcerror as MC
from pipeline.reports import decision_brief as DB


def test_mean_se_on_a_known_case():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    m, se, n = MC.mean_se(x)
    assert (m, n) == (3.0, 5)
    assert math.isclose(se, math.sqrt(2.5) / math.sqrt(5))
    assert MC.mean_se(np.array([1.0, np.nan, 3.0]))[2] == 2


def test_a_mean_within_two_se_is_too_close_to_call():
    # the canonical run's M-full, TC cell: mean -0.029, s.e. 0.084
    assert MC.call(-0.029, 0.084, 1000) == "too close to call at 1,000 draws"
    assert MC.call(10.53, 0.14, 1000) == "enact"
    assert MC.call(-0.27, 0.08, 1000) == "no bill"
    assert MC.close(0.159, 0.0, 0.08) and not MC.close(0.161, 0.0, 0.08)
    assert not MC.close(0.0, 0.0, float("nan"))


def test_a_share_at_its_line():
    se = MC.share_se(0.9, 1000)
    assert math.isclose(se, math.sqrt(0.09 / 1000))
    assert MC.share_close(0.9, 0.9, 1000)
    assert MC.share_close(0.9 + 1.9 * se, 0.9, 1000) and not MC.share_close(0.9 + 2.1 * se, 0.9, 1000)
    assert MC.share_close(0.68, 0.7, 1000) and not MC.share_close(0.74, 0.7, 1000)
    assert MC.verdict_lines(0.905, 1.0, 1000, 0.9, 0.7) == ["robust"]
    assert MC.verdict_lines(0.0, 0.095, 1000, 0.9, 0.7) == ["robust false"]
    assert MC.verdict_lines(0.3, 0.6, 1000, 0.9, 0.7) == []
    assert MC.verdict_lines(0.49, 0.95, 1000, 0.9, 0.7) == []  # fragile by the 70% line whichever side of 0.5 it falls
    assert MC.verdict_lines(0.49, 0.95, 1000, 0.9, 0.4) == ["split"]


def test_order_statistic_interval_on_a_known_sample():
    x = np.arange(1, 101, dtype=float)  # X_(i) = i
    lo, hi = MC.quantile_interval(x, 0.5)
    # binomial(100, 0.5): 2.5% point 40, 97.5% point 60 -> X_(40) to X_(61)
    assert (lo, hi) == (40.0, 61.0)
    rng = np.random.default_rng(1)
    cover = 0
    for _ in range(400):
        lo, hi = MC.quantile_interval(rng.normal(size=200), 0.5)
        cover += lo <= 0.0 <= hi
    assert cover / 400 >= 0.92


def _src(draws: pd.DataFrame, dd: pd.DataFrame, flip: pd.DataFrame):
    return SimpleNamespace(draws=draws, depth_decisions=dd, depth_flip=flip, cfg={"stochastic": {"draws": len(draws)}})


def test_the_brief_labels_a_near_zero_cell_too_close_to_call():
    rng = np.random.default_rng(3)
    v = rng.normal(0.0, 2.6, 1000)
    v = v - v.mean() - 0.03  # mean -0.03, s.e. about 0.08: the canonical M-full, TC cell
    draws = pd.DataFrame(dict(allied="M-full", retaliation="TC", series="relative_installed", q_since_cut=16, value=v))
    s = _src(draws, None, None)
    row = pd.Series(
        dict(setting="drawn", allied="M-full", retaliation="TC", q_since_cut=16, threshold_months=0.0, expected_delay=float(v.mean()), choice="no bill")
    )
    txt, used = DB.policy_cell(s, row, None)
    assert "too close to call at 1,000 draws" in txt and "no bill" not in txt and not used
    far = row.copy()
    far["expected_delay"], far["setting"], far["se"], far["n_draws"] = 1.11, "depth=0.5", 0.08, 1000
    assert "(enact; MC s.e. 0.08)" in DB.policy_cell(s, far, None)[0]
    stand = far.drop(["se", "n_draws"])
    txt, used = DB.policy_cell(s, stand, 0.084)
    assert used and "†" in txt
    assert "too close to call" in DB.indifferent_note(s, "M-full, TC")


def test_the_brief_calls_a_crossing_within_mc_error():
    r = SimpleNamespace(
        grid="0.8 0.85 0.9 0.95",
        margins="0.4604 0.1629 -0.2700 -0.8943",
        flip_depth=0.869,
        choice_at_low="enact",
        choice_at_high="no bill",
        margins_se="0.084 0.084 0.084 0.084",
    )
    txt = DB.flip_text(None, r, None)
    assert "within Monte Carlo error" in txt and "0.85" in txt and "depth 0.9 " not in txt
    r.margins = "0.4604 0.3000 -0.2700 -0.8943"
    assert "within Monte Carlo error" not in DB.flip_text(None, r, None)
