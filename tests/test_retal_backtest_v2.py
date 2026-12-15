"""S5 v2 (D319 rerouting, D320 stock unit, D321 RB2's fallback stock), pre-registered before any rescoring: the v2 rows' values and
their leave-one-out construction, the method_assign mechanics on a toy episode, the v2 spec's structure and gate (D322), and the dry
run against phase 2's path, all on synthetic rows. No replay of an episode on the real rows."""

import json

import numpy as np
import pandas as pd
import pytest
import yaml

from pipeline.retal import backtest as bt
from pipeline.retal import build_backtest_spec as B
from pipeline.retal import build_backtest_spec_v2 as V
from pipeline.retal import params
from pipeline.retal.dollar import Exposure
from pipeline.retal.draws import draw
from tests.test_retal_backtest import TOY_EP
from tests.test_retal_invariants import HAND, _spec, _table


@pytest.fixture(scope="module")
def harvest():
    der = B._rd(B.DER).set_index("param_id")
    prow = B._rd(bt.ROOT / "evidence" / "tables" / "parameter_rows.csv").set_index("param_id")
    return V.harvest_rows(der, prow)


@pytest.fixture(scope="module")
def values(harvest):
    from pipeline.retal.devparams import context

    return dict(B.check_harvest(harvest, context()))


def test_v2_rows(values, harvest):
    assert values["rc.v2.reroute.level"] == ("0.101", "0.299", "0.543")
    assert values["rc.v2.reroute.level.loo_rb1"] == ("0.101", "0.188", "0.41")
    assert values["rc.v2.reroute.level.loo_rb2"] == ("0.101", "0.41", "0.543")
    assert values["rc.v2.reroute.level.loo_rb4"] == ("0.101", "0.188", "0.543")
    assert values["rc.v2.reroute.level.loo_rb5"] == ("0.188", "0.41", "0.543")
    assert values["rc.v2.stock.magnet.us"] == ("1.76", "3.08", "17")
    assert values["rc.v2.stock.default"] == ("0.33", "13", "56")
    assert values["rc.v2.stock.default.loo_rb1"] == ("0.33", "10.83", "26")
    assert values["rc.v2.stock.default.loo_rb2"] == ("0.33", "13", "56")
    assert values["rc.v2.stock.default.loo_rb3"] == ("2.82", "13", "56")
    assert values["rc.v2.stock.default.loo_rb4"] == ("0.33", "13", "56")
    assert values["rc.v2.stock.default.loo_rb5"] == ("0.33", "16.25", "56")
    assert len(values) == 12 and not any("clock" in k or "rb2_fallback" in k or k.endswith((".nl", ".kr")) for k in values)
    assert B.harvest_text(harvest) == V.HARVEST_FILE.read_text()


