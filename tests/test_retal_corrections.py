"""The S6 corrections D325-D328 (filed at 76d6b3a; S6_CORRECTIONS_PREREG.md), their bars: the scoped rationing (no spill), TAI-dc,
the D326 routing, kint as the registered method with the old rule as registered_old, D328's TAI-n fix, each switch changing only what
it says, the orderings, the anchor bar, and the months side unchanged since the filing commit. Synthetic rows, and
40-draw runs on the real rows where a bar needs them (as the existing snapshot tests do)."""

import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from model.core import PARAM_COLUMNS
from pipeline.retal import decomp, dollar, params, stockout
from pipeline.retal.draws import central, draw
from tests.test_retal_invariants import HAND, _spec

ROOT = Path(__file__).resolve().parents[1]
FILING = "76d6b3abd61d365ab3a1880282a45fe4d284e429"  # D325-D328 filed (the months-side bar's reference)
IMPLEMENTED = "92c759b"  # the last commit implementing D325-D328 and D330


def _tab(rows: dict, notes: dict | None = None) -> pd.DataFrame:
    recs = []
    for k, v in rows.items():
        lo, c, hi = ("", repr(float(v)), "") if not isinstance(v, tuple) else tuple(repr(float(x)) for x in v)
        recs.append([k, "t", lo, c, hi, "u", "n", "", (notes or {}).get(k, "")])
    return pd.DataFrame(recs, columns=PARAM_COLUMNS).set_index("param")


# ------------------------------------------------------------------------------------------------------------ scoped rationing


def test_ration_scoped_never_spills():
    M = np.full((3, 5), 0.5, dtype=np.float32)
    users = {"a": np.full(3, 0.3), "b": np.full(3, 0.7)}
    out, outside = stockout.ration_scoped(M, users, np.full(3, 0.2), {"a"})
    assert np.allclose(out["a"], 0.5 * 0.2 / 0.3) and np.all(out["b"] == 0) and np.allclose(outside, 0)
    used = sum(users[j].reshape(-1, 1) * out[j] for j in users)
    assert np.allclose(used, 0.2 * 0.5)  # total missing use = n x M
    out2, outside2 = stockout.ration_scoped(M, users, np.full(3, 0.5), {"a"})
    assert np.allclose(out2["a"], 0.5) and np.allclose(outside2, 0.2)  # n beyond the set's use: not priced, not spilled
    full, _ = stockout.ration_scoped(M, users, np.ones(3), {"a", "b"})
    pro, _ = stockout.ration(M, users)
    assert all(np.allclose(full[j], pro[j]) for j in users)  # n = 1 over every user: the all-buyer cut


def test_named_rule_spill_vs_scoped():
    """D328: under the old named-first rule the excess of M over n spills onto everyone; under the scoped rule nothing does."""
    M = np.full((1, 4), 0.5, dtype=np.float32)
    users = {"n": np.array([0.1]), "o": np.array([0.9])}
    old, _ = stockout.ration(M, users, dict(n=np.array([0.1]), set={"n"}))
    new, _ = stockout.ration_scoped(M, users, np.array([0.1]), {"n"})
    assert np.allclose(old["n"], 1.0) and np.allclose(old["o"], (0.5 - 0.1) / 0.9)
    assert np.allclose(new["n"], 0.5) and np.all(new["o"] == 0)


# ------------------------------------------------------------------------------------------------------------ D325 TAI-dc (toy)

TWO_USERS = dict(
    HAND,
    **{
        "rc.enduse.gallium.us.io_334413": 0.5,
        "rc.enduse.gallium.us.io_336111": 0.5,
        "rc.go.us.336111": 52000.0,
        "rc.vago.us.336111": 0.25,
        "rc.upva.us.336111": 0.5,
        "rc.dc.share.gallium.us": 0.2,
        "rc.named.n.gallium.us": 0.2,
    },
)


