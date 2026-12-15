"""Block FX2 (D-HC-23; docs/hillclimb/readings/AR.md H1, R2, R3, R4, R6, R8): the decision brief's and the model card's reporting fixes.

Mechanism tests on small tables; the ones that need the canonical run's files skip where they are not here."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pandas as pd
import pytest
import yaml

from pipeline.reports import decision_brief as DB
from pipeline.reports import model_card as MC
from pipeline.reports import verdicts_md
from pipeline.reports.unread import unread_rows

ROOT = Path(__file__).resolve().parents[1]
PARAMS = {
    "west.nd_magnet.china_share",
    "west.nd_magnet.exposure",
    "west.nd_magnet.origin_share",
    "west.dy_magnet.china_share",
    "west.dy_magnet.exposure",
    "etch.M0_rel",
    "etch.rate_q",
    "hbm.M0_rel",
    "retal.TC.depth",
    "retal.TC.depth.metals",
}
GROUPS = {"shared": "retal.TC.depth", "groups": {"retal.TC.depth.metals": ["gallium", "germanium"], "retal.TC.depth.ree": ["nd_magnet"]}}


def test_unread_rows_follow_the_settings():
    split = dict(model=dict(nd_magnet_share="split", dy_magnet_share="split", import_rate="own", tc_depth="split"), tc_depth_groups=GROUPS)
    u = unread_rows(split, PARAMS)
    assert set(u) == {"west.nd_magnet.china_share", "west.dy_magnet.china_share", "etch.M0_rel"}  # hbm has no rate_q: read
    joint = dict(model=dict(nd_magnet_share="joint", import_rate="relative", tc_depth="shared"), tc_depth_groups=GROUPS)
    u = unread_rows(joint, PARAMS)
    # joint: exposure unread (dy_magnet's setting missing means joint); relative: rate_q unread; shared: the group rows unread
    assert set(u) == {"west.nd_magnet.exposure", "west.dy_magnet.exposure", "etch.rate_q", "retal.TC.depth.metals"}


def test_unread_rows_on_the_current_config():
    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    params = set(pd.concat([pd.read_csv(p, usecols=["param"]) for p in sorted((ROOT / "params").glob("*.csv"))]).param)
    u = unread_rows(cfg, params)
    assert {"west.nd_magnet.china_share", "west.dy_magnet.china_share", "etch.M0_rel"} <= set(u)  # AR M4's three rows
    assert "retal.TC.depth" not in u and "west.nd_magnet.origin_share" not in u


def test_not_read_rows_says_when_the_run_predates_the_change():
    now = dict(model=dict(nd_magnet_share="split"))
    worth = pd.DataFrame(dict(param=["a", "b"], voi_score=[0.1, 0.0], moves_decisions=[True, False]))
    out = DB.not_read_rows(dict(model=dict(nd_magnet_share="joint")), now, PARAMS, PARAMS, worth)
    assert "predates the change" in out["west.nd_magnet.china_share"]
    assert out["b"].startswith("no decision output moves")
    out = DB.not_read_rows(now, now, PARAMS, PARAMS, worth)
    assert "predates" not in out["west.nd_magnet.china_share"]


def _voi(decision: str, evpi: float, floor: float, rows: list[tuple[str, float, bool]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            dict(
                param=p,
                decision=decision,
                evppi=sh * evpi,
                evpi=evpi,
                share_of_evpi=sh,
                noise_floor_95=floor,
                above_noise=ab,
                kind="learnable",
                share_ranked=sh,
                above_noise_ranked=ab,
            )
            for p, sh, ab in rows
        ]
    )


def _src(voi: pd.DataFrame):
    return type("S", (), dict(voi_decisions=voi))()


def test_evpi_lines_show_only_shares_above_the_floor():
    at_floor = _voi(
        "enact S. 4281 if E[relative delay at 16q] > 0 months (M-fold, TCf)",
        0.0048,
        0.0048,
        [("etch.a", 1.0, True), ("etch.b", 1.0, True), ("etch.c", 0.7, True)],
    )
    saturated = _voi("enact S. 4281 if E[relative delay at 16q] > 0 months (M, TC)", 0.0154, 0.0047, [("x", 1.0, True), ("y", 1.0, True), ("z", 0.5, True)])
    clear = _voi(
        "enact S. 4281 if E[relative delay at 16q] > 0 months (M-full, TC)",
        0.73,
        0.0115,
        [
            ("west.nd_magnet.china_share", 0.20, True),
            ("hbm.growth_q", 0.16, True),
            ("noise", 0.30, False),
            ("c", 0.14, True),
            ("d", 0.11, True),
            ("e", 0.05, True),
        ],
    )
    out = "\n".join(DB.evpi_lines(_src(pd.concat([at_floor, saturated, clear])), {"west.nd_magnet.china_share": "not read"}))
    assert "US folds, no reallocation: EVPI 0.0048 months, at or below its noise floor" in out and "etch.a" not in out
    assert "US holds, no reallocation: EVPI 0.0154 months (noise floor 0.0047); 2 parameters each remove all of it" in out and "`x`" not in out
    assert "US holds, full-priority reallocation: EVPI 0.73 months; `hbm.growth_q` 16%, `c` 14%, `d` 11%." in out
    assert "`noise`" not in out and "100%" not in out
    assert "Also ranked above them, not counted: `west.nd_magnet.china_share` 20%, not read" in out


@pytest.fixture(scope="module")
def src():
    run = DB.canonical_run()
    if not (ROOT / "runs" / run / "ROBUSTNESS.csv").exists():
        pytest.skip("the canonical run's files are not here")
    return DB.load(run)


def test_depth_wording_names_the_rows_held_and_drawn(src):
    cfg = dict(
        src.cfg,
        depth_slices=dict(param="retal.TC.depth", **{"with": ["retal.TC.depth.ree"]}),
        model=dict(tc_depth="split"),
        tc_depth_groups=dict(shared="retal.TC.depth", groups={"retal.TC.depth.metals": ["gallium", "germanium"], "retal.TC.depth.ree": ["dy_magnet"]}),
    )
    t = DB.held_text(dataclasses.replace(src, cfg=cfg))
    assert t == ("`retal.TC.depth` and `retal.TC.depth.ree` held at each depth (`retal.TC.depth.metals` (gallium, germanium) stays drawn on its own record)")
    t = DB.held_text(dataclasses.replace(src, cfg=dict(src.cfg, depth_slices=dict(param="retal.TC.depth"), model=dict(tc_depth="shared"))))
    assert t == "`retal.TC.depth` held at each depth"


def test_value_of_information_marks_unread_rows(src):
    worth = pd.DataFrame(
        dict(
            param=["west.nd_magnet.china_share", "hbm.growth_q", "etch.headroom"],
            voi_score=[0.1, 0.08, 0.07],
            grade=["C", "C", "C"],
            moves_decisions=[True, True, True],
        )
    )
    cfg_run = dict(src.cfg, model=dict(src.cfg["model"], nd_magnet_share="joint"))
    s = dataclasses.replace(src, worth=worth, cfg=cfg_run, voi_decisions=None)
    text = "\n".join(DB.section3(s, top=2))
    assert "| (not ranked) | `west.nd_magnet.china_share` |" in text and "predates the change" in text
    assert "| 1 | `hbm.growth_q` |" in text and "| 2 | `etch.headroom` |" in text


def test_model_card_reads_the_runs_own_smic_backtest(src):
    sid, df = MC.smic_scores(None, src.run)
    assert sid == DB.smic_run(src.run) == src.smic_id and sid != "20261015-smic-p6"
    want = pd.read_csv(ROOT / "runs" / sid / "smic_backtest6_scores.csv").query("variant == 'default'").iloc[0]
    assert df.iloc[0].within_record_1_3_5 == want.within_record_1_3_5


def test_model_card_forecasts_come_from_the_registry():
    doc = yaml.safe_load((ROOT / "validation" / "forecasts.yaml").read_text())
    fc = MC.forecasts()
    assert len(fc) == len(doc["forecasts"]) and fc.resolution_date.iloc[0] == min(str(f["resolution_date"]) for f in doc["forecasts"])


def test_model_card_value_of_information_list():
    wl = pd.DataFrame(dict(param=["a", "b", "c"], voi_score=[0.1, 0.08, 0.07], variance_share=[0.03, 0.0, 0.1], grade=["C", None, "B"]))
    out = MC.wl_lines(wl, {"a": "not read by the current default (x)"}, top=2)
    assert out == [
        "- (not counted) `a`: 10% in this run, but not read by the current default (x) (grade C)",
        "- `b`: 8% (first-order index 0%; grade none)",
        "- `c`: 7% (first-order index 10%; grade B)",
    ]


def test_live_set_counts_only_the_runs_specs():
    v = pd.DataFrame(dict(claim=["c1"], verdict=["robust"], robust_false=[False], reading_live=["robust"]))
    f = pd.DataFrame(columns=["headline", "q_since_cut"])
    classes = pd.DataFrame({"spec": ["default", "old1", "old2", "gone_later"], "class": ["default"] + ["superseded on evidence"] * 3})
    live = lambda out: next(x for x in out if x.startswith("- Live set"))  # noqa: E731
    assert "without the 3 specifications" in live(verdicts_md.lines(v, f, classes))
    assert "without the 2 specifications" in live(verdicts_md.lines(v, f, classes, specs=["default", "old1", "old2"]))


def test_uncommitted_code_is_marked_and_refused_for_release(monkeypatch):
    monkeypatch.setattr(DB, "git_sha", lambda: "abc1234+uncommitted")
    w = DB.uncommitted_warning()
    assert w and w[0].startswith("**Not a release document: built from uncommitted code (code abc1234+uncommitted")
    with pytest.raises(SystemExit, match="refused for release"):
        DB.refuse_uncommitted(["--release"], "docs/X.md")
    DB.refuse_uncommitted([], "docs/X.md")  # without --release: written, and marked
    monkeypatch.setattr(DB, "git_sha", lambda: "abc1234")
    assert DB.uncommitted_warning() == []
    DB.refuse_uncommitted(["--release"], "docs/X.md")


# hill-climb FX12 (review AR12): the card's sentences on the growth rows, the demand response and buying ahead, under the run's default
# and its variant
RUN12 = "p6-9bafeff74994"


def _card12(**model):
    d = ROOT / "runs" / RUN12
    if not (d / "outputs" / "robustness_draws.parquet").exists():
        pytest.skip("run p6-9bafeff74994's files are not here")
    cfg = yaml.safe_load((d / "config.yaml").read_text())
    cfg["model"] = {**cfg["model"], **model}
    pu = pd.read_csv(d / "params_used.csv", dtype=str, keep_default_na=False)
    return "\n".join(MC.mt_limitations(RUN12, d, cfg, pu))


def test_fx12_card_limitations_read_the_config():
    t = _card12()
    assert "which does not depend on the growth rates" not in t
    assert "which is not converted through the growth rates (though it still moves with China's own chip growth: on this run" in t
    assert "**Demand-side response, partial.**" in t and "likeliest" not in t and "**No demand-side response.**" not in t
    assert "(`demand_response_off`) moves the delay by +0.3 months at 16 quarters" in t
    assert "**No roadmap slip.**" in t and "Buying ahead between enactment and the cut is in the headline (D-HC-49" in t
    assert "without it the delay is 9.3 months, not 9.2 (`no_stockpile`)" in t and "the brief gives `surge`" not in t
    assert "beyond Japanese ArF photoresist, which is in the headline" in t and "`M+JPresist`" not in t
    t = _card12(demand_response="off", surge=False, resist="none")
    assert "**No demand-side response.**" in t and "likeliest" not in t and "Demand-side response, partial" not in t
    assert "**No roadmap slip, no surge.**" in t and "the brief gives `surge`" in t
    assert "outside the headline" in t


def test_fx12_card_what_is_modelled_nonfab_sentence():
    d = ROOT / "runs" / RUN12
    if not (d / "outputs" / "robustness_draws.parquet").exists():
        pytest.skip("run p6-9bafeff74994's files are not here")
    cfg = yaml.safe_load((d / "config.yaml").read_text())
    pp = pd.read_csv(ROOT / "validation" / "results" / "prior_predictive.csv")
    t = DB.nonfab_text(pp, cfg=cfg, run_dir=d)
    assert "moves the headline delay by +0.3 months (`demand_response_off`, the brief's section 2)" in t and "likeliest" not in t
