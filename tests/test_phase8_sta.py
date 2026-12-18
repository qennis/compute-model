"""Phase 8, block STA (docs/prompts/TOY_MODEL_PHASE8.md section 3; the answers to Q100, Q5, Q16 and Q13; analysis_plan/deviations.yaml
D170-D173; docs/reorg/FIX_LOG.md FIX-025).

- With every new flag at its old value the code is the phase-7 code: the snapshot tests/snapshots/phase8_sta_p7.npz holds the outputs of
  the code before the block (commit 8d8f830) under the phase-7 canonical run's own config and parameter table (runs/p6-2c20f5afd7eb),
  which carry none of the new flags, so the new code reads each at its old rule. Made with `python -m tests.test_phase8_sta <dir>`,
  <dir> holding that commit's `model` package copied as `model_old`.
- Q100 (FIX-025): comparisons at a threshold that decide a share of draws count a difference within model.share_tie_tol as a tie.
- Q5: the qualification lag falls on the AI subfleet's share of a group's imports only.
- Q16: a licensing concession raises the licensed cap by concession.cap_rise of it, in the fill state.
- Q13: the all-chips stock is reported beside the frontier-usable headline, from the same draws, leaving every other series as it was."""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest
import yaml

from model import china, phase2, ties
from model.core import PARAM_COLUMNS, load_params, make_grid, sample, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "tests" / "snapshots" / "phase8_sta_p7.npz"
REF = ROOT / "runs" / "p6-2c20f5afd7eb"  # the phase-7 canonical run: its config and parameter table
KEYS = ("N_Z", "C", "C_used", "C_used_flat", "C_used_trend", "made", "inflow", "rented", "chip_rate")
# old settings beside the run's own (the code paths each new flag touches): the licensed fill state (Q16), imports on arrival and the
# AI fabs' fleet share of imports (Q5)
OLD = {"run": {}, "fill": {"licensed_state": "fill"}, "arrival": {"import_qual": "arrival"}, "fleet": {"ai_inflow": "fleet"}}
SCEN = {
    "cut": {"US": 1.0, "NL": 1.0, "JP": 1.0, "CHIPS": 1.0, "sunset": False},
    "partial": {"US": 1.0, "NL": 0.3, "CHIPS": 0.5},
    "conc": {"US": 1.0, "CHIPS": 0.5, "concession_q": 0, "licensed_add": "concession.licensed_add"},
}
PAIRS = [("M", "TC"), ("M-full", "TC"), ("M+conc-chips", "R0")]
NEW = {"share_tie_tol", "import_qual_scope", "licensed_cap_rise", "report_stock_all"}


def _cfg():
    return yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))


def _with(cfg, **flags):
    return cfg | {"model": cfg["model"] | flags}


def _ref():
    cfg = yaml.safe_load(open(REF / "config.yaml"))
    table = pd.read_csv(REF / "params_used.csv", dtype=str, keep_default_na=False).set_index("param")[PARAM_COLUMNS[1:]]
    return cfg, table, make_grid(cfg["horizon"])


def _old_runs(simulate, series, cfg, table, grid, new_code=False):
    """name -> array: the China block under each old setting, draw and scenario, and phase2.series on the phase-6 block's pairs."""
    assert not NEW & set(cfg["model"]), "the reference config predates the block"
    names, X = sample(table, 2, 23)
    draws = [values(table)] + [values(table, dict(zip(names, x))) for x in X]
    out = {}
    for o, flags in OLD.items():
        c = _with(cfg, **flags)
        for i, p in enumerate(draws):
            b = simulate(p, c, grid)
            for s, c_a in {"base": None, **SCEN}.items():
                z = b if c_a is None else simulate(p, c, grid, c_a, base=b)
                for k in KEYS:
                    if k in z:
                        out[f"{o}|{i}|{s}|{k}"] = np.asarray(z[k], dtype=float)
                for k, x in z.get("nonfab", {}).items():
                    out[f"{o}|{i}|{s}|nonfab.{k}"] = np.asarray(x, dtype=float)
    c6 = dict(cfg, phase2=cfg["phase6"])
    for i, p in enumerate(draws[:2]):
        ser, _ = series(p, c6, grid, PAIRS, stock_all=True) if new_code else series(p, c6, grid, PAIRS)
        for (a, r), row in ser.items():
            for s, x in row.items():
                out[f"series|{i}|{a}|{r}|{s}"] = np.asarray(x, dtype=float)
    return out


