"""D-RS-P1NDAA-01..04: FY27 NDAA Sec. 10323 (MATCH, final House text of 8 Dec 2026) as new library entries.

Pins what the entries hit and when: the calendar from the pre-registered enactment state against the engines' cut row, DUV immersion
in and dry DUV inert, the allied extension (the C-B route, lag = the one-time waiver), the consideration-list and scope states, the
stand-down (servicing only) and the fold route, the sunset beyond 2030, the grid plan and export options, and that the old
entries (text_sa6691, match_ndaa6040*, their bases) are byte-unchanged."""

from __future__ import annotations

import datetime as dt
import hashlib

import pytest
import yaml

from library import default_context, validate_file
from pipeline.restructure import policy_run as pr

CFG = yaml.safe_load((pr.ROOT / "configs/toy.yaml").read_text())
NEW = (
    "text_ndaa10323",
    "match_ndaa10323",
    "match_ndaa10323_narrow",
    "match_ndaa10323_consid_in",
    "match_ndaa10323_standdown",
    "match_ndaa10323_fold",
    "match_ndaa10323_lapse",
    "match_ndaa10323_svcpod",
)
# D-RS-FIX237-03: the (a)(3) consideration list is OUT at the central (the components to Chinese toolmakers); consid_in is the state
# D-RS-ADD237-15 / -16: every PRC-headquartered toolmaker is a (k)(8)(C) covered facility (EAR 744.23(a)(4), an end-use control), so
# (c)(1)(C) / (c)(2)(B)(iii) prohibit every component to them, US and allied: the central keeps no component off (it equals consid_in)
CONSID: set = set()
CAP = __import__("pathlib").Path(__file__).resolve().parents[1] / "validation/restructure/cap237/captures_2026-12-09"
ALLIES = ("NL", "JP", "KR", "SG")
Q_DAYS = 91.3125
Q0 = dt.date(2027, 1, 1)  # the model's quarter 0 (2027Q1); scenario.cut_start_q is quarters after it
# sha256 of the old entries at integration 51089fc7 (history: never edited)
OLD_SHA = {
    "text_sa6691": "bcf3ea4cbcd0869d7867432440811f2576521fc439a1309f9d26e39788c3a503",
    "match_ndaa6040": "770b4a64b9119da00d6d75867cc28ed776765390b179284b2ccf5a06262b1107",
    "match_ndaa6040_text": "da9c0e43b794532469945a29801573f9c2f88ec1dac21308234424b98e75daa1",
    "match_ndaa6040_text_measures": "7a813867b033403bfce93469a95bb5ffdd95250bca8f860249d73133cd93f1f6",
    "match_ndaa6040_all_measures": "a286cf8aef4f2c20731c41d74888d36c7c0d99b71914b9d3c5771b919f91a17a",
    "match_s4281": "ec3d6261675ab33937f4b6234a9f3e6a139eca458ff4cb49e2dde98d0fd9dd11",
    "match_fold": "2c76aa6e3ce23c2a6ae6c545ccf2bf671a5203a840f8221f4c165c485d4f3e90",
    "text_s4281": "d23046baaa2478600d807276ace312958b28cdf488ff50c1c5a5a890f21f0bb2",
}


@pytest.fixture(scope="module")
def lib():
    return pr.library()


@pytest.fixture(scope="module")
def mt():
    return pr.module_table()


def row(mt, name, col="value_central"):
    return float(mt.loc[name, col])


def ca(lib, i):
    return pr.inputs(lib.get(i)).c_A


def cut_q(q: float) -> int:
    return int(round(q))  # core.Grid.cut_step: whole quarters


def date_of(q: float) -> dt.date:
    return Q0 + dt.timedelta(days=round(q * Q_DAYS))


# --- the files -------------------------------------------------------------------------------------------------------------------


def test_new_files_validate_and_are_labelled_by_final_section(lib):
    ctx = default_context(extra_rows=tuple(pr.module_table().index))
    for i in NEW:
        assert validate_file(lib.paths[i], ctx) == [], i
        e = lib.get(i)
        assert e["status"] == "example" and e["kind"] == "policy"
        assert "FY27 NDAA Sec. 10323" in e["label"], i
        assert not any(s in e["label"] for s in ("6040", "6691", "4281", "§")), i
        assert any(s.startswith(("D-RS-P1NDAA-", "D-RS-FIX237-")) for s in e["sources"]), i


@pytest.mark.parametrize("entry", sorted(OLD_SHA))
def test_old_entries_unchanged(entry):
    p = pr.ROOT / "library" / "policies" / f"{entry}.yaml"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == OLD_SHA[entry]


