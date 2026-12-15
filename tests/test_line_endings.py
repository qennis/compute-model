"""The evidence tables are LF throughout, and the code that writes them writes LF (D-RS-HYG-01 item 1).

csv's writers default to CRLF; appending CRLF rows to an LF table leaves mixed line endings, which DuckDB's CSV reader rejects.
"""

from __future__ import annotations

import ast
import csv
import io
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"
# Every module with a csv writer whose target is under evidence/tables/ (validation/restructure/hygiene/CSV_WRITERS.csv),
# with the number of csv writers it holds.
WRITERS = {
    "pipeline/evidence/ingest.py": 2,
    "pipeline/runs/roles.py": 1,
    "pipeline/runs/register.py": 2,
    "pipeline/derivations/history.py": 1,
    "pipeline/evidence/research_lists.py": 2,
    "pipeline/evidence/verify.py": 1,
}  # D-RS-EOL-01b: append_results, the writer of verification_results.csv


@pytest.mark.parametrize("path", sorted(TABLES.glob("*.csv")), ids=lambda p: p.name)
def test_no_evidence_table_holds_a_carriage_return(path: Path) -> None:
    data = path.read_bytes()
    n = data.count(b"\r")
    assert n == 0, f"{path.name}: {n} CR byte(s); rewrite CRLF as LF (D-RS-HYG-01 item 1(e))"


def _csv_writer_calls(tree: ast.AST) -> list[ast.Call]:
    return [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in ("writer", "DictWriter")
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id in ("csv", "_csv")
    ]


@pytest.mark.parametrize("module", sorted(WRITERS))
def test_evidence_table_writers_write_lf(module: str) -> None:
    calls = _csv_writer_calls(ast.parse((ROOT / module).read_text()))
    assert len(calls) == WRITERS[module], f"{module}: expected {WRITERS[module]} csv writer(s), found {len(calls)}"
    for c in calls:
        term = {k.arg: k.value for k in c.keywords}.get("lineterminator")
        assert isinstance(term, ast.Constant) and term.value == "\n", f"{module}:{c.lineno}: csv writer without lineterminator='\\n'"


def test_ingest_row_writer_writes_lf() -> None:
    """ingest's two append writers, as called (keywords taken from the source), write LF rows."""
    tree = ast.parse((ROOT / "pipeline/evidence/ingest.py").read_text())
    for c in _csv_writer_calls(tree):
        kw = {k.arg: ast.literal_eval(k.value) for k in c.keywords if k.arg in ("lineterminator",)}
        buf = io.StringIO(newline="")
        w = csv.DictWriter(buf, fieldnames=["a", "b"], quoting=csv.QUOTE_NONNUMERIC, **kw)
        w.writerows([dict(a="x", b="y"), dict(a="z", b="w")])
        assert "\r" not in buf.getvalue() and buf.getvalue().count("\n") == 2


def test_verify_append_results_writes_lf(tmp_path: Path) -> None:
    """D-RS-EOL-01b (FB-EOL-01): appending through verify.append_results to an LF copy of verification_results.csv, and
    to a new file, leaves no CR byte."""
    from pipeline.evidence.verify import RESULT_COLUMNS, append_results

    src = (TABLES / "verification_results.csv").read_bytes().split(b"\n")
    lf = tmp_path / "verification_results.csv"
    lf.write_bytes(b"\n".join(src[:4]) + b"\n")
    assert b"\r" not in lf.read_bytes()
    n0 = len(list(csv.reader(io.StringIO(lf.read_text(), newline=""))))
    rows = [{k: f"{k}-x" for k in RESULT_COLUMNS}, {k: "two\nlines" if k == "reason" else "y" for k in RESULT_COLUMNS}]
    append_results(rows, lf)
    new = tmp_path / "new.csv"
    append_results(rows, new)
    for f in (lf, new):
        data = f.read_bytes()
        assert data.count(b"\r") == 0, f"{f.name}: CR written"
        assert len(list(csv.reader(io.StringIO(data.decode(), newline="")))) == (n0 + 2 if f is lf else 3)