@pytest.fixture(scope="module")
def default():
    cfg = _cfg()
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


@pytest.fixture(scope="module")
def draws(default):
    _, table, _ = default
    names, X = sample(table, 6, 47)
    return [values(table)] + [values(table, dict(zip(names, x))) for x in X]


# --- the old flags are the old code ----------------------------------------------------------------------------------------------


def test_old_settings_reproduce_the_phase7_code():
    """The phase-7 canonical run's config (none of the new flags: each read at its old rule) and parameter table: the China block and
    the phase-2 series equal the code before the block, to a relative 1e-12 (FIX-017; bit for bit on macOS, where the snapshot was made)."""
    if not SNAP.exists():
        pytest.skip("no snapshot")
    snap = np.load(SNAP)
    old = {n: snap[f"a{i}"] for i, n in enumerate(snap["names"].tolist())}
    cfg, table, grid = _ref()
    cfg = _with(cfg, import_backlog="twice", growth_basis="per_tool")  # the run predates FIX-046 and FIX-050, whose fixed rules are the code's defaults
    new = _old_runs(china.simulate, phase2.series, cfg, table, grid, new_code=True)
    assert sorted(new) == sorted(old)
    bad = [k for k in old if not np.allclose(new[k], old[k], rtol=1e-12, atol=0, equal_nan=True)]
    assert not bad, bad[:10]


def test_old_variants_name_the_rule_before(default):
    cfg, _, _ = default
    v, m = cfg["variants"], cfg["model"]
    old = {
        "share_tie_exact": ("share_tie_tol", 0),
        "import_qual_all": ("import_qual_scope", "all"),
        "licensed_cap_fixed": ("licensed_cap_rise", "none"),
        "stock_all_unreported": ("report_stock_all", "none"),
    }
    for name, (flag, value) in old.items():
        assert v[name] == {flag: value} and m[flag] != value and v["sta_old"][flag] == value, name
    assert (m["share_tie_tol"], m["import_qual_scope"], m["licensed_cap_rise"], m["report_stock_all"]) == (1e-9, "ai", "concession", "headline")
    # the code's own default for each flag is the rule before, so a config without them (a backtest's, an old run's) runs as before
    assert ties.tol({"model": {}}) == 0.0 and china.ai_import_share({}, "litho", "logic", {"import_qual_scope": "all"}) == 1.0
    assert phase2.stock_all_names({"model": {"stock_def": "fu"}, "phase2": {}}, [("M", "TC")]) == set()


# --- Q100: ties at a threshold ---------------------------------------------------------------------------------------------------


def test_tie_tolerance_zero_is_the_exact_comparison():
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=(50, 7)), rng.normal(size=(50, 7))
    b[::3] = a[::3]  # exact ties
    for f, op in ((ties.gt, np.greater), (ties.ge, np.greater_equal), (ties.lt, np.less), (ties.le, np.less_equal)):
        assert np.array_equal(f(a, b, 0.0), op(a, b))
        assert np.array_equal(f(a, 3.0, 0.0), op(a, 3.0))
    stack = {("M", "R0"): {f"{s}_{m}": a * 6 for m in phase2.MEASURES for s in ("relative", "delay_china", "delay_west")}}
    ex = phase2.exceedance(stack, [1, 3])
    assert np.allclose(ex[ex.months == 3].share.to_numpy()[:7], ((a * 6) > 3).mean(axis=0))


def test_a_difference_within_the_tolerance_counts_as_a_tie():
    t = 1e-9
    mine, theirs = np.array([2.0 - 1e-12, 2.0, 2.0 + 1e-12, 1.5]), np.array([2.0, 2.0, 2.0, 2.0])
    assert ties.ge(mine, theirs, t).tolist() == [True, True, True, False]
    assert (mine >= theirs).tolist() == [False, True, True, False]  # exact: a last-digit difference decides the side
    x = np.array([3.0 + 1e-12, 3.0, 3.0 - 1e-12, 3.1])
    assert ties.gt(x, 3, t).tolist() == [False, False, False, True] and ties.lt(-x, -3, t).tolist() == [False, False, False, True]
    assert ties.le(x, 3, t).tolist() == [True, True, True, False]
    stack = {("M", "R0"): {f"{s}_{m}": np.tile(x, (2, 1)) for m in phase2.MEASURES for s in ("relative", "delay_china", "delay_west")}}
    ex = phase2.exceedance(stack, [3], t)
    assert ex.share.iloc[:4].tolist() == [0.0, 0.0, 0.0, 1.0]
    band, exd, _ = phase2.paired(stack, ("M", "R0"), ("M", "R0"), "relative_installed", [0], "self", t)
    assert (exd.share_above == 0).all() and (exd.share_below == 0).all()


