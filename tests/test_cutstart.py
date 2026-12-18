"""D-RS-CUTSTART-01 (the owner's ruling, 9 Dec): no lever starts before the run's enactment draw + 150 days.

- every run's first lever quarter (the engines' cut quarter; every lever starts there or later) starts on or after the run's
  enactment + 150 days, on the toy sample and on grid.build's batch parameter set (which joins the enactment's module draw);
- the variant cut_start_legacy reproduces 7cb3c624's draw bit for bit (core.sample as it was, loaded from git);
- every column but scenario.cut_start_q is bit-identical between the two rules, draw for draw, and in rows= blocks;
- the map is the old draw conditioned on the floor: monotone in the old draw, equal weight on each permitted quarter, high unchanged;
- the batch delay layer equals the per-draw one on the new draws (bit for bit);
- the replicate snapshot of cut_start_legacy is a byte copy of the default's _cov239c snapshot, and the new default's is a new file.
"""

from __future__ import annotations

import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import core
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
OLD = "7cb3c624"
N = 2000


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    table = core.apply_overrides(core.load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, core.make_grid(cfg["horizon"])


@pytest.fixture(scope="module")
def draws(setup):
    cfg, table, _ = setup
    names, X = core.sample(table, N, 1, *core.sampling_args(cfg))
    _, XL = core.sample(table, N, 1, *core.sampling_args(variant_cfg(cfg, "cut_start_legacy")))
    return names, X, XL


def _enactment(cfg, n, seed=1):
    from draws.index import module_matrix
    from pipeline.restructure import policy_run as pr

    mt = pr.module_table()
    mn, MX = module_matrix(pr.MODULE, mt, cfg, seeds=[seed], n=n)
    return MX[:, mn.index("ndaa10323.enact_q")], float(mt.value_central["ndaa10323.rule_q"])


def test_default_is_statutory_and_legacy_is_a_variant(setup):
    cfg, _, _ = setup
    assert cfg["model"]["cut_start_floor"] == "statutory"
    assert cfg["variants"]["cut_start_legacy"] == {"cut_start_floor": "none"}
    assert core.sampling_args(cfg)[6] == "statutory"
    assert core.sampling_args(variant_cfg(cfg, "cut_start_legacy"))[6] is None
    assert core.cut_floor({"model": {}}) is None  # a config without the key: the draw before


def test_every_run_starts_on_or_after_enactment_plus_150_days(setup, draws):
    cfg, table, grid = setup
    names, X, _ = draws
    enact, after = _enactment(cfg, N)
    assert after == pytest.approx(150 / 91.3125, abs=1e-4)
    date = enact + after  # quarters after 2027Q1
    cut = np.array([grid.cut_step({"scenario.cut_start_q": x}) for x in X[:, names.index("scenario.cut_start_q")]]) // grid.spq
    assert np.all(cut >= date), f"{np.sum(cut < date)} runs start before the statutory date"
    assert np.all(cut >= np.ceil(date))  # the partial quarter that contains the date is not used


def test_grid_batch_parameter_set_respects_the_floor_on_every_grid_seed(setup):
    """grid.build's batch_P joins the enactment's module draw; on every seed of the draw index (the grid's seeds, 2,000 draws each)
    the cut it carries is on or after that run's statutory date, and the enactment is core.statute_enact's (D-RS-CUTSTART-01b (f))."""
    from draws.index import N_PER_SEED, SEEDS
    from grid.build import batch_P
    from model import bseries

    cfg, table, grid = setup
    after = core.statute_after_q(table)
    for seed in SEEDS:
        P = batch_P(table, cfg, seed, N_PER_SEED)
        cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
        date = np.asarray(P["ndaa10323.enact_q"]) + float(P["ndaa10323.rule_q"])
        assert float(P["ndaa10323.rule_q"]) == after
        assert np.all(cut >= np.ceil(date - 1e-9)), (seed, int(np.sum(cut < date)))
        names, X = core.sample(table, N_PER_SEED, seed, *core.sampling_args(cfg))
        assert np.array_equal(core.statute_enact(table, names, X, seed, 0, N_PER_SEED, core.sampling_args(cfg)[0]), np.asarray(P["ndaa10323.enact_q"]))


def test_statute_enact_streams_offsets_and_table_rows(setup):
    """core.statute_enact against an independent re-draw of the module stream (not module_matrix), at an offset (rows=), and a
    table that carries the row itself (its own column, or its held value, wins)."""
    import zlib

    cfg, table, _ = setup
    dist = core.sampling_args(cfg)[0]
    mt = core.statute_table()
    lo, mid, hi = core.ranged(mt)[core.STATUTE_ENACT]
    g = np.random.default_rng([3, zlib.crc32(b"a1_policies"), zlib.crc32(b"ndaa10323.enact_q")]).random(500)
    ref = core._from_quantile(g, lo, mid, hi, core.judged(dist, core.STATUTE_ENACT, lo, mid, hi))
    got = core.statute_enact(table, [], np.empty((300, 0)), 3, 200, 300, dist)
    assert np.array_equal(got, ref[200:])
    assert lo == pytest.approx(-0.1862) and hi == pytest.approx(0.3285)
    X = np.full((4, 1), 0.9)
    assert np.array_equal(core.statute_enact(table, [core.STATUTE_ENACT], X, 3, 0, 4, dist), X[:, 0])
    held = pd.concat([table, mt.loc[[core.STATUTE_ENACT]].assign(value_low="", value_high="", value_central="0.8")])
    assert np.array_equal(core.statute_enact(held, [], np.empty((4, 0)), 3, 0, 4, dist), np.full(4, 0.8))
    # a late enactment moves the floor: 0.8 + 1.6427 = 2.44 -> 2027Q4
    names, Xh = core.sample(held, 200, 3, *core.sampling_args(cfg))
    assert np.rint(Xh[:, names.index("scenario.cut_start_q")]).min() == 3


def _first_bite(sc, base):
    """Per draw, the first step at which any float series of a scenario run differs from its baseline (10**6: never)."""
    out = None
    for k, x in sc.items():
        y = base.get(k)
        if not isinstance(x, np.ndarray) or x.dtype.kind != "f" or y is None or np.shape(y) != x.shape or x.ndim not in (1, 2):
            continue
        d = ~np.isclose(x, y, rtol=0, atol=1e-12, equal_nan=True)
        d = d[None, :] if d.ndim == 1 else d
        f = np.where(d.any(1), d.argmax(1), 10**6)
        out = f if out is None else np.minimum(out, f)
    return out


@pytest.mark.parametrize("pol", ["ndaa_fy27_final", "match_ndaa10323", "match_s4281", "ndaa_fy27_final_h200"])
def test_every_lever_bites_on_or_after_the_floor_in_both_engines(pol):
    """Per lever start (D-RS-CUTSTART-01b (f)): the first step at which a bill state's China run leaves its baseline is at the
    draw's cut step and on or after enactment + 150 days, in bchina and in china.simulate alike. The H200 stock is not a bill
    lever (-01b (a)): ndaa_fy27_final_h200 leaves the baseline at step 0 (its landing), unmoved by the floor, in both engines."""
    from grid.build import _mi, batch_P
    from grid.build import setup as grid_setup
    from model import bchina, bseries, china
    from model.batch import draw

    cfg0, table, grid, lib = grid_setup()
    P = batch_P(table, cfg0, 2, 12)
    mi = _mi(lib, pol)
    cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
    base = bchina.simulate(P, cfg, grid, {})
    first = _first_bite(bchina.simulate(P, cfg, grid, dict(mi.c_A), base), base)
    cut = bseries.cut_steps(bseries.derived(P, cfg), grid)
    date = np.asarray(P["ndaa10323.enact_q"]) + float(P["ndaa10323.rule_q"])
    per = []
    for i in range(4):
        p = draw(P, i)
        b = china.simulate(p, cfg, grid, {})
        per.append(int(_first_bite(china.simulate(p, cfg, grid, dict(mi.c_A), b), b)[0]))
    assert np.array_equal(np.array(per), first[:4])  # per-draw = batch
    if pol.endswith("_h200"):
        assert np.all(first == 0)
    else:
        assert np.array_equal(first, cut) and np.all(first // grid.spq >= date)


def test_legacy_was_violating(setup, draws):
    """The ruling has bite: under the draw before, about a third of runs start before the date (31.7% on 2,000 draws)."""
    cfg, _, _ = setup
    names, _, XL = draws
    enact, after = _enactment(cfg, N)
    share = np.mean(np.rint(XL[:, names.index("scenario.cut_start_q")]) < enact + after)
    assert 0.25 < share < 0.4


def test_other_columns_bit_identical(setup, draws):
    cfg, table, _ = setup
    names, X, XL = draws
    j = names.index("scenario.cut_start_q")
    others = [k for k in range(len(names)) if k != j]
    assert np.array_equal(X[:, others], XL[:, others])
    _, Xb = core.sample(table, N, 1, *core.sampling_args(cfg), rows=(700, 1100))
    assert np.array_equal(Xb, X[700:1100])  # a block of the index is the same draws


def _old_core():
    try:
        src = subprocess.run(["git", "show", f"{OLD}:model/core.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip(f"git show {OLD} unavailable")
    spec = importlib.util.spec_from_loader("model._core_7cb3c624", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "model"
    sys.modules[spec.name] = mod  # dataclasses look the module up while the class is made
    try:
        exec(compile(src, f"{OLD}:model/core.py", "exec"), mod.__dict__)
    finally:
        sys.modules.pop(spec.name, None)
    return mod


def test_legacy_reproduces_the_old_draw_bit_for_bit(setup, draws):
    cfg, table, _ = setup
    names, _, XL = draws
    old = _old_core()
    on, OX = old.sample(table, N, 1, *old.sampling_args(cfg))
    assert list(on) == list(names)
    # D-PILZ-WAFER-02: split.ai_share.g_near is a tied twin of fleet.logic.ai_use_growth_q, a tie the old core does not know
    # D-PILZ-MERGE-MIRROR-01: likewise the US large-cluster share rows other than 2026, tied to the 2026 row
    new_ties = {"split.ai_share.g_near"} | {f"west_core.us_fu_share.T2k.{y}" for y in (2024, 2025, 2027, 2028, 2029, 2030)}
    keep = [j for j, n in enumerate(names) if n not in new_ties]
    assert np.array_equal(OX[:, keep], XL[:, keep])


def test_the_map_conditions_the_old_draw_on_the_floor(setup, draws):
    names, X, XL = draws
    j = names.index("scenario.cut_start_q")
    new, old = X[:, j], XL[:, j]
    order = np.argsort(old, kind="stable")
    assert np.all(np.diff(new[order]) >= 0)  # monotone: rank for rank
    q = np.bincount(np.rint(new).astype(int), minlength=6)
    assert q[0] == q[1] == 0
    assert np.all(np.abs(q[2:] / N - 0.25) < 0.04)  # equal weight on 2027Q3..2028Q2
    lo, mid, hi = core.ranged(setup[1])["scenario.cut_start_q"]
    assert new.max() <= hi and np.rint(new.max()) == np.rint(hi)  # the high (phase2's K) unchanged
    # uniform family: the map is linear onto [floor - 0.49, high]
    x = np.array([lo, 1.0, hi])
    assert np.allclose(core.cut_start_floored(x, np.full(3, 1.53), lo, mid, hi, "uniform"), [1.51, 1.51 + (1.0 - lo) * (hi - 1.51) / (hi - lo), hi])
    # no move where the floor is at or below the row's low; the floor itself beyond the rounded high
    assert np.array_equal(core.cut_start_floored(x, np.full(3, -0.6), lo, mid, hi, "uniform"), x)
    assert np.array_equal(core.cut_start_floored(x, np.full(3, 6.2), lo, mid, hi, "uniform"), np.full(3, 7.0))


def test_a_held_cut_start_is_not_moved(setup):
    """The rule is on the draw: an override (research holds at 2, b1_run's calendar 0) is not a draw and is not moved."""
    cfg, table, _ = setup
    held = core.apply_overrides(table, {"scenario.cut_start_q": 0})
    names, X = core.sample(held, 50, 1, *core.sampling_args(cfg))
    assert "scenario.cut_start_q" not in names


def test_batch_equals_per_draw_on_the_new_draws(setup):
    from model import bseries, phase2
    from model.batch import compare, draw, values_batch

    cfg, table, grid = setup
    c6 = dict(cfg, phase2=cfg["phase6"])
    names, X = core.sample(table, 6, 1, *core.sampling_args(c6))
    P = values_batch(table, names, X)
    pairs = [tuple(x) for x in c6["phase2"]["report"]["headline"]][:3]
    out, info = bseries.series(P, c6, grid, pairs)
    ref = [phase2.series(draw(P, i), c6, grid, pairs) for i in range(6)]
    assert compare(out, [r[0] for r in ref], missing_ok=False) == []


def test_snapshots_kept_and_new_file():
    snaps = ROOT / "tests" / "snapshots"
    a, b = snaps / "replicate_headline_40_cov239c.csv", snaps / "replicate_headline_40_cut_start_legacy.csv"
    assert hashlib.sha256(a.read_bytes()).hexdigest() == hashlib.sha256(b.read_bytes()).hexdigest()
    from pipeline.runs import replicate

    # D-RS-A5COMBO-01: the combined state's new file was _a5; the PILZ merge's flips took _pilzcand (D-PILZ-MERGE-INTEG-05), and _a5 is
    # kept and checked in the state before them (replicate.SNAPSHOT_STATE)
    # D-PILZ-MERGE-SMUGGLING-03: then _pilzsmresp (smuggled_response replace); _pilzcand is checked with share
    assert replicate.DEFAULT_SNAPSHOT.name == "replicate_headline_40_pilzsmresp.csv"
    assert replicate.SNAPSHOT_STATE["replicate_headline_40_pilzcand.csv"] == replicate.SHARE
    assert replicate.SNAPSHOT_STATE["replicate_headline_40_a5.csv"] == replicate.PRE_PILZ_MERGE
    assert hashlib.sha256((snaps / "replicate_headline_40_cutstart.csv").read_bytes()).hexdigest().startswith("f9adbfa7beef36e8")


def _replicate(*args):
    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--check", *args], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


@pytest.mark.snapshot
def test_cut_start_legacy_reproduces_the_cov239c_snapshot():
    """D-RS-A5COMBO-01: the _cov239c state is the draw before and the delay lookup before (pin pre_lagfix06 sets both)."""
    _replicate("--variant", "cut_start_legacy", "--pin", "pre_lagfix06")
    _replicate("--pin", "pre_lagfix06")


@pytest.mark.snapshot
def test_each_branch_default_is_reproduced_by_its_own_state():
    """D-RS-A5COMBO-01: the floor alone (lookup before) = _cutstart; the lookup alone (draw before) = _lagfix06."""
    _replicate("--variant", "lag_rule_lagfix02+smuggled_fab", "--snapshot", "replicate_headline_40_cutstart.csv")
    _replicate("--variant", "cut_start_legacy+smuggled_fab", "--snapshot", "replicate_headline_40_lagfix06.csv")


@pytest.mark.snapshot
def test_smuggled_fab_reproduces_the_a5_snapshot():
    """D-PILZ-MERGE-SMUGGLING-01: the default before the smuggled_anchor flip (_a5) is the variant smuggled_fab, bit for bit."""
    _replicate("--variant", "smuggled_fab", "--snapshot", "replicate_headline_40_a5.csv")
    _replicate("--variant", "smuggled_fab")  # its own snapshot, _a5's byte copy
    snaps = ROOT / "tests" / "snapshots"
    assert (snaps / "replicate_headline_40_smuggled_fab.csv").read_bytes() == (snaps / "replicate_headline_40_a5.csv").read_bytes()


def test_pins_predate_the_floor():
    from pipeline.runs import pins

    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    for pin in ("pre_0a0b", "pre_lagfix06"):
        m = pins.apply_cfg(cfg, pin)["model"]
        assert m["cut_start_floor"] == "none" and m["lag_rule"] == "lagfix02", pin


def test_every_chain_step_predates_the_floor_and_lagfix06():
    """D-RS-CUTSTART-01b (d): all 75 chain steps (they predate 9 Dec) run on the draw before and the delay lookup before."""
    from model.scenarios import variant_cfg as vc

    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    chains = [k for k in cfg["variants"] if k.startswith("chain")]
    assert len(chains) == 75
    bad = [k for k in chains if vc(cfg, k)["model"].get("cut_start_floor") != "none" or vc(cfg, k)["model"].get("lag_rule") != "lagfix02"]
    assert not bad, bad
