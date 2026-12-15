"""S5 backtests, phase 1 (pipeline.retal.backtest): the pass bar's arithmetic, the ceiling rule, the 4-of-5 rule, kint's decision rule,
the leave-one-out mechanics, the replay on a toy episode, the freeze gate of --phase2, and the frozen replay spec against the frozen
records it cites. Every replay here runs on synthetic rows; no episode is replayed on the real rows."""

import json
import shutil

import numpy as np
import pandas as pd
import pytest
import yaml

from pipeline.derivations.methods import Context
from pipeline.retal import backtest as bt
from pipeline.retal import dollar, params
from pipeline.retal.dollar import Exposure, Opts
from pipeline.retal.draws import central
from tests.test_retal_invariants import HAND, _spec, _table

# ------------------------------------------------------------------------------------------------------------ the pass bar


def test_two_sided_pass_and_its_reports():
    x = np.linspace(0.1, 1.0, 1001)  # median 0.55, q05 0.145, q95 0.955
    a = bt.assess(x, central=0.42, low=0.03, high=0.48)
    assert a["inside"] and a["within"] and a["passed"]
    assert a["direction"] == "over" and a["ratio"] == pytest.approx(0.55 / 0.42)
    assert a["percentile"] == pytest.approx(100 * np.mean(x < 0.42), abs=0.1)
    assert a["q05"] == pytest.approx(0.145) and a["q95"] == pytest.approx(0.955)


def test_two_sided_factor_of_three_is_inclusive_and_both_ways():
    x = np.full(100, 3.0)
    x[0], x[-1] = 0.0, 10.0  # band contains 1
    assert bt.assess(x, central=1.0)["within"]  # 3x exactly passes
    over = bt.assess(np.full(100, 3.01) + np.r_[-3.01, np.zeros(98), 7], central=1.0)
    assert not over["within"] and not over["passed"] and over["direction"] == "over"
    under = bt.assess(np.r_[0.0, np.full(98, 0.3), 2.0], central=1.0)
    assert not under["within"] and under["direction"] == "under" and under["ratio"] == pytest.approx(0.3)


def test_two_sided_central_outside_the_band_fails():
    x = np.linspace(1.0, 2.0, 101)  # median 1.5 within 3x of 0.6, but 0.6 below q05
    a = bt.assess(x, central=0.6)
    assert a["within"] and not a["inside"] and not a["passed"] and a["direction"] == "over"
    assert a["percentile"] == 0.0


def test_two_sided_needs_a_positive_central():
    with pytest.raises(ValueError):
        bt.assess(np.ones(10), central=0.0)


def test_ceiling_rule_at_25_percent():
    x = np.r_[np.full(25, 0.5), np.full(75, 9.0)]  # exactly 25% at or below the ceiling 1.0
    a = bt.assess(x, central=0.0, low=0.0, high=1.0, ceiling=1.0, branch="ceiling")
    assert a["share_at_or_below"] == pytest.approx(0.25) and a["passed"]
    assert a["ratio"] is None and a["ratio_to_ceiling"] == pytest.approx(9.0)
    b = bt.assess(np.r_[np.full(24, 0.5), np.full(76, 9.0)], central=0.0, ceiling=1.0, branch="ceiling")
    assert not b["passed"] and b["direction"] == "over"
    at = bt.assess(np.r_[np.full(25, 1.0), np.full(75, 9.0)], central=0.0, ceiling=1.0, branch="ceiling")
    assert at["passed"]  # "at or below": the ceiling itself counts


def test_ceiling_rule_with_a_positive_central_below_the_ceiling():
    x = np.r_[np.zeros(60), np.full(40, 5.0)]  # RB1's shape: record 0.09, ceiling 1.96
    a = bt.assess(x, central=0.09, low=0.0, high=1.96, ceiling=1.96, branch="ceiling")
    assert a["passed"] and a["direction"] == "under" and a["ratio"] == 0.0
    assert a["percentile"] == pytest.approx(60.0)


def test_ceiling_branch_needs_a_ceiling_and_draws_must_be_finite():
    with pytest.raises(ValueError):
        bt.assess(np.ones(10), central=0.0, branch="ceiling")
    with pytest.raises(ValueError):
        bt.assess(np.array([1.0, np.nan]), central=1.0)


