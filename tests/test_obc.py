"""Hill-climb OBC (block MGR's mechanism finding; review AR13 F1): model.west_outbid_cap. outside (default): outbidding is outside the
West's recovery limit (west_soften_cap), as redesign is under west_design outside, for every input; new supply and spare capacity
held at the cut's depth stay on the limit's clock. inside (variant west_outbid_capped, the rule before): the limit holds outbidding
too. Checks: the registration; the rule moves nothing where there is no limit or no outbidding (identity); the per-draw (west) and
batch (bwest) blocks agree under both; the West's delay at 16 quarters falls or stays, draw by draw; the mechanism on one input."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bseries, bwest, phase2, sides, west
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-9


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


@functools.cache
def _P(n, seed):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _texts(cfg):
    return phase2.specs(cfg)[1]


def test_flag_variant_and_sets():
    cfg, _, _ = _setup()
    assert cfg["model"]["west_outbid_cap"] == "outside" and cfg["model"]["west_soften_cap"] == "supply"
    assert cfg["variants"]["west_outbid_capped"] == {"west_outbid_cap": "inside"}
    assert variant_cfg(cfg, "west_outbid_capped")["model"]["west_outbid_cap"] == "inside"
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "west_outbid_capped" in plan["robustness_rule"]["specs"] and "west_outbid_capped" in cfg["phase6"]["specs"]
    assert "west_outbid_cap" in sides.WEST_ONLY and "west_outbid_cap" in sides.verified()[0]  # read by the West block only
    assert ("west_outbid_cap", repr("outside")) in bwest.west_flags(cfg)  # the West's runs are keyed on it
    from pipeline.reports import decision_brief as DB

    assert "the rule before block OBC" in DB.BESIDE_SPECS["west_outbid_capped"]


def test_no_limit_or_no_outbidding_moves_nothing():
    """Identity: without the limit (west_soften_cap none) the flag is not read; with every outbid row at 0 the two rules are the
    same bit for bit (the rule adds only outbidding)."""
    cfg, table, grid = _setup()
    tc = _texts(cfg)["TC"]
    P = _P(24, 5)
    zero = {k: np.zeros_like(np.asarray(v, dtype=float)) for k, v in P.items() if k.startswith("west.") and k.endswith(".outbid")}
    assert zero
    for c, Q in ((_with(cfg, west_soften_cap="none"), P), (cfg, {**P, **zero})):
        b = {r: bwest.simulate(Q, _with(c, west_outbid_cap=r), grid) for r in ("outside", "inside")}
        s = {r: bwest.simulate(Q, _with(c, west_outbid_cap=r), grid, tc, base=b[r]) for r in ("outside", "inside")}
        for k in ("C", "short", "X", "ordered"):
            x, y = s["outside"][k], s["inside"][k]
            if isinstance(x, dict):
                assert all(np.array_equal(x[j], y[j]) for j in x), k
            else:
                assert np.array_equal(x, y), k
        assert np.array_equal(b["outside"]["C"], b["inside"]["C"])


@pytest.mark.parametrize("rule", ["outside", "inside"])
def test_batch_equals_per_draw(rule):
    cfg, table, grid = _setup()
    c = _with(cfg, west_outbid_cap=rule)
    tc = _texts(c)["TC"]
    P = _P(24, 5)
    b = bwest.simulate(P, c, grid)
    s = bwest.simulate(P, c, grid, tc, base=b)
    for i in range(6):
        p = batch.draw(P, i)
        b1 = west.simulate(p, c, grid)
        s1 = west.simulate(p, c, grid, tc, base=b1)
        assert np.allclose(s["C"][i], s1["C"], rtol=1e-9, atol=1e-12), (rule, i)
        for j in s1["short"]:
            assert np.allclose(s["short"][j][i], s1["short"][j], rtol=1e-9, atol=1e-12), (rule, i, j)


def test_the_wests_delay_falls_or_stays():
    """Direction: outside the limit, outbidding can only add supply, so the West's delay at 16 quarters under the truce collapse
    falls or stays in every draw, and falls in some; China's own delay is untouched."""
    cfg, _, grid = _setup()
    P = _P(200, 1)
    pairs = [("M", "TC")]
    # D309a: the direction is a property of the West's LEVEL (more supply), judged where compute is proportional to the level
    # (west_perf fleet, the default when this bar was set). Under the default embodied2 the delay in compute is not monotone in the
    # level: a West that rebuilds later builds at the later, higher perf (D356's known property), so a few draws rise (measured on
    # these 200 draws at q16: 16 rise, by at most 0.23 months; 43 fall by more than 0.1). There the bar is on the mean and the majority.
    fleet = dict(cfg, model={**cfg["model"], "west_perf": "fleet"})
    new, _ = bseries.series(P, fleet, grid, pairs)
    old, _ = bseries.series(P, variant_cfg(fleet, "west_outbid_capped"), grid, pairs)
    w1, w0 = new["M", "TC"]["delay_west_installed"][:, 16], old["M", "TC"]["delay_west_installed"][:, 16]
    assert np.all(w1 <= w0 + 1e-6) and np.any(w1 < w0 - 0.1)
    assert np.array_equal(new["M", "TC"]["delay_china_installed"], old["M", "TC"]["delay_china_installed"], equal_nan=True)
    assert cfg["model"]["west_perf"] == "embodied2"
    new, _ = bseries.series(P, cfg, grid, pairs)
    old, _ = bseries.series(P, variant_cfg(cfg, "west_outbid_capped"), grid, pairs)
    w1, w0 = new["M", "TC"]["delay_west_installed"][:, 16], old["M", "TC"]["delay_west_installed"][:, 16]
    assert (w1 - w0).mean() < 0 and (w1 < w0 - 1e-6).sum() > (w1 > w0 + 1e-6).sum()
    assert np.array_equal(new["M", "TC"]["delay_china_installed"], old["M", "TC"]["delay_china_installed"], equal_nan=True)


