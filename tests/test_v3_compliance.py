"""v3 allies proposals 4 and 5 (D-HC-64; docs/writeup/v3/allies/ALLIES.md "For the model"; model/reach.py own_service_row,
cb_compliance). Proposal 4: model.imposed_service_row compliance (default): under service_reach q8 with a reach table, a scenario whose
lever's servicing is the phase-2 row scenario.service_denial.imposed reads the new row scenario.service_compliance.imposed (compliance
with the reached share only; range carried, drawn comonotonic) in its place; denial (variant imposed_service_denial, the rule before)
reads the old row. Proposal 5: model.cb_service_compliance drawn (variant cb_service_compliance, a named sensitivity, default off):
on an allied lever's C-B route in the headline family the reached servicing is denied at the compliance row, not in full. Checks: the
registration (flags, variants, row, tie, side lists, unread rows, chain); default-off reads no compliance row and equals a config
without the keys, bit for bit, on the three bills (NDAA as written + RASA, S. 4281, the NDAA as written) under M, M-mix and M-full, in
the per-draw, batch and kernel paths; proposal 4 changes no number on the tied draws and reads the new row in place of the old; the
variant moves the allied layer down (China's compute in the bill's arm up, never down) at toy scale; under the variant the batch
equals the per-draw code and the kernel the numpy path."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model import reach as svc_reach
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, tied_rows, unread_rows, values
from model.scenarios import variant_cfg

NEW, OLD = "scenario.service_compliance.imposed", "scenario.service_denial.imposed"
BILLS = ("ndaa_all_measures", "default", "ndaa_text_measures")
RESPONSES = ("M", "M-mix", "M-full")
KEYS = ("N_Z", "C", "inflow", "made")


@functools.cache
def _raw():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _setup():
    cfg, table, grid = _raw()
    return dict(cfg, phase2=cfg["phase6"]), table, grid


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _nokey(cfg):
    return dict(cfg, model={k: x for k, x in cfg["model"].items() if k not in ("imposed_service_row", "cb_service_compliance")})


@functools.cache
def _P(n=4, seed=17):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _moved(P, row, x):
    """P with one row set to x in every draw (an untied value: the row is read or not)."""
    return dict(P, **{row: np.full_like(np.asarray(P[row], dtype=float), x)})


def test_registration():
    cfg, table, _ = _setup()
    m, v = cfg["model"], cfg["variants"]
    assert m["imposed_service_row"] == "compliance" and m["cb_service_compliance"] == "full"
    assert v["imposed_service_denial"] == {"imposed_service_row": "denial"}
    assert v["cb_service_compliance"] == {"cb_service_compliance": "drawn"}
    # ADJ-01 (D299): cb_service_compliance is a live robustness state in both spec sets; the default stays full
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "cb_service_compliance" in cfg["phase6"]["specs"] and "cb_service_compliance" in plan["robustness_rule"]["specs"]
    assert "imposed_service_denial" not in cfg["phase6"]["specs"]
    assert {"imposed_service_row", "cb_service_compliance"} <= set(sides.CHINA_ONLY)
    assert {"imposed_service_row", "cb_service_compliance"} <= sides.verified()[1]
    assert (
        [table.loc[NEW, c] for c in ("value_low", "value_central", "value_high")]
        == [table.loc[OLD, c] for c in ("value_low", "value_central", "value_high")]
        == ["0.2", "0.6", "1"]
    )  # D-HC-68 (P1c): mode 0.8 -> 0.6, both rows (comonotonic, same range)
    assert table.loc[NEW, "block"] == "hillclimb_v3" and "D-HC-64" in table.loc[NEW, "note"]
    assert tied_rows(cfg)[NEW] == OLD and tied_rows({"model": {}})[NEW] == OLD
    names, X = sample(table, 64, 5, *sampling_args(cfg))
    assert np.array_equal(X[:, names.index(NEW)], X[:, names.index(OLD)])  # the same draws
    u = unread_rows(cfg, table.index)
    assert OLD in u and NEW not in u  # default: the new row in place
    u = unread_rows(variant_cfg(cfg, "imposed_service_denial"), table.index)
    assert NEW in u and OLD not in u
    u = unread_rows(variant_cfg(cfg, "service_reach_broad"), table.index)
    assert NEW in u and OLD not in u  # no reach: the old row
    u = unread_rows(_with(variant_cfg(cfg, "imposed_service_denial"), cb_service_compliance="drawn"), table.index)
    assert NEW not in u and OLD not in u
    changes = yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]
    assert changes["v3 service compliance row"] == [NEW]
    assert cfg["phase8b"]["chain"][-4]["changes"][-1] == "v3 service compliance row"  # v3's step; D-HC-66's two steps and FIX-086's after it
    assert svc_reach.own_service_row(cfg, OLD) == NEW and svc_reach.own_service_row(_nokey(cfg), OLD) == OLD
    assert svc_reach.own_service_row(variant_cfg(cfg, "service_reach_broad"), OLD) == OLD
    assert not svc_reach.cb_compliance(cfg) and svc_reach.cb_compliance(variant_cfg(cfg, "cb_service_compliance"))
    assert not svc_reach.cb_compliance(_with(variant_cfg(cfg, "cb_service_compliance"), service_reach="broad"))


@pytest.mark.parametrize("bill", BILLS)
def test_default_off_reads_no_compliance_row_per_draw(bill):
    """Per draw (china.simulate): the default equals a config without the two keys bit for bit, and moving the compliance row moves
    nothing, under M, M-mix and M-full."""
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, bill)
    S = phase2.specs(c)[0]
    p = values(table)
    for nm in RESPONSES:
        runs = []
        for cc, pp in ((c, p), (_nokey(c), p), (c, dict(p, **{NEW: 0.0}))):
            b = china.simulate(pp, cc, grid)
            runs.append((b, china.simulate(pp, cc, grid, S[nm], base=b)))
        for j in (0, 1):
            for k in KEYS:
                assert np.array_equal(runs[0][j][k], runs[1][j][k]), (bill, nm, j, k, "no key")
                assert np.array_equal(runs[0][j][k], runs[2][j][k]), (bill, nm, j, k, "row moved")


@pytest.mark.parametrize("bill", BILLS)
def test_default_off_reads_no_compliance_row_batch_and_kernel(bill):
    """The same in the batch path, with the kernel on and off: the default, no key and the row moved give the same arrays."""
    cfg, _, grid = _setup()
    c = variant_cfg(cfg, bill)
    S = phase2.specs(c)[0]
    P = _P()
    kernels = (True, False) if bchina_jit.ON else (False,)
    try:
        for on in kernels:
            bchina_jit.ON = on
            for nm in RESPONSES:
                runs = []
                for cc, PP in ((c, P), (_nokey(c), P), (c, _moved(P, NEW, 0.0))):
                    b = bchina.simulate(PP, cc, grid, full=True)
                    runs.append((b, bchina.simulate(PP, cc, grid, S[nm], base=b, full=True)))
                for j in (0, 1):
                    for k in KEYS:
                        a = np.asarray(runs[0][j][k])
                        assert np.array_equal(a, np.asarray(runs[1][j][k])), (bill, nm, on, j, k, "no key")
                        assert np.array_equal(a, np.asarray(runs[2][j][k])), (bill, nm, on, j, k, "row moved")
    finally:
        bchina_jit.ON = True


def test_proposal_4_changes_no_number_and_reads_the_new_row():
    """The phase-2 S. 4281 scenario with Japan imposed (service:JP the old row; no leak key, so the non-leak path): on tied values the
    default and imposed_service_denial agree bit for bit; with the rows apart the default follows the new row, the variant the old,
    and under service_reach broad the old row is read whatever the setting."""
    cfg, table, grid = _raw()  # the phase-2 block itself (its S4281 texts)
    S = phase2.specs(cfg)[0]["S4281-JPimposed"]
    assert S["service:JP"] == OLD
    p = values(table)
    run = lambda cc, pp: china.simulate(pp, cc, grid, S, base=china.simulate(pp, cc, grid))["C"]
    den = variant_cfg(cfg, "imposed_service_denial")
    assert np.array_equal(run(cfg, p), run(den, p))  # tied (equal) values
    apart = dict(p, **{NEW: 0.2, OLD: 0.8})
    assert not np.array_equal(run(cfg, apart), run(den, apart))
    assert np.array_equal(run(cfg, apart), run(den, dict(p, **{NEW: 0.2, OLD: 0.2})))  # the default reads the new row
    assert np.array_equal(run(den, apart), run(den, dict(p, **{NEW: 0.8, OLD: 0.8})))  # the variant the old one
    broad = variant_cfg(cfg, "service_reach_broad")
    assert np.array_equal(run(broad, apart), run(broad, dict(p, **{NEW: 0.8, OLD: 0.8})))  # OLD held at apart's (D-HC-68: its central is 0.6)


def test_proposal_4_batch_equals_per_draw():
    cfg, table, grid = _raw()
    S = phase2.specs(cfg)[0]["S4281-JPimposed"]
    P = _moved(_P(), NEW, 0.3)  # rows apart, so a wrong read shows
    for cc in (cfg, variant_cfg(cfg, "imposed_service_denial")):
        b = bchina.simulate(P, cc, grid)
        z = bchina.simulate(P, cc, grid, S, base=b)
        for i in range(len(P[NEW])):
            p = batch.draw(P, i)
            o = china.simulate(p, cc, grid, S, base=china.simulate(p, cc, grid))
            assert np.array_equal(o["C"], np.asarray(z["C"])[i]), (cc["model"]["imposed_service_row"], i)


def test_the_variant_moves_the_allied_layer_down():
    """The headline (NDAA as written + RASA) and the two other bills at the centrals, under M, M-mix and M-full: with C-B servicing
    denied at the compliance row (central 0.8) China's compute in the bill's arm is never lower and is higher by year 2, so the allied
    layer (and the additional compute gap) moves down; the baseline is the same."""
    cfg, table, grid = _setup()
    p = values(table)
    yr2 = int(round(10 / grid.dt_q))  # the cut's start (central 2 quarters) plus 8 quarters
    for bill in BILLS:
        c = variant_cfg(cfg, bill)
        S = phase2.specs(c)[0]
        for nm in RESPONSES:
            out = {}
            for mode in ("full", "drawn"):
                cc = _with(c, cb_service_compliance=mode)
                b = china.simulate(p, cc, grid)
                out[mode] = (b, china.simulate(p, cc, grid, S[nm], base=b))
            for k in KEYS:
                assert np.array_equal(out["full"][0][k], out["drawn"][0][k]), (bill, nm, k, "baseline")
            full, drawn = np.asarray(out["full"][1]["C"]), np.asarray(out["drawn"][1]["C"])
            assert np.all(drawn >= full * (1 - 1e-9)), (bill, nm)
            if bill == "ndaa_all_measures":
                assert np.any(drawn[: yr2 + 1] > full[: yr2 + 1] * (1 + 1e-6)), (bill, nm)  # moves within about 2 years of the start


@pytest.mark.parametrize("bill", BILLS)
def test_variant_batch_equals_per_draw_and_kernel(bill):
    cfg, _, grid = _setup()
    c = _with(variant_cfg(cfg, bill), cb_service_compliance="drawn")
    S = phase2.specs(c)[0]["M-mix"]
    P = _P()
    out = {}
    kernels = (True, False) if bchina_jit.ON else (False,)
    try:
        for on in kernels:
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = (b, bchina.simulate(P, c, grid, S, base=b, full=True))
    finally:
        bchina_jit.ON = True
    for k in KEYS:
        for j in (0, 1):
            assert np.array_equal(np.asarray(out[kernels[0]][j][k]), np.asarray(out[kernels[-1]][j][k])), (bill, k, j)
    b, z = out[False]
    for i in range(len(P[NEW])):
        p = batch.draw(P, i)
        bb = china.simulate(p, c, grid)
        o = china.simulate(p, c, grid, S, base=bb)
        for k in KEYS:
            assert np.array_equal(o[k], np.asarray(z[k])[i]), (bill, i, k)
