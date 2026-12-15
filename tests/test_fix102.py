"""FIX-102 (D350): China's starting chip stock is n0 quarters of t=0 OUTPUT, the baseline's chip_rate[0] (with the memory fill), the
unit of every stream and of conv.N_Z0_quarters / conv.output_mh100e_q; the leased share and the scattered pool's start follow. Bars:
stock0 = n0 x chip_rate[0] in both paths, under memory tiers on and off (n0 the same in both: the identity); a scenario's start is
its baseline's; batch equals per draw."""

import functools

import numpy as np
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from tests.test_batch_china import _check


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    names, X = sample(table, 4, 102, *sampling_args(cfg))
    return cfg, table, make_grid(cfg["horizon"]), batch.values_batch(table, names, X)


def test_stock0_is_n0_quarters_of_chip_rate0_in_both_paths():
    cfg, table, grid, P = _setup()
    assert cfg["model"]["memory_tiers"]
    off = dict(cfg, model=dict(cfg["model"], memory_tiers=False))
    bb, bo = bchina.simulate(P, cfg, grid), bchina.simulate(P, off, grid)
    spec = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]["M"]
    lifted = False
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        on, of = china.simulate(p, cfg, grid), china.simulate(p, off, grid)
        n0_on, n0_off = on["N_Z"][0] / on["chip_rate"][0], of["N_Z"][0] / of["chip_rate"][0]
        assert np.isclose(n0_on, n0_off, rtol=1e-12, atol=0)  # n0 does not depend on the memory tiers
        assert np.isclose(bb["N_Z"][i][0] / bb["chip_rate"][i][0], n0_on, rtol=1e-12, atol=0)
        assert np.isclose(bo["N_Z"][i][0] / bo["chip_rate"][i][0], n0_off, rtol=1e-12, atol=0)
        s = china.simulate(p, cfg, grid, spec, base=on)
        assert np.isclose(s["N_Z"][0] / on["chip_rate"][0], n0_on, rtol=1e-12, atol=0)  # the scenario starts on its baseline's
        lifted |= on["chip_rate"][0] > of["chip_rate"][0] * (1 + 1e-9)
    assert lifted  # the memory fill moves the scale (not vacuous)


def test_batch_equals_per_draw():
    cfg, _, grid, P = _setup()
    c = dict(cfg, phase2=cfg["phase6"])
    assert _check(c, grid, P, [None, "M", "M-full"]) == []