def test_outbidding_reaches_supply_in_use_from_the_cut():
    """The mechanism (AR13 draw 646's type): a long recovery time and a large outbid share. Under the limit the input is short at
    the cut's depth for the wait; outside it, data centres take back the share outbid of that loss from the first quarter, and
    never more than the input had before the cut."""
    cfg, table, grid = _setup()
    j = "nd_magnet"
    p = values(
        table,
        {
            f"west.{j}.outbid": 0.6,
            f"west.{j}.soften_full_q": 48.0,
            "west.soften_delay": 0.2,
            f"west.{j}.alpha": 0.0,
            f"west.{j}.design_out": 0.0,
            f"west.{j}.reroute": 0.0,
        },
    )
    cut = {j: 1.0}
    out = {}
    for r in ("inside", "outside"):
        c = _with(cfg, west_outbid_cap=r)
        base = west.simulate(p, c, grid)
        out[r] = west.simulate(p, c, grid, cut, base=base)["short"][j]
    on = out["inside"] > 1e-6  # steps the cut bites under the rule before
    assert on.any()
    assert np.all(out["outside"] <= out["inside"] + TOL)
    assert np.all(out["outside"][on] < out["inside"][on])
    assert np.all(out["outside"] >= -TOL)


# --- FX14 (review AR14 F1-F3) ----------------------------------------------------------------------------------------------------


def _one_cut(P, cfg, grid, j, rules=("inside", "outside")):
    """A non-rerouted full cut on input j alone (AR14's episode set-up), the batch block under each rule."""
    Q = {**P, f"west.{j}.reroute": np.zeros_like(np.asarray(P[f"west.{j}.china_share"], dtype=float))}
    out = {}
    for r in rules:
        c = _with(cfg, west_outbid_cap=r)
        out[r] = bwest.simulate(Q, c, grid, {j: 1.0}, base=bwest.simulate(Q, c, grid))
    return out


def _made_up(s, grid, qs):
    """The share of the inside rule's first-step shortfall made up k quarters in (debate 22's measure), per cut draw, by rule."""
    ins = s["inside"]
    ok = ins.max(axis=1) > 1e-9
    k0 = np.argmax(ins > 1e-9, axis=1)
    rows = np.where(ok)[0]
    d0 = ins[rows, k0[rows]]
    return {q: 1 - ins[rows, np.minimum(k0[rows] + int(round(q / grid.dt_q)), ins.shape[1] - 1)] / d0 for q in qs}, rows, k0