def _r(passed, direction="over"):
    return dict(passed=passed, direction=direction)


def test_four_of_five():
    assert bt.build_passes([_r(True)] * 4 + [_r(False)])["build_passes"]
    assert not bt.build_passes([_r(True)] * 3 + [_r(False)] * 2)["build_passes"]
    assert bt.build_passes([_r(True)] * 5)["passed"] == 5


def test_labels():
    assert bt.label("two_sided") == "informative" and bt.label("ceiling") == "ceiling check only"


# ------------------------------------------------------------------------------------------------------------ kint's rule

PASS4 = [_r(True)] * 4 + [_r(False)]
FAIL_OVER = [_r(True)] * 2 + [_r(False, "over")] * 2 + [_r(False, "under")]
FAIL_UNDER = [_r(True)] * 2 + [_r(False, "over")] + [_r(False, "under")] * 2
FAIL_TIE = [_r(True)] * 3 + [_r(False, "over"), _r(False, "under")]


def test_kint_rule_registered_passes_stays():
    r = bt.kint_rule(PASS4, PASS4)
    assert r["headline"] == "registered" and not r["switch"]


def test_kint_rule_switches_only_on_over_prediction_and_kint_passing():
    r = bt.kint_rule(FAIL_OVER, PASS4)
    assert r["headline"] == "kint" and r["switch"] and (r["failing_over"], r["failing_under"]) == (2, 1)
    assert bt.kint_rule(FAIL_UNDER, PASS4)["headline"] == "registered"
    assert bt.kint_rule(FAIL_TIE, PASS4)["headline"] == "registered"  # "more ... over than under": a tie does not fire


def test_kint_rule_both_fail():
    r = bt.kint_rule(FAIL_OVER, FAIL_OVER)
    assert r["headline"] == "registered" and not r["switch"] and "both" in r["reason"]


# ------------------------------------------------------------------------------------------------------------ leave one out


def _ctx():
    ev = {
        "E1": dict(fields=dict(low="0.1", value="0.2", high="0.3"), grade="B"),  # the episode's
        "E2": dict(fields=dict(low="1", value="2", high="3"), grade="B"),  # another episode's / general
        "E3": dict(fields=dict(low="0", value="0.5", high="1"), grade="C"),
    }
    return Context(evidence=ev)


def _der(rows):
    return pd.DataFrame(
        [dict(param_id=p, method="m", function=f"pipeline.derivations.methods:{f}", evidence_ids=ids, args=json.dumps(a), reason="") for p, f, ids, a in rows]
    ).set_index("param_id")


TOY = _der(
    [
        ("rc.k.toy", "adopt_claim", "E1", {}),  # rests on the episode alone
        ("rc.share.toy.us", "adopt_claim", "E2;E1", {}),  # computed from E2; E1 cited as context
        ("rc.stock.toy.us", "judgement", "E1;E2", {"value_low": "1", "value_central": "2", "value_high": "9"}),  # mixed
        ("rc.reroute.toy.us", "adopt_claim", "E1", {}),  # registered twin below
        ("rc.reroute.toy.us.loo_rb9", "judgement", "", {"value_low": "0", "value_central": "0.15", "value_high": "0.5"}),
        ("rc.stock.other.us", "judgement", "E1;E2", {"value_low": "3", "value_central": "8", "value_high": "26"}),  # family F1
        ("rc.clock.toy", "adopt_claim", "E1", {}),  # rests alone, no judgement range
        ("rc.depth.toy", "adopt_claim", "E1", {}),  # the episode's own depth
        ("rc.go.toy", "adopt_claim", "E2", {}),  # not the episode's
    ]
)
FAMILY = [
    dict(
        id="F1",
        match=dict(param=r"rc\.stock\..+", function="judgement", values=["3", "8", "26"]),
        by_episode={"RB9": dict(values=["3", "5.5", "26"], reason="toy")},
    )
]
JR = [dict(param=r"rc\.k\..+", values=["0", "0.5", "1"], source="toy")]


def _re(pid, own=()):
    return bt.rederive(pid, TOY, {"E1"}, _ctx(), "RB9", FAMILY, JR, own_depth=own)