def _toy_cases(sp, scoped=None, named=None):
    S = _spec(sp, ["gallium"])
    c = dict(S.cases)
    c["cases"] = {"H": dict(countries=["US"], instruments=["x"], cascade=0)}
    if scoped:
        c["extra_cases"] = {"Hdc": dict(countries=["US"], instruments=["x"], cascade=0, scoped="dc")}
    if named:
        c["cases"]["Hn"] = dict(countries=["US"], instruments=["x"], cascade=0, named="n")
        c["named_industries"] = {"n": {"BEA2017_detail": ["334413"]}}
    c["case_titles"] = {"H": "toy all-buyer", "Hdc": "toy targeted"}
    return replace(S, cases=c)


def test_tai_dc_cuts_only_ai_dc_buyers_and_never_exceeds_the_all_buyer_cut():
    sp = _toy_cases(params.spec(), scoped=True)
    P = central(_tab(TWO_USERS))
    allb = dollar.run("H", P, sp)
    dc = dollar.run("Hdc", P, sp)
    k_dc, k_car = ("US", "BEA2017_detail", "334413", "go"), ("US", "BEA2017_detail", "336111", "go")
    assert k_car not in dc.industry or np.all(dc.industry[k_car] == 0)  # 336111 is not an AI/DC buyer: nothing lost
    assert np.all(dc.industry[k_dc] <= allb.industry[k_dc] + 1e-12)
    # 334413 holds the whole AI/DC use 0.2 of its 0.5: w = 0.4, so it loses 0.4 of the all-buyer loss
    assert np.allclose(dc.industry[k_dc], 0.4 * allb.industry[k_dc], rtol=1e-5)
    assert np.all(dc.headline() <= allb.headline() + 1e-12)
    assert dollar.case_title(sp, "Hdc") == "toy targeted"
    nodc = dollar.run("Hdc", central(_tab({k: v for k, v in TWO_USERS.items() if k != "rc.dc.share.gallium.us"})), sp)
    assert not nodc.industry and any("rc.dc.share.gallium.us" in u["what"] for u in nodc.unpriced)


def test_tai_dc_with_every_user_scoped_and_n_one_is_the_all_buyer_cut():
    sp = _toy_cases(params.spec(), scoped=True)
    one = dict(TWO_USERS, **{"rc.dc.share.gallium.us": 1.0, "rc.enduse.gallium.us.io_336111": 0.0})
    one["rc.enduse.gallium.us.io_334413"] = 1.0
    P = central(_tab(one))
    a, b = dollar.run("H", P, sp), dollar.run("Hdc", P, sp)
    assert all(np.allclose(a.industry[k], b.industry[k]) for k in a.industry)


def test_d328_named_case_scoped_rule():
    sp = _toy_cases(params.spec(), named=True)
    P = central(_tab(TWO_USERS))
    k_car = ("US", "BEA2017_detail", "336111", "go")
    old = dollar.run("Hn", P, sp, dollar.Opts(named_rule="spill"))
    new = dollar.run("Hn", P, sp, dollar.Opts(named_rule="scoped"))
    assert np.any(old.industry[k_car] > 0)  # the rule before spilled onto the car maker
    assert k_car not in new.industry or np.all(new.industry[k_car] == 0)
    assert np.all(new.headline() <= old.headline() + 1e-12)
    h = dollar.run("H", P, sp, dollar.Opts(named_rule="scoped"))
    h0 = dollar.run("H", P, sp)
    assert all(np.array_equal(h.industry[k], h0.industry[k]) for k in h0.industry)  # no named case: the switch does nothing


# ------------------------------------------------------------------------------------------------------------ D326 routing (toy)

SHARED = "end-use share from the I-O row's direct use (D294, flagged 'I-O split'; SHARED_ROW: I-O row(s) 33441A also hold other goods)"