# --- when: the calendar from enactment ------------------------------------------------------------------------------------------


def test_enactment_state_and_statutory_dates(mt):
    lo, c, hi = (row(mt, "ndaa10323.enact_q", k) for k in ("value_low", "value_central", "value_high"))
    assert (date_of(lo), date_of(c), date_of(hi)) == (dt.date(2026, 12, 15), dt.date(2026, 12, 22), dt.date(2027, 1, 31))
    days = {"review_q": 90, "report_q": 120, "rule_q": 150, "reimpose_q": 60}  # (a)(1)/(a)(5), (d)(1), (b)(2)/(c)(1), (g)(2)
    for k, d in days.items():
        assert row(mt, f"ndaa10323.{k}") == pytest.approx(d / Q_DAYS, abs=1e-4), k
    assert row(mt, "ndaa10323.waiver_q", "value_high") == pytest.approx(90 / Q_DAYS, abs=1e-4)  # (c)(3): <= 90 days, one time
    assert row(mt, "ndaa10323.waiver_q") == 0 and row(mt, "ndaa10323.waiver_q", "value_low") == 0
    assert date_of(c + row(mt, "ndaa10323.review_q")) == dt.date(2027, 3, 22)
    assert date_of(c + row(mt, "ndaa10323.rule_q")) == dt.date(2027, 5, 21)


def test_us_rules_date_is_the_engines_cut_row(mt):
    """Enactment + 150 days, rounded as the engines round scenario.cut_start_q: 2027Q3 at the central, the row's own central;
    every enactment state, with or without the full waiver, inside the row's range."""
    from model import core

    t = core.load_params(pr.ROOT / CFG["params_dir"])
    lo_r, c_r, hi_r = (float(t.loc["scenario.cut_start_q", k]) for k in ("value_low", "value_central", "value_high"))
    rule = row(mt, "ndaa10323.rule_q")
    enact = {k: row(mt, "ndaa10323.enact_q", k) for k in ("value_low", "value_central", "value_high")}
    assert cut_q(enact["value_central"] + rule) == cut_q(c_r) == 2  # 2027Q3
    assert cut_q(enact["value_low"] + rule) == 1 and cut_q(enact["value_high"] + rule) == 2
    w = row(mt, "ndaa10323.waiver_q", "value_high")
    assert cut_q(enact["value_central"] + rule + w) == 3  # the waiver used in full: 2027Q4
    for e in enact.values():
        for x in (0.0, w):
            assert lo_r <= e + rule + x <= hi_r


def test_sunset_beyond_2030(lib, mt):
    """(j)(1): five years after enactment, beyond 2030 in every enactment state; central entry no lapse ((j)(2)), the lapse state
    lapses at scenario.sunset_q after the cut, also after 2030 at the row's low with the earliest cut."""
    from model import core

    t = core.load_params(pr.ROOT / CFG["params_dir"])
    for k in ("value_low", "value_central", "value_high"):
        assert date_of(row(mt, "ndaa10323.enact_q", k) + row(mt, "ndaa10323.sunset_q")) > dt.date(2030, 12, 31)
    assert ca(lib, "match_ndaa10323")["sunset"] is False and ca(lib, "text_ndaa10323")["sunset"] is False
    assert ca(lib, "match_ndaa10323_lapse")["sunset"] is True
    earliest = cut_q(row(mt, "ndaa10323.enact_q", "value_low") + row(mt, "ndaa10323.rule_q"))
    assert earliest + float(t.loc["scenario.sunset_q", "value_low"]) > 15  # quarter 16 = 2031Q1


# --- what: scope ------------------------------------------------------------------------------------------------------------------


def _items(lever):
    import grid.build as gb
    from model import scenarios

    cfg, table, _, _ = gb.setup()
    p = {}
    for k, r in table.iterrows():
        try:
            p[k] = float(r.value_central)
        except ValueError:
            p[k] = r.value_central
    return [k for k, _ in scenarios.lever_items(p, cfg, lever)]


def test_duv_immersion_in_dry_duv_inert(lib):
    c = ca(lib, "match_ndaa10323")
    assert c["NL"] == 1 and "tool:litho" in _items("NL")  # the litho group: ASML immersion scanners on the NL lever
    assert {k for k in c if k.startswith("off:")} == CONSID  # central: every group in; only the (a)(3) components out
    items = [i for L in ("US", "NL", "JP", "JPX", "KR", "SG") for i in _items(L)]
    assert not any("dry" in i for i in items)  # (a)(2)(B): no dry-DUV group or part exists to exclude
    from model import core

    t = core.load_params(pr.ROOT / CFG["params_dir"])
    assert "immersion" in t.loc["litho.N_W0", "note"]


