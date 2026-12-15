"""Hill-climb block MT2 (FE5-8, FE5-9): a scanner moved into the AI fabs installed without the OEM (model.realloc_install), and
gallium's Chinese share as exposure x origin_share (model.gallium_share)."""

import numpy as np
import yaml

from model import batch, bchina, china, phase2
from model.core import SPLIT_SHARES, apply_overrides, load_params, make_grid, sample, sampling_args, share_rows, unread_rows, values
from model.scenarios import variant_cfg
from tests.test_batch_china import _check


def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _specs(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]


def test_realloc_install_oem_is_the_row_and_unserviced_is_one_set_up_event():
    cfg, table, _ = _setup()
    p = values(table)
    assert cfg["model"]["realloc_install"] == "oem" and cfg["variants"]["realloc_unserviced"] == {"realloc_install": "unserviced"}
    lg = cfg["china"]["litho_group"]
    lost = cfg
    # D-RS-COV239-01 / -01a: realloc_install is read under realloc_coverage free (the rule before); the default (lost) installs a
    # between-fab move without the OEM whatever realloc_install says
    assert cfg["model"]["realloc_coverage"] == "lost"
    cfg = dict(cfg, model={**cfg["model"], "realloc_coverage": "free"})
    assert china.realloc_derate(p, cfg, lg, 0.9) == 0.9
    new = dict(cfg, model={**cfg["model"], "realloc_install": "unserviced"})
    pv = p["svc.scanner_q1.setup.p_central"]
    want = 0.9 * (1 - p["svc.scanner_q1.setup.yield_loss"] * pv) * (1 - p["svc.scanner_q1.setup.hours"] / p["svc.scanner_q1.setup.hours_q"] * pv)
    assert np.isclose(china.realloc_derate(p, new, lg, 0.9), want) and want < 0.9
    assert china.realloc_derate(p, new, "etch", 0.9) == 0.9  # process tools keep the row (the 2025Q1 record)
    hi = dict(cfg, model={**cfg["model"], "realloc_install": "unserviced", "setup_p": "high"})
    assert china.realloc_derate(p, hi, lg, 0.9) < china.realloc_derate(p, new, lg, 0.9)
    assert china.realloc_derate(p, lost, lg, 0.9) == china.realloc_derate(p, new, lg, 0.9)  # D-RS-COV239-01 (2a)
    assert china.realloc_derate(p, lost, "etch", 0.9) == 0.9


def test_realloc_install_moves_only_full_priority():
    cfg, table, grid = _setup()
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: with buying ahead the moved scanners do not bind at the centrals
    cfg = variant_cfg(cfg, "realloc_coverage_free")  # D-RS-COV239-01a: realloc_install is read under the rule before
    p = values(table)
    sp = _specs(cfg)
    new = dict(cfg, model={**cfg["model"], "realloc_install": "unserviced"})
    base = china.simulate(p, cfg, grid)
    for name, same in (("M", True), ("M-full", False)):  # scanners moved from the rest: more for the same gap
        a = china.simulate(p, cfg, grid, sp[name], base=base)["realloc"]["moved"]["litho"]
        b = china.simulate(p, new, grid, sp[name], base=china.simulate(p, new, grid))["realloc"]["moved"]["litho"]
        assert np.allclose(a, b) == same
        assert np.all(b >= a - 1e-9)


def test_realloc_install_batch_equals_per_draw():
    cfg, table, grid = _setup()
    c = dict(cfg, model={**cfg["model"], "realloc_install": "unserviced"}, phase2=cfg["phase6"])
    names, X = sample(table, 6, 11, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert bchina.supports(c, _specs(cfg)["M-full"])
    assert _check(c, grid, P, [None, "M", "M-full"]) == []


def test_gallium_share_joint_is_the_rule_before_and_split_is_the_product():
    cfg, table, _ = _setup()
    assert cfg["model"]["gallium_share"] == "joint" and SPLIT_SHARES["gallium"] == "gallium_share"
    p = values(table)
    assert share_rows(p, dict(cfg, model={**cfg["model"], "nd_magnet_share": "joint", "dy_magnet_share": "joint"})) is p
    q = dict(p, **{"west.gallium.exposure": 0.2, "west.gallium.origin_share": 0.98})
    out = share_rows(q, dict(cfg, model={**cfg["model"], "gallium_share": "split"}))
    assert np.isclose(out["west.gallium.china_share"], 0.196)
    rows = ["west.gallium.china_share", "west.gallium.exposure"]
    assert "west.gallium.exposure" in unread_rows(cfg, rows) and "west.gallium.china_share" not in unread_rows(cfg, rows)
