"""Runs shared across configurations (docs/perf/PLAN_2026-10-29.md, items 4, 9 and 11): model/sides.py's lists against the sources,
the China (West) runs of every robustness variant equal within its China (West) class, robustness's draws frame against the rule
before (series on every variant, every draw in one call), and the depth and held slices against phase2.ensemble. Equality is exact."""

import copy
import re

import numpy as np
import pandas as pd
import pytest
import yaml

from model import bchina, bseries, depthslices, heldslices, phase2, sides
from model.batch import values_batch
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return table, cfg, make_grid(cfg["horizon"])


def _p6(cfg):
    return dict(cfg, phase2=cfg["phase6"])


def _fresh():
    """Forget the memos keyed on a parameter set's identity (derived, bchina._pmemo): each run computed from scratch."""
    bseries._DERIVED.clear()
    bchina._PCACHE.clear()


def _same(a, b, path=""):
    """Exact equality of two block outputs (dicts, arrays, numbers, names); the West's held reference to its P is left out."""
    if isinstance(a, dict):
        assert isinstance(b, dict) and list(a) == list(b), path
        for k in a:
            if k != "_P":
                _same(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, (list, tuple)) and not (a and isinstance(a[0], (int, float, str, bool))):
        assert type(a) is type(b) and len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{path}[{i}]")
    elif isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        a, b = np.asarray(a), np.asarray(b)
        assert a.shape == b.shape and a.dtype == b.dtype, path
        assert np.array_equal(a, b, equal_nan=a.dtype.kind == "f"), path
    elif isinstance(a, float) and np.isnan(a):
        assert isinstance(b, float) and np.isnan(b), path
    else:
        assert a == b, path


# --- the lists -------------------------------------------------------------------------------------------------------------------


def test_side_lists_hold():
    """Every listed setting passes the check (none dropped), and neither code builds a model setting's name at run time but the
    West's west_<source>_inputs."""
    wo, co = sides.verified()
    assert wo == frozenset(sides.WEST_ONLY) and co == frozenset(sides.CHINA_ONLY)
    assert not set(sides.WEST_ONLY) & set(sides.CHINA_ONLY)
    china, west, _, _ = sides.sources()
    dyn = re.compile(r"""(?:\bm|model|cfg\["model"\]|\(cfg\.get\("model"\) or \{\}\))\.get\(f["']""")
    assert dyn.findall(china) == []
    assert all("west_{k}_inputs" in line for line in west.splitlines() if dyn.search(line))


def test_side_lists_cover_the_variants(setup):
    """The settings the phase-6 robustness variants change, each on one list or kept in both keys; a setting on a list is named by
    the code of its own side."""
    _, cfg, _ = setup
    china, west, _, _ = sides.sources()
    for k in sides.WEST_ONLY:
        assert k in sides.tokens(west), k
    for k in sides.CHINA_ONLY:
        assert k in sides.tokens(china), k


def test_rows_unread(setup):
    """The retaliation rows are never read by China; the etch rows never by the West (the held slices' rows)."""
    _, cfg, _ = setup
    c6 = _p6(cfg)
    assert sides.rows_unread("China", c6) == ("retal.",)
    assert sides.rows_unread("West", c6) == ("etch.", "svc.")
    for m in sides.CHINA_MODULES:
        assert not any(re.search(r"\bretal\b", s) for s in sides.code_strings(open(f"model/{m}.py").read())), m


# --- every class's runs equal ----------------------------------------------------------------------------------------------------


def _classes(c6, key):
    out: dict = {}
    for b in c6["robustness"]["bottleneck_modes"]:
        for s in c6["phase2"]["specs"]:
            c = variant_cfg(c6, s, b)
            out.setdefault((c["model"].get("draws") == "uniform", key(c["model"])), []).append(c)
    return [cs for cs in out.values() if len(cs) > 1]


def _P(table, c6, n, seed=7):
    params, X = sample(table, n, seed, *sampling_args(c6))
    _, X_u = sample(table, n, seed, *sampling_args(variant_cfg(c6, "draws_uniform")))
    return values_batch(table, params, X), values_batch(table, params, X_u)


@pytest.mark.slow
def test_china_runs_equal_within_each_class(setup):
    """Every phase-6 robustness variant: its China runs (the baseline and every allied text of the claims' pairs) equal its China
    class's first member's, bit for bit, on every output key."""
    table, cfg, grid = setup
    c6 = _p6(cfg)
    P, P_u = _P(table, c6, 4)
    names = list(dict.fromkeys(a for a, _ in c6["phase2"]["robust_pairs"]))
    classes = _classes(c6, sides.china_key)
    assert sum(len(cs) for cs in classes) >= 90
    for cs in classes:
        ref = None
        for c in cs:
            _fresh()
            p = bseries.derived(P_u if c["model"].get("draws") == "uniform" else P, c)
            allied = phase2.specs(c)[0]
            base = bseries._china(p, c, grid)
            runs = [base] + [bseries._china(p, c, grid, allied[a], base) for a in names]
            if ref is None:
                ref = runs
            else:
                _same(runs, ref, str(c["model"].get("bottleneck_mode")))