def test_rule_ii_is_one_rule_for_every_episode():
    """Rule (ii) by hand: the median of the pool's centrals, the lowest converted stop, the highest stated high; each episode's twin
    is the same rule without that episode's own pool entries and stop (no episode by name)."""
    for e in (None, *bt.EPISODES):
        pool = [p for p in V.POOL if p[1] != e]
        c = sorted(p[3] for p in pool)
        med = c[len(c) // 2] if len(c) % 2 else (c[len(c) // 2 - 1] + c[len(c) // 2]) / 2
        stops = {"RB1": [2.817], "RB3": [0.33]}
        low = min(x for k, v in stops.items() if k != e for x in v)
        lo, cen, hi = V.default_values(e)[2]
        assert cen == pytest.approx(med) and hi == max(p[4] for p in pool) and lo == pytest.approx(low, abs=0.005), e
    assert {p[1] for p in V.POOL} == set(bt.EPISODES)


def test_d320_converts_only_with_a_local_rate(values):
    """Only US magnets convert (Ford's local rate); the converted ends stay below the stop-weeks; NL and KR are not mapped."""
    assert float(values["rc.v2.stock.magnet.us"][0]) <= 4 and float(values["rc.v2.stock.magnet.us"][1]) <= 7
    der = B._rd(B.DER).set_index("param_id")
    m = V.maps(der, params.load(params.PARAMS_DIR)) if params.default_dir() == params.PARAMS_DIR else {}
    if m:
        assert m["rc.stock.magnet.us"] == "rc.v2.stock.magnet.us"
        assert "rc.stock.magnet.nl" not in m and "rc.stock.magnet.kr" not in m and "rc.stock.hre.jp" not in m
        assert not any(k.startswith("rc.clock.") for k in m)  # D319 (b) dropped: the ramp stays


def test_v2_twins_leave_their_episode_out(harvest):
    """Each leave-one-out row cites none of its own episode's evidence (strict RT9 set and its pool entries)."""
    recs, claims = bt.records(), bt.claims_table()
    own = {e: bt.episode_evidence(e, recs, claims) | {p[0] for p in V.POOL if p[1] == e} for e in bt.EPISODES}
    ids = {r["param_id"]: set(bt.cited(r["evidence_ids"])) for r in harvest}
    for e in V.EPISODES_WITH_REROUTE_RECORD:
        assert not ids[f"rc.v2.reroute.level.loo_{e.lower()}"] & own[e], e
    for e in bt.EPISODES:
        assert not ids[f"rc.v2.stock.default.loo_{e.lower()}"] & own[e], e


def test_v2_draws_keep_each_rows_own_stream():
    """Independent draws per row (D323): two rows mapped to one v2 row keep their own streams (not one shared draw), on
    common random numbers with v1 (the same draws as v1 where the values are unchanged)."""
    rows = dict(
        HAND,
        **{
            "rc.v2.k": (0.2, 0.5, 0.9),
            "rc.v2.k.loo_rb9": (0.1, 0.2, 0.3),
            "rc.k.gallium": (0.1, 0.5, 0.9),
            "rc.k.other": (0.1, 0.5, 0.9),
            "rc.stock.gallium.us": (2.0, 4.0, 9.0),
        },
    )
    t = _table(rows)
    ep = dict(
        TOY_EP,
        method_assign={"rc.k.gallium": "rc.v2.k", "rc.k.other": "rc.v2.k"},
        loo=dict(read=[dict(row="rc.k.gallium", twin="rc.v2.k.loo_rb9", status="v2")]),
    )
    P, ex = bt.v2_draws(t, ep, "in_sample", n=400, seed=1)
    P0 = draw(t, n=400, seed=1)
    assert not np.array_equal(P["rc.k.gallium"], P["rc.k.other"])  # independent, not one shared draw
    assert np.array_equal(P["rc.stock.gallium.us"], P0["rc.stock.gallium.us"])  # unmapped rows: v1's draws exactly
    assert P["rc.k.gallium"].min() >= 0.2 - 1e-12 and P["rc.k.gallium"].max() <= 0.9 + 1e-12
    r0, r1 = np.argsort(P0["rc.k.gallium"], kind="stable"), np.argsort(P["rc.k.gallium"], kind="stable")
    assert np.array_equal(r0, r1)  # its own stream: v1's ranks, v2's range
    PL, _ = bt.v2_draws(t, ep, "loo", n=400, seed=1)
    assert PL["rc.k.gallium"].max() <= 0.3 + 1e-12 and np.array_equal(np.argsort(PL["rc.k.gallium"], kind="stable"), r0)
    assert "method_assign" not in ex and not [x for x in ex["loo"]["read"] if x["status"] == "v2"]
    with pytest.raises(ValueError):
        bt.replay_draws(P0, ep, "in_sample")  # a v2 episode must go through v2_draws


def test_v2_toy_replay_hand_values():
    """HAND: k 0.5 -> 0.3125bn. The v2 row k = 1 doubles it in sample; the twin k = 0.25 halves it on the leave-one-out sample."""
    sp = params.spec()
    S = _spec(sp, ["gallium"])
    t = _table(dict(HAND, **{"rc.v2.k": 1.0, "rc.v2.k.loo_rb9": 0.25}))
    ep = dict(TOY_EP, method_assign={"rc.k.gallium": "rc.v2.k"}, loo=dict(read=[dict(row="rc.k.gallium", twin="rc.v2.k.loo_rb9", status="v2")]))
    Pi, ei = bt.v2_draws(t, ep, "in_sample", synthetic=True)
    Pl, el = bt.v2_draws(t, ep, "loo", synthetic=True)
    assert bt.replay("RB9", ei, Pi, S, "registered", "in_sample")["bar"][0] == pytest.approx(0.625, rel=1e-6)
    assert bt.replay("RB9", el, Pl, S, "registered", "loo")["bar"][0] == pytest.approx(0.15625, rel=1e-6)


@pytest.fixture(scope="module")
def spec2():
    if not V.VER.spec_file.exists():
        pytest.skip("no v2 spec")
    return yaml.safe_load(V.VER.spec_file.read_text())


def test_v2_spec_structure(spec2):
    v1 = bt.load_spec(bt.V1.spec_file)
    assert spec2["pass_bar"] == v1["pass_bar"] and spec2["methods"] == v1["methods"] and spec2["kint_rule"] == v1["kint_rule"]
    assert spec2["v1"]["sha256"] == bt.sha256(bt.V1.spec_file)
    eps = spec2["episodes"]
    for e, ep in eps.items():
        loo = {x["row"]: x for x in ep["loo"]["read"]}
        for row, src in ep["method_assign"].items():
            t = V.loo_target(e, row, src)
            if t:
                assert loo[row]["twin"] == t and loo[row]["status"] == "v2", (e, row)
        assert ep["observable"] == v1["episodes"][e]["observable"] and ep["weeks"] == v1["episodes"][e]["weeks"]
    assert not [
        r for r, s in eps["RB3"]["method_assign"].items() if s == "rc.v2.reroute.level" and r in {x["row"] for x in eps["RB3"]["loo"]["read"]}
    ]  # RB3: the pooled four are out of sample
    assert "stock_unit_fix" not in {v["name"] for v in eps["RB3"]["variants"]}
    for e, ep in eps.items():  # rule (ii): every stock fallback reads the episode's general default
        for x in ep["loo"]["read"]:
            if x["row"].startswith("rc.stock.") and x["status"] == "v2" and x["row"] != "rc.stock.magnet.us":
                assert x["twin"] == f"rc.v2.stock.default.loo_{e.lower()}", (e, x)
    assert {x["row"]: x["twin"] for x in eps["RB2"]["loo"]["read"]}["rc.stock.hre.jp"] == "rc.v2.stock.default.loo_rb2"
    assert not any("rb2_fallback" in json.dumps(ep) for ep in eps.values())
    assert {v["name"] for v in eps["RB2"]["variants"]} == {"both_lifted", "reroute_clock_0.5q", "reroute_clock_8q"}
    assert eps["RB2"]["headline_overrides"] == {}  # F4 stands in v2


def test_v2_gate_refuses_until_d322(tmp_path, capsys):
    if bt.frozen_sha(bt.DEVIATIONS, "D322", V.VER.spec_file.name) is not None:
        pytest.skip("D322 exists")
    with pytest.raises(PermissionError):
        bt.require_frozen(V.VER.spec_file, bt.DEVIATIONS, "D322")
    assert bt.main(["--phase2", "--version", "v2", "--out", str(tmp_path / "o")]) == 3
    assert not (tmp_path / "o").exists()


def test_v2_spec_regenerates_and_binding_holds_except_registration(spec2):
    if params.default_dir() != params.PARAMS_DIR:
        pytest.skip("params_retal/ is not registered")
    if bt.results_commit(V.VER.manifest) is not None:
        c, bad = bt.check_results_binding(V.VER.spec_file, V.VER.manifest, V.VER.spec_file.name)
        assert not bad, bad
        return
    assert V.render(V.build()) == V.VER.spec_file.read_text()
    bad = bt.check_binding(spec2, None, V.VER.spec_file.name)
    assert all(b.startswith("rows not yet registered") for b in bad), bad
    assert bool(bad) == bool(spec2["binding"]["params"]["pending"])


def test_v2_dry_reads_equal_phase_2s_path(spec2):
    if params.default_dir() != params.PARAMS_DIR:
        pytest.skip("params_retal/ is not registered")
    from model.core import PARAM_COLUMNS

    t = params.headline_table(params.load(params.PARAMS_DIR))
    names = list(t.index) + [x for x in V.pending_names() if x not in t.index]
    syn = pd.DataFrame([[k, "t", "", "0.5", "", "u", "n", "", ""] for k in names], columns=PARAM_COLUMNS).set_index("param")
    sets = V.read_sets(spec2)
    sp = params.spec()
    for e in bt.EPISODES:
        for sample in bt.SAMPLES:
            P, ex = bt.v2_draws(syn, spec2["episodes"][e], sample, synthetic=True)  # phase 2's path, synthetic
            for method in ("registered", "kint"):
                _, _, read = bt.run_episode(e, ex, P, sp, method, sample, Exposure.ones())
                want = set().union(*(v for k, v in sets.items() if k[:3] == (e, method, sample)))
                assert read == want, (e, method, sample, sorted(read ^ want)[:5])
    assert json.dumps(spec2["s6_mapping"]["rows"]).count("rc.v2.reroute.level") == 233
    assert json.dumps(spec2["s6_mapping"]["rows"]).count("rc.v2.stock.default") == 235
