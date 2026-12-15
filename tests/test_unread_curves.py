"""Block TIDY (from block SPL's verifier): model.core.unread_rows lists every yield-curve row (curve.*) a configuration does not read,
and only those. The check is against the model itself: the rows china.simulate reads (baseline, M, M-mix, M-full) are recorded, and
the listing must equal the curve rows it did not read, on the default and every curve-related variant. An unread curve row moved
anywhere in its range moves no output bit for bit (the listing feeds the VOI and the sensitivity screens, never the model)."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows


class _Track(dict):
    """A parameter dict that records every key read."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.seen: set[str] = set()

    def __getitem__(self, k):
        self.seen.add(k)
        return super().__getitem__(k)

    def get(self, k, d=None):
        self.seen.add(k)
        return super().get(k, d)


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    names, X = sample(table, 2, 31, *sampling_args(cfg))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"]), batch.values_batch(table, names, X)


def _with(cfg, ov):
    return dict(cfg, model=dict(cfg["model"], **ov))


def _runs(p, cfg, grid):
    base = china.simulate(p, cfg, grid)
    specs = phase2.specs(cfg)[0]
    return [base] + [china.simulate(p, cfg, grid, specs[s], base=base) for s in ("M", "M-mix", "M-full") if s in specs]


def _same(a, b):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray):
        return a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b))
    return a == b or (a != a and b != b)


SETTINGS = [
    "default",
    "front_end_pooled",
    "curve_n3",
    "hbm_n2",
    "rest_n16",
    "overlay_linear",
    "smic_op_litho",
    "node_x",
    "fleet_whole",
    "phase3",
    {"scanner_table": "b13b"},
    {"front_end_split": "pooled", "curve_hbm": "ai"},
    {"front_end_split": "pooled", "curve_ai": "n3", "smic_op": "litho", "overlay_mode": "linear"},
    {"curve_ai": "n3", "curve_rest": "n16", "overlay_mode": "linear"},
]


def _cfg(cfg, s):
    return cfg if s == "default" else _with(cfg, cfg["variants"][s] if isinstance(s, str) else s)


@pytest.mark.parametrize("setting", SETTINGS, ids=str)
def test_curve_listing_is_what_the_model_reads(setting):
    cfg, table, grid, P = _setup()
    c = _cfg(cfg, setting)
    p = _Track(batch.draw(P, 0))
    _runs(p, c, grid)
    curves = {k for k in table.index if k.startswith("curve.")}
    read = {k for k in p.seen if k.startswith("curve.")}
    listed = {k for k in unread_rows(c, table.index) if k.startswith("curve.")}
    assert listed == curves - read


def test_default_lists_the_n3_and_n16_curves():
    cfg, table, _, _ = _setup()
    u = unread_rows(cfg, table.index)
    for fam in ("n3", "n16", "g4"):
        rows = [k for k in table.index if k.startswith(f"curve.{fam}.")]
        assert rows and all(k in u for k in rows), fam
    n3 = unread_rows(_with(cfg, {"curve_ai": "n3"}), table.index)
    assert "curve.n3.focus.d50" not in n3 and "curve.n2.focus.d50" not in n3  # N+2 stays read: the reference curve
    n16 = unread_rows(_with(cfg, {"curve_rest": "n16"}), table.index)
    assert "curve.n16.cd.beta" not in n16 and "curve.n28.cd.beta" in n16


@pytest.mark.parametrize("setting", ["default", "curve_n3", "rest_n16", "front_end_pooled", "overlay_linear"], ids=str)
def test_unread_curves_move_no_output(setting):
    """Every listed curve row set to its range's low, then its high: the baseline and the bills are unchanged bit for bit."""
    cfg, table, grid, P = _setup()
    c = _cfg(cfg, setting)
    rows = [k for k in unread_rows(c, table.index) if k.startswith("curve.")]
    assert rows
    p = dict(batch.draw(P, 1))
    ref = _runs(dict(p), c, grid)
    for end in ("low", "high"):
        q = dict(p, **{k: float(table.loc[k, f"value_{end}"]) for k in rows})
        assert _same(ref, _runs(q, c, grid)), end