@pytest.mark.slow
def test_west_runs_equal_within_each_class(setup):
    """Every phase-6 robustness variant: its West runs (the baseline and every retaliation text of the claims' pairs, with the
    sunset) equal its West class's first member's."""
    table, cfg, grid = setup
    c6 = _p6(cfg)
    P, P_u = _P(table, c6, 4)
    _, retaliation, _ = phase2.specs(c6)
    texts = [(r, s) for r in dict.fromkeys(r for _, r in c6["phase2"]["robust_pairs"]) for s in (False, True)]
    for cs in _classes(c6, sides.west_key):
        ref = None
        for c in cs:
            _fresh()
            p = bseries.derived(P_u if c["model"].get("draws") == "uniform" else P, c)
            base = bseries._west(p, c, grid)
            runs = [base] + [bseries._west(p, c, grid, {**retaliation[r], "sunset": s}, base) for r, s in texts]
            if ref is None:
                ref = runs
            else:
                _same(runs, ref)


# --- robustness: the draws frame against the rule before ---------------------------------------------------------------------------


def _robust_before(table, cfg, grid, params, X, X_u, variants, pairs, ks):
    """bseries.robust_draws as it was before the sharing (series on every variant, every draw in one call)."""
    P = values_batch(table, params, X)
    P_u = values_batch(table, params, X_u) if X_u is not None else P
    n, V = len(X), len(variants)
    bound, regime, vals, cols = np.zeros((V, n), bool), np.empty((V, n), dtype=object), None, None
    for j, (b, s) in enumerate(variants):
        c = variant_cfg(cfg, s, b)
        _fresh()  # nothing shared across variants, as before
        out, info = bseries.series(P_u if c["model"].get("draws") == "uniform" else P, c, grid, pairs)
        bound[j], regime[j] = info["china_power_bound"].to_numpy(), info["regime"].to_numpy()
        names = [f"{a}|{r}|{m}|{k}" for (a, r) in out for m in bseries.MEASURES for k in ks]
        if vals is None:
            cols, vals = names, np.empty((V, n, len(names)))
        vals[j] = np.column_stack([out[a, r][f"relative_{m}"][:, k] for (a, r) in out for m in bseries.MEASURES for k in ks])
    data = {
        "draw": np.repeat(np.arange(n), V),
        "bottleneck_mode": np.array([b for b, _ in variants] * n, dtype=object),
        "spec": np.array([s for _, s in variants] * n, dtype=object),
        "china_power_bound": bound.T.reshape(-1),
        "regime": regime.T.reshape(-1),
    }
    return pd.concat([pd.DataFrame(data), pd.DataFrame(vals.transpose(1, 0, 2).reshape(n * V, -1), columns=cols)], axis=1)


SPECS = [
    "default",
    "west_p2",
    "no_west_hardware",
    "west_no_perf_growth",
    "tc_depth_shared",
    "west_perf_embodied",
    "p_high",
    "phase5",
    "spec_v1",
    "draws_uniform",
    "fixed_life",
    "cert_CA",
    "nonfab_merged",
    "stock_all",
]


@pytest.mark.parametrize("block", [250, 7])
def test_robust_draws_equal_the_rule_before(setup, monkeypatch, block):
    """robust_draws on a subset of the specs (West-only, China-only, both, uniform draws) under two bottleneck rules, in one block
    and in blocks of 7 draws: the frame equal, column for column, to series on every variant."""
    table, cfg, grid = setup
    c6 = copy.deepcopy(_p6(cfg))
    c6["morris"]["workers"] = 1
    monkeypatch.setattr(bseries, "ROBUST_BLOCK", block)
    variants = [(b, s) for b in ("min", "yield") for s in SPECS]
    pairs, ks = [tuple(x) for x in c6["phase2"]["robust_pairs"]], c6["phase2"]["claim_quarters"]
    params, X = sample(table, 16, 3, *sampling_args(c6))
    _, X_u = sample(table, 16, 3, *sampling_args(variant_cfg(c6, "draws_uniform")))
    got = bseries.robust_draws(table, c6, grid, params, X, X_u, variants, pairs, ks)
    ref = _robust_before(table, c6, grid, params, X, X_u, variants, pairs, ks)
    pd.testing.assert_frame_equal(got, ref, check_exact=True)


# --- robustness's outputs: the narrow table and the Parquet written from it --------------------------------------------------------