def test_the_tolerance_is_set_once_and_read_everywhere(default):
    cfg, _, _ = default
    assert ties.tol(cfg) == 1e-9 and ties.tol(variant_cfg(cfg, "share_tie_exact")) == 0.0
    from pipeline.evidence import build_db
    from pipeline.validation import voi

    assert voi.TIE_TOL == 1e-9 and build_db.tie_tol() == 1e-9
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE outputs AS SELECT * FROM (VALUES ('r', 's', 'M', 'TC', 'x', 1, 3.000000000001), ('r', 's', 'M', 'TC', 'x', 1, 3.5))"
        " t(run_id, slice, allied, retaliation, series, q_since_cut, value)"
    )
    for tie, want in ((repr(1e-9), 0.5), (repr(0.0), 1.0)):
        sql = build_db.VIEWS["headline_summary"].format(root=ROOT, tie=tie)
        assert con.execute(f"SELECT share_over_3 FROM ({sql})").fetchone()[0] == want


# --- Q5: the qualification lag on the AI subfleet's imports ----------------------------------------------------------------------


def _arrivals(p, cfg, grid, group):
    cut = lambda lever, item, kind=None: np.where(np.arange(grid.n) >= 2, 1.0, 0.0)
    return china._groups(p, cfg, grid, cut)[group]["M"]


def test_the_ai_import_share_is_the_inflow_row_or_the_fab_share(default, draws):
    cfg, _, _ = default
    m = cfg["model"]
    p = draws[1]
    assert china.ai_import_share(p, "litho", "logic", m) == p["fleet.logic.ai_inflow_share"]
    assert china.ai_import_share(p, "etch", "logic", m) == p["fleet.logic.ai_inflow_share"]  # etch reads the logic chain's row
    assert china.ai_import_share(p, "hbm_tsv", "hbm", m) == p["fleet.hbm.ai_fab_share"]  # no HBM inflow row: the fab share
    assert china.ai_import_share(p, "litho", "logic", m | {"ai_inflow": "fleet"}) == p["fleet.logic.ai_fab_share"]
    assert china.ai_import_share(p, "litho", "logic", m | {"import_qual_scope": "all"}) == 1.0
    assert china.ai_import_share({}, "litho", "logic", m) == 1.0  # a config without the rows (a backtest)


def test_only_the_ai_share_of_imports_waits_for_qualification(default, draws):
    """Arrivals are (1 - a) x imports now + a x imports lag quarters earlier; a = 1 is the phase-7 pipeline, a = 0 imports on arrival.
    The mixture is exact where imports do not depend on the qualification rule: lithography, and the HBM groups under the flat pace
    (hbm_import_flat). Under the build-out pace (D277, HIP) a group's additions scale with its working fleet at t=0, which is net of the
    qualification pipeline, so each rule starts from its own fleet and the arrivals are not a mixture; test_hip pins that rule."""
    cfg0, _, grid = default
    for p in draws[:3]:
        p = dict(p, **{"fleet.import_qual_lag_q": 3.0})
        for g, row in (("litho", "fleet.logic.ai_inflow_share"), ("hbm_tsv", "fleet.hbm.ai_fab_share")):
            cfg = variant_cfg(cfg0, "hbm_import_flat") if g.startswith("hbm") else cfg0
            a = p[row]
            ai, every, now = (_arrivals(p, _with(cfg, **f), grid, g) for f in ({}, {"import_qual_scope": "all"}, {"import_qual": "arrival"}))
            assert np.allclose(ai, (1 - a) * now + a * every, rtol=1e-12, atol=0), g
            assert np.allclose(_arrivals(dict(p, **{row: 1.0}), cfg, grid, g), every, rtol=1e-12, atol=0)
            assert np.allclose(_arrivals(dict(p, **{row: 0.0}), cfg, grid, g), now, rtol=1e-12, atol=0)
            assert np.any(ai != every) and np.any(ai != now)


