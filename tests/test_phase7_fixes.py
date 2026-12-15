"""Phase 7 fixes from FIX-009 on (docs/reorg/FIX_LOG.md): each fixed parameter row now reads, through its derivation, the evidence
for the quantity it defines (FIX-009 to FIX-013), and the fold delays the allies' certification only where the executive concedes
(FIX-014)."""

from __future__ import annotations

import functools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import phase2
from model.core import load_params, make_grid, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"


@pytest.fixture(scope="module")
def tables():
    der = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    ev = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    files = sorted((ROOT / "params").glob("*.csv")) + sorted((ROOT / "params_smic").glob("*.csv"))
    params = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files]).set_index("param")
    return der, ev, params


def _values(params, name):
    """A parameter's (low, central, high) as the generated params files give them (None where empty)."""
    return tuple(float(params.loc[name, k]) if params.loc[name, k] else None for k in ("value_low", "value_central", "value_high"))


def _ev(ev, eid):
    """An evidence row's (low, value, high)."""
    return tuple(float(ev.loc[eid, k]) for k in ("low", "value", "high"))


@functools.cache
def _superseded_by() -> dict[str, str]:
    """Evidence id -> the correction that supersedes it, which the derivation reads in its place: the census's (C.1, collection CEN7)
    and, since D-HC-46, every correction the census rule carries (QA's quotes and downgrades among them; chains followed)."""
    from pipeline.validation.census_rule import supersession

    ev = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    cen = ev[ev.collection == "CEN7"]
    out = {json.loads(lf)["supersedes"]: eid for eid, lf in zip(cen.evidence_id, cen.legacy_fields)}
    return out | {old: new for old, (new, _) in supersession(ev).items()}


def _cites(der, name, *eids):
    """Whether the parameter's derivation cites each row, or the census's correction of it."""
    cited = set(der.loc[name, "evidence_ids"].split(";"))
    return all(e in cited or _superseded_by().get(e) in cited for e in eids)


def test_fix009_japans_node_shares_are_shares_of_the_non_chinese_supply(tables):
    """FIX-009: tungsten reads B18-027 (Japan's share of the WF6 made outside China), whose range it contains, with Japan's share of
    world output (B10-140) as its floor, and so does the phase-2 row west.tungsten.japan_share; InP is Japan's world share (B3-022)
    over the non-Chinese part at west.inp.china_share's central; gallium is Japan's share of US imports over the imports not from
    China (B3-020)."""
    der, ev, params = tables
    wf6 = _ev(ev, "B18-027")
    for name in ("node.JP.tungsten.share", "west.tungsten.japan_share"):
        assert _cites(der, name, "B18-027", "B10-140")
        lo, c, hi = _values(params, name)
        assert c == wf6[1] and lo <= wf6[0] and hi >= wf6[2] and lo <= _ev(ev, "B10-140")[1]
    world, china = _ev(ev, "B3-022"), _values(params, "west.inp.china_share")[1]
    lo, c, hi = _values(params, "node.JP.inp.share")
    assert _cites(der, "node.JP.inp.share", "B3-022", "B4-002")
    assert c == round(world[1] / (1 - china), 1) and lo <= world[0] and hi >= world[2]
    title = ev.loc["B3-020", "source_title"]
    assert "Japan 22%" in title and "China 18%" in title  # USGS: US gallium import sources, 2021-24
    lo, c, hi = _values(params, "node.JP.gallium.share")
    ga = _ev(ev, "B3-020")
    assert (lo, c, hi) == (ga[0], round(ga[1] / (1 - 0.18), 2), round(ga[2] / (1 - 0.18), 2))


def test_fix010_substitution_rows_cite_their_own_material(tables):
    """FIX-010: each mineral's sub_cover row cites only evidence rows on its own material (InP: P4A-018, JX's InP expansion), and its
    note (before the bracketed record of changes) names only those rows."""
    der, ev, params = tables
    material = {
        "west.inp.sub_cover": ("InP", {"P4A-018"}),
        "west.gallium.sub_cover": ("allium", {"P4A-009", "P4A-048"}),
        "west.germanium.sub_cover": ("ermanium", {"P4A-048", "P4A-010"}),
    }  # P4A-010 (US germanium import sources): cited by
    # the corpus re-derivation (block WM, D-HC-41), a row on germanium itself
    for name, (word, rows) in material.items():
        # the substitution rows (P4A) the fix is about; B.4 may add the nearest evidence on the same material beside them (gallium:
        # B11-030 and B11-031, the alternative supply's lag and ceiling)
        root = {new: old for old, new in _superseded_by().items() if old.startswith("P4A-")}  # a correction stands for its row
        cited = {root.get(e, e) for e in der.loc[name, "evidence_ids"].split(";") if root.get(e, e).startswith("P4A-")}
        assert cited == rows and all(word in ev.loc[e, "item"] for e in cited), name
        body = params.loc[name, "note"].split("[")[0]
        assert {e for e in ("P4A-009", "P4A-018", "P4A-048") if e in body} == rows - {"P4A-010"}, name  # the note predates WM's row