@pytest.mark.slow
def test_robustness_outputs_equal_the_rule_before(setup, tmp_path):
    """phase2.robustness(joined=False) and run.write_robust_draws: the Parquet file byte for byte what draws.join(X).to_parquet
    wrote, and mechanism_effects on the narrow table the same as on the joined one."""
    from model import p4out, ties
    from model.run import write_robust_draws

    table, cfg, grid = setup
    c6 = copy.deepcopy(_p6(cfg))
    c6["stochastic"]["draws"], c6["morris"]["workers"] = 12, 1
    c6["robustness"] = dict(c6["robustness"], bottleneck_modes=["min", "ces"])
    c6["phase2"] = dict(c6["phase2"], specs=["default", "west_p2", "p_high", "draws_uniform", "no_surge"])
    shares, joined = phase2.robustness(table, c6, grid)
    shares2, narrow, X, params = phase2.robustness(table, c6, grid, joined=False)
    pd.testing.assert_frame_equal(shares, shares2, check_exact=True)
    pd.testing.assert_frame_equal(joined, narrow.join(pd.DataFrame(X, columns=params), on="draw"), check_exact=True)
    joined.to_parquet(tmp_path / "before.parquet", index=False)
    write_robust_draws(narrow, X, params, tmp_path / "after.parquet")
    assert (tmp_path / "before.parquet").read_bytes() == (tmp_path / "after.parquet").read_bytes()
    pairs, ks, specs = [tuple(x) for x in c6["phase2"]["robust_pairs"]], c6["phase2"]["claim_quarters"], c6["phase2"]["specs"][1:]
    a = p4out.mechanism_effects(joined, pairs, ks, specs, ties.tol(cfg))
    b = p4out.mechanism_effects(narrow, pairs, ks, specs, ties.tol(cfg))
    pd.testing.assert_frame_equal(a, b, check_exact=True)


def _p6robust_cfg(cfg, n):
    c = copy.deepcopy(cfg)
    c["stochastic"]["draws"], c["morris"]["workers"] = n, 1
    c["robustness"] = dict(c["robustness"], bottleneck_modes=["min", "ces"])
    c["phase6"] = dict(c["phase6"], specs=["default", "west_p2", "surge", "p_high", "draws_uniform", "no_surge"])
    return c


@pytest.mark.slow
def test_p6robust_streamed_equals_the_frame(setup, tmp_path):
    """model.run.p6robust (the variants streamed, docs/perf/PERF_LOG.md) against the rule before (phase2.robustness's frame,
    p4out.mechanism_effects on it, write_robust_draws): ROBUSTNESS.csv, mechanism_effects6.csv and p6_robustness_draws.parquet byte
    for byte; with robustness.table_draws, the draws table is the frame's first draws."""
    from model import p4out, run, ties

    table, cfg, grid = setup
    c = _p6robust_cfg(cfg, 12)
    c6 = dict(c, phase2=c["phase6"])
    shares, draws, X, params = phase2.robustness(table, c6, grid, joined=False)
    (tmp_path / "before").mkdir()
    (tmp_path / "after").mkdir()
    shares.to_csv(tmp_path / "before" / "ROBUSTNESS.csv", index=False)
    pairs, ks = [tuple(x) for x in c6["phase2"]["robust_pairs"]], c6["phase2"]["claim_quarters"]
    p4out.mechanism_effects(draws, pairs, ks, c6["phase2"]["specs"][1:], ties.tol(c)).to_csv(tmp_path / "before" / "mechanism_effects6.csv", index=False)
    run.write_robust_draws(draws, X, params, tmp_path / "before" / "p6_robustness_draws.parquet")
    got = run.p6robust(table, c, grid, tmp_path / "after")
    pd.testing.assert_frame_equal(got, shares, check_exact=True)
    for f in ("ROBUSTNESS.csv", "mechanism_effects6.csv", "p6_robustness_draws.parquet"):
        assert (tmp_path / "before" / f).read_bytes() == (tmp_path / "after" / f).read_bytes(), f
    c["robustness"]["table_draws"] = 5
    (tmp_path / "first").mkdir()
    run.p6robust(table, c, grid, tmp_path / "first")
    first = pd.read_parquet(tmp_path / "first" / "p6_robustness_draws.parquet")
    pd.testing.assert_frame_equal(first, draws[draws.draw < 5].join(pd.DataFrame(X, columns=params), on="draw"), check_exact=True)
    assert (tmp_path / "first" / "ROBUSTNESS.csv").read_bytes() == (tmp_path / "before" / "ROBUSTNESS.csv").read_bytes()


