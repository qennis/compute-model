"""FIX-047: which parameters the decisions read (pipeline.validation.reads), and the value of information's zero for a row none reads."""

import copy
from pathlib import Path

import numpy as np
import yaml

from model import phase2
from model.core import apply_overrides, load_params, make_grid, ranged, sample, sampling_args, values
from pipeline.validation.reads import Recorded, decision_pairs, inert, lead_cfg, read_rows
from pipeline.validation.voi import decisions

ROOT = Path(__file__).resolve().parents[1]


def test_recorded_dict_records_every_kind_of_read():
    p = Recorded(a=1, b=2, c=3)
    p.seen = set()
    p["a"], p.get("b"), "c" in p
    q = copy.copy(p)  # model.core.derived copies the dict: the copy records into the same set
    q["d"] = 4
    q["d"]
    assert p.seen == {"a", "b", "c", "d"}


def test_rows_no_decision_depends_on_are_found():
    """Under the default west_supply own_gate, model/west.py reads every input's supply_ratio0 and then replaces it with supply_own
    where the input has one: west.inp.supply_ratio0 (FIX-047's first case) is read and moves nothing, which the second stage finds;
    its partner supply_own moves the output; a row read by its table range (p["_rows"]) counts as read."""
    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    cfg = cfg | {"model": cfg["model"] | cfg["variants"]["west_core_buildout"]}  # D-RS-C2-14: the build-out's inert rows, pinned
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    c, grid, pairs = lead_cfg(cfg), make_grid(cfg["horizon"]), decision_pairs(decisions())
    assert ("M", "R0") in pairs and ("M-fold", "TCf") in pairs
    seen = read_rows(table, c, grid, pairs, draws=2, workers=2)
    assert "west.inp.supply_ratio0" in seen and any(k.endswith(".drift_q") for k in seen)
    # D-HC-66 (D284): the default v4 channel yttrium makes yttrium an input (west_gas_inputs on), so its rows are read in every pair;
    # it is cut in R4 only, in no decision pair, so its alpha is read and moves nothing (the second stage finds it). The row no
    # decision reads is now a v3 .derisk twin (read only under the variants west_derisk*, D-HC-63), whatever channels west_v4 lists
    assert "west.gallium.stock_months.derisk" not in seen and "west.yttrium.alpha" in seen
    # D-HC-68 (P1a, B): west.inp.supply_own is now 0.6|0.75|0.95, below 1 in every draw, so under own_gate (in_gate, floored at the
    # baseline's order) no decision pair depends on it; west.chip_margin is the live control the second stage must keep
    # D-RS-A5COMBO-01a: under the statutory cut-start floor supply_own is no longer inert: on draw 2 (cut 2027Q3, was 2027Q1) its
    # farther bound moves every decision pair's relative delay from quarter 8 (0.56 months), so D-HC-68's "below 1, so no pair
    # depends on it" does not hold once the cut is later; it is a live row now, and the second stage must keep it
    assert inert(table, c, grid, pairs, ["west.inp.supply_ratio0", "west.inp.supply_own", "west.yttrium.alpha", "west.chip_margin"], draws=3, workers=2) == {
        "west.inp.supply_ratio0",
        "west.yttrium.alpha",
    }
    params, X = sample(table, c["stochastic"]["draws"], c["stochastic"]["seed"], *sampling_args(c))
    lo, _, hi = ranged(table)["west.inp.supply_ratio0"]
    out = []
    for v in (lo, hi):
        s = phase2.series(values(table, dict(zip(params, X[0])) | {"west.inp.supply_ratio0": v}), c, grid, pairs)[0]
        out.append(np.concatenate([s[pr]["relative_installed"] for pr in pairs]))
    assert np.array_equal(out[0], out[1])
