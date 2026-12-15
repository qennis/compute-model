"""Hill-climb block RP2 (FIX-072, from AR6): the readers behind the brief's and the card's new sentences, and the "In short" opening's
numbers against the brief's own tables."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.reports import decision_brief as DB
from pipeline.reports import history_idle as HI
from pipeline.reports import model_card as MCARD
from pipeline.reports import verdicts_md as VM

ROOT = Path(__file__).resolve().parents[1]
RUN = "p6-4e18ee5ebcb5"  # the canonical run block RP2 regenerated the documents against (read only)
CFG = {
    "model": {"cert_scenario": "C-B-fast"},
    "robustness": {"robust_share": 0.9, "fragile_share": 0.7, "measure": "installed"},
    "variants": {"cert_none": {"cert_scenario": "C-none"}},
}
CLASSES = pd.DataFrame(
    dict(
        spec=["default", "a", "b", "gone", "fixed", "cert_none"],
        **{"class": ["live", "live", "live", "superseded on evidence", "superseded on evidence", "live"]},
        reason=["", "", "", "replaced on evidence: D1 cites Q5 (rules 1 and 3)", "replaced on evidence: D234 cites FIX-060 (rules 1 and 3)", ""],
    )
)


def _shares(claim: str, by_spec: dict[str, tuple[float, float]]) -> pd.DataFrame:
    """ROBUSTNESS.csv rows: each spec's share under two bottleneck rules."""
    return pd.DataFrame(
        [
            dict(claim=claim, condition="all draws", bottleneck_mode=m, spec=sp, share=v, n_draws=1000)
            for sp, vals in by_spec.items()
            for m, v in zip(("min", "ces"), vals)
        ]
    )


def test_live_default_sets_aside_the_conditions_and_the_specs_superseded_on_evidence():
    c = DB.claim_name(CFG, 1, 16, "M", "TC")
    sh = _shares(c, {"default": (0.98, 0.97), "a": (0.74, 0.80), "b": (0.85, 0.95), "gone": (0.30, 0.30), "fixed": (0.20, 0.2), "cert_none": (0.37, 0.40)})
    assert DB.live_default_specs(sh, CFG, CLASSES) == ["default", "a", "b"]
    r = DB.live_default(sh, CFG, CLASSES, c)
    assert r["reading"] == "in between" and r["lo"] == 0.74 and r["hi"] == 0.98
    assert DB.not_robust_because(r, 0.9) == [("a", 0.74), ("b", 0.85)]  # each spec's smallest share over the rules, lowest first
    sh2 = _shares(c, {"default": (0.95, 0.96), "a": (0.91, 0.99), "gone": (0.1, 0.1)})
    assert DB.live_default(sh2, CFG, CLASSES, c)["reading"] == "robust"
    assert DB.live_default(sh2, CFG, CLASSES, "no such claim") is None


def test_a_spec_superseded_by_a_fix_says_so():
    assert VM.superseded_label(CLASSES, "fixed") == "superseded by a fix (FIX-060)"
    assert VM.superseded_label(CLASSES, "gone") == "superseded on evidence"
    assert VM.label_superseded("fixed (0.68); a (0.7)", {"fixed", "gone"}, CLASSES) == "fixed (0.68; superseded by a fix (FIX-060)); a (0.7)"


def test_share_text_keeps_a_decimal_near_one():
    assert HI.share_text(0.987) == "98.7%" and HI.share_text(0.5) == "50%" and HI.share_text(0.999) == "99.9%"


def _sb(path: Path, run: str, arms=("default", "no_fade", "no_parts_hist", "no_hist_mech")):
    """Block SD's file (its columns): one row per arm."""
    vals = [(10.6, 0.957, 0.0), (7.9, 0.89, -2.43), (8.3, 0.88, -1.72), (4.8, 0.67, -4.99)]
    pd.DataFrame(
        [
            dict(whatif=w, median=m, p_gt3=q, paired_median_change=c, paired_median_change_lo=c - 0.3, paired_median_change_hi=c + 0.25, n_draws=300, run=run)
            for w, (m, q, c) in zip(arms, vals)
        ]
    ).to_csv(path / HI.SB_FILE, index=False)


