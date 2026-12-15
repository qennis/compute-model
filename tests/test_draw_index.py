"""The shared draw index (draws/; SPEC_v1 section 2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import draws
from model import core

SEEDS, N = (1, 3), 30


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    cfg = draws.load_cfg()
    table = draws.load_table(cfg)
    mod = pd.DataFrame(
        {
            "value_low": ["1", "0", ""],
            "value_central": ["2", "0.2", "5"],
            "value_high": ["4", "1", ""],
            "unit": "",
            "placeholder": "",
            "ledger_id": "",
            "note": "",
            "block": "m",
        },
        index=pd.Index(["econ.k", "econ.share", "econ.fixed"], name="param"),
    )
    out = tmp_path_factory.mktemp("draws")
    path = draws.build(out, cfg, table, seeds=SEEDS, n=N, modules={"west_econ": mod})
    return cfg, table, mod, path


def test_draw_ids_seed_major():
    ids = draws.draw_ids((1, 2), 3)
    assert ids.values.tolist() == [[1, 0], [1, 1], [1, 2], [2, 0], [2, 1], [2, 2]]
    assert len(draws.draw_ids()) == 10_000 and draws.SEEDS == (1, 2, 3, 4, 5) and draws.N_PER_SEED == 2000


def test_shared_rows_are_todays_draws_bit_for_bit(built):
    """Draw (s, i) of the index is draw i of core.sample at seed s, the draws a run with stochastic.seed s makes today."""
    cfg, table, _, path = built
    df = draws.read(path)
    for s in SEEDS:
        names, X = core.sample(table, N, s, *core.sampling_args(cfg))
        got = df.loc[s][names].to_numpy()
        assert np.array_equal(got, X)
    # a longer sample gives the same first N draws (a draw does not depend on the draw count)
    names, X = core.sample(table, N + 7, SEEDS[0], *core.sampling_args(cfg))
    assert np.array_equal(df.loc[SEEDS[0]][names].to_numpy(), X[:N])


def test_module_rows(built, tmp_path):
    cfg, table, mod, path = built
    df = draws.read(path, module="west_econ")
    assert {"econ.k", "econ.share"} <= set(df.columns) and "econ.fixed" not in df.columns  # only ranged rows are drawn
    assert df["econ.k"].between(1, 4).all() and df["econ.share"].between(0, 1).all()
    assert not np.array_equal(df.loc[1]["econ.k"].to_numpy(), df.loc[3]["econ.k"].to_numpy())
    # stable: another draw count, another module beside it, or the module alone give the same values
    names, X = draws.module_matrix("west_econ", mod, cfg, seeds=(3,), n=N + 5)
    assert np.array_equal(X[:N, names.index("econ.k")], df.loc[3]["econ.k"].to_numpy())
    other = draws.module_matrix("china_econ", mod, cfg, seeds=(3,), n=N)[1]
    assert not np.array_equal(other[:, 0], X[:N, 0])  # a module's streams are its own
    shared_alone = draws.read(draws.build(tmp_path, cfg, table, seeds=SEEDS, n=N))
    assert shared_alone.equals(draws.read(path))  # adding a module changes no shared value
    with pytest.raises(KeyError):
        draws.read(path, module="nobody")


def test_read_rows_and_seeds(built):
    _, _, _, path = built
    df = draws.read(path, rows=["scenario.cut_start_q", "fold.prob"], seeds=[3])
    assert list(df.columns) == ["scenario.cut_start_q", "fold.prob"] and list(df.index.get_level_values("seed").unique()) == [3]
    with pytest.raises(KeyError):
        draws.read(path, rows=["no.such.row"])
    m = draws.meta(path)
    assert m["seeds"] == list(SEEDS) and m["n"] == len(SEEDS) * N and m["modules"]["west_econ"]["rows"] == ["econ.k", "econ.share"]


def test_batch_values_matches_values_batch(built):
    cfg, table, _, path = built
    ids, P = draws.batch_values(path, table)
    assert len(ids) == P["_N"] == len(SEEDS) * N
    names, X = core.sample(table, N, 1, *core.sampling_args(cfg))
    from model import batch

    ref = batch.values_batch(table, names, X)
    for k in ("scenario.cut_start_q", "retal.TC.depth", "fold.q"):
        assert np.array_equal(P[k][:N], ref[k])
    fixed = next(k for k, v in ref.items() if not isinstance(v, np.ndarray) and k != "_N")
    assert P[fixed] == ref[fixed]


def test_read_seed_order_and_unknown_seeds(built):
    _, table, _, path = built
    df = draws.read(path, rows=["fold.q"], seeds=[3, 1])
    assert list(df.index.get_level_values("seed").unique()) == [3, 1]
    assert np.array_equal(df.index.to_frame(index=False).values, draws.draw_ids((3, 1), N).values)
    with pytest.raises(KeyError):
        draws.read(path, seeds=[9])
    t = table.copy()
    t.loc["fold.q", ["value_low", "value_central", "value_high"]] = ["0", "1", "2"]
    t.loc["new.row"] = t.loc["fold.q"]
    with pytest.raises(KeyError):
        draws.batch_values(path, t)  # a ranged row the index lacks is an error, not a silent central
    ids, P = draws.batch_values(path, table, module="west_econ")
    assert isinstance(P["econ.k"], np.ndarray) and len(P["econ.k"]) == len(ids)


def test_dollar_step_rows_reproduce_through_the_index(tmp_path):
    """The dollar step's draws (pipeline.retal.draws.draw on its headline table, with its ties: the .loo_rbN twins and the three US
    telecom optical-module rows) come out of the index bit for bit as module rows drawn with streams legacy and the step's ties."""
    from pipeline.retal.draws import TELECOM, draw

    cfg = draws.load_cfg()
    t, tied = draws.dollar_step_table()
    assert any(k.endswith(".loo_rb1") for k in tied) and {TELECOM[1], TELECOM[2]} <= set(tied)
    path = draws.build(
        tmp_path, cfg, draws.load_table(cfg), seeds=SEEDS, n=N, modules={"dollar": t}, module_options={"dollar": {"tied": tied, "streams": "legacy"}}
    )
    df = draws.read(path, module="dollar")
    for s in SEEDS:
        ref = draw(t, n=N, seed=s)
        got = df.loc[s][ref.names].to_numpy()
        assert np.array_equal(got, ref.X), s
    r = core.ranged(t)
    pairs = [(k, a) for k, a in tied.items() if k in r and a in r]
    assert pairs
    for k, a in pairs:  # a tied row moves with its anchor: same quantile, draw by draw
        qk = core._cdf(df[k].to_numpy(), *r[k], core.row_family(cfg, k, *r[k]))
        qa = core._cdf(df[a].to_numpy(), *r[a], core.row_family(cfg, a, *r[a]))
        assert np.allclose(qk, qa, atol=1e-9), (k, a)
    assert draws.meta(path)["modules"]["dollar"]["streams"] == "legacy"


def test_module_streams_tied(built):
    cfg, _, mod, _ = built
    names, X = draws.module_matrix("west_econ", mod, cfg, seeds=SEEDS, n=N, tied={"econ.share": "econ.k"})
    r = core.ranged(mod)
    qk = core._cdf(X[:, names.index("econ.share")], *r["econ.share"], core.judged("pert", "econ.share", *r["econ.share"]))
    qa = core._cdf(X[:, names.index("econ.k")], *r["econ.k"], core.judged("pert", "econ.k", *r["econ.k"]))
    assert np.allclose(qk, qa, atol=1e-9)
    names0, X0 = draws.module_matrix("west_econ", mod, cfg, seeds=SEEDS, n=N)
    assert np.array_equal(X0[:, names0.index("econ.k")], X[:, names.index("econ.k")])  # the anchor itself is unchanged
