"""Block DB (hill-climb PLAN.md item 6; D-HC-11 point 4; D-HC-12): the decision brief (pipeline.reports.decision_brief) runs on the
canonical run, and the numbers it prints match their source files, read here independently of the generator."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import verdicts as V
from pipeline.reports import decision_brief as DB

ROOT = Path(__file__).resolve().parents[1]
RUN = "p6-6fa8548e7d22"  # the canonical run when block DB was written (read only)
RES = ROOT / "validation" / "results"


@pytest.fixture(scope="module")
def src():
    # the brief also reads the run's gitignored outputs (draws, robustness draws): skip where they are absent (a fresh worktree)
    if not (ROOT / "runs" / RUN / "ROBUSTNESS.csv").exists() or not (ROOT / "runs" / RUN / "outputs" / "robustness_draws.parquet").exists():
        pytest.skip("the canonical run's files are not here")
    return DB.load(RUN)


@pytest.fixture(scope="module")
def text(src):
    return "\n".join(DB.build(src))


def _grid(allied: str, retaliation: str, q: int, cert: str = "C-B-fast") -> pd.Series:
    g = pd.read_csv(ROOT / "runs" / RUN / "headline_grid6.csv")
    want = allied if cert == "C-B-fast" else f"{allied}~{cert}"
    x = g[
        (g.p == "central")
        & (g.smic_op == "defect")
        & (g.series == "relative_installed")
        & (g.allied == want)
        & (g.retaliation == retaliation)
        & (g.q_since_cut == q)
        & (g.cert == cert)
    ]
    assert len(x) == 1
    return x.iloc[0]


def _row(text: str, start: str) -> str:
    """The first table row that starts so (a case's row in section 1's table comes before its rows in section 2's)."""
    rows = [ln for ln in text.splitlines() if ln.startswith(start)]
    assert rows, start
    return rows[0]


def test_it_runs_and_has_the_four_sections(text):
    for h in ("## 1. The question and the answer", "## 2. What it turns on", "## 3. What would settle it", "## 4. How much to trust it"):
        assert h in text
    assert f"run {RUN}" in text
    assert "nan" not in text.lower().replace("nanjing", "").replace("maintenance", "")


def test_headline_and_its_band_match_the_grid_and_the_slice_table(text):
    h16 = _grid("M", "TC", 16)
    # D-HC-21: the answer by China's response, three unranked rows (no reprioritisation, mix, full), each with its band and share
    for start, allied in (("| No further reprioritisation", "M"), ("| AI fabs first within each fab", "M-mix"), ("| Full priority to the AI fabs", "M-full")):
        c16, c28 = _grid(allied, "TC", 16), _grid(allied, "TC", 28)
        row = _row(text, start)
        # FIX-063: a "> 3 months in" column beside "> 1 month in"
        # FIX-072 (block RP2, AR6 L11): every row carries the median's MC interval between the median and its band
        assert re.search(
            re.escape(f"| {c16.p50:.1f} ")
            + r"\[MC [-0-9.]+, [-0-9.]+\] "
            + re.escape(
                f"({c16.p05:.1f} to {c16.p95:.1f}) | {DB.pct(c16.share_over_1)} | {DB.pct(c16.share_over_3)} | {c28.p50:.1f} ({c28.p05:.1f} to {c28.p95:.1f}) |"
            ),
            row,
        ), row
    assert "no central case" in text
    # the slice's own headline table (phase 5's writer) gives the same lead number
    t5 = pd.read_csv(ROOT / "runs" / RUN / "slice_p-central_op-defect" / "headline_table5.csv")
    x = t5[(t5.allied == "M") & (t5.retaliation == "TC") & (t5.series == "relative_installed") & (t5.q_since_cut == 16)].iloc[0]
    assert f"{x.p50:.1f}" == f"{h16.p50:.1f}"
    full = _grid("M-full", "TC", 16)
    row = _row(text, "| US holds, full-priority reallocation |")
    assert f"| {full.p50:.1f} ({full.p05:.1f} to {full.p95:.1f}) |" in row


def test_robustness_readings_match_the_verdicts_recomputed_from_the_run(text):
    d = ROOT / "runs" / RUN
    cfg = yaml.safe_load((d / "config.yaml").read_text())
    v, f = V.compute(pd.read_csv(d / "ROBUSTNESS.csv"), cfg)
    for label, _, _, a, r in DB.PAIRS:
        row = _row(text, f"| {label} |")
        for k in (16, 28):
            x = f[(f.measure == "installed") & (f.allied == a) & (f.retaliation == r) & (f.q_since_cut == k)]
            if x.empty:  # a run before D257 has no mix pairs: the brief says so
                assert "not in the run" in row, label
                continue
            x = x.iloc[0]
            if x.floor_full == x.floor_full:
                assert f"robustly over {x.floor_full:g} month" in row
            elif x.ceiling_full != x.ceiling_full:
                c = v[v.claim == f"relative delay (installed) > 1 months at {k}q, {a}, {r}"].iloc[0]
                sh = lambda x: ">99%" if 0.995 <= x < 1 else f"{100 * x:.0f}%"  # noqa: E731  (AR12 N1: 100% only for every draw)
                assert f"holds in {sh(c.min_share)} to {sh(c.max_share)} of draws" in row
    # the scenario table: C-A, hold, none, at 16 quarters
    ca = _grid("M", "TC", 16, "C-A")
    x = f[(f.measure == "installed") & (f.allied == "M") & (f.retaliation == "TC") & (f.q_since_cut == 16)].iloc[0]
    row = _row(text, "| C-A |")
    assert row.split(" | ")[1].startswith(f"{ca.p50:.1f} ({ca.p05:.1f} to {ca.p95:.1f})")
    # FIX-072 (AR6 M5): a non-default scenario's robust reading rests on its own specification alone, so the brief leaves it to the card
    assert "robustly" not in row.split(" | ")[1]
    # the binding specifications of the headline claim, with their shares
    c = v[v.claim == "relative delay (installed) > 1 months at 16q, M, TC"].iloc[0]
    first = c.binding_specs.split("; ")[0]
    assert first in _row(text, "| US holds, no reallocation | 16 |")


def test_bis_response_and_value_of_information_match_their_files(src, text):
    b = pd.read_csv(ROOT / "runs" / RUN / "cert_headline8b.csv")
    b = b[(b.allied == "M") & (b.retaliation == "TC") & (b.series == "relative_installed") & (b.q_since_cut == 16) & (b.cert == "C-B-fast")]
    lo, hi = (b.set_index("response").loc[k, "p50"] for k in ("R-component", "R-direct"))
    assert f"from {lo:.1f} months (the (c)(3) reach at the low end of its range) to {hi:.1f}" in text
    w = pd.read_csv(RES / "worth_learning.csv").sort_values("voi_score", ascending=False)
    skip = DB.not_read(src)  # D-HC-23 (AR R2): rows the model does not read are marked, not ranked
    for i, r in enumerate(w[~w.param.isin(list(skip))].head(3).itertuples(), 1):
        assert _row(text, f"| {i} | `{r.param}` |").split(" | ")[3] == f"{100 * r.voi_score:.0f}%"
    for r in w.head(3).itertuples():
        if r.param in skip:
            assert _row(text, f"| (not ranked) | `{r.param}` |")
    D = pd.read_csv(RES / "voi_decisions.csv")
    e = D[D.decision == "enact S. 4281 if E[relative delay at 16q] > 0 months (M-full, TC)"].evpi.iloc[0]
    # the pair's label may carry a note on its choice before the colon (AR9a H1: reversed under the allied-spares rule or uniform draws)
    assert re.search(r"US holds, full-priority reallocation(?: \(the choice[^\n]*?\))?: EVPI " + re.escape(f"{e:.3g}") + " months", text)


def test_validation_numbers_match_their_files(src, text):
    s = pd.read_csv(ROOT / "runs" / src.smic_id / "smic_backtest6_scores.csv").query("variant == 'default'").iloc[0]
    assert f"the {100 * s.within_record_1_3_5:.0f}% of draws inside it say little" in text  # AR8a M6
    assert f"the model's 95th percentile is {s.growth_p95:.2f}x" in text
    assert f"median {s.growth_p50:.2f}x" in text
    hm = pd.read_csv(RES / "history_matching.csv")
    for r in hm.itertuples():
        assert f"{r.episode} {100 * r.nroy_share:.0f}%" in text
    pp = pd.read_csv(RES / "prior_predictive.csv")
    out = pp.kind == "output"  # FIX-072 (AR6 M11): counted by kind
    assert f"{(out & (pp.verdict == 'consistent')).sum()} of {out.sum()} model outputs consistent" in text
    assert f"{(~out & (pp.verdict == 'consistent')).sum()} of {(~out).sum()} input rows reproduce the evidence" in text
    a = pd.read_csv(ROOT / "validation" / "audit" / "results.csv").set_index("stratum")
    u, w = a.loc["all (unweighted)"], a.loc["all (weighted by stratum size)"]  # FIX-072 (AR6 M12): the weighted rate first
    assert f"errors in {DB.pct(w.error_rate)} of the evidence base (weighted by stratum size); {DB.pct(u.error_rate)} of the {int(u.verifiable)} rows" in text


def test_the_smic_backtest_is_the_one_made_with_the_run():
    runs = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False).set_index("run_id")
    sid = DB.smic_run(RUN)
    assert sid and sid.startswith("smic6-")
    assert runs.loc[sid, "git_sha"] == runs.loc[RUN, "git_sha"]


