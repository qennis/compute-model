"""K8A237: FY27 NDAA Sec. 10323(k)(8) covered facilities re-derived as
covered_share.<g>.NDAA10323 (D-RS-K8A237-01); the fleet_only guard is gone for the family; the central stays on the fleet scope
(D-RS-K8A237-02)."""

from __future__ import annotations

import numpy as np
import pytest

from pipeline.restructure import policy_run as pr
from tests.test_ndaa10323_add237 import FAMILY, _forbidden, _setup

ROWS = {
    "litho.covered_share.NDAA10323": (0.3, 0.7, 0.9),
    "track.covered_share.NDAA10323": (0.3, 0.7, 0.95),
    "etch.covered_share.NDAA10323": (0.45, 0.85, 0.95),
    "default.group.covered_share.NDAA10323": (0.5, 0.75, 1.0),
}
SETTINGS = ({"service_scope": "facility"}, {"service_scope": "facility_named"}, {"resist_reach": "facility"})


@pytest.fixture(scope="module")
def lib():
    return pr.library()


def test_rows_exist_and_load():
    import grid.build as gb

    cfg, table, _, _ = _setup()
    for k, v in ROWS.items():
        assert tuple(float(x) for x in table.loc[k, ["value_low", "value_central", "value_high"]]) == v, k
    P = gb.batch_P(table, cfg, 3, 16)
    for k, (lo, _, hi) in ROWS.items():
        x = np.asarray(P[k])
        assert np.all((x >= lo - 1e-12) & (x <= hi + 1e-12)) and np.ptp(x) > 0, k


def test_guard_gone_for_the_family(lib):
    for i in FAMILY:
        assert "covered_rows" not in pr.inputs(lib.get(i)).c_A, i


def _record(entry, lib, flags):
    """Every row the per-draw engine reads for entry under its own flags plus `flags` (as test_ndaa10323_add237._record)."""
    import grid.build as gb
    from model import batch, china

    cfg, table, grid, _ = _setup()
    mi = pr.inputs(lib.get(entry))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model, **flags})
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

    p = batch.draw(gb.batch_P(table, c, 5, 1), 0)
    base = china.simulate(Recorded(p), c, grid)
    china.simulate(Recorded(p), c, grid, dict(mi.c_A), base=base)
    return seen


@pytest.mark.parametrize("entry", ("match_ndaa10323", "text_ndaa10323", "ndaa_fy27_final"))
@pytest.mark.parametrize("flags", SETTINGS, ids=lambda f: "-".join(f"{k}={v}" for k, v in f.items()))
def test_facility_settings_read_the_k8_rows_and_no_july_row(lib, entry, flags):
    """The no-July/S4281-row walk (D-RS-ADD237-07) extended to the facility settings: the (k)(8) rows are read, no SA6691 / S4281 row."""
    seen = _record(entry, lib, flags)
    bad = sorted(k for k in seen if isinstance(k, str) and _forbidden(k))
    assert not bad, bad
    if flags != {"service_scope": "facility_named"}:  # facility_named: litho is countrywide, its row unread
        assert "litho.covered_share.NDAA10323" in seen
    if "service_scope" in flags:
        assert {"etch.covered_share.NDAA10323", "track.covered_share.NDAA10323", "default.group.covered_share.NDAA10323"} <= seen


@pytest.mark.parametrize("flags", SETTINGS[::2], ids=("service_scope=facility", "resist_reach=facility"))
def test_facility_scope_cuts_less_than_fleet(lib, flags):
    """In this model the facility settings scale the cut by the covered share (< 1): China's capacity under match_ndaa10323 is at
    least the fleet run's at the horizon's end in every draw (to 1e-5), never more than 0.1% below it summed over the horizon nor 0.5%
    in any quarter (the parts-stock timing moves a few quarters: measured after the ADD237 merge, with the components to the domestic
    toolmakers cut, 0.044% and 0.29%; before it 0 and 0.04%), and differs from it (D-RS-K8A237-02). Run on the entry without the
    covered_tier key, as D-RS-K8A237-02 ruled (that property is of the scope flags alone); with the key, test_facility_scope_with_tier."""
    import grid.build as gb
    from model import batch, china

    cfg, table, grid, _ = _setup()
    mi = pr.inputs(lib.get("match_ndaa10323"))
    c_A = {k: v for k, v in mi.c_A.items() if k != "covered_tier"}
    c_fleet = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    c_fac = dict(cfg, model={**c_fleet["model"], **flags})
    P = gb.batch_P(table, c_fleet, 11, 3)
    differ = False
    for k in range(3):
        p = batch.draw(P, k)
        base = china.simulate(p, c_fleet, grid)
        a = np.asarray(china.simulate(p, c_fleet, grid, dict(c_A), base=base)["C"])
        b = np.asarray(china.simulate(p, c_fac, grid, dict(c_A), base=china.simulate(p, c_fac, grid))["C"])
        assert b.sum() >= a.sum() * (1 - 1e-3) and b[-1] >= a[-1] * (1 - 1e-5), k
        assert np.all(b >= a * (1 - 5e-3)), k
        differ = differ or not np.allclose(a, b)
    assert differ


# --- D-RS-K8A237-03: the two-tier covered-facility switch (covered_tier: prohibit) ---


def test_covered_tier_key_in_the_family_only(lib):
    from library import vocab

    for i in FAMILY:
        assert pr.inputs(lib.get(i)).c_A.get("covered_tier") == "prohibit", i
    others = []
    for n in lib.ids():
        try:
            c_A = pr.inputs(lib.get(n)).c_A
        except Exception:  # entries that are not policy states
            continue
        if n not in FAMILY and "covered_tier" in c_A:
            others.append(n)
    # entries built on the family (its named variants) inherit the key; nothing else carries it
    assert all("ndaa10323" in n or "ndaa_fy27" in n for n in others), others
    assert "covered_tier" in vocab.CHINA_CATEGORICAL


