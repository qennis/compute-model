"""ADD237 (the blind-read diff): FY27 NDAA Sec. 10323's carve-outs and exits pinned (D-RS-ADD237-01, -03),
the (k)(8)(C) listed toolmakers cut per lever (-06), the final text's own rows (bill_text NDAA10323, -07) and the harmonized-allies
named state match_ndaa10323_ca (-09)."""

from __future__ import annotations

import numpy as np
import pytest
import yaml

from pipeline.restructure import policy_run as pr

CFG = yaml.safe_load((pr.ROOT / "configs/toy.yaml").read_text())
ALLIES = ("NL", "JP", "KR", "SG")
LISTED = ("litho", "track", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")  # every main domestic maker on the Entity List
FAMILY = (
    "match_ndaa10323",
    "match_ndaa10323_narrow",
    "match_ndaa10323_consid_in",
    "match_ndaa10323_standdown",
    "match_ndaa10323_fold",
    "match_ndaa10323_lapse",
    "match_ndaa10323_svcpod",
    "match_ndaa10323_ca",
    "ndaa_fy27_final",
    "text_ndaa10323",
)
# what the final text must never read: the July text's rows, S. 4281's own rows, and the (c)(3) rule rows the C-B scenarios date by
FORBIDDEN = ("SA6691", "S4281")
FORBIDDEN_PREFIX = ("cert.rule_q", "t.apa_overlay")


@pytest.fixture(scope="module")
def lib():
    return pr.library()


def ca(lib, i):
    return dict(pr.inputs(lib.get(i)).c_A)


def _setup():
    import grid.build as gb

    return gb.setup()


def _runs(c_As, model, n=2, seed=5):
    """china.simulate for each scenario on the same draws (the config's flags plus the entry's), with the baseline."""
    import grid.build as gb
    from model import batch, china

    cfg, table, grid, _ = _setup()
    c = dict(cfg, model={**cfg["model"], **model})
    P = gb.batch_P(table, c, seed, n)
    out = []
    for k in range(n):
        p = batch.draw(P, k)
        base = china.simulate(p, c, grid)
        out.append([china.simulate(p, c, grid, dict(cA), base=base) for cA in c_As])
    return c, grid, P, out


# --- addendum 4 (a), (b), (c): pins -------------------------------------------------------------------------------------------


def test_k7_carveout_foreign_fabs_never_cut(lib):
    """D-RS-ADD237-01: (k)(7) carves out the foreign-owned fabs; no channel counts them: the config splits the foreign fleet out, the
    econ idle pool is the Chinese-owned share, and no family key names a foreign-fab row."""
    assert CFG["model"]["foreign_fix"] is True
    src = (pr.ROOT / "econ" / "china_econ" / "idle.py").read_text()
    assert '"econ.cn.cn_owned_share"' in src
    for i in FAMILY:
        c = ca(lib, i)
        assert not any("foreign" in str(k) or "foreign" in str(v) for k, v in c.items()), i


def test_no_reimposition_and_standdown_goods_zero(lib):
    """D-RS-ADD237-03: (g)(2)'s 60-day reimposition is inert (C-B imposed from the start: nothing to reimpose); no family entry carries
    a reimpose_* key, only the stand-down state eases, and it eases servicing only."""
    for i in FAMILY:
        c = ca(lib, i)
        assert not any(k.startswith("reimpose_") for k in c), i
        if i != "match_ndaa10323_standdown":
            assert not any(k.startswith("ease_") for k in c), i
    c = ca(lib, "match_ndaa10323_standdown")
    for L in ALLIES:
        assert c[f"ease_goods:{L}"] == 0
    assert "reimpose_q" not in " ".join(str(v) for v in c.values())  # ndaa10323.reimpose_q stays unread


# --- D-RS-ADD237-06, -15, -16: covered toolmakers --------------------------------------------------------------------------------


def _central_06(c_A):
    """The central as D-RS-ADD237-06 had it (Entity List reading of (k)(8)(C), the US increment left at the status quo)."""
    out = {k: v for k, v in c_A.items() if not k.startswith("off:part:")}
    return out | {"off:part:rf_gen_d": True, "off:part:dom_etch": True, "off:part:dom_hbm_tsv": True} | {f"off:part:dom_{g}:US": True for g in LISTED}


def test_every_component_to_the_covered_toolmakers_is_cut(lib):
    """-15: AMEC and every PRC-headquartered toolmaker are covered (744.23(a)(4)); -16: the US increment too. No component is off in
    the central or the package; consid_in coincides; the TSV / bonding tools themselves are never switched off (-14)."""
    c, cin = ca(lib, "match_ndaa10323"), ca(lib, "match_ndaa10323_consid_in")
    for i in ("match_ndaa10323", "ndaa_fy27_final", "match_ndaa10323_consid_in", "match_ndaa10323_ca", "match_ndaa10323_standdown"):
        x = ca(lib, i)
        assert not any(k.startswith("off:part:") for k in x), i
        assert not any(k in x for k in ("off:tool:hbm_tsv", "off:tool:hbm_bond", "off:tool:etch", "off:tool:litho")), i
    assert {k: v for k, v in c.items()} == {k: v for k, v in cin.items()}


def test_covered_toolmakers_cut_orders_capacity_in_both_engines(lib):
    """Per draw and quarter: the new central <= the -06 central <= the FIX237 central (the list wholly out); the batch engine agrees
    with the per-draw one bit for bit."""
    from model import bchina

    mi = pr.inputs(lib.get("match_ndaa10323"))
    new = dict(mi.c_A)
    c06 = _central_06(new)
    old = {k: v for k, v in c06.items() if not (k.startswith("off:part:dom_") and k.endswith(":US"))}
    old.update({f"off:part:dom_{g}": True for g in LISTED} | {"off:part:esc_d": True})
    c, grid, P, runs = _runs([old, c06, new], mi.cfg_model)
    for s_old, s_06, s_new in runs:
        o, m, n_ = (np.asarray(s["C"]) for s in (s_old, s_06, s_new))
        assert np.all(m <= o * (1 + 1e-12)) and np.all(n_ <= m * (1 + 1e-12))
        assert not np.allclose(n_, m)  # the -15 / -16 cuts bite
    base = bchina.simulate(P, c, grid)
    b = bchina.simulate(P, c, grid, new, base=base)
    for k, (_, _, s_new) in enumerate(runs):
        assert np.array_equal(np.asarray(b["C"])[k], np.asarray(s_new["C"]))


def test_grid_batch_derived_reads_the_final_text_rows(lib):
    """-07b: bseries.derived (the grid's batch rows) resolves the final text's fold ceilings as core.fold_text_rows does."""
    import grid.build as gb
    from model import bseries

    cfg, table, _, _ = _setup()
    mi = pr.inputs(lib.get("match_ndaa10323"))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    assert c["model"]["fold_ceiling"] == "text" and c["model"]["bill_text"] == "NDAA10323"
    P = gb.batch_P(table, c, 5, 8)
    Pd = bseries.derived(P, c)
    for row, name in (
        ("fold.relief_goods", "ndaa10323.fold_relief_goods"),
        ("fold.relief_service", "ndaa10323.fold_relief_service"),
        ("fold.cert_extra_q", "ndaa10323.fold_cert_extra_q"),
    ):
        assert np.array_equal(np.asarray(Pd[row]), np.asarray(P[name])), row


# --- D-RS-ADD237-07: the final text's own rows -----------------------------------------------------------------------------------


def _forbidden(k) -> bool:
    return any(t in k for t in FORBIDDEN) or k.startswith(FORBIDDEN_PREFIX)


def _record(entry, lib, n=1):
    import grid.build as gb
    from model import batch, china

    cfg, table, grid, _ = _setup()
    mi = pr.inputs(lib.get(entry))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    seen: set[str] = set()

    class Recorded(dict):
        def __getitem__(self, k):
            seen.add(k)
            return dict.__getitem__(self, k)

        def get(self, k, d=None):
            seen.add(k)
            return dict.get(self, k, d)

        def __contains__(self, k):
            seen.add(k)
            return dict.__contains__(self, k)

        def copy(self):
            return Recorded(self)

    P = gb.batch_P(table, c, 5, n)
    for k in range(n):
        p = batch.draw(P, k)
        base = china.simulate(Recorded(p), c, grid)
        china.simulate(Recorded(p), c, grid, dict(mi.c_A), base=base)
    return c, seen


@pytest.mark.parametrize("entry", FAMILY)
def test_final_text_reads_no_july_or_s4281_row(lib, entry):
    c, seen = _record(entry, lib)
    assert c["model"]["bill_text"] == "NDAA10323"
    bad = sorted(k for k in seen if isinstance(k, str) and _forbidden(k))
    assert not bad, bad
    assert "fold.q_fast_share.NDAA10323" in seen  # the positive control: its own rows are read
    assert {f"reach.cb.{x}.NDAA10323" for x in ("us_firm", "ally_home", "ally_china_sub", "third_party")} <= seen


def test_old_entries_still_read_the_july_rows(lib):
    _, seen = _record("match_ndaa6040", lib)
    assert "fold.q_fast_share.SA6691" in seen and "reach.cb.us_firm.SA6691" in seen
    assert not any("NDAA10323" in k for k in seen if isinstance(k, str))


def test_text_rows_resolve_and_reach_twins_draw_equal(lib):
    """core.fold_text_rows: the final text's fold ceilings are its ndaa10323.fold_* rows; other texts resolve as before. The (c)(2)(A)
    reach cells are drawn at the SA 6691 cells' quantile with the same ranges: equal draw for draw."""
    import grid.build as gb
    from model import core

    rows = dict(core.fold_text_rows("NDAA10323", lambda k: True))
    assert rows == {
        "fold.relief_goods": "ndaa10323.fold_relief_goods",
        "fold.relief_service": "ndaa10323.fold_relief_service",
        "fold.cert_extra_q": "ndaa10323.fold_cert_extra_q",
    }
    for t in ("S4281", "SA6691"):
        got = dict(core.fold_text_rows(t, lambda k: k == f"fold.prob.{t}"))
        assert got == {
            "fold.relief_goods": f"fold.relief_goods.{t}",
            "fold.relief_service": f"fold.relief_service.{t}",
            "concession.relief_goods": f"concession.relief_goods.{t}",
            "fold.prob": f"fold.prob.{t}",
        }
    cfg, table, _, _ = _setup()
    mi = pr.inputs(lib.get("match_ndaa10323"))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    P = gb.batch_P(table, c, 7, 64)
    for x in ("us_firm", "ally_home", "ally_china_sub", "third_party"):
        a, b = f"reach.cb.{x}.NDAA10323", f"reach.cb.{x}.SA6691"
        assert tuple(table.loc[a, ["value_low", "value_central", "value_high"]]) == tuple(table.loc[b, ["value_low", "value_central", "value_high"]])
        assert np.array_equal(np.asarray(P[a]), np.asarray(P[b])), x
    assert float(table.loc["fold.q_fast_share.NDAA10323", "value_central"]) == 0.5  # D-RS-ADD237-17 (was 0.6)


def test_r_component_refused_under_the_final_text():
    from model import reach

    cfg = dict(CFG, model=dict(CFG["model"], bill_text="NDAA10323", service_reach="q8", bis_response="R-component"))
    with pytest.raises(ValueError, match="R-component"):
        reach.check(cfg, {})


# --- D-RS-ADD237-09: allies harmonized ((b)(2)(A)), a named state ------------------------------------------------------------------


def test_harmonized_state_keys_after_cert(lib):
    """C-A on every ally: no US jurisdiction (imposed, cert_fixed gone), the ally's own controls from the US cut (lag 0, which C-A
    leaves as written: ally.cert_q is not read), the mirror rows (ca_layer inherited), servicing case by case (service_cbc inherited)."""
    from model import cert

    mi, base = pr.inputs(lib.get("match_ndaa10323_ca")), pr.inputs(lib.get("match_ndaa10323"))
    assert mi.cfg_model == base.cfg_model and mi.cfg_model["ca_layer"] == "mirror"
    c = dict(CFG, model=dict(CFG["model"], **mi.cfg_model))
    a = cert.apply(dict(mi.c_A), c)
    assert "cert_fixed" not in a and a["cert_scenario"] == "C-A"
    for L in ALLIES:
        assert cert.scenario_of(c, L, a) == "C-A"
        assert f"imposed:{L}" not in a and a[f"lag:{L}"] == 0
        assert not any(k.startswith(("impose_q", "deadline_q", "reimpose_")) and k.endswith(f":{L}") for k in a)
        assert a[f"service_cbc:{L}"] == "ndaa10323.service_denial"
        assert a[f"leak:{L}"] == base.c_A[f"leak:{L}"]  # the mirror rows, not C-A's own
    assert "ally.cert_q" not in " ".join(str(v) for v in a.values())
    assert a["lag:JPX"] == 0 and a["JPX"] == 1  # the JP companion follows JP (cert.follow), certified alike
    strip = {"cert_fixed", "cert_scenario"} | {f"{p}:{L}" for p in ("imposed", "lag") for L in ALLIES}
    a = {k: v for k, v in a.items() if not (k == "JPX" or k.endswith(":JPX"))}
    assert {k: v for k, v in a.items() if k not in strip} == {k: v for k, v in mi.c_A.items() if k not in strip}
    assert {k: v for k, v in mi.c_A.items() if k not in strip} == {k: v for k, v in base.c_A.items() if k not in strip}


def test_harmonized_state_runs_and_differs_from_the_central(lib):
    mi = pr.inputs(lib.get("match_ndaa10323_ca"))
    _, _, _, runs = _runs([ca(lib, "match_ndaa10323"), dict(mi.c_A)], mi.cfg_model)
    assert any(not np.allclose(np.asarray(a["C"]), np.asarray(b["C"])) for a, b in runs)


def test_harmonized_state_in_the_plan(lib):
    import grid.build as gb

    P = gb.plan(lib, pr.lead_cfg())
    combos = {c["combo"]: c for c in P["core"]}
    assert combos["match_ndaa10323_ca"]["retal"] == "R0"
    assert combos["match_ndaa10323_ca+retal_tc"]["retal"] == "retal_tc"
    assert gb.trigger_retal(lib, "match_ndaa10323_ca") == "retal_tc"