def test_the_knock_outs_are_this_runs_only_from_the_file_naming_it(tmp_path):
    assert HI.sb_knockouts("p6-x", tmp_path) is None  # no file: no figure at all (SB.md's are never printed)
    txt = HI.mechanism_text("p6-x", tmp_path)
    assert "not computed for this run" in txt and "10.74" not in txt and "4.70" not in txt
    assert "not computed for this run" in HI.mechanism_limitation("p6-x", tmp_path)
    _sb(tmp_path, "p6-x")
    k = HI.sb_knockouts("p6-x", tmp_path)
    assert k["n"] == 300 and k["default"]["median"] == 10.6 and k["both"] == dict(median=4.8, p_gt3=0.67, change=-4.99, lo=-5.29, hi=-4.74)
    txt = HI.mechanism_text("p6-x", tmp_path)
    assert "on this run (`validation/results/sb_decomposition.csv`, the first 300 draws" in txt
    assert "-2.43 months [-2.73, -2.18] with the OEM service fade off" in txt and "-4.99 months [-5.29, -4.74] with both off" in txt
    assert f"about {DB.pct(4.99 / 10.6)} of the median runs" in txt and "P(> 3) 0.670 against 0.957" in txt
    assert f"About {DB.pct(4.99 / 10.6)} of the headline's median (this run" in HI.mechanism_limitation("p6-x", tmp_path)
    assert HI.sb_knockouts("p6-y", tmp_path) is None  # another run's file
    _sb(tmp_path, "p6-x", arms=("default", "x", "y", "z"))  # arms it does not know: not read
    assert HI.sb_knockouts("p6-x", tmp_path) is None


def test_the_committed_decomposition_is_read_for_its_run():
    f = ROOT / "validation" / "results" / HI.SB_FILE
    if not f.exists():
        pytest.skip("block SD's file is not here")
    d = pd.read_csv(f)
    for run in set(d.run.astype(str)):
        k = HI.sb_knockouts(run)
        x = d[(d.run.astype(str) == run) & (d.whatif == "no_hist_mech")].iloc[0]
        assert k is not None and k["both"]["change"] == float(x.paired_median_change)


def test_audit_text_reads_the_weighted_rate_and_the_worst_stratum():
    a = pd.read_csv(ROOT / "validation" / "audit" / "results.csv")
    t = DB.audit_text(a)
    x = a.set_index("stratum")
    w, u = x.loc["all (weighted by stratum size)"], x.loc["all (unweighted)"]
    assert f"errors in {DB.pct(w.error_rate)} of the evidence base" in t and f"{DB.pct(u.error_rate)} of the {int(u.verifiable)} rows" in t
    st = x[~x.index.str.startswith("all") & (x.verifiable > 0)]
    top = st.error_rate.idxmax()
    assert f"grade {top}: {int(st.loc[top, 'errors'])} of {int(st.loc[top, 'verifiable'])} verified" in t


def test_prior_predictive_counts_by_kind():
    pp = pd.DataFrame(
        dict(
            kind=["output", "output", "input", "input", "input"],
            model_quantity=["g", "s", "a", "b", "c"],
            verdict=["consistent", "inconsistent", "consistent", "consistent", "consistent"],
        )
    )
    t = DB.prior_predictive_text(pp)
    assert "1 of 2 model outputs consistent" in t and "(`g`, `s`)" in t and "3 of 3 input rows reproduce" in t


def test_rest_text_reads_the_rest_of_the_fleets_loss(tmp_path):
    rows = [
        dict(regime="hold", policy=p, part="total", q_since_cut=16, p50=v, usd_bn_yr_p50=66 * v, p="central", smic_op="defect")
        for p, v in (("none", 0.55), ("mix", 0.57), ("floor", 0.548), ("full", 0.60))
    ]
    rows += [dict(regime="fold", policy="none", part="total", q_since_cut=16, p50=0.1, usd_bn_yr_p50=6.6, p="central", smic_op="defect")]
    pd.DataFrame(rows).to_csv(tmp_path / "rest_cost6.csv", index=False)

    class S:
        run_dir = tmp_path

    t = DB.rest_text(S())
    assert "loses 55% to 60% of its output" in t and "$36bn to $40bn a year" in t
    S.run_dir = tmp_path / "none"
    assert DB.rest_text(S()) == ""


def test_not_for_sizes_names_the_live_binders():
    size = pd.DataFrame(dict(q=[16, 16], allied=["M", "M-full"], verdict=["fragile", "fragile"]))
    c = DB.claim_name(CFG, 1, 16, "M", "TC")
    sh = _shares(c, {"default": (0.98, 0.97), "a": (0.74, 0.80), "cert_none": (0.37, 0.4)})
    import model.verdicts as V

    orig = V.load_classes
    V.load_classes = lambda *a, **k: CLASSES
    try:
        t = MCARD.not_for_sizes(size, sh, CFG)
    finally:
        V.load_classes = orig
    assert "no size claim at 16 quarters is robust in the full set" in t and "`a` (0.74)" in t and "cert_none" not in t
    assert MCARD.not_for_sizes(size.assign(verdict=["robust", "fragile"]), sh, CFG) == ""


# ---- the canonical run: the opening's numbers against the brief's tables ---------------------------------------------------------


@pytest.fixture(scope="module")
def text():
    # the brief also reads the run's gitignored outputs (draws, robustness draws): skip where they are absent (a fresh worktree)
    if not (ROOT / "runs" / RUN / "ROBUSTNESS.csv").exists() or not (ROOT / "runs" / RUN / "outputs" / "robustness_draws.parquet").exists():
        pytest.skip("the canonical run's files are not here")
    return "\n".join(DB.build(DB.load(RUN)))


