"""D-RS-FIG-01: the grid run's figures (pipeline.reports.grid_figures). They render on the candidate run, every file and caption row
exists, the numbers in the captions are the source files' (read here without the generator), the code name stays out of titles and
captions, and a manifest of another run is refused. Skipped where the grid's files are absent."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline.reports import grid_docs as G
from pipeline.reports import grid_figures as F

ROOT = Path(__file__).resolve().parents[1]
HAVE = (ROOT / "grid" / "GRID.csv").exists() and G.MANIFEST.exists()
pytestmark = pytest.mark.skipif(not HAVE, reason="grid/GRID.csv or GRID_MANIFEST.json is not here")
NAMES = (
    "fig1_headline",
    "fig2_waterfall",
    "fig3_cts_probe_tornado",
    "fig4_fleet_wear_slices",
    "fig5_service_fade",
    "fig6_installed_levels",
    "fig7_cts_independence",
    "fig8_responses",
)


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
def rendered(run_id, tmp_path_factory):
    out = tmp_path_factory.mktemp("figs")
    F.main(["--grid-run", run_id, "--pending", "--out-dir", str(out)])
    with open(out / F.CAPTIONS) as fh:
        caps = {r["figure_file"]: r for r in csv.DictReader(fh)}
    return out, caps


def test_every_figure_and_caption_row_is_written(rendered, run_id):
    out, caps = rendered
    for n in NAMES:
        png, svg = out / f"{n}.png", out / f"{n}.svg"
        assert png.stat().st_size > 10_000 and png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        assert svg.stat().st_size > 10_000 and b"<svg" in svg.read_bytes()[:2000]
        r = caps[f"{n}.png"]
        assert r["title"] and r["caption"] and r["source_files"] and r["run_id"] == run_id


def test_footer_names_the_run_and_pending(rendered, run_id):
    out, _ = rendered
    for n in NAMES:
        t = (out / f"{n}.svg").read_text()  # svg.fonttype none: the text is text
        label = G.resolve(run_id, True)[1].split(":")[0]  # "pending canonical" until registered, then "canonical (... seq N)" (D-RS-CAND-05b)
        assert f"Run {run_id}" in t and label in t and "ChinaTalk compute model" in t
        assert "MATCH" not in t


def test_no_code_name_in_titles_or_captions(rendered):
    _, caps = rendered
    for r in caps.values():
        assert "MATCH" not in r["title"] and "MATCH" not in r["caption"]


def test_headline_caption_is_grid_csv(rendered):
    _, caps = rendered
    combo = json.loads(G.MANIFEST.read_text())["headline"]["combo"]
    d = pd.read_csv(
        ROOT / "grid" / "GRID.csv", usecols=["combo", "side", "axis", "level", "line", "horizon", "p05", "p50", "p95"], dtype={"combo": str, "horizon": str}
    )
    d = d[(d.combo == combo) & (d.axis == "months") & (d.level == "diff") & (d.line == "delay_installed")]
    r = d[(d.side == "relative") & (d.horizon == "q16")].iloc[0]
    c = caps["fig1_headline.png"]["caption"]
    assert f"median {r.p50:.2f} months at q16 (5-95%: {r.p05:.2f} to {r.p95:.2f})" in c
    assert f"{d[(d.side == 'relative') & (d.horizon == 'q28')].p50.iloc[0]:.2f} at q28" in c


def test_waterfall_caption_is_the_file(rendered):
    _, caps = rendered
    w = pd.read_csv(G.WATERFALL, dtype={"step": str})
    w = w[(w.side == "relative") & (w.q == "q16")].set_index("step")
    c = caps["fig2_waterfall.png"]["caption"]
    assert f"{w.loc['0', 'p50_after']:.2f} -> like for like {w.loc['0d', 'p50_after']:.2f}" in c
    assert f"-> {w.loc['E', 'p50_after']:.2f}" in c


def test_cts_counts_caption_is_the_files(rendered):
    _, caps = rendered
    allp = _status_rows()  # D-RS-EUNDO-01c: a later lane file's status wins, as in grid/cts_dep
    n = allp.status.value_counts()
    c = caps["fig7_cts_independence.png"]["caption"]
    assert (
        f"Of {len(allp)} rows examined: independent {n.get('independent', 0)}, CTS as one of several "
        f"{n.get('cts_as_one_of_several', 0)}, CTS only (no primary found) {n.get('cts_only_no_primary_found', 0)}"
    ) in c


def test_wear_caption_marks_shared_and_reads_the_slice_file(rendered):
    _, caps = rendered
    s = pd.read_csv(G.SLICES)
    base = G.combo_of(G.PAIRS[0][0], "realloc_none")
    v = float(s[(s.combo == base) & (s.slice == "fleet_wear_shared")].relative_q16_p50.iloc[0])
    c = caps["fig4_fleet_wear_slices.png"]["caption"]
    assert f"shared (known wrong in mechanism) {v:+.2f}" in c


def test_fade_caption_names_both_measures(rendered):
    c = rendered[1]["fig5_service_fade.png"]["caption"]
    assert "difference of medians" in c and "paired median" in c


def test_levels_caption_carries_the_timing_rule(rendered):
    c = rendered[1]["fig6_installed_levels.png"]["caption"]
    assert "AN-01" in c and "end of quarter cut + k" in c


def test_refuses_a_manifest_of_another_run(run_id, tmp_path, monkeypatch):
    m = json.loads(G.MANIFEST.read_text())
    m["run_id"] = "grid-20000101-00000000"
    f = tmp_path / "GRID_MANIFEST.json"
    f.write_text(json.dumps(m))
    monkeypatch.setattr(G, "MANIFEST", f)
    with pytest.raises(SystemExit, match="describe another run"):
        F.main(["--grid-run", run_id, "--pending", "--out-dir", str(tmp_path / "out")])
    assert not (tmp_path / "out").exists()


def test_refuses_a_run_that_is_not_canonical_without_pending(run_id, tmp_path):
    if G.canonical()[0] == run_id:
        pytest.skip("this grid run is already canonical")
    with pytest.raises(SystemExit, match="--pending"):
        F.main(["--grid-run", run_id, "--out-dir", str(tmp_path)])


def test_docs_hook_writes_and_links_the_figures(run_id, tmp_path):
    G.main(["--grid-run", run_id, "--pending", "--out-dir", str(tmp_path), "--figures"])
    for n in NAMES:
        assert (tmp_path / "figures" / f"{n}.png").exists()
    for doc in ("MODEL_CARD.txt", "DECISION_BRIEF.txt"):
        t = (tmp_path / doc).read_text()
        assert "## Figures" in t and "(figures/fig1_headline.png)" in t


def test_01a_cts_independence_wording_and_basis_split_are_the_files(rendered):
    r = rendered[1]["fig7_cts_independence.png"]
    allp = _status_rows()  # D-RS-EUNDO-01c: a later lane file's status wins, as in grid/cts_dep
    assert r["title"] == f"Status of the {len(allp)} CTS / IFP-dependent parameter rows after the re-derivation lanes"
    assert f"Of {len(allp)} rows examined" in r["caption"] and "our own judgement" in r["caption"]
    b = allp[allp.status == "independent"].basis.value_counts()
    assert f"own judgement {b.get('own_judgement', 0)}" in r["caption"] and f"primary-derived {b.get('primary_derived', 0)}" in r["caption"]


def test_01a_provisional_marks(rendered):
    caps = rendered[1]
    assert "provisional slices, never the headline" in caps["fig4_fleet_wear_slices.png"]["title"]
    assert "provisional cells, drawn hatched" in caps["fig5_service_fade.png"]["caption"]
    assert "paired median (seed 1 x 300, AN-08)" in (rendered[0] / "fig5_service_fade.svg").read_text()
    assert "fade twins" in caps["fig8_responses.png"]["title"]


def test_01a_tornado_names_the_cts_only_rows(rendered):
    p = pd.read_csv(ROOT / "grid" / "GRID_CTS_PROBE.csv")
    c = rendered[1]["fig3_cts_probe_tornado.png"]["caption"]
    full = F.tornado_table(G.load(json.loads(G.MANIFEST.read_text())["run_id"], pending=True), top=10_000)
    assert f"the other {int((~full.cts_set).sum())} are CTS-only" in c
    assert set(full[~full.cts_set].param) <= set(p[p.dep_kind == "cts_only"].param)