def test_named_scope_states(lib):
    base = ca(lib, "match_ndaa10323")
    narrow, cin = ca(lib, "match_ndaa10323_narrow"), ca(lib, "match_ndaa10323_consid_in")
    assert {k for k in narrow if k not in base} == {"off:tool:track", "off:tool:hbm_thin", "off:tool:hbm_metro"}
    assert {k for k in base if k not in cin} == CONSID and {k for k in cin if k not in base} == set()  # consid_in: the list cut
    assert not (pr.ROOT / "library" / "policies" / "match_ndaa10323_consid_out.yaml").exists()  # = the central now
    for c in (base, narrow, cin):  # (a)(2)(A)(ii): DUVi, etch, TSV and bonders are never switched off
        assert not any(k in c for k in ("off:tool:litho", "off:tool:etch", "off:tool:hbm_tsv", "off:tool:hbm_bond"))
    for k in CONSID:  # each key names a real lever item (so it is not inert by a typo)
        assert any(i == k[4:] or i.startswith(k[4:] + ":") for L in ("US", "JP") for i in _items(L)), k


# --- who and how: the allied extension -----------------------------------------------------------------------------------------


def test_allied_extension_is_the_cb_route_at_the_waiver_date(lib):
    """(b)(2)(B), (c)(2): the C-B route on every ally, as C-B-fast writes it for match_ndaa6040, except the rule date (the
    one-time waiver, not cert.rule_q.fast.SA6691) and the cert_fixed key that hands the levers to the entry."""
    from model import cert

    new, old = pr.inputs(lib.get("match_ndaa10323")), pr.inputs(lib.get("match_ndaa6040"))
    # the same flags but the row family: the final text's own rows (D-RS-ADD237-07), the July text's for the old entry
    assert new.cfg_model["bill_text"] == "NDAA10323" and old.cfg_model["bill_text"] == "SA6691"
    assert {k: v for k, v in new.cfg_model.items() if k != "bill_text"} == {k: v for k, v in old.cfg_model.items() if k != "bill_text"}
    cfg = dict(CFG, model=dict(CFG["model"], **new.cfg_model))
    cfg_old = dict(CFG, model=dict(CFG["model"], **old.cfg_model))  # each entry under its own text's rows
    a, b = cert.apply(dict(new.c_A), cfg), cert.apply(dict(old.c_A), cfg_old)
    levers = (*ALLIES, "JPX")
    for L in levers:
        assert a[f"imposed:{L}"] is True and b[f"imposed:{L}"] is True
        assert a[f"lag:{L}"] == "ndaa10323.waiver_q" and b[f"lag:{L}"] == "cert.rule_q.fast.SA6691+t.apa_overlay.SA6691"
        assert f"impose_q:{L}" not in a and f"deadline_q:{L}" not in a
    # besides the lags: the servicing rows (D-RS-FIX237-02), the consideration list out (-03), the covered-rows guard (-04) and the
    # covered-facility tier (D-RS-K8A237-03)
    own = lambda k: (
        k in ("cert_fixed", "covered_rows", "covered_tier", "service:US") or k in CONSID or k.startswith("service_cbc:") or k in {f"lag:{L}" for L in levers}
    )
    strip = lambda d: {k: v for k, v in d.items() if not own(k)}
    assert strip(a) == strip(b)
    assert b["service:US"] == 1.0 and "lag:US" not in a  # the US layer at the cut (enactment + 150 days)
    assert a["service:US"] == "ndaa10323.service_denial"  # (k)(7): a servicing licence, no presumption of denial
    for L in ALLIES:
        assert a[f"service_cbc:{L}"] == "ndaa10323.service_denial" and f"service_cbc:{L}" not in b
    assert "covered_rows" not in a and "covered_rows" not in b  # guard removed: rows re-derived (D-RS-K8A237-01)
    assert a["covered_tier"] == "prohibit" and "covered_tier" not in b  # (c)(1)(C) / (c)(2)(B)(iii) tier (D-RS-K8A237-03)


def test_text_family_entry(lib):
    c = ca(lib, "text_ndaa10323")
    for L in ("US", "NL", "JP"):
        assert c[L] == 1 and c[f"service:{L}"] == "ndaa10323.service_denial"  # (k)(7): servicing licensed, no presumption
    assert c["lag:NL"] == c["lag:JP"] == "ndaa10323.waiver_q"


