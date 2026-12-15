"""pipeline.econ.replacement_cost (restructure B2; D-RS-B2-01..03): the price path's mapping, arithmetic, draws and grades."""

import numpy as np
import pandas as pd
import pytest

from pipeline.econ import replacement_cost as rc

N = 4000


@pytest.fixture(scope="module")
def table():
    return rc.load_table()


@pytest.fixture(scope="module")
def P():
    return rc.draw_prices(N, seed=7)


def central(table, name):
    return float(table.loc[name, "value_central"])


def test_the_price_rows_cover_every_anchor_both_sides_both_bases(table):
    for side in rc.SIDES:
        for y in range(2024, 2028):
            assert f"repl.buy.{side}.{y}" in table.index
            for h in (1, 2):
                assert f"repl.rent.{side}.{y}H{h}" in table.index
    assert {"repl.decline_yr", "repl.hours_q"} <= set(table.index)
    assert central(table, "repl.hours_q") == 365.25 * 24 / 4


@pytest.mark.parametrize(
    "q, side, basis, want",
    [
        ("2024Q1", "west", "rent", ("repl.rent.west.2024H1", 0)),
        ("2026Q2", "china", "rent", ("repl.rent.china.2026H1", 0)),
        ("2026Q3", "china", "rent", ("repl.rent.china.2026H2", 0)),
        ("2027-Q4", "west", "rent", ("repl.rent.west.2027H2", 0)),
        ("2028Q1", "west", "rent", ("repl.rent.west.2027H2", 1)),
        ("2033Q4", "china", "rent", ("repl.rent.china.2027H2", 24)),
        ("2025Q4", "west", "buy", ("repl.buy.west.2025", 0)),
        ("2029Q2", "china", "buy", ("repl.buy.china.2027", 6)),
    ],
)
def test_a_quarter_takes_its_half_year_or_year_anchor_and_counts_quarters_past_2027(q, side, basis, want):
    assert rc.anchor(q, side, basis) == want


@pytest.mark.parametrize(
    "args, match",
    [
        (("2023Q4", "west"), "no price before"),
        (("2026Q5", "west"), "not a calendar quarter"),
        (("2026", "west"), "not a calendar quarter"),
        (("2026Q1", "us"), "side must be"),
    ],
)
def test_anchor_refuses_what_it_has_no_price_for(args, match):
    with pytest.raises(ValueError, match=match):
        rc.anchor(*args)
    with pytest.raises(ValueError, match="basis must be"):
        rc.anchor("2026Q1", "west", "lease")


def test_cost_is_lost_h100e_times_the_hourly_price_times_hours_in_the_quarter(table):
    lost = np.array([0.0, 1.0, 1e6, -2e5])
    P = {"repl.rent.west.2026H2": np.array([2.0, 2.25, 3.1, 2.25])}
    got = rc.replacement_cost(lost, "2026Q4", "west", P)
    np.testing.assert_allclose(got, lost * P["repl.rent.west.2026H2"] * 2191.5)
    assert got[0] == 0 and got[3] < 0  # no loss, no cost; a gain is a negative cost (never clipped)


def test_buy_basis_is_lost_h100e_times_the_purchase_price_with_no_hours(table):
    lost = np.array([1.0, 10.0])
    got = rc.replacement_cost(lost, "2026Q1", "china", {"repl.buy.china.2026": np.array([27000.0, 30000.0])}, basis="buy")
    np.testing.assert_allclose(got, [27000.0, 300000.0])


def test_after_2027_the_last_anchor_falls_by_the_drawn_decline_compounded_by_quarter(table):
    P = {"repl.rent.china.2027H2": np.array([2.0, 2.0]), "repl.decline_yr": np.array([0.0, 0.25])}
    got = rc.price_per_h100e("2029Q2", "china", P, 2)  # 6 quarters past 2027Q4
    np.testing.assert_allclose(got, [2.0 * 2191.5, 2.0 * 2191.5 * 0.75**1.5])
    with pytest.raises(KeyError, match="has a range but is not in the draws"):
        rc.price_per_h100e("2029Q2", "china", {"repl.rent.china.2027H2": np.array([2.0, 2.0])}, 2)


def test_central_prices_reproduce_the_params_file(table):
    for side in rc.SIDES:
        for q in ("2024Q2", "2025Q3", "2026Q1", "2027Q4"):
            name, _ = rc.anchor(q, side)
            assert rc.price_per_h100e(q, side, None, 1)[0] == pytest.approx(central(table, name) * 2191.5)
            bname, _ = rc.anchor(q, side, "buy")
            assert rc.price_per_h100e(q, side, None, 1, "buy")[0] == pytest.approx(central(table, bname))


def test_draws_are_reproducible_within_their_ranges_and_seed_dependent(table, P):
    again = rc.draw_prices(N, seed=7)
    other = rc.draw_prices(N, seed=8)
    for name in table.index:
        lo, hi = table.loc[name, "value_low"], table.loc[name, "value_high"]
        if lo == "" or lo == hi:
            assert name not in P  # a fixed row is not drawn (hours_q)
            continue
        np.testing.assert_array_equal(P[name], again[name])
        assert not np.array_equal(P[name], other[name])
        assert P[name].min() >= float(lo) - 1e-9 and P[name].max() <= float(hi) + 1e-9