def test_loo_hits_skip_twins_and_other_evidence():
    h = bt.hits({"E1"}, TOY)
    assert "rc.go.toy" not in h and not any(".loo_" in p for p in h)
    assert set(h) == {"rc.k.toy", "rc.share.toy.us", "rc.stock.toy.us", "rc.reroute.toy.us", "rc.stock.other.us", "rc.clock.toy", "rc.depth.toy"}


def test_loo_row_resting_on_one_episode_falls_back():
    r = _re("rc.k.toy")
    assert r.status == "fallback" and r.values == ("0", "0.5", "1") and r.twin == "rc.k.toy.loo_rb9"


def test_loo_context_only_citation_is_unchanged():
    r = _re("rc.share.toy.us")
    assert r.status == "unchanged" and r.values == ("1", "2", "3")


def test_loo_mixed_judgement_goes_to_the_lead():
    assert _re("rc.stock.toy.us").status == "lead"


def test_loo_registered_twin_is_evaluated_by_its_own_derivation():
    r = _re("rc.reroute.toy.us")
    assert r.status == "twin" and r.values == ("0", "0.15", "0.5") and r.twin == "rc.reroute.toy.us.loo_rb9"


def test_loo_family_rule():
    r = _re("rc.stock.other.us")
    assert r.status == "family" and r.values == ("3", "5.5", "26")
    assert bt.rederive("rc.stock.other.us", TOY, {"E1"}, _ctx(), "RB8", FAMILY, JR).status == "lead"  # no value for RB8


def test_loo_no_judgement_range_is_flagged_not_invented():
    r = _re("rc.clock.toy")
    assert r.status == "no_judgement_range" and r.values is None


def test_loo_own_depth_is_not_rederived():
    assert _re("rc.depth.toy", own=("rc.depth.toy",)).status == "own_depth"


def test_episode_evidence_closes_over_depends_on():
    recs = [dict(id="RB9", evidence_ids="X-1;TD-1"), dict(id="RB8", evidence_ids="X-9")]
    claims = pd.DataFrame(
        [
            dict(claim_id="X-1", item="RB9 a", depends_on="X-2"),
            dict(claim_id="X-2", item="other", depends_on="X-3"),
            dict(claim_id="X-3", item="other", depends_on=""),
            dict(claim_id="X-4", item="RB9 b", depends_on=""),
            dict(claim_id="X-9", item="RB8 c", depends_on=""),
        ]
    ).set_index("claim_id")
    s = bt.episode_evidence("RB9", recs, claims, same_event=[dict(id="RT4-1")])
    assert s == {"X-1", "X-2", "X-3", "X-4", "TD-1", "RT4-1"}


# ------------------------------------------------------------------------------------------------------------ the toy replay

TOY_EP = dict(
    instruments=[dict(inputs=["gallium"], depth_row="rc.depth.x")],
    countries=["US"],
    weeks=12,
    observable=dict(method_output=dict(kind="va", countries=["US"], line="va_direct", industries="all")),
    beside=[
        dict(name="use", method_output=dict(kind="use_hit", input="gallium", country="US")),
        dict(name="short", method_output=dict(kind="shortfall", input="gallium", country="US")),
    ],
    loo=dict(read=[dict(row="rc.k.gallium", twin="rc.k.gallium.loo_rb9", status="twin"), dict(row="rc.depth.x", twin=None, status="own_depth")]),
)


@pytest.fixture(scope="module")
def toy():
    sp = params.spec()
    return _spec(sp, ["gallium"]), central(_table(dict(HAND, **{"rc.k.gallium.loo_rb9": 1.0, "rc.kint.tau": 0.001})))


