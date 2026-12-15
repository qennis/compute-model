"""Hill-climb block FX8 (FIX-070): block SB's diagnosis in "what history says" is gated on the scored files it rests on."""

from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline.reports import history_idle as HI


def _ymtc(verdict_o1="PASS"):
    return pd.DataFrame(
        [
            dict(observable="out_2026q1", verdict=verdict_o1, directional_flag="model low", record_percentile=0.987, pred_p50=1.258, value=1.9, share_ok=0.70),
            dict(observable="out_2024q4", verdict="PASS", directional_flag=np.nan, record_percentile=0.72, pred_p50=1.11, value=1.24, share_ok=0.95),
            dict(observable="dom_share_added", verdict="PASS", directional_flag="model low", record_percentile=1.0, pred_p50=0.5, value=0.8, share_ok=0.97),
        ]
    )


SMIC = pd.DataFrame([dict(variant="default", growth_p50=1.97, at_central_2_7_or_more=0.13)])


def test_without_the_decomposition_sb_is_a_dated_pointer(tmp_path):
    _ymtc().to_csv(tmp_path / HI.REGISTERED, index=False)
    (line,) = HI.history_lines(SMIC, "p6-later", tmp_path)
    assert "SB.md`, 2026-10-23, on run p6-10a81535e424; not recomputed by any pipeline step" in line
    assert "deepened over years 2-4" in line and "deepens over years 2-4" not in line
    assert "Both histories still pass" in line  # YMTC all PASS, SMIC 1.97x inside 1.3x-5x


def test_the_decomposition_for_this_run_makes_it_current(tmp_path):
    _ymtc().to_csv(tmp_path / HI.REGISTERED, index=False)
    # FIX-072 (after block SD): the file recomputes only the headline's knock-outs, so the diagnosis of the histories stays
    # SB's dated finding on every run, and only the knock-outs read as this run's
    arms = [("default", 10.6, 0.957, 0.0), ("no_fade", 7.9, 0.89, -2.43), ("no_parts_hist", 8.3, 0.88, -1.72), ("no_hist_mech", 4.8, 0.67, -4.99)]
    pd.DataFrame(
        [
            dict(whatif=a, median=m, p_gt3=p, paired_median_change=c, paired_median_change_lo=c - 0.3, paired_median_change_hi=c + 0.3, n_draws=300, run="p6-x")
            for a, m, p, c in arms
        ]
    ).to_csv(tmp_path / HI.SB_FILE, index=False)
    (line,) = HI.history_lines(SMIC, "p6-x", tmp_path)
    assert "SB.md`, 2026-10-23, on run p6-10a81535e424; not recomputed by any pipeline step): in both histories" in line
    assert "on this run (`validation/results/sb_decomposition.csv`, the first 300 draws" in line and "-4.99 months [-5.29, -4.69]" in line
    (other,) = HI.history_lines(SMIC, "p6-y", tmp_path)  # another run's decomposition is not this run's
    assert "not computed for this run" in other and "-4.99" not in other


def test_both_pass_needs_both_scorings_to_pass(tmp_path):
    _ymtc("FAIL").to_csv(tmp_path / HI.REGISTERED, index=False)
    (line,) = HI.history_lines(SMIC, "p6-x", tmp_path)
    assert "Both histories still pass" not in line
    assert not HI.both_pass(_ymtc(), SMIC.assign(growth_p50=1.1))  # SMIC's median below the record's range
    assert not HI.both_pass(_ymtc(), None) and HI.both_pass(_ymtc(), SMIC)