def test_depth_slices_are_reported_when_the_run_has_them(src):
    flip = pd.DataFrame(
        [
            dict(
                allied="M-full",
                retaliation="TC",
                q_since_cut=16,
                threshold_months=0,
                grid="0.5 0.75 1",
                margins="0.5 0.06 -2.6",
                flips=1,
                flip_depth=0.763,
                all_flip_depths="0.763",
                choice_at_low="enact",
                choice_at_high="no bill",
                drawn_margin=-0.7,
                drawn_choice="no bill",
            )
        ]
    )
    dec = pd.DataFrame(
        [
            dict(
                setting=st,
                depth=dp,
                decision="policy",
                allied="M-full",
                retaliation="TC",
                q_since_cut=16,
                threshold_months=0,
                expected_delay=e,
                margin=e,
                probability=np.nan,
                choice="enact" if e > 0 else "no bill",
            )
            for st, dp, e in (("drawn", np.nan, -0.73), ("depth=0.5", 0.5, 0.51), ("depth=0.9", 0.9, -0.96))
        ]
    )
    text = "\n".join(DB.section2(dataclasses.replace(src, depth_flip=flip, depth_decisions=dec)))
    row = _row(text, "| US holds, full-priority reallocation | -0.73")
    assert "-0.73 (no bill" in row and "0.51 (enact" in row and "0.76 (enact below, no bill above)" in row  # FIX-054: MC s.e. beside each
    text = "\n".join(DB.section2(dataclasses.replace(src, depth_flip=None, depth_decisions=None)))
    assert "they come from the next canonical run" in text


