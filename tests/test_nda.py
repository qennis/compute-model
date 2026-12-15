"""The NDAA vehicle, SA 6691 sec. 6040 (block NDA, D-HC-50; deviation D255): its own (c)(2) rule date and no APA overlay for the C-B
scenarios, the Q8 servicing reach with its own direct-jurisdiction cb cells and no BIS-response map, R-component incoherent with it;
S. 4281 unchanged. Per draw and batched alike."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, cert, china, phase2, reach
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from model.scenarios import variant_cfg

CATS = ("us_firm", "ally_home", "ally_china_sub", "third_party")


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def test_rule_rows_follow_the_text():
    cfg, _, _ = _setup()
    nda = variant_cfg(cfg, "vehicle_sa6691")
    assert cert.rule_rows(cfg, "C-B-fast") == "cert.rule_q.fast+t.apa_overlay"
    assert cert.rule_rows(nda, "C-B-fast") == cert.rule_rows(nda, "C-B-partial") == "cert.rule_q.fast.SA6691+t.apa_overlay.SA6691"
    assert cert.rule_rows(nda, "C-B-slow") == "cert.rule_q.slow+t.apa_overlay.SA6691"
    M = phase2.specs(nda)[0]["M"]
    a = cert.apply(M, nda)
    assert all(a[f"lag:{L}"] == "cert.rule_q.fast.SA6691+t.apa_overlay.SA6691" for L in cert.ALLIES)
    assert nda["model"]["ca_layer"] == "mirror" and cert.scenario_of(nda, "JPX") == "C-B-fast"


def test_reach_reads_the_texts_own_cells():
    cfg, table, _ = _setup()
    p = values(table)
    nda = variant_cfg(cfg, "vehicle_sa6691")
    assert reach.on(cfg) and reach.on(nda) and not reach.on(variant_cfg(cfg, "vehicle_sa6691") | {"model": {**nda["model"], "bill_text": "HR8170"}})
    for c in CATS:
        assert reach.cell(p, "cb", c, "NL", "unspecified", "SA6691") == p[f"reach.cb.{c}.SA6691"]
        assert reach.cell(p, "cb", c, "NL", "R-direct", "SA6691") == p[f"reach.cb.{c}.SA6691"]  # no response map under SA 6691
        assert reach.cell(p, "cb", c, "NL") == p[f"reach.cb.{c}"]  # S. 4281 unchanged
    assert reach.cell(p, "cb", "remote", "NL", "unspecified", "SA6691") == p["reach.cb.remote"]  # a cell with no own row
    f, g = reach.factors(p, cfg, "NL"), reach.factors(p, nda, "NL")
    assert g["cb"] > f["cb"] and g["ca"] == f["ca"] and reach.factors(p, nda, "US") == reach.factors(p, cfg, "US")
    with pytest.raises(ValueError):
        reach.check(dict(nda, model=dict(nda["model"], bis_response="R-component")), {"NL": 1})


def test_batch_equals_per_draw_under_the_vehicle():
    cfg, table, grid = _setup()
    names, X = sample(table, 3, 31, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for spec in ("vehicle_sa6691", "vehicle_sa6691_ca", "nda_rest_scope", "service_facility"):
        c = variant_cfg(cfg, spec)
        M = phase2.specs(c)[0]["M"]
        bb = bchina.simulate(P, c, grid)
        bc = bchina.simulate(P, c, grid, M, base=bb)
        for i in range(3):
            p = batch.draw(P, i)
            z = china.simulate(p, c, grid, M, base=china.simulate(p, c, grid))
            assert np.allclose(bc["C"][i], z["C"], rtol=1e-9, atol=0), (spec, i)


def test_covered_share_reads_the_texts_row_first():
    """D258: <group>.covered_share.<text>, then <group>.covered_share, then default.group.covered_share.<text>, then the default row."""
    cfg, table, _ = _setup()
    p = values(table)
    nda = variant_cfg(cfg, "nda_rest_scope")
    assert china.covered_share(p, nda, "litho") == p["litho.covered_share.SA6691"]
    assert china.covered_share(p, nda, "etch") == p["etch.covered_share.SA6691"]
    assert china.covered_share(p, nda, "hbm_bond") == p["default.group.covered_share.SA6691"]
    assert china.covered_share(p, cfg, "litho") == p["litho.covered_share"]
    assert china.covered_share(p, cfg, "etch") == p["default.group.covered_share"]
    groups = nda["china"]["groups"]
    assert china.countrywide(groups["hbm_tsv"], nda) and not china.countrywide(groups["hbm_tsv"], cfg) and china.countrywide(groups["litho"], cfg)


def test_split_cover_keeps_the_fleets_share():
    """FIX-081: the AI subfleet covered in full, the rest the remainder of the fleet's share, the fleet's share unchanged where it exceeds
    the AI subfleet's; fleet scope (1) leaves all three at 1."""
    c = china.split_cover(0.6, 0.2)
    assert c["ai"] == 1.0 and np.isclose(c["rest"], 0.5) and np.isclose(c["fleet"], 0.6)
    assert china.split_cover(0.1, 0.2)["rest"] == 0.0 and np.isclose(china.split_cover(0.1, 0.2)["fleet"], 0.2)
    assert all(np.isclose(v, 1.0) for v in china.split_cover(1.0, 0.3).values())


def test_facility_scope_leaves_the_ai_subfleets_service_loss_whole():
    """FIX-081: under a facility scope the AI subfleet loses the servicing the fleet scope takes from it (limb (A) covers it in full);
    the rest loses no more than under the fleet scope, and less somewhere."""
    cfg, table, grid = _setup()
    names, X = sample(table, 3, 5, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    cut = lambda lever, item, kind=None: np.where(np.arange(grid.n) >= 3, 1.0, 0.0)  # noqa: E731
    fac = variant_cfg(cfg, "service_facility")
    less = False
    for i in range(3):
        p = batch.draw(P, i)
        a, b = china._groups(p, china.active(cfg), grid, cut), china._groups(p, china.active(fac), grid, cut)
        assert a.keys() == b.keys() and len(a) > 3
        for g in a:
            assert np.allclose(a[g]["svc"]["ai"], b[g]["svc"]["ai"], rtol=1e-12), g
            assert np.all(b[g]["svc"]["rest"] >= a[g]["svc"]["rest"] - 1e-12), g
            less |= bool(np.any(b[g]["svc"]["rest"] > a[g]["svc"]["rest"] + 1e-9))
    assert less