def test_toy_replay_hand_values(toy):
    """HAND: m = 0.5 a week; 4 weeks of stock last 8 weeks; then 4 weeks of shortfall 0.5 within the 12-week replay. In-sample k 0.5:
    each week 0.25 of 1,000 lost; VA = 4 x 250 x 0.25 x 1.25 / 1000 = 0.3125bn. LOO (twin k 1): twice that."""
    S, P = toy
    ins = bt.replay("RB9", TOY_EP, P, S, "registered", "in_sample")
    loo = bt.replay("RB9", TOY_EP, P, S, "registered", "loo")
    assert ins["bar"][0] == pytest.approx(0.3125, rel=1e-6) and loo["bar"][0] == pytest.approx(0.625, rel=1e-6)
    assert ins["use"][0] == pytest.approx(4 * 0.25 / 52, rel=1e-6) and loo["use"][0] == pytest.approx(4 * 0.5 / 52, rel=1e-6)
    assert ins["short"][0] == pytest.approx(4 * 0.5 / 52, rel=1e-6) == loo["short"][0]
    kin = bt.replay("RB9", TOY_EP, P, S, "kint", "in_sample", exposure=Exposure({("gallium", "US", "334413"): np.array([0.5, 0.5, 0.5], dtype=np.float32)}))
    assert kin["bar"][0] == pytest.approx(0.5 * 0.3125, rel=1e-6) and kin["use"][0] == pytest.approx(0.5 * 4 * 0.25 / 52, rel=1e-6)


def test_toy_replay_refuses_missing_twin_or_unsettled_row(toy):
    S, P = toy
    ep = dict(TOY_EP, loo=dict(read=[dict(row="rc.k.gallium", twin="rc.k.gallium.loo_rb7", status="family")]))
    with pytest.raises(KeyError):
        bt.replay("RB9", ep, P, S, "registered", "loo")
    ep = dict(TOY_EP, loo=dict(read=[dict(row="rc.k.gallium", twin=None, status="lead")]))
    with pytest.raises(ValueError):
        bt.replay("RB9", ep, P, S, "registered", "loo")
    with pytest.raises(ValueError):
        bt.replay("RB9", dict(TOY_EP, weeks=60), P, S, "registered", "in_sample")


def test_observe_refuses_an_observable_without_method_output(toy):
    S, P = toy
    res = dollar.run("H", P, S)
    with pytest.raises(ValueError):
        bt.observe(res, dict(kind="none", why="import prices"))


def test_trace_leaves_the_outputs_unchanged(toy):
    S, P = toy
    a, b = dollar.run("H", P, S), dollar.run("H", P, S, Opts(trace=True))
    assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)
    assert not a.trace and ("gallium", "US", "use_hit") in b.trace


# ------------------------------------------------------------------------------------------------------------ freeze and spec


def test_phase2_refuses_until_frozen(tmp_path, capsys):
    if bt.frozen_sha() is not None:
        pytest.skip("deviation D315 exists: the specs are frozen")
    with pytest.raises(PermissionError):
        bt.require_frozen()
    assert bt.main(["--phase2", "--out", str(tmp_path / "o")]) == 3
    assert "refused" in capsys.readouterr().out
    assert not (tmp_path / "o").exists()


def test_freeze_gate_reads_the_deviation_notes(tmp_path):
    spec = tmp_path / "backtest_episodes.yaml"
    spec.write_text("x: 1\n")
    h = bt.sha256(spec)
    dev = tmp_path / "dev.yaml"
    dev.write_text(yaml.safe_dump({"deviations": [{"id": "D315", "notes": f"frozen: backtest_episodes.yaml, SHA-256 {h}."}]}))
    assert bt.require_frozen(spec, dev) == h
    spec.write_text("x: 2\n")
    with pytest.raises(PermissionError):
        bt.require_frozen(spec, dev)
    dev.write_text(yaml.safe_dump({"deviations": [{"id": "D314", "notes": f"backtest_episodes.yaml {h}"}]}))
    with pytest.raises(PermissionError):
        bt.require_frozen(spec, dev)


def test_records_refuse_another_file(tmp_path):
    p = tmp_path / "episodes_verified.csv"
    shutil.copy(bt.RECORDS, p)
    assert len(bt.records(p)) == bt.RECORDS_ROWS
    p.write_text(p.read_text().replace("0.495", "0.496"))
    with pytest.raises(ValueError):
        bt.records(p)


@pytest.fixture(scope="module")
def spec():
    return bt.load_spec()


def test_spec_matches_the_frozen_records(spec):
    assert bt.sha256(bt.RECORDS) == bt.RECORDS_SHA == spec["records"]["sha256"]
    assert bt.check_spec() == []
    assert params.spec_hashes()["backtest_episodes.yaml"] == bt.sha256(bt.SPEC_FILE)