def _cell(text: str, start: str, i: int) -> str:
    row = next(ln for ln in text.splitlines() if ln.startswith(start))
    return row.split(" | ")[i]


def _first_number(s: str) -> str:
    return re.match(r"^\|?\s*(-?[\d.]+)", s.strip()).group(1)


def test_in_short_numbers_match_the_tables(text):
    short = text.split("**In short.**")[1].split("## 1.")[0]
    none = _first_number(_cell(text, "| No further reprioritisation after the cut", 1))
    mix = _first_number(_cell(text, "| AI fabs first within each fab", 1))
    full = _first_number(_cell(text, "| Full priority to the AI fabs across the fleet", 1))
    band = re.search(r"\(([-\d.]+) to ([-\d.]+)\)", _cell(text, "| No further reprioritisation after the cut", 1)).groups()
    assert f"about **{none} months** (5-95% of draws: {band[0]} to {band[1]};" in short  # AR8a H3: each row with its share over 1 month
    assert f"about **{mix} months**" in short and f"about **{full} months**" in short
    idle = sorted(float(_first_number(_cell(text, f"| {lbl}", 1))) for _, lbl in HI.IDLE_SPECS)
    assert f"about {idle[0]:.1f} to {idle[1]:.1f} months" in short
    cnone = _first_number(_cell(text, "| C-none |", 1))
    assert f"falls to about {cnone} months" in short
    used = {w: float(_first_number(_cell(text, f"| Compute in use, China's use share {w}", 1))) for w in ("rising", "flat")}
    assert (
        f"about {used['rising']:.1f} months if China's use share keeps rising and {used['flat']:.1f} if it stays flat" in short
    )  # AR10b rewrite 7: two cases, not a band
    # the lowest live share in the default scenario, as section 2's live table prints it
    # the live reading may be "in between" or "fragile" (the final run's is fragile); the lowest share and its spec are what is checked
    row = next(ln for ln in text.splitlines() if re.match(r"\| US holds, no reallocation \| 16 \| (in between|fragile) \(lowest", ln))
    lo = re.search(r"(?:in between|fragile) \(lowest ([\d.]+)\): (\S+) ", row.split(" | ")[2])
    assert f"among the variants still in use, as few as {DB.pct(float(lo.group(1)))}" in short  # AR8a M1, AR10b rewrite 6
    assert f"(`{lo.group(2)}`)" in short
    assert "No delay size at 16 quarters passes" in short and re.search(r"Of these (8|12) cells, 0 are robust", text)  # 12 with the mix rows (D257)


def test_the_floor_row_and_the_evpi_rule(text):
    assert _cell(text, "| Priority to the AI fabs down to a floor", 1).split(" [MC ")[0] != "n/a"
    assert "in the table below" not in text
    assert np.isfinite(float(_first_number(_cell(text, "| Priority to the AI fabs down to a floor", 1))))
    if (ROOT / "runs" / RUN / "outputs" / "draws.parquet").exists():  # the drawn s.e. needs the run's per-draw outputs
        # either form of a settled choice: EVPI under the delay's own Monte Carlo s.e., or several parameters each removing all of it
        # (or, since the lifted West negative tail, at or below its noise floor: settled outright)
        assert re.search(
            r"- US holds, no reallocation: EVPI [\d.]+ months(, under the expected delay's own Monte Carlo s.e. \(0\.\d\d\)| "
            r"\(noise floor [\d.]+\); \d+ parameters each remove all of it \(EVPPI = EVPI\)[^:]*): settled for practical purposes"
            r"|- US holds, no reallocation: EVPI [\d.]+ months, at or below its noise floor \([\d.]+\): the choice is settled",
            text,
        )
        # the EVPI is the current voi_decisions.csv's (the generator reads it, not the run's folder): read it as the generator does
        # rather than pin a run-produced number (was 0.874 before the re-derivation round's canonical run; TF2, 2026-10-27)
        V = pd.read_csv(ROOT / "validation" / "results" / "voi_decisions.csv")
        V = V[(V.kind == "learnable") & V.decision.str.startswith("enact")]
        evpi = {DB.pair_label(*re.search(r"\(([^)]*)\)$", d).group(1).split(", ")): float(g.evpi.iloc[0]) for d, g in V.groupby("decision")}[
            "US holds, full-priority reallocation"
        ]
        # the full-priority line carries a note on its choice: too close to call at current information, or (AR9a H1) resolved at
        # the defaults but reversed under the allied-spares rule before D251 or uniform draws
        line = next(ln for ln in text.splitlines() if ln.startswith("- US holds, full-priority reallocation"))
        # a note on its choice when the run leaves it too close to call or reversed under another rule (AR9a H1); none when the drawn
        # choice is resolved (run p6-2b1834d3061d: the lifted lower tail resolves it), so the note is not pinned
        assert line.startswith("- US holds, full-priority reallocation") and f"EVPI {evpi:.3g} months" in line
        if line.startswith("- US holds, full-priority reallocation (the choice"):
            assert "too close to call" in line or "reverses" in line