def test_fx14_scope_and_fallback():
    """F2: the hardware layer's minerals and materials (their buyer is a chip, laser or power-stage maker; debate 27's typing) are
    listed in west.sites(_p3).outbid_upstream; magnets and the other finished components are not. F3: with no key the rule is
    outside in both paths (the config's default)."""
    cfg, _, grid = _setup()
    for k in ("sites", "sites_p3"):
        up = set(cfg["west"][k]["outbid_upstream"])
        hw = {j for v in cfg["west"][k]["hardware"].values() for j in v}
        assert {"gallium", "germanium", "tungsten", "inp", "faraday"} <= up <= hw
        assert not up & set(cfg["west"][k]["site"]) and "optics_module" not in up
    assert "hf" in cfg["west"]["sites_p3"]["outbid_upstream"]
    # a config without the key reads the rule before (inside), as every flag does, so an old run's or a backtest's config reruns as
    # it ran (test_phase8_sta; AR14 F3's "outside" fallback reverted on build O's check)
    bare = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "west_outbid_cap"})
    cfg = variant_cfg(cfg, "west_outbid_capped")
    P = _P(24, 5)
    tc = _texts(cfg)["TC"]
    for c in (bare, cfg):
        b = bwest.simulate(P, c, grid)
        s = bwest.simulate(P, c, grid, tc, base=b)
        if c is bare:
            s0 = s
        p = batch.draw(P, 0)
        assert np.allclose(west.simulate(p, c, grid, tc, base=west.simulate(p, c, grid))["C"], s["C"][0], rtol=1e-9, atol=1e-12)
    assert np.array_equal(s0["C"], s["C"])


def test_fx14_upstream_inputs_keep_the_limit_and_the_record():
    """F2 and debate 22's record: a non-rerouted cut on a hardware-layer mineral is made up exactly as under the rule before (the
    limit holds outbidding there), and at two quarters the median share made up is inside the record's 0-0.2 (gallium, the record's
    own mineral; AR14: 0.08 on these 200 draws).
    A magnet cut (outside the limit) is pinned beside it: the first quarter's share is the outbid share (no spare in use), so the next
    change to the limit or to outbidding is seen against the record."""
    cfg, _, grid = _setup()
    P = _P(200, 1)
    for j in ("gallium", "germanium", "tungsten", "inp", "faraday"):
        s = _one_cut(P, cfg, grid, j)
        assert np.array_equal(s["inside"]["short"][j], s["outside"]["short"][j]), j
        assert np.array_equal(s["inside"]["C"], s["outside"]["C"]), j
    s = _one_cut(P, cfg, grid, "gallium")
    m, rows, _ = _made_up({r: s[r]["short"]["gallium"] for r in s}, grid, (2,))
    assert len(rows) >= 40 and np.median(m[2]) <= 0.2, np.median(m[2])
    s = _one_cut(P, cfg, grid, "nd_magnet")
    sh = {r: s[r]["short"]["nd_magnet"] for r in s}
    m, rows, k0 = _made_up(sh, grid, (0, 2))
    out0 = 1 - sh["outside"][rows, k0[rows]] / sh["inside"][rows, k0[rows]]
    ob = np.ravel(np.asarray(P["west.nd_magnet.outbid"]) * np.ones(len(sh["inside"])))[rows]
    assert np.allclose(out0, ob, atol=1e-9)  # the first quarter: exactly the outbid share
    assert 0.25 <= np.median(out0) <= 0.45  # outbid 0|0.3|1 (AR14: 0.35 at the median)
    assert np.median(m[2]) <= 0.2  # the rule before stays inside the record


def _upstream_empty(cfg):
    """The config with no input kept inside the limit by west.sites_p3.outbid_upstream, so the term acts on the minerals too."""
    return dict(cfg, west={**cfg["west"], "sites_p3": {**cfg["west"]["sites_p3"], "outbid_upstream": []}})