def test_what_it_is_is_a_definition_never_a_source_note():
    """Hill-climb FX4 (AR3 V8): the brief's row 6 showed hbm_thin.wheel_blade.dom_share_end's note ("Web search 2026-10-09 ...") as
    "What it is": the note was the row's evidence. A source note is never shown; the row has its own text, others a generic one."""
    from types import SimpleNamespace

    note = "Web search 2026-10-09 (secondary, unverified): Guangli says domestic soft dicing blades are in small-volume sales. More."
    gap = pd.DataFrame(
        {
            "param": ["hbm_thin.wheel_blade.dom_share_end", "etch.esc.dom_share_end", "etch.esc.alpha"],
            "description": [note, "Web search: one maker. More.", "Response rate: share of import shortfall replaced. X."],
        }
    )
    s = SimpleNamespace(gap=gap)
    row6 = DB.plain(s, "hbm_thin.wheel_blade.dom_share_end")
    assert row6 == DB.PARAM_TEXT["hbm_thin.wheel_blade.dom_share_end"] and "Web search" not in row6 and "made in China" in row6
    assert DB.plain(s, "etch.esc.dom_share_end") == "the share of `etch.esc` made in China by the end of its substitution ramp"
    assert DB.plain(s, "etch.esc.alpha").startswith("Response rate")  # a definition note is still used
    assert DB.plain(SimpleNamespace(gap=None), "x.unknown") == ""


