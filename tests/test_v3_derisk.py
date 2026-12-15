"""v3 model change 3 (D-HC-63; docs/writeup/v3/us_exposure/US_EXPOSURE.md sec. 5): model.west_derisk, "the West reduces its exposure to
retaliation", a policy condition beside the default, never averaged with it. none (default; also a config without the key): the rows
themselves. invest: west.nd_magnet.soften_full_q and west.gallium.soften_full_q read their .derisk twins; stock: the magnets', gallium's,
germanium's and tungsten's stock_months read theirs; both. Checks: the registration (flag, variants, the West-only list, unread rows,
the twins drawn comonotonic with their rows); none and no key are the rule before bit for bit; core.derisk_rows replaces exactly its
rows, on one draw and on a batch; under the truce collapse the West's compute in use is never lower with the twins (they only add
stock or shorten the recovery), draw by draw; the batch block equals the per-draw one."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, phase2, sides, west
from model.core import DERISK_ROWS, apply_overrides, derisk_rows, derisk_set, load_params, make_grid, sample, sampling_args, tied_rows, unread_rows, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
TWINS = [f"{r}.derisk" for rows in DERISK_ROWS.values() for r in rows]


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


@functools.cache
def _P(n, seed):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def test_flag_variants_lists_and_unread():
    cfg, table, _ = _setup()
    assert cfg["model"]["west_derisk"] == "none"
    v = cfg["variants"]
    assert v["west_derisk_invest"] == {"west_derisk": "invest"} and v["west_derisk_stock"] == {"west_derisk": "stock"}
    assert v["west_derisk"] == {"west_derisk": "both"}
    assert "west_derisk" in sides.WEST_ONLY and "west_derisk" in sides.verified()[0]  # read by the West block only
    assert ("west_derisk", repr("none")) in bwest.west_flags(cfg)  # the West's runs are keyed on it
    assert "west_derisk_invest" not in cfg["phase6"]["specs"]  # a condition, not a robustness spec
    for t in TWINS:
        assert t in table.index and table.loc[t, "block"] == "hillclimb_v3" and "D-HC-63" in table.loc[t, "note"]
        assert tied_rows(cfg)[t] == t[: -len(".derisk")]  # comonotonic with its row
    assert derisk_set(cfg) == () and derisk_set({"model": {}}) == ()
    assert set(derisk_set(variant_cfg(cfg, "west_derisk"))) == {t[: -len(".derisk")] for t in TWINS}
    u = unread_rows(cfg, table.index)
    assert all(t in u for t in TWINS) and not any(t[: -len(".derisk")] in u for t in TWINS)
    ui = unread_rows(variant_cfg(cfg, "west_derisk_invest"), table.index)
    assert "west.gallium.soften_full_q" in ui and "west.gallium.soften_full_q.derisk" not in ui and "west.gallium.stock_months.derisk" in ui
    changes = yaml.safe_load(open(ROOT / "configs/phase8b_changes.yaml"))["changes"]
    assert changes["v3 west derisk rows"] == TWINS
    # the twins as the handoff gives them (US_EXPOSURE.md sec. 5); no retal.* row has a twin
    got = {t: [float(x) for x in table.loc[t, ["value_low", "value_central", "value_high"]]] for t in TWINS}
    assert got == {
        "west.nd_magnet.soften_full_q.derisk": [6, 22, 60],
        "west.gallium.soften_full_q.derisk": [8, 17, 60],
        "west.nd_magnet.stock_months.derisk": [1, 3.5, 15],
        "west.dy_magnet.stock_months.derisk": [1, 3.5, 15],
        "west.gallium.stock_months.derisk": [1.5, 4.2, 12],
        "west.germanium.stock_months.derisk": [1, 3, 11],
        "west.tungsten.stock_months.derisk": [1, 5, 15],
    }
    assert not any(t.startswith("retal.") for t in TWINS)


def test_derisk_rows_replaces_its_rows_only():
    cfg, table, _ = _setup()
    p = values(table)
    assert derisk_rows(p, cfg) is p
    for mode, k in (("invest", "invest"), ("stock", "stock"), ("both", None)):
        q = derisk_rows(p, _with(cfg, west_derisk=mode))
        rows = [r for kk, rr in DERISK_ROWS.items() if k in (None, kk) for r in rr]
        assert all(q[r] == p[f"{r}.derisk"] for r in rows)
        assert all(q[x] == p[x] for x in p if x not in rows)
    P = _P(5, 3)
    Q = derisk_rows(P, _with(cfg, west_derisk="both"))
    assert all(np.array_equal(Q[r], P[f"{r}.derisk"]) for rr in DERISK_ROWS.values() for r in rr)


def test_twins_share_their_rows_quantile():
    cfg, table, _ = _setup()
    names, X = sample(table, 200, 7, *sampling_args(cfg))
    col = dict(zip(names, X.T))
    for t in TWINS:
        r = t[: -len(".derisk")]
        assert np.all(np.diff(col[t][np.argsort(col[r])]) >= -1e-12), t  # comonotonic


def test_none_and_no_key_are_the_rule_before():
    cfg, table, grid = _setup()
    tc = phase2.specs(cfg)[1]["TC"]
    p = values(table)
    nokey = dict(cfg, model={k: x for k, x in cfg["model"].items() if k != "west_derisk"})
    a, b = west.simulate(p, cfg, grid), west.simulate(p, nokey, grid)
    sa, sb = west.simulate(p, cfg, grid, tc, base=a), west.simulate(p, nokey, grid, tc, base=b)
    assert np.array_equal(sa["C"], sb["C"]) and np.array_equal(a["C"], b["C"])


def test_the_twins_never_lower_the_wests_compute_under_the_truce_collapse():
    """Direction, draw by draw: more stock and a shorter recovery can only keep more of the West's compute in use under TC (the
    baseline has no cut, so the twins move nothing there)."""
    cfg, _, grid = _setup()
    tc = phase2.specs(cfg)[1]["TC"]
    P = _P(16, 11)
    out = {}
    for mode in ("none", "invest", "stock", "both"):
        c = _with(cfg, west_derisk=mode)
        b = bwest.simulate(P, c, grid)
        out[mode] = (b, bwest.simulate(P, c, grid, tc, base=b))
    for mode in ("invest", "stock", "both"):
        assert np.allclose(out[mode][0]["C"], out["none"][0]["C"], rtol=1e-12, atol=0), mode
        # (to 1e-8: a larger stock's refill after the cut moves two of 16 x 36 cells by about 3e-9, 2026-11-04)
        assert np.all(np.asarray(out[mode][1]["C"]) >= np.asarray(out["none"][1]["C"]) * (1 - 1e-8)), mode
    assert np.any(np.asarray(out["both"][1]["C"]) > np.asarray(out["none"][1]["C"]) * (1 + 1e-9))  # and moves something


@pytest.mark.parametrize("mode", ["stock", "both"])
def test_batch_equals_per_draw(mode):
    cfg, _, grid = _setup()
    c = _with(cfg, west_derisk=mode)
    tc = phase2.specs(c)[1]["TC"]
    P = _P(8, 13)
    b = bwest.simulate(P, c, grid)
    s = bwest.simulate(P, c, grid, tc, base=b)
    for i in range(4):
        p = batch.draw(P, i)
        b1 = west.simulate(p, c, grid)
        s1 = west.simulate(p, c, grid, tc, base=b1)
        assert np.allclose(s["C"][i], s1["C"], rtol=1e-9, atol=1e-12), (mode, i)