def test_robust_table_draws_stops_a_table_too_large():
    """robust_table_draws: every draw where the table fits, robustness.table_draws where it is set, and an error at the run's start
    where the whole table would not fit (100,000 draws at the canonical config: 125 GB)."""
    from model import run

    cfg = yaml.safe_load(open("configs/toy.yaml"))
    assert run.robust_table_draws(cfg) == cfg["stochastic"]["draws"]
    big = copy.deepcopy(cfg)
    big["stochastic"]["draws"] = 100_000
    with pytest.raises(ValueError, match="robustness.table_draws"):
        run.robust_table_draws(big)
    big["robustness"]["table_draws"] = 1000
    assert run.robust_table_draws(big) == 1000


# --- the depth and held slices ------------------------------------------------------------------------------------------------------


def _small(cfg, n):
    c = copy.deepcopy(cfg)
    c["stochastic"]["draws"], c["morris"]["workers"] = n, 1
    return c


@pytest.mark.slow
def test_depth_slices_equal_the_ensembles(setup, monkeypatch):
    """hcdepth's settings (the drawn depth and three held ones), China run once: each equal to phase2.ensemble's relative delay."""
    table, cfg, grid = setup
    c = _small(cfg, 8)
    c["depth_slices"] = dict(c["depth_slices"], depths=[0.5, 0.9], flip_grid=[0.7])
    owners, before = [], bseries._owners
    monkeypatch.setattr(bseries, "_owners", lambda Ps, cfgs, side: owners.append((side, before(Ps, cfgs, side))) or owners[-1][1])
    got, pairs = depthslices.run_settings(table, c, grid)
    assert owners == [("China", [0, 0, 0, 0]), ("West", [0, 1, 2, 3])]  # China once, the West at each depth
    monkeypatch.setattr(bseries, "relative_settings", None)  # the rule before: one ensemble per setting
    ref, pairs2 = depthslices.run_settings(table, c, grid)
    assert pairs == pairs2 and list(got) == list(ref)
    for d in ref:
        for p in pairs:
            assert np.array_equal(got[d][p], ref[d][p]), (d, p)


@pytest.mark.slow
def test_held_slices_equal_the_ensembles(setup, monkeypatch, tmp_path):
    """hcheld (etch.headroom, then the fade floor under its flag, held: the West run once a block; the drawn setting hcdepth's) equal
    to one ensemble per setting."""
    table, cfg, grid = setup
    c = _small(cfg, 8)
    c["depth_slices"] = dict(c["depth_slices"], depths=[0.5], flip_grid=[])
    b0, b1 = c["held_slices"]["blocks"][:2]
    c["held_slices"] = dict(c["held_slices"], blocks=[dict(b0, values=[0.75, 1.3]), dict(b1, values=[0.0, 0.6])])
    prior: dict = {}
    depthslices.write(table, c, grid, tmp_path, prior)
    assert heldslices.drawn(table, c, grid, [tuple(p) for p in c["held_slices"]["pairs"]], prior) is not None
    owners, before = [], bseries._owners
    monkeypatch.setattr(bseries, "_owners", lambda Ps, cfgs, side: owners.append((side, before(Ps, cfgs, side))) or owners[-1][1])
    got = heldslices.write(table, c, grid, tmp_path, prior)
    assert owners == [("China", [0, 1]), ("West", [0, 0])] * 2  # the West once a block (etch, svc: China's rows)
    monkeypatch.setattr(bseries, "relative_settings", None)
    ref = heldslices.write(table, c, grid, tmp_path)
    pd.testing.assert_frame_equal(got, ref, check_exact=True)


def test_write_robust_draws_with_nan(tmp_path):
    """The Parquet writer on a table with NaN (written as null, as pandas writes it) and without: the bytes pandas writes."""
    from model.run import write_robust_draws

    rng = np.random.default_rng(0)
    n, V = 5, 3
    vals = rng.normal(size=(n * V, 4))
    vals[2, 1] = np.nan
    draws = pd.DataFrame(vals, columns=[f"M|TC|installed|{k}" for k in range(4)])
    for name, x in reversed(
        list(
            {
                "draw": np.repeat(np.arange(n), V),
                "bottleneck_mode": np.array(["min", "ces", "yield"] * n, dtype=object),
                "spec": np.array(["default"] * n * V, dtype=object),
                "china_power_bound": rng.random(n * V) < 0.5,
                "regime": np.array(["hbm", "litho", "etch"] * n, dtype=object),
            }.items()
        )
    ):
        draws.insert(0, name, x)
    X = rng.normal(size=(n, 3))
    X[1, 2] = np.nan
    params = ["a.x", "b.y", "c.z"]
    for d in (draws, draws.fillna(0.0)):
        d.join(pd.DataFrame(X, columns=params), on="draw").to_parquet(tmp_path / "ref.parquet", index=False)
        write_robust_draws(d, X, params, tmp_path / "got.parquet")
        assert (tmp_path / "ref.parquet").read_bytes() == (tmp_path / "got.parquet").read_bytes()