def test_d326_drops_service_users_of_a_shared_row_only():
    rows = dict(HAND, **{"rc.enduse.gallium.us.io_334413": 0.6, "rc.enduse.gallium.us.io_gslge": 0.3, "rc.go.us.gslge": 52000.0, "rc.vago.us.gslge": 0.5})
    notes = {"rc.enduse.gallium.us.io_334413": SHARED, "rc.enduse.gallium.us.io_gslge": SHARED}
    sp = _spec(params.spec(), ["gallium"])
    P = central(_tab(rows, notes))
    split = dollar.run("H", P, sp, dollar.Opts(services="split"))
    rec = dollar.run("H", P, sp, dollar.Opts(services="record"))
    kg = ("US", "BEA2017_detail", "GSLGE", "go")
    km = ("US", "BEA2017_detail", "334413", "go")
    assert np.any(split.industry[kg] > 0) and kg not in rec.industry
    assert np.array_equal(split.industry[km], rec.industry[km])  # the goods producer keeps its loss
    d = [u for u in rec.unpriced if "D326" in u["what"]]
    assert len(d) == 1 and d[0]["share_central"] == pytest.approx(0.3)
    plain = central(_tab(rows))  # no shared-row note: materials and own rows untouched
    a, b = dollar.run("H", plain, sp, dollar.Opts(services="split")), dollar.run("H", plain, sp, dollar.Opts(services="record"))
    assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)


def test_d326_keeps_the_services_the_record_names():
    svc = dollar._spec_lists()[1]
    assert "518200" in svc[("optics_module", "BEA2017_detail")] and "J61" in svc[("optics_module", "ICIO2023")]
    assert dollar.goods_producing("BEA2017_detail", "336111") and not dollar.goods_producing("BEA2017_detail", "GSLGE")
    assert dollar.goods_producing("ICIO2023", "C26") and not dollar.goods_producing("ICIO2023", "G")
    assert dollar.goods_producing("JP2020_basic", "321101") and not dollar.goods_producing("JP2020_basic", "611101")
    assert dollar.goods_producing("ICIO2023", "D") and not dollar.goods_producing("ICIO2023", "F")


# ------------------------------------------------------------------------------------------------------------ D327 labels


def test_d327_kint_is_the_default_and_registered_is_the_old_rule():
    import argparse  # noqa: F401

    assert dollar.METHOD_LABEL["registered"] == "registered_old" and "registered_old" in dollar.METHODS
    sp = _spec(params.spec(), ["gallium"])
    P = central(_tab(dict(HAND, **{"rc.kint.tau": 0.001})))
    a, b = dollar.run("H", P, sp, dollar.Opts(method="registered")), dollar.run("H", P, sp, dollar.Opts(method="registered_old"))
    assert all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)
    src = (ROOT / "pipeline" / "retal" / "dollar.py").read_text()
    assert 'default=["kint", "registered_old"]' in src and 'default=["new", "old"]' in src


# ------------------------------------------------------------------------------------------------------------ the real rows, 40 draws


@pytest.fixture(scope="module")
def real():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params")
    sp = params.spec()
    P = draw(params.headline_table(params.load(d)), n=40, seed=1)
    return sp, P


def _same(a, b):
    return a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)


def test_each_switch_changes_only_what_it_says(real):
    sp, P = real
    old = dollar.CORRECTIONS["old"]
    # D328 (named rule) leaves the cases without named buyers byte-identical
    for case in ("TCB", "TAI"):
        assert _same(dollar.run(case, P, sp, dollar.Opts(chunk=40, **old)), dollar.run(case, P, sp, dollar.Opts(chunk=40, **dict(old, named_rule="scoped"))))
    # D326 (routing) leaves a case of materials only byte-identical (TCB-72: Ga, Ge, Sb, graphite; no shared-row input)
    assert _same(dollar.run("TCB-72", P, sp, dollar.Opts(chunk=40, **old)), dollar.run("TCB-72", P, sp, dollar.Opts(chunk=40, **dict(old, services="record"))))
    # the old correction set is the rule before (both switches at their defaults)
    assert _same(dollar.run("TAI-n", P, sp, dollar.Opts(chunk=40)), dollar.run("TAI-n", P, sp, dollar.Opts(chunk=40, **old)))


