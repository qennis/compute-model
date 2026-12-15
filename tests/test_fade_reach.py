"""Fade reach (D-RS-FADE-06, 06a, 06d): model.fade_form reach and model.parts_supply.

The five tests: (1) continuous reproduces the snapshots (replicate --check and its variants, run as commands, not here; and
here: continuous never reads the new rows; since D-RS-FADE-07 reach is the default and continuous the variant fade_form_continuous); (2) reach with held = [], both tiers none and repair_down 0 is bitwise equal to
continuous; (3) monotone in each tier at every draw and step; (4) both tiers all with lambda_q 0: the litho fade is that of the
untiered rows (diagnostics; set-up events off) and repair_down only, and the parts outputs U / Q / S are those of that fade;
(5) china.simulate vs bchina parity under the flag. Plus the parts-supply states' mechanics (06a)."""

import copy
import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from tests.test_batch_china import _diff, _take


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(["params", "params_resp"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _cfg(china_over=None, **m):
    cfg = copy.deepcopy(_setup()[0])
    c = dict(cfg, phase2=cfg["phase6"])
    c["model"] = dict(c["model"], **m)
    if china_over:
        c["china"] = dict(c["china"], reach=dict(c["china"]["reach"], **china_over))
    return c


@functools.cache
def _P0(n=6, seed=11):
    c = _cfg()
    names, X = sample(_setup()[1], n, seed, *sampling_args(c))
    return batch.values_batch(_setup()[1], names, X)


def _P(**pin):
    P = dict(_P0())
    N = batch.size(P)
    for k, v in pin.items():
        P[k] = np.full(N, float(v))
    return P


def _run(c, P, scen="M"):
    grid = _setup()[2]
    spec = phase2.specs(c)[0][scen]
    b = bchina.simulate(P, c, grid, full=True)
    return b, bchina.simulate(P, c, grid, spec, base=b, full=True)


LG = "litho"


def _svc(out):
    return {w: np.asarray(v) for w, v in out["fade"].items()}


def test_defaults_and_rows():
    cfg, table, _ = _setup()
    # D-RS-FADE-07: reach is the default; continuous, the default before, is the variant fade_form_continuous
    assert cfg["model"]["fade_form"] == "reach" and cfg["model"]["parts_supply"] == "drawn"
    assert cfg["variants"]["fade_form_continuous"] == {"fade_form": "continuous"}
    assert cfg["model"]["cal_reach_F"] == "all" and cfg["model"]["cal_reach_O"] == "none" and cfg["model"]["reach_coupling"] == "F"
    assert cfg["china"]["litho_group"] == LG
    r = cfg["china"]["reach"]
    subs = [e[0] for e in cfg["china"]["subsystems"][r["table"]]]
    tiers = set(r["tier_F"]) | set(r["tier_O"]) | set(r["held"])
    assert tiers <= set(subs) and not set(r["tier_F"]) & set(r["tier_O"]) and not set(r["held"]) & (set(r["tier_F"]) | set(r["tier_O"]))
    for t in "FO":
        assert [float(table.loc[f"svc.scanner_q1.reach_{t}.{lv}", "value_central"]) for lv in ("none", "half", "all")] == [0, 0.5, 1]
    assert [table.loc["svc.scanner_q1.repair_down", k] for k in ("value_low", "value_central", "value_high")] == ["0", "0.018", "0.1"]
    for v in ("fade_reach", "fade_reach_coupling_O", "parts_stocked", "parts_dry"):
        assert cfg["variants"][v]["fade_form"] == "reach"


def test_continuous_ignores_reach_settings():
    """(1, in code) under continuous the reach and parts flags are never read: any setting gives the same output. (continuous is
    set explicitly: the default is reach since D-RS-FADE-07.)"""
    P = _P()
    _, a = _run(_cfg(fade_form="continuous"), P)
    _, b = _run(_cfg({"held": []}, fade_form="continuous", cal_reach_F="none", cal_reach_O="all", reach_coupling="O"), P)
    assert _diff(a, b) == []


def test_reach_none_is_continuous_bitwise():
    """(2) reach, held = [], both tiers none, repair_down 0: bit for bit the continuous output, for either coupling tier."""
    P = _P(**{"svc.scanner_q1.repair_down": 0})
    b0, s0 = _run(_cfg(fade_form="continuous"), P)  # continuous set explicitly (the default is reach since D-RS-FADE-07)
    for cpl in ("F", "O"):
        b1, s1 = _run(_cfg({"held": []}, fade_form="reach", cal_reach_F="none", cal_reach_O="none", reach_coupling=cpl), P)
        assert _diff(b0, b1) == [] and _diff(s0, s1) == [], cpl


def _tier_svc(cpl, tier, other, P, **m):
    o = "O" if tier == "F" else "F"
    return [
        _svc(_run(_cfg(fade_form="reach", reach_coupling=cpl, **{f"cal_reach_{tier}": lv, f"cal_reach_{o}": other}, **m), P)[1])
        for lv in ("none", "half", "all")
    ]


TIERS = (("F", "none"), ("F", "all"), ("O", "none"), ("O", "all"))


@pytest.mark.parametrize("cpl", ["F", "O"])
def test_monotone_in_each_tier(cpl):
    """(3) more reach, less fade: the litho service multiplier none <= half <= all at every draw and step, in each tier, with the
    other tier at none and at all. Exact with ageing_basis calendar (the reach term alone); under the default pulses see the next
    test (the ageing_use knock-on, reported there)."""
    P = _P()
    for tier, other in TIERS:
        svc = _tier_svc(cpl, tier, other, P, ageing_basis="calendar")
        for w in svc[0]:
            assert np.all(svc[0][w] <= svc[1][w] + 1e-15) and np.all(svc[1][w] <= svc[2][w] + 1e-15), (tier, other, w)
        assert any(np.any(svc[0][w] < svc[2][w]) for w in svc[0]), (tier, other)


class _HeldUse:
    """bchina's china.ageing_use, recording its outputs (one per call, in call order) in one run and replaying them, call by call,
    in the next: the use path (scanner use since the cut, which drives the use-aged rows, china.ageing.rows) is then held at the
    first run's across a reach step, so only the reach term itself differs between the two runs."""

    def __init__(self, orig):
        self.orig, self.rec, self.i = orig, [], None

    def replay(self):
        self.i = 0

    def __call__(self, rate_up, k_cut, dt_q):
        u = self.orig(rate_up, k_cut, dt_q)
        if self.i is None:
            self.rec.append(u)
            return u
        r = self.rec[self.i]
        self.i += 1
        assert r.shape == u.shape
        return r


# D-RS-FADE-SW-01 item 1: the half -> all departure's measured gap, (half - all) / all of the litho service multiplier on these
# draws (_P0: 6 draws, seed 11, scenario M, bchina): 5.5e-15 (2.66e-15 absolute) at coupling O, tier F stepping with tier O none,
# window ai, draw 5, step 33 (multiplier 0.483); zero in the other seven combinations. Rounded up to one figure.
REL_GAP_HALF_ALL = 6e-15


def test_ageing_use_knock_on_is_the_only_departure(monkeypatch):
    """Under ageing_basis pulses (the default) more tier-F reach keeps more uptime, so the scanners are used more and the use-aged
    row (china.ageing.rows: lens_ageing, tier O) ages faster: the multiplier can fall a little as reach rises. Ruling 0a allows that
    departure, the use knock-on only (D-RS-FADE-SW-01,
    D-RS-FADE-07i item 4). For each step (none -> half, half -> all), each tier with the other at none and at all, either coupling:
    (0) the use channel is lens_ageing's alone (china.ageing.rows), under pulses;
    (a) channel: with the use path held at the lower level's (_HeldUse) the step is monotone at every draw, window and step (to
        1e-15, as test_monotone_in_each_tier): a departure through any other channel fails here where the step's direct gain
        does not cover it, and (c) catches the rest (half -> all) at the gap;
    (b) attribution: wherever the full step departs, the departure is at most the use knock-on there (the higher level with use
        held minus the higher level in full);
    (c) size: half -> all departs by at most the measured relative gap REL_GAP_HALF_ALL; none -> half by under 1e-3, and it
        does depart somewhere (the knock-on is real, 2.3e-4 on these draws). Exact monotonicity under calendar: the previous test."""
    cfg = _setup()[0]
    assert cfg["model"]["ageing_basis"] == "pulses"
    assert cfg["china"]["ageing"] == {"table": "scanner_q1", "rows": ["lens_ageing"]}  # the one use-aged row: lens_ageing
    P = _P()
    held = _HeldUse(bchina.ageing_use)
    monkeypatch.setattr(bchina, "ageing_use", held)
    worst, worst_rel = 0.0, 0.0
    for cpl in ("F", "O"):
        for tier, other in TIERS:
            o = "O" if tier == "F" else "F"

            def svc_at(lv, cpl=cpl, tier=tier, other=other, o=o):
                return _svc(_run(_cfg(fade_form="reach", reach_coupling=cpl, **{f"cal_reach_{tier}": lv, f"cal_reach_{o}": other}), P)[1])

            full = {}
            for lo, hi in (("none", "half"), ("half", "all")):
                held.rec, held.i = [], None
                s_lo = full[lo] = svc_at(lo)  # in full: each level its own use path (recorded)
                n = len(held.rec)
                assert n, "no use-aged row read: the knock-on channel is not exercised"
                s_hi = full[hi] = svc_at(hi)
                assert len(held.rec) == 2 * n, (len(held.rec), n)
                held.rec = held.rec[:n]  # the lower level's use path
                held.replay()
                s_hi_held = svc_at(hi)  # the higher level, use held at the lower level's
                assert held.i == n, (held.i, n)
                held.i = None
                for w in s_lo:
                    dep = s_lo[w] - s_hi[w]
                    assert np.all(s_lo[w] <= s_hi_held[w] + 1e-15), ("channel", cpl, tier, other, lo, hi, w)  # (a)
                    knock = s_hi_held[w] - s_hi[w]
                    assert np.all(dep <= np.maximum(knock, 0.0) + 1e-15), ("attribution", cpl, tier, other, lo, hi, w)  # (b)
                    if lo == "half":
                        with np.errstate(divide="ignore", invalid="ignore"):
                            worst_rel = max(worst_rel, float(np.where(dep > 0, dep / s_hi[w], 0.0).max()))
                    else:
                        worst = max(worst, float(dep.max()))
            for w in full["none"]:
                assert np.all(full["none"][w] <= full["all"][w] + 1e-3), (cpl, tier, other, w)
    assert worst_rel <= REL_GAP_HALF_ALL, worst_rel  # (c)
    assert 0 < worst < 1e-3, worst


def _scaled(P, names, f):
    """P with the drift rows `names` scaled by f, draw and table range alike (the drift draws read both: copula / common)."""
    P = dict(P, _rows=dict(P["_rows"]))
    for k in names:
        P[k] = f * np.asarray(P[k])
        P["_rows"][k] = tuple(f * x for x in P["_rows"][k])
    return P


def test_all_all_leaves_diagnostics_and_repair_only():
    """(4) both tiers all, lambda_q 0 (no set-up events): the tier rows add nothing (doubling their drift, draw and range, changes
    no output), and with the untiered drift row (diagnostics) at 0 and repair_down 0 there is no litho fade; with repair_down r the
    loss is linear in r and at most r (r times the cut's weight). The parts outputs U / Q / S are unchanged by the tier rows."""
    cfg = _setup()[0]
    rc = cfg["china"]["reach"]
    subs = [e[0] for e in cfg["china"]["subsystems"]["scanner_q1"]]
    tiered = [f"svc.scanner_q1.{s}.drift_q" for s in subs if s in set(rc["tier_F"]) | set(rc["tier_O"])]
    assert [s for s in subs if s not in set(rc["tier_F"]) | set(rc["tier_O"]) | set(rc["held"])] == ["setup_up", "setup", "diagnostics"]
    c = _cfg(fade_form="reach", cal_reach_F="all", cal_reach_O="all")
    pin = {"svc.scanner_q1.setup.lambda_q": 0}
    P = _P(**pin)
    _, s = _run(c, P)
    _, s2 = _run(c, _scaled(P, tiered, 2.0))
    assert _diff(s, s2) == []  # every output, the parts layer's U / Q / S included
    _, sc = _run(_cfg(fade_form="continuous"), P)  # continuous set explicitly (the default is reach since D-RS-FADE-07)
    assert _diff(sc["fade"], s["fade"]) != []  # while under continuous the tier rows do fade the scanners
    P0 = _scaled(_P(**pin, **{"svc.scanner_q1.repair_down": 0}), ["svc.scanner_q1.diagnostics.drift_q"], 0.0)
    _, z = _run(c, P0)
    for w, v in _svc(z).items():
        assert np.all(v == 1.0), w
    # repair_down alone: the loss is r times the litho parts clock (D-RS-FADE-07d: the legal cut on the ASML-origin parts), so
    # linear in r and at most r
    v1, v2 = (_svc(_run(c, dict(P0, **{"svc.scanner_q1.repair_down": np.full(batch.size(P0), r)}))[1]) for r in (0.05, 0.1))
    for w in v1:
        assert np.allclose(1 - v2[w], 2 * (1 - v1[w]), atol=1e-12) and np.all(1 - v1[w] <= 0.05 + 1e-12) and np.any(v1[w] < 1), w
    for k in ("U", "Q", "S"):
        assert k in s and _diff(s[k], s2[k]) == [], k


@pytest.mark.parametrize(
    "m",
    [
        dict(fade_form="reach"),
        dict(fade_form="reach", reach_coupling="O"),
        dict(fade_form="reach", cal_reach_F="half", cal_reach_O="half"),
        dict(fade_form="reach", parts_supply="stocked"),
        dict(fade_form="reach", parts_supply="dry"),
        dict(cut_clock="lever"),
        dict(fade_form="reach", cut_clock="lever"),
        dict(fade_form="reach", cal_reach_F_ai_yield="half"),
        dict(fade_form="reach", cut_clock="lever", cut_clock_terms=["loop", "ageing"]),
    ],
)
def test_engine_parity(m):
    """(5) china.simulate vs bchina, draw by draw, baseline and scenario M."""
    c = _cfg(**m)
    grid = _setup()[2]
    P = _P()
    spec = phase2.specs(c)[0]["M"]
    bb = bchina.simulate(P, c, grid, full=True)
    sb = bchina.simulate(P, c, grid, spec, base=bb, full=True)
    for i in range(batch.size(P)):
        base = china.simulate(batch.draw(P, i), c, grid)
        assert _diff(_take(bb, i), base)[:3] == [], i
        assert _diff(_take(sb, i), china.simulate(batch.draw(P, i), c, grid, spec, base=base))[:3] == [], i


def test_reach_rows_required_and_levels_checked():
    cfg, _, grid = _setup()
    t0 = apply_overrides(load_params(["params"]), cfg.get("overrides"))
    # D-RS-FADE-07: the reach rows are in params/ since; the refusal is proved on a table without them
    t0 = t0.drop(index=[r for r in t0.index if r.startswith("svc.scanner_q1.reach_") or r == "svc.scanner_q1.repair_down"])
    c = _cfg(fade_form="reach")
    names, X = sample(t0, 3, 1, *sampling_args(c))
    with pytest.raises(KeyError, match="params_resp"):
        bchina.simulate(batch.values_batch(t0, names, X), c, grid)
    with pytest.raises(ValueError, match="cal_reach_F"):
        china.reach_spec(_P(), _cfg(fade_form="reach", cal_reach_F="most"), "scanner_q1")
    with pytest.raises(ValueError, match="reach_coupling"):
        china.reach_spec(_P(), _cfg(fade_form="reach", reach_coupling="X"), "scanner_q1")
    assert china.reach_spec(_P(), _cfg(fade_form="reach"), "other_table") is None


@pytest.mark.parametrize("ps", ["stocked", "dry", "leak_all"])
def test_engine_parity_parts_states(ps):
    """06m: the fade-relevant parts states and the all-parts pin, china.simulate vs bchina."""
    _parity(_cfg(fade_form="reach", parts_supply=ps), phase2.specs(_cfg())[0]["M"])


def test_parts_states_reach_only_the_litho_items():
    """06m: stocked pins leakage on china.parts_supply.items only, leak_all on every part: they differ; with the items emptied,
    stocked is the stockpile alone (it still moves the pools) and leak_all is unchanged."""
    P = _P()

    def run(ps, items=None):
        c = _cfg(fade_form="reach", parts_supply=ps)
        if items is not None:
            c["china"] = dict(c["china"], parts_supply=dict(c["china"]["parts_supply"], items=items))
        return _run(c, P)[1]

    assert _diff(run("stocked"), run("leak_all")) != []
    assert _diff(run("leak_all"), run("leak_all", [])) == []
    assert _diff(run("stocked"), run("stocked", [])) != []
    with pytest.raises(ValueError, match="parts_supply"):
        run("leak_some")


def _cuts_by_key(c, P, monkeypatch):
    """Every bchina._Cuts.cut a scenario-M run makes: {(lever, item, kind): the (N, T) cut}."""
    seen, orig = {}, bchina._Cuts.cut

    def spy(self, lever, item, kind=None):
        res = orig(self, lever, item, kind)
        seen[(lever, item, kind or item.split(":")[0])] = np.array(res, dtype=float, copy=True)
        return res

    monkeypatch.setattr(bchina._Cuts, "cut", spy)
    bchina._PCACHE.clear()
    _run(c, P)
    monkeypatch.setattr(bchina._Cuts, "cut", orig)
    bchina._PCACHE.clear()
    return seen


@pytest.mark.parametrize("ps", ["stocked", "dry"])
def test_parts_states_change_exactly_the_four_litho_part_cuts(ps, monkeypatch):
    """FR-R3-17 (D-RS-FADE-06n): the cuts that stocked / dry change are exactly the part cuts of china.parts_supply.items (every
    lever they are cut on); no other part, no service or tool cut. A pin that reached any extra part would fail."""
    P = _P()
    base = _cuts_by_key(_cfg(fade_form="reach"), P, monkeypatch)
    new = _cuts_by_key(_cfg(fade_form="reach", parts_supply=ps), P, monkeypatch)
    assert set(base) == set(new)
    changed = {k for k in base if not np.array_equal(base[k], new[k])}
    items = set(_setup()[0]["china"]["parts_supply"]["items"])
    assert {k[1] for k in changed} == items and all(k[2] == "part" for k in changed), sorted(changed)
    assert {k for k in base if k[1] in items and k[2] == "part" and np.any(base[k] > 0)} <= changed


def test_parts_supply_states_move_the_parts_layer_only_as_named():
    """06a: stocked and dry change the scanner parts' pools; drawn is the reach headline."""
    P = _P()
    _, h = _run(_cfg(fade_form="reach"), P)
    _, st = _run(_cfg(fade_form="reach", parts_supply="stocked"), P)
    _, dr = _run(_cfg(fade_form="reach", parts_supply="dry"), P)
    assert _diff(h["S"], st["S"]) != [] and _diff(h["S"], dr["S"]) != []
    with pytest.raises(ValueError, match="parts_supply"):
        _run(_cfg(fade_form="reach", parts_supply="dry_ish"), P)


def test_cut_clock():
    """D-RS-FADE-06f: model.cut_clock lever changes nothing where the scanner lever's cut is the scenario's first (a scenario of the
    scanner lever alone), and moves the fade where other levers cut first (M: the US levers before NL's scanner service)."""
    P = _P()
    grid = _setup()[2]
    lev = _setup()[0]["china"]["groups"][LG].get("lever", "NL")
    for m in ({}, {"fade_form": "reach"}):
        for c_A, same in (({lev: 1}, True), (phase2.specs(_cfg())[0]["M"], False)):
            outs = []
            for clock in ("scenario", "lever"):
                c = _cfg(cut_clock=clock, **m)
                b = bchina.simulate(P, c, grid, full=True)
                outs.append(bchina.simulate(P, c, grid, c_A, base=b, full=True))
            assert (_diff(outs[0], outs[1]) == []) == same, (m, c_A)


def test_ai_yield_state():
    """D-RS-FADE-06h item 5: cal_reach_F_ai_yield all is the reach headline bit for bit; half moves the fade."""
    P = _P()
    _, a = _run(_cfg(fade_form="reach"), P)
    _, b = _run(_cfg(fade_form="reach", cal_reach_F_ai_yield="all"), P)
    _, c = _run(_cfg(fade_form="reach", cal_reach_F_ai_yield="half"), P)
    assert _diff(a, b) == []
    assert _diff(a, c) != []
    with pytest.raises(ValueError, match="cal_reach_F_ai_yield"):
        _run(_cfg(fade_form="reach", cal_reach_F_ai_yield="most"), P)


def test_cut_clock_terms():
    """D-RS-FADE-06h item 4: cut_clock_terms all is cut_clock lever's default; no term at all is the scenario clock."""
    P = _P()
    grid = _setup()[2]
    c_A = phase2.specs(_cfg())[0]["M"]
    outs = {}
    for k, m in (
        ("scen", {}),
        ("all", {"cut_clock": "lever"}),
        ("all2", {"cut_clock": "lever", "cut_clock_terms": ["grow", "loop", "cover", "ageing"]}),
        ("none", {"cut_clock": "lever", "cut_clock_terms": []}),
    ):
        c = _cfg(**m)
        b = bchina.simulate(P, c, grid, full=True)
        outs[k] = bchina.simulate(P, c, grid, c_A, base=b, full=True)
    assert _diff(outs["all"], outs["all2"]) == []
    assert _diff(outs["scen"], outs["none"]) == []
    assert _diff(outs["scen"], outs["all"]) != []


# D-RS-FADE-06k item 9 (the review's test gaps): fleet_takeover under the lever clock; a non-zero grow term on the lever clock; engine
# parity under a realloc mix cell and with the kernel off.
GATE = dict(scanner_gate="fails", scanner_table="b13b")  # the gate's coupled rows (china.gate) drift with time: grow is not 1


def _parity(c, spec, P=None):
    grid = _setup()[2]
    P = P or _P()
    bb = bchina.simulate(P, c, grid, full=True)
    sb = bchina.simulate(P, c, grid, spec, base=bb, full=True)
    for i in range(batch.size(P)):
        base = china.simulate(batch.draw(P, i), c, grid)
        assert _diff(_take(bb, i), base)[:3] == [], i
        assert _diff(_take(sb, i), china.simulate(batch.draw(P, i), c, grid, spec, base=base))[:3] == [], i
    return sb


def _kernel_parity(c, spec):
    """bchina's numpy step loop (kernel off) against the kernel, every output; returns the numpy path's scenario output."""
    from model import bchina_jit

    grid = _setup()[2]
    P = _P()
    was, outs = bchina_jit.ON, []
    try:
        for on in [False, True] if was else [False]:
            bchina_jit.ON = on
            bchina._PCACHE.clear()
            b = bchina.simulate(P, c, grid, full=True)
            outs.append(bchina.simulate(P, c, grid, spec, base=b, full=True))
    finally:
        bchina_jit.ON = was
        bchina._PCACHE.clear()
    if len(outs) == 2:
        assert _diff(outs[0], outs[1])[:3] == []
    return outs[0]


@pytest.mark.parametrize("m", [{}, {"fade_form": "reach"}])
def test_fleet_takeover_on_the_lever_clock(m):
    """fleet_takeover with cut_clock lever: no clock term is the scenario clock bit for bit, every term moves it, and the engines
    agree under the lever clock (china.simulate does not build the takeover, so bchina's kernel against its numpy loop)."""
    P = _P()
    grid = _setup()[2]
    c_A = phase2.specs(_cfg())[0]["M"]
    outs = {}
    for k, mm in (("scen", {}), ("none", {"cut_clock": "lever", "cut_clock_terms": []}), ("all", {"cut_clock": "lever"})):
        c = _cfg(fleet_takeover=True, **m, **mm)
        b = bchina.simulate(P, c, grid, full=True)
        outs[k] = bchina.simulate(P, c, grid, c_A, base=b, full=True)
    assert _diff(outs["scen"], outs["none"]) == []
    assert _diff(outs["scen"], outs["all"]) != []
    _kernel_parity(_cfg(fleet_takeover=True, cut_clock="lever", **m), c_A)  # takeover is built in bchina only: kernel vs numpy


def test_grow_term_on_the_lever_clock_is_live():
    """With the gate failing (its coupled rows' drift grows with time since the cut), the grow term alone on the lever clock moves
    the fade, and the engines agree on it."""
    P = _P()
    grid = _setup()[2]
    c_A = phase2.specs(_cfg())[0]["M"]
    outs = {}
    for k, mm in (("none", {"cut_clock_terms": []}), ("grow", {"cut_clock_terms": ["grow"]})):
        c = _cfg(cut_clock="lever", **GATE, **mm)
        b = bchina.simulate(P, c, grid, full=True)
        outs[k] = bchina.simulate(P, c, grid, c_A, base=b, full=True)
    assert _diff(outs["none"], outs["grow"]) != []
    _parity(_cfg(cut_clock="lever", cut_clock_terms=["grow"], **GATE), c_A)


@pytest.mark.parametrize("m", [{"fade_form": "reach"}, {"fade_form": "reach", "cut_clock": "lever"}, {}])
def test_engine_parity_realloc_mix(m):
    """(5) under a realloc mix cell (the AI fabs' own other products make way)."""
    c = _cfg(**m)
    spec = dict(phase2.specs(c)[0]["M"], realloc="mix")
    assert china.realloc_policy({}, spec)["name"] == "mix"
    _parity(c, spec)


@pytest.mark.parametrize(
    "m",
    [
        {"fade_form": "reach"},
        {"fade_form": "reach", "cut_clock": "lever", "parts_supply": "dry"},
        {"fade_form": "reach", "cal_reach_F": "half", "cal_reach_O": "half"},
    ],
)
def test_engine_parity_kernel_off(m):
    """(5) with bchina's compiled kernel off (its numpy step loop): china.simulate against it, and the kernel equal to it."""
    from model import bchina_jit

    c = _cfg(**m)
    spec = phase2.specs(c)[0]["M"]
    was = bchina_jit.ON
    try:
        bchina_jit.ON = False
        bchina._PCACHE.clear()
        _parity(c, spec)
    finally:
        bchina_jit.ON = was
        bchina._PCACHE.clear()
    _kernel_parity(c, spec)


def test_tier_map_quotes_verbatim_and_config_matches():
    """D-RS-FADE-06k item 1: every mapped quote is verbatim in its committed capture (sha256 checked), each row has one tier, a
    tier-F row has a basis quote, and configs/toy.yaml china.reach's tiers are exactly the map's."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("tfv", "research/FADEEV2/tier_f_verified.py")
    tfv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tfv)
    rows = tfv.load_map()
    assert [(r["row"], r["evidence_id"], tfv.check_row(r)) for r in rows if tfv.check_row(r)] == []
    t = tfv.tiers(rows)
    assert all(len(v) == 1 for v in t.values())
    F = {k for k, v in t.items() if v == {"F"}}
    assert all(any(r["role"] == "basis" and r["quote"] for r in rows if r["row"] == k) for k in F)
    # 06l item 5: a basis row's evidence states its tier role, and is not marked context only
    for r in rows:
        if r["role"] == "basis":
            n = tfv.evidence_row(r["evidence_id"])["notes"]
            assert "Tier role" in n and "Context only" not in n, r["evidence_id"]
    reach = _setup()[0]["china"]["reach"]
    assert set(reach["tier_F"]) == F and set(reach["tier_O"]) == {k for k, v in t.items() if v == {"O"}}
    subs = [r[0] for r in _setup()[0]["china"]["subsystems"]["scanner_q1"]]
    assert set(t) == set(subs) - set(reach["held"]) - {"setup", "setup_up", "diagnostics"}


def test_takeover_hand_case():
    """D-RS-FADE-06l item 8, an independent reference: bchina._takeover on a hand-made case (two draws, dt 1 quarter). Draw 0's
    litho service cut starts at step 3 (scenario start 1), draw 1's at step 5 (start 2): fired at b = 3, 5; off = b - first = 2, 3
    quarters on the scenario clock; re_spares = max x clip((tau - lag) / ramp, 0, 1) with tau = steps since b."""
    from types import SimpleNamespace

    N, T = 2, 8
    p = {
        "takeover.re_spares_max": 0.5,
        "takeover.re_spares_lag_q": 1.0,
        "takeover.re_spares_ramp_q": 2.0,
        "takeover.re_optics_max": 0.2,
        "takeover.re_optics_lag_q": 0.0,
        "takeover.re_optics_ramp_q": 4.0,
    }
    cut = np.zeros((N, T))
    cut[0, 3:], cut[1, 5:] = 1.0, 0.5
    tk = bchina._takeover(p, _cfg(fleet_takeover=True), SimpleNamespace(first=np.array([[1.0], [2.0]])), {}, [(cut, "NL")], SimpleNamespace(dt_q=1.0), N, T)
    assert tk["fired"].tolist() == [True, True] and tk["b"].tolist() == [3, 5] and tk["off"][:, 0].tolist() == [2.0, 3.0]
    assert tk["on"].astype(int).tolist() == [[0, 0, 0, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 1, 1, 1]]
    assert np.allclose(tk["re_spares"], [[0, 0, 0, 0, 0, 0.25, 0.5, 0.5], [0, 0, 0, 0, 0, 0, 0, 0.25]])
    assert np.allclose(tk["re_optics"], [[0, 0, 0, 0, 0.05, 0.1, 0.15, 0.2], [0, 0, 0, 0, 0, 0, 0.05, 0.1]])


@pytest.mark.parametrize("lag", [2, 3])
def test_takeover_cover_onset_by_hand(lag):
    """The takeover's local cover starts takeover.local_lag_q after the takeover (k0 >= off + lag, i.e. step b + lag) on either clock.
    Measured independently: the AI litho multiplier with local_cover 0.8 vs 0 first differs at (fade start) + lag - 1 (the fade
    departs from 1 one step after the cut's step b). Under the lever clock every draw moves and the onset is exact; under the
    scenario clock the cover can already be saturated (clipped at 1), so the onset is never earlier.
    D-RS-FADE-07a: written for continuous (the default then), run on it explicitly; and on reach (the default since) with
    repair_down 0 and (D-RS-FADE-07c item 4: repair_down now starts after step b, with the drift) at its row as drawn."""
    grid = _setup()[2]
    c_A = phase2.specs(_cfg())[0]["M"]
    for form, pin in (("continuous", {}), ("reach", {"svc.scanner_q1.repair_down": 0}), ("reach", {})):
        for clock, exact in (({"cut_clock": "lever"}, True), ({}, False)):
            f = []
            for lc in (0.0, 0.8):
                P = _P(**{"takeover.local_cover": lc, "takeover.local_lag_q": lag, **pin})
                c = _cfg(fleet_takeover=True, fade_form=form, **clock)
                b = bchina.simulate(P, c, grid, full=True)
                f.append(np.asarray(bchina.simulate(P, c, grid, c_A, base=b, full=True)["fade"]["ai"]))
            for i in range(f[0].shape[0]):
                start = int(np.argmax(f[0][i] < 1 - 1e-12))
                moved = np.any(f[1][i] != f[0][i])
                assert moved or not exact, (form, clock, i)
                if moved:
                    on = int(np.argmax(f[1][i] != f[0][i]))
                    assert (on == start + lag - 1) if exact else (on >= start + lag - 1), (form, clock, i, start, on)


def test_fade_default_switch_d_rs_fade_07():
    """D-RS-FADE-07: the default config is the variant fade_reach (the strict-tier headline) and the variant fade_form_continuous is
    the config with fade_form continuous, bit for bit at the model's outputs (the old default; replicate's snapshots before
    D-RS-FADE-07 are its numbers); the default differs from it."""
    from model.scenarios import variant_cfg

    cfg = _setup()[0]
    assert variant_cfg(cfg, "fade_reach")["model"] == cfg["model"]
    old = variant_cfg(cfg, "fade_form_continuous")
    assert old["model"] == dict(cfg["model"], fade_form="continuous")
    P = _P()
    c_old = dict(old, phase2=old["phase6"])
    b0, s0 = _run(c_old, P)
    b1, s1 = _run(_cfg(fade_form="continuous"), P)
    assert _diff(b0, b1) == [] and _diff(s0, s1) == []
    _, s2 = _run(_cfg(), P)
    assert _diff(s0, s2) != []


def test_tier_s_mechanism_d_rs_fade_07c():
    """D-RS-FADE-07c item 1: tier S is empty on current evidence; the mechanism is kept and tested. (a) Empty S: the
    config says so, and cal_reach_S none is bit for bit the default (spec, tag and output). (b) A row moved from F to S: cal_reach_S
    all is bit for bit the default, cal_reach_S none is bit for bit that row in O, in both engines. (c) Levels all | none only; a row
    in S and in F / O is refused."""
    assert _setup()[0]["china"]["reach"]["tier_S"] == [] and _setup()[0]["model"]["cal_reach_S"] == "all"
    P = _P()
    rs0 = china.reach_spec(P, _cfg(), "scanner_q1")
    assert rs0["tag"] == china.reach_spec(P, _cfg(cal_reach_S="none"), "scanner_q1")["tag"]
    b0, s0 = _run(_cfg(), P)
    b1, s1 = _run(_cfg(cal_reach_S="none"), P)
    assert _diff(b0, b1) == [] and _diff(s0, s1) == []
    reach = _setup()[0]["china"]["reach"]
    F_less = [r for r in reach["tier_F"] if r != "dose"]
    s_all = _cfg({"tier_F": F_less, "tier_S": ["dose"]}, cal_reach_S="all")
    s_none = _cfg({"tier_F": F_less, "tier_S": ["dose"]}, cal_reach_S="none")
    in_O = _cfg({"tier_F": F_less, "tier_O": reach["tier_O"] + ["dose"]})
    ba, sa = _run(s_all, P)
    assert _diff(b0, ba) == [] and _diff(s0, sa) == []
    bn, sn = _run(s_none, P)
    bo, so = _run(in_O, P)
    assert _diff(bo, bn) == [] and _diff(so, sn) == []
    assert _diff(s0, sn) != []  # the S level is live
    grid = _setup()[2]
    for c in (s_all, s_none):  # per-draw engine = batch
        spec = phase2.specs(c)[0]["M"]
        for i in range(2):
            base = china.simulate(batch.draw(P, i), c, grid)
            assert _diff(_take(bchina.simulate(P, c, grid, full=True), i), base)[:3] == [], i
            assert _diff(_take(_run(c, P)[1], i), china.simulate(batch.draw(P, i), c, grid, spec, base=base))[:3] == [], i
    with pytest.raises(ValueError, match="cal_reach_S"):
        china.reach_spec(P, _cfg({"tier_S": ["dose"], "tier_F": F_less}, cal_reach_S="half"), "scanner_q1")
    with pytest.raises(ValueError, match="tier_S"):
        china.reach_spec(P, _cfg({"tier_S": ["dose"]}), "scanner_q1")


def test_tier_s_none_and_brick_refused_together_d_rs_fade_07c():
    """D-RS-FADE-07c item 1 (the overlap guard): with rows in tier S, cal_reach_S none in a brick scenario is refused by
    both engines (the remote / software channel counted twice); cal_reach_S all with brick, and none without brick, run. Moot while S
    is empty: then none with brick runs."""
    grid = _setup()[2]
    P = _P()
    F_less = [r for r in _setup()[0]["china"]["reach"]["tier_F"] if r != "dose"]
    s_none = _cfg({"tier_F": F_less, "tier_S": ["dose"]}, cal_reach_S="none")
    s_all = _cfg({"tier_F": F_less, "tier_S": ["dose"]}, cal_reach_S="all")
    mb = dict(phase2.specs(s_none)[0]["M"], brick=True)
    bb = bchina.simulate(P, s_none, grid, full=True)
    with pytest.raises(ValueError, match="cal_reach_S none in a brick"):
        bchina.simulate(P, s_none, grid, mb, base=bb, full=True)
    with pytest.raises(ValueError, match="cal_reach_S none in a brick"):
        china.simulate(batch.draw(P, 0), s_none, grid, mb, base=china.simulate(batch.draw(P, 0), s_none, grid))
    bchina.simulate(P, s_none, grid, phase2.specs(s_none)[0]["M"], base=bb, full=True)
    bchina.simulate(P, s_all, grid, mb, base=bchina.simulate(P, s_all, grid, full=True), full=True)
    e = _cfg(cal_reach_S="none")  # S empty: the guard is moot
    bchina.simulate(P, e, grid, mb, base=bchina.simulate(P, e, grid, full=True), full=True)


def test_every_engine_caller_of_china_groups_passes_legal():
    """D-RS-FADE-SW-01b: model.china._groups applies svc.<table>.repair_down (the litho parts clock) only when given `legal`; the
    batch engine has no such gate. Every non-test call of china._groups (model/, pipeline/, grid/) must pass it (the 9th positional
    argument or legal=), so the production engines agree (draw by draw: test_engine_parity)."""
    import ast
    import pathlib

    calls = []
    for d in ("model", "pipeline", "grid"):
        for f in pathlib.Path(d).rglob("*.py"):
            tree = ast.parse(f.read_text())
            local = f.as_posix() == "model/china.py"
            for n in ast.walk(tree):
                if not isinstance(n, ast.Call):
                    continue
                fn = n.func
                name = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else None
                if name != "_groups":
                    continue
                owner = fn.value.id if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) else None
                if not ((local and isinstance(fn, ast.Name)) or owner == "china"):
                    continue  # bchina._groups and others: not china's
                calls.append((f.as_posix(), n.lineno, len(n.args) >= 9 or any(k.arg == "legal" for k in n.keywords)))
    assert calls and all(ok for *_, ok in calls), calls
