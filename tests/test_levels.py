"""Restructure D1: China h100e and gw levels (pipeline/levels/china.py), an output-only post-processor of China block runs.

- the sources rebuilt from a run's flows sum to the run's own stock N_Z at every step (stock_def fu and all, retire_mode split and
  constant, the baseline and a scenario);
- computing the levels changes nothing of the run it reads (its outputs and the draws' parameters, byte for byte), and no module of
  the model imports pipeline.levels, so a model run is the same with or without it;
- the per-draw block (china.simulate) and its batch twin give the same levels;
- the excess a held demand response removes is taken from the youngest licensed and smuggled chips, and the parts still sum;
- the module's own draws (facility watts per H100e) depend on the draw id only, not on the block it is drawn in.
"""

import ast
import functools
import pickle
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bseries, china
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.phase2 import specs
from pipeline.levels import china as lv
from pipeline.levels import extract

ROOT = Path(__file__).resolve().parents[1]


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _P(cfg, n=6, seed=11):
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return bseries.derived(batch.values_batch(table, names, X), cfg)


def _runs(cfg, P, entry="S4281"):
    _, _, grid = _setup()
    allied, _, _ = specs(cfg)
    base = bseries._china(P, cfg, grid)
    return base, bseries._china(P, cfg, grid, allied[entry], base)


def _with(**m):
    cfg, _, _ = _setup()
    return dict(cfg, model=dict(cfg["model"], **m))


@pytest.mark.parametrize("model", [{}, {"stock_def": "all"}, {"retire_mode": "constant"}, {"stock_scope": "in_china"}])
def test_sources_sum_to_the_runs_stock(model):
    cfg = _with(**model)
    _, _, grid = _setup()
    P = _P(cfg)
    base, shock = _runs(cfg, P)
    L = lv.china_levels(P, cfg, grid, base, shock)
    assert lv.check(L) < 1e-12
    inst = L["baseline"]["installed"]
    assert all((inst[k] >= -1e-12).all() for k in lv.SOURCES)
    np.testing.assert_allclose(L["diff"]["installed"]["total"], L["shocked"]["installed"]["total"] - inst["total"])


def test_levels_change_no_output_of_the_run():
    cfg, _, grid = _setup()
    P = _P(cfg)
    base, shock = _runs(cfg, P)
    before = [pickle.dumps(x) for x in (base, shock, P)]
    lv.china_levels(P, cfg, grid, base, shock, draw_ids=np.column_stack([np.zeros(6), np.arange(6)]))
    assert [pickle.dumps(x) for x in (base, shock, P)] == before
    # and a fresh run on the same draws after the call gives the same outputs, byte for byte
    base2, shock2 = _runs(cfg, _P(cfg))
    assert pickle.dumps(base2) == before[0] and pickle.dumps(shock2) == before[1]