# ---- hill-climb FX12 (review AR12): each fixed sentence under the run's default and its variant ----------------------------------

RUN12 = "p6-9bafeff74994"  # the canonical run review AR12 read (read only; its draws are gitignored)


@pytest.fixture(scope="module")
def src12():
    d = ROOT / "runs" / RUN12
    if not (d / "ROBUSTNESS.csv").exists() or not (d / "outputs" / "robustness_draws.parquet").exists():
        pytest.skip("run p6-9bafeff74994's files are not here")
    return DB.load(RUN12)


def _with_model(s, **kw):
    cfg = dict(s.cfg)
    cfg["model"] = {**(s.cfg.get("model") or {}), **kw}
    return dataclasses.replace(s, cfg=cfg)


def test_fx12_n1_n2_formatters():
    assert DB.f1(-0.04) == "0.0" and DB.f1(-0.0) == "0.0" and DB.f1(-0.05) == "-0.1" and DB.f1(0.04) == "0.0"
    assert DB.pct(0.999) == ">99%" and DB.pct(0.995) == ">99%" and DB.pct(1.0) == "100%" and DB.pct(0.994) == "99%"


def test_fx12_c1_compute_share_is_not_called_free_of_the_growth_rows(src12):
    gd = DB.growth_dependence(src12.run_dir)
    assert gd is not None and gd["rho_share"] > gd["rho_months"] > -1  # AR12: +0.47 against +0.09
    assert gd["share"][0] < gd["share"][-1]
    line = DB.compute_share_line(src12)
    assert "does not depend" not in line and "not a conversion through the growth-rate judgements, but it is not free of them" in line
    assert f"rises from about {DB.f1(gd['share'][0])}% to {DB.f1(gd['share'][-1])}%" in line
    # without the draws (a run before them): the qualitative form, no false claim and no numbers
    q = DB.growth_sentence(None)
    assert "not free of them" in q and "does not depend" not in q and "%" not in q
    co = "\n".join(DB.coheadline_lines(src12, [("No reallocation", "M")]))
    assert "does not depend" not in co and "this measure is not converted through them, though it still moves with China's own chip growth (on " in co
    co = "\n".join(DB.coheadline_lines(dataclasses.replace(src12, run_dir=ROOT / "runs" / "absent"), [("No reallocation", "M")]))
    assert "still moves with China's own chip growth (FE4-1)" in co


