"""Certification as a reported scenario (phase 8b, section 2; model/cert.py): the old rule reproduces the old outputs exactly, and each
scenario does what research/Q8/model_handoff.md section 1 says, through the existing machinery of china.simulate."""

import functools

import numpy as np
import pytest
import yaml

from model import cert, china, phase2
from model.core import apply_overrides, load_params, make_grid, values
from model.scenarios import variant_cfg


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    c6 = dict(cfg, phase2=cfg["phase6"])
    return c6, table, make_grid(cfg["horizon"])


def _run(c, c_A, **over):
    _, table, grid = _setup()
    p = values(table, over)
    base = china.simulate(p, c, grid)
    return china.simulate(p, c, grid, c_A, base=base)


def _same(a, b):
    return all(np.array_equal(np.asarray(a[k]), np.asarray(b[k])) for k in ("C", "C_used_trend", "rest"))


def _allied(c=None):
    c6, _, _ = _setup()
    return phase2.specs(c or c6)[0]


def test_legacy_is_the_rule_before():
    """legacy (variant cert_legacy), and a config without the switch, leave every scenario's keys as written: phase 8's outputs."""
    c6, _, _ = _setup()
    legacy = variant_cfg(variant_cfg(c6, "cert_legacy"), "resist_companion")  # resist (D-HC-49) is a separate switch
    bare = dict(legacy, model={k: v for k, v in legacy["model"].items() if k not in ("cert_scenario", "kr_sg_imposed", "resist")})
    for a, c_A in _allied().items():
        if "~" not in a and "cert_scenario" not in c_A:  # a scenario with its own filing (M-execignore, D261) sets it itself
            assert cert.apply(c_A, legacy) is c_A and cert.apply(c_A, bare) is c_A, a
    M = _allied()["M"]
    assert _same(_run(legacy, M), _run(bare, M))


def test_default_and_bounding_pair():
    c6, _, _ = _setup()
    assert cert.setting(c6) == {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}  # D-HC-49: S. 4281's own (no-date) reading
    assert phase2.cert_default(c6) == "C-B-slow" and set(cert.BOUNDING) == {"C-B-fast", "C-A"}
    # the default's rows are the pairs themselves: the report adds the other four scenarios for each of the eight pairs
    pairs = phase2.cert_pairs(c6)
    assert len(pairs) == 8 * 4 and not any(s == "C-B-slow" for *_, s in pairs)
    allied = _allied()
    assert all(a in allied and (a, r) in phase2.all_pairs(c6) for a, r, _, _ in pairs)
    assert allied["M-fold~C-A"]["cert_scenario"] == "C-A" and allied["M-fold~C-A"]["concession_q"] == allied["M-fold"]["concession_q"]


def test_allied_layer_interface():
    c6, _, _ = _setup()
    assert cert.allied_layer(c6, "NL") == {"scenario": "C-B-slow", "layer": "C-B", "rule_q": "cert.rule_q.slow+t.apa_overlay", "partial": False}
    mixed = dict(c6, model=dict(c6["model"], cert_scenario={"NL": "C-A", "JP": "C-B-partial", "rest": "as_NL"}))
    assert cert.allied_layer(mixed, "KR")["layer"] == "C-A" and cert.allied_layer(mixed, "SG")["scenario"] == "C-A"
    assert cert.allied_layer(mixed, "JP") == {"scenario": "C-B-partial", "layer": "C-B", "rule_q": "t.allied_rule+t.apa_overlay", "partial": True}
    rest = dict(c6, model=dict(c6["model"], cert_scenario={"NL": "C-A", "JP": "C-A", "rest": "C-none"}))
    assert cert.allied_layer(rest, "KR")["layer"] == "C-none" and cert.allied_layer(rest, "NL")["layer"] == "C-A"
    assert cert.allied_layer(c6, "NL", {"cert_scenario": "C-none"})["layer"] == "C-none"  # a scenario's own key wins
    assert cert.allied_layer(c6, "JP", {"cert_scenario:JP": "C-B-slow"})["rule_q"] == "cert.rule_q.slow+t.apa_overlay"
    assert cert.allied_layer(variant_cfg(c6, "cert_legacy"), "NL")["layer"] == "legacy"
    with pytest.raises(ValueError):
        cert.scenario_of(dict(c6, model=dict(c6["model"], cert_scenario="C-B")), "NL")


