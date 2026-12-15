"""The calibrated reading beside the prior (pipeline.validation.calibrated; D-HC-16, D214): the weights reproduce on a toy, the prior
is unchanged, and the lead never moves without the registered promotion test."""

import math

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy.special import expit

from pipeline.validation import calibrated as c
from pipeline.validation.calibrate import crps_weighted
from pipeline.validation.score_forecasts import crps_ensemble


def test_the_fractional_logistic_recovers_a_known_curve_and_the_noisy_one_on_average():
    f = np.random.default_rng(1).random(4000)
    a, b = c.fit_logistic(f, expit(-0.4 + 1.7 * f))  # the likelihood exactly on the curve: the fit is the curve
    assert a == pytest.approx(-0.4, abs=1e-5) and b == pytest.approx(1.7, abs=1e-5)
    keep = np.random.default_rng(2).random(f.size) < expit(-0.4 + 1.7 * f)  # a 0/1 likelihood (the NROY indicator) around it
    a, b = c.fit_logistic(f, keep.astype(float))
    assert a == pytest.approx(-0.4, abs=0.2) and b == pytest.approx(1.7, abs=0.35)


def test_weights_follow_the_factor_and_a_flat_likelihood_gives_equal_weights():
    f = np.linspace(0, 1, 1001)
    w, fit = c.factor_weights(f, expit(-1 + 2 * f), np.array([0.0, 0.5, 1.0]))
    assert np.allclose(w, expit(np.array([-1.0, 0.0, 1.0])), atol=1e-5) and fit["slope"] == pytest.approx(2, abs=1e-4)
    w, _ = c.factor_weights(f, np.full(f.size, 0.3), f)
    assert np.ptp(w) < 1e-6 and c.ess(w) == pytest.approx(f.size)
    wd, _ = c.factor_weights(f, (f > 0.5).astype(float), np.array([0.05, 0.95]), smoother="deciles")
    assert wd.tolist() == [0.0, 1.0]


def test_the_graded_likelihood_has_no_cut_and_the_registered_reading_is_the_plans():
    g = c.CENTRAL
    assert c.likelihood([0.10], [1.0], g)[0] == pytest.approx(1.0)
    m = np.array([1.0, 0.99, 0.98, 0.95, 0.9, 0.5])
    like = c.likelihood(np.full(m.size, 0.10), m, g)
    assert np.all(np.diff(like) < 0) and like[2] > 0.5 and like[-1] < math.exp(-150)  # graded, no cliff at 0.98; collapse subsumed
    assert c.likelihood([0.10 + c.YEAR1[1]], [1.0], g)[0] == pytest.approx(math.exp(-0.5))
    assert c.likelihood([0.10], [0.9], c.Grading("x", dip=False))[0] == 1.0
    assert c.likelihood([0.10, 0.10], [0.99, 0.97], c.Grading("x", nroy=True)).tolist() == [1.0, 0.0]
    cal = yaml.safe_load(c.PLAN.read_text())["calibration"]
    assert cal["lead"] == "prior" and "sqrt(0.02^2 + 0.02^2)" in cal["likelihood"]["dip"] and "0.95" in cal["counted_once"]
    assert g.dip_edge == 1.0 and g.dip_sd == pytest.approx(math.sqrt(0.02**2 + 0.02**2)) and c.PRE_YMTC == {"etch.service_loss": "0.95"}


def test_the_weighted_statistics_are_the_prior_ones_under_equal_weights():
    x = np.random.default_rng(3).normal(5, 2, 999)
    ones = np.ones(x.size)
    for q in (0.05, 0.5, 0.95):
        assert c.wquantile(x, ones, q) == pytest.approx(float(np.quantile(x, q)), abs=1e-12)
    assert c.wshare(x > 5, ones) == pytest.approx(float(np.mean(x > 5)))
    assert crps_weighted(x, ones, 4.0) == pytest.approx(crps_ensemble(x, 4.0), abs=1e-12)
    w = np.where(x > 5, 2.0, 1.0)  # heavier above 5: the weighted median moves up
    assert c.wquantile(x, w, 0.5) > np.quantile(x, 0.5)


def _toy_frames(n=200):
    rng = np.random.default_rng(4)
    rows = [
        dict(draw=i, allied=a, retaliation=r, series="relative_installed", q_since_cut=k, value=rng.normal(5, 3))
        for i in range(n)
        for a, r in (("M", "TC"), ("M-full", "TC"))
        for k in c.Q_H1
    ]
    draws = pd.DataFrame(rows)
    rd = pd.DataFrame([dict(draw=i, spec=s, bottleneck_mode="min", **{"M|TC|installed|16": rng.normal(5, 3)}) for s in ("default", "x") for i in range(n)])
    return draws, rd


def test_the_prior_columns_are_the_unweighted_canonical_numbers_whatever_the_weights():
    draws, rd = _toy_frames()
    w = np.random.default_rng(5).random(200)
    rows = pd.DataFrame(c.h1_rows(draws, w, [("M", "TC"), ("M-full", "TC")], "t"))
    for r in rows.itertuples():
        x = draws[(draws.allied == r.allied) & (draws.q_since_cut == r.q_since_cut)].sort_values("draw").value
        assert r.prior == float(np.quantile(x, {"p05": 0.05, "p50": 0.5, "p95": 0.95}[r.statistic]))
    flat = pd.DataFrame(c.h1_rows(draws, np.ones(200), [("M", "TC")], "t"))
    assert np.allclose(flat.prior, flat.calibrated, atol=1e-12)
    claims = pd.DataFrame(c.claim_rows(rd, {("default", "min"): w, ("x", "min"): np.ones(200)}, [("M", "TC")], [1, 3], 1e-9, "t"))
    x = claims[claims.spec == "x"]
    assert np.allclose(x.prior, x.calibrated) and claims.prior.tolist() == [
        float(np.mean(g["M|TC|installed|16"] > m + 1e-9)) for s, g in rd.groupby("spec", sort=False) for m in (1, 3)
    ]
    mins = pd.DataFrame(c.claim_min_rows(claims, 0.9))
    assert len(mins) == 2 and (mins.prior == claims.groupby("threshold_months").prior.min().to_numpy()).all()