def test_fx12_c2_c5_nonfab_text_reads_the_demand_response_and_the_measures(src12):
    on = DB.nonfab_text(src12.pp, short=True, cfg=src12.cfg, run_dir=src12.run_dir)
    assert "likeliest" not in on and "no demand-side response" not in on and "holds those streams fixed" not in on
    assert "lets two of those streams answer the cut" in on and "within the US cap" in on and "never takes the stock above" in on
    assert "(`demand_response_off`, section 2)" in on and "renting more compute abroad in answer to the cut is not modelled" in on
    # C5: S. 4281 itself, and the measures that may travel with it, named with their streams where the run has their figures
    assert (
        "S. 4281 itself touches none of it (the measures that may travel with it do: RASA the compute rented abroad, the Chip "
        "Security Act smuggled chips, AI OVERWATCH licensed imports; their figures are below)" in on
    )
    assert "the brief gives their figures" in DB.nonfab_text(src12.pp, cfg=src12.cfg, run_dir=src12.run_dir)
    off = DB.nonfab_text(src12.pp, short=True, cfg={**src12.cfg, "model": {**src12.cfg["model"], "demand_response": "off"}}, run_dir=src12.run_dir)
    assert "gives China no demand-side response" in off and "holds those streams fixed" in off and "likeliest" not in off
    # the measures in the headline (model.measures), no run figures needed
    inh = DB.nonfab_text(src12.pp, cfg={**src12.cfg, "model": {**src12.cfg["model"], "measures": ["RASA"]}})
    assert "(the measures in these figures do: RASA the compute rented abroad)" in inh
    bare = DB.nonfab_text(src12.pp, cfg={"model": {"demand_response": "on"}})
    assert "S. 4281 itself touches none of it, so" in bare and "switching that response off" not in bare


def test_fx12_c2_c6_limitations_and_the_beside_text(src12):
    up = DB.card_limitations(src12)[0]
    assert "China's demand-side response is partial" in up and "gets no demand-side response" not in up
    assert "gets no demand-side response" in DB.card_limitations(_with_model(src12, demand_response="off"))[0]
    assert "within the US cap" not in DB.dr_text({"model": {"licensed_cap": False}})
    b = DB.BESIDE_SPECS["demand_response_off"]
    assert "in a share of draws that rises with the shortfall" in b and "their joint extra never taking the stock above" in b


def test_fx12_c3_resist_reads_the_config(src12):
    jr = DB.pair_diff(src12.draws, ("M+JPresist", "R0"), ("M", "R0"))
    _, down = DB.direction_items(src12.run_dir, src12.cfg, src12.params_used, jr)
    d = "; ".join(down)
    assert src12.cfg["model"]["resist"] == "bill"
    assert "beyond Japanese ArF photoresist, which is in the headline" in d and "outside the headline" not in d
    _, down = DB.direction_items(src12.run_dir, {**src12.cfg, "model": {**src12.cfg["model"], "resist": "none"}}, src12.params_used, dict(change=4.6))
    assert "outside the headline (the companion `M+JPresist`: +4.6 months" in "; ".join(down)


def test_fx12_c4_gate_sentence_reads_the_default_mechanisms():
    ib = pd.DataFrame(
        dict(
            subject=["surge", "pullforward", "mechanisms_all"],
            verdict=["INCONCLUSIVE"] * 3,
            decided_by=["primary S cell neither excludes the default nor the spec", "the Q conjunction is not met", "neither conjunction is met"],
        )
    )
    on = DB.import_gate_text(ib, {"model": {"surge": True, "pullforward": True}})
    assert "the default's surge (inconclusive: the primary S cell excludes neither the surge nor `no_surge`)" in on
    assert "pull-forward (inconclusive: the Q conjunction that would rule out the pull-forward is not met)" in on
    assert "leaves the default's mechanisms in the headline and their alternatives (`no_surge`, `no_pullforward`) in the gate" in on
    off = DB.import_gate_text(ib, {"model": {"surge": False, "pullforward": False}})
    assert "`surge` (inconclusive: primary S cell neither excludes the default nor the spec)" in off
    assert off.endswith("Inconclusive leaves them in the gate.") and "default's" not in off


def test_fx12_n3_w3_reach_line(src12):
    r = DB.reach_line(src12)
    assert "(buying ahead's own part is -0.2 months, the per-draw median)" in r
    assert "D-HC-50's reading of sec. 6040's list" in r and "over 1 month in >99% of draws" in r
    r = DB.reach_line(_with_model(src12, surge=False))
    assert "buying ahead's own part" not in r
