"""Existing states are unchanged by FILL237 (D-RS-FILL237-01d (3)): against a fixture made with 65052c38's code and parameter
table, the per-row draws of every key that existed then and China's outputs for every library policy that existed then are
bit-equal under this branch's code. The fixture is made by running `snapshot` in a `git archive 65052c38` tree:
    cd <archive> && PYTHONPATH=. python <this file> <out.npz>
Lane FILL238 (D-RS-FILL238-01 (3), -02 (5)) adds a second fixture made the same way from d9c68a4a's tree; both are checked.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "fill237_pre_65052c38.npz"
FIXTURE_FILL238 = Path(__file__).parent / "fixtures" / "fill238_pre_d9c68a4a.npz"
N, SEED = 16, 7


def snapshot(policies=None, model_extra=None):
    """{"keys": the sampled row keys, "P:<key>": draws, "C:<policy>" / "NZ:<policy>": China's outputs, "policies": ids}.
    model_extra: model keys set on the config (D-RS-A5COMBO-01a: cut_start_floor none, the draw the fixtures were made with)."""
    from grid import build as gb
    from model import bchina, bseries

    cfg0, table, grid, lib = gb.setup()
    if model_extra:
        cfg0 = dict(cfg0, model=dict(cfg0["model"], **model_extra))
    P = gb.batch_P(table, cfg0, SEED, N)
    flat = {}

    def walk(x, key):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{key}/{k}")
        else:
            a = np.asarray(x)
            if a.dtype.kind in "biuf":
                flat[key] = a.astype(float)

    for k, v in P.items():
        walk(v, str(k))
    out = {"keys": np.array(sorted(flat)), "policies": np.array(sorted(policies if policies is not None else lib.ids(kind="policy")))}
    for k in out["keys"]:
        out[f"P:{k}"] = flat[str(k)]
    for pid in out["policies"]:
        mi = gb._mi(lib, str(pid))
        cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
        Pd = bseries.derived(P, cfg)
        base = bchina.simulate(Pd, cfg, grid)
        r = bchina.simulate(Pd, cfg, grid, dict(mi.c_A), base=base)
        out[f"C:{pid}"], out[f"NZ:{pid}"] = np.asarray(r["C"], float), np.asarray(r["N_Z"], float)
    return out


@pytest.mark.parametrize("fixture", [FIXTURE, FIXTURE_FILL238], ids=["65052c38", "d9c68a4a"])
def test_existing_draws_and_states_equal_the_code_before(fixture):
    old = np.load(fixture, allow_pickle=False)
    pols = [str(p) for p in old["policies"]]
    # D-RS-A5COMBO-01a: both fixtures predate the statutory cut-start floor (D-RS-CUTSTART-01), so the check runs on the draw before;
    # and before the PILZ merge's default flips (D-PILZ-MERGE-INTEG-05: replicate.PRE_PILZ_MERGE, the state the fixtures were made in)
    from pipeline.runs.replicate import PRE_PILZ_MERGE

    new = snapshot(pols, {"cut_start_floor": "none", **PRE_PILZ_MERGE})
    keys = [str(k) for k in old["keys"]]
    assert set(keys) <= {str(k) for k in new["keys"]}
    bad = [k for k in keys if not np.array_equal(old[f"P:{k}"], new[f"P:{k}"])]
    assert not bad, f"{len(bad)} of {len(keys)} existing keys draw differently: {bad[:5]}"
    assert "match_ndaa10323_fold" in pols
    if fixture == FIXTURE_FILL238:
        assert {"match_ndaa10323_fold_h200", "ndaa_fy27_final"} <= set(pols)
    # D-RS-RCREG-02: since these fixtures were made, the tighten state's start is counted from the rounded cut (owner's decision,
    # the release); it is checked apart: same shape, and equal before its first possible start (enactment + 18 months, q6 - 1)
    changed = {"overwatch_ndaa10321_tighten"}
    bad = [p for p in pols if p not in changed for v in ("C", "NZ") if not np.array_equal(old[f"{v}:{p}"], new[f"{v}:{p}"], equal_nan=True)]
    assert not bad, f"existing states differ from the code before: {bad[:6]}"
    for p in changed & set(pols):
        for v in ("C", "NZ"):
            a, b = old[f"{v}:{p}"], new[f"{v}:{p}"]
            assert a.shape == b.shape
            assert np.array_equal(a[..., :5], b[..., :5], equal_nan=True), p


if __name__ == "__main__":
    np.savez_compressed(sys.argv[1], **snapshot())


def test_the_floor_moves_exactly_the_cut_start_draw():
    """D-RS-A5COMBO-01a: under the default (the floor on) the one existing key that draws differently from the fixture is
    scenario.cut_start_q, and no run starts before 2027Q3."""
    old = np.load(FIXTURE_FILL238, allow_pickle=False)
    new = snapshot([str(p) for p in old["policies"]][:1])
    bad = [str(k) for k in old["keys"] if not np.array_equal(old[f"P:{k}"], new[f"P:{k}"])]
    assert bad == ["scenario.cut_start_q"], bad
    assert np.rint(new["P:scenario.cut_start_q"]).min() >= 2
