"""Batch helpers: the model run on many draws at once.

The model's blocks (china.simulate, west.simulate) run one draw at a time; their batch twins (bchina.simulate, bwest.simulate) run N
draws in one call, with every per-draw quantity an array whose first axis is the draw. They compute the same thing: draw i of a batch
run equals the per-draw run on draw i (tests/test_batch_*.py check it, leaf by leaf, on every variant the canonical run uses).

A batch parameter set `P` is a values() dict in which each parameter that varies across the draws is an array of shape (N,), and
every other parameter is what values() gives it (a float or a string). P["_N"] is N. Batch outputs mirror the per-draw outputs'
structure: an array by step (T,) becomes (N, T); a number becomes (N,); a list of names by step (bind, limit) becomes an array of
strings (N, T).
"""

from __future__ import annotations

from typing import Any

import numpy as np

from .core import values


def values_batch(table, params, X) -> dict:
    """values(table, dict(zip(params, x))) for every row x of X (N x k), as one batch parameter set."""
    X = np.asarray(X, dtype=float)
    p = values(table)
    for j, k in enumerate(params):
        p[k] = np.ascontiguousarray(X[:, j])
    p["_N"] = len(X)
    return p


def draw(P: dict, i: int) -> dict:
    """The per-draw parameter dict of draw i of a batch parameter set (what values() gives for that draw's row)."""
    return {k: (v[i] if isinstance(v, np.ndarray) else v) for k, v in P.items() if k != "_N"}


def size(P: dict) -> int:
    """The number of draws in a batch parameter set (1 for a per-draw set)."""
    return int(P.get("_N", 1))


def stack(runs: list) -> Any:
    """Per-draw outputs (a list, one per draw, of the same nested structure) as one batch output: arrays gain a leading draw axis,
    numbers become (N,) arrays, lists of names become arrays of strings (N, T). Dicts are stacked key by key (keys of the first)."""
    first = runs[0]
    if isinstance(first, dict):
        return {k: stack([r[k] for r in runs]) for k in first}
    if isinstance(first, list):
        return np.array(runs, dtype=object if first and not isinstance(first[0], str) else None)
    if isinstance(first, (bool, np.bool_)):
        return np.array(runs, dtype=bool)
    if first is None or callable(first):
        return first
    return np.array([np.asarray(r) for r in runs])


def compare(batch: Any, runs: list, path: str = "", rtol: float = 0.0, atol: float = 0.0, missing_ok: bool = True) -> list[str]:
    """Every leaf of the per-draw outputs `runs` against the batch output `batch`: a list of the leaves that differ (empty: equal).
    Numbers: |a - b| <= atol + rtol |b| (0, 0: bit for bit; NaN equals NaN). Strings and booleans: exact. A leaf the batch output
    leaves out is skipped when missing_ok (batch runs keep only what is read downstream)."""
    first = runs[0]
    bad: list[str] = []
    if isinstance(first, dict):
        if not isinstance(batch, dict):
            return [f"{path}: not a dict in the batch output"]
        for k in first:
            if k not in batch:
                if not missing_ok:
                    bad.append(f"{path}.{k}: missing from the batch output")
                continue
            bad += compare(batch[k], [r[k] for r in runs], f"{path}.{k}", rtol, atol, missing_ok)
        return bad
    if first is None or callable(first):
        return bad
    ref = stack(runs)
    got = np.asarray(batch)
    if got.shape != ref.shape:
        try:
            got = np.broadcast_to(got, ref.shape)
        except ValueError:
            return [f"{path}: shape {got.shape} != {ref.shape}"]
    if ref.dtype.kind in "biuf" and got.dtype.kind in "biuf":
        a, b = got.astype(float), ref.astype(float)
        same = (a == b) | (np.isnan(a) & np.isnan(b)) | (np.abs(a - b) <= atol + rtol * np.abs(b))
        if not same.all():
            d = np.abs(a - b)[~same]
            bad.append(f"{path}: {int((~same).sum())} of {same.size} differ, largest |diff| {np.nanmax(d):.3e}")
        return bad
    same = got == ref
    if not np.all(same):
        bad.append(f"{path}: {int(np.size(same) - np.sum(same))} of {np.size(same)} differ (non-numeric)")
    return bad
