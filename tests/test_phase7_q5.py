"""Phase 7, block Q5 (research/Q5/model_handoff.md; TOY_MODEL_PHASE7.md B.2): fold timing as a mixture, fold depth capped by the
legal ceiling per text, and the joint Dutch-US fold's sensitivity, all through model.core.derived.

- The old flags (variant fold_phase6) change nothing: derived returns p itself and reads none of the new rows (it runs on the phase-6
  parameter table, which has none), and the China and West blocks reproduce the phase-6 canonical run's per-draw outputs for the fold
  and concession pairs.
- Mixture: the fold comes at fold.q_fast where fold.q_fast_u is below the text's weight, at fold.q_slow where it is not, and the China
  block's concession and the West's end of retaliation read that same value.
- Ceiling: a scenario's relief is the text's row (so it never passes the row's drawn value, nor its high end, the cap), for each text.
- Sampling: the mixture's draw and modes are in the copula group fold as down (heavier retaliation, more fast folds), the text rows as
  up; the modes are drawn triangular.
- The proposals check reports nothing for Q5, and every Q5 proposal has a status.
Small deterministic cases only: no ensemble is run to look at results."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import china, phase2, west
from model.core import apply_overrides, common_groups, derived, load_params, make_grid, ranged, sample, values
from model.p6out import LEAD, slice_cfg
from model.p7out import reference_table
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ("S4281", "HR8170", "SA6691", "HSUB")


@pytest.fixture(scope="module")
def model():
    """The default config with the phase-6 scenario block (the M family, written for S. 4281), the tables and the grid."""
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, dict(cfg, phase2=cfg["phase6"]), load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def _draws(table, cfg, n, seed=1):
    st = cfg["stochastic"]
    names, X = sample(table, n, seed, st["distribution"], st["common"], st.get("triangular", ()), st.get("split", ()))
    return [values(table, dict(zip(names, x))) for x in X]


def _text(cfg, text):
    return dict(cfg, model=dict(cfg["model"], bill_text=text))


def _china(p, cfg, grid, scenario):
    return china.simulate(p, cfg, grid, scenario, base=china.simulate(p, cfg, grid))["C"]


def _west(p, cfg, grid, retaliation):
    return west.simulate(p, cfg, grid, {**retaliation, "sunset": False}, base=west.simulate(p, cfg, grid))["C"]


# --- (a) the old flags reproduce the model before the change -------------------------------------------------------------------


def test_old_flags_return_p_itself_and_read_no_new_row(model):
    cfg, c6, table, grid = model
    ref = reference_table(cfg)  # the phase-6 canonical run's parameters: none of Q5's new rows
    assert "fold.q_fast_u" not in ref.index and "fold.relief_goods.S4281" not in ref.index
    old = variant_cfg(c6, "fold_phase6")
    assert old["model"]["nl_joint"] == "as_drawn"
    for p in _draws(ref, cfg, 4) + _draws(table, cfg, 4):
        assert derived(p, old) is p
    # a config without the settings (the backtest configs carry their own model block) reads them at their old values
    missing = dict(c6, model={k: v for k, v in c6["model"].items() if k not in ("bill_text", "fold_timing", "fold_ceiling", "nl_joint")})
    p = values(ref)
    assert derived(p, missing) is p


def test_old_flags_reproduce_the_phase6_canonical_run(model):
    """The China and West blocks with the Q5 flags at their old values (and FIX-008 undone, as the chain's first step does) give the
    phase-6 canonical run's per-draw outputs exactly, on its own parameter table, for the pairs that read the fold and concession rows."""
    cfg, c6, table, grid = model
    path = ROOT / cfg["phase7"]["reference_run"] / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("the reference run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    pairs = [["M-fold", "TCf"], ["M-fold-NLsolo", "TCf"], ["M-fold-allies", "TCf"], ["M+conc-impl", "R0"]]
    old = {**cfg["model"], **cfg["variants"]["chain7_phase6"], **cfg["variants"]["fold_phase6"]}
    base = slice_cfg(dict(cfg, model=old, phase2=dict(cfg["phase6"], report={"q5": pairs}), stochastic=dict(cfg["stochastic"], draws=8)), *LEAD)
    _, _, stack, _ = phase2.ensemble(reference_table(cfg), base, grid)
    o = pd.read_parquet(path, filters=[("slice", "==", "p-central_op-defect"), ("draw", "<", 8)])
    for a, r in pairs:
        for s in ("relative_installed", "delay_china_installed", "delay_west_installed"):
            w = o[(o.allied == a) & (o.retaliation == r) & (o.series == s)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
            assert len(w) == 8, (a, r, s)
            assert np.allclose(stack[a, r][s][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r, s)


# --- (b) the mixture ---------------------------------------------------------------------------------------------------------


def test_mixture_takes_the_mode_the_draw_picks_and_both_blocks_read_it(model):
    cfg, c6, table, grid = model
    allied, retaliation, _ = phase2.specs(c6)
    single = variant_cfg(c6, "fold_timing_single")
    share = float(table.value_central["fold.q_fast_share.S4281"])
    over = {"fold.u": 0.0, "fold.q_fast": 0.5, "fold.q_slow": 3.0}  # the US folds in this draw; the two modes far apart
    # hill-climb MT (model.tc_cells own): at the cells' own central depth (0.1) no West input binds under TCf and the end of retaliation
    # moves nothing; held at the shared row's central (the rule before) the batteries bind, so the West's check below can show the mode
    # (D-HC-48 moved the shared central to 0.75, where the batteries no longer bind here: hold the cells at the full cutoff, 1)
    over["retal.TC.depth.cells"] = 1.0
    # (D-HC-66 (6), the power rows of 13 Nov 2026, moved west.battery.stock_months' central 2 -> 2.5, where the batteries no longer
    # bind here either, nor at the old central 2 with the other power rows moved: hold the stock at its low, 1, so the case binds)
    over["west.battery.stock_months"] = 1.0
    runs = {}
    for u, mode in ((share - 0.2, 0.5), (share + 0.2, 3.0), (share, 3.0)):  # at the share itself the slow mode (u < share is fast)
        p = values(table, {**over, "fold.q_fast_u": u})
        assert derived(p, c6)["fold.q"] == mode
        q = values(table, {**over, "fold.q_fast_u": u, "fold.q": mode})  # the single row at the mode, read under the old timing
        z, w = _china(p, c6, grid, allied["M-fold"]), _west(p, c6, grid, retaliation["TCf"])
        assert np.array_equal(z, _china(q, single, grid, allied["M-fold"]))  # the concession (China)
        assert np.array_equal(w, _west(q, single, grid, retaliation["TCf"]))  # the end of retaliation (West)
        runs[mode] = z, w
    assert not np.array_equal(runs[0.5][1], runs[3.0][1])  # the West's end of retaliation follows the mode
    # China's compute follows it too where the US cut binds: under the mirror the allies' cuts (NL, JP and, since Q7, KR and SG on the HBM
    # bonders) bind and a US-only fold leaves China's compute where it was, so the check is made with the US cutting alone
    us_alone = {k: v for k, v in allied["M-fold"].items() if k.rsplit(":", 1)[-1] not in ("NL", "JP", "KR", "SG")} | {"NL": 0, "JP": 0}
    fast, slow = (_china(values(table, {**over, "fold.q_fast_u": u}), c6, grid, us_alone) for u in (share - 0.2, share + 0.2))
    assert not np.array_equal(fast, slow)
    # the allies' easing dates read the same fold.q (M-fold-NLsolo: fold.q + allyfold.NL.solo_after_us_q)
    p = values(table, {**over, "fold.q_fast_u": share - 0.2, "allyfold.NL.solo_u": 0.0})
    q = values(table, {**over, "fold.q_fast_u": share - 0.2, "allyfold.NL.solo_u": 0.0, "fold.q": 0.5})
    assert np.array_equal(_china(p, c6, grid, allied["M-fold-NLsolo"]), _china(q, single, grid, allied["M-fold-NLsolo"]))


def test_mixture_weight_is_the_texts(model):
    cfg, c6, table, grid = model
    for text in TEXTS:
        share = float(table.value_central[f"fold.q_fast_share.{text}"])
        for u in (share - 0.05, share + 0.05):
            p = values(table, {"fold.q_fast_u": u})
            assert derived(p, _text(c6, text))["fold.q"] == (p["fold.q_fast"] if u < share else p["fold.q_slow"])


# --- (b) the ceiling ---------------------------------------------------------------------------------------------------------


def test_ceiling_reads_the_texts_rows_and_never_passes_the_cap(model):
    cfg, c6, table, grid = model
    r = ranged(table)
    for text in TEXTS:
        ct = _text(c6, text)
        for p in _draws(table, cfg, 30, seed=11):
            q = derived(p, ct)
            for row in ("fold.relief_goods", "fold.relief_service", "concession.relief_goods"):
                own = f"{row}.{text}"
                assert q[row] == p[own] and r[own][0] <= q[row] <= r[own][2], (text, row)
            for row in ("fold.cert_extra_q", "concession.relief_service", "fold.prob"):
                own = f"{row}.{text}"
                assert q[row] == (p[own] if own in p else p[row]), (text, row)
    assert {t for t in TEXTS if f"fold.prob.{t}" in table.index} == {"HSUB"}  # S. 4281's fold.prob is the row itself
    assert {t for t in TEXTS if f"fold.cert_extra_q.{t}" in table.index} == {"S4281", "HSUB", "SA6691"}  # SA 6691's own (D-HC-50)


def test_the_scenarios_relief_is_the_texts_row(model):
    """Under the ceiling, the fold's and the concession's relief are the text's rows: a run equals the uncapped run with the single rows
    set to the text rows' values, and the single rows are not read. The text rows matter (a different value changes the run): shown
    on the fold that eases every lever (M-fold-p4: the US fold's own relief, on the US lever alone, can leave compute unchanged where
    the Dutch scanners bind) and on the concession."""
    cfg, c6, table, grid = model
    allied, _, _ = phase2.specs(c6)
    uncapped = variant_cfg(c6, "fold_uncapped")
    cases = {
        "M-fold": {"fold.relief_goods": 0.3, "fold.relief_service": 0.1, "fold.cert_extra_q": 2.0},
        "M-fold-p4": {"fold.relief_goods": 0.3, "fold.relief_service": 0.1, "fold.cert_extra_q": 2.0},
        "M+conc-impl": {"concession.relief_goods": 0.3, "concession.relief_service": 0.1},
    }
    for scenario, rows in cases.items():
        over = {"fold.u": 0.0, **{f"{k}.S4281": v for k, v in rows.items()}}
        z = _china(values(table, over), c6, grid, allied[scenario])
        assert np.array_equal(z, _china(values(table, {**over, **rows}), uncapped, grid, allied[scenario])), scenario
        other = {k: 1.0 - v / 4 for k, v in rows.items()}  # the single rows elsewhere: not read
        assert np.array_equal(z, _china(values(table, {**over, **other}), c6, grid, allied[scenario])), scenario
        if scenario != "M-fold":
            deeper = {**over, **{f"{k}.S4281": 0.7 for k in rows if "relief" in k}}
            assert not np.array_equal(z, _china(values(table, deeper), c6, grid, allied[scenario])), scenario


def test_the_house_substitutes_fold_probability_is_its_own(model):
    """fold.prob.HSUB under the House substitute, fold.prob itself under S. 4281; the record of which events happened follows."""
    cfg, c6, table, grid = model
    p = values(table, {"fold.u": 0.5, "fold.prob": 0.45, "fold.prob.HSUB": 0.55})
    assert not phase2.series(p, c6, grid, [("M-fold", "TCf")])[1]["fold"]
    assert phase2.series(p, _text(c6, "HSUB"), grid, [("M-fold", "TCf")])[1]["fold"]


# --- (b) the joint Dutch-US fold's sensitivity ---------------------------------------------------------------------------------


def test_nl_joint_sensitivity_reads_its_own_row(model):
    cfg, c6, table, grid = model
    allied, _, _ = phase2.specs(c6)
    sens = variant_cfg(c6, "nl_joint_sensitivity")
    over = {"fold.u": 0.0, "allyfold.NL.solo_u": 0.5, "allyfold.NL.solo_prob_fold": 0.55, "allyfold.NL.solo_prob_fold.sens": 0.45}
    p = values(table, over)
    assert derived(p, sens)["allyfold.NL.solo_prob_fold"] == 0.45 and derived(p, c6)["allyfold.NL.solo_prob_fold"] == 0.55
    assert not phase2.series(p, sens, grid, [("M-fold-NLsolo", "TCf")])[1]["solo_NL_joint"]
    assert phase2.series(p, c6, grid, [("M-fold-NLsolo", "TCf")])[1]["solo_NL_joint"]
    q = values(table, {**over, "allyfold.NL.solo_prob_fold": 0.45})  # the as-drawn reading at the sensitivity's value
    assert np.array_equal(_china(p, sens, grid, allied["M-fold-NLsolo"]), _china(q, c6, grid, allied["M-fold-NLsolo"]))
    assert not np.array_equal(_china(p, sens, grid, allied["M-fold-NLsolo"]), _china(p, c6, grid, allied["M-fold-NLsolo"]))


# --- derived itself ----------------------------------------------------------------------------------------------------------


def test_derived_leaves_p_alone_keeps_its_type_and_is_idempotent(model):
    cfg, c6, table, grid = model
    p = values(table)
    before = dict(p)
    q = derived(p, c6)
    assert p == before and q is not p and derived(q, c6) == q

    class Recorded(dict):
        pass

    assert type(derived(Recorded(p), c6)) is Recorded  # a dict that records its reads (tests/test_model.py) goes on recording


# --- sampling ------------------------------------------------------------------------------------------------------------------


def test_copula_signs_and_triangular_modes(model):
    cfg, c6, table, grid = model
    common = cfg["stochastic"]["common"]
    groups = common_groups(table, common)
    for name in ("fold.q", "fold.q_fast", "fold.q_slow", "fold.q_fast_u"):
        assert groups[name] == ("fold", -1), name
    texts = [n for n in ranged(table) if n.split(".")[0] == "fold" and n.split(".")[-1] in TEXTS]
    assert texts and all(groups[n] == ("fold", 1) for n in texts)
    assert not [n for n in groups if n.startswith(("concession.", "allyfold.NL.solo_prob_fold"))]  # as their single rows: no group
    share = float(table.value_central["fold.q_fast_share.S4281"])

    def fast(factor):
        t = apply_overrides(table, {"sample.fold.factor": factor, "sample.fold.corr": 0.9})
        names, X = sample(t, 400, 5, cfg["stochastic"]["distribution"], common, cfg["stochastic"]["triangular"])
        return float((X[:, names.index("fold.q_fast_u")] < share).mean())

    assert fast(0.9) > fast(0.5) + 0.2 > fast(0.1) + 0.4  # heavier retaliation (a high factor), more fast folds
    names, X = sample(table, 4000, 7, cfg["stochastic"]["distribution"], common, cfg["stochastic"]["triangular"])
    for name, (lo, mid, hi) in (("fold.q_fast", (0.15, 0.4, 0.75)), ("fold.q_slow", (0.75, 1.5, 4.0))):
        x = X[:, names.index(name)]
        assert x.min() >= lo and x.max() <= hi and abs(np.median(x) - _tri_median(lo, mid, hi)) < 0.03 * (hi - lo), name


def _tri_median(lo, mid, hi):
    return lo + np.sqrt((hi - lo) * (mid - lo) / 2) if mid - lo >= (hi - lo) / 2 else hi - np.sqrt((hi - lo) * (hi - mid) / 2)


# --- (c) the proposals ---------------------------------------------------------------------------------------------------------


def test_the_q5_proposals_check_is_clean_and_every_proposal_has_a_status():
    from pipeline.evidence import proposals

    assert [x for x in proposals.check() if x.startswith("Q5-")] == []
    q5 = [p for p in proposals.specs() if p["block"] == "Q5"]
    assert len(q5) == 48 and all(p.get("status") in ("adopted", "rejected", "deferred") and p.get("reason") for p in q5)
