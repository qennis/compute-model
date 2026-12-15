"""OWN (L9_REPORT_C2c.md): the owned-offshore shares west.<j>.owned_offshore_share (and optics' .all reference)
are read only by the runners' in-memory OWNER variant. Under model.west_owner origin (the default) core.unread_rows lists them, with
a reason core.screened accepts, so the sensitivity screens and VOI rank them as unread; the model itself never reads them (adding
the rows moves no output)."""

import copy

import numpy as np
import pandas as pd
import yaml

from model import phase2
from model.core import PARAM_COLUMNS, apply_overrides, load_params, make_grid, ranged, screened, unread_rows
from model.scenarios import variant_cfg

OWN = {
    "west.optics_module.owned_offshore_share": ("0.53", "0.65", "0.77"),
    "west.optics_module.owned_offshore_share.all": ("0.45", "0.52", "0.62"),
    "west.ai_board.owned_offshore_share": ("0.05", "0.15", "0.35"),
    "west.electronics.owned_offshore_share": ("0", "0.04", "0.12"),
    "west.transformer.owned_offshore_share": ("0", "0.02", "0.08"),
}


def _tables():
    cfg = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    t0 = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    new = [
        dict(param=k, block="west", value_low=v[0], value_central=v[1], value_high=v[2], unit="share", placeholder="y", ledger_id="", note="")
        for k, v in OWN.items()
        if k not in t0.index
    ]
    t1 = pd.concat([t0, pd.DataFrame(new, columns=PARAM_COLUMNS).set_index("param")]) if new else t0
    return cfg, t0, t1


def test_default_lists_the_own_rows():
    cfg, _, t1 = _tables()
    assert cfg["model"]["west_owner"] == "origin"
    un = unread_rows(cfg, t1.index)
    assert set(OWN) <= set(un)
    assert all(un[k].startswith("model.west_owner: origin") for k in OWN)
    sc = screened(cfg, ranged(t1))
    assert all(sc[k] == "unread under model.west_owner: origin" for k in OWN)
    assert not set(OWN) & set(unread_rows(dict(cfg, model=dict(cfg["model"], west_owner="owner")), t1.index))


def test_the_model_never_reads_them():
    cfg, t0, t1 = _tables()
    c = copy.deepcopy(cfg)
    pc = dict(c["phase6"])
    pc["report"] = {"gap": [["M", "TC"], ["M-mix", "R0"]]}
    c = dict(c, phase2=pc, stochastic=dict(c["stochastic"], draws=6))
    grid = make_grid(c["horizon"])
    a, b = phase2.ensemble(t0, c, grid)[2], phase2.ensemble(t1, c, grid)[2]
    for k in a:
        for s in ("delay_china_installed", "delay_west_installed"):
            assert np.array_equal(a[k][s], b[k][s]), (k, s)
