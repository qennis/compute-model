"""FIX-105 (D352; overnight review W2-05): hf is in west.effective_shares, so its effective China share is split into the direct share
and the JP node's Chinese feed (core.subtier_rows): D + (1 - D) k = E, and a cascading cut removes E once, not E plus the node's feed."""

import numpy as np
import yaml

from model.core import apply_overrides, load_params, subtier_rows, values


def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table


def test_hf_is_an_effective_share_and_netted_once():
    cfg, table = _setup()
    assert "hf" in cfg["west"]["effective_shares"]
    m = dict(cfg["model"], subtier_shares="net", west_nodes=True, west_mode="sites")
    c = dict(cfg, model=m)
    p = values(table)
    q = subtier_rows(p, c)
    E = p["west.hf.china_share"]
    nodes = [n for n in cfg["west"]["nodes"] if f"node.{n}.hf.share" in p]
    assert nodes == ["JP"]
    k = sum(p[f"node.{n}.hf.share"] * p.get(f"node.{n}.hf.upstream", p.get(f"node.{n}.upstream", 0.0)) for n in nodes)
    D = q["west.hf.china_share"]
    if k <= E:
        assert np.isclose(D + (1 - D) * k, E, rtol=1e-12)  # the direct share and the node's feed add to E, once
    else:
        assert D == 0.0 and np.isclose(sum(p[f"node.{n}.hf.share"] * q[f"node.{n}.hf.upstream"] for n in nodes), E, rtol=1e-12)
    assert D < E  # the row is no longer cut whole on top of the node
    off = dict(cfg, west=dict(cfg["west"], effective_shares=[j for j in cfg["west"]["effective_shares"] if j != "hf"]), model=m)
    assert subtier_rows(p, off)["west.hf.china_share"] == E  # the rule before: the row as drawn