def test_d326_never_raises_a_case_and_labels_what_it_drops(real):
    sp, P = real
    for case in ("TCB", "TAI"):
        a = dollar.run(case, P, sp, dollar.Opts(chunk=40, services="split"))
        b = dollar.run(case, P, sp, dollar.Opts(chunk=40, services="record"))
        assert np.all(b.headline() <= a.headline() * (1 + 1e-6) + 1e-9), case
        assert any("D326" in u["what"] for u in b.unpriced) and not any("D326" in u["what"] for u in a.unpriced)


def _three(real):
    sp, P = real
    new = dollar.CORRECTIONS["new"]
    return [dollar.run(c, P, sp, dollar.Opts(chunk=40, **new)).headline() for c in ("TAI", "TAI-n", "TAI-n-narrow")]


def test_d328_narrow_never_exceeds_named_cumulative_and_named_never_exceeds_tai(real):
    """The cumulative outputs (years 1, 2, 4, 6), draw by draw: TAI-n-narrow <= TAI-n <= TAI. Year 1's in-year column is cumulative
    year 1."""
    tai, n, nar = _three(real)
    Y = n.shape[1] // 2
    assert np.all(nar[:, Y:] <= n[:, Y:] * (1 + 1e-5) + 1e-9) and np.all(nar[:, :2] <= n[:, :2] * (1 + 1e-5) + 1e-9)
    assert np.all(n <= tai * (1 + 1e-5) + 1e-9)


def test_d330_narrow_never_exceeds_named_in_every_column(real):
    """D330: the strict bar, per draw, in every year, in-year and cumulative. Under the rule before D330
    (narrow_rule "renorm") it failed in a few in-year cells of years 4 and 6 (up to 1.21x in these 40 draws)."""
    tai, n, nar = _three(real)
    assert np.all(nar <= n * (1 + 1e-5) + 1e-9)


def test_d330_per_industry_and_the_old_rule_as_variant(real):
    sp, P = real
    new = dollar.CORRECTIONS["new"]
    a = dollar.run("TAI-n", P, sp, dollar.Opts(chunk=40, **new))
    b = dollar.run("TAI-n-narrow", P, sp, dollar.Opts(chunk=40, **new))
    nset = {(t, j) for t, js in sp.cases["named_industries"]["narrow"].items() for j in js}
    for k, v in b.industry.items():
        c, tbl, j, line = k
        if line == "va_direct":
            assert np.all(v <= a.industry.get(k, np.zeros_like(v)) * (1 + 1e-5) + 1e-9), k  # no industry loses more
    old = dollar.run("TAI-n-narrow", P, sp, dollar.Opts(chunk=40, **dict(new, narrow_rule="renorm")))
    assert not np.all(old.headline() <= a.headline() * (1 + 1e-5) + 1e-9)  # the variant reproduces the failure
    for case in ("TAI-n", "TCB", "TAI"):  # nothing else moves
        x = dollar.run(case, P, sp, dollar.Opts(chunk=40, **new))
        y = dollar.run(case, P, sp, dollar.Opts(chunk=40, **dict(new, narrow_rule="renorm")))
        assert _same(x, y), case
    _ = nset


def test_d330_subset_cap_on_a_toy_split():
    """Two named users; the subset names one: its share is capped by the parent's, so it loses no more than under the parent."""
    M = np.full((1, 3), 0.5, dtype=np.float32)
    users = {"a": np.array([0.1]), "b": np.array([0.4]), "o": np.array([0.5])}
    par, _ = stockout.ration_scoped(M, users, np.array([0.25]), {"a", "b"})  # w = 0.25 / 0.5 = 0.5
    ren, _ = stockout.ration_scoped(M, users, np.array([0.08]), {"a"})  # renorm: w = min(1, 0.8) = 0.8 > 0.5
    sub, out = stockout.ration_scoped(M, users, np.array([0.08]), {"a"}, dict(n=np.array([0.25]), set={"a", "b"}))
    assert np.allclose(par["a"], 0.25) and np.allclose(ren["a"], 0.4) and np.allclose(sub["a"], 0.25)
    assert np.all(sub["b"] == 0) and np.all(sub["o"] == 0) and np.allclose(out, 0.08 - 0.5 * 0.1)