def test_check_cited_catches_a_changed_record(spec):
    s = json.loads(json.dumps(spec))
    s["episodes"]["RB3"]["observable"]["record"]["central"] = "0.98"
    bad = bt.check_cited(s, bt.records())
    assert bad and "central" in bad[0]


def test_spec_structure(spec):
    eps = spec["episodes"]
    assert list(eps) == list(bt.EPISODES)
    assert spec["pass_bar"]["build_min"] == 4 and spec["pass_bar"]["factor"] == 3 and spec["pass_bar"]["ceiling_share"] == 0.25
    for e, ep in eps.items():
        o = ep["observable"]
        assert ep["label"] == bt.label(o["branch"]), e
        assert o["record"]["id"] == e and ep["weeks"] <= 52
        assert o["method_output"]["kind"] in ("va", "use_hit"), e
        if o["branch"] == "ceiling":
            assert o["ceiling"] == float(o["record"]["high"]) or e == "RB1", e
        for x in ep["loo"]["read"]:
            assert x["status"] in ("twin", "family", "fallback", "proposal", "own_depth", "unchanged"), (e, x)
            if x["status"] in ("twin", "family", "fallback", "proposal"):
                assert x["twin"] == f"{x['row']}.loo_{e.lower()}" and x["values"], (e, x)
            if x["status"] == "twin":
                assert x["registered"], (e, x)
    assert [e for e, ep in eps.items() if ep["label"] == "informative"] == ["RB3"]
    assert eps["RB1"]["observable"]["ceiling"] == 1.96 and eps["RB4"]["observable"]["ceiling"] == 0.096
    ids = [c["id"] for c in spec["choices"]]
    assert len(ids) == len(set(ids)) and all(c["recommendation"] and c["options"] for c in spec["choices"])


def test_every_frozen_record_is_placed(spec):
    """Each of the 57 records is the bar, a beside row, a depth or duration source, or listed as having no method output."""
    seen = set()

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("record"), dict):
                seen.add(int(x["record"]["row"]))
            for k in ("depth_record",):
                if isinstance(x.get(k), dict):
                    seen.add(int(x[k]["row"]))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(spec["episodes"])
    assert seen == set(range(1, bt.RECORDS_ROWS + 1))


def test_spec_regenerates_byte_for_byte():
    """Before phase-2 results exist: the builder reproduces the spec from the working tree. After (D318): the frozen spec is the one
    the results MANIFEST records, byte-identical at the commit holding the results (phase 2 checked the builder's reproduction there);
    later changes to the working tree do not reopen it."""
    c = bt.results_commit(bt.RESULTS_MANIFEST)
    if c is not None:
        assert bt.manifest_spec_sha(c, bt.RESULTS_MANIFEST, "backtest_episodes.yaml") == bt.sha256(bt.SPEC_FILE)
        assert bt.git_show(c, "pipeline/retal/spec/backtest_episodes.yaml") == bt.SPEC_FILE.read_bytes()
        return
    if params.default_dir() != params.PARAMS_DIR:
        pytest.skip("params_retal/ is not registered")
    from pipeline.retal import build_backtest_spec

    assert build_backtest_spec.render(build_backtest_spec.build()) == bt.SPEC_FILE.read_text()


# ------------------------------------------------------------------------------------------------------------ review follow-up (F1-F9)


def test_floor_branch_and_disclosure_fields():
    x = np.r_[np.zeros(30), np.full(70, 10.0)]
    a = bt.assess(x, central=0.0, ceiling=1.0, branch="ceiling")
    assert a["share_zero"] == pytest.approx(0.3) and a["ratio_to_ceiling"] == pytest.approx(10.0)
    assert a["q95_to_ceiling"] == pytest.approx(10.0) and a["passed"]
    f = bt.assess(np.r_[np.full(25, 9.0), np.full(75, 2.0)], central=8.0, floor=8.0, branch="floor")
    assert f["share_at_or_above"] == pytest.approx(0.25) and f["passed"]
    g = bt.assess(np.r_[np.full(24, 9.0), np.full(76, 2.0)], central=8.0, floor=8.0, branch="floor")
    assert not g["passed"] and g["direction"] == "under"
    with pytest.raises(ValueError):
        bt.assess(np.ones(5), central=1.0, branch="floor")