def test_anchors_of_one_group_move_together_and_groups_are_independent(P):
    from scipy.stats import spearmanr

    assert spearmanr(P["repl.rent.west.2024H1"], P["repl.rent.west.2027H2"])[0] > 0.999  # one price level per draw and group
    assert spearmanr(P["repl.buy.china.2024"], P["repl.buy.china.2027"])[0] > 0.999
    for a, b in (
        ("repl.rent.west.2026H2", "repl.rent.china.2026H2"),
        ("repl.rent.west.2026H2", "repl.buy.west.2026"),
        ("repl.rent.china.2026H2", "repl.decline_yr"),
    ):
        assert abs(spearmanr(P[a], P[b])[0]) < 0.06
    assert set(rc.tied_rows().values()) == {f"repl.{b}.{s}.{rc.GROUP_ANCHOR[b]}" for b in rc.BASES for s in rc.SIDES}


def test_per_draw_cost_with_a_draw_table_matches_the_draws_one_by_one(P):
    lost = np.linspace(-1e5, 2e6, N)
    df = pd.DataFrame(P)
    got = rc.replacement_cost(lost, "2027Q1", "west", df)
    np.testing.assert_allclose(got, lost * P["repl.rent.west.2027H1"] * 2191.5)
    seeded = rc.replacement_cost(lost, "2027Q1", "west", seed=7)
    np.testing.assert_allclose(seeded, got)
    with pytest.raises(ValueError, match="or a seed"):
        rc.replacement_cost(lost, "2027Q1", "west")
    with pytest.raises(ValueError, match="draws, expected"):
        rc.replacement_cost(lost[:10], "2027Q1", "west", df)
    with pytest.raises(ValueError, match="1-d"):
        rc.replacement_cost(lost.reshape(2, -1), "2027Q1", "west", df)
    with pytest.raises(ValueError, match="non-finite"):
        rc.replacement_cost(np.r_[lost[:-1], np.nan], "2027Q1", "west", df)


def test_a_year_is_the_sum_of_its_four_quarters_and_refuses_a_missing_quarter(P):
    lost = {f"2026Q{i}": np.full(N, 1000.0 * i) for i in range(1, 5)}
    got = rc.replacement_cost_year(lost, 2026, "china", P)
    want = sum(rc.replacement_cost(v, q, "china", P) for q, v in lost.items())
    np.testing.assert_allclose(got, want)
    del lost["2026Q3"]
    with pytest.raises(ValueError, match="missing"):
        rc.replacement_cost_year(lost, 2026, "china", P)


def test_grades_are_the_weakest_row_read(table):
    assert rc.grade("2026Q3", "west") == "B"  # Silicon Data rows (B), hours A
    assert rc.grade("2024Q1", "west") == "C"  # judgement
    assert rc.grade("2026Q3", "china") == "C"
    assert rc.grade("2028Q1", "west") == "C"  # + repl.decline_yr (judgement)
    assert rc.grade("2026Q3", "west", "buy") == "B"
    assert rc.grade("2027Q1", "west") == "C" and rc.grade("2027Q4", "west") == "C"  # term curve / forward, capped (CHECK_b2)
    assert rc.grade("2027Q2", "china") == "C"


def test_china_2024_purchase_central_is_the_price_paid_in_china_not_the_us_list_price(table):
    # CHECK_b2: 2.75M yuan per 8-GPU H100 server (Q6-3-024) / 8 at the 2024H1 rate, not 280,000 USD / 8
    assert central(table, "repl.buy.china.2024") == round(2_750_000 / 8 / ((7.1885 + 7.2410) / 2))
    assert float(table.loc["repl.buy.china.2024", "value_low"]) == round(20000 / 0.76)  # 910C, Q4 2024 only
    assert "Q4-only" in table.loc["repl.buy.china.2024", "note"]


@pytest.mark.parametrize(
    "side, source, want",
    [
        ("china", "", "china"),
        ("china", "domestic", "china"),
        ("china", "smuggled", "china"),
        ("china", "stockpile", "china"),
        ("china", "rented_abroad", "west"),
        ("west", "", "west"),
    ],
)
def test_rented_abroad_capacity_is_priced_on_the_west_path(side, source, want):
    assert rc.price_side(side, source) == want


def test_price_side_refuses_an_unknown_source_or_side():
    with pytest.raises(ValueError, match="unknown h100e source"):
        rc.price_side("china", "leased")
    with pytest.raises(ValueError, match="side must be"):
        rc.price_side("us")


def test_a_lower_bound_price_sits_below_list_rates_and_purchase_costs(P):
    # Sanity only. West rent centrals per H100e-hour sit below the hyperscaler H100 medians of their periods (RC-001: 7.92; RC-004:
    # 6.26), and a year of rent at the 2026 central is within a factor of three of the 2026 purchase price per H100e (Silicon Data's
    # own rent-or-buy arithmetic puts a year at $3/hr near an H100's price, RC source C-a0125f21c12993ea)
    t = rc.load_table()
    assert central(t, "repl.rent.west.2024H1") < 7.92 and central(t, "repl.rent.west.2025H2") < 6.26
    for side in rc.SIDES:
        rent_year = central(t, f"repl.rent.{side}.2026H2") * 8766
        assert central(t, f"repl.buy.{side}.2026") / 3 < rent_year < central(t, f"repl.buy.{side}.2026") * 3
