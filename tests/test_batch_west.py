"""The batch twin of the West block (model/bwest.py) against the per-draw block (model/west.py): draw i of a batch run equals
west.simulate on draw i, leaf by leaf, bit for bit (rtol 0, atol 0), for every configuration and retaliation text the canonical run
uses (bwest.coverage), on draws sampled as the run samples them, plus constructed draws at the edges. The fast tests cover the
default with every retaliation text, the segments block and the edges; the full sweep is marked slow."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, west
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[1]
N = 24
SEED = 11


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _draws(table, cfg, n=N, seed=SEED):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _check(P, cfg, grid, texts):
    """The batch baseline and each text's scenario run against the per-draw runs: the leaves that differ (none expected)."""
    n = batch.size(P)
    bb = bwest.simulate(P, cfg, grid)
    bases = [west.simulate(batch.draw(P, i), cfg, grid) for i in range(n)]
    bad = [f"baseline {x}" for x in batch.compare(bb, bases)]
    for label, cz in texts:
        sb = bwest.simulate(P, cfg, grid, cz, base=bb)
        ss = [west.simulate(batch.draw(P, i), cfg, grid, cz, base=bases[i]) for i in range(n)]
        bad += [f"{label}: {x}" for x in batch.compare(sb, ss)]
    return bad


def _distinct(cfg):
    """bwest.coverage's configurations, one per distinct set of West settings and draw family (others run the same West model)."""
    cfgs, _ = bwest.coverage(cfg)
    seen = {}
    for label, c in cfgs:
        seen.setdefault(bwest.west_flags(c) + (str(c["model"].get("draws")),), (label, c))
    return list(seen.values())


def test_west_flags_name_every_west_setting(setup):
    """BUG-02 (D-RS-AUD-01): configurations that differ in a setting the West block reads (subtier_shares, retal_rows, gallium_share,
    tc_cells, retal_depth, node_depth) have different west_flags: a scenario run reuses its baseline's paths only under equal flags,
    and _distinct dedupes the sweep on them (retal_depth_increment and tc_cells_shared were folded into the default before)."""
    cfg, _, _ = setup
    from model.scenarios import variant_cfg

    for v in ("subtier_additive", "retal_depth_increment", "node_depth_stated", "tc_cells_shared", "retal_v2"):
        assert bwest.west_flags(variant_cfg(cfg, v)) != bwest.west_flags(cfg), v
    # gallium_share: set directly on the default (its named variant was removed with the variants that crash, BUG-04)
    assert cfg["model"]["gallium_share"] != "split"
    split = cfg | {"model": cfg["model"] | {"gallium_share": "split"}}
    assert bwest.west_flags(split) != bwest.west_flags(cfg), "gallium_share"
    labels = [label for label, _ in _distinct(cfg)]
    assert any("retal_depth_increment" in x for x in labels) and any("tc_cells_shared" in x for x in labels)


def test_pairwise_sum_is_numpys():
    """_Pairwise (and _head8 on arrays zero past 8 rows) give np.sum of each column's first n terms, bit for bit."""
    rng = np.random.default_rng(0)
    for W in (1, 7, 8, 9, 23, 40, 64, 128):
        A = rng.standard_normal((W, 200)) * 10.0 ** rng.uniform(-6, 6, (W, 200))
        n = rng.integers(0, W + 1, 200)
        got = bwest._psum(A, n)
        assert all(got[i] == A[: n[i], i].sum() for i in range(200)), W
    A = np.zeros((40, 200))
    A[:8] = rng.random((8, 200))
    n = rng.integers(1, 41, 200)
    got = bwest._head8(A, n)
    assert all(got[i] == A[: n[i], i].sum() for i in range(200))


def test_every_configuration_supported(setup):
    """The canonical run falls back nowhere: every configuration and retaliation text is covered."""
    cfg, _, _ = setup
    cfgs, texts = bwest.coverage(cfg)
    assert len(cfgs) > 100 and len(texts) == 2 * len(cfg["phase6"]["retaliation"])
    assert all(bwest.supports(c, cz) for _, c in cfgs for _, cz in texts)


def test_default_every_text(setup):
    """The default West block, its baseline and every retaliation text (with run_pairs' sunset False, as every phase-6 text has)."""
    cfg, table, grid = setup
    _, texts = bwest.coverage(cfg)
    assert _check(_draws(table, cfg), cfg, grid, [x for x in texts if x[1]["sunset"] is False]) == []