def test_d325_tai_dc_bars_once_registered(real):
    sp, P = real
    if not any(k.startswith("rc.dc.share.") for k in P.centrals):
        pytest.skip("rc.dc.share rows not registered yet (S6/harvest_dc.csv)")
    new = dollar.CORRECTIONS["new"]
    tai = dollar.run("TAI", P, sp, dollar.Opts(chunk=40, **new))
    dc = dollar.run("TAI-dc", P, sp, dollar.Opts(chunk=40, **new))
    n = dollar.run("TAI-n", P, sp, dollar.Opts(chunk=40, **new))
    assert np.mean(dc.headline()) <= np.mean(tai.headline()) and np.mean(n.headline()) <= np.mean(dc.headline()) * (1 + 1e-6)
    dcset = dollar._spec_lists()[0]
    for (c, tbl, j, line), v in dc.industry.items():
        if line == "va_direct" and not tbl.startswith("capital:"):
            assert j in dcset.get(tbl, set()) or not np.any(v > 0), (c, j)  # nobody outside the AI/DC set loses


def test_d325_adds_a_case_without_changing_the_others(real, tmp_path):
    d = params.default_dir()
    cases = ["TCB-72", "TAI-own"]
    a, _, _ = dollar.compute(d, 8, 1, cases, chunk=8, methods=("kint",), version="v1", corrections=("new",))
    b, _, _ = dollar.compute(d, 8, 1, cases + ["TAI-dc"], chunk=8, methods=("kint",), version="v1", corrections=("new",))
    ra = a["dollar_by_country.csv"].splitlines()
    rb = [ln for ln in b["dollar_by_country.csv"].splitlines() if ",TAI-dc," not in ln]
    strip = lambda rows: [r.split(",", 2)[2] for r in rows]  # noqa: E731 - drop the stamp (it names the case list)
    assert strip(ra) == strip(rb)


# ------------------------------------------------------------------------------------------------------------ anchor bar, months side


def test_anchor_bar_lists_the_top_cells_above_5x():
    cells = pd.DataFrame(
        [
            dict(
                case="TAI",
                version="v1",
                method="kint",
                country="US",
                input=f"in{x}",
                industry=f"j{x}",
                industry_name="",
                va_bn_mean=float(20 - x),
                share_of_case=0.05,
                k=0.5,
                shortfall_share=0.4,
                use_share=0.1,
                ai_dc_industry=False,
                industry_va_bn=50.0,
            )
            for x in range(15)
        ]
    )
    out = decomp.flag_cells(cells, dict(multiple=7.5))
    assert len(out) == 10 and list(out.va_bn_mean) == sorted(out.va_bn_mean, reverse=True)
    assert out.justification.str.startswith("UNEXPLAINED").all() and (out.anchor_multiple == 7.5).all()
    assert decomp.flag_cells(cells, dict(multiple=4.9)).empty and decomp.flag_cells(cells, dict(multiple=float("nan"))).empty


def test_months_side_unchanged_since_the_filing_commit():
    """D325-D328 (and D330) touch the dollar step only: no file under model/ or configs/ changed between their filing commit and the
    last commit implementing them (92c759b, D330). Later months-side changes are their own pre-registered deviations (D333) and are
    checked by their own bars, so the comparison ends at the corrections' last commit rather than the working tree."""
    for c in (FILING, IMPLEMENTED):
        r = subprocess.run(["git", "cat-file", "-e", c], cwd=ROOT, capture_output=True)
        if r.returncode != 0:
            pytest.skip("the filing or implementing commit is not in this clone")
    d = subprocess.run(["git", "diff", "--name-only", FILING, IMPLEMENTED, "--", "model", "configs"], cwd=ROOT, capture_output=True, text=True)
    assert d.returncode == 0 and d.stdout.strip() == "", d.stdout