def test_promotion_never_happens_without_the_registered_test():
    win = lambda name, rho=0.3, s1=0.8: c.item(name, "CRPS", 1.0, s1, rho, "t")
    assert c.verdict([])["lead"] == "prior"
    assert c.verdict([c.item("F1", "CRPS", None, None, 0.5, "t")])["lead"] == "prior"  # pending: nothing scored
    assert c.verdict([win("F1", rho=0.05, s1=0.1)])["lead"] == "prior"  # uninformative: a tie however large
    assert c.verdict([win("F1", s1=0.995)])["lead"] == "prior"  # within 1%: a tie
    assert c.verdict([win("F1"), win("F2", s1=1.3)])["lead"] == "prior"  # one win, one loss
    assert c.verdict([win("F1", s1=0.98), win("F2", s1=0.98), win("F3", s1=1.2)])["reason"] == "the count and the mean skill disagree"
    v = c.verdict([win("F1"), win("F2", rho=-0.2, s1=0.9), c.item("F3", "CRPS", 1.0, 1.0, 0.0, "t")])
    assert v["lead"] == "calibrated" and v["wins"] == 2 and v["losses"] == 0


def test_the_registered_forecasts_are_pending_so_the_prior_leads_today():
    rng = np.random.default_rng(6)
    items = c.forecast_items(np.ones(1000), rng.random(1000))
    assert items and all(i["outcome"] == "pending" for i in items) and c.verdict(items)["lead"] == "prior"
    assert "F6" not in {i["item"] for i in items}  # a fixed probability is not an ensemble


def test_a_spec_takes_the_episodes_own_variant_and_the_bottleneck_rule():
    ymtc = yaml.safe_load(open(c.ROOT / "configs" / "ymtc.yaml"))
    toy = yaml.safe_load(open(c.ROOT / "configs" / "toy.yaml"))
    v1 = c.spec_cfg(ymtc, toy, "spec_v1", "ces")["model"]
    assert v1["service_mode"] == "none" and v1["bottleneck_mode"] == "ces" and "west_nodes" not in v1  # ymtc's spec_v1, not toy's
    fs = c.spec_cfg(ymtc, toy, "fade_single", None)["model"]
    assert fs["service_fade"] == "single" and fs["bottleneck_mode"] == ymtc["model"]["bottleneck_mode"]
    assert c.spec_cfg(ymtc, toy, "default", None)["model"] == ymtc["model"]
    assert c.reads_service_loss(toy, "fade_single") and not c.reads_service_loss(toy, "default") and not c.reads_service_loss(toy, "spec_v1")


def test_the_pre_ymtc_table_restores_only_the_service_loss_high_end():
    pre, now = c._table(True), c._table(False)
    assert pre.loc["etch.service_loss", "value_high"] == "0.95" and now.loc["etch.service_loss", "value_high"] == "0.6"
    diff = (pre[["value_low", "value_central", "value_high"]] != now[["value_low", "value_central", "value_high"]]).any(axis=1)
    assert diff[diff].index.tolist() == ["etch.service_loss"]


def test_the_model_card_prints_the_calibrated_reading_beside_the_prior_never_in_its_place():
    from pipeline.reports.model_card import calibrated_lines

    base = dict(lead="prior", weighting="t", calibrated_se=0.01, ess=900.0)
    hc = pd.DataFrame(
        [
            dict(
                base,
                section="H1",
                statistic="p50",
                q_since_cut=16,
                allied=a,
                retaliation=r,
                spec="default",
                bottleneck_mode="min",
                threshold_months=np.nan,
                prior=p,
                calibrated=p - 0.4,
            )
            for a, r, p in (("M", "TC", 8.9), ("M-fold", "TCf", 8.4), ("M-full", "TC", 0.0))
        ]
        + [
            dict(
                base,
                section="claim",
                statistic="share",
                q_since_cut=16,
                allied="M",
                retaliation="TC",
                spec="default",
                bottleneck_mode="min",
                threshold_months=3,
                prior=0.905,
                calibrated=0.893,
            ),
            dict(base, section="ess", statistic="effective sample size", spec="default", bottleneck_mode="min", prior=1000.0, calibrated=905.0),
            dict(base, section="sensitivity", statistic="p50", q_since_cut=16, allied="M", retaliation="TC", prior=8.9, calibrated=8.5),
        ]
    )
    lines = calibrated_lines(hc, pd.DataFrame([dict(rule="no informative item scored yet")]))
    assert "the **prior** leads" in lines[0] and "8.5 (prior 8.9)" in lines[0] and "905 of 1,000" in lines[0]
    assert "0.905 of draws under the prior" in lines[1] and "Marginal under both readings" in lines[1]
    assert calibrated_lines(pd.DataFrame(), pd.DataFrame()) == []
