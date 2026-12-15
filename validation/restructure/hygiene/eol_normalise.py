"""D-RS-HYG-01 item 1(c): rewrite the evidence tables' CRLF line ends as LF, and prove the rewrite is a pure line-ending change.

For each table: every b"\r" must be followed by b"\n" (no CR anywhere else); the new bytes are the old with each b"\r\n" -> b"\n";
the byte difference must equal the number of CRs removed; pandas frames (dtype=str/keep_default_na=False, and pandas' default
read) must be identical before and after; DuckDB's read_csv_auto is tried before and after. Writes EOL_PROOF.csv beside this file.
Re-runnable after a merge (a table already LF is reported unchanged).

D-RS-HYG-03 (c): every evidence/tables/*.csv is covered (tests/test_line_endings.py's set), and --dry-run writes the same proof
without rewriting any table: the rewritten bytes go to a scratch copy, which DuckDB reads for duckdb_after. The proof's mode column
says which. --check prints only.

D-RS-EOL-01: the rewrite is quote-aware (pipeline.evidence.eol.record_ends_to_lf): only a CRLF outside every quoted field (a record
end) becomes LF; a CR inside a quoted field is content and is kept. The proof adds the CR counts per class and a csv-module
record-list identity (exact field strings, embedded newlines included) beside the pandas frame identity.

Usage (from the worktree root): python validation/restructure/hygiene/eol_normalise.py [--dry-run | --check]
"""

from __future__ import annotations

import csv
import hashlib
import io
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from pipeline.evidence.eol import classify, record_ends_to_lf  # noqa: E402
from pipeline.paths import data_dir  # noqa: E402

TABLES = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "evidence" / "tables").glob("*.csv"))
OUT = Path(__file__).with_name("EOL_PROOF.csv")


def frames(data: bytes) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The CSV read two ways: as text (dtype=str) and with pandas' defaults."""
    return (pd.read_csv(io.BytesIO(data), dtype=str, keep_default_na=False), pd.read_csv(io.BytesIO(data)))


def records(data: bytes) -> list[list[str]]:
    """The CSV's records as the csv module reads them (exact field strings)."""
    csv.field_size_limit(sys.maxsize)
    return list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))


def duck(path: str) -> str:
    """Whether DuckDB's read_csv_auto reads the file, with its row count."""
    import duckdb

    try:
        n = duckdb.connect().sql(f"select count(*) from read_csv_auto('{path}')").fetchone()[0]  # a fresh connection each time
        return f"ok ({n} rows)"
    except Exception as e:  # noqa: BLE001
        return "error: " + str(e).splitlines()[0][:120]


def main() -> None:
    """Rewrite (or check) the evidence tables' line ends and write EOL_PROOF.csv."""
    check_only = "--check" in sys.argv
    dry = "--dry-run" in sys.argv
    mode = "check" if check_only else "dry-run" if dry else "applied"
    sdir = Path(os.environ.get("MATCH_SCRATCH", data_dir() / "scratch_hygiene"))
    sdir.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="eol_", dir=sdir))
    rows = []
    for rel in TABLES:
        p = ROOT / rel
        old = p.read_bytes()
        n_cr, n_crlf = old.count(b"\r"), old.count(b"\r\n")
        cls = classify(old)
        new = record_ends_to_lf(old)
        rec_same = records(old) == records(new)
        a_str, a_def = frames(old)
        b_str, b_def = frames(new)
        duck_before = duck(rel)
        if not check_only and new != old:
            assert cls["record_lone_cr"] == 0, f"{rel}: a lone CR outside a field"
            assert len(old) - len(new) == cls["record_crlf"]
            assert rec_same, f"{rel}: csv records differ"
            assert a_str.equals(b_str) and a_def.equals(b_def), f"{rel}: frames differ"
            if not dry:
                p.write_bytes(new)
        after = rel
        if dry:
            after = str(scratch / Path(rel).name)
            Path(after).write_bytes(new)
        rows.append(
            dict(
                mode=mode,
                would_change=new != old,
                table=rel,
                bytes_before=len(old),
                bytes_after=len(new),
                cr_removed=len(old) - len(new),
                crlf_line_ends=n_crlf,
                cr_not_at_line_end=n_cr - n_crlf,
                record_crlf=cls["record_crlf"],
                record_lone_cr=cls["record_lone_cr"],
                field_crlf_kept=cls["field_crlf"],
                field_lone_cr_kept=cls["field_lone_cr"],
                byte_diff_equals_record_crlf=len(old) - len(new) == cls["record_crlf"],
                csv_records_identical=rec_same,
                rows=len(a_str),
                frames_identical_str=a_str.equals(b_str),
                frames_identical_default=a_def.equals(b_def),
                sha256_before=hashlib.sha256(old).hexdigest(),
                sha256_after=hashlib.sha256(new).hexdigest(),
                duckdb_before=duck_before,
                duckdb_after=duck(after) if not check_only else "",
            )
        )
    shutil.rmtree(scratch)
    if not check_only:
        with open(OUT, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    for r in rows:
        print(
            r["mode"],
            r["would_change"],
            r["table"],
            r["cr_removed"],
            r["frames_identical_str"],
            r["frames_identical_default"],
            r["duckdb_before"],
            "->",
            r["duckdb_after"],
        )


if __name__ == "__main__":
    main()
