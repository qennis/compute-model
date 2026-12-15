"""Hill-climb block FX6 (FIX-062, from VM 1a-1d): the card's floors table and binding line carry the brief's Monte Carlo marks, the
claim to watch and the brief's marginal claims use the 2 s.e. rule, the upper tail is marked within the 95th percentile's own Monte
Carlo interval, the card says the check is per share, and one formatter prints shares in both documents."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.reports import decision_brief as DB
from pipeline.reports import model_card as MCARD
from pipeline.reports import verdicts_md

ROOT = Path(__file__).resolve().parents[1]
RUN = "p6-10a81535e424"  # the canonical run block VM checked (read only)


@pytest.fixture(scope="module")
def src():
    if not (ROOT / "runs" / RUN / "ROBUSTNESS.csv").exists():
        pytest.skip("the canonical run's files are not here")
    return DB.load(RUN)


def test_one_share_formatter_rounds_the_exact_share_half_up():
    assert [DB.pct(x) for x in (0.445, 0.005, 0.9, 0.0, 1.0, 0.125, 0.684)] == ["45%", "1%", "90%", "0%", "100%", "13%", "68%"]
    assert DB.pct(float("nan")) == "n/a"
    assert MCARD.DB.pct is DB.pct


def _floors():
    f = pd.DataFrame(
        [
            dict(
                headline=True,
                allied="M",
                retaliation="TC",
                q_since_cut=k,
                measure="installed",
                floor_full=np.nan,
                ceiling_full=np.nan,
                next_threshold=1.0,
                binding_above="a (0.89); b (0.95)",
            )
            for k in (16, 28)
        ]
    )
    v = pd.DataFrame(
        dict(
            claim=["relative delay (installed) > 1 months at 16q, M, TC"],
            verdict=["fragile"],
            robust_false=[False],
            binding_specs=["cert_none (0.37); mechanisms_all (0.59); idle_tools (0.68)"],
            n_binding=[3],
        )
    )
    return v, f


def test_card_floors_table_marks_a_cell_and_lists_its_shares():
    v, f = _floors()
    mc = lambda row, name: ["'> 1 month' smallest share 0.900 against 90%"] if row.q_since_cut == 28 else []  # noqa: E731
    out = verdicts_md.lines(v, f, pd.DataFrame(columns=["spec", "class"]), mc=mc, n_draws=1000, fragile_share=0.7)
    rows = [x for x in out if x.startswith("| hold, none |")]
    assert rows[0].split(" | ")[2] == "none" and rows[1].split(" | ")[2] == "none (MC)"
    note = next(x for x in out if x.startswith("(MC):"))
    assert "hold, none, 28 q, full set: '> 1 month' smallest share 0.900 against 90%" in note and "1,000 draws" in note
    binding = next(x for x in out if x.startswith("Binding specifications"))
    assert "idle_tools (0.68, within MC error of 70%)" in binding and "mechanisms_all (0.59)." not in binding
    assert "mechanisms_all (0.59);" in binding and "cert_none (0.37);" in binding
    # without the check, the table is as before
    plain = verdicts_md.lines(v, f, pd.DataFrame(columns=["spec", "class"]))
    assert not any(x.startswith("(MC)") for x in plain) and "(MC)" not in "".join(plain)


def test_card_marks_fold_none_28q_in_the_default_scenario(src):
    """VM 1c's worst cell: fold, none, 28 quarters, C-B-fast '> 1' rests on a smallest share of exactly 0.900."""
    f = src.floors
    x = f[f.headline & (f.allied == "M-fold") & (f.retaliation == "TCf") & (f.q_since_cut == 28)].iloc[0]
    notes = DB.reading_mc_notes(src.verdicts, src.shares, src.cfg, x, "C-B-fast", src.classes)
    assert "'> 1 month' smallest share 0.900 against 90%" in notes
    # the brief's wrapper gives the same notes
    assert DB.reading_mc(src, x, "C-B-fast") == f" (*within Monte Carlo error*: {'; '.join(notes)})"


