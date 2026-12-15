"""Hill-climb block RP (from block MT): the conditional value-of-information file's marks (FIX-076), the card's limitation lines,
and the brief's sentences for the newly listed robustness specs."""

import numpy as np
import pandas as pd


def test_the_conditional_file_marks_unread_and_no_effect_members_and_counts_only_above_the_noise_floor():
    from pipeline.validation.voi import mark_conditional

    RC = pd.DataFrame(
        dict(
            copula_group="china_soften",
            param=["a", "b", "c", "d", "e"],
            decision="x",
            evppi=[0.3, 0.3, 0.3, 0.01, 0.3],
            share_of_evpi=[0.3, 0.3, 0.3, 0.01, 0.3],
            above_noise=[True, True, True, False, True],
        )
    )
    out = mark_conditional(RC, ["b"], {"c": "model.service_fade: subsystems reads the svc.* tables"}, {"e": "a"})
    assert out.moves_decisions.tolist() == [True, False, True, True, True]
    assert out.unread.tolist() == ["", "", "model.service_fade: subsystems reads the svc.* tables", "", ""]
    assert np.allclose(out.counted, [0.3, 0.0, 0.0, 0.0, 0.0])  # no effect, unread, below its floor, tied: not counted
    assert out.evppi.tolist() == RC.evppi.tolist()  # the estimates are kept
    assert len(mark_conditional(RC.iloc[:0], [], {})) == 0


def test_a_held_slice_block_whose_row_is_not_in_the_tables_is_skipped_and_the_paired_change_is_against_the_drawn_setting():
    from model import heldslices as H

    table = pd.DataFrame(dict(value_low=["0.45"], value_central=["0.75"], value_high=["1.6"]), index=["etch.headroom"])
    cfg = dict(
        held_slices=dict(
            blocks=[
                dict(name="etch_headroom", param="etch.headroom", values=[1.0]),
                dict(name="fade_floor", param="svc.scanner_q1.floor", values=[0.3], model=dict(fade_floor="row")),
            ]
        )
    )
    assert [b["name"] for b in H.blocks(cfg, table)] == ["etch_headroom"]
    x = np.arange(40, dtype=float).reshape(4, 10)
    got = {None: {("M", "TC"): x}, 1.0: {("M", "TC"): x + 2.0}}
    R = pd.DataFrame(H.rows("etch_headroom", "etch.headroom", got, [("M", "TC")], [8]))
    assert R.setting.tolist() == ["drawn", "etch.headroom=1"]
    assert R.paired_median_change.tolist() == [0.0, 2.0]
    assert R.p50.tolist() == [float(np.median(x[:, 8])), float(np.median(x[:, 8])) + 2.0]


def test_the_held_slices_and_the_new_specs_print_nothing_for_a_run_without_them(tmp_path):
    from pipeline.reports import decision_brief as DB

    assert DB.held_lines(tmp_path) == []
    assert DB.beside_changes(tmp_path, "min") == {}
    pd.DataFrame(
        [
            dict(block="etch_headroom", param="etch.headroom", setting=s, value=v, allied="M", retaliation="TC", q_since_cut=16, p05=1.0, p50=m, p95=20.0)
            for s, v, m in (("drawn", np.nan, 10.0), ("etch.headroom=0.75", 0.75, 9.0))
        ]
    ).to_csv(tmp_path / "held_slices.csv", index=False)
    (line,) = DB.held_lines(tmp_path)
    assert "0.75: 9.0 (1.0 to 20.0)" in line and "as drawn 10.0" in line and "never averaged" in line


def test_the_card_counts_pert_ranges_near_their_midpoint_and_leaves_out_the_triangular_rows():
    from pipeline.reports.model_card import near_midpoint

    pu = pd.DataFrame(
        dict(
            param=["a", "b", "c", "svc.x.drift_q", "e"],
            value_low=["0", "0", "0", "0", ""],
            value_central=["0.55", "0.5", "0.9", "0.55", "1"],
            value_high=["1", "1", "1", "1", ""],
        )
    )
    assert near_midpoint(pu, {"stochastic": {"triangular": ["svc.*.drift_q"]}}) == 1  # a: near; b: at it (uniform); c: far