def test_trace_carries_missing_rate_and_cover(toy):
    S, P = toy
    rows = dict(HAND, **{"rc.reroute.gallium.us": 0.3, "rc.kint.tau": 0.001})
    res = dollar.run("H", central(_table(rows)), S, Opts(trace=True, weeks=26))
    t = np.arange(26) / 13
    rr = 0.3 * np.minimum(1, t / 1.0)
    assert np.allclose(res.trace[("gallium", "US", "reroute_cover")][0], rr, atol=1e-6)
    assert np.allclose(res.trace[("gallium", "US", "cover")][0], rr, atol=1e-6)  # substitution waits 500 quarters
    assert np.allclose(res.trace[("gallium", "US", "missing")][0], 0.5 * (1 - rr), atol=1e-6)


def test_observe_supply_side_kinds(toy):
    S, P = toy
    res = dollar.run("H", P, S, Opts(trace=True, weeks=12))
    assert bt.observe(res, dict(kind="stockout_week", inputs=["gallium"], country="US"), 12)[0] == 8.0
    assert bt.observe(res, dict(kind="missing_at", inputs=["gallium"], country="US", week=3))[0] == pytest.approx(0.5)
    assert bt.observe(res, dict(kind="reroute_level", input="gallium", country="US"))[0] == 0.0
    late = dollar.run("H", central(_table(dict(HAND, **{"rc.stock.gallium.us": 40.0}))), S, Opts(trace=True, weeks=12))
    assert bt.observe(late, dict(kind="stockout_week", inputs=["gallium"], country="US"), 12)[0] == 12.0  # censored
    with pytest.raises(ValueError):
        bt.observe(res, dict(kind="va", countries=["US"], line="va_direct", industries={"codes": ["999999"]}))


VARIANTS = [
    dict(name="weeks_10", weeks=10),
    dict(name="stock_fix", known_informed=True, scale_rows={"rc.stock.gallium.us": ["rc.depth.x", "rc.share.gallium.us"]}),
    dict(
        name="rerouted",
        samples=["loo"],
        fix={"rc.reroute.gallium.us": 0.3},
        method_output=dict(kind="reroute_level", input="gallium", country="US"),
        assess=dict(branch="two_sided", central=0.1, low=0.0, high=0.3),
    ),
]


def test_variants_are_beside_with_their_own_verdicts(toy):
    """Hand values: 10 weeks -> 2 short weeks (0.15625bn at k 0.5); the stock read as 4 x 1 x 0.5 = 2 weeks of use runs out at week 4
    -> 8 short weeks of 12 (0.625bn); rerouting 0.3 ramped over a quarter, mean over 12 weeks 0.3 x 5.5 / 13."""
    S, P = toy
    ep = dict(
        TOY_EP,
        label="informative",
        variants=VARIANTS,
        observable=dict(TOY_EP["observable"], record=dict(central="0.42", low="0.03", high="0.48"), branch="two_sided", ceiling=None),
        beside=[
            dict(name="short", method_output=dict(kind="shortfall", input="gallium", country="US"), assess=dict(branch="ceiling", central="0", ceiling=0.096))
        ],
    )
    rows, got, read = bt.run_episode("RB9", ep, P, S, "registered", "in_sample")
    by = {r["observable"]: r for r in rows}
    assert [r["observable"] for r in rows if r["counted"]] == ["bar"]
    assert set(by) == {"bar", "short", "weeks_10", "stock_fix"}  # "rerouted" runs on the loo sample only
    assert got["weeks_10"][0] == pytest.approx(0.15625, rel=1e-6) and got["stock_fix"][0] == pytest.approx(0.625, rel=1e-6)
    assert by["stock_fix"]["known_informed"] and not by["bar"]["known_informed"]
    assert by["short"]["branch"] == "ceiling" and not by["short"]["counted"]
    assert "rc.k.gallium" in read
    rows_l, got_l, _ = bt.run_episode("RB9", ep, P, S, "registered", "loo")
    assert got_l["rerouted"][0] == pytest.approx(0.3 * 5.5 / 13, rel=1e-6)
    assert {r["observable"] for r in rows_l} == {"bar", "short", "weeks_10", "stock_fix", "rerouted"}