def test_with_the_lag_on_the_ai_share_a_cut_reaches_the_fleet_between_the_two_rules(default, draws):
    """Under FIX-046's rule before (twice: every rule starts from N_W0) the lagged fleets stay above the fleet on arrival, the more so the
    more imports are lagged. Under the fixed rule (once) the pipeline's backlog is part of N_W0, so the order turns: the lagged fleets
    are the ones still waiting for tools, below the fleet on arrival, the more so the more imports are lagged; once the lag has passed
    after the cut the gap is what is still in the pipeline (the leaked imports of the last lag), which is constant."""
    cfg, _, grid = default
    cut = SCEN["cut"]
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: the pipeline's order without buying ahead (a surge adds to every rule alike)
    for p in draws[:3]:
        runs = {}
        for rule in ("twice", "once"):
            for name, f in (("ai", {}), ("all", {"import_qual_scope": "all"}), ("arrival", {"import_qual": "arrival"})):
                c = _with(cfg, import_backlog=rule, **f)
                b = china.simulate(p, c, grid)
                runs[rule, name] = china.simulate(p, c, grid, cut, base=b)["N"]["litho"]["W"]
        assert np.all(runs["twice", "arrival"] <= runs["twice", "ai"] + 1e-9) and np.all(runs["twice", "ai"] <= runs["twice", "all"] + 1e-9)
        after = grid.cut_step(p) + grid.steps(p["fleet.import_qual_lag_q"])
        assert np.all(runs["once", "all"] <= runs["once", "ai"] + 1e-9) and np.all(runs["once", "ai"] <= runs["once", "arrival"] + 1e-9)
        for name in ("ai", "all"):
            gap = runs["once", "arrival"][after:] - runs["once", name][after:]
            assert np.allclose(gap, gap[0], rtol=1e-9, atol=1e-9), name


# --- Q16: a concession may raise the licensed cap ----------------------------------------------------------------------------------


def test_a_concession_raises_the_cap_in_the_fill_state_only(default, draws):
    cfg, _, grid = default
    fill, fixed = _with(cfg, licensed_state="fill"), _with(cfg, licensed_state="fill", licensed_cap_rise="none")
    conc = {"US": 1.0, "concession_q": 0, "licensed_add": 0.5}  # a large concession, so the cap binds it
    rose = 0
    for p in draws:
        p = dict(p, **{"concession.licensed_ramp_q": 1.0})
        cap = p["nonfab.licensed.cap"] / china.nonfab_unit(p, fill)[1]  # D-RS-F1R-01: the cap in the model's unit
        bf, bx = china.simulate(p, fill, grid), china.simulate(p, fixed, grid)
        assert all(np.array_equal(bf[k], bx[k]) for k in KEYS)  # no concession in the baseline: nothing changes
        zf, zx = china.simulate(p, fill, grid, conc, base=bf), china.simulate(p, fixed, grid, conc, base=bx)
        start = bf["chip_rate"][0]
        total_f, total_x = (np.sum(z["nonfab"]["licensed"]) * grid.dt_q / start for z in (zf, zx))
        assert total_x <= cap * (1 + 1e-9) and total_f <= cap * (1 + p["concession.cap_rise"]) * (1 + 1e-9)
        assert total_f >= total_x - 1e-12
        rose += total_f > cap * (1 + 1e-9)
        z0 = china.simulate(dict(p, **{"concession.cap_rise": 0.0}), fill, grid, conc, base=bf)  # a rise of 0 is the fixed cap
        assert all(np.array_equal(z0[k], zx[k]) for k in KEYS)
        ration = _with(cfg, licensed_state="ration", licensed_cap=True)  # FX11: the rule before, the ration state uncapped
        br = china.simulate(p, ration, grid)
        zr = china.simulate(p, ration, grid, conc, base=br)
        zr_fixed = china.simulate(p, _with(ration, licensed_cap_rise="none"), grid, conc, base=br)
        assert all(np.array_equal(zr[k], zr_fixed[k]) for k in KEYS)  # the ration state has no cap to raise
    assert rose > 0


