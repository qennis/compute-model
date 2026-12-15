"""D-RS-A10PAIR-01: the headline package's fade_loss rest_fleet cell is the paired reading. On a tiny run of the builder's own jobs
(west_job + core_job, seed 1) for ndaa_fy27_final+retal_tc, the cell is status ok, grade D, carries the paired note, and equals the
cut loss with service fade on less the same package with model.service_mode none on the same draws (the A10 script's reading);
other combos keep the capped reading, provisional."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from grid import build as b

N = 24
COMBO = "ndaa_fy27_final+retal_tc"
ROOT = Path(__file__).resolve().parents[1]


def _script():
    spec = importlib.util.spec_from_file_location("a10_paired", ROOT / "validation/restructure/a10pair/src/a10_paired.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    cfg, _table, grid, lib = b.setup()
    P = b.plan(lib, cfg)
    combos = [c for c in P["core"] if c["combo"] == COMBO]
    assert len(combos) == 1
    texts = {k: v for k, v in b.west_texts(lib, cfg, P).items() if k == (combos[0]["retal"], b.sunset_of(cfg, combos[0]["c_A"]))}
    root = tmp_path_factory.mktemp("a10pair")
    b.west_job((1, N, texts, [], str(root)))
    b.core_job((0, combos, (1,), N, str(root), "a10pair-test"))
    G = pd.read_csv(root / "core_0.csv", low_memory=False)
    notes = pd.read_csv(root / "core_0_notes.csv", low_memory=False)
    return G, notes


def _cell(G, year):
    r = G[(G.combo == COMBO) & (G.side == "china") & (G.axis == "usd") & (G.line == "fade_loss") & (G.horizon.astype(str) == str(year)) & (G.sector.fillna("") == "rest_fleet")]
    assert len(r) == 1
    return r.iloc[0]


def test_paired_cell_is_ok_grade_d_with_its_note(tiny):
    G, notes = tiny
    for y in (2028, 2030):
        r = _cell(G, y)
        assert r.status == "ok" and r.grade == "D"
    assert notes.astype(str).apply(lambda col: col.str.contains("D-RS-A10PAIR-01")).any().any()


def test_paired_cell_equals_the_twin_difference(tiny):
    G, _ = tiny
    from econ.china_econ import params as cep
    from econ.china_econ import rest
    from model import bseries
    from model.core import sampling_args
    from pipeline.restructure import policy_run as pr

    s = _script()
    cfg0, table, grid, lib = b.setup()
    pr.set_cut_high(table)
    P = b.batch_P(table, cfg0, 1, N)
    val = np.asarray(cep.draws(N, 1, sampling_args(cfg0)[0])["econ.cn.rest_value_usd_bn_yr"], float)
    z_on, cfg_on = s.run_state(b, lib, cfg0, grid, P, None)
    z_off, _ = s.run_state(b, lib, cfg0, grid, P, "none")
    cut = bseries.cut_steps(bseries.derived(P, cfg_on), grid) // grid.spq
    yrs, usd, _ = rest.annual_usd(np.asarray(z_on["rest_loss_cut"], float) - np.asarray(z_off["rest_loss_cut"], float), val, cut, b.START_YEAR)
    for y in (2028, 2030):
        x = usd[:, list(yrs).index(y)] * 1e3
        r = _cell(G, y)
        assert np.isclose(float(r.p05), np.quantile(x, 0.05), rtol=1e-9, atol=1e-6)
        assert np.isclose(float(r.p95), np.quantile(x, 0.95), rtol=1e-9, atol=1e-6)


def test_other_combos_keep_the_capped_reading_provisional():
    c = {"combo": "+".join(b.HEADLINE), "responses": [], "new_policy": False}
    assert b.cell_status(c, "china", "usd", "fade_loss", "rest_fleet") == ("provisional", "D")
    assert b.cell_status(dict(c, combo=COMBO), "china", "usd", "fade_loss", "rest_fleet") == ("ok", "D")