def _cuts(entry, lib, key, n=3):
    import grid.build as gb
    from model import bchina

    cfg, table, grid, _ = _setup()
    mi = pr.inputs(lib.get(entry))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    P = gb.batch_P(table, c, 5, n)
    p, N = bchina._columns(P)
    p = bchina._derived(p, c)
    c_A = dict(bchina.with_measures(mi.c_A, c))
    c_A.pop("covered_tier", None)
    if key:
        c_A["covered_tier"] = "prohibit"
    return bchina._Cuts(p, c, grid, c_A, N), c, P, grid


def test_covered_tier_cuts_at_least_the_countrywide_tier(lib):
    old, cfg, _, _ = _cuts("match_ndaa10323", lib, False)
    new, _, _, _ = _cuts("match_ndaa10323", lib, True)
    items = [f"tool:{g}" for g in ("litho", "etch", "track", "hbm_tsv")] + ["part:resist_w", "part:resist_d", "part:esc_d", "part:dom_litho:US"]
    deeper = 0
    for lever in ("US", "NL", "JP"):
        for it in items:
            kind = it.split(":")[0]
            a, b = np.asarray(old.cut(lever, it, kind)), np.asarray(new.cut(lever, it, kind))
            assert np.all(b >= a - 1e-12), (lever, it)
            deeper += int(np.any(b > a + 1e-9))
        s0, s1 = np.asarray(old.cut(lever, "tool:litho", "service")), np.asarray(new.cut(lever, "tool:litho", "service"))
        assert np.array_equal(s0, s1), lever  # servicing is a licence at both tiers (D-RS-K8A237-03 (1))
    assert deeper > 0


def test_covered_tier_share_arithmetic():
    from model.china import covered_tier_share

    cfg, _, _, _ = _setup()
    info = {pc["name"]: pc for pc in cfg["china"]["parts"]}
    p = {
        "litho.covered_share.NDAA10323": 0.7,
        "litho.covered_share": 0.7,
        "default.group.covered_share.NDAA10323": 0.75,
        "default.group.covered_share": 0.75,
        "litho.pre_cut.US": 0.4,
    }
    cfg = dict(cfg, model=dict(cfg["model"], bill_text="NDAA10323"))
    assert covered_tier_share(p, cfg, "part:dom_litho:US", "US", info) == 1.0
    c = covered_tier_share(p, cfg, "tool:litho", "US", info)
    chain = cfg["china"]["groups"]["litho"]["chain"]
    p[f"{chain}.pre_cut.US"] = 0.4
    c2 = covered_tier_share(p, cfg, "tool:litho", "US", info, pre_kinds=("tool",))
    assert c2 == pytest.approx(max(0.0, c - 0.4) / 0.6)
    p[f"{chain}.pre_cut.US"] = 0.9
    assert covered_tier_share(p, cfg, "tool:litho", "US", info, pre_kinds=("tool",)) == 0.0


def test_covered_tier_engines_bit_identical(lib):
    import grid.build as gb
    from model import batch, bchina, china

    cfg, table, grid, _ = _setup()
    for entry in ("match_ndaa10323", "ndaa_fy27_final"):
        mi = pr.inputs(lib.get(entry))
        assert mi.c_A.get("covered_tier") == "prohibit"
        c = dict(cfg, model={**cfg["model"], **mi.cfg_model})
        P = gb.batch_P(table, c, 5, 3)
        B0 = bchina.simulate(P, c, grid)
        bn = bchina.simulate(P, c, grid, mi.c_A, base=B0)
        for k in range(3):
            p = batch.draw(P, k)
            sn = china.simulate(p, c, grid, mi.c_A, base=china.simulate(p, c, grid))
            assert np.array_equal(np.asarray(bn["C"])[k], np.asarray(sn["C"])), (entry, k)


def test_countrywide_lists_name_ndaa10323():
    cfg, _, _, _ = _setup()
    g = cfg["china"]["groups"]
    assert "NDAA10323" in g["hbm_tsv"]["countrywide"] and "SA6691" in g["hbm_tsv"]["countrywide"]
    assert g["hbm_bond"]["countrywide"] == ["NDAA10323"]


@pytest.mark.parametrize("flags", SETTINGS[::2], ids=("service_scope=facility", "resist_reach=facility"))
def test_facility_scope_with_tier(lib, flags):
    """With covered_tier prohibit (D-RS-K8A237-03) the facility settings still cut no more than the fleet scope at the horizon's end
    (to 1e-5) and never more than 0.3% below it in any quarter (measured: 0.17%, the parts-stock timing), and they differ from it."""
    import grid.build as gb
    from model import batch, china

    cfg, table, grid, _ = _setup()
    mi = pr.inputs(lib.get("match_ndaa10323"))
    assert mi.c_A.get("covered_tier") == "prohibit"
    c_fleet = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    c_fac = dict(cfg, model={**c_fleet["model"], **flags})
    P = gb.batch_P(table, c_fleet, 11, 3)
    differ = False
    for k in range(3):
        p = batch.draw(P, k)
        a = np.asarray(china.simulate(p, c_fleet, grid, dict(mi.c_A), base=china.simulate(p, c_fleet, grid))["C"])
        b = np.asarray(china.simulate(p, c_fac, grid, dict(mi.c_A), base=china.simulate(p, c_fac, grid))["C"])
        assert b[-1] >= a[-1] * (1 - 1e-5) and np.all(b >= a * (1 - 3e-3)), k
        differ = differ or not np.allclose(a, b)
    assert differ
