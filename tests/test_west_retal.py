"""Retaliation build S4, the months side (design $MATCH_COMMS_DIR/notes/briefs/S4_DESIGN_B.md; analysis_plan.yaml retaliation_cost
method.months and decision_rules): B.1's months texts (TCB, TAI, TAI-n, TAI-n-narrow) and B.2's structural changes, each behind a flag,
on by default, each with its rule before as a named variant: change 1 (model.west_v4_by_case:
v4 channels attached by case key; variant west_v4_by_value), 2a (channel west.v4_retal.tai_chips, scoped to TAI and TCB: back-end, legacy
chips, memory, neon, WF6; variant west_v4_no_tai_chips), 2b (model.west_tool_gate: the Western fabs' tool gate; west_tool_gate_off) and 3
(model.west_buyer_target: TAI-n's named buyers; west_buyer_target_off). OFF below is the four rules before together.

Each change against the plan's three-part bar: (1) the existing texts run exactly as at HEAD 9453aac, under OFF and under the default
(a stored snapshot; the full comparison, every leaf of 200 draws, is the measurement's, and make check's replicate snapshot); (2) on, the invariants hold in every toy draw (200 draws, seed 1,
as the run samples them): a deeper or wider cut never raises the West's compute beyond the West block's documented banked-stock limit
(west._sites docstring: a quarter at most 6% above, the run's sum at most 0.5%), and each change's own invariants; (3) at the centrals,
a hand calculation of the same case within 5% (the delay at q = 8 quarters after the cut).

The new rows (retal.TCB.*, retal.TAI.depth, west.<input>.* of tai_chips, west.fabtool.*, west.named_share*) are registered
(params/retal_s4.csv, params/west_retal.csv, from evidence/provenance/hillclimb/rederive/S4/harvest_model.csv); the fixture adds any
harvest row the tables lack (none once registered).
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, bwest, phase2, west
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows, v4_text

ROOT = Path(__file__).resolve().parents[1]
HARVEST = ROOT / "evidence/provenance/hillclimb/rederive/S4/harvest_model.csv"
HARVEST_V2 = ROOT / "evidence/provenance/hillclimb/rederive/S6/harvest_west_v2.csv"  # D323 (S6 wiring); added until registered
HARVEST_C1 = ROOT / "evidence/provenance/hillclimb/rederive/S6/harvest_c1_west.csv"  # D333 (retal.C1.depth.art4); added until registered
N, SEED = 200, 1  # the plan's toy run
SPECIAL = {"label", "base", "case", "target", "cascade", "sunset"}
BANK_Q, BANK_SUM = 1.06, 1.005  # the West block's banked-stock limit (west._sites docstring; tests/test_model.py)
NEW_INPUTS = ["backend", "legacy_chips", "memory", "neon", "wf6"]
S4_TEXTS = ("TCB", "TAI", "TAI-n", "TAI-n-narrow")
C_TEXTS = ("C1", "C2", "TAI-dc")  # D333
OFF = ("west_v4_by_value", "west_tool_gate_off", "west_buyer_target_off")  # the four rules before (by_value also leaves out tai_chips)


def off(cfg):
    from model.scenarios import variant_cfg

    for v in OFF:
        cfg = variant_cfg(cfg, v)
    return cfg


# --- fixtures ----------------------------------------------------------------------------------------------------------------------


def harvest_rows(table):
    """The harvest's rows the tables lack, as parameter-table rows (each derivation evaluated as register_new evaluates it)."""
    from pipeline.derivations.generate import load
    from pipeline.derivations.methods import call

    _, _, ctx = load()
    out = []
    for h in [*csv.DictReader(open(HARVEST)), *csv.DictReader(open(HARVEST_V2)), *csv.DictReader(open(HARVEST_C1))]:
        if h["param_id"] in table.index:
            continue
        lo, c, hi = call(h["function"], ctx, [i for i in h["evidence_ids"].split(";") if i], h["args"])
        out.append(
            dict(
                param=h["param_id"],
                block=h["block"],
                value_low=lo,
                value_central=c,
                value_high=hi,
                unit=h["unit"],
                placeholder=h["placeholder"],
                ledger_id=h["ledger_id"],
                note=h["note"],
            )
        )
    return pd.DataFrame(out).set_index("param") if out else None


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg = cfg | {"model": cfg["model"] | cfg["variants"]["west_core_buildout"]}  # D-RS-C2-14: the build-out block's tests, pinned
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    extra = harvest_rows(table)
    if extra is not None:
        table = pd.concat([table, extra[table.columns]])
    return cfg, table, make_grid(cfg["horizon"])


def on(cfg, **flags):
    return cfg | {"model": cfg["model"] | flags}


def texts(cfg):
    """Every retaliation text of phase6 (resolved), with D333's staged texts (phase6.retaliation_c) wherever they sit."""
    pc = cfg["phase6"]
    raw = {**pc["retaliation"], **(pc.get("retaliation_c") or {})}
    _, ret, _ = phase2.specs(dict(cfg, phase2=dict(pc, retaliation=raw)))
    return ret


def existing(cfg):
    """The texts that existed at HEAD 9453aac (every text but the S4 cases)."""
    return {k: v for k, v in texts(cfg).items() if k not in S4_TEXTS + C_TEXTS}


def draws(table, cfg, n=N, seed=SEED):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def runs(P, cfg, grid, cz, base=None):
    """west.simulate on every draw: (baselines, scenario runs)."""
    n = batch.size(P)
    bases = base or [west.simulate(batch.draw(P, i), cfg, grid) for i in range(n)]
    return bases, [west.simulate(batch.draw(P, i), cfg, grid, cz, base=bases[i]) for i in range(n)]


def worse(narrow, wide, base):
    """Draws where the wider cut's compute passes the narrower's beyond the banked limit (a quarter, or the run's sum)."""
    return [i for i, (a, b) in enumerate(zip(narrow, wide)) if np.any(b["C"] > a["C"] * BANK_Q + 1e-9) or b["C"].sum() > a["C"].sum() * BANK_SUM + 1e-9]


def gain(narrow, wide):
    """The largest share by which the wider cut's compute passes the narrower's in any quarter of any draw (0: never)."""
    return max(float(np.max(b["C"] / np.maximum(a["C"], 1e-300) - 1)) for a, b in zip(narrow, wide))


# --- the hand calculation (bar 3), at the centrals ------------------------------------------------------------------------------
# Pre-registered in S4_deviation_drafts.md (D312-D314, "corrected"): every row at its central and the default flags of the variant
# named, except the overrides each case names (they turn off what the hand calculation does not follow: the cut input's own stock and
# softeners, and the Chinese share of spare capacity). The baseline run is taken as given; the scenario is by hand: a cut that takes
# the share x of the chips layer's starts in quarter tau (from the cut on) removes x x starts(tau) of hardware from tau + lead on
# (lead = west.hw.chips.lead_q; nothing in the works at the cut is touched). Once the cut takes the chips below the other layers the
# chips layer bounds hardware (essential 1) and hardware bounds compute (margin west.chip_margin < 0): C_s = min(C_b, eta_W x (the
# baseline's chips - the hardware lost)). The delay is delay_west_installed: phase2.lag on C x compute
# per watt (west_perf fleet), on the configuration's lag basis, x 3, Q quarters after the cut.


def filed(cfg):
    """D309a: the bar-3 hand values were filed under west_perf fleet (the default then; the hand calculation's own text says so); the
    pinned values are judged on that configuration, and the model-against-hand agreement under the default embodied2 is checked in
    test_bar3_model_matches_hand_under_the_default."""
    return dict(cfg, model={**cfg["model"], "west_perf": "fleet"})


Q8, Q16 = 8, 16
MEMORY_OFF = ("stock_months", "reroute", "alpha", "sub_cover", "design_out")  # memory's own stock and softeners, zeroed by name


def memory_case(table, outbid=0.0):
    """Centrals; memory's stock and softeners zero (MEMORY_OFF), its outbid as given, and west.spare_china_share 1 (no spare capacity
    reaches the West during the cut, so the recovery limit's hold on spare does not enter)."""
    from model.core import values

    over = {f"west.memory.{k}": 0.0 for k in MEMORY_OFF} | {"west.memory.outbid": outbid, "west.spare_china_share": 1.0}
    return values(table, over)