def test_keys_each_scenario_writes():
    c6, _, _ = _setup()
    M = _allied()["M"]
    a = cert.apply({**M, "cert_scenario": "C-A"}, c6)
    assert not any(k.startswith(("impose_q:", "deadline_q:", "imposed:")) for k in a)  # no US backstop
    assert a["lag:NL"] == "ally.cert_q" and a["lag:KR"] == "ally.cert_q.KR"
    for s, row in (("C-B-fast", "cert.rule_q.fast+t.apa_overlay"), ("C-B-slow", "cert.rule_q.slow+t.apa_overlay")):
        b = cert.apply({**M, "cert_scenario": s}, c6)
        assert all(b[f"imposed:{L}"] is True and b[f"lag:{L}"] == row for L in cert.ALLIES)
        assert not any(k.startswith(("impose_q:", "deadline_q:", "ease_q:")) for k in b)
    reimp = cert.apply({**_allied()["M-NLsolo-reimp"], "cert_scenario": "C-A"}, c6)  # (e)(2) cannot reach an (A)-certified ally
    assert not any(k.startswith("reimpose_") for k in reimp) and "ease_q:NL" in reimp
    assert "reimpose_q:NL" in cert.apply({**_allied()["M-NLsolo-reimp"], "cert_scenario": "C-B-fast"}, c6)
    n = cert.apply({**M, "cert_scenario": "C-none"}, c6)
    assert all(n[L] == 0 for L in cert.ALLIES) and n["US"] == 1  # the US-tool layer stays on
    # the ally lens keeps its own route for the lever it names; the other follows the switch
    lens = cert.apply(_allied()["M-JPimposed"], c6)
    assert lens["lag:JP"] == _allied()["M-JPimposed"]["lag:JP"]
    assert lens["lag:NL"] == "cert.rule_q.slow+t.apa_overlay" and "impose_q:JP" in lens
    assert cert.apply(_allied()["M-NLimposed-p2"], c6)["lag:NL"] == "ally.cert_q+scenario.impose_lag_q"
    # an ally's own easing (its fold) is kept: C-B-partial adds no modification to that lever
    solo = cert.apply({**_allied()["M-NLsolo"], "cert_scenario": "C-B-partial"}, c6)
    assert solo["ease_q:NL"] == _allied()["M-NLsolo"]["ease_q:NL"] and solo["ease_q:JP"] == "t.allied_rule+t.apa_overlay+cert.modify_q"


def test_resist_follows_japan():
    """model.resist bill (D-HC-49): a mirror scenario carries Japanese resist (JPX) with every key of Japan's lever and Japan's
    certification route; the ally lens and C-none take it with Japan; companion (the rule before) leaves the scenario as written and the
    companions' own JPX keys alone."""
    c6, _, _ = _setup()
    M = _allied()["M"]
    f = cert.follow(M, c6)
    assert f["JPX"] == M["JP"] and all(f[k[:-3] + ":JPX"] == v for k, v in M.items() if k.endswith(":JP"))
    for s in ("C-A", "C-B-fast", "C-B-slow", "C-B-partial", "C-none"):
        a = cert.apply({**M, "cert_scenario": s}, c6)
        assert all(a.get(k[:-3] + ":JPX") == a[k] for k in a if k.endswith(":JP")) and a["JPX"] == a["JP"], s
    assert cert.apply({**M, "cert_scenario": "C-A"}, c6)["leak:JPX"] == "ally.leakage_ca.JP"
    lens = cert.apply(_allied()["M-JPimposed"], c6)
    assert lens["lag:JPX"] == lens["lag:JP"] and lens["imposed:JPX"] is True
    assert cert.apply(_allied()["M-noJP"], c6).get("JPX", 0) == 0
    comp = variant_cfg(c6, "resist_companion")
    assert "JPX" not in cert.apply(M, comp)
    companion = _allied()["M+JPresist"]
    assert cert.apply(companion, comp)["lag:JPX"] == companion["lag:JPX"]