@pytest.mark.parametrize("j", ["gallium", "inp", "germanium", "tungsten"])
def test_fx14_the_gain_is_ob_times_the_gap(j, monkeypatch):
    """F1 (AR14's reading, as decided): outside the limit data centres take back the share ob of what the limit leaves
    them short (the gap), bounded by other buyers' receipts (the term): west.outbid_gain, the one expression both paths call, is
    min(term, ob x gap). Tested where AR14 found the term gave back more (minerals with spare in use at baseline), with the mineral
    taken out of west.sites_p3.outbid_upstream so it acts: every call, batch and per draw, returns min(term, ob x max(0, gap)),
    and where the term is larger the gain is exactly ob x the gap (the case is live)."""
    cfg, _, grid = _setup()
    cfg = _upstream_empty(cfg)
    seen, raw = [], west.outbid_gain

    def spy(term, ob, normal, in_use, spare_held):
        g = raw(term, ob, normal, in_use, spare_held)
        shape = np.shape(g)
        seen.append(
            (
                np.ravel(np.broadcast_to(term, shape)),
                np.ravel(np.broadcast_to(ob, shape)),
                np.ravel(np.broadcast_to(np.asarray(normal - in_use - spare_held, dtype=float), shape)),
                np.ravel(g),
            )
        )
        return g

    monkeypatch.setattr(west, "outbid_gain", spy)
    P = _P(100, 1)
    s = _one_cut(P, cfg, grid, j)
    p = batch.draw(P, int(np.argmax(s["inside"]["short"][j].max(axis=1))))
    p = {**p, f"west.{j}.reroute": 0.0}
    west.simulate(p, _with(cfg, west_outbid_cap="outside"), grid, {j: 1.0}, base=west.simulate(p, cfg, grid))
    assert seen
    term, ob, gap, g = (np.concatenate(x) for x in zip(*seen))
    # The batch path evaluates every input and draw and masks by the limit afterwards: entries before the cut (china0 nan) and past
    # the full time (room > 1, so a negative `lost`) are not used. Inside the limit `lost` >= 0, so the term is >= 0.
    live = np.isfinite(term) & (term >= 0)
    assert live.any() and np.all(np.isfinite(g[live]))
    term, ob, gap, g = term[live], ob[live], gap[live], g[live]
    bound = ob * np.maximum(0.0, gap)
    assert np.all(g >= 0) and np.all(g <= bound + 1e-12) and np.all(g <= term + 1e-12)
    assert np.array_equal(g, np.minimum(term, bound))
    big = term > bound + 1e-9
    assert np.any(big & (ob > 0) & (gap > 1e-9)), j  # AR14's case: the term passes ob x the gap
    assert np.array_equal(g[big], bound[big])  # and the gain is ob x the gap there
    assert np.any(s["outside"]["short"][j] < s["inside"]["short"][j] - 1e-6)  # and outbidding still acts


@pytest.mark.parametrize("j, scope", [("gallium", "empty"), ("inp", "empty"), ("dy_magnet", "default"), ("nd_magnet", "default")])
def test_fx14_first_step_gain_is_ob_times_the_shortfall(j, scope):
    """AR14's ratio: at a non-rerouted full cut's first step, what outbidding outside the limit makes up over ob x the inside rule's
    shortfall is 1 (never above; AR14 found up to 10 under the merged D276), for gallium and InP taken out of the upstream list and
    for the magnets under the default (dy_magnet carried the excess among the components)."""
    cfg, _, grid = _setup()
    if scope == "empty":
        cfg = _upstream_empty(cfg)
    P = _P(200, 1)
    s = _one_cut(P, cfg, grid, j)
    sh = {r: s[r]["short"][j] for r in s}
    N = len(sh["inside"])
    ob = np.ravel(np.asarray(P[f"west.{j}.outbid"], dtype=float) * np.ones(N))
    ok = (sh["inside"].max(axis=1) > 1e-9) & (ob > 0.01)
    k0 = np.argmax(sh["inside"] > 1e-9, axis=1)
    d0, d1 = sh["inside"][np.arange(N), k0], sh["outside"][np.arange(N), k0]
    ratio = (d0 - d1)[ok] / (ob * d0)[ok]
    assert ok.sum() >= 10 and np.all(ratio <= 1 + 1e-9), (j, ratio.max())
    assert np.median(ratio) == pytest.approx(1.0, abs=1e-9), (j, np.median(ratio))
    assert not np.any((d1[ok] < 1e-12) & (ob[ok] < 0.99))  # never zeroed with ob < 1