def hand_starts(p, grid, base):
    """The baseline's chip starts by quarter, by hand from the baseline's chips fleet hw[t]: arrivals pipe[t] = hw[t] - hw[t-1] +
    the cohort retiring at t (the starting fleet's ages, (1 + gate0 dt)^-age over west.hw_life_q quarters, scaled to (1 + margin)
    P_W0 less the first arrival; no failures in the chips layer), and a start in tau arrives at tau + lead."""
    dt, life, lead = grid.dt_q, grid.steps(p["west.hw_life_q"]), grid.steps(p["west.hw.chips.lead_q"])
    margin = 1 + p["west.chip_margin"]
    young = (1 + p["west.gate0"] * dt) ** -np.arange(life, dtype=float)
    age0 = margin * p["west.P_W0"] * young / young.sum()
    pipe0 = (p["west.gate0"] * p["west.P_W0"] * margin + margin * p["west.P_W0"] / (life * dt)) * dt
    age0 = age0 * (1 - pipe0 / age0.sum())
    hw = base["hw"]["chips"]
    r = np.array([age0[life - 1 - t] if t < life else 0.0 for t in range(len(hw))])
    arrive = np.concatenate(([hw[0] - age0.sum() + r[0]], np.diff(hw) + r[1:]))
    return np.concatenate((arrive[lead:], np.zeros(lead)))


def hand_delay(p, cfg, grid, base, x, q):
    """Bar (3) by hand: x is the share of the baseline's starts lost in each quarter (a number, or an array by quarter)."""
    cut, lead = grid.cut_step(p), grid.steps(p["west.hw.chips.lead_q"])
    st = hand_starts(p, grid, base)
    lost = np.zeros(grid.n)
    xs = np.broadcast_to(np.asarray(x, dtype=float), (grid.n,))
    for tau in range(cut, grid.n - lead):
        lost[tau + lead :] += xs[tau] * st[tau]
    return months(np.minimum(base["C"], p["west.eta_W"] * (base["hw"]["chips"] - lost)), base["C"], p, cfg, grid, q)


def alone(cfg, **cuts):
    """A text of case TAI that cuts only `cuts` (tai_chips is scoped to TAI): every key a listed channel attaches to
    TAI by case is written at 0, so nothing else is cut and the arithmetic is that of the cut alone."""
    from model.core import v4_channels, v4_spec

    spec = v4_spec(cfg)
    extra = {k: 0.0 for c in v4_channels(cfg) for k in (((spec[c] or {}).get("cases") or {}).get("TAI") or {})}
    return {"case": "TAI", **extra, **cuts}


def months(cs, cb, p, cfg, grid, q):
    perf = (1 + p["west.perf_growth_q"]) ** np.arange(grid.n) if cfg["model"].get("west_perf_growth") else 1.0
    d, _ = phase2.lag(phase2.west_perf(cs, perf, cfg), phase2.west_perf(cb, perf, cfg), phase2.lag_basis(cfg))
    return 3 * float(d[grid.cut_step(p) + q])


def model_delay(p, cfg, grid, cz, q, base=None):
    b = base or west.simulate(p, cfg, grid)
    s = west.simulate(p, cfg, grid, cz, base=b)
    return months(s["C"], b["C"], p, cfg, grid, q), s


def close(model, hand, tol=0.05):
    return abs(model - hand) <= tol * abs(hand)


def tool_x(p, grid, depth=1.0):
    """The tool gate's share of starts lost by quarter, by hand: the dollar step's own stock-out (pipeline/retal/stockout.py) on the
    west.fabtool rows at depth 1, k x the weekly shortfall (at most 1) averaged over each quarter from the cut, lagged lag_q, x cap_share."""
    from pipeline.retal import stockout

    cut, lag = grid.cut_step(p), grid.steps(p["west.fabtool.lag_q"])
    weeks = 13 * (grid.n - cut)
    clocks = {"reroute_q": [p["west.fabtool.reroute_q"]], "sub_full_q": [p["west.fabtool.soften_full_q"]], "sub_delay": [p["west.soften_delay"]]}
    m = stockout.missing([depth], [p["west.fabtool.china_share"]], [p["west.fabtool.reroute"]], clocks, weeks)
    w = np.minimum(1.0, p["west.fabtool.k"] * stockout.drawdown(m, [p["west.fabtool.stock_months"] * 4.345])[0].astype(float))
    short = np.zeros(grid.n)
    short[cut:] = w.reshape(-1, 13).mean(axis=1)
    return p["west.fabtool.cap_share"] * np.concatenate((np.zeros(lag), short))[: grid.n]


# --- B.1: the months texts ---------------------------------------------------------------------------------------------------------


def test_texts_match_cases_yaml(setup):
    """Every S4 months text lists exactly the West inputs the dollar spec maps to its case: cases.yaml's instruments x the inputs
    they reach x spec/inputs.csv's west_input (instruments reaching every input, the entity measures at a central depth of 0, are
    left out; inputs without a West input are attached by case through west.v4.tai_chips). TAI-n and TAI-n-narrow are TAI with
    their target."""
    cfg, _, _ = setup
    spec = yaml.safe_load(open(ROOT / "pipeline/retal/spec/cases.yaml"))
    wi = {r["input"]: r["west_input"] for r in csv.DictReader(open(ROOT / "pipeline/retal/spec/inputs.csv")) if r["west_input"]}
    ret = texts(cfg)

    def mapped(case):
        ins = []
        for name in spec["cases"][case]["instruments"]:
            reach = spec["instruments"][name]["inputs"]
            ins += [] if reach == "all" else spec["tai_inputs"] if reach == "tai" else reach
        return {wi[i] for i in ins if i in wi}

    for case in ("TCB", "TAI"):
        t = ret[case]
        assert t["case"] == case
        assert set(t) - SPECIAL == mapped(case), case
    assert ret["TCB"]["cascade"] == "retal.TCB.cascade" and ret["TAI"]["cascade"] == 0
    assert all(v == "retal.TAI.depth" for k, v in ret["TAI"].items() if k not in SPECIAL)
    for k in ("TAI-n", "TAI-n-narrow"):
        assert {a: b for a, b in ret[k].items() if a != "target"} == ret["TAI"]
    assert ret["TAI-n"]["target"] == "named" and ret["TAI-n-narrow"]["target"] == "named_narrow"
    assert not any("sunset" in ret[k] for k in ("TCB", "TAI", "TAI-n"))
    report = cfg["phase6"]["report"]["west"]
    assert all(pair in report for pair in (["M", "TCB"], ["M", "TAI"], ["M", "TAI-n"]))
    rep = cfg["phase6"]["report"]
    assert not any(r in S4_TEXTS for k in ("headline", "fold") for x in rep[k] for r in x)
    assert not any(r in S4_TEXTS for x in cfg["phase6"]["cert_report"]["pairs"] + cfg["phase8b"]["headline_pairs"] for r in x)


def test_new_rows_are_unread_under_the_flags_off(setup):
    """Every new West row is unread under OFF (the rules before; core.unread_rows), and every new row is read under the default."""
    cfg, table, _ = setup
    rows = [h["param_id"] for h in csv.DictReader(open(HARVEST))]
    why = unread_rows(off(cfg), table.index)
    assert [r for r in rows if r.startswith("west.") and r not in why] == []
    read = unread_rows(cfg, table.index)
    assert [r for r in rows if r in read] == [], {r: read[r] for r in rows if r in read}


# --- bar (1): off is the rule before -----------------------------------------------------------------------------------------------


def test_flags_off_equal_the_config_without_them(setup):
    """The S4 settings written off (OFF) and a config without them run the same West block, bit for bit, on every existing text, per
    draw and in the batch block."""
    cfg, table, grid = setup
    cfg = off(cfg)
    bare_cfg = cfg | {"model": {k: v for k, v in cfg["model"].items() if k not in ("west_v4_by_case", "west_tool_gate", "west_buyer_target")}}
    P = draws(table, cfg, 12)
    for name, cz in existing(cfg).items():
        bb, b0 = bwest.simulate(P, cfg, grid), bwest.simulate(P, bare_cfg, grid)
        assert (
            batch.compare(
                bwest.simulate(P, cfg, grid, cz, base=bb),
                [batch.draw({k: v for k, v in bwest.simulate(P, bare_cfg, grid, cz, base=b0).items() if not k.startswith("_")}, i) for i in range(12)],
            )
            == []
        ), name
    p = batch.draw(P, 0)
    for name, cz in existing(cfg).items():
        b, b0 = west.simulate(p, cfg, grid), west.simulate(p, bare_cfg, grid)
        assert batch.compare(west.simulate(p, cfg, grid, cz, base=b), [west.simulate(p, bare_cfg, grid, cz, base=b0)]) == [], name


def test_target_is_refused_with_the_flag_off(setup):
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "west_buyer_target_off")
    p = batch.draw(draws(table, cfg, 2), 0)
    with pytest.raises(AssertionError, match="west_buyer_target"):
        west.simulate(p, cfg, grid, texts(cfg)["TAI-n"], base=west.simulate(p, cfg, grid))
    with pytest.raises(AssertionError, match="west_buyer_target"):
        bwest.simulate(draws(table, cfg, 2), cfg, grid, texts(cfg)["TAI-n"])