def test_c_none_is_the_lever_off():
    c6, _, _ = _setup()
    M = _allied()["M"]
    off = {**M, "NL": 0, "JP": 0, "KR": 0, "SG": 0}
    assert _same(_run(c6, {**M, "cert_scenario": "C-none"}), _run(variant_cfg(c6, "cert_legacy"), off))


def test_c_a_has_no_backstop():
    """C-A drops the imposed window before certification: with certification at the cut it equals phase 8's rule; with it late it
    cuts less until then (phase 8 imposed the controls from the deadline). On the mirror rows (ca_mirror), which phase 8's rule reads."""
    c6, _, _ = _setup()
    c6 = variant_cfg(c6, "ca_mirror")
    M, legacy = _allied()["M"], variant_cfg(c6, "cert_legacy")
    ca = {**M, "cert_scenario": "C-A"}
    early = {f"ally.cert_q{s}": 0.0 for s in ("", ".KR", ".SG")}
    assert _same(_run(c6, ca, **early), _run(legacy, M, **early))
    late = {f"ally.cert_q{s}": 4.0 for s in ("", ".KR", ".SG")}
    za, zl = _run(c6, ca, **late), _run(legacy, M, **late)
    assert np.all(za["C"] >= zl["C"] - 1e-9) and np.any(za["C"] > zl["C"] + 1e-6)


def test_c_b_imposed_from_the_rule():
    """C-B: nothing on the ally's items before the (c)(3) rule (an ally lever alone cuts nothing then); the imposed leakage after.
    The servicing reach at its old rule (block SVC's reach picks its column from the certification layer, which the hand-built
    comparison scenario below does not carry): this test is of the certification's timing, not of the reach."""
    c6, _, _ = _setup()
    c6 = dict(c6, model=dict(c6["model"], service_reach="broad"))
    lone = {
        "NL": 1,
        "sunset": False,
        "leak:NL": "ally.leakage.NL",
        "leak_extra:NL": "ally.imposed_extra.NL",
        "lag:NL": "ally.cert_q",
        "leak_decay_q": "ally.leakage.decay_q",
        "leak_window_q": "ally.leakage.window_q",
        "deadline_q:NL": "scenario.waiver_q",
        "realloc": "none",
    }
    _, table, grid = _setup()
    p = values(table, {"cert.rule_q.fast": 3.0, "cert.rule_q.slow": 6.0, "t.apa_overlay": 0.0})
    base = china.simulate(p, c6, grid)
    first = int(round(p["scenario.cut_start_q"]))
    fast = china.simulate(p, c6, grid, {**lone, "cert_scenario": "C-B-fast"}, base=base)
    slow = china.simulate(p, c6, grid, {**lone, "cert_scenario": "C-B-slow"}, base=base)
    assert np.array_equal(fast["C"][: first + 3], base["C"][: first + 3]) and np.array_equal(slow["C"][: first + 6], base["C"][: first + 6])
    assert not np.array_equal(fast["C"], base["C"])
    # the imposed leakage: with no imposed extra, C-B-fast is the certified route at the rule's date
    q = values(table, {"cert.rule_q.fast": 3.0, "t.apa_overlay": 0.0, "ally.imposed_extra.NL": 0.0})
    b = china.simulate(q, c6, grid)
    legacy = variant_cfg(c6, "cert_legacy")
    assert _same(
        china.simulate(q, c6, grid, {**lone, "cert_scenario": "C-B-fast"}, base=b),
        china.simulate(q, legacy, grid, {**lone, "lag:NL": "cert.rule_q.fast", "deadline_q:NL": "cert.rule_q.fast"}, base=b),
    )