def test_the_cap_rise_row_is_a_grade_d_judgement(default):
    _, table, _ = default
    row = table.loc["concession.cap_rise"]
    assert (row.value_low, row.value_central, row.value_high) == ("0", "0.15", "0.5")
    grades = pd.read_csv(ROOT / "evidence" / "tables" / "parameter_grades.csv").set_index("param_id")
    assert grades.loc["concession.cap_rise", "grade"] == "D" and grades.loc["concession.cap_rise", "method"] == "judgement"
    changes = yaml.safe_load(open(ROOT / "configs" / "phase8_changes.yaml"))["changes"]
    assert "concession.cap_rise" in changes["Q16"]


# --- Q13: the all-chips stock beside the frontier-usable headline -------------------------------------------------------------------


def test_the_all_chips_series_leaves_the_frontier_usable_series_unchanged(default, draws):
    cfg, _, grid = default
    # D-PILZ-MERGE-ALLCOMPUTE-01: all chips is the default; the series beside the FU stock is read under the named variant stock_fu_t2k
    c6 = dict(variant_cfg(cfg, "stock_fu_t2k"), phase2=cfg["phase6"])
    pairs = [("M", "TC"), ("M-full", "TC"), ("M-fold", "TCf"), ("M-noJP", "R0")]
    for p in draws[:2]:
        on, _ = phase2.series(p, c6, grid, pairs, stock_all=True)
        off, _ = phase2.series(p, c6, grid, pairs)
        al, _ = phase2.series(p, variant_cfg(c6, "stock_all"), grid, pairs)
        for pair in pairs:
            assert set(off[pair]) <= set(on[pair])
            assert all(np.array_equal(on[pair][s], off[pair][s]) for s in off[pair]), pair
        for pair in [("M", "TC"), ("M-full", "TC"), ("M-fold", "TCf")]:  # the headline pairs: the all-chips run's own delays
            x = on[pair]
            assert np.allclose(x["delay_china_installed_all"], al[pair]["delay_china_installed"], rtol=1e-12, atol=1e-12)
            assert np.allclose(x["relative_installed_all"], al[pair]["relative_installed"], rtol=1e-12, atol=1e-12)
            assert np.allclose(x["relative_installed_all"], x["delay_china_installed_all"] - x["delay_west_installed"], atol=1e-9)
        assert "relative_installed_all" not in on["M-noJP", "R0"]  # not a headline text
        assert not any(
            s.endswith("_all") for s in phase2.series(draws[0], variant_cfg(c6, "stock_all_unreported"), grid, pairs[:1], stock_all=True)[0]["M", "TC"]
        )


def test_which_texts_get_the_all_chips_series(default):
    cfg, _, _ = default
    assert phase2.stock_all_names(dict(cfg, phase2=cfg["phase6"]), [("M", "TC")]) == set()  # the default (all) counts every chip already
    c6 = dict(variant_cfg(cfg, "stock_fu_t2k"), phase2=cfg["phase6"])  # D-PILZ-MERGE-ALLCOMPUTE-01: the FU stock is a named variant
    pairs = [("M", "TC"), ("M-noJP", "R0")]
    head = {a for a, _ in (tuple(x) for x in cfg["phase6"]["report"]["headline"])}
    # phase 8b: and the headline's texts under each certification scenario (phase6.cert_report)
    assert phase2.stock_all_names(c6, pairs) == head | {a for a, _, b, _ in phase2.cert_pairs(c6) if b in head}
    assert phase2.stock_all_names(_with(c6, report_stock_all="all"), pairs) == {"M", "M-noJP"}
    assert phase2.stock_all_names(variant_cfg(c6, "stock_all"), pairs) == set()  # every chip counted already


def main(old_dir):
    """Write the snapshot from the code before the block: `old_dir` holds that code's `model` package copied as `model_old`."""
    sys.path.insert(0, str(old_dir))
    from model_old import china as old_china
    from model_old import phase2 as old_phase2

    cfg, table, grid = _ref()
    runs = _old_runs(old_china.simulate, old_phase2.series, cfg, table, grid)
    np.savez_compressed(SNAP, names=np.array(list(runs)), **{f"a{i}": x for i, x in enumerate(runs.values())})
    print(f"snapshot written: {SNAP.relative_to(ROOT)} ({len(runs)} arrays)")


if __name__ == "__main__":
    main(sys.argv[1])