def test_batch_equals_per_draw_under_the_new_flags(setup):
    """Under the default (all four on) the batch block runs every S4 text bit for bit as the per-draw block (core.v4_text and v4_cfg's
    scoping, the tool gate with each draw's tool_short, buyer targeting); bwest.supports covers them."""
    cfg, table, grid = setup
    assert bwest.supports(cfg)
    P = draws(table, cfg, 8)
    ret = texts(cfg)
    bb = bwest.simulate(P, cfg, grid)
    bases = [west.simulate(batch.draw(P, i), cfg, grid) for i in range(8)]
    assert batch.compare(bb, bases) == []
    for name in S4_TEXTS + ("R4", "TC"):
        sb = bwest.simulate(P, cfg, grid, ret[name], base=bb)
        assert batch.compare(sb, [west.simulate(batch.draw(P, i), cfg, grid, ret[name], base=bases[i]) for i in range(8)]) == [], name


# --- change 1: channels by case ----------------------------------------------------------------------------------------------------


def test_change1_texts(setup):
    """Under west_v4_by_case a text with a case key takes its channels' case entries; one without (R4, TC) is matched by value."""
    from model.scenarios import variant_cfg

    cfg, _, _ = setup
    cfg = variant_cfg(off(cfg), "west_v4_no_tai_chips")  # change 1 alone: by value, against by case
    c = on(cfg, west_v4_by_case=True)
    ret = texts(cfg)
    r4 = {k: v for k, v in ret["R4"].items()}
    assert v4_text(c, ret["R4"]) == v4_text(cfg, ret["R4"])  # no case key: by value, as before
    assert v4_text(c, ret["TC"]) == v4_text(cfg, ret["TC"]) == ret["TC"]
    got = v4_text(c, r4 | {"case": "TAI"})  # R4's values plus case: TAI
    want = v4_text(cfg, r4)
    assert {k: v for k, v in got.items() if k != "case"}.keys() == want.keys()
    assert all(got[k] == "retal.TAI.depth" for k in set(want) - set(r4))
    assert v4_text(cfg, r4 | {"case": "TAI"}) == r4 | {"case": "TAI"} | {k: want[k] for k in set(want) - set(r4)}  # off: by value
    assert v4_text(c, ret["TCB"]) == ret["TCB"]  # every channel input TCB reaches is in its text