def test_c_b_partial_modifies():
    c6, _, _ = _setup()
    c6 = variant_cfg(c6, "no_stockpile")  # D-HC-49: a deeper cut is bought ahead more, so a weaker route can be below it at the cut
    M = _allied()["M"]
    fast, part = {**M, "cert_scenario": "C-B-fast"}, {**M, "cert_scenario": "C-B-partial"}
    assert _same(_run(c6, fast, **{"cert.modify_relief": 0.0}), _run(c6, part, **{"cert.modify_relief": 0.0}))
    zf, zp = _run(c6, fast, **{"cert.modify_relief": 1.0, "cert.modify_q": 2.0}), _run(c6, part, **{"cert.modify_relief": 1.0, "cert.modify_q": 2.0})
    assert np.all(zp["C"] >= zf["C"] - 1e-9) and np.any(zp["C"] > zf["C"] + 1e-6)


def test_kr_sg_imposed_rows():
    """Phase 8 question 1: jp_copy gives KR and SG the imposed-extra rows; at 0 they equal the default (imposed equal to certified)."""
    c6, _, _ = _setup()
    M, jp = _allied()["M"], variant_cfg(c6, "kr_sg_imposed_jp")
    keys = cert.apply(M, jp)
    assert keys["leak_extra:KR"] == "ally.imposed_extra.KR" and keys["leak_extra:SG"] == "ally.imposed_extra.SG"
    assert "leak_extra:KR" not in cert.apply(M, c6)
    zero = {"ally.imposed_extra.KR": 0.0, "ally.imposed_extra.SG": 0.0}
    assert _same(_run(jp, M, **zero), _run(c6, M, **zero))


def test_ca_layer_keys():
    """D-HC-02: C-A under ca_layer own reads its own rows (KR and SG the NL row) with no run-off; mirror (and a config without the key)
    leaves the mirror rows as the scenario carries them, as phase 8b built C-A."""
    c6, _, _ = _setup()
    assert cert.ca_layer(c6) == "own"
    M = _allied()["M"]
    own = cert.apply({**M, "cert_scenario": "C-A"}, c6)
    assert {L: own[f"leak:{L}"] for L in cert.ALLIES} == {
        "NL": "ally.leakage_ca.NL",
        "JP": "ally.leakage_ca.JP",
        "KR": "ally.leakage_ca.NL",
        "SG": "ally.leakage_ca.NL",
        "JPX": "ally.leakage_ca.JP",
    }  # resist follows Japan (D-HC-49)
    assert all(f"leak_decay_q:{L}" in own and own[f"leak_decay_q:{L}"] is None for L in cert.ALLIES)
    mirror = variant_cfg(c6, "ca_mirror")
    bare = dict(mirror, model={k: v for k, v in mirror["model"].items() if k != "ca_layer"})
    for cfg in (mirror, bare):
        m = cert.apply({**M, "cert_scenario": "C-A"}, cfg)
        assert all(m[f"leak:{L}"] == cert.follow(M, cfg)[f"leak:{L}"] for L in cert.ALLIES) and not any(k.startswith("leak_decay_q:") for k in m)
    # the other scenarios do not read the setting
    for s in ("C-B-fast", "C-B-slow", "C-B-partial", "C-none"):
        assert cert.apply({**M, "cert_scenario": s}, c6) == cert.apply({**M, "cert_scenario": s}, mirror)
    lens = cert.apply({**_allied()["M-NLimposed"], "cert_scenario": "C-A"}, c6)  # the ally lens keeps its own route
    assert lens["leak:NL"] == _allied()["M-NLimposed"]["leak:NL"] and lens["leak:JP"] == "ally.leakage_ca.JP"
    with pytest.raises(ValueError):
        cert.ca_layer(dict(c6, model=dict(c6["model"], ca_layer="case")))


