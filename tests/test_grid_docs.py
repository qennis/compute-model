"""D-RS-DOCS-01: the model card, decision brief and gap list written from a grid run (pipeline.reports.grid_docs). The numbers they print
are checked here against their source files, read independently of the generator. Skipped where the grid's files are absent."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

from pipeline.reports import grid_docs as G

ROOT = Path(__file__).resolve().parents[1]
HAVE = (ROOT / "grid" / "GRID.csv").exists() and G.MANIFEST.exists()
pytestmark = pytest.mark.skipif(not HAVE, reason="grid/GRID.csv or GRID_MANIFEST.json is not here")


def _status_rows():
    """The px lanes' CTS-independence rows with a later lane file's status winning (validation/restructure/CTS_INDEPENDENCE*.csv,
    e.g. the E undo's; D-RS-EUNDO-01c), built from the files here, apart from pipeline.reports.grid_docs.effective_px."""
    allp = pd.concat([pd.read_csv(p) for p in sorted((ROOT / "validation" / "restructure" / "px").glob("CTS_INDEPENDENCE_px*.csv"))], ignore_index=True)
    for f in sorted((ROOT / "validation" / "restructure").glob("CTS_INDEPENDENCE*.csv")):
        o = pd.read_csv(f)
        o = o.set_index("param_id")["status"]
        m = allp.param_id.isin(o.index)
        allp.loc[m, "status"] = allp.param_id[m].map(o)
    return allp


@pytest.fixture(scope="module")
def run_id() -> str:
    return json.loads(G.MANIFEST.read_text())["run_id"]


@pytest.fixture(scope="module")
def g(run_id):
    return G.load(run_id, pending=True)


@pytest.fixture(scope="module")
def texts(g):
    return {"card": "\n".join(G.model_card(g)), "brief": "\n".join(G.decision_brief(g))}


def _grid_cell(combo: str, side: str, horizon: str) -> dict:
    """The cell straight from GRID.csv (months delay_installed diff), without the generator."""
    want = f",{combo},{side},months,diff,delay_installed,"
    cols = None
    with open(ROOT / "grid" / "GRID.csv") as fh:
        for i, line in enumerate(fh):
            if i == 0:
                cols = line.rstrip("\n").split(",")
                continue
            if want in line:
                row = dict(zip(cols, line.rstrip("\n").split(",")))
                if row["combo"] == combo and row["horizon"] == horizon:
                    return row
    raise AssertionError((combo, side, horizon))


def test_headline_and_band_match_grid_csv(g, texts):
    combo = json.loads(G.MANIFEST.read_text())["headline"]["combo"]
    for side, name in (("relative", "Relative (China's delay less the West's)"), ("china", "China's own delay")):
        r16, r28 = _grid_cell(combo, side, "q16"), _grid_cell(combo, side, "q28")
        row = (
            f"| {name} | {float(r16['p50']):.2f} (5-95%: {float(r16['p05']):.2f} to {float(r16['p95']):.2f}) | "
            f"{float(r28['p50']):.2f} (5-95%: {float(r28['p05']):.2f} to {float(r28['p95']):.2f}) |"
        )
        for t in texts.values():
            assert row in t, row


def test_the_stamp_names_the_grid_run_and_says_pending(run_id, texts):
    for t in texts.values():
        label = G.resolve(run_id, True)[1].split(":")[0]  # "pending canonical" until registered, then "canonical (... seq N)" (D-RS-CAND-05b)
        assert f"(run {run_id} · " in t and label in t
        assert "(run p6-" not in t
    assert "ChinaTalk compute model" in texts["card"].splitlines()[0]


def test_cts_independence_counts_are_the_files(texts):
    allp = _status_rows()  # D-RS-EUNDO-01c: a later lane file's status wins, as in grid/cts_dep
    n = allp.status.value_counts()
    s = (
        f"independent {n.get('independent', 0)}, CTS as one of several {n.get('cts_as_one_of_several', 0)}, "
        f"CTS only (no primary found) {n.get('cts_only_no_primary_found', 0)}"
    )
    assert s in texts["card"] and s in texts["brief"]


def test_waterfall_like_for_like_and_steps_are_the_file(texts):
    w = pd.read_csv(G.WATERFALL, dtype={"step": str})
    w = w[(w.side == "relative") & (w.q == "q16")].set_index("step")
    assert f"gives {w.loc['0d', 'p50_after']:.2f}" in texts["card"]
    assert f"to {w.loc['E', 'p50_after']:.2f} ({w.loc['T', 'delta_p50']:+.2f})" in texts["card"]


def test_probe_largest_range_swing_is_the_file(g, texts):
    p = G.probe_rows(g)
    p = p[p.pin_kind.isin(G.RANGE_PINS) & (p.horizon == "q16")]
    top = p.loc[p.swing.abs().idxmax()]
    assert re.search(rf"`{re.escape(top.param)}` \([^)]*\) {re.escape(f'{top.swing:+.2f}')} /", texts["card"])  # escaped: a positive swing's "+" is not a quantifier


def test_every_open_item_is_listed(g, texts):
    items = pd.read_csv(G.OPEN_ITEMS).item
    for t in texts.values():
        assert all(f"**{i}**" in t for i in items)
    assert len(G.gap_list_rows(g)) == len(items)


def test_refuses_a_run_that_is_not_canonical_without_pending(run_id):
    if G.canonical()[0] == run_id:
        pytest.skip("this grid run is already canonical")
    with pytest.raises(SystemExit, match="--pending"):
        G.load(run_id, pending=False)


def test_refuses_a_manifest_of_another_run(run_id, tmp_path, monkeypatch):
    m = json.loads(G.MANIFEST.read_text())
    m["run_id"] = "grid-20000101-00000000"
    f = tmp_path / "GRID_MANIFEST.json"
    f.write_text(json.dumps(m))
    monkeypatch.setattr(G, "MANIFEST", f)
    with pytest.raises(SystemExit, match="describe another run"):
        G.load(run_id, pending=True)


def test_once_registered_it_is_labelled_canonical(run_id, tmp_path, monkeypatch):
    rr = tmp_path / "run_roles.csv"
    shutil.copy(G.ROLES, rr)
    t = pd.read_csv(rr, dtype=str, keep_default_na=False)
    seq = str(int(t.seq.astype(int).max()) + 1)
    t.loc[len(t)] = {c: "" for c in t.columns} | {"seq": seq, "run_id": run_id, "role": "canonical"}
    t.to_csv(rr, index=False)
    monkeypatch.setattr(G, "ROLES", rr)
    g2 = G.load(None, pending=False)
    brief = "\n".join(G.decision_brief(g2))
    assert f"canonical (evidence/tables/run_roles.csv seq {seq})" in brief and "pending canonical" not in brief.split("## 3.")[0]
    assert "pending canonical" not in "\n".join(G.model_card(g2)).split("## Known limitations")[0]
    assert f"resolved, {run_id} is canonical" in brief  # the open item on the registration is closed
    # tests/test_canonical_verdicts.py's pattern finds the grid run in the stamp
    named = re.search(r"\(run (p6-[0-9a-f]{12}|grid-\d{8}-[0-9a-f]{8})", brief)
    assert named and named.group(1) == run_id


def test_01a_card_declares_what_a_grid_run_does_not_compute(texts):
    for t in texts.values():
        assert G.NOT_COMPUTED in t
    for w in ("Robustness verdicts", "SMIC backtest", "value-of-information ranking", "Sobol"):
        assert w in G.NOT_COMPUTED


def test_01a_fleet_wear_ruling_and_power_binds_from_the_start(g, texts):
    assert "ruled the default by main, D-RS-B4A-05a" in texts["card"]  # D-RS-DOCS-03 item 1
    assert "main has not ruled" not in texts["card"]
    bs = G.binding_share(g, G.headline_combo(g))
    assert "2027Q1" in bs
    assert f"2027Q1 {100 * bs['2027Q1']:.0f}% (supply binds in {100 * (1 - bs['2027Q1']):.0f}%)" in texts["card"]


def test_01a_refuses_a_probe_of_another_build(run_id, tmp_path, monkeypatch):
    g = G.load(run_id, pending=True)
    c = g.cells[g.cells.cts_swing_param.fillna("").ne("")].iloc[0]
    p = g.probe.copy()
    m = (p.combo == c.combo) & (p.side == c.side) & (p.horizon == c.horizon) & (p.param == c.cts_swing_param)
    p.loc[m, "swing"] = p.loc[m, "swing"] + 0.5
    with pytest.raises(SystemExit, match="not the probe"):
        G.check_probe(p, g.manifest, run_id, g.cells)


@pytest.mark.skipif(not (ROOT / "evidence" / "match.duckdb").exists(), reason="evidence/match.duckdb is not here")
def test_01a_gap_list_names_the_p6_run_and_bans_sections_1_to_4(run_id, tmp_path):
    from pipeline.reports import gap_list

    out = tmp_path / "GAP_LIST.txt"
    gap_list.main(["--grid-run", run_id, "--pending", "--out", str(out)])
    t = out.read_text()
    v = G.voi_run()
    assert v.startswith("p6-") and f"computed on the p6 run {v}" in t
    banner = f"*Pre-restructure: computed on the p6 run {v}, not recomputed for the grid run {run_id}.*"
    for h in ("## 1.", "## 2.", "## 3.", "## 4."):
        sec = t.split(h, 1)[1].split("\n## ", 1)[0]
        assert banner in sec.splitlines()[:3], h
    assert banner not in t.split("## 5.", 1)[1]


def test_docs03_default_against_anchored_v1_is_the_b4a_file(texts):
    m = pd.read_csv(G.MEASURE)
    x = m[m.combo == G.combo_of(G.PAIRS[0][0], "realloc_none")].set_index("setting")
    c, a = x.loc["consistent"], x.loc["anchored"]
    s = (
        f"paired median of {c.relative_q16_minus_v1_p50:+.2f} months at q16 and {c.relative_q28_minus_v1_p50:+.2f} at q28; the level "
        f"medians move more, relative q16 {a.relative_q16_p50:.2f} -> {c.relative_q16_p50:.2f}"
    )
    assert s in texts["card"]


def test_docs03_bu_limitation_and_sales_ratified(texts):
    t = texts["card"]
    # D-RS-BU-01d (ruling (c)): closed as resolved; the old wording ("on the rest's binding group", "not measured directly",
    # the slices' sentence) was ruled wrong (D-RS-BU-01c BU-F02, D-RS-BU-01d), so the card now states the reason and the measured effect
    assert "Resolved (main, D-RS-BU-01d): the bu calibration gap" in t and "bracket" not in t and "not measured directly" not in t
    assert "total wafers out divided by estimated total quarterly capacity" in t and "litho's utilisation" in t
    assert "on the rest's binding group" not in t and "Known limitation (main's ruling, D-RS-DOCS-03): the bu" not in t
    # D-RS-BU-01e (BU-R01): capacity = the binding step's is flagged as our reading, with 01d's qualifications in brief
    assert "read here as the binding step's (our reading; the release does not define capacity)" in t
    assert "in the median draw" in t and "79% / 71.5% of draws" in t and "p05 0.78 / 0.69" in t
    e = pd.read_csv(G.BU_EFFECT)
    e = e[(e.comparison == "gap") & (e.old == "default") & (e.new == "cal") & (e.side == "relative")].set_index("q")
    assert (f"paired median of {e.loc[16, 'paired_diff_p50']:+.2f} / {e.loc[28, 'paired_diff_p50']:+.2f} months at q16 / q28") in t
    assert "ratified by main for the freeze; Quinn to confirm or overrule" in t and "open for Quinn" not in t


def test_docs03_open_items_status_is_printed():
    o = pd.read_csv(G.OPEN_ITEMS)
    assert "status" in o.columns and o.status.notna().all()
    g = G.load(json.loads(G.MANIFEST.read_text())["run_id"], pending=True)
    lines = G.open_item_lines(g)
    assert len(lines) == len(o)
    for r in o.itertuples():  # each item looked up by name: a missing line fails
        mine = [ln for ln in lines if ln.startswith(f"- **{r.item}** (")]
        assert len(mine) == 1, r.item
        assert f"status: {r.status};" in mine[0] or "resolved," in mine[0], r.item


CAND_WF = G.ROOT / "validation" / "restructure" / "cand1207" / "WATERFALL_CAND1207.csv"


@pytest.mark.skipif(not CAND_WF.exists(), reason="no candidate waterfall in this tree")
def test_a_candidate_waterfall_is_rendered_from_its_own_file(run_id):
    """D-RS-CAND-01: --waterfall makes the docs explain the run with the given waterfall; its steps and file are the ones named."""
    w = pd.read_csv(CAND_WF, dtype={"step": str})
    if not (w.label.str.contains(run_id, regex=False)).any():
        pytest.skip("the candidate waterfall ends on another run")
    g = G.load(run_id, pending=True, waterfall=str(CAND_WF))
    text = "\n".join(G.waterfall_paragraph(g))
    assert "WATERFALL_CAND1207.csv" in text and "waterfall/WATERFALL.csv" not in text
    r = w[(w.side == "relative") & (w.q == "q16")].set_index("step")
    assert f"to {r.loc['E', 'p50_after']:.2f}" in text
    for s in r.index[(r.kind == "step") & (r.delta_p50.abs() >= 0.005)]:
        assert G.re.split(r" \(", r.loc[s, "label"], maxsplit=1)[0] in text


def test_eundo_sales_rows_are_cts_dependent_in_the_docs(g, texts):
    """D-RS-EUNDO-01c: after the E undo the docs' status rows show west_core.sales.2022-2026 as CTS only and 2027 as CTS one of
    several (validation/restructure/CTS_INDEPENDENCE_eundo.csv winning over px1's "independent")."""
    allp = pd.concat(g.px.values(), ignore_index=True)
    st = dict(zip(allp.param_id, allp.status))
    for y in range(2022, 2027):
        assert st[f"west_core.sales.{y}"] == "cts_only_no_primary_found", y
    assert st["west_core.sales.2027"] == "cts_as_one_of_several"
