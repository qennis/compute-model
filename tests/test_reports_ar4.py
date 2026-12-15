"""Hill-climb block MC, the AR4 items (FIX-055 to FIX-059): the brief and the card report compute in use, the claim to watch's
scenario, what the months measure, the upper tail, the idle-tools assumption and the first-order index as overlapping."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.reports import decision_brief as DB
from pipeline.reports import model_card as MCARD

ROOT = Path(__file__).resolve().parents[1]
RUN = "p6-10a81535e424"  # the canonical run when block MC was written (read only)


@pytest.fixture(scope="module")
def src():
    if not (ROOT / "runs" / RUN / "ROBUSTNESS.csv").exists():
        pytest.skip("the canonical run's files are not here")
    return DB.load(RUN)


def test_compute_in_use_rows_are_in_section_1(src):
    text = "\n".join(DB.section1(src))
    g = src.grid
    for ser, label in DB.MEASURE_TEXT:
        row = next(ln for ln in text.splitlines() if ln.startswith(f"| {label} |"))
        c = DB.cell(src, "M", "TC", 16, series=ser)
        assert f"{DB.band(c)}; > 1: {DB.pct(c.share_over_1)}, > 3: {DB.pct(c.share_over_3)}" in row
    assert "relative_used_flat" in set(g.series)
    assert "installed compute leads" in text
    assert "What the months measure" in text
    assert "`model.idle_tools` false" in text and "`idle_tools`" in text


def test_kept_share_comes_from_d_china_where_the_draws_carry_it(src):
    v = np.log(np.linspace(0.5, 0.85, 1000))
    d = pd.DataFrame(dict(slice="x", draw=range(1000), allied="M", retaliation="TC", series="d_china", q_since_cut=16, value=v))
    rows = [("No further reprioritisation after the cut (x)", "M")]
    line = DB.kept_lines(dataclasses.replace(src, draws=d), rows)[0]
    assert f"keeps {np.median(np.exp(v)):.2f}" in line
    assert "not in run" in DB.kept_lines(dataclasses.replace(src, draws=d.iloc[:0]), rows)[0]


def test_the_upper_tail_names_specs_above_the_band(src):
    m = pd.DataFrame(dict(spec=["default", "wide", "low"], allied="M", retaliation="TC", median=[10.5, 99.0, 1.0]))
    lines = DB.upper_tail_lines(dataclasses.replace(src, spec_medians=m))
    assert "`wide` 99.0" in lines[-1] and "`low`" not in lines[-1] and "`default`" not in lines[-1]


def test_the_claim_to_watch_names_its_scenario():
    hc = pd.DataFrame(
        [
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
                prior=0.957,
                calibrated=0.948,
                calibrated_se=0.008,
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
    )
    out = MCARD.calibrated_lines(hc, pd.DataFrame(), 1000, ("C-B-fast", {"C-A": 0.156, "C-none": 0.109}))
    line = next(x for x in out if "claim to watch" in x)
    assert "certification scenario C-B-fast" in line and "0.16 (C-A), 0.11 (C-none)" in line


def test_cert_watch_reads_the_run(src):
    d, others = MCARD.cert_watch(RUN, src.cfg)
    assert d == "C-B-fast" and list(others)[:2] == ["C-A", "C-none"]
    g = src.grid
    x = g[
        (g.p == "central")
        & (g.smic_op == "defect")
        & (g.series == "relative_installed")
        & (g.allied == "M~C-A")
        & (g.retaliation == "TC")
        & (g.q_since_cut == 16)
    ]
    assert others["C-A"] == pytest.approx(float(x.share_over_3.iloc[0]))


def test_p5out_keeps_china_log_ratio():
    assert '"d_china"' in (ROOT / "model" / "p5out.py").read_text()
