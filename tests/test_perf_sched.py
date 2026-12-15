"""PLAN_2026-10-29 items 3, 6 and 7: the pool size from MATCH_WORKERS (model.bseries.env_workers / workers), the reports' cached reads
of the robustness draws (pipeline.reports.history_idle) against the reads they replace, and the forkserver pools (bseries.pool)."""

import multiprocessing as mp
import os

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from model import bseries
from pipeline.reports import decision_brief as DB
from pipeline.reports import history_idle as HI

# --- MATCH_WORKERS -------------------------------------------------------------------------------------------------------


def test_env_workers(monkeypatch):
    monkeypatch.delenv("MATCH_WORKERS", raising=False)
    assert bseries.env_workers() is None
    for v, n in (("3", 3), (" 4 ", 4), ("1", 1)):
        monkeypatch.setenv("MATCH_WORKERS", v)
        assert bseries.env_workers() == n
    monkeypatch.setenv("MATCH_WORKERS", "")
    assert bseries.env_workers() is None
    for bad in ("0", "-2", "x", "2.5"):
        monkeypatch.setenv("MATCH_WORKERS", bad)
        with pytest.raises(ValueError, match="MATCH_WORKERS"):
            bseries.env_workers()


def test_workers_precedence(monkeypatch):
    cfg = {"morris": {"workers": 2}}
    monkeypatch.delenv("MATCH_WORKERS", raising=False)
    assert bseries.workers(cfg) == 2
    assert bseries.workers({"morris": {"workers": None}}) == (os.cpu_count() or 1)
    monkeypatch.setenv("MATCH_WORKERS", "5")
    assert bseries.workers(cfg) == 5
    assert bseries.workers({"morris": {}}) == 5


def test_env_workers_ignored_in_a_pool_worker(monkeypatch):
    """A pool's worker inherits the variable but runs its share inline (p6out._inline): the config's workers=1 holds there."""
    monkeypatch.setenv("MATCH_WORKERS", "6")
    monkeypatch.setattr(mp, "parent_process", lambda: object())
    assert bseries.env_workers() is None
    assert bseries.workers({"morris": {"workers": 1}}) == 1


def test_blocks_cover_in_order():
    """Whatever the pool size, the blocks cover 0..n contiguously and in order (each draw's result does not depend on its block)."""
    for n in (1, 7, 50, 1000, 1001):
        for w in (1, 2, 3, 4, 8, 10):
            for cap in (None, 200):
                b = bseries.blocks(n, w, cap)
                assert b[0][0] == 0 and b[-1][1] == n and all(x[1] == y[0] for x, y in zip(b, b[1:]))


# --- forkserver pools ----------------------------------------------------------------------------------------------------


def _scaled(x):
    from model.scenarios import _CONTEXT

    return np.sqrt(np.arange(x, x + 5, dtype=float)) * _CONTEXT[0], os.getpid()


def test_bmap_forkserver_same_results(monkeypatch):
    tasks = list(range(6))
    monkeypatch.setenv("MATCH_FORKSERVER", "1")
    fs = bseries.bmap(_scaled, tasks, (1.7,), 2)
    monkeypatch.setenv("MATCH_FORKSERVER", "0")
    sp = bseries.bmap(_scaled, tasks, (1.7,), 2)
    one = bseries.bmap(_scaled, tasks, (1.7,), 1)
    for a, b, c in zip(fs, sp, one):
        assert np.array_equal(a[0], b[0]) and np.array_equal(a[0], c[0])
    assert all(r[1] != os.getpid() for r in fs)  # the tasks ran in the pool's workers


# --- the reports' cached reads -------------------------------------------------------------------------------------------


def _old_spec_draws(run_dir, spec, mode, allied="M", retaliation="TC", qs=(16, 28)):
    """history_idle.spec_draws before the cache (the reference)."""
    f = run_dir / "outputs" / "robustness_draws.parquet"
    if not f.exists():
        return None
    names = set(pq.ParquetFile(f).schema_arrow.names)
    cols = [f"{allied}|{retaliation}|installed|{q}" for q in qs]
    if not set(cols) <= names:
        return None
    d = pq.read_table(f, columns=["spec", "bottleneck_mode", "draw"] + cols, filters=[("spec", "==", spec), ("bottleneck_mode", "==", mode)]).to_pandas()
    if not len(d):
        return None
    d = d.sort_values("draw")
    return {q: d[c].to_numpy(dtype=float) for q, c in zip(qs, cols)}