# --- exits -----------------------------------------------------------------------------------------------------------------------


def test_standdown_is_servicing_only_with_preregistered_odds(lib, mt):
    c, base = ca(lib, "match_ndaa10323_standdown"), ca(lib, "match_ndaa10323")
    for L in ALLIES:
        assert c[f"ease_goods:{L}"] == 0  # (g)(1) reaches servicing only
        assert c[f"ease_service:{L}"] == "ndaa10323.standdown_relief"
        assert c[f"ease_u:{L}"] == "ndaa10323.standdown_u"
        assert c[f"ease_prob:{L}"] == f"ndaa10323.standdown_prob.{'KR' if L == 'SG' else L}"
        assert c[f"ease_q:{L}"] == "ndaa10323.waiver_q+ndaa10323.standdown_q"
    assert not any(k.startswith(("ease_", "relief")) and k.endswith(":US") for k in c)
    assert {k: v for k, v in c.items() if not k.startswith("ease_")} == base
    for L in ("NL", "JP", "KR"):
        assert 0 < row(mt, f"ndaa10323.standdown_prob.{L}") < 1


def test_fold_route_uses_the_fold_library(lib):
    import grid.build as gb

    c, fold, s = ca(lib, "match_ndaa10323_fold"), ca(lib, "match_fold"), ca(lib, "match_s4281")
    fold_keys = {k: v for k, v in fold.items() if k not in s or s[k] != v}
    # D-RS-FIX237-04: the final text's ceilings, not the July .SA6691 rows that fold.* resolves to under bill_text SA6691
    final = {
        "relief:goods": "ndaa10323.fold_relief_goods",
        "relief:service": "ndaa10323.fold_relief_service",
        **{f"cert_extra:{L}": "ndaa10323.fold_cert_extra_q" for L in ALLIES},
    }
    for k, v in fold_keys.items():
        assert c[k] == final.get(k, v), k
    assert set(final) <= set(fold_keys)
    mt = pr.module_table()
    r3 = lambda n: tuple(float(mt.loc[n, x]) for x in ("value_low", "value_central", "value_high"))
    assert r3("ndaa10323.fold_relief_goods") == (0.05, 0.3, 0.7)
    assert r3("ndaa10323.fold_relief_service") == (0.25, 0.6, 0.95)
    assert r3("ndaa10323.fold_cert_extra_q") == (0, pytest.approx(90 / Q_DAYS, abs=1e-4), pytest.approx(90 / Q_DAYS, abs=1e-4))
    assert gb.trigger_retal(lib, "match_ndaa10323_fold") == "retal_tcf"
    assert gb.trigger_retal(lib, "match_ndaa10323") == "retal_tc"
    assert 0 <= float(pr.module_table().loc["ndaa10323.roc_prob", "value_central"]) <= 0.15


# --- the grid ----------------------------------------------------------------------------------------------------------------------


def test_plan_builds_the_entry_alone_and_paired_and_exports_name_it(lib):
    import grid.build as gb

    cfg = pr.lead_cfg()
    P = gb.plan(lib, cfg)
    combos = {c["combo"]: c for c in P["core"]}
    assert combos["match_ndaa10323"]["retal"] == "R0"
    assert combos["match_ndaa10323+retal_tc"]["retal"] == "retal_tc"
    assert "match_ndaa10323_fold+retal_tcf" in combos and "text_ndaa10323+retal_tc" in combos
    assert gb.export_realloc_pairs("match_ndaa10323+retal_tc", lib) == (("match_ndaa10323", "retal_tc"),)
    P2 = gb.plan(lib, cfg, extra_realloc=gb.export_realloc_pairs("match_ndaa10323+retal_tc", lib))
    extra = {c["combo"] for c in P2["core"]} - set(combos)
    assert extra and all(x.startswith("match_ndaa10323+retal_tc+realloc_") for x in extra)
    assert "match_ndaa10323+retal_tc" in gb.export_combo_list("match_ndaa10323+retal_tc")


# --- FIX237 (D-RS-FIX237-02..04): servicing, the svcpod state, the covered-rows guard -------------------------------------------


def _flat_text():
    import re

    f = CAP / "sections_10301_10323_pagetagged.txt"
    if not f.exists():
        pytest.skip("House text capture not on this machine")
    return re.sub(r"[\s\-]+", "", re.sub(r"\[\[PAGE \d+\]\]", " ", f.read_text()))