def test_ca_mirror_reproduces_the_rule_before():
    """ca_mirror: C-A's outputs are those of the mirror rows' keys as written (the cert_CA spec before D-HC-02), and the default
    scenario (C-B-fast) is untouched by the setting."""
    c6, _, _ = _setup()
    mirror = variant_cfg(c6, "ca_mirror")
    M = _allied()["M"]
    assert _same(_run(mirror, {**M, "cert_scenario": "C-A"}), _run(variant_cfg(mirror, "cert_CA"), M))
    assert _same(_run(variant_cfg(c6, "cert_CA_mirror"), M), _run(mirror, {**M, "cert_scenario": "C-A"}))
    assert _same(_run(c6, M), _run(mirror, M))


def test_ca_own_is_the_mirror_route_with_its_rows_and_no_run_off():
    """C-A own is the mirror route on C-A's rows with no run-off: equal to ca_mirror with the mirror rows set to C-A's values and a
    run-off time constant of 1e9 quarters (the model's 'none'), or under model.leak_runoff step (hill-climb D-HC-13, the default) a
    grandfather window of 1e9 quarters; under either run-off rule."""
    c6, _, _ = _setup()
    M = _allied()["M"]
    ca = {**M, "cert_scenario": "C-A"}
    rows = {"ally.leakage_ca.NL": 0.85, "ally.leakage_ca.JP": 0.7, "ally.leakage.decay_q": 2.0, "ally.leakage.window_q": 1.3}
    as_mirror = {"ally.leakage.NL": 0.85, "ally.leakage.JP": 0.7, "ally.leakage.KR": 0.85, "ally.leakage.decay_q": 1e9, "ally.leakage.window_q": 1e9}
    # hill-climb MT2 (FE7-3): the identity holds under one leak row for every class (variant ally_leak_all); under the default
    # ally_leak_scope service the mirror's servicing bites from its start while C-A's own licensing row covers servicing too
    for c in (variant_cfg(c6, "ally_leak_all"), variant_cfg(variant_cfg(c6, "leak_runoff_exponential"), "ally_leak_all")):
        assert _same(_run(c, ca, **rows), _run(variant_cfg(c, "ca_mirror"), ca, **as_mirror))
        # the run-off is off under own: the mirror's decay and window rows move nothing
        assert _same(_run(c, ca, **rows), _run(c, ca, **dict(rows, **{"ally.leakage.decay_q": 0.5, "ally.leakage.window_q": 0.5})))


def test_ca_own_lets_more_through_than_c_b_fast():
    """D-HC-02: C-A on case-by-case licensing is the weaker bound: at the central values, with C-A's own controls and C-B's rule in
    force at the same date, installed compute under C-A is never below C-B-fast's and above it somewhere; and above C-A on the mirror
    rows."""
    c6, _, _ = _setup()
    c6 = variant_cfg(c6, "no_stockpile")  # D-HC-49: a deeper cut is bought ahead more, so a weaker route can be below it at the cut
    M = _allied()["M"]
    same_date = {"ally.cert_q": 1.0, "ally.cert_q.KR": 1.0, "ally.cert_q.SG": 1.0, "cert.rule_q.fast": 1.0, "t.apa_overlay": 0.0}
    za, zb = _run(c6, {**M, "cert_scenario": "C-A"}, **same_date), _run(c6, {**M, "cert_scenario": "C-B-fast"}, **same_date)
    assert np.all(za["C"] >= zb["C"] - 1e-9) and np.any(za["C"] > zb["C"] + 1e-6)
    zm = _run(variant_cfg(c6, "ca_mirror"), {**M, "cert_scenario": "C-A"}, **same_date)
    assert np.all(za["C"] >= zm["C"] - 1e-9) and np.any(za["C"] > zm["C"] + 1e-6)