def test_claim_to_watch_uses_two_standard_errors():
    def hc(prior, cal, se):
        rows = [
            dict(
                section="H1",
                statistic="p50",
                q_since_cut=16,
                allied="M",
                retaliation="TC",
                spec="default",
                bottleneck_mode="min",
                threshold_months=np.nan,
                prior=10.5,
                calibrated=9.8,
                calibrated_se=np.nan,
                lead="prior",
            ),
            dict(
                section="claim",
                statistic="share",
                q_since_cut=16,
                allied="M",
                retaliation="TC",
                spec="default",
                bottleneck_mode="min",
                threshold_months=3,
                prior=prior,
                calibrated=cal,
                calibrated_se=se,
                lead="prior",
            ),
            dict(
                section="ess",
                statistic="ess",
                q_since_cut=16,
                allied="M",
                retaliation="TC",
                spec="default",
                bottleneck_mode="min",
                threshold_months=np.nan,
                prior=np.nan,
                calibrated=869,
                calibrated_se=np.nan,
                lead="prior",
            ),
            dict(
                section="sensitivity",
                statistic="p50",
                q_since_cut=16,
                allied="M",
                retaliation="TC",
                spec="default",
                bottleneck_mode="min",
                threshold_months=np.nan,
                prior=10.5,
                calibrated=9.5,
                calibrated_se=np.nan,
                lead="prior",
            ),
        ]
        return next(x for x in MCARD.calibrated_lines(pd.DataFrame(rows), pd.DataFrame(), 1000) if "claim to watch" in x)

    assert "Not marginal at the default specification: each reading is more than two standard errors: 0.019 for the prior" in hc(0.957, 0.948, 0.008)
    assert "0.016 calibrated" in hc(0.957, 0.948, 0.008)
    # 0.918 is within 2 x 0.0095 of 0.9 (binomial at the line), 0.917 calibrated is not within 2 x 0.008: one reading
    assert "Marginal under one reading" in hc(0.918, 0.917, 0.008)
    # under the old 0.02 rule 0.915 and 0.885 were both marginal; under 2 s.e. with s.e. 0.005 the calibrated one is not
    assert "Marginal under one reading" in hc(0.915, 0.885, 0.005)
    assert "Marginal under both" in hc(0.91, 0.895, 0.008)


def test_upper_tail_marks_a_median_inside_the_percentiles_interval(src):
    x = np.linspace(0.0, 20.0, 1000)
    d = pd.DataFrame(dict(slice="x", draw=range(1000), allied="M", retaliation="TC", series=DB.SERIES, q_since_cut=16, value=x))
    lo, hi = DB.MC.quantile_interval(x, 0.95)
    c = DB.cell(src, "M", "TC", 16)
    near, far = (float(c.p95) + hi) / 2 if hi > float(c.p95) else hi, hi + 5
    m = pd.DataFrame(dict(spec=["default", "near", "far"], allied="M", retaliation="TC", median=[10.5, near, far]))
    line = DB.upper_tail_lines(dataclasses.replace(src, spec_medians=m, draws=d))[-1]
    assert f"its MC 95% interval up to {DB.f1(hi)}" in line
    assert f"`far` {DB.f1(far)} (" in line and "within MC error" not in line.split("`far`")[1].split(";")[0]
    if near > float(c.p95):
        assert "within MC error of the percentile" in line.split("`near`")[1]


def test_card_says_the_check_is_per_share():
    sh = pd.DataFrame(dict(spec=["a", "b", "a", "b"], bottleneck_mode=["min", "min", "ces", "ces"]))
    t = MCARD.per_share_note(sh)
    assert "4 shares (2 specifications by 2 bottleneck rules)" in t and "per share" in t
    assert MCARD.per_share_note(None) == ""