def test_default_sunset_and_segments(setup):
    """Retaliation that lapses at the sunset, and the segments block (west_segments, spec_v1) on every text."""
    cfg, table, grid = setup
    _, texts = bwest.coverage(cfg)
    P = _draws(table, cfg, 12)
    assert _check(P, cfg, grid, [x for x in texts if x[1]["sunset"] is True and x[0].split()[0] in ("TC", "TCf", "R3")]) == []
    from model.scenarios import variant_cfg

    for spec in ("west_segments", "spec_v1"):
        c = variant_cfg(cfg, spec)
        assert _check(_draws(table, c, 12), c, grid, texts) == [], spec


def test_edges(setup):
    """Constructed draws: the fold drawn and not (TCf's relief), a gate ceiling that binds and one that does not, the cut at the first
    and the last quarter it can start, the shortest and longest fleet life and hardware lead, a use share of 1 (installed compute in
    use) and the extremes of the drawn West rows."""
    cfg, table, grid = setup
    P = _draws(table, cfg, 16, seed=3)
    k = np.arange(16)
    P["fold.u"] = np.where(k % 2 == 0, 0.01, 0.99)  # relief drawn in the even draws only
    P["fold.prob"] = np.full(16, 0.5)
    P["west.gate_growth"] = np.where(k % 4 < 2, 0.09, -0.02)  # fast growth under a low ceiling binds
    P["west.gate_ceiling"] = np.where(k % 4 < 2, 3.8, 10.3)
    P["scenario.cut_start_q"] = np.where(k % 3 == 0, -0.49, np.where(k % 3 == 1, 5.49, 2.5))  # 0, 5, and a tie rounding to 2
    P["west.hw_life_q"] = np.where(k < 8, 16.0, 40.0)
    P["west.hw.chips.lead_q"] = np.where(k % 2 == 0, 1.0, 6.0)
    P["west.hw.optics.lead_q"] = np.where(k % 2 == 0, 0.51, 4.0)
    P["west.use_share"] = np.where(k % 5 == 0, 1.0, P["west.use_share"])
    P["retal.TC.depth"] = np.where(k % 7 == 0, 0.0, P["retal.TC.depth"])  # a cut that never bites
    Pd = bwest.derived(P, cfg)
    growth = bwest._gate_path(Pd, cfg, grid, np.minimum(1.0, bwest._vec(P["west.site_gate_ratio"], 16)), 16)
    plain = (1 + P["west.gate_growth"])[:, None] ** (np.arange(grid.n) * grid.dt_q)
    bound = (growth != plain).any(axis=1)
    assert bound.any() and not bound.all()  # the ceiling binds in some draws, not in others
    _, texts = bwest.coverage(cfg)
    assert _check(P, cfg, grid, [x for x in texts if x[0].split()[0] in ("TC", "TCf", "R4", "R3NL")]) == []


@pytest.mark.slow
@pytest.mark.parametrize("which", range(45))  # BUG-02: 45 distinct (retal_depth_increment, tc_cells_shared)
def test_full_sweep(setup, which):
    """Every distinct West configuration of the canonical run (bwest.coverage) with every retaliation text, sunset True and False."""
    cfg, table, grid = setup
    configs = _distinct(cfg)
    if which >= len(configs):
        pytest.skip("fewer distinct configurations")
    label, c = configs[which]
    _, texts = bwest.coverage(cfg)
    assert _check(_draws(table, c), c, grid, texts) == [], label


def test_sweep_size(setup):
    """test_full_sweep's 45 slots cover every distinct configuration."""
    cfg, _, _ = setup
    assert len(_distinct(cfg)) <= 45


def test_lean(setup):
    """lean keeps what is read downstream, the same values, and a lean baseline serves a scenario run as a full one does."""
    cfg, table, grid = setup
    cfg = cfg | {"model": cfg["model"] | cfg["variants"]["west_core_buildout"]}  # D-RS-C2-14: bwest's own lean sets (the core's: test_west_core)
    _, texts = bwest.coverage(cfg)
    cz = dict(texts)["TC sunset False"]
    P = _draws(table, cfg, 8)
    full_b, lean_b = bwest.simulate(P, cfg, grid), bwest.simulate(P, cfg, grid, lean=True)
    assert set(lean_b) == set(bwest.READ_BASE) & set(full_b)
    full, lean = bwest.simulate(P, cfg, grid, cz, base=full_b), bwest.simulate(P, cfg, grid, cz, base=lean_b, lean=True)
    assert set(lean) == set(bwest.READ) & set(full)
    public = {k: v for k, v in full.items() if not k.startswith("_")}
    assert batch.compare(lean, [batch.draw(public, i) for i in range(8)]) == []
    assert all(np.array_equal(lean[k], full[k]) for k in ("C", "C_used", "bind", "N_W"))