def test_fix011_ranges_contain_the_a_grade_evidence_of_their_own_quantity(tables):
    """FIX-011 (widen only): Japan's HF upstream contains B10-118's fluorspar route (0.75) and import share (0.97); the HF Chinese share
    contains Korea's measured range (B10-119); the share of the Dutch cut that bit at SMIC contains the complement of the share that
    still went through (B17-029, B17-030), down to 0, the cut not biting at all."""
    der, ev, params = tables
    for name, eid in (("node.JP.hf.upstream", "B10-118"), ("west.hf.china_share", "B10-119")):
        lo, _, hi = _values(params, name)
        e = _ev(ev, eid)
        assert _cites(der, name, eid) and ev.loc[eid, "grade"] == "A" and lo <= e[0] and hi >= e[2], name
    lo, _, hi = _values(params, "smic.nl_eff")
    for eid in ("B17-029", "B17-030"):
        e = _ev(ev, eid)
        assert _cites(der, "smic.nl_eff", eid) and ev.loc[eid, "grade"] == "A" and lo <= 1 - e[2] and hi >= 1 - e[0], eid


def test_fix012_centrals_are_the_a_grade_evidence_of_their_own_quantity(tables):
    """FIX-012: the Chinese share of NdFeB magnet supply is B10-032's (by weight, embedded included), not the share by value, and its
    range contains B10-032's; China's share of US cell supply is the import tonnage share (TD-013) times imports' two thirds of supply
    (P3S-066), not the import share itself, which stays inside the range."""
    der, ev, params = tables
    lo, c, hi = _values(params, "west.nd_magnet.origin_share")
    e = _ev(ev, "B10-032")
    assert _cites(der, "west.nd_magnet.origin_share", "B10-032", "TD-017") and c == e[1] and lo <= e[0] and hi >= e[2]
    lo, c, hi = _values(params, "west.battery.china_share")
    assert _cites(der, "west.battery.china_share", "TD-013", "P3S-066")
    assert "66.5% of tonnage" in ev.loc["TD-013", "value_text"] and "2/3" in ev.loc["P3S-066", "value_text"]
    assert abs(c - 0.665 * 2 / 3) <= 0.01 and lo <= 0.665 <= hi


def test_fix013_optical_module_redesign_covers_its_evidence(tables):
    """FIX-013 (widen only): the share of Chinese-made optical modules designed out keeps its central of 0 and its range now covers
    B10-010's 0.1-0.5 of pluggable demand on co-packaged or linear-drive optics or copper by 2030."""
    der, ev, params = tables
    lo, c, hi = _values(params, "west.optics_module.design_out")
    e = _ev(ev, "B10-010")
    assert _cites(der, "west.optics_module.design_out", "B10-010") and c == 0 and lo <= e[0] and hi >= e[2]


@pytest.fixture(scope="module")
def model_setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def test_fix014_the_fold_delays_certification_only_where_the_executive_concedes(model_setup):
    """FIX-014: under a fold scenario the allies' certification slips by fold.cert_extra_q only in the draws where the executive concedes
    (fold.u < fold.prob). In a draw without a concession the fold pair equals hold with fold.cert_extra_q non-zero, in the phase-4, -5
    and -6 blocks; under the variant fold_cert_always (the rule before) it does not. In a draw with a concession the slip still delays
    the allies' cut."""
    cfg, table, grid = model_setup
    pairs = [("M", "TC"), ("M-fold", "TCf")]
    # since Q5 (model.fold_ceiling text) the bill text's own row is read in place of fold.cert_extra_q: set every row that can be read
    cert = lambda x: {"fold.cert_extra_q": x, "fold.cert_extra_q.S4281": x, "fold.cert_extra_q.HSUB": x}
    no_fold = values(table, {"fold.u": 0.99, "fold.prob": 0.3} | cert(2.0))
    fold = {"fold.u": 0.0, "fold.prob": 0.9}
    for block in ("phase4", "phase5", "phase6"):
        c = dict(cfg, phase2=cfg[block])
        out, _ = phase2.series(no_fold, c, grid, pairs)
        for s in ("relative_installed", "delay_china_installed", "delay_west_installed"):
            assert np.allclose(out["M", "TC"][s], out["M-fold", "TCf"][s]), (block, s)
        old, _ = phase2.series(no_fold, variant_cfg(c, "fold_cert_always"), grid, pairs)
        assert not np.allclose(old["M", "TC"]["delay_china_installed"], old["M-fold", "TCf"]["delay_china_installed"]), block
        slip, _ = phase2.series(values(table, fold | cert(2.0)), c, grid, pairs[1:])
        none, _ = phase2.series(values(table, fold | cert(0.0)), c, grid, pairs[1:])
        assert not np.allclose(slip["M-fold", "TCf"]["delay_china_installed"], none["M-fold", "TCf"]["delay_china_installed"]), block