def test_text_puts_the_presumption_on_transfers_not_servicing():
    """(k)(7), pp. 3885-3886: the presumption of denial attaches to export / reexport / transfer; servicing is a bare licence; the
    pins below change because the text says so (D-RS-FIX237-02: a correction, not a weakening)."""
    t = _flat_text()
    k7 = (
        "a licensing requirement, subject to a presumption of denial, for the export, reexport, or in-country transfer of the item "
        "to or in a country of concern, and a licensing requirement for the servicing of the item"
    )
    import re

    norm = lambda x: re.sub(r"[\s\-]+", "", x)
    assert norm(k7) in t
    assert norm("presumption of denial for the servicing") not in t and norm("presumption of denial, for the servicing") not in t
    assert norm("does not include the replacement of key chokepoint semiconductor manufacturing equipment") in t  # (k)(12)(B)
    assert norm("restricted by United States end-user or end-use controls as of October 1, 2026") in t  # (k)(8)(B) only
    assert t.count(norm("as of October 1, 2026")) == 1


def test_servicing_row_and_the_svcpod_state(lib):
    mt = pr.module_table()
    assert tuple(float(mt.loc["ndaa10323.service_denial", x]) for x in ("value_low", "value_central", "value_high")) == (0.1, 0.5, 1)
    base, pod = ca(lib, "match_ndaa10323"), ca(lib, "match_ndaa10323_svcpod")
    assert pod["service:US"] == 1.0 and not any(k.startswith("service_cbc:") for k in pod)
    assert {k: v for k, v in pod.items() if k != "service:US"} == {k: v for k, v in base.items() if k != "service:US" and not k.startswith("service_cbc:")}


def _engine_run(entry, model=None, n=2, seed=5):
    import grid.build as gb
    from model import batch, china

    cfg, table, grid, _ = gb.setup()
    mi = pr.inputs(pr.library().get(entry))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model, **(model or {})})
    P = gb.batch_P(table, c, seed, n)
    out = []
    for k in range(n):
        p = batch.draw(P, k)
        base = china.simulate(p, c, grid)
        out.append((p, base, china.simulate(p, c, grid, dict(mi.c_A), base=base)))
    return c, grid, P, mi, out


def test_case_by_case_servicing_cuts_less_than_the_presumption():
    """service_cbc (model/china.py): the allies' reached servicing times the case-by-case row; the svcpod state (the old central) cuts
    at least as much in every draw and quarter; the batch twin agrees with the per-draw engine on the new key."""
    import numpy as np
    from model import bchina

    c, grid, P, mi, runs = _engine_run("match_ndaa10323")
    _, _, _, mi_pod, pods = _engine_run("match_ndaa10323_svcpod")
    for (p, base, s), (_, _, sp) in zip(runs, pods):
        out, pod = np.asarray(s["C"]), np.asarray(sp["C"])  # China's capacity: the presumption leaves no more of it
        assert np.all(pod <= out * (1 + 1e-12)) and not np.allclose(pod, out)
    base = bchina.simulate(P, c, grid)
    b = bchina.simulate(P, c, grid, dict(mi.c_A), base=base)
    for k, (p, _, s) in enumerate(runs):
        assert np.array_equal(np.asarray(b["C"])[k], np.asarray(s["C"]))  # bit for bit, as tests/test_batch_china.py


@pytest.mark.parametrize("flag,setting", [("service_scope", "facility"), ("service_scope", "facility_named"), ("resist_reach", "facility")])
def test_family_runs_the_k8_covered_facility_rows(lib, flag, setting):
    """D-RS-K8A237-01 (supersedes D-RS-FIX237-04's refusal): covered_share.<g>.NDAA10323 is derived from (k)(8), so the family (and
    the package) carries no covered_rows guard and accepts the settings that read it; the guard itself still refuses for any entry
    that sets it, in both engines."""
    from model import china

    for i in ("match_ndaa10323", "text_ndaa10323", "match_ndaa10323_fold", "ndaa_fy27_final"):
        c_A = ca(lib, i)
        assert "covered_rows" not in c_A, i
        china.covered_rows_guard(dict(CFG, model=dict(CFG["model"], **{flag: setting})), c_A)
    with pytest.raises(ValueError, match="covered_rows"):
        china.covered_rows_guard(dict(CFG, model=dict(CFG["model"], **{flag: setting})), {"covered_rows": "fleet_only"})
    assert "covered_rows" not in ca(lib, "match_ndaa6040") and "covered_rows" not in ca(lib, "match_s4281")
    import inspect
    from model import bchina

    assert "covered_rows_guard(cfg, c_A)" in inspect.getsource(china.simulate)
    assert "covered_rows_guard(cfg, c_A)" in inspect.getsource(bchina.simulate)