def test_the_model_never_imports_the_levels():
    for f in (ROOT / "model").glob("*.py"):
        for node in ast.walk(ast.parse(f.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not any("levels" in n or n.startswith("pipeline") for n in names), f"{f.name} imports {names}"


def test_per_draw_block_gives_the_same_levels():
    cfg, _, grid = _setup()
    P = _P(cfg, n=3, seed=5)
    allied, _, _ = specs(cfg)
    base, shock = _runs(cfg, P)
    rb = [china.simulate(batch.draw(P, i), cfg, grid) for i in range(3)]
    rs = [china.simulate(batch.draw(P, i), cfg, grid, allied["S4281"], base=rb[i]) for i in range(3)]
    keys = ("N_Z", "rented", "made", "nonfab", "C", "C_used_trend", "C_used_flat", "rate0")
    pb, ps = ({k: batch.stack([r[k] for r in runs]) for k in keys} for runs in (rb, rs))
    a, b = lv.china_levels(P, cfg, grid, base, shock), lv.china_levels(P, cfg, grid, pb, ps)
    for lev in a:
        for line in a[lev]:
            for src in a[lev][line]:
                np.testing.assert_allclose(a[lev][line][src], b[lev][line][src], rtol=1e-12, atol=1e-15)


def test_held_response_excess_leaves_licensed_and_smuggled():
    cfg = _with(retire_mode="constant")
    _, _, grid = _setup()
    P = _P(cfg, n=2)
    base, shock = _runs(cfg, P)
    rows = lv.load_rows()
    fake = dict(shock, N_Z=np.asarray(shock["N_Z"]).copy())
    # the run's stock below what its flows rebuild from step 5 on: an excess R removed at step 5, retiring as the rest would have
    R = 0.02 * fake["N_Z"][:, 5]
    keep = (1 - np.asarray(P["conv.rho"], dtype=float)) ** grid.dt_q
    fake["N_Z"][:, 5:] -= R[:, None] * np.broadcast_to(keep, (2,))[:, None] ** np.arange(grid.n - 5)[None, :]
    owned, removed = lv.owned_by_source(P, cfg, grid, fake, base, rows, policy=False)
    ref, _ = lv.owned_by_source(P, cfg, grid, shock, base, rows, policy=False)
    assert (removed[:, 5] > 0).all()
    np.testing.assert_allclose(sum(owned.values()) + np.asarray(shock["rented"]), fake["N_Z"], rtol=1e-12)
    for k in ("domestic", "compliant", "stockpile"):
        np.testing.assert_array_equal(owned[k][:, 5], ref[k][:, 5])


def test_facility_watts_depend_on_the_draw_id_only():
    rows = lv.load_rows()
    ids = np.column_stack([np.full(10, 3), np.arange(10)])
    a, b = lv.facility_w(rows, ids), lv.facility_w(rows, ids[4:7])
    np.testing.assert_array_equal(a[4:7], b)
    lo, _, hi = rows["levels.facility_w_per_h100e"]
    assert ((a >= lo) & (a <= hi)).all()
    assert lv.facility_w(rows) == rows["levels.facility_w_per_h100e"][1]


def test_params_rows_and_gw():
    rows = lv.load_rows()
    assert abs(sum(rows[f"levels.stock0_share.{k}"][1] for k in lv.STOCK0) - 1.0) < 1e-12
    cfg, _, grid = _setup()
    P = _P(cfg, n=3)
    base, _ = _runs(cfg, P)
    ids = np.column_stack([np.zeros(3), np.arange(3)])
    L = lv.china_levels(P, cfg, grid, base, draw_ids=ids)["baseline"]
    w = lv.facility_w(rows, ids)
    np.testing.assert_allclose(L["gw_installed_power"]["total"], L["installed"]["total"] * w[:, None] / 1e3)
    assert L["added_q"]["total"].shape == (3, len(grid.quarter_steps))


def test_extract_arrays_and_gate():
    cfg, table, grid = _setup()
    P, ids = extract.draws(cfg, table, 0, 4, 8, n_total=20)
    names, X = sample(table, 20, 0, *sampling_args(cfg))
    np.testing.assert_array_equal(P["conv.N_Z0_quarters"], X[4:8, names.index("conv.N_Z0_quarters")])
    L = extract.levels_for(P, cfg, grid, ["S4281"], ids)
    A = extract.arrays(L, grid)
    assert A["fu/S4281/diff/installed/total"].shape == (4, len(grid.quarter_steps))
    assert "all/baseline/baseline/installed/domestic" in A and "fu/S4281/shocked/gw_installed_power/total" in A
    g = extract.gate(L)
    assert set(g.stock) == {"fu", "all"} and len(g) == 12  # 2 stocks x 2 dates (t=0, step 1) x 3 readings
    t = lv.long_table(L["fu"]["S4281"], grid, ids, "S4281")
    assert set(t.level) == {"baseline", "shocked", "diff"} and t.value.notna().all()


def test_series_is_the_same_with_the_levels_computed_between():
    """phase2's batch series (what the canonical run reports) on the same draws, before and after the levels read the shared runs."""
    cfg, _, grid = _setup()
    pairs = [("S4281", "R0")] if "R0" in specs(cfg)[1] else [("S4281", "none")]
    P = _P(cfg, n=4, seed=3)
    out1, info1 = bseries.series(P, cfg, grid, pairs, stock_all=True)
    base, shock = _runs(cfg, P)
    lv.china_levels(P, cfg, grid, base, shock)
    out2, info2 = bseries.series(P, cfg, grid, pairs, stock_all=True)
    assert pickle.dumps(out1) == pickle.dumps(out2)
    assert info1.equals(info2)


def test_the_starting_split_is_drawn_per_draw_id_and_sums_to_one():
    rows = lv.load_rows()
    ids = np.column_stack([np.full(200, 1), np.arange(200)])
    sp = lv.stock0_split(rows, ids)
    np.testing.assert_allclose(sum(sp.values()), 1.0, rtol=1e-14)
    assert all(sp[k].std() > 0.01 for k in lv.STOCK0)
    sub = lv.stock0_split(rows, ids[50:60])
    for k in lv.STOCK0:
        np.testing.assert_array_equal(sp[k][50:60], sub[k])
        assert abs(np.median(sp[k]) - rows[f"levels.stock0_share.{k}"][1]) < 0.05
    central = lv.stock0_split(rows, N=3)
    assert all((central[k] == rows[f"levels.stock0_share.{k}"][1]).all() for k in lv.STOCK0)


def test_by_source_status_follows_the_split_grade_and_the_gate_compares_like_dates():
    """D-RS-D1E-01: installed / added_q by source are ok iff the starting split's database grade is A-C; in-use by source (allocated)
    and gw (derived) stay provisional; totals ok. Checked at the tree's grade and at a forced D (the D-RS-D1-05 state)."""
    cfg, table, grid = _setup()
    P, ids = extract.draws(cfg, table, 0, 0, 4, n_total=20)
    L = extract.levels_for(P, cfg, grid, ["S4281"], ids)
    sg = lv.split_grade()
    assert sg in ("A", "B", "C", "D", "none")
    for g_ in (sg, "D", "none", "C"):
        t = lv.long_table(L["fu"]["S4281"], grid, ids, "S4281", split_grade_=g_, split_rule_ok_=True)
        by = t[t.source != ""]
        assert (by.grade == g_).all()
        hard = by[(by.axis == "gw") | by.line.str.startswith("in_use")]
        assert len(hard) and (hard.status == "provisional").all()
        soft = by[(by.axis == "h100e") & ~by.line.str.startswith("in_use")]
        assert len(soft) and (soft.status == ("ok" if g_ in ("A", "B", "C") else "provisional")).all()
        assert (t[(t.source == "") & (t.axis == "h100e")].status == "ok").all()
    assert (lv.long_table(L["fu"]["S4281"], grid, ids, "S4281").grade[lambda x: x != ""] == sg).all()
    # D-RS-D1E-04: at grade C a split whose rows fail the range rule stays provisional
    t = lv.long_table(L["fu"]["S4281"], grid, ids, "S4281", split_grade_="C", split_rule_ok_=False)
    assert (t[(t.source != "") & (t.axis == "h100e")].status == "provisional").all()
    assert (t[(t.source == "") & (t.axis == "h100e")].status == "ok").all()


def test_range_rule_ok_reads_the_derivation(tmp_path):
    """D-RS-D1E-04: CONVENTIONS.md section 2 read from a judgement's args: the prior's central and no narrowing hold; a move or a
    narrowing holds only on one grade-A row or two grade-A/B rows recorded as independent; no prior cannot be shown."""
    import json

    ev = tmp_path / "e.csv"
    # D-RS-RRFIX-01: an id counts only on the row's basis, so the fixture's rows state a unit (row x is a share: dimensionless)
    ev.write_text("evidence_id,grade,unit\nA1,A,dimensionless\nB1,B,dimensionless\nB2,B,dimensionless\nC1,C,dimensionless\n")
    d = tmp_path / "d.csv"
    rows = tmp_path / "parameter_rows.csv"
    rows.write_text("param_id,unit\nx,share\n")

    def ok(args):
        a = json.dumps(args).replace('"', '""')
        d.write_text(f'param_id,method,function,evidence_ids,args,reason\nx,judgement,f,,"{a}",r\n')
        return lv.range_rule_ok("x", d, ev, rows)

    prior = ["0.5", "0.61", "0.72"]
    v = lambda lo, c, hi, **k: {"value_low": lo, "value_central": c, "value_high": hi, "prior": prior, **k}  # noqa: E731
    assert ok(v("0.45", "0.61", "0.72"))  # widened, central kept
    assert not ok(v("0.55", "0.61", "0.72"))  # narrowed, no basis
    assert not ok(v("0.45", "0.539", "0.72"))  # moved, no basis
    assert not ok(v("0.45", "0.539", "0.72", move_basis={"evidence_ids": ["B1", "B2"], "independent": False}))
    assert ok(v("0.45", "0.539", "0.72", move_basis={"evidence_ids": ["B1", "B2"], "independent": True}))
    assert not ok(v("0.45", "0.539", "0.72", move_basis={"evidence_ids": ["B1", "C1"], "independent": True}))
    assert ok(v("0.45", "0.539", "0.72", move_basis={"evidence_ids": ["A1"]}))
    assert not ok({"value_low": "0.45", "value_central": "0.61", "value_high": "0.72"})
    assert not lv.range_rule_ok("missing", d, ev)
    assert lv.split_rule_ok() in (True, False)


def test_range_rule_ok_counts_only_ids_on_the_rows_basis(tmp_path):
    """D-RS-RRFIX-01 (CHECK_STOCK0_FABLE.csv S0-F03): an A/B id counts toward a move only when it states a quantity
    on the row's basis (its unit, or a registered conversion graded at its worst input); a conversion and its own input are one
    source."""
    import json

    ev = tmp_path / "e.csv"
    ev.write_text(
        "evidence_id,grade,unit,source_id,depends_on\n"
        "AUSD,A,1e9*USD,S1,\n"  # NVIDIA's filed dollars: off a units basis
        "ANOU,A,,S1b,\n"  # A with no unit: cannot be shown on basis
        "ACH,A,chips,S2,\n"  # A units: on basis
        "BPRICE,B,USD,S3,\n"  # a B price
        "CONV,A,chip,S4,AUSD;BPRICE\n"  # dollars -> units through the B price: counts as B
        "BU1,B,H100e,S5,\n"
        "BU2,B,chip,S6,\n"
        "BU3,B,chip,S7,BU1\n"
    )  # a conversion of BU1: one source with it
    d = tmp_path / "d.csv"
    rows = tmp_path / "parameter_rows.csv"
    rows.write_text("param_id,unit\nlevels.stock0_share.x,share\nu,chips\n")

    def ok(ids, independent=False, param="levels.stock0_share.x"):
        a = {
            "value_low": "0.45",
            "value_central": "0.539",
            "value_high": "0.72",
            "prior": ["0.5", "0.61", "0.72"],
            "move_basis": {"evidence_ids": ids, "independent": independent},
        }
        a = json.dumps(a).replace('"', '""')
        d.write_text(f'param_id,method,function,evidence_ids,args,reason\n{param},judgement,f,,"{a}",r\n')
        return lv.range_rule_ok(param, d, ev, rows)

    assert not ok(["AUSD"])  # an off-basis A id fails
    assert not ok(["AUSD", "ANOU"], True)  # ... and an A id with no unit counts for nothing
    assert ok(["ACH"])  # an on-basis A passes
    assert ok(["ACH"], param="u")  # the row's own unit (parameter_rows.csv) is its basis
    assert not ok(["AUSD"], param="u")
    assert not ok(["CONV"])  # a conversion through a B input counts as B ...
    assert not ok(["CONV", "AUSD", "BPRICE"], True)  # ... and with its own inputs it is one source
    assert ok(["CONV", "BU2"], True)  # two independent on-basis B pass
    assert ok(["BU1", "BU2"], True)
    assert not ok(["BU1", "BU2"], False)  # ... only when recorded as independent
    assert not ok(["BU1", "BU3"], True)  # a conversion and its own input are one source


def test_grid_reason_code_carries_the_split_rule():
    """grid.build.reason_code: the by-source code goes on China h100e by-source cells unless the split is graded A-C and its rows
    hold the range rule (D-RS-D1E-01, -04); totals never carry it."""
    from grid import build as gb

    saved = list(gb._SPLIT_GRADE)
    r_src = {"side": "china", "axis": "h100e", "line": "domestic", "status": "ok"}
    r_tot = {"side": "china", "axis": "h100e", "line": "installed", "status": "ok"}
    try:
        for grade, rule, code in (("C", True, False), ("C", False, True), ("D", True, True), ("none", False, True), ("B", True, False)):
            gb._SPLIT_GRADE[:] = [grade, rule]
            rc = gb.reason_code(r_src, {}, True)
            assert ("by source:" in rc) == code, (grade, rule, rc)
            assert "by source:" not in gb.reason_code(r_tot, {}, True)
    finally:
        gb._SPLIT_GRADE[:] = saved


def test_split_grade_is_the_worst_of_the_three_rows(tmp_path):
    f = tmp_path / "g.csv"
    base = "param_id,name,context,method,grade,grade_cap_reason\n"
    rows = {"domestic": "C", "smuggled": "B", "licensed": "C"}
    f.write_text(base + "".join(f"levels.stock0_share.{k},x,main,judgement,{g},\n" for k, g in rows.items()))
    assert lv.split_grade(f) == "C"
    f.write_text(base + "".join(f"levels.stock0_share.{k},x,main,judgement,{'D' if k == 'licensed' else g},\n" for k, g in rows.items()))
    assert lv.split_grade(f) == "D"
    f.write_text(base + "levels.stock0_share.domestic,x,main,judgement,C,\n")
    assert lv.split_grade(f) == "none"
    f.write_text(base + "".join(f"levels.stock0_share.{k},x,main,judgement,{'none' if k == 'smuggled' else g},\n" for k, g in rows.items()))
    assert lv.split_grade(f) == "none"


def test_the_gate_compares_like_dates():
    cfg, table, grid = _setup()
    P, ids = extract.draws(cfg, table, 0, 0, 4, n_total=20)
    L = extract.levels_for(P, cfg, grid, ["S4281"], ids)
    g = extract.gate(L)
    end = g.compared_with == "Q4 end-2026"
    assert end.sum() == len(g) // 2 and g[end].date.str.contains("t=0").all() and g[~end].date.str.contains("step 1").all()
    assert (g[end].q4_p50 == 4.14).all() and (g[~end].q4_p50 == 4.65).all()
    assert (g.p50_within_q4_p10_p90 == ((g.p50 >= g.q4_p10) & (g.p50 <= g.q4_p90))).all()


# --- D-RS-D1T-01: the starting stock is dated at the model's t=0, the start of 2027Q1 (end-2026) ---------------------------------------


def test_t0_is_the_start_of_2027q1_and_step_0_carries_2027q1s_flows():
    """The model's calendar: step 0 is labelled 2027Q1 and starts at 2027.0; its domestic inflow is conv.output_mh100e_q, Q4's
    2027Q1 output (the `dom` draw Q4 adds as 2027Q1's additions), not 2027Q2's; a level is the stock before its step's inflow, so the
    level at step 1 (label 2027Q2) is the first that holds 2027Q1's additions."""
    cfg, table, grid = _setup()
    assert grid.labels[0] == "2027Q1" and grid.year[0] == 2027.0
    P, ids = extract.draws(cfg, table, 1, 0, 6, n_total=20)
    c = dict(cfg, model=dict(cfg["model"], stock_def="all"))
    z = bseries._china(P, c, grid)
    out = np.asarray(P["conv.output_mh100e_q"], dtype=float)
    # the unit (FIX-102): one quarter of t=0 output is conv.output_mh100e_q, and step 0's domestic inflow is exactly one such quarter,
    # i.e. 2027Q1's output (a definition, true before D-RS-D1T-01 too; the calendar is what the checks below pin)
    made = np.asarray(z["made"], dtype=float) / np.asarray(z["rate0"], dtype=float)[:, None] * out[:, None]
    np.testing.assert_allclose(made[:, 0], out, rtol=1e-12)
    rows = lv.load_rows()
    L = lv.china_levels(P, c, grid, z, draw_ids=ids, rows=rows)["baseline"]
    inst = L["installed"]
    owned = lambda d, t: sum(d[k][:, t] for k in lv.OWNED)  # noqa: E731
    # two-sided timing check: the owned level at step 1 is exactly the survivors of the t=0 stock under the run's own retirement (the
    # same run with nothing entering: the rebuild with every flow zeroed) plus step 0's entries, so step 0's inflow is in the level at
    # step 1 and not at step 0 (it would fail if the inflow entered a step early or late)
    z0 = dict(z, made=np.zeros_like(np.asarray(z["made"], dtype=float)), nonfab={k: np.zeros_like(np.asarray(v, dtype=float)) for k, v in z["nonfab"].items()})
    surv, _ = lv.owned_by_source(P, c, grid, z0, z, rows, policy=True, split=lv.stock0_split(rows, N=len(out)))
    w, _, _ = lv._weights(P, c, len(out))
    ent0 = sum(e[:, 0] for e in lv._entries(z, w, len(out), grid.n).values()) * grid.dt_q
    to_mh = lambda x: lv._to_mh(x, z, z, P, len(out))  # noqa: E731
    lhs = owned(inst, 1)
    rhs = to_mh(owned(surv, 1)[:, None])[:, 0] + to_mh(ent0[:, None])[:, 0]
    np.testing.assert_allclose(lhs, rhs, rtol=1e-12)
    assert (to_mh(owned(surv, 1)[:, None])[:, 0] < owned(inst, 0)).all() and (ent0 > 0).all()  # a quarter's retirement, an inflow
    np.testing.assert_allclose(owned(inst, 0), to_mh(owned(surv, 0)[:, None])[:, 0], rtol=1e-12)  # t=0: the starting stock alone
    # and the owned level at t=0 is the starting rows alone (every chip: conv.N_Z0_quarters quarters of 2027Q1 output with the
    # compliant cards of model.compliant_stock0 in, less the leased part rent0), the stock Q4 dates end-2026, nothing of 2027Q1 in it
    assert c["model"]["compliant_stock0"] == "in" and c["model"]["stock_idc"] == "none"
    _, rent0 = lv.stock0(P, c, lv.load_rows(), len(out))
    owned0 = (1 - rent0) * (np.asarray(P["conv.N_Z0_quarters"]) * out + np.asarray(P["conv.compliant_stock0"]))
    np.testing.assert_allclose(inst["total"][:, 0] - inst["rented_abroad"][:, 0], owned0, rtol=1e-12)


def test_the_starting_stock_rows_are_dated_end_2026():
    """conv.N_Z0_quarters and its five siblings are Q4's readings moved from the end of 2027Q1 to end-2026 (D-RS-D1T-01/01a): the
    whole range down by Q4's own Monte Carlo shift (D-RS-D1T-01b); conv.N_Z0_quarters is the phase-8 union of its re-dated handoff
    range (7.2|14.2|26.2) with its phase-6 prior 5|12|40, an end-2026 stock at both ends (D-RS-D1T-01d)."""
    _, table, _ = _setup()
    rows = {
        "conv.N_Z0_quarters": ("5", "14.2", "40"),
        "conv.N_Z0_quarters.in_china": ("5.7", "10.7", "20.7"),
        "conv.fu.N_Z0_quarters.T1k": ("4.7", "9.7", "20.7"),
        "conv.fu.N_Z0_quarters.T2k": ("3.8", "8.8", "18.8"),
        "conv.fu.N_Z0_quarters.T10k": ("3", "7", "14"),
        "conv.fu.N_Z0_quarters.T2k.in_china": ("2.3", "5.3", "12.3"),
    }
    for k, v in rows.items():
        assert tuple(table.loc[k, ["value_low", "value_central", "value_high"]]) == v, k
    from pipeline.levels import stock0_date

    if not stock0_date.Q4_SCRIPT.exists():
        pytest.skip("research/Q4/work/scripts is outside this checkout")
    t = stock0_date.table().set_index("reading")
    # Q4's own readings reproduce (stock_derivations.txt): 4.65M at 2027Q1, 4.14M at end-2026, 16.4 / 10.4 quarters at 2027Q1
    assert round(t.loc["all_china", "q1_p50"] / 1e6, 2) == 4.65 and round(t.loc["all_china", "end2026_p50"] / 1e6, 2) == 4.14
    assert round(t.loc["nz_all", "q1_p50"], 1) == 16.4 and round(t.loc["nz_fu2", "q1_p50"], 1) == 10.4
    c = stock0_date.corners()
    assert (round(c["low"]["q1"], 1), round(c["high"]["q1"], 1)) == (6.1, 35.0)  # Q4's corner envelope
    # the validation references read the end-2026 reading (reconcile, prior_predictive)
    from pipeline.validation.prior_predictive import INPUT_CHECKS

    ref = next(x for x in INPUT_CHECKS if x["param"] == "conv.N_Z0_quarters")
    assert (ref["observed"], ref["low"], ref["high"]) == (
        round(t.loc["nz_all", "end2026_p50"], 1),
        round(c["low"]["end2026"], 1),
        round(c["high"]["end2026"], 1),
    )
    before = {
        "conv.N_Z0_quarters": 16,
        "conv.N_Z0_quarters.in_china": 12,
        "conv.fu.N_Z0_quarters.T1k": 11,
        "conv.fu.N_Z0_quarters.T2k": 10,
        "conv.fu.N_Z0_quarters.T10k": 8,
        "conv.fu.N_Z0_quarters.T2k.in_china": 6,
    }
    before_ends = {
        "conv.N_Z0_quarters.in_china": (7, 22),
        "conv.fu.N_Z0_quarters.T1k": (6, 22),
        "conv.fu.N_Z0_quarters.T2k": (5, 20),
        "conv.fu.N_Z0_quarters.T10k": (4, 15),
        "conv.fu.N_Z0_quarters.T2k.in_china": (3, 13),
    }
    for r in t.itertuples():
        if r.param:
            s = round(r.shift_p50, 1)
            assert float(rows[r.param][1]) == pytest.approx(before[r.param] - s), r.param
            if r.param in before_ends:  # the whole range moves (D-RS-D1T-01b)
                lo, hi = before_ends[r.param]
                assert (float(rows[r.param][0]), float(rows[r.param][2])) == pytest.approx((lo - s, hi - s)), r.param