def test_variant_headline_override_applies_to_its_sample_only(toy):
    S, _ = toy
    v = dict(name="lift", samples=["loo"], headline_overrides={"loo": {"reroute_zero": []}})
    ep = dict(TOY_EP, headline_overrides={"loo": {"reroute_zero": ["gallium.US"]}})
    S1, _ = bt.episode_case(S, "RB9", ep, "loo", v)
    S2, _ = bt.episode_case(S, "RB9", ep, "loo")
    S3, _ = bt.episode_case(S, "RB9", ep, "in_sample", v)
    assert S1.cases["headline"]["reroute_zero"] == [] and S2.cases["headline"]["reroute_zero"] == ["gallium.US"]
    assert "reroute_zero" not in S3.cases["headline"] or S3.cases["headline"]["reroute_zero"] != []


def test_spec_follow_up_readings(spec):
    eps = spec["episodes"]
    assert eps["RB2"]["headline_overrides"] == {}  # F4: neither rule lifted in the counted replay
    lift = {v["name"]: v for v in eps["RB2"]["variants"]}["both_lifted"]
    assert lift["headline_overrides"]["loo"] == {"reroute_zero": [], "stockpile_not_added": []}
    rb3 = {v["name"]: v for v in eps["RB3"]["variants"]}
    assert rb3["stock_unit_fix"]["known_informed"] and rb3["weeks_9"]["weeks"] == 9 and eps["RB3"]["weeks"] == 5
    assert eps["RB4"]["instruments"][0]["depth_row"] == "rc.bt.rb4.depth.gallium.aug_dec_2023"
    assert eps["RB4"]["row_assign"] == {"rc.share.gallium.us": "rc.bt.rb4.share.gallium.us"}
    assert eps["RB4"]["observable"]["method_output"]["kind"] == "use_hit"
    assert {b["name"]: b["assess"]["branch"] for b in eps["RB4"]["beside"]}["gallium_shortfall"] == "ceiling"
    assert eps["RB5"]["instruments"][0]["depth_row"] == "rc.bt.rb5.depth.kr"
    for ep in eps.values():
        for b in ep["beside"]:
            assert not b["counted"] and b["assess"]["branch"] in ("two_sided", "ceiling", "floor")
    assert [b for b in eps["RB2"]["beside"] if b["name"] == "months_to_stockout"][0]["assess"]["floor"] == 8.0


def test_harvest_rows_evaluate_and_match_the_spec(spec):
    from pipeline.retal import build_backtest_spec as B
    from pipeline.retal.devparams import context

    der = pd.read_csv(B.DER, dtype=str, keep_default_na=False).set_index("param_id")
    prow = pd.read_csv(bt.ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False).set_index("param_id")
    rows = B.harvest_rows(der, prow)
    assert B.harvest_text(rows) == B.HARVEST_FILE.read_text()
    got = dict(B.check_harvest(rows, context()))
    assert got["rc.bt.rb4.share.gallium.us"] == ("0.278", "0.377", "0.377")
    assert got["rc.bt.rb4.depth.gallium.aug_dec_2023"] == ("0.526", "0.776", "1")
    assert got["rc.bt.rb5.depth.kr"] == ("0.729", "0.786", "0.828")
    twins = {x["twin"]: tuple(x["values"]) for ep in spec["episodes"].values() for x in ep["loo"]["read"] if x.get("twin")}
    for pid, v in got.items():
        if ".loo_rb" in pid:
            assert twins[pid] == v, pid
    assert set(spec["harvest"]["rows"]) == set(got)


def test_binding_matches_the_tree_except_registration(spec):
    """Before phase-2 results exist: the spec was rebuilt after the last code or params change (only rows awaiting registration may
    be reported). After (D318): the binding holds against the files at the commit holding the results, and the MANIFEST's spec hash
    is the frozen spec's; the working tree may have moved on."""
    c, bad = bt.check_results_binding(bt.SPEC_FILE, bt.RESULTS_MANIFEST, "backtest_episodes.yaml")
    if c is not None:
        assert not bad, bad
        return
    bad = bt.check_binding(spec)
    pending = spec["binding"]["params"]["pending"]
    assert all(b.startswith("rows not yet registered") for b in bad), bad
    assert bool(bad) == bool(pending)


# ------------------------------------------------------------------------------------------------------------ the phase-2 read gate


