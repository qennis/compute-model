"""Tests of the evidence database (reorganisation, step 3): it builds, its keys hold, and its summary views equal the model's own tables."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "runs" / "20261015-162419"

# Builds files in build/ and evidence/ (generate, the database): one xdist worker runs the whole module (pipeline.checks).
pytestmark = pytest.mark.xdist_group("build")


@pytest.fixture(scope="module")
def db():
    for step in (["pipeline.derivations.generate", "--check"], ["pipeline.evidence.parameters_table"], ["pipeline.evidence.build_db"]):
        r = subprocess.run([sys.executable, "-m", *step], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, f"{step}: {r.stdout[-2000:]} {r.stderr[-2000:]}"
    import duckdb

    con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
    yield con
    con.close()


def test_every_parameter_has_exactly_one_derivation_that_reproduces_it(db):
    n_par = db.execute("SELECT count(*) FROM parameters").fetchone()[0]
    n_der = db.execute("SELECT count(DISTINCT param_id) FROM derivations").fetchone()[0]
    assert n_par == n_der == db.execute("SELECT count(*) FROM derivations").fetchone()[0]
    assert db.execute("SELECT count(*) FROM derivations WHERE NOT reproduces_legacy").fetchone()[0] == 0


@pytest.mark.skipif(
    not (CANONICAL / "outputs" / "draws.parquet").exists(), reason="per-draw Parquet not built (python -m pipeline.runs.outputs runs/20261015-162419)"
)
def test_headline_view_from_draws_equals_the_models_headline_grid(db):
    v = db.execute("""SELECT allied, retaliation, series, q_since_cut, p05, p25, p50, p75, p95, share_over_1, share_over_3, share_over_6, share_over_12
                      FROM headline_summary WHERE run_id = '20261015-162419' AND slice = 'p-central_op-defect'""").df()
    g = pd.read_csv(CANONICAL / "headline_grid6.csv")
    g = g[(g.p == "central") & (g.smic_op == "defect")]
    m = g.merge(v, on=["allied", "retaliation", "series", "q_since_cut"], suffixes=("_model", "_view"))
    assert len(m) == len(g) > 0
    for c in ("p05", "p25", "p50", "p75", "p95"):
        assert (m[c + "_model"] - m[c + "_view"]).abs().max() < 1e-9, c
    for c in ("share_over_1", "share_over_3", "share_over_6", "share_over_12"):
        assert (m[c + "_model"] == m[c + "_view"]).all(), c


def test_the_data_dictionary_describes_every_table(db):
    import yaml

    r = subprocess.run([sys.executable, "-m", "pipeline.evidence.dictionary"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0
    described = set(yaml.safe_load((ROOT / "evidence" / "dictionary.yaml").read_text())["tables"])
    tables = {t for (t,) in db.execute("SELECT table_name FROM information_schema.tables WHERE table_type = 'BASE TABLE'").fetchall()}
    assert tables <= described, tables - described


def test_every_table_and_view_in_the_database_is_in_the_data_dictionary():
    import duckdb
    import yaml

    db = ROOT / "evidence" / "match.duckdb"
    if not db.exists():
        pytest.skip("database not built (python -m pipeline.evidence.build_db)")
    con = duckdb.connect(str(db), read_only=True)
    names = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    con.close()
    d = yaml.safe_load((ROOT / "evidence" / "dictionary.yaml").read_text())
    assert names <= set(d["tables"]) | set(d["views"]), sorted(names - set(d["tables"]) - set(d["views"]))


def test_committed_dictionary_is_what_the_generator_writes():
    """D-RS-VER-04 6 (FB-VER2-07): evidence/dictionary.yaml and docs/DATA_DICTIONARY.md as committed equal the generator's output
    (pipeline.evidence.dictionary.render), so a schema change without a regenerated dictionary fails. Needs the built database,
    whose tables the generator describes."""
    import duckdb  # noqa: F401

    if not (ROOT / "evidence" / "match.duckdb").exists():
        pytest.skip("database not built (python -m pipeline.evidence.build_db)")
    from pipeline.evidence.dictionary import render

    y, md = render()
    assert (ROOT / "evidence" / "dictionary.yaml").read_text() == y, "evidence/dictionary.yaml is stale: run pipeline.evidence.dictionary"
    assert (ROOT / "docs" / "DATA_DICTIONARY.md").read_text() == md, "docs/DATA_DICTIONARY.md is stale: run pipeline.evidence.dictionary"
