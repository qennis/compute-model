"""Phase 7, block Q7: the HBM back end (research/Q7/model_handoff.md; proposals evidence/proposals/Q7.yaml; deviations
docs/phase7/deviations/q7.yaml). The Korean and Singaporean levers on the bonders (model.hbm_kr_sg), the two cases of current controls
(model.hbm_backend_pre_cut), node_x for the HBM process tables (model.process_node_x), and the handoff's tool counts, counted
fractionally in the HBM groups (model.hbm_whole_tools)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import china, p7out, phase2
from model.core import common_groups, load_params, make_grid, sample, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
OLD = {"hbm_kr_sg": False, "process_node_x": "rows", "hbm_backend_pre_cut": "chain", "hbm_whole_tools": True}  # the block's flags, phase-6 values
HBM = ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


@pytest.fixture(scope="module")
def draws(setup):
    cfg, table, _ = setup
    names, X = sample(table, 3, seed=7)
    return [values(table)] + [values(table, dict(zip(names, x))) for x in X]


def _with(cfg, **model):
    return dict(cfg, model=dict(cfg["model"], **model))


def _allied(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]


def _same(a, b):
    """The China block's outputs equal exactly: compute, chip output and every group's tools and chips."""
    return (
        np.array_equal(a["C"], b["C"])
        and np.array_equal(a["chip_rate"], b["chip_rate"])
        and all(np.array_equal(a["U"][g][v], b["U"][g][v]) and np.array_equal(a["N"][g][v], b["N"][g][v]) for g in a["U"] for v in "WD")
        and all(np.array_equal(a["chips"][g], b["chips"][g]) for g in a["chips"])
    )


def _without_kr_sg(c_a):
    return {k: v for k, v in c_a.items() if k.rsplit(":", 1)[-1] not in ("KR", "SG") and k != "hbm_kr_sg"}


# --- (a) the old settings are the phase-6 model -----------------------------------------------------------------------------------


def test_old_settings_reproduce_the_phase6_canonical_run(setup):
    """With the block's flags at their old values (in chain7_phase6, the phase-6 step of the chain of effects) and the phase-6 parameter
    table, every China-side series of the reference run's lead slice is reproduced draw for draw on the pairs that cut the HBM back end."""
    from model.p6out import LEAD, slice_cfg

    cfg, _, grid = setup
    path = ROOT / cfg["phase7"]["reference_run"] / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("the reference run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    pairs = [["M", "R0"], ["M-full", "R0"], ["M-floor", "R0"], ["M-fold", "R0"], ["M-NLimposed", "R0"], ["M-JPimposed", "R0"]]
    base = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"], report={"q7": pairs}), stochastic=dict(cfg["stochastic"], draws=8)), *LEAD)
    old = variant_cfg(base, "chain7_phase6")
    assert all(old["model"][k] == v for k, v in OLD.items())
    _, _, stack, _ = phase2.ensemble(p7out.reference_table(cfg), old, grid)
    o = pd.read_parquet(path)
    o = o[(o.slice == "p-central_op-" + LEAD[1]) & (o.draw < 8)]
    n = 0
    for a, r in pairs:
        for s in ("delay_china_installed", "rest_loss", "fade_loss_ai", "fade_loss_rest", "relative_installed"):
            w = o[(o.allied == a) & (o.retaliation == r) & (o.series == s)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
            assert len(w) == 8, (a, r, s)
            assert np.allclose(stack[a, r][s][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r, s)
            n += 1
    assert n == len(pairs) * 5


def test_old_settings_have_the_phase6_structure(setup, draws):
    """Without the flag the bonders' vendors are US and JP only, the bond head is one part on its own lever (KR), and the marked KR and SG
    keys of the mirror are dropped: M runs exactly as the phase-6 M without them. Under hbm_lever the flag is not read at all."""
    cfg, table, grid = setup
    allied = _allied(cfg)
    for spec in ("hbm_kr_sg_off", "hbm_lever"):
        c = variant_cfg(cfg, spec)
        for p in draws:
            split = china.vendors(p, c, "hbm_bond")
            assert split is None if spec == "hbm_lever" else set(split) == {"US", "JP"}
            heads = [s for s in china.part_specs(p, c) if s["group"] == "hbm_bond"]
            assert len(heads) == 1 and "lever_name" not in heads[0] and p[heads[0]["params"] + ".lever"] == "KR"
            base = china.simulate(p, c, grid)
            for name in ("M", "M-full", "M-fold"):
                assert allied[name]["hbm_kr_sg"] and allied[name]["KR"] == 1 and allied[name]["SG"] == 1
                assert _same(china.simulate(p, c, grid, allied[name], base=base), china.simulate(p, c, grid, _without_kr_sg(allied[name]), base=base))


# --- (b) hbm_kr_sg ------------------------------------------------------------------------------------------------------------------


def test_kr_sg_with_zero_shares_is_the_flag_off(setup, draws):
    """The zero-effect limit: with no Korean or Singaporean bonders the flag changes nothing, baseline or scenario. Under the phase-7 rule
    for the bonders' heads (bond_head_kr_sg): since phase 8 (Q21) the flag also puts the US and Japanese bonders' heads on their levers
    (tests/test_phase8_stb.py)."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "bond_head_kr_sg")
    off = _with(cfg, hbm_kr_sg=False)
    allied = _allied(cfg)
    for p in draws:
        q = p | {"hbm.bond.share_kr": 0.0, "hbm.bond.share_sgnl": 0.0}
        b1, b0 = china.simulate(q, cfg, grid), china.simulate(q, off, grid)
        assert _same(b1, b0)
        for name in ("M", "M-full", "M-fold", "M-NLimposed"):
            assert _same(china.simulate(q, cfg, grid, allied[name], base=b1), china.simulate(q, off, grid, allied[name], base=b0)), name


def test_kr_sg_cuts_reach_only_the_bonders(setup, draws):
    """KR and SG sit only on the bonders: a cut on both changes the bonders' tool imports (by their shares) and the Korean and Singaporean
    bonders' heads, and nothing else in the fleet; the other bonders' heads are supplied as in the baseline."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: buying ahead adds bonders at the cut; this test is of the levers' reach
    for p in draws:
        split = china.vendors(p, cfg, "hbm_bond")
        assert {"KR", "SG"} <= set(split) and 0 < split["KR"] and 0 < split["SG"]
        heads = {s["name"]: s["lever_name"] for s in china.part_specs(p, cfg) if s["group"] == "hbm_bond"}
        # since phase 8 (Q21) the US and Japanese bonders' heads are on their levers too (the rest: only where the shares leave one)
        assert heads == {f"bond_head_{x.lower()}": x for x in split} | ({"bond_head_other": "OTHER"} if sum(split.values()) < 1 - 1e-9 else {})
        base = china.simulate(p, cfg, grid)
        cut = china.simulate(p, cfg, grid, {"KR": 1.0, "SG": 1.0, "hbm_kr_sg": True}, base=base)
        for g in base["N"]:
            same = np.array_equal(cut["N"][g]["W"], base["N"][g]["W"])
            assert same if g != "hbm_bond" else not same, g
        first = grid.cut_step(p)
        lost = base["N"]["hbm_bond"]["W"][-1] - cut["N"]["hbm_bond"]["W"][-1]
        assert lost > 0 and cut["N"]["hbm_bond"]["W"][first] == base["N"]["hbm_bond"]["W"][first]
        for name in base["m"]:
            same = np.array_equal(cut["m"][name], base["m"][name])
            assert same if name not in ("bond_head_kr", "bond_head_sg") else not same, name


def test_the_mirror_cuts_kr_and_sg_with_the_korean_rows(setup):
    """The mirror reads ally.leakage.KR for both levers and ally.cert_q.KR / .SG for their timing: with the leakage at 1 (and no run-off)
    nothing of KR or SG bites, as with both levers left out; with it at 0 and the lags at 0 the bonders lose their KR and SG shares."""
    cfg, table, grid = setup
    m = _allied(cfg)["M"]
    p = values(table, {"ally.leakage.KR": 1.0, "ally.leakage.decay_q": 1e12, "ally.leakage.window_q": 1e12})  # no run-off under either rule
    base = china.simulate(p, cfg, grid)
    leaky, none = china.simulate(p, cfg, grid, m, base=base), china.simulate(p, cfg, grid, m | {"KR": 0, "SG": 0}, base=base)
    assert np.allclose(leaky["N"]["hbm_bond"]["W"], none["N"]["hbm_bond"]["W"], rtol=1e-6)
    q = values(table, {"ally.leakage.KR": 0.0, "ally.cert_q.KR": 0.0, "ally.cert_q.SG": 0.0})
    base = china.simulate(q, cfg, grid)
    full, none = china.simulate(q, cfg, grid, m, base=base), china.simulate(q, cfg, grid, m | {"KR": 0, "SG": 0}, base=base)
    assert full["N"]["hbm_bond"]["W"][-1] < none["N"]["hbm_bond"]["W"][-1]
    for g in base["N"]:
        if g != "hbm_bond":
            assert np.array_equal(full["N"][g]["W"], none["N"][g]["W"]), g


def test_under_hbm_lever_the_bonders_are_never_cut(setup, draws):
    """hbm_lever (decision 7 undone): the bonders' single lever is KR and the mirror's KR and SG keys are dropped, so the bonders' tool
    imports are those of the baseline, as in phase 5; the flag changes nothing there. An unmarked KR key (the diagnostic A3+KR) still cuts."""
    cfg, table, grid = setup
    lever = variant_cfg(cfg, "hbm_lever")
    allied = _allied(cfg)
    for p in draws:
        base = china.simulate(p, lever, grid)
        for name in ("M", "M-full", "M-fold"):
            run = china.simulate(p, lever, grid, allied[name], base=base)
            assert np.array_equal(run["N"]["hbm_bond"]["W"], base["N"]["hbm_bond"]["W"]), name
            assert _same(run, china.simulate(p, _with(lever, hbm_kr_sg=False), grid, allied[name], base=base)), name
        diag = china.simulate(p, lever, grid, cfg["scenarios"]["allied"]["A3+KR"], base=base)
        assert diag["N"]["hbm_bond"]["W"][-1] < base["N"]["hbm_bond"]["W"][-1]


def test_kr_sg_rows_draw_with_the_ally_group(setup):
    cfg, table, _ = setup
    groups = common_groups(table, cfg["stochastic"]["common"])
    for name in ("ally.leakage.KR", "ally.cert_q.KR", "ally.cert_q.SG"):
        assert groups[name] == ("ally", 1), name
    assert table.loc["ally.cert_q.KR", "value_central"] == table.loc["ally.cert_q", "value_central"]


# --- (b) hbm_backend_pre_cut ----------------------------------------------------------------------------------------------------------


def test_case_a_leaves_bonders_and_thinners_uncut_today(setup):
    """Case (a) (variant hbm_backend_uncut): the bonders and thinners have no share already without service, so a cut withdraws it from
    all their tools; case (b) (default) reads hbm.pre_cut.<lever> on every HBM group. Every other group is the same in both cases."""
    cfg, table, grid = setup
    assert set(cfg["china"]["uncut_today"]) == {"hbm_bond", "hbm_thin"}
    p = values(table, {"hbm.pre_cut.US": 1.0})  # every US-lever tool of the chain already without US service
    new = lambda chain, lever, kind: 1.0 - p.get(f"{chain}.pre_cut.{lever}", 0.0)
    first = grid.cut_step(p)
    cut = lambda lever, item, kind=None: (np.arange(grid.n) >= first).astype(float)
    b = china._groups(p, china.active(cfg), grid, cut, new, first=first)
    a = china._groups(p, china.active(variant_cfg(cfg, "hbm_backend_uncut")), grid, cut, new, first=first)
    for g in b:
        uncut = g in cfg["china"]["uncut_today"]
        if g in HBM:
            assert b[g]["rest"]("US") == 0.0 and a[g]["rest"]("US") == (1.0 if uncut else 0.0), g
            assert a[g]["new"]("hbm", "US", "part") == (1.0 if uncut else 0.0), g
        if uncut:  # their US vendors' tools now lose service too
            assert np.all(a[g]["svc"]["ai"] <= b[g]["svc"]["ai"]) and a[g]["svc"]["ai"][-1] < b[g]["svc"]["ai"][-1], g
        else:
            assert all(np.array_equal(a[g]["svc"][w], b[g]["svc"][w]) for w in ("ai", "rest")) and np.array_equal(a[g]["M"], b[g]["M"]), g


# --- (b) process_node_x -------------------------------------------------------------------------------------------------------------


def test_hbm_process_tables_drift_on_the_rest_as_on_the_ai_subfleet(setup):
    """process_node_x q7: the HBM groups' rest (the same HBM lines' other share) loses service as their AI subfleet does; under rows
    (variant process_node_x_rows) it drifts node_x times slower. Etch, which keeps its node_x rows, is the same under both."""
    cfg, table, grid = setup
    p = values(table, {"svc.tsv.profile.node_x": 2.0, "svc.bond.alignment.node_x": 3.0, "svc.hbm_other.process.node_x": 2.0, "svc.etch.chamber.node_x": 2.5})
    first = grid.cut_step(p)
    cut = lambda lever, item, kind=None: (np.arange(grid.n) >= first).astype(float)
    svc = {spec: china._groups(p, china.active(variant_cfg(cfg, spec)), grid, cut, first=first) for spec in ("default", "process_node_x_rows")}
    for g in HBM:
        q7, rows = svc["default"][g]["svc"], svc["process_node_x_rows"][g]["svc"]
        assert q7["ai"][-1] < 1.0, g
        assert np.array_equal(q7["rest"], q7["ai"]) and np.array_equal(rows["ai"], q7["ai"]), g
        assert np.all(rows["rest"] >= rows["ai"]) and rows["rest"][-1] > rows["ai"][-1], g
    for g in ("etch", "track"):
        assert np.array_equal(svc["default"][g]["svc"]["rest"], svc["process_node_x_rows"][g]["svc"]["rest"]), g
        assert svc["default"][g]["svc"]["rest"][-1] > svc["default"][g]["svc"]["ai"][-1], g
    assert set(cfg["china"]["same_process"]) == {cfg["china"]["groups"][g]["subsystems"] for g in HBM}


# --- (b) the tool counts --------------------------------------------------------------------------------------------------------------


def test_baseline_fleets_stay_up_with_the_handoffs_counts(setup, draws):
    """With the handoff's counts (a few tools in some HBM groups) the baseline still orders every part its tools need: no slot of an
    age-cohort part is ever empty. Counted fractionally (default) every HBM group is fully up; the logic groups, and under the variant
    hbm_whole_tools the HBM groups too, lose only the integer floor, under one tool for each part alternative of a group's tightest slot
    and at most 3 tools, as the existing tests allow (with these counts that floor is up to half of a small HBM group)."""
    cfg, table, grid = setup
    lo = values(table, {f"{g}.N_W0": float(table.loc[f"{g}.N_W0", "value_low"]) for g in HBM})
    for spec in ("default", "hbm_whole_tools"):
        # the phase-7 bond head (two lever alternatives and the rest): since phase 8 (Q21) it has up to five, and under hbm_whole_tools
        # its floor can then take up to five tools (still under one per alternative)
        c = variant_cfg(variant_cfg(cfg, spec), "bond_head_kr_sg")
        for p in draws + [lo]:
            assert 1.0 <= p["hbm_thin.N_W0"] and 1.0 <= p["hbm_tsv.N_W0"]  # hbm_tsv low 1 since phase 8 (Q28)
            z = china.simulate(p, c, grid)
            specs = china.part_specs(p, c)
            for g in z["U"]:
                mine = [s for s in specs if s["group"] == g and s["vintage"] == "W"]
                alts = max([sum(1 for s in mine if s["slot"] == slot) for slot in {s["slot"] for s in mine}] or [0])
                down = z["N"][g]["W"] - z["U"][g]["W"]
                if g in HBM and spec == "default":
                    assert np.allclose(down, 0.0, atol=1e-9), (g, down.max())
                assert np.all(down < alts + 1e-9) and np.all(down <= 3.0), (spec, g, down.max(), alts)
            for s in specs:  # every slot of an age-cohort part is filled at baseline (a consumable's use follows the tools running)
                if s["vintage"] == "W" and china._get(p, s["params"], "mean_yr", "part") >= cfg["model"]["consumable_threshold_yr"]:
                    assert np.allclose(z["installed"][s["name"]], z["slots"][s["name"]], rtol=1e-9, atol=1e-9), (spec, s["name"])


def test_fractional_hbm_tools_keep_the_starting_stock_on_starting_output(setup, draws):
    """hbm_whole_tools false: t=0 output is the whole fleet's, on which the starting chip stock is sized (whole-tool floors on a few
    tools would put t=0 output well below it); the logic groups keep their floors, so a run without HBM groups is unchanged."""
    cfg, table, grid = setup
    # as tests/test_model.py checks it: the model before the phase-2 defaults (imported HBM would add to t=0 output)
    c2 = variant_cfg(variant_cfg(cfg, "chip_stock_p6"), "phase3")  # the phase-6 chip stock (Q4/Q6's rules came later): all chips
    c2 = _with(c2, memory_tiers=False, use_trend=False, used_compute=False, nonfab="merged", compliant_stock0="none")  # D269 adds to the stock
    for p in draws:
        z = china.simulate(p, c2, grid)
        assert np.isclose(z["N_Z"][0], p["conv.N_Z0_quarters"] * z["chip_rate"][0], rtol=0.005)
    no_hbm = dict(
        cfg,
        china=dict(
            cfg["china"],
            groups={g: gc for g, gc in cfg["china"]["groups"].items() if gc["chain"] != "hbm"},
            parts=[pc for pc in cfg["china"]["parts"] if pc["group"] not in HBM],
        ),
    )
    p = draws[0]
    assert _same(china.simulate(p, no_hbm, grid), china.simulate(p, _with(no_hbm, hbm_whole_tools=True), grid))


# --- (c) the proposals --------------------------------------------------------------------------------------------------------------


def test_every_q7_proposal_is_settled_and_checks():
    """Every Q7 proposal is adopted, rejected or deferred with a reason, and pipeline.evidence.proposals.check() finds nothing in the block."""
    from pipeline.evidence import proposals

    q7 = [p for p in proposals.specs() if p["block"] == "Q7"]
    assert len(q7) == 64
    for p in q7:
        assert p.get("status") in ("adopted", "rejected", "deferred") and p.get("reason"), p["id"]
    assert [x for x in proposals.check() if x.startswith("Q7-")] == []