@pytest.fixture(scope="module")
def syn():
    """The dry run's synthetic draws: every registered (headline) row name, and any awaiting registration, at the constant 0.5."""
    if params.default_dir() != params.PARAMS_DIR:
        pytest.skip("params_retal/ is not registered")
    from model.core import PARAM_COLUMNS
    from pipeline.retal import build_backtest_spec as B

    t = params.headline_table(params.load(params.PARAMS_DIR))
    names = list(t.index) + [x for x in B.pending_names() if x not in t.index]
    tab = pd.DataFrame([[k, "t", "", "0.5", "", "u", "n", "", ""] for k in names], columns=PARAM_COLUMNS).set_index("param")
    return central(tab)


def test_dry_reads_equal_the_reads_of_phase_2s_path(spec, syn):
    """The read sets the builder records (phase 2's `allowed`) equal the reads of the same structural runs done as phase 2 does them
    (run_episode: the counted run, its beside observables and every variant), on synthetic rows. The gap that stopped the first
    phase 2: a SENSITIVITY ONLY row (rc.reroute.yttrium.jp) that only the LOO swap brings into the draws."""
    from pipeline.retal import build_backtest_spec as B

    sets = B.read_sets(spec)
    sp = params.spec()
    for ep_id in bt.EPISODES:
        ep = spec["episodes"][ep_id]
        for method in dollar.METHODS:
            for sample in bt.SAMPLES:
                _, _, read = bt.run_episode(ep_id, ep, syn, sp, method, sample, Exposure.ones())
                want = set().union(*(v for k, v in sets.items() if k[:3] == (ep_id, method, sample)))
                assert read == want, (ep_id, method, sample, sorted(read ^ want)[:5])
    loo_rb2 = set().union(*(v for k, v in sets.items() if k[0] == "RB2" and k[2] == "loo"))
    assert "rc.reroute.yttrium.jp" in loo_rb2 and "rc.reroute.yttrium.jp" in spec["binding"]["params"]["names"]


def test_rb2_counted_replay_keeps_yttrium_rerouting_at_zero(spec, syn):
    """F4 / D315: the counted RB2 replay lifts neither Japan rule, so yttrium's rerouting is zero in both samples even though the LOO
    swap brings its twin into the draws; only the beside variant both_lifted reroutes."""
    sp = params.spec()
    ep = spec["episodes"]["RB2"]
    lift = {v["name"]: v for v in ep["variants"]}["both_lifted"]
    for sample in bt.SAMPLES:
        res, _ = bt.structural_run("RB2", ep, syn, sp, "registered", sample, Exposure.ones())
        assert not np.any(res.trace[("yttrium", "JP", "reroute_cover")]), sample
    res, _ = bt.structural_run("RB2", ep, syn, sp, "registered", "loo", Exposure.ones(), lift)
    assert np.any(res.trace[("yttrium", "JP", "reroute_cover")] > 0)
    assert np.any(res.trace[("re_dy", "JP", "reroute_cover")] > 0)  # hre's rerouting is not zeroed by any rule


def test_results_binding_fails_on_a_mismatch(spec, tmp_path):
    """D318's check must fail when the frozen spec and the results disagree: a spec byte changed (MANIFEST hash differs), or a binding
    that does not match the files at the results commit."""
    c = bt.results_commit(bt.RESULTS_MANIFEST)
    if c is None:
        pytest.skip("no committed phase-2 results")
    p = tmp_path / "backtest_episodes.yaml"
    p.write_bytes(bt.SPEC_FILE.read_bytes() + b"# changed\n")
    _, bad = bt.check_results_binding(p, bt.RESULTS_MANIFEST, "backtest_episodes.yaml")
    assert any("MANIFEST" in b for b in bad) and any("is not the frozen spec" in b for b in bad)
    s2 = json.loads(json.dumps(spec))
    s2["binding"]["code"]["dollar.py"] = "0" * 64
    s2["binding"]["params"]["values_sha256"] = "0" * 64
    bad = bt.check_binding(s2, bt.AtCommit(c))
    assert any("dollar.py" in b for b in bad) and any("params_retal rows" in b for b in bad)
    assert bt.check_binding(spec, bt.AtCommit(c)) == []
