"""Hill-climb block RP4 (FIX-075): the opening's fade-and-parts share names its basis (the median of the per-draw differences on the
file's first n draws) and puts the knock-out's median beside that file's own default; the lever sentence says each ally's layer is
added to the US lever alone, that medians of per-draw differences do not add, gives the overlap as its own contrast and names both
draw sets; the opening's `cert_CA_mirror` clause carries the spec's class; the baseline date names docs/ODD.md."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from pipeline.reports import decision_brief as DB
from pipeline.reports import history_idle as HI

ROOT = Path(__file__).resolve().parents[1]
RUN = "p6-be5ef902dc85"
LEVERS = ROOT / "validation" / "results" / DB.LEVER_FILE
CLASSES = ROOT / "validation" / "robustness" / "spec_classes.csv"


def test_lever_sentence_does_not_invite_subtraction(tmp_path):
    t = pd.read_csv(LEVERS)
    run = str(t.run.iloc[0])
    c = t[t.kind == "contrast"].set_index("name")
    x, lo, hi = (float(c.loc["nl_x_jp_given_us", k]) for k in ("contrast_median", "contrast_median_lo", "contrast_median_hi"))
    txt = DB.lever_text(run, full=1000)
    assert "Added to the US lever alone" in txt and "such medians do not add" in txt
    assert f"is {x:+.1f} [{lo:+.1f}, {hi:+.1f}] months" in txt  # the interaction as its own measured contrast
    assert "first 300 lead-slice draws" in txt and "all 1,000 of the run's robustness draws" in txt
    assert "the opening's figures use" in txt and "robustness draws" not in DB.lever_text(run)
    assert "the figures before it use" in DB.lever_text(run, full=1000, where="the figures before it")
    assert ("overlap:" in txt) == (hi < 0)
    # the wording follows the interval's sign
    for (m, l_, h), word in (((2.0, 1.0, 3.0), "reinforce each other:"), ((0.1, -0.5, 0.6), "is not resolved:")):
        u = t.copy()
        i = (u.kind == "contrast") & (u.name == "nl_x_jp_given_us")
        u.loc[i, ["contrast_median", "contrast_median_lo", "contrast_median_hi"]] = [m, l_, h]
        u.to_csv(tmp_path / DB.LEVER_FILE, index=False)
        assert word in DB.lever_text(run, tmp_path)


def test_mirror_caveat_reads_the_class():
    c = pd.read_csv(CLASSES, dtype=str, keep_default_na=False)
    assert c.set_index("spec").loc["cert_CA_mirror", "class"] == "superseded on evidence"
    assert DB.mirror_caveat(c).startswith(", superseded on evidence as C-A's rule before D-HC-02")
    live = c.copy()
    live.loc[live.spec == "cert_CA_mirror", "class"] = "live"
    assert DB.mirror_caveat(live) == "" and DB.mirror_caveat(None) == ""


def test_baseline_date_names_its_source():
    pu = pd.DataFrame(dict(param=["scenario.cut_start_q"], value_low=["-0.49"], value_central=["2"], value_high=["5.49"]))
    t = DB.modelled_text({"model": {"bill_text": "S4281"}, "horizon": {"start": "2027Q1"}}, pu)
    assert "in force on 12 October 2026 (the date `docs/ODD.md` section 3 gives), held fixed" in t


def test_fade_share_names_its_basis():
    k = HI.sb_knockouts(RUN)
    if k is None:
        pytest.skip("validation/results/sb_decomposition.csv does not name the run")
    lim = HI.mechanism_limitation(RUN)
    assert f"this run's first {k['n']:,} draws" in lim and "the median of the per-draw differences" in lim
    draws = ROOT / "runs" / RUN / "outputs" / "robustness_draws.parquet"
    if not draws.exists():
        pytest.skip("the canonical run's robustness draws are not here")
    s = DB.load(RUN)
    text = "\n".join(DB.in_short(s))
    d, b = k["default"], k["both"]
    assert (
        f"About {DB.pct(-b['change'] / d['median'])} of the first figure ({DB.f1(-b['change'])} of {DB.f1(d['median'])} months "
        f"on this run's first {k['n']:,} draws, `validation/results/sb_decomposition.csv`"
    ) in text  # AR10b rewrite 5
    assert f"with both off about {DB.f1(b['median'])} months remain" in text and "cannot separate pace from damage" in text
    assert "allies that deny the items under their own rules (limb (A) read narrowly)" in text  # AR10b rewrite 4
    lv = "\n".join(DB.section2(s))
    assert "all 1,000 of the run's robustness draws" in lv