def test_change1_bar3_r4_with_case_tai_is_r4(setup):
    """Bar (3): a text equal to R4's values plus case: TAI reproduces R4 exactly under west_v4_by_case (retal.TAI.depth is 1, the
    case's definition), at the centrals and in every toy draw."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    cfg = variant_cfg(off(cfg), "west_v4_no_tai_chips")  # change 1 alone (tai_chips would add TAI's chip inputs)
    c = on(cfg, west_v4_by_case=True)
    r4 = texts(cfg)["R4"]
    P = draws(table, c, 24)
    assert float(np.max(P["retal.TAI.depth"])) == float(np.min(P["retal.TAI.depth"])) == 1.0
    bb = bwest.simulate(P, c, grid)
    a, b = bwest.simulate(P, c, grid, r4 | {"case": "TAI"}, base=bb), bwest.simulate(P, cfg, grid, r4, base=bwest.simulate(P, cfg, grid))
    assert np.array_equal(a["C"], b["C"]) and np.array_equal(a["N_W"], b["N_W"])


# --- change 2a: channel tai_chips --------------------------------------------------------------------------------------------------


def tai_chips(cfg):
    return on(cfg, west_v4_by_case=True, west_v4=[c for c in cfg["model"]["west_v4"] if c != "tai_chips"] + ["tai_chips"])


def test_change2a_zero_cut_is_the_baseline_and_the_inputs_are_attached(setup):
    cfg, table, grid = setup
    c = tai_chips(cfg)
    ret = texts(cfg)
    assert {k for k in v4_text(c, ret["TAI"]) if k not in ret["TAI"]} == set(NEW_INPUTS) | {"fabtool"}
    assert {k for k in v4_text(c, ret["TCB"]) if k not in ret["TCB"]} == {"legacy_chips"}  # scope [TAI, TCB]
    P = draws(table, c, 12)
    for i in range(12):
        p = batch.draw(P, i)
        b = west.simulate(p, c, grid)
        assert np.array_equal(west.simulate(p, c, grid, alone(c), base=b)["C"], b["C"])


# --- change 2b: the tool gate ------------------------------------------------------------------------------------------------------


def test_change2b_tool_short_is_the_dollar_steps_stockout(setup):
    """west.tool_weekly against pipeline/retal/stockout.py at equal inputs (float32 there)."""
    from pipeline.retal import stockout

    cfg, table, _ = setup
    from model.core import values

    for over in ({}, {"west.fabtool.stock_months": 0.0}, {"west.fabtool.reroute": 0.5, "west.fabtool.soften_full_q": 6.0}):
        p = values(table, over)
        mine = west.tool_weekly(p, 1.0, stockout.WEEKS)
        clocks = {"reroute_q": [p["west.fabtool.reroute_q"]], "sub_full_q": [p["west.fabtool.soften_full_q"]], "sub_delay": [p["west.soften_delay"]]}
        m = stockout.missing([1.0], [p["west.fabtool.china_share"]], [p["west.fabtool.reroute"]], clocks)
        theirs = stockout.drawdown(m, [p["west.fabtool.stock_months"] * west.WEEKS_PER_MONTH])[0]
        assert np.allclose(mine, theirs, rtol=1e-5, atol=1e-6), over


def test_change2b_no_tool_cut_is_the_rule_before(setup):
    """Under the tool gate (the default), a run without a fabtool cut is the rule before (variant west_tool_gate_off) bit for bit: every leaf of the baseline and of every existing text (the
    gate's own diagnostics, starts and tool_short, aside), 20 draws."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    c, cfg = cfg, variant_cfg(cfg, "west_tool_gate_off")  # the default, and its gate's rule before
    P = draws(table, c, 20)
    drop = lambda o: {k: v for k, v in o.items() if k not in ("starts", "tool_short")}  # noqa: E731
    for i in range(20):
        p = batch.draw(P, i)
        b0, b1 = west.simulate(p, cfg, grid), west.simulate(p, c, grid)
        assert batch.compare(drop(b1), [b0]) == [], i
        for name, cz in existing(cfg).items():
            assert batch.compare(drop(west.simulate(p, c, grid, cz, base=b1)), [west.simulate(p, cfg, grid, cz, base=b0)]) == [], (name, i)


def test_change2b_lag_and_substeps(setup):
    """The cap starts lag_q after the toolmakers' shortfall does; a run with two steps a quarter gives the same weekly shortfall,
    each step the mean of its own weeks."""
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    c = variant_cfg(cfg, "west_tool_gate")
    for lag in (0.0, 2.0, 5.0):
        p = values(table, {"west.fabtool.lag_q": lag, "west.fabtool.stock_months": 0.0})
        b = west.simulate(p, c, grid)
        s = west.simulate(p, c, grid, alone(c, fabtool=1.0), base=b)
        free = west.simulate(dict(p, **{"west.fabtool.cap_share": 0.0}), c, grid, alone(c, fabtool=1.0), base=b)  # the same cut, no cap
        first_short = int(np.flatnonzero(s["tool_short"] > 0)[0])
        first_cap = int(np.flatnonzero(s["starts"] < free["starts"] - 1e-12)[0])
        assert first_cap == first_short + int(lag), lag
    p = values(table)
    shape = np.ones(grid.n)
    q = west._tool_short(p, grid, 1.0, shape, 2)
    g2 = make_grid(dict(cfg["horizon"], steps_per_quarter=2))
    h = west._tool_short(p, g2, 1.0, np.ones(g2.n), 4)
    weeks = np.array([7.0, 6.0] * (len(h) // 2))  # 6.5 weeks a step: the weeks fall 7, 6, 7, 6, ...
    assert np.allclose((h * weeks).reshape(-1, 2).sum(axis=1)[1:] / 13, q[1:], rtol=1e-12)


# --- change 3: buyer targeting -----------------------------------------------------------------------------------------------------

# --- bar (3) at the centrals (pre-registered in S4_deviation_drafts.md: D312 cases A and B, D314 case C, D313 case D) ------------


def test_change2a_bar3_at_the_centrals(setup):
    """Case A: memory cut alone, variant west_v4_tai_chips, overrides MEMORY_OFF, outbid 0, spare_china_share 1 (pre-registered
    hand value 1.100 months at q = 8)."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    cfg = filed(cfg)
    c = variant_cfg(cfg, "west_v4_tai_chips")
    p = memory_case(table, 0.0)
    b = west.simulate(p, c, grid)
    hand = hand_delay(p, c, grid, b, p["west.memory.china_share"], Q8)
    got, _ = model_delay(p, c, grid, alone(c, memory=1.0), Q8, b)
    assert abs(hand - 1.100) < 0.001 and close(got, hand), (got, hand)


def test_tai_bar3_at_the_centrals(setup):
    """Case B: as A with memory's outbid at its central 0.3 (form cut): x = s (1 - o) (pre-registered 0.761 months at q = 8)."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    cfg = filed(cfg)
    c = variant_cfg(cfg, "west_v4_tai_chips")
    p = memory_case(table, 0.3)
    s_, o, d = p["west.memory.china_share"], p["west.memory.outbid"], p["west.memory.dc_share"]
    b = west.simulate(p, c, grid)
    hand = hand_delay(p, c, grid, b, 1 - ((1 - s_) + o * min(s_, (1 - d) / d * (1 - s_))), Q8)
    got, _ = model_delay(p, c, grid, alone(c, memory=1.0), Q8, b)
    assert abs(hand - 0.761) < 0.001 and close(got, hand), (got, hand)


def test_change3_bar3_at_the_centrals(setup):
    """Case C: TAI-n on memory, as B with west_buyer_target on: data centres short n s (pre-registered 0.874 months at q = 8)."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    cfg = filed(cfg)
    c = on(variant_cfg(cfg, "west_v4_tai_chips"), west_buyer_target="on")
    p = memory_case(table, 0.3)
    x = p["west.named_share"] * p["west.memory.china_share"]
    b = west.simulate(p, c, grid)
    hand = hand_delay(p, c, grid, b, x, Q8)
    got, s = model_delay(p, c, grid, alone(c, memory=1.0, target="named"), Q8, b)
    cut = grid.cut_step(p)
    assert np.allclose(s["short"]["memory"][cut : cut + Q8 + 1], x)
    assert abs(hand - 0.874) < 0.001 and close(got, hand), (got, hand)


def test_change2b_bar3_at_the_centrals(setup):
    """Case D: fab tools alone at depth 1, variant west_tool_gate, every row central (pre-registered: q = 8 0.043, q = 16 0.594 months).
    The bar is judged at q = 8; q = 16 is reported against the same 5%. The worst quarter (hand 0.721 at q = 24, model 0.705 at q = 21:
    the model's fabs catch up once the tools recover, which the hand calculation leaves out) is reported, not asserted."""
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    cfg = filed(cfg)
    c = variant_cfg(cfg, "west_tool_gate")
    p = values(table)
    b = west.simulate(p, c, grid)
    x = tool_x(p, grid)
    for q, pre in ((Q8, 0.043), (Q16, 0.594)):
        hand = hand_delay(p, c, grid, b, x, q)
        got, _ = model_delay(p, c, grid, alone(c, fabtool=1.0), q, b)
        assert abs(hand - pre) < 0.001 and close(got, hand), (q, got, hand)


def test_bar3_model_matches_hand_under_the_default(setup):
    """D309a: under the default west_perf embodied2 the model's West delay still matches the hand calculation (bar 3's 5%) in cases A
    and D; the hand values move with the West-perf rule, so no pinned value here."""
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    assert cfg["model"]["west_perf"] == "embodied2"
    c = variant_cfg(cfg, "west_v4_tai_chips")
    p = memory_case(table, 0.0)
    b = west.simulate(p, c, grid)
    hand = hand_delay(p, c, grid, b, p["west.memory.china_share"], Q8)
    got, _ = model_delay(p, c, grid, alone(c, memory=1.0), Q8, b)
    assert hand > 0 and close(got, hand), (got, hand)
    c = variant_cfg(cfg, "west_tool_gate")
    p = values(table)
    b = west.simulate(p, c, grid)
    x = tool_x(p, grid)
    hand = hand_delay(p, c, grid, b, x, Q8)
    got, _ = model_delay(p, c, grid, alone(c, fabtool=1.0), Q8, b)
    assert close(got, hand), (got, hand)


# --- change 3: TAI-n is not a cut at depth n; narrow; per-input rows -----------------------------------------------------------------


def test_change3_is_not_a_cut_at_depth_n(setup):
    """At central supply rows (spare above the baseline's order) TAI-n differs from a plain cut at depth n with outbid 0, and its
    shortfall is n x TAI's (outbid 0) wherever TAI's deliverable is below normal."""
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    c = on(variant_cfg(cfg, "west_v4_tai_chips"), west_buyer_target="on")
    p = values(table, {"west.memory.stock_months": 0.0, "west.memory.outbid": 0.0})
    n = p["west.named_share"]
    b = west.simulate(p, c, grid)
    tn = west.simulate(p, c, grid, alone(c, memory=1.0, target="named"), base=b)
    plain = west.simulate(p, c, grid, alone(c, memory=n), base=b)
    tai = west.simulate(p, c, grid, alone(c, memory=1.0), base=b)
    assert not np.array_equal(tn["C"], plain["C"])
    on_ = tai["short"]["memory"] > 0
    assert on_.any() and np.allclose(tn["short"]["memory"][on_], n * tai["short"]["memory"][on_])
    own = values(table, {"west.memory.stock_months": 0.0, "west.memory.outbid": 0.0})
    own["west.memory.named_share"] = 0.3  # an input's own row is read before the case's
    s_own = west.simulate(own, c, grid, alone(c, memory=1.0, target="named"), base=b)
    assert np.allclose(s_own["short"]["memory"][on_], 0.3 * tai["short"]["memory"][on_])
    with pytest.raises(AssertionError, match="named or named_narrow"):
        west.simulate(p, c, grid, alone(c, memory=1.0, target="everyone"), base=b)


# --- silent no-ops raise (review finding 4) ------------------------------------------------------------------------------------------


def test_settings_where_a_change_cannot_act(setup):
    """A channel that attaches only by case, listed without west_v4_by_case, is refused. Without the hardware layer the tool gate caps
    nothing (no chips layer): a fabtool cut is the rule before. In the segments block (no buyers' shares) TAI-n runs as TAI."""
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    p = values(table)
    with pytest.raises(AssertionError, match="attach"):
        west.simulate(
            p, variant_cfg(cfg, "west_v4_by_value") | {"model": variant_cfg(cfg, "west_v4_by_value")["model"] | {"west_v4": cfg["model"]["west_v4"]}}, grid
        )
    for c0 in (on(cfg, west_hardware=False),):
        c1 = variant_cfg(c0, "west_tool_gate_off")
        b0, b1 = west.simulate(p, c0, grid), west.simulate(p, c1, grid)
        assert np.array_equal(
            west.simulate(p, c0, grid, alone(c0, fabtool=1.0), base=b0)["C"], west.simulate(p, c1, grid, alone(c1, fabtool=1.0), base=b1)["C"]
        )
    seg = on(cfg, west_mode="segments")
    b = west.simulate(p, seg, grid)
    ret = texts(cfg)
    assert np.array_equal(west.simulate(p, seg, grid, ret["TAI-n"], base=b)["C"], west.simulate(p, seg, grid, ret["TAI"], base=b)["C"])


def test_unread_rules_follow_what_can_read_them(setup):
    """Under the default every S4 row is read; under each rule before the rows it alone reads are unread (west_v4_by_value: tai_chips'
    rows and retal.TCB.depth.nexperia; west_tool_gate_off: west.fabtool.*; west_buyer_target_off: the named shares)."""
    from model.scenarios import variant_cfg

    cfg, table, _ = setup
    s4 = [h["param_id"] for h in csv.DictReader(open(HARVEST))]
    assert [r for r in s4 if r in unread_rows(cfg, table.index)] == []
    why = unread_rows(variant_cfg(cfg, "west_v4_by_value"), table.index)
    assert "retal.TCB.depth.nexperia" in why and all(f"west.{j}.china_share" in why for j in NEW_INPUTS) and "retal.TCB.depth.ree" not in why
    why = unread_rows(variant_cfg(cfg, "west_tool_gate_off"), table.index)
    assert all(r in why for r in s4 if r.startswith("west.fabtool."))
    why = unread_rows(variant_cfg(cfg, "west_buyer_target_off"), table.index)
    assert "west.named_share" in why and "west.named_share.narrow" in why


W2R_BEFORE = {  # the rows D359 and D361 moved (block W2R / W2RL, D-HC-88), at their values before
    "west.tungsten.sub_cover": ("0", "0.5", "1"),
    "west.inp.sub_cover": ("0", "0.5", "1"),
    "west.inp.sub_end_yr": ("2028", "2029", "2033"),
    "west.hf.sub_cover": ("0", "0.5", "1"),
    "west.wf6.sub_cover": ("0", "0.3", "1"),
    "west.neon.sub_cover": ("0", "0.3", "1"),
    "west.optics_module.sub_cover": ("0", "0.5", "1"),
    "west.optics_module.sub_cover.v4": ("0", "0.2", "1"),
    "west.ai_board.sub_cover": ("0", "0.3", "1"),
    "west.electronics.sub_cover": ("0", "0.5", "1"),
    "west.neon.reroute": ("0", "0.15", "0.5"),
    "west.wf6.reroute": ("0", "0.15", "0.5"),
}


def test_flags_off_reproduce_the_head_snapshot(setup):
    """The default West block against stored outputs of HEAD 9453aac (tests/snapshots/west_retal_head_9453aac.npz: C, N_W, P_W of the
    baseline and six texts, 8 draws seed 11, sunset false), bit for bit."""
    cfg, table, grid = setup
    # FIX-105 (D352) added hf to west.effective_shares after 9453aac: the head's rule (hf's row as drawn) for this reproduction
    cfg = dict(cfg, west=dict(cfg["west"], effective_shares=[j for j in cfg["west"]["effective_shares"] if j != "hf"]))
    # D360 / D359 / D361 (D-HC-88) came after 9453aac: the head's rerouting rule (instant) and the rows' values before them, in memory
    cfg = on(cfg, west_reroute="instant")
    cfg = on(cfg, west_binding_total="parts")  # D-RS-FIX2-01a came after 9453aac: the head's binding comparison (the parts summed)
    cfg = on(cfg, cut_start_floor="none")  # D-RS-CUTSTART-01 came after 9453aac: the head's cut-start draw (no statutory floor)
    t = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    for r, v in W2R_BEFORE.items():
        t.loc[r, ["value_low", "value_central", "value_high"]] = list(v)
    snap = np.load(ROOT / "tests/snapshots/west_retal_head_9453aac.npz")
    ret = existing(cfg)
    # D-RS-C2-G0 widened west.gate0's high end (0.20 -> 0.34) after 9453aac: the head's range for this code reproduction
    t.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    names, X = sample(t, 8, 11, *sampling_args(cfg))
    P = batch.values_batch(t, names, X)
    for i in range(8):
        p = batch.draw(P, i)
        b = west.simulate(p, cfg, grid)
        runs_ = {"R0": b} | {n: west.simulate(p, cfg, grid, {**ret[n], "sunset": False}, base=b) for n in ("TC", "TCf", "R4", "R4d", "R2w", "R3")}
        for n, o in runs_.items():
            for k in ("C", "N_W", "P_W"):
                assert np.array_equal(o[k], snap[f"{n}|{k}|{i}"]), (n, k, i)


def test_harvest_grade_column(setup):
    """Every harvest row whose derivation is a grade-D judgement, or copies a grade-D source, says so in its grade column."""
    rows = list(csv.DictReader(open(HARVEST)))
    assert all(r["grade"] in ("", "D") for r in rows)
    assert all(r["grade"] == "D" for r in rows if "Grade D" in r["reason"] or "grade D" in r["reason"] or "grade-D" in r["reason"])


# --- bar (2): the invariants in every toy draw (200 draws, seed 1) -----------------------------------------------------------------

CHANNEL_INPUTS = ["optics_parts", "yttrium", "switchgear", "hvcable", "genset", "chiller", "gtpart", "ai_board"]


def pair_runs(P, cfg_a, cz_a, cfg_b, cz_b, grid):
    """(runs of text a under cfg_a, runs of text b under cfg_b), each on its own baseline (bit-equal where the configs read alike)."""
    n = batch.size(P)
    ba = [west.simulate(batch.draw(P, i), cfg_a, grid) for i in range(n)]
    bb = ba if cfg_b is cfg_a else [west.simulate(batch.draw(P, i), cfg_b, grid) for i in range(n)]
    ra = [west.simulate(batch.draw(P, i), cfg_a, grid, cz_a, base=ba[i]) for i in range(n)]
    rb = [west.simulate(batch.draw(P, i), cfg_b, grid, cz_b, base=bb[i]) for i in range(n)]
    return ra, rb


def by_case_alone(cfg):
    """The measurements' base: OFF without tai_chips, with west_v4_by_case on (each change measured as it was, on its own)."""
    from model.scenarios import variant_cfg

    return on(variant_cfg(off(cfg), "west_v4_no_tai_chips"), west_v4_by_case=True)


def measure_change1(cfg, table, grid, n=N):
    """Change 1: TAI's channel inputs attached by case (west_v4_by_case) against the same text without them (the rule before)."""
    from model.scenarios import variant_cfg

    base_cfg = variant_cfg(off(cfg), "west_v4_no_tai_chips")
    c = on(base_cfg, west_v4_by_case=True)
    core = {k: v for k, v in texts(cfg)["TAI"].items() if k not in CHANNEL_INPUTS}
    P = draws(table, c, n)
    narrow, wide = pair_runs(P, base_cfg, core, c, core, grid)
    return dict(worse=worse(narrow, wide, None), gain=gain(narrow, wide), attached=sorted(set(v4_text(c, core)) - set(core)), q8=ratio_q8(narrow, wide, P))


def measure_change2a(cfg, table, grid, n=N):
    """Change 2a: TAI and TCB with channel tai_chips (by case) against without it."""
    c0 = by_case_alone(cfg)
    c1 = tai_chips(c0)
    P = draws(table, c1, n)
    out = {}
    for name in ("TAI", "TCB"):
        cz = texts(cfg)[name]
        narrow, wide = pair_runs(P, c0, cz, c1, cz, grid)
        out[name] = dict(worse=worse(narrow, wide, None), gain=gain(narrow, wide), q8=ratio_q8(narrow, wide, P))
    return out


def measure_change2b(cfg, table, grid, n=N):
    """Change 2b: TAI (with tai_chips by case) under the tool gate against without it; and a fabtool cut at depth 1 against 0.5."""
    c0 = tai_chips(by_case_alone(cfg))
    c1 = on(c0, west_tool_gate="on")
    P = draws(table, c1, n)
    cz = texts(cfg)["TAI"]
    narrow, wide = pair_runs(P, c0, cz, c1, cz, grid)
    half, full = pair_runs(P, c1, alone(c1, fabtool=0.5), c1, alone(c1, fabtool=1.0), grid)
    solo = pair_runs(P, c1, {}, c1, alone(c1, fabtool=1.0), grid)
    return dict(
        worse=worse(narrow, wide, None),
        gain=gain(narrow, wide),
        q8=ratio_q8(narrow, wide, P),
        q16=ratio_q8(narrow, wide, P, 16),
        worst=float(min(np.min(b["C"] / a["C"]) for a, b in zip(narrow, wide))),
        moved=sum(bool(np.any(b["C"] < a["C"] * 0.999)) for a, b in zip(narrow, wide)),
        alone_q8=ratio_q8(*solo, P),
        alone_q16=ratio_q8(*solo, P, 16),
        depth_worse=worse(half, full, None),
        depth_gain=gain(half, full),
    )


def measure_change3(cfg, table, grid, n=N):
    """Change 3 (tai_chips by case, west_buyer_target on, no tool gate): TAI-n at named share 1 and outbid 0 against TAI at outbid 0
    with the out-of-scope inputs not cut (equal; D317); TAI-n against TAI at outbid 0 (never less compute); named share 0.95 against 0.6 (never more compute); narrow against named."""
    c = on(tai_chips(by_case_alone(cfg)), west_buyer_target="on")
    P = draws(table, c, n)
    for k in [k for k in P if k.startswith("west.") and k.endswith((".outbid", ".outbid.v4"))]:  # .v4: the twins v4_rows reads
        P[k] = np.zeros(n)
    tai, tai_n = texts(cfg)["TAI"], {**texts(cfg)["TAI"], "target": "named"}
    # D317: TAI-n does not cut the inputs out of its scope (west.named_out), so n = 1 equals TAI at outbid 0 with those cuts at 0
    in_scope = {**tai, **{k: 0.0 for k in cfg["west"]["named_out"]}}
    a, b = pair_runs(dict(P, **{"west.named_share": np.ones(n)}), c, in_scope, c, tai_n, grid)
    equal = [i for i in range(n) if not np.array_equal(a[i]["C"], b[i]["C"])]
    t, tn = pair_runs(P, c, tai, c, tai_n, grid)
    lo = pair_runs(dict(P, **{"west.named_share": np.full(n, 0.6)}), c, {}, c, tai_n, grid)[1]
    hi = pair_runs(dict(P, **{"west.named_share": np.full(n, 0.95)}), c, {}, c, tai_n, grid)[1]
    narrow = pair_runs(P, c, {}, c, {**tai_n, "target": "named_narrow"}, grid)[1]
    return dict(
        n1_differs=equal,
        tai_n_cuts_more=worse(tn, t, None),
        tai_beyond_tai_n=gain(tn, t),
        q8=ratio_q8(t, tn, P),
        larger_n_worse=worse(lo, hi, None),
        larger_n_gain=gain(lo, hi),
        narrow_cuts_more=worse(narrow, tn, None),
        named_beyond_narrow=gain(narrow, tn),
        narrow_q8=ratio_q8(tn, narrow, P),
    )


def ratio_q8(a, b, P, q=8):
    """Median and range over draws of b's compute over a's, q quarters after each draw's cut (the size of the effect, reported only)."""
    cut = [int(round(float(batch.draw(P, i)["scenario.cut_start_q"]))) for i in range(len(a))]
    r = [y["C"][min(len(y["C"]) - 1, k + q)] / x["C"][min(len(x["C"]) - 1, k + q)] for x, y, k in zip(a, b, cut)]
    return dict(median=float(np.median(r)), min=float(np.min(r)), max=float(np.max(r)))


def test_change1_bar2_wider_never_raises_compute(setup):
    m = measure_change1(*setup)
    # gain re-pinned (D359a): measured 0.33% before D-HC-88; 0.54% under the instant rule with the W2R rows, 1.40% under the clock
    # (the rerouting clock leaves more of the narrower cut in force early). The invariant, no draw beyond the banked limit, holds.
    assert m["attached"] == sorted(CHANNEL_INPUTS) and m["worse"] == [] and m["gain"] < 0.02, m


def test_change2a_bar2_wider_never_raises_compute(setup):
    m = measure_change2a(*setup)
    assert m["TAI"]["worse"] == [] and m["TCB"]["worse"] == [], m
    assert m["TAI"]["gain"] < 0.02 and m["TCB"]["gain"] < 1e-9, m  # measured 1.65%, 2e-16


def test_change2b_bar2_the_gate_never_raises_compute(setup):
    m = measure_change2b(*setup)
    # gain re-pinned (D359a): 0.087% before D-HC-88; 0.042% under the instant rule with the W2R rows, 0.73% under the clock. depth_gain 0.134%
    assert m["worse"] == [] and m["depth_worse"] == [] and m["gain"] < 0.01 and m["depth_gain"] < 0.002, m
    assert m["moved"] > 100 and m["worst"] < 0.95, m  # the gate bites (141 draws moved over 0.1%, the lowest ratio 0.867)


def wf6_share_s4(table):
    """D340a's named variant wf6_share_s4: west.wf6.china_share at the rule before (0.3|0.6|0.9), the configuration S4's change-3
    bars were set on. Each draw keeps its own quantile (the row's sampling is unchanged; only its three values are)."""
    t = table.copy()
    for col, v in zip(["value_low", "value_central", "value_high"], ["0.3", "0.6", "0.9"]):
        t.loc["west.wf6.china_share", col] = v
    return t


def test_change3_bar2_invariants(setup):
    """S4's change-3 bars exactly as filed, measured on the configuration they were set on (wf6_share_s4)."""
    cfg, table, grid = setup
    m = measure_change3(cfg, wf6_share_s4(table), grid)
    assert m["n1_differs"] == [] and m["tai_n_cuts_more"] == [] and m["larger_n_worse"] == [] and m["narrow_cuts_more"] == [], m
    assert m["tai_beyond_tai_n"] < 0.005 and m["larger_n_gain"] < 0.006 and m["named_beyond_narrow"] < 0.005, m  # 0.30%, 0.40%, 0.35%


def test_change3_bar2_invariants_under_d340a(setup):
    """The same invariants under the registered D340a default (west.wf6.china_share 0.05|0.10|0.30), with tai_beyond_tai_n re-pinned
    at its new measured value and the filed bar's relative headroom (0.005 / 0.30% = 1.67x): measured 1.74%, bar 2.9%. Mechanism
    (D340a consequence): under the old share the fab-gas cut bound in TAI and TAI-n alike (the layer takes the minimum over inputs)
    and masked the buyer scoping; at China's direct WF6 role the gas binds less and the scoping shows."""
    m = measure_change3(*setup)
    assert m["n1_differs"] == [] and m["tai_n_cuts_more"] == [] and m["larger_n_worse"] == [] and m["narrow_cuts_more"] == [], m
    assert m["tai_beyond_tai_n"] < 0.029 and m["larger_n_gain"] < 0.006 and m["named_beyond_narrow"] < 0.005, m  # 1.74%, 0.40%, 0.33%


# --- the S4 decisions -------------------------------------------------------------------------------------------------------------------


def test_tai_chips_leaves_every_text_outside_its_scope_as_it_was(setup):
    """tai_chips (scope [TAI, TCB]) under the default: every existing text runs as under its rule before (variant
    west_v4_no_tai_chips), every leaf of the scenario run, per draw (20 draws) and in the batch block."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    c, c0 = cfg, variant_cfg(cfg, "west_v4_no_tai_chips")
    P = draws(table, c, 20)
    others = existing(cfg)
    for i in range(20):
        p = batch.draw(P, i)
        b0, b1 = west.simulate(p, c0, grid), west.simulate(p, c, grid)
        assert np.array_equal(b0["C"], b1["C"]), i
        for name, cz in others.items():
            assert batch.compare(west.simulate(p, c, grid, cz, base=b1), [west.simulate(p, c0, grid, cz, base=b0)]) == [], (name, i)
    bb = bwest.simulate(P, c, grid)
    for name, cz in others.items():
        assert (
            batch.compare(
                bwest.simulate(P, c, grid, cz, base=bb),
                [west.simulate(batch.draw(P, i), c, grid, cz, base=west.simulate(batch.draw(P, i), c, grid)) for i in range(20)],
            )
            == []
        ), name


def test_narrow_named_share_never_above_named(setup):
    """west.named_share.narrow is drawn at west.named_share's quantile (core.tied_rows): narrow <= named in every draw."""
    cfg, table, _ = setup
    P = draws(table, cfg, N)
    assert np.all(np.asarray(P["west.named_share.narrow"]) <= np.asarray(P["west.named_share"]))
    assert np.ptp(P["west.named_share"]) > 0


# --- re-review (S4_REVIEW.md, Re-review R2, R5) --------------------------------------------------------------------------------------


def test_screens_read_every_new_unread_reason(setup):
    """core.screened parses each unread reason as "model.<setting>: <word>"; with the harvest's rows in the table it must not fail,
    under the default and under each S4 variant, and every S4 row it screens out is screened as unread under a setting."""
    from model.core import ranged, screened
    from model.scenarios import variant_cfg

    cfg, table, _ = setup
    r = ranged(table)
    new = {h["param_id"] for h in csv.DictReader(open(HARVEST))}
    for c in (cfg, off(cfg)) + tuple(variant_cfg(cfg, v) for v in OFF + ("west_v4_no_tai_chips",)):
        scr = screened(c, r)
        assert all(scr[k].startswith(("unread under model.", "tied to ")) for k in scr if k in new)


def test_scoping_is_keyed_on_the_text(setup):
    """A scenario run without a base, outside the channel's scope, is the default's; a text that cuts a tai_chips input without
    case: TAI is refused."""
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    c = cfg
    P = draws(table, c, 8)
    r4 = existing(cfg)["R4"]
    for i in range(8):
        p = batch.draw(P, i)
        assert np.array_equal(west.simulate(p, c, grid, r4)["C"], west.simulate(p, variant_cfg(cfg, "west_v4_no_tai_chips"), grid, r4)["C"]), i
    with pytest.raises(AssertionError, match="needs case: TAI"):
        west.simulate(batch.draw(P, 0), c, grid, {"memory": 1.0})
    with pytest.raises(AssertionError, match="needs case: TAI"):
        west.simulate(batch.draw(P, 0), c, grid, {"fabtool": 1.0})


# --- D317: TAI-n's scope (option (a)) --------------------------------------------------------------------------------------------------

OUT_OF_SCOPE = ["ceria", "fused_quartz", "lasers", "neon", "optics", "phosphoric_acid", "si_wafer", "tantalum", "tool_parts", "vacuum_pumps", "wf6"]


def test_named_out_maps_the_inputs_without_a_named_row(setup):
    """west.named_out is the West side of the dollar spec's TAI inputs with no rc.named row (n and narrow, every country): spec/inputs.csv
    west_input where one is given, tai_chips' own names (neon, wf6), and fabtool for tool_parts."""
    cfg, _, _ = setup
    spec = yaml.safe_load(open(ROOT / "pipeline/retal/spec/cases.yaml"))
    rows = {r["param"] for r in csv.DictReader(open(ROOT / "params_retal/retal_cost.csv"))}
    lacking = sorted(i for i in spec["tai_inputs"] if any(f"rc.named.{v}.{i}.{c}" not in rows for v in ("n", "narrow") for c in ("us", "jp", "nl", "kr", "tw")))
    assert lacking == OUT_OF_SCOPE
    assert not any(f"rc.named.{v}.{i}.{c}" in rows for i in lacking for v in ("n", "narrow") for c in ("us", "jp", "nl", "kr", "tw"))
    wi = {r["input"]: r["west_input"] for r in csv.DictReader(open(ROOT / "pipeline/retal/spec/inputs.csv"))}
    chips = {"neon": "neon", "wf6": "wf6", "tool_parts": "fabtool"}  # tai_chips' inputs and the tool gate's key
    want = sorted({wi[i] or chips.get(i, "") for i in lacking} - {""})
    assert sorted(cfg["west"]["named_out"]) == want


def test_tai_n_drops_the_out_of_scope_cuts(setup):
    """A text with target keeps no cut of west.named_out (after the case keys are attached, fabtool included); TAI keeps them all; and
    TAI-n equals the rule before (D317's bar (2)) run with those keys at 0, every leaf, per draw and in the batch block."""
    from model.core import named_scope

    cfg, table, grid = setup
    ret = texts(cfg)
    for name in ("TAI-n", "TAI-n-narrow"):
        got = named_scope(cfg, v4_text(cfg, ret[name]))
        assert not set(got) & set(cfg["west"]["named_out"]) and got["target"] == ret[name]["target"]
    tai = named_scope(cfg, v4_text(cfg, ret["TAI"]))
    assert set(cfg["west"]["named_out"]) <= set(tai)
    P = draws(table, cfg, 8)
    zero = {k: 0.0 for k in cfg["west"]["named_out"]}
    bb = bwest.simulate(P, cfg, grid)
    for name in ("TAI-n", "TAI-n-narrow"):
        for i in range(8):
            p = batch.draw(P, i)
            b = west.simulate(p, cfg, grid)
            assert batch.compare(west.simulate(p, cfg, grid, ret[name], base=b), [west.simulate(p, cfg, grid, {**ret[name], **zero}, base=b)]) == []
        assert (
            batch.compare(
                bwest.simulate(P, cfg, grid, ret[name], base=bb),
                [west.simulate(batch.draw(P, i), cfg, grid, ret[name], base=west.simulate(batch.draw(P, i), cfg, grid)) for i in range(8)],
            )
            == []
        )


# --- D323, months side (S6 wiring): variant retal_v2 -----------------------------------------------------------------------------------


def _v2_table(table, cfg):
    """The table with each mapped row's low | central | high replaced by its v2 row's (as the dollar step's backtest.v2_substitute does):
    drawn on the same seed, each mapped row keeps its own stream (common random numbers with v1) and takes the v2 values."""
    from model.core import retal_mapped

    t = table.copy()
    cols = ["value_low", "value_central", "value_high"]
    for row, v2row in retal_mapped(cfg).items():
        if row in t.index:
            t.loc[row, cols] = [t.loc[v2row, c] for c in cols]
    return t


def test_retal_v2_changes_only_the_mapped_rows(setup):
    """D323 bar (2) (independent draws per row): under retal_v2 the four S4 cases equal the default run on draws in
    which each mapped row is re-ranged to its v2 row's values at its own quantile (the table with the v2 values, the same seed), every
    leaf to rtol 1e-9 (the quantile is read back through the row's CDF); every existing text equals the default bit for bit (it reads
    none of the rows); at the centrals the two are equal bit for bit; 12 draws, per draw and in the batch block."""
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = setup
    v2 = variant_cfg(cfg, "retal_v2")
    tsub = _v2_table(table, cfg)
    P, Ps = draws(table, cfg, 12), draws(tsub, cfg, 12)
    ret = {k: v for k, v in texts(cfg).items() if k not in C_TEXTS}  # D333's texts need model.west_case_texts on
    for i in range(12):
        p, ps = batch.draw(P, i), batch.draw(Ps, i)
        b, b2, bs = west.simulate(p, cfg, grid), west.simulate(p, v2, grid), west.simulate(ps, cfg, grid)
        assert batch.compare(b2, [b]) == [], i
        for name, cz in ret.items():
            got = west.simulate(p, v2, grid, cz, base=b2)
            if name in S4_TEXTS:
                assert batch.compare(got, [west.simulate(ps, cfg, grid, cz, base=bs)], rtol=1e-9, atol=1e-12) == [], (name, i)
            else:
                assert batch.compare(got, [west.simulate(p, cfg, grid, cz, base=b)]) == [], (name, i)
    c, cs = values(table), values(tsub)
    for name in S4_TEXTS:
        assert (
            batch.compare(
                west.simulate(c, v2, grid, ret[name], base=west.simulate(c, v2, grid)),
                [west.simulate(cs, cfg, grid, ret[name], base=west.simulate(cs, cfg, grid))],
            )
            == []
        ), name
    bb = bwest.simulate(P, v2, grid)
    for name in S4_TEXTS:
        assert (
            batch.compare(
                bwest.simulate(P, v2, grid, ret[name], base=bb),
                [west.simulate(batch.draw(P, i), v2, grid, ret[name], base=west.simulate(batch.draw(P, i), v2, grid)) for i in range(12)],
            )
            == []
        ), name
    from model.core import retal_mapped, retal_rows  # each row's own quantile: ranks kept, no shared draw

    q = retal_rows(dict(P), v2)
    rows = [r for r in retal_mapped(cfg) if isinstance(P.get(r), np.ndarray)]
    assert len(rows) >= 2 and all(np.array_equal(np.argsort(P[r]), np.argsort(q[r])) for r in rows)
    assert any(not np.array_equal(q[a], q[b]) for a in rows for b in rows if a != b and a.endswith(".reroute") and b.endswith(".reroute"))


def test_retal_v2_rows_and_their_reading(setup):
    """The mapped rows are exactly the West mirrors of the s6_mapping's rows (stock: six inputs; rerouting: five, memory's kept); each is
    still read under retal_v2 (its own draw, re-ranged) and the v2 rows' draws are read by no run (core.unread_rows); model.s6_rows'
    table names the v2 row whose values each mapped row takes."""
    from model import s6_rows
    from model.core import retal_mapped
    from model.scenarios import variant_cfg

    cfg, table, _ = setup
    smap = yaml.safe_load(open(ROOT / "pipeline/retal/spec/backtest_episodes_v2.yaml"))["s6_mapping"]["rows"]
    west_of = {"fabtool": "tool_parts"}
    want = {}
    for j in NEW_INPUTS + ["fabtool"]:
        for kind, rc, v2row in (("stock_months", "stock", "west.v2.stock_months.default"), ("reroute", "reroute", "west.v2.reroute.level")):
            src = smap.get(f"rc.{rc}.{west_of.get(j, j)}.us")
            if src is not None:
                assert src == {"stock": "rc.v2.stock.default", "reroute": "rc.v2.reroute.level"}[rc]
                want[f"west.{j}.{kind}"] = v2row
    assert retal_mapped(cfg) == want and "west.memory.reroute" not in want and len(want) == 11
    from model.core import RETAL_V2_RANGES  # values()' _v2_ranges: exactly what retal_v2 reads

    assert RETAL_V2_RANGES == set(want) | set(want.values())
    why = unread_rows(cfg, table.index)
    assert "west.v2.reroute.level" in why and "west.v2.stock_months.default" in why and not any(r in why for r in want)
    why2 = unread_rows(variant_cfg(cfg, "retal_v2"), table.index)  # D323: each mapped row keeps its own draw (read);
    assert not any(r in why2 for r in want) and "west.v2.reroute.level" in why2  # the v2 rows lend their ranges only
    t = s6_rows.table(cfg, table.index)
    v1 = {(r["case"], r["west_input"]): r for r in t if r["version"] == "v1"}
    v2 = {(r["case"], r["west_input"]): r for r in t if r["version"] == "v2"}
    assert v1.keys() == v2.keys() and {c for c, _ in v1} == set(s6_rows.CASES)
    for k in v1:
        for col in ("stock_row", "reroute_row"):
            r = v1[k][col]
            assert v2[k][col] == (f"{r} at {want[r]}'s values" if r in want else r), (k, col)
    assert ("TAI-n", "neon") not in v1 and ("TAI", "neon") in v1 and ("TCB", "legacy_chips") in v1


# --- D333: months-side case 1 (C1), case 2 (C2) and TAI-dc (flag model.west_case_texts) ----------------------------------------------


def c_cfg(cfg):
    from model.scenarios import variant_cfg

    return variant_cfg(cfg, "west_case_texts")


def _zero_outbid(P, n):
    """Every West outbid row (and its .v4 twin) at 0: TAI run as TAI-dc's rule for its buyers (outbid 0 on every input)."""
    P = dict(P)
    for k in [k for k in P if k.startswith("west.") and k.endswith((".outbid", ".outbid.v4"))]:
        P[k] = np.zeros(n) if isinstance(P[k], np.ndarray) else 0.0
    return P


def test_c_texts_are_refused_with_the_flag_off_and_stack_as_stated(setup):
    """Off: C1, C2 and TAI-dc are refused. C2's text is the union of C1's and TAI's keys (after their case keys are attached), each key in
    both written as the two layers' list, TCB's cascade kept; core.stacked gives 1 - (1 - d1)(1 - d2)."""
    from model.core import named_scope, stacked, v4_text

    cfg, table, grid = setup
    ret = texts(cfg)
    p = batch.draw(draws(table, cfg, 2), 0)
    for name in C_TEXTS:
        with pytest.raises(AssertionError, match="west_case_texts"):
            west.simulate(p, cfg, grid, ret[name], base=west.simulate(p, cfg, grid))
    c = c_cfg(cfg)
    att = lambda t: named_scope(c, v4_text(c, t))  # noqa: E731
    c1, tai, c2 = att(ret["C1"]), att(ret["TAI"]), att(ret["C2"])
    keys = lambda t: {k for k in t if k not in SPECIAL}  # noqa: E731
    assert keys(c2) == keys(c1) | keys(tai)
    for k in keys(c2):
        if k in c1 and k in tai and c1[k] != tai[k]:
            assert c2[k] == [c1[k], tai[k]], k
        else:
            assert c2[k] == (c1.get(k) if k in c1 else tai[k]), k
    assert c2["cascade"] == c1["cascade"] == "retal.TCB.cascade" and c2["target"] == "dc" and c1["fabtool"] == "retal.C1.depth.art4"
    v = {"a": 0.3, "b": 0.6}
    assert stacked(v.get, ["a", "b"]) == 1 - (1 - 0.3) * (1 - 0.6) and stacked(v.get, "a") == 0.3


def measure_d333(cfg, table, grid, n=N):
    """D333 bar (2) on n draws (seed 1), flag on."""
    c = c_cfg(cfg)
    ret = texts(c)
    P = draws(table, c, n)
    tcb, c1 = pair_runs(P, c, ret["TCB"], c, ret["C1"], grid)
    P0 = dict(P, **{"retal.C1.depth.art4": np.zeros(n)})
    tcb0, c1_0 = pair_runs(P0, c, ret["TCB"], c, ret["C1"], grid)
    tai, dc = pair_runs(P, c, ret["TAI"], c, ret["TAI-dc"], grid)
    Pz = _zero_outbid(P, n)
    tai_z, dc_z = pair_runs(Pz, c, ret["TAI"], c, ret["TAI-dc"], grid)
    c2 = pair_runs(P, c, {}, c, ret["C2"], grid)[1]
    Pc = dict(P, **{"retal.TCB.cascade": np.zeros(n)})
    c2_0, dc_0 = pair_runs(Pc, c, ret["C2"], c, ret["TAI-dc"], grid)
    leaves = lambda a, b: [i for i in range(n) if batch.compare(a[i], [b[i]]) != []]  # noqa: E731
    return dict(
        c1_over_tcb=worse(tcb, c1, None),
        c1_gain=gain(tcb, c1),
        c1_art4_0_differs=leaves(c1_0, tcb0),
        dc_over_tai=worse(tai, dc, None),
        dc_gain=gain(tai, dc),
        dc_vs_tai_outbid0_differs=leaves(dc_z, tai_z),
        c2_over_c1=worse(c1, c2, None),
        c2_gain_c1=gain(c1, c2),
        c2_over_dc=worse(dc, c2, None),
        c2_gain_dc=gain(dc, c2),
        c2_cascade0_differs=leaves(c2_0, dc_0),
        c1_q8=ratio_q8(tcb, c1, P),
        c1_q16=ratio_q8(tcb, c1, P, 16),
        c2_q8=ratio_q8(c1, c2, P),
        c2_q16=ratio_q8(c1, c2, P, 16),
        dc_q8=ratio_q8(tai, dc, P),
    )


def test_d333_bar2_invariants(setup):
    """D333 bar (2) at the parameter values it was written for: west.gate0 0.08|0.13|0.2 (pinned since D-RS-C2-G0 widened the high
    end to 0.34; the bounds are the original ones)."""
    cfg, table, grid = setup
    table = table.copy()
    table.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    m = measure_d333(cfg, table, grid)
    assert m["c1_over_tcb"] == [] and m["c1_art4_0_differs"] == [], m
    assert m["dc_over_tai"] == [] and m["dc_vs_tai_outbid0_differs"] == [], m
    assert m["c2_over_c1"] == [] and m["c2_over_dc"] == [] and m["c2_cascade0_differs"] == [], m
    # measured 0.029%, 1.27%, 6e-6, 0.29% on the build's base; on the integration base (int-c2fix) dc_gain is 1.70% (D-RS-C2-13)
    assert m["c1_gain"] < 0.001 and m["dc_gain"] < 0.02 and m["c2_gain_c1"] < 1e-4 and m["c2_gain_dc"] < 0.005, m


def test_d333_bar2_invariants_gate0_widened(setup):
    """D333 bar (2) at the current west.gate0 range (0.08|0.13|0.34, D-RS-C2-G0). The structural invariants are the same. The gain
    bounds are the test's own gain tolerances, not values read off this range: C2's gain over C1 is held to C1's own gain bound
    (0.001: no text may lift compute above its baseline by more than the build-out's documented recovery artefact for C1), C2 over
    dc to its existing 0.005. Measured on adding the test: c2_gain_c1 1.9e-4.
    dc over TAI (D-RS-C2-13, a test change made after seeing dc_gain 2.68% at this range): no gain tripwire is set for dc here. The
    only bound on dc over TAI at the widened range is worse() (BANK_Q = 1.06 a quarter, BANK_SUM over the run: the West block's
    banked-stock limit, an empirical tolerance from the west._sites docstring's measurements)."""
    m = measure_d333(*setup)
    assert m["c1_over_tcb"] == [] and m["c1_art4_0_differs"] == [], m
    assert m["dc_over_tai"] == [] and m["dc_vs_tai_outbid0_differs"] == [], m
    assert m["c2_over_c1"] == [] and m["c2_over_dc"] == [] and m["c2_cascade0_differs"] == [], m
    assert m["c1_gain"] < 0.001 and m["c2_gain_c1"] < 0.001 and m["c2_gain_dc"] < 0.005, m


def test_d333_batch_equals_per_draw(setup):
    cfg, table, grid = setup
    c = c_cfg(cfg)
    ret = texts(c)
    P = draws(table, c, 8)
    bb = bwest.simulate(P, c, grid)
    bases = [west.simulate(batch.draw(P, i), c, grid) for i in range(8)]
    for name in C_TEXTS:
        assert (
            batch.compare(
                bwest.simulate(P, c, grid, ret[name], base=bb), [west.simulate(batch.draw(P, i), c, grid, ret[name], base=bases[i]) for i in range(8)]
            )
            == []
        ), name


def test_d333_stacking_on_constructed_depths(setup):
    """With TAI's depth at 0, C2's input keys are C1's (1 - (1 - d)(1 - 0)), so C2 equals C1 run with outbid 0 (dc), to rounding."""
    from model.core import values

    cfg, table, grid = setup
    c = c_cfg(cfg)
    ret = texts(c)
    p = _zero_outbid(values(table, {"retal.TAI.depth": 0.0}), 1)
    b = west.simulate(p, c, grid)
    assert batch.compare(west.simulate(p, c, grid, ret["C2"], base=b), [west.simulate(p, c, grid, ret["C1"], base=b)], rtol=1e-12, atol=1e-12) == []


def test_d333_bar3_hand_checks(setup):
    """Pre-registered (S4_deviation_drafts.md, D333; hand values from baseline runs only): TAI-dc memory alone 1.100 months at q = 8;
    C2 legacy chips alone 0.876 at q = 8; C1's art. 4 step, fab tools alone at depth 0.5, judged at q = 16, hand 0.145 (q = 8 hand 0)."""
    from model.core import values

    cfg, table, grid = setup
    cfg = filed(cfg)
    c = c_cfg(cfg)
    p = memory_case(table, 0.3)
    b = west.simulate(p, c, grid)
    hand = hand_delay(p, c, grid, b, p["west.memory.china_share"], Q8)
    got, _ = model_delay(p, c, grid, {**alone(c, memory=1.0), "target": "dc"}, Q8, b)
    assert abs(hand - 1.100) < 0.001 and close(got, hand), ("TAI-dc", got, hand)
    p = values(table, {f"west.legacy_chips.{k}": 0.0 for k in MEMORY_OFF} | {"west.spare_china_share": 1.0})
    b = west.simulate(p, c, grid)
    hand = hand_delay(p, c, grid, b, p["west.legacy_chips.china_share"], Q8)
    got, _ = model_delay(p, c, grid, {**alone(c), "case": "C2", "target": "dc", "legacy_chips": ["retal.TCB.depth.nexperia", "retal.TAI.depth"]}, Q8, b)
    assert abs(hand - 0.876) < 0.001 and close(got, hand), ("C2", got, hand)
    p = values(table, {"retal.C1.depth.art4": 0.5})
    b = west.simulate(p, c, grid)
    x = tool_x(p, grid, depth=p["retal.C1.depth.art4"])
    text = {**alone(c), "case": "C1", "fabtool": "retal.C1.depth.art4"}
    hand16 = hand_delay(p, c, grid, b, x, Q16)
    got16, _ = model_delay(p, c, grid, text, Q16, b)
    assert abs(hand16 - 0.145) < 0.001 and close(got16, hand16), ("C1 q16", got16, hand16)
