"""Block CC: licence-free export-compliant cards as a fifth non-fab stream (model.compliant stream). The stream's
size and growth, that no lever or measure reaches it, its FU share, the rule before (compliant none) as the four streams alone, and the
per-draw and batched paths equal."""

import functools

import numpy as np
import yaml

from model import batch, bchina, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _variant(cfg, name):
    return _with(cfg, **cfg["variants"][name])


def _P(table, cfg, n, seed):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def test_default_is_the_stream_and_the_variant_is_the_rule_before():
    cfg, _, _ = _setup()
    assert cfg["model"]["compliant"] == "stream"
    assert cfg["variants"]["compliant_none"] == {"compliant": "none"}
    assert china.nonfab_keys(cfg["model"]) == china.NONFAB + (china.COMPLIANT,)
    assert china.nonfab_keys(_variant(cfg, "compliant_none")["model"]) == china.NONFAB
    assert china.nonfab_keys({}) == china.NONFAB  # a config without the key: the rule before
    assert "compliant" in sides.verified()[1]  # a China-only setting


def test_the_stream_is_its_share_and_growth_and_nothing_reaches_it():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 4, 41)
    q = np.arange(grid.n) * grid.dt_q
    for c in (cfg, _variant(cfg, "measures_all"), _variant(cfg, "rasa_enacted")):
        for i in range(4):
            p = batch.draw(P, i)
            base = china.simulate(p, c, grid)
            m = china.simulate(p, c, grid, phase2.specs(c)[0]["M"], base=base)
            want = (
                p["nonfab.compliant.share"]
                * (1 + p["nonfab.compliant.growth_q_near"]) ** np.minimum(q, 4.0)
                * (1 + p["nonfab.compliant.growth_q_late"]) ** np.maximum(q - 4.0, 0.0)
                * base["chip_rate"][0]
                * china.nonfab_unit(p, c)[0]
            )  # D-RS-RED-06: the stream in the draw's unit (D-RS-F1R-01)
            assert np.allclose(base["nonfab"]["compliant"], want, rtol=1e-12, atol=0)
            assert np.array_equal(m["nonfab"]["compliant"], base["nonfab"]["compliant"])  # no reach row: the bill and the measures leave it whole


def test_the_stream_adds_to_the_inflow_and_the_rest_is_unchanged():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 43)
    for c in (cfg, _variant(cfg, "stock_all")):
        none = _with(c, compliant="none")
        for i in range(3):
            p = batch.draw(P, i)
            a, b = china.simulate(p, c, grid), china.simulate(p, none, grid)
            assert set(a["nonfab"]) == set(china.NONFAB) | {"compliant"} and set(b["nonfab"]) == set(china.NONFAB)
            # the inflow is every chip China adds (all streams but rented in full), so it gains the compliant flow exactly; the
            # other streams are set at t=0 output and do not move
            assert np.allclose(a["inflow"] - b["inflow"], a["nonfab"]["compliant"], rtol=1e-9, atol=1e-12)
            for k in china.NONFAB:
                assert np.allclose(a["nonfab"][k], b["nonfab"][k], rtol=1e-12, atol=0), k
            assert np.all(a["N_Z"] >= b["N_Z"] * (1 - 1e-12))


def test_fu_counts_the_stream_at_its_own_share():
    cfg, table, grid = _setup()
    cfg = dict(cfg, model=dict(cfg["model"], stock_def="fu", fu_threshold="T2k"))  # D-PILZ-MERGE-ALLCOMPUTE-01: stock_fu_t2k (fu was the default)
    P = _P(table, cfg, 3, 47)
    assert cfg["model"]["stock_def"] == "fu"
    tier = cfg["model"].get("fu_threshold", "T2k")
    for i in range(3):
        p = dict(batch.draw(P, i))
        p0 = dict(p, **{f"nonfab.compliant.fu_share.{tier}": 0.0})
        a, b = china.simulate(p0, cfg, grid), china.simulate(p0, _with(cfg, compliant="none"), grid)
        assert np.allclose(a["N_Z"], b["N_Z"], rtol=1e-12, atol=0)  # FU share 0: the counted stock is the rule before's
        c = china.simulate(p, cfg, grid)
        if p[f"nonfab.compliant.fu_share.{tier}"] > 0 and p["nonfab.compliant.share"] > 0:
            assert c["N_Z"][-1] > b["N_Z"][-1]


def test_batch_equals_per_draw():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 4, 53)
    for c in (
        cfg,
        _variant(cfg, "stock_all"),
        _variant(cfg, "fu_10k"),
        _variant(cfg, "stock_in_china"),
        _variant(cfg, "measures_all"),
        _variant(cfg, "compliant_none"),
    ):
        M = phase2.specs(c)[0]["M"]
        bb = bchina.simulate(P, c, grid)
        bm = bchina.simulate(P, c, grid, M, base=bb)
        assert set(bb["nonfab"]) == set(china.nonfab_keys(c["model"]))
        for i in range(4):
            p = batch.draw(P, i)
            zb = china.simulate(p, c, grid)
            zm = china.simulate(p, c, grid, M, base=zb)
            for zz, b in ((zb, bb), (zm, bm)):
                assert np.allclose(b["C"][i], zz["C"], rtol=1e-9, atol=0), i
                assert np.allclose(b["N_Z"][i], zz["N_Z"], rtol=1e-9, atol=0), i
                for k in china.nonfab_keys(c["model"]):
                    assert np.allclose(b["nonfab"][k][i], zz["nonfab"][k], rtol=1e-9, atol=0), k


def test_a_reach_chips_key_never_reaches_the_compliant_cards():
    """FX11 (AR11 #7): the compliant stream's reach is 0 explicitly, so a scenario carrying a `reach:CHIPS` key (none does today) reaches
    the CHIPS lever's streams and not the compliant cards; per draw and on the batch path."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 59)
    M = dict(phase2.specs(cfg)[0]["M"], CHIPS=1)  # the bill's CHIPS lever on
    S = dict(M, **{"reach:CHIPS": "nonfab.smuggled.reach"})
    bb = bchina.simulate(P, cfg, grid)
    bs = bchina.simulate(P, cfg, grid, S, base=bb)
    for i in range(3):
        p = dict(batch.draw(P, i))
        base = china.simulate(p, cfg, grid)
        z, m = china.simulate(p, cfg, grid, S, base=base), china.simulate(p, cfg, grid, M, base=base)
        assert np.array_equal(z["nonfab"]["compliant"], base["nonfab"]["compliant"]), i
        assert not np.array_equal(z["nonfab"]["licensed"], m["nonfab"]["licensed"]), i  # the key does act on the CHIPS streams
        assert np.allclose(bs["nonfab"]["compliant"][i], z["nonfab"]["compliant"], rtol=1e-9, atol=0), i
