"""docs/perf/PLAN_2026-10-29.md, items 1 and 10: FIX-047's inert rows on the batch engine (pipeline.validation.reads.inert_batch) against
the per-draw reference (reads.inert), the file the pipeline makes before the run (build/no_effect.json) against computing it in voi,
and voi's skipped fits for a decision whose EVPI is exactly +0.0 against the fits themselves.

The batch-vs-per-draw check here runs a few draws on a subset of the rows (one process); MATCH_INERT_FULL=1 runs every read row on the
50 draws voi uses (both implementations; about an hour of CPU for the per-draw one)."""

import json
import os

import numpy as np
import pandas as pd
import pytest

from pipeline.validation import reads, voi


@pytest.fixture(scope="module")
def setup():
    from model.scenarios import variant_cfg

    table, c, grid, pairs = reads._setup()
    return table, variant_cfg(c, "west_core_buildout"), grid, pairs  # D-RS-C2-14: the inert facts below are the build-out's


def test_inert_batch_equals_the_per_draw_code(setup):
    table, c, grid, pairs = setup
    full = os.environ.get("MATCH_INERT_FULL") == "1"
    draws = reads.DRAWS if full else 3
    seen = reads.read_rows(table, c, grid, pairs, draws=draws if full else 2, workers=None if full else 1)
    read = [n for n in table.index if n in seen]
    names = read if full else sorted(set(read[::40]) | {"west.inp.supply_ratio0", "west.inp.supply_own", "west.chip_margin"})
    # a small block size, so a draw's rows span several batch calls; the full check uses the pipeline's
    new = reads.inert_batch(table, c, grid, pairs, names, draws=draws, workers=1, block=reads.BLOCK if full else 7)
    old = reads.inert(table, c, grid, pairs, names, draws=draws, workers=None if full else 1)
    assert new == old
    # D-HC-68: west.inp.supply_own (0.6|0.75|0.95, below 1 in every draw) is inert under own_gate; west.chip_margin is the live row
    # D-RS-A5COMBO-01a: under the statutory cut-start floor supply_own moves a decision pair on draw 2 (cut 2027Q3): live, like chip_margin
    assert "west.inp.supply_ratio0" in new and "west.inp.supply_own" not in new and "west.chip_margin" not in new
    assert 0 < len(new) < len(names)  # both kinds present: the check can fail either way


def test_the_file_gives_what_voi_computed(setup, tmp_path):
    """voi --no-effect build/no_effect.json reads the same two lists no_effect(names) gives (here on 2 draws)."""
    table, c, grid, pairs = setup
    path = tmp_path / "no_effect.json"
    d = reads.write_no_effect(path, draws=2, workers=1)
    assert json.loads(path.read_text()) == d and d["draws"] == 2
    names = list(table.index[::3]) + ["not.a.row"]
    assert reads.from_file(path, names, draws=2) == reads.no_effect(names, draws=2, workers=1)
    with pytest.raises(ValueError):
        reads.from_file(path, names)  # made on 2 draws, asked for the default 50


def _decisions():
    base = dict(allied="M", retaliation="TC")
    return [
        dict(base, kind="claim", q=0, months=50.0, fa=9, ma=1, name="claim none"),  # no draw above: P = 0
        dict(base, kind="claim", q=0, months=-50.0, fa=9, ma=1, name="claim all"),  # every draw above: P = 1
        dict(base, kind="claim", q=0, months=1.0, fa=9, ma=1, name="claim some"),  # EVPI > 0: fitted
        dict(base, kind="policy", q=1, c=0, name="policy all above 0"),  # c = 0, mean(y) > c: skipped
        dict(base, kind="policy", q=2, c=3, name="policy none above 3"),  # c != 0: skipped
        dict(base, kind="policy", q=2, c=0, name="policy none above 0"),
    ]  # c = 0, mean(y) <= c: fitted


def test_zero_evpi_decisions_write_what_their_fits_give():
    """For a decision zero_evpi names, every capped estimate (per parameter, floors, groups, shared components, conditional values) is
    +0.0 with the fit, as without it; a decision it does not name is fitted."""
    rng = np.random.default_rng(5)
    n = 300
    P = pd.DataFrame(dict(a=rng.uniform(size=n), b=rng.normal(size=n), f=rng.uniform(size=n), r=rng.uniform(0.1, 0.9, n)))
    y0 = 2 * P.a.to_numpy() + rng.normal(0, 1, n)
    Y = {("M", "TC", 0): y0, ("M", "TC", 1): 1 + np.abs(y0), ("M", "TC", 2): -np.abs(y0)}
    decs = _decisions()
    EVPI = {d["name"]: voi.evpi(d, Y[d["allied"], d["retaliation"], d["q"]]) for d in decs}
    zero = voi.zero_decisions(decs, Y)
    assert zero == {"claim none", "claim all", "policy all above 0", "policy none above 3"}
    assert EVPI["policy none above 0"] == 0 and EVPI["claim some"] > 0
    Z = voi.shared_component(P.f.to_numpy(), P.r.to_numpy())
    for d in decs:
        if d["name"] not in zero:
            continue
        y, e = Y[d["allied"], d["retaliation"], d["q"]], EVPI[d["name"]]
        x = P.a.to_numpy()
        vals = [float(np.minimum(voi.one(d, x, y), e)), min(voi.value(d, Z, y), e)]
        vals += [min(voi.group_value(d, P[["a", "b"]].to_numpy(), y, m), e) for m in ("additive", "boosting")]
        vals.append(voi.conditional_value(d, x, Z, y, vals[1], e))
        vals.append(voi.conditional_value(d, P[["a", "b"]].to_numpy(), Z, y, vals[1], e, voi.group_fit("additive")))
        assert all(v == 0 and not np.signbit(v) for v in vals), (d["name"], vals)
    # the workers' paths: the skip on, against the fits (the zero set emptied), after the caps main() applies
    voi._init(P, Y, decs)
    assert voi._D["zero"] == zero
    skipped = [r["evppi"] for r in voi._param_row("a")] + voi._floor(0)
    voi._D["zero"] = set()
    fitted = [r["evppi"] for r in voi._param_row("a")] + voi._floor(0)
    cap = [EVPI[d["name"]] for d in decs] * 2
    a, b = np.minimum(skipped, cap), np.minimum(fitted, cap)
    assert np.array_equal(a, b) and np.array_equal(np.signbit(a), np.signbit(b))
