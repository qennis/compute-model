"""D-HC-E1-04: the internal-use sources (evidence/tables/internal_sources.csv; today the 4 Dec 2026 expert interview, T-b6af7911ac)
never leave internal outputs: the Parquet exports of build_db drop their rows, a release path list drops their raw folders and
claims files, and the generated public-facing files do not name the expert."""

from pathlib import Path

import duckdb
import pytest
import pandas as pd

from pipeline.evidence.build_db import export_parquet
from pipeline.evidence.visibility import transcript_status, internal_content_ids, internal_ids, internal_sources, problems, public_rows, release_paths

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"
SRC = "T-b6af7911ac"


def _read(name):
    return pd.read_csv(TABLES / name, dtype=str, keep_default_na=False)


def test_the_register_covers_every_row_of_the_interview():
    reg = internal_sources()
    assert SRC in set(reg.source_id)
    E = _read("evidence.csv")
    src, ev = internal_ids(E)
    xlg = set(E.evidence_id[E.evidence_id.str.startswith("XLG-")])
    assert xlg and xlg <= ev  # every XLG row cites the interview
    assert ev - xlg == {"B3-L-005", "B3-L-005-c1"}  # D-RS-TX-01d: the interview under two more source ids, one row each
    for f in reg.claims_files.iloc[0].split(";"):
        assert (ROOT / f).exists(), f


def test_the_parquet_export_drops_internal_rows_and_keeps_the_rest(tmp_path):
    ok, why = transcript_status()
    if not ok:  # D-RS-TX-01g: the export fails closed without the transcript
        pytest.skip(f"D-RS-TX-01g fail-closed: {why}")
    E, S = _read("evidence.csv"), _read("sources.csv")
    A = pd.DataFrame(dict(source_id=[SRC, "S-other"], archive_path=[f"raw/sources/{SRC}/payload.txt", "raw/sources/S-other/payload.html"]))
    Q = pd.DataFrame(dict(evidence_id=["XLG-001-q1", "E1-BIS-001-t2"], status=["exact", "exact"]))
    tables = {"evidence": E, "sources": S, "archive": A, "quote_checks": Q}
    con = duckdb.connect()
    for name, df in tables.items():
        con.register("t", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM t")
        con.unregister("t")
    export_parquet(con, tables, tmp_path)
    e, s = pd.read_parquet(tmp_path / "evidence.parquet"), pd.read_parquet(tmp_path / "sources.parquet")
    n_int = int((E.source_id == SRC).sum())
    n_content = int((E.evidence_id.isin(internal_content_ids()) & (E.source_id != SRC)).sum())  # D-RS-TX-01b: rows listed for content
    assert n_int >= 21 and len(e) == len(E) - n_int - n_content and not e.evidence_id.str.startswith("XLG-").any()
    n_src = len(set(reg_ids := internal_sources().source_id) & set(S.source_id))  # D-RS-TX-01d: three ids for the interview
    assert SRC not in set(s.source_id) and n_src == 3 and len(s) == len(S) - n_src and not set(reg_ids) & set(s.source_id)
    assert pd.read_parquet(tmp_path / "archive.parquet").source_id.tolist() == ["S-other"]
    assert pd.read_parquet(tmp_path / "quote_checks.parquet").evidence_id.tolist() == ["E1-BIS-001-t2"]
    assert "E1-BIS-001-t2" in set(e.evidence_id)  # the grade-A rule rows that check the interview stay public
    assert problems(parquet=tmp_path) == []
    # and the check catches an export made without the filter
    E.to_parquet(tmp_path / "evidence.parquet")
    assert problems(parquet=tmp_path) and "evidence.parquet" in problems(parquet=tmp_path)[0]
    assert len(public_rows(E, {SRC}, set())) == len(E) - n_int


def test_a_release_list_drops_the_transcript_and_the_claims_files():
    paths = [
        "raw/sources/",
        f"raw/sources/{SRC}/",
        f"raw/sources/{SRC}/payload.txt",
        f"raw/sources/{SRC}/fetch.json",
        "raw/sources/S-4caa17c1c9/payload.html",
        "evidence/provenance/restructure/E1/claims_xlg_q1.csv",
        "evidence/provenance/restructure/E1/claims_bis.csv",
        "evidence/parquet/evidence.parquet",
    ]
    kept = release_paths(paths)
    assert kept == [
        "raw/sources/",
        "raw/sources/S-4caa17c1c9/payload.html",
        "evidence/provenance/restructure/E1/claims_bis.csv",
        "evidence/parquet/evidence.parquet",
    ]
    assert len(problems(paths)) == 4 and problems(kept) == []


def test_generated_public_files_do_not_name_the_expert():
    for p in [
        TABLES / "derivations.csv",
        TABLES / "open_questions.csv",
        *sorted((ROOT / "params").glob("*.csv")),
        ROOT / "docs" / "methods" / "PARAMS_APPENDIX.csv",
    ]:
        if p.exists():
            text = p.read_text(errors="replace").lower()
            assert "lithos graphein" not in text and "granola" not in text, p
