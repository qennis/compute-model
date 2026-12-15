"""pipeline.retal.variance on synthetic data: the Pratt split's shares, the grade-D and family groups, the headline flag, the
headline aggregation over countries, and the Snakefile rule. No real-row computation here."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.retal import variance as V

ROOT = Path(__file__).resolve().parents[1]


def _xy(n=1000, seed=3):
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(
        {
            "rc.k.magnet": rng.normal(size=n),
            "rc.stock.magnet.us": rng.normal(size=n),
            "rc.reroute.magnet.us": rng.normal(size=n),
            "rc.depth.tcb.ann18": rng.normal(size=n),
            "rc.go.us.336111": rng.normal(size=n),
            "rc.share.magnet.us": rng.normal(size=n),
        }
    )
    y = (
        3 * X["rc.k.magnet"]
        + 2 * X["rc.stock.magnet.us"]
        + 1 * X["rc.reroute.magnet.us"]
        + 0 * X["rc.depth.tcb.ann18"]
        + 1 * X["rc.go.us.336111"]
        + rng.normal(scale=0.1, size=n)
    )
    return X, y.to_numpy()


def test_pratt_split_recovers_a_linear_split():
    X, y = _xy()
    var, e, share = V.pratt_split(X.to_numpy(), y)
    assert e / var > 0.99 and share.sum() == pytest.approx(1.0)
    want = np.array([9, 4, 1, 0, 1, 0]) / 15
    assert np.allclose(share, want, atol=0.035)


def test_groups_flag_and_families():
    X, y = _xy()
    grade = {
        "rc.k.magnet": "D",
        "rc.stock.magnet.us": "D",
        "rc.reroute.magnet.us": "C",
        "rc.depth.tcb.ann18": "A",
        "rc.go.us.336111": "B",
        "rc.share.magnet.us": "B",
    }
    a = V.attribute(y, X, grade)
    assert a["grade_d_share"] == pytest.approx(13 / 15, abs=0.035) and a["headline_flag"] == V.FLAG
    assert a["k_share"] == pytest.approx(9 / 15, abs=0.035) and a["stock_share"] == pytest.approx(4 / 15, abs=0.035)
    assert a["rerouting_share"] == pytest.approx(1 / 15, abs=0.035) and a["depth_share"] == pytest.approx(0, abs=0.01)
    total = sum(a[f"{f}_share"] for f, _ in V.FAMILIES) + a["unattributed_share"]
    assert total == pytest.approx(1.0, abs=1e-9)
    assert a["grade_d_share"] + a["not_d_share"] == pytest.approx(a["explained_share"], abs=1e-9)
    b = V.attribute(y, X, {k: "C" for k in grade})
    assert b["grade_d_share"] == 0 and b["headline_flag"] == ""
    assert V.family("rc.tool.asml.stock_weeks") == "stock" and V.family("rc.clock.reroute_q.magnet") == "rerouting"
    assert V.family("rc.clock.sub_full_q.magnet") == "rest" and V.family("rc.stockpile.jp") == "stock"


def test_zero_variance_output():
    X, _ = _xy()
    a = V.attribute(np.zeros(len(X)), X, {})
    assert a["var"] == 0 and a["explained_share"] == 0 and a["headline_flag"] == ""


def test_headline_sums_countries_and_fills_missing_draws():
    D = pd.DataFrame(
        [
            dict(method="registered", case="TCB", line="va_direct", year=1, basis="cumulative", draw=d, usd_bn=v, country=c)
            for d in range(3)
            for c, v in (("US", 1.0 + d), ("JP", 0.5))
        ]
    )
    D = D[~((D.draw == 2) & (D.country == "JP"))]
    y = V.headline(D, "registered", "TCB", 1, "cumulative", 4)
    assert list(y) == [1.5, 2.5, 3.0, 0.0]


def test_variance_rule_follows_retal_dollar():
    s = (ROOT / "workflow" / "Snakefile").read_text()
    rule = s[s.index("rule retal_variance:") :]
    rule = rule[: rule.index("\n\n\n")]
    assert '"validation/results/retal/{version}/MANIFEST.csv"' in rule and "pipeline.retal.variance --version {wildcards.version}" in rule
    assert "OMP_NUM_THREADS=1" in rule
    dol = s[s.index("rule retal_dollar:") :]
    dol = dol[: dol.index("\n\n\n")]
    assert 'ancient("build/checks/params.ok")' not in dol and '"build/checks/params.ok"' in dol