def _old_spec_medians(run_dir, q=16, mode="min"):
    f = run_dir / "outputs" / "robustness_draws.parquet"
    if not f.exists():
        return None
    names = set(pq.ParquetFile(f).schema_arrow.names)
    cols = [c for c in (f"{a}|{r}|installed|{q}" for _, _, _, a, r in DB.PAIRS) if c in names]
    if not cols:
        return None
    d = pq.read_table(f, columns=["spec", "bottleneck_mode"] + cols, filters=[("bottleneck_mode", "==", mode)]).to_pandas()
    m = d.groupby("spec")[cols].median()
    out = m.reset_index().melt(id_vars="spec", var_name="col", value_name="median")
    parts = out.col.str.split("|", expand=True)
    return out.assign(allied=parts[0], retaliation=parts[1])[["spec", "allied", "retaliation", "median"]]


def _write(run_dir, seed, n=60):
    """A small robustness draws file: interleaved specs and modes, draws out of order, a null spec, a duplicated draw, a NaN."""
    rng = np.random.default_rng(seed)
    specs = ["default", "idle_tools", "cert_none", None]
    rows = [(s, m, d) for d in rng.permutation(n) for s in specs for m in ("min", "share")]
    rows.append(("idle_tools", "min", 3))  # a tie on draw
    spec, mode, draw = map(list, zip(*rows))
    data = {"draw": pa.array(draw, pa.int64()), "bottleneck_mode": pa.array(mode, pa.string()), "spec": pa.array(spec, pa.string())}
    for _, _, _, a, r in DB.PAIRS[:4]:  # some pairs present, some absent
        for q in (8, 16, 28):
            x = rng.normal(2, 3, len(rows))
            x[rng.integers(len(rows))] = np.nan
            data[f"{a}|{r}|installed|{q}"] = pa.array(x)
    (run_dir / "outputs").mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(data), run_dir / "outputs" / "robustness_draws.parquet", row_group_size=97)


@pytest.mark.parametrize("seed", [0, 1])
def test_cached_reads_match_the_reads_they_replace(tmp_path, seed):
    _write(tmp_path, seed)
    for _ in range(2):  # the second pass from the cache
        for spec in ("default", "idle_tools", "cert_none", "absent"):
            for mode in ("min", "share", "absent"):
                for allied, ret, qs in (("M", "TC", (16, 28)), ("M-mix", "TC", (16,)), ("M-full", "TC", (16,)), ("M-fold", "TCf", (8, 16))):
                    new = HI.spec_draws(tmp_path, spec, mode, allied, ret, qs)
                    old = _old_spec_draws(tmp_path, spec, mode, allied, ret, qs)
                    assert (new is None) == (old is None), (spec, mode, allied)
                    if old is not None:
                        assert list(new) == list(old)
                        for q in old:
                            assert new[q].dtype == old[q].dtype and np.array_equal(new[q], old[q], equal_nan=True)
        for q in (8, 16, 28, 40):
            for mode in ("min", "share"):  # (a mode with no rows fails in both, at the melt)
                new, old = DB.spec_medians(tmp_path, q, mode), _old_spec_medians(tmp_path, q, mode)
                assert (new is None) == (old is None)
                if old is not None:
                    pd.testing.assert_frame_equal(new, old, check_exact=True)
    a = HI.spec_draws(tmp_path, "default", "min")
    a[16][:] = -1.0  # a caller's change does not reach the cache
    assert np.array_equal(HI.spec_draws(tmp_path, "default", "min")[16], _old_spec_draws(tmp_path, "default", "min")[16], equal_nan=True)


def test_cache_follows_a_rewritten_file(tmp_path):
    _write(tmp_path, 0)
    first = HI.spec_draws(tmp_path, "default", "min")
    f = tmp_path / "outputs" / "robustness_draws.parquet"
    st = f.stat()
    _write(tmp_path, 5)
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))  # a later time stamp even on a coarse clock
    second = HI.spec_draws(tmp_path, "default", "min")
    assert not np.array_equal(first[16], second[16], equal_nan=True)
    assert np.array_equal(second[16], _old_spec_draws(tmp_path, "default", "min")[16], equal_nan=True)
    assert HI.spec_draws(tmp_path / "missing", "default", "min") is None


def test_rebind_with_claim_lows_matches_the_scan():
    """verdicts_md.rebind from the one-pass lookup (claim_lows) gives the text the per-claim scan gives."""
    from pipeline.reports import verdicts_md as VM

    rng = np.random.default_rng(3)
    n = 400
    shares = pd.DataFrame(
        dict(
            claim=rng.choice(["a > 1", "b > 3", "c"], n),
            spec=rng.choice(["default", "s1", "s2", "s3"], n),
            condition=rng.choice(["all draws", "regime x"], n),
            share=rng.random(n).round(3),
        )
    )
    texts = ["default (0.34); s1 (0.12)", "s2 (0.5)", "unknown (0.2); s3 (0.1)", "no match here", None]
    for frame in (shares, shares.drop(columns="condition")):
        lows = VM.claim_lows(frame)
        for claim in ("a > 1", "b > 3", "c", "absent"):
            for t in texts:
                assert VM.rebind(t, frame, claim, lows) == VM.rebind(t, frame, claim)
