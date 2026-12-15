"""Compare every output of a new run folder with a reference run, file by file and column by column, by value.

A speed-up is kept only if this passes in full.

Usage: python -m pipeline.perf.compare_runs NEW_RUN --reference REF_RUN [--out validation/perf/NAME] [--jobs 4] [--threads 2]
                                            [--big-threads N]

What is compared
- Every file of the reference run (recursively, outputs/ included) must exist in the new run. A reference `X.csv` may be `X.parquet`
  in the new run: the two are compared as tables. Files only in the new run are listed, not failed.
- Tables (CSV, Parquet): the same columns in the same order and the same rows in the same order, then every cell of every column the
  two share, by the rules below. CSV files are read by value, not by text: both sides are parsed by the same reader (pyarrow's CSV
  reader) with the same column types, those it infers from the reference (an integer column as int64, a number as float64, True/False
  as bool, anything else as text). A column whose new values do not parse as the reference's type is read as text on both sides and
  compared cell by cell: where both cells are numbers, as numbers; where one is a number and the other text, the cell differs (a
  column numeric on one side and text on the other is a failure). Large files are streamed in blocks (bounded memory), the two sides
  aligned row by row.
- PNG figures: decoded pixel arrays (matplotlib.image.imread), the same shape and every pixel equal; a failure reports the share of
  pixels that differ.
- config.yaml: parsed and compared key by key, except the keys in CONFIG_SKIP (the run folder's location and the run's id).
- Any other file (the .complete marker): byte for byte.

Rules, per column (the first that applies)
| Column                                              | Rule                                                               |
|-----------------------------------------------------|--------------------------------------------------------------------|
| a run's id (SKIP_COLUMNS: run_id)                    | not compared (each run has its own)                                |
| share*, *_share (share, share_*, min_share, max_share) | exact: a share decided at a threshold must be identical           |
| verdict                                             | exact                                                              |
| n, n_*                                              | exact (counts)                                                     |
| regime                                              | exact                                                              |
| rank, *_rank, rank_*                                | exact                                                              |
| integer (int64 on both sides)                       | exact                                                              |
| bool                                                | exact                                                              |
| text                                                | exact (cells that are numbers on both sides: the float rule)       |
| float                                               | abs(a - b) <= 1e-9 or <= 1e-9 abs(b), b the reference; NaN = NaN; +-inf exact |
For floats, a missing value equals NaN.
The exact families are EXACT_COLUMNS below (patterns on the column name); they apply whatever the column's type. Note that `*_share`
also matches sampled parameters (conv.import_share, ...: identical draws, so exact) and the per-draw `mem_fitted_share` of the draw
info: those are held exact too, as the rule reads.

Rankings (RANKED below): narrow_next.csv's rows (param order) exact; p6_morris.csv's ranking of params by mu_star (descending,
ties in file order) within each output exact; any file named *rank* exact in row order. The row-by-row comparison already requires the
same row order; the ranking check also recomputes p6_morris's order from the values, so a file whose rows are not sorted is caught too.
ROBUSTNESS.csv's verdict, share, min_share and max_share columns are exact by the families above.

Output: <out>.csv (one row per file x column that fails, and one per file-level failure: missing, rows, columns, ranking, pixels,
config keys), with the rule applied, the cells that differ, the largest absolute and relative difference of the column; <out>.md (the
summary: PASS/FAIL, files compared, failures, the largest differences within tolerance, the time taken). Exit status 1 on any failure.

Files are compared in parallel (a process pool, --jobs, the largest first); each process uses --threads threads for CSV parsing, and a
file over 1 GB (BIG) --big-threads (default: the cores the other processes leave; the huge files take nearly all the time).
Memory: the reference p6-2c20f5afd7eb against itself peaks at about 2 GB over 4 processes (the 6.4 GB CSV streamed in 4 MB blocks, two
Parquet files a group of 32 columns at a time); every process adds about 0.1 GB of its own.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[2]
ATOL = 1e-9
RTOL = 1e-9

# Columns decided exactly, whatever their type: (family, pattern on the column name).
EXACT_COLUMNS: list[tuple[str, re.Pattern]] = [
    ("share", re.compile(r"^share|_share$")),  # share, share_over_1, share_at_least_the_other, min_share, max_share, *_share
    ("verdict", re.compile(r"^verdict$")),
    ("count", re.compile(r"^n$|^n_")),
    ("regime", re.compile(r"^regime$")),
    ("rank", re.compile(r"(^|_)rank($|_)")),
]
# Columns not compared (a run's own id, in the pipeline's Parquet exports).
SKIP_COLUMNS = re.compile(r"^run_id$")
# config.yaml keys not compared (at any depth): the run folder's location and the run's id.
CONFIG_SKIP = {"runs_dir", "run_id"}
# Ranked files: (pattern on the relative path, key column (None: the first), group column, sort column (descending)).
RANKED: list[tuple[re.Pattern, str | None, str | None, str | None]] = [
    (re.compile(r"(^|/)narrow_next\.(csv|parquet)$"), "param", None, None),
    (re.compile(r"(^|/)p6_morris\.(csv|parquet)$"), "param", "output", "mu_star"),
    (re.compile(r"(^|/)[^/]*rank[^/]*\.(csv|parquet)$"), None, None, None),
]
SMALL = 16 << 20  # a CSV up to this size is read as one block (types inferred from the whole file)
BLOCK = 4 << 20  # CSV block size when streaming a larger one (the 1,245-column draws file: about 0.55 GB for the pair)
PARQUET_BATCH = 4096
PARQUET_COLUMNS = 32  # columns read at a time from two Parquet files
BIG = 1 << 30  # a file over this size is compared with --big-threads threads
MIN_BLOCK = 1 << 20  # the smallest CSV block (tests lower it to exercise streaming)

OUT_COLUMNS = ["file", "column", "rule", "cells", "rows", "max_abs_diff", "max_rel_diff", "detail"]


# ---------------------------------------------------------------------------------------------------------------- column rules
def family(name: str) -> str | None:
    """The exact family a column name falls in, if any."""
    for fam, pat in EXACT_COLUMNS:
        if pat.search(name):
            return fam
    return None


def kind(t: pa.DataType) -> str:
    """The comparison kind of an Arrow type: int, float, bool or string (dictionaries by their values)."""
    if pa.types.is_dictionary(t):
        return kind(t.value_type)
    if pa.types.is_integer(t):
        return "int"
    if pa.types.is_floating(t):
        return "float"
    if pa.types.is_boolean(t):
        return "bool"
    if pa.types.is_string(t) or pa.types.is_large_string(t):
        return "text"
    if pa.types.is_null(t):
        return "null"
    return "other"


@dataclass
class Stat:
    """What one column's comparison found, accumulated over blocks."""

    rule: str
    cells: int = 0
    max_abs: float = 0.0  # largest absolute difference over the numeric cells (within tolerance or not)
    max_rel: float = 0.0
    note: str = ""
    first_row: int = -1
    numeric: bool = False  # compared as numbers (else the differences are not reported)

    def add(self, n: int, d_abs: float, d_rel: float, offset: int, first: int) -> None:
        if n and self.first_row < 0:
            self.first_row = offset + first
        self.cells += n
        self.max_abs = max(self.max_abs, d_abs)
        self.max_rel = max(self.max_rel, d_rel)


def _plain(a) -> pa.ChunkedArray | pa.Array:
    return pc.dictionary_decode(a) if pa.types.is_dictionary(a.type) else a


def _floats(a) -> np.ndarray:
    return np.asarray(_plain(a).to_numpy(zero_copy_only=False), dtype=np.float64)


def numeric_diff(x: np.ndarray, y: np.ndarray, exact: bool) -> tuple[np.ndarray, float, float]:
    """Cells of x (new) that differ from y (reference) under the rule, and the largest absolute and relative difference over the cells
    that are not identical (inf where a cell is NaN or infinite on one side only). NaN equals NaN; +-inf only equals itself."""
    same = (x == y) | (np.isnan(x) & np.isnan(y))
    if same.all():
        return np.zeros(len(x), dtype=bool), 0.0, 0.0
    diff = ~same
    with np.errstate(invalid="ignore", over="ignore", divide="ignore"):
        dd = np.abs(x[diff] - y[diff])
        yb = np.abs(y[diff])
        fin = np.isfinite(dd)
        d_abs = float(np.where(fin, dd, np.inf).max())
        rel = np.where(fin & (yb > 0), dd / yb, np.inf)
        d_rel = float(rel.max())
        bad = diff.copy()
        if not exact:
            bad[diff] = ~(fin & ((dd <= ATOL) | (dd <= RTOL * yb)))
    return bad, d_abs, d_rel


def _text_num(v: np.ndarray) -> np.ndarray:
    """Text cells as numbers (NaN where a cell is not a number; an empty cell is not a number)."""
    s = pd.Series(v, dtype=object)
    out = pd.to_numeric(s.where(s.astype(str).str.strip() != "", None), errors="coerce")
    return np.asarray(out, dtype=np.float64)


def compare_column(name: str, a, b, stat: Stat, offset: int, exact_family: bool) -> None:
    """Compare one column's block, new (a) against reference (b), into stat."""
    ka, kb = kind(a.type), kind(b.type)
    n = len(b)
    if ka == "null" or kb == "null":
        other = b if ka == "null" else a
        if kind(other.type) == "null":
            return
        o = _plain(other)
        missing = pc.is_null(o, nan_is_null=True).to_numpy(zero_copy_only=False)
        bad = ~missing
        if bad.any():
            stat.add(int(bad.sum()), float("inf"), float("inf"), offset, int(np.argmax(bad)))
        return
    if {ka, kb} <= {"int", "float"}:
        if ka == kb == "int" and a.null_count == 0 and b.null_count == 0:
            x = _plain(a).to_numpy(zero_copy_only=False)
            y = _plain(b).to_numpy(zero_copy_only=False)
            bad = x != y
            stat.numeric = True
            if bad.any():
                dd = np.abs(x[bad].astype(np.float64) - y[bad].astype(np.float64))
                stat.add(int(bad.sum()), float(dd.max()), float((dd / np.maximum(np.abs(y[bad]), 1)).max()), offset, int(np.argmax(bad)))
            return
        bad, d_abs, d_rel = numeric_diff(_floats(a), _floats(b), exact_family or ka == kb == "int")
        stat.numeric = True
        stat.add(int(bad.sum()), d_abs, d_rel, offset, int(np.argmax(bad)) if bad.any() else 0)
        return
    if ka == kb and ka in ("bool", "text", "other"):
        pa_a, pa_b = _plain(a), _plain(b)
        if ka == "other":
            pa_a, pa_b = pc.cast(pa_a, pa.string()), pc.cast(pa_b, pa.string())
        eq = pc.equal(pa_a, pa_b)
        both_null = pc.and_(pc.is_null(pa_a), pc.is_null(pa_b))
        same = pc.fill_null(pc.or_kleene(eq, both_null), False).to_numpy(zero_copy_only=False)
        if same.all():
            return
        bad = ~same
        if ka == "text":  # numbers written as text: compared as numbers
            idx = np.flatnonzero(bad)
            xs = np.asarray(pa_a.take(pa.array(idx)).to_pylist(), dtype=object)
            ys = np.asarray(pa_b.take(pa.array(idx)).to_pylist(), dtype=object)
            xn, yn = _text_num(xs), _text_num(ys)
            num = ~np.isnan(xn) & ~np.isnan(yn)
            one = np.isnan(xn) != np.isnan(yn)
            if one.any() and not stat.note:
                k = int(np.flatnonzero(one)[0])
                stat.note = f"a number on one side and text on the other (row {offset + int(idx[k])}: {xs[k]!r} vs reference {ys[k]!r})"
            if num.any():
                nb, d_abs, d_rel = numeric_diff(xn[num], yn[num], exact_family)
                stat.max_abs, stat.max_rel, stat.numeric = max(stat.max_abs, d_abs), max(stat.max_rel, d_rel), True
                still = np.ones(len(idx), dtype=bool)
                still[np.flatnonzero(num)] = nb
                bad = np.zeros(n, dtype=bool)
                bad[idx[still]] = True
        if bad.any():
            stat.add(int(bad.sum()), 0.0, 0.0, offset, int(np.argmax(bad)))
        return
    # different kinds (a number against text or a bool, ...): every cell fails
    if not stat.note:
        stat.note = f"type: {ka} in the new run, {kb} in the reference"
    stat.add(n, float("inf"), float("inf"), offset, 0)


# ---------------------------------------------------------------------------------------------------------------- readers
class Retype(Exception):
    """A CSV column did not parse as the type it was given: read it as text and start the file again."""

    def __init__(self, column: str):
        super().__init__(column)
        self.column = column


def _parse(path: Path) -> pacsv.ParseOptions:
    """A quoted value may hold a line break in a file up to SMALL (a larger file is parsed in parallel blocks, which needs none)."""
    return pacsv.ParseOptions(newlines_in_values=path.stat().st_size <= SMALL)


def csv_header(path: Path) -> list[str]:
    """A CSV file's column names."""
    r = pacsv.open_csv(
        path,
        parse_options=_parse(path),
        read_options=pacsv.ReadOptions(block_size=1 << 20),
        convert_options=pacsv.ConvertOptions(column_types={}, strings_can_be_null=False),
    )
    names = r.schema.names
    r.close()
    return names


def infer_csv_types(path: Path) -> dict[str, pa.DataType]:
    """Column types inferred from the reference (the whole file up to SMALL, else its first block): int64, float64, bool or text."""
    size = path.stat().st_size
    block = max(MIN_BLOCK, min(size + 1, SMALL if size <= SMALL else BLOCK))
    r = pacsv.open_csv(
        path, parse_options=_parse(path), read_options=pacsv.ReadOptions(block_size=block), convert_options=pacsv.ConvertOptions(strings_can_be_null=False)
    )
    sch = r.schema
    r.close()
    out = {}
    for f in sch:
        k = kind(f.type)
        out[f.name] = {"int": pa.int64(), "float": pa.float64(), "bool": pa.bool_()}.get(k, pa.string())
    return out


def csv_batches(path: Path, types: dict[str, pa.DataType], columns: list[str]) -> Iterator[pa.RecordBatch]:
    """Stream a CSV file as Arrow record batches with the given column types."""
    size = path.stat().st_size
    block = max(MIN_BLOCK, min(size + 1, SMALL if size <= SMALL else BLOCK))
    header = csv_header(path)
    try:  # the first block is converted when the reader opens
        r = pacsv.open_csv(
            path,
            parse_options=_parse(path),
            read_options=pacsv.ReadOptions(block_size=block, use_threads=True),
            convert_options=pacsv.ConvertOptions(column_types={c: types[c] for c in columns}, include_columns=columns, strings_can_be_null=False),
        )
        while True:
            try:
                b = r.read_next_batch()
            except StopIteration:
                return
            yield b
    except pa.ArrowInvalid as e:
        m = re.search(r"CSV column #(\d+)", str(e))
        if not m:
            raise
        raise Retype(header[int(m.group(1))] if int(m.group(1)) < len(header) else "") from e


def table_batches(path: Path, types: dict[str, pa.DataType], columns: list[str]) -> Iterator[pa.RecordBatch]:
    """Stream a Parquet or CSV table as Arrow record batches."""
    if path.suffix == ".parquet":
        yield from pq.ParquetFile(path).iter_batches(batch_size=PARQUET_BATCH, columns=columns)
    else:
        yield from csv_batches(path, types, columns)


def table_columns(path: Path) -> list[str]:
    """A Parquet or CSV table's column names."""
    return pq.read_schema(path).names if path.suffix == ".parquet" else csv_header(path)


def aligned(ia: Iterator[pa.RecordBatch], ib: Iterator[pa.RecordBatch], rest: dict) -> Iterator[tuple[pa.Table, pa.Table]]:
    """Blocks of the two streams with the same rows; when one stream ends, rest["a"], rest["b"] get the rows left in each."""
    a: pa.Table | None = None
    b: pa.Table | None = None
    da = db = False

    def pull(t, it, done):
        while not done and (t is None or t.num_rows == 0):
            try:
                nb = pa.Table.from_batches([next(it)])
            except StopIteration:
                return t, True
            t = nb if t is None or t.num_rows == 0 else pa.concat_tables([t, nb])
        return t, done

    while True:
        a, da = pull(a, ia, da)
        b, db = pull(b, ib, db)
        na = 0 if a is None else a.num_rows
        nb = 0 if b is None else b.num_rows
        if na == 0 or nb == 0:
            rest["a"] = na + (0 if da else sum(x.num_rows for x in ia))
            rest["b"] = nb + (0 if db else sum(x.num_rows for x in ib))
            return
        k = min(na, nb)
        assert a is not None and b is not None
        yield a.slice(0, k), b.slice(0, k)
        a, b = a.slice(k), b.slice(k)


# ---------------------------------------------------------------------------------------------------------------- per-file comparisons
def row(file: str, column: str, rule: str, detail: str, cells=np.nan, rows=np.nan, max_abs=np.nan, max_rel=np.nan) -> dict:
    """One finding of the comparison, as a report row."""
    return dict(file=file, column=column, rule=rule, cells=cells, rows=rows, max_abs_diff=max_abs, max_rel_diff=max_rel, detail=detail)


def compare_tables(name: str, new: Path, ref: Path) -> tuple[list[dict], dict]:
    """Compare two tables (CSV or Parquet) by value. Returns failure rows and info (rows, the largest within-tolerance differences)."""
    fails: list[dict] = []
    cn, cr = table_columns(new), table_columns(ref)
    if cn != cr:
        only_ref = [c for c in cr if c not in cn]
        only_new = [c for c in cn if c not in cr]
        detail = "columns differ: " + "; ".join(
            x
            for x in [
                f"missing {only_ref[:5]}" + ("..." if len(only_ref) > 5 else "") if only_ref else "",
                f"extra {only_new[:5]}" + ("..." if len(only_new) > 5 else "") if only_new else "",
                "the same columns in another order" if not only_ref and not only_new else "",
            ]
            if x
        )
        fails.append(row(name, "", "columns", detail))
    common = [c for c in cr if c in cn and not SKIP_COLUMNS.search(c)]
    t_ref = infer_csv_types(ref) if ref.suffix == ".csv" else {}
    t_new = t_ref if new.suffix == ".csv" and ref.suffix == ".csv" else (infer_csv_types(new) if new.suffix == ".csv" else {})
    fams = {c: family(c) for c in common}
    retyped: list[str] = []
    # two Parquet files are read a group of columns at a time (a row group of a wide file decodes to far more than a batch's rows)
    groups = [common] if ".csv" in (new.suffix, ref.suffix) else [common[i : i + PARQUET_COLUMNS] for i in range(0, len(common), PARQUET_COLUMNS)] or [[]]
    while True:
        stats: dict[str, Stat] = {}
        try:
            for cols in groups:
                nrows = 0
                rest = {"a": 0, "b": 0}
                for A, B in aligned(table_batches(new, t_new, cols), table_batches(ref, t_ref, cols), rest):
                    for c in cols:
                        a, b = A.column(c), B.column(c)
                        st = stats.get(c)
                        if st is None:
                            st = stats[c] = Stat(rule=_rule_name(fams[c], a.type, b.type))
                        compare_column(c, a, b, st, nrows, fams[c] is not None)
                    nrows += A.num_rows
        except Retype as e:
            typed = lambda c: any(c in d and d[c] != pa.string() for d in (t_ref, t_new))
            col = e.column if typed(e.column) else next((c for c in common if typed(c)), "")
            if not col:
                raise
            for d in (t_ref, t_new):
                if col in d:
                    d[col] = pa.string()
            retyped.append(col)
            continue
        break
    rest_new, rest_ref = rest["a"], rest["b"]
    if rest_new or rest_ref:
        fails.append(
            row(
                name,
                "",
                "rows",
                f"rows differ: {nrows + rest_new} in the new run, {nrows + rest_ref} in the reference (the first {nrows} compared)",
                rows=nrows + rest_ref,
            )
        )
    for c in common:
        st = stats.get(c)
        if st is None or (not st.cells and not st.note):
            continue
        detail = f"first at row {st.first_row}" if st.first_row >= 0 else ""
        if c in retyped:
            detail = "read as text (a value that does not parse as the reference's type); " + detail
        if st.note:
            detail = st.note + ("; " + detail if detail else "")
        fails.append(
            row(
                name, c, st.rule, detail, cells=st.cells, rows=nrows, max_abs=st.max_abs if st.numeric else np.nan, max_rel=st.max_rel if st.numeric else np.nan
            )
        )
    within = sorted(((st.max_abs, st.max_rel, c) for c, st in stats.items() if not st.cells and st.max_abs > 0), reverse=True)[:3]
    return fails, dict(rows=nrows, within=[(name, c, ab, rl) for ab, rl, c in within])


def _rule_name(fam: str | None, ta: pa.DataType, tb: pa.DataType) -> str:
    if fam:
        return f"exact ({fam})"
    k = kind(tb)
    return {
        "int": "exact (integer)" if kind(ta) == "int" else "float tolerance",
        "bool": "exact (bool)",
        "text": "exact (text)",
        "float": "float tolerance (1e-9 abs or rel)",
    }.get(k, "exact")


def read_small(path: Path) -> pd.DataFrame:
    """Read a small Parquet or CSV table whole, as a DataFrame."""
    if path.suffix == ".parquet":
        return pq.read_table(path).to_pandas()
    return pacsv.read_csv(
        path,
        parse_options=_parse(path),
        read_options=pacsv.ReadOptions(block_size=max(1 << 20, path.stat().st_size + 1)),
        convert_options=pacsv.ConvertOptions(strings_can_be_null=False),
    ).to_pandas()


def compare_ranking(name: str, new: Path, ref: Path, key: str | None, group: str | None, by: str | None) -> list[dict]:
    """The order of the key column (within each group, by the sort column descending, ties in file order) must be identical."""
    A, B = read_small(new), read_small(ref)
    k = str(key if key in B.columns else B.columns[0])
    if k not in A.columns or (group and (group not in A.columns or group not in B.columns)) or (by and (by not in A.columns or by not in B.columns)):
        return [row(name, k, "ranking", "the ranking's columns are missing in the new run")]

    def order(D: pd.DataFrame) -> dict:
        if group is None:
            return {"": list(D[k].astype(str))}
        out = {}
        for g, d in D.groupby(group, sort=False):
            d = d.sort_values(by, ascending=False, kind="mergesort") if by else d
            out[g] = list(d[k].astype(str))
        return out

    oa, ob = order(A), order(B)
    bad = [g for g in ob if oa.get(g) != ob[g]] + [g for g in oa if g not in ob]
    if not bad:
        return []
    g = bad[0]
    a, b = oa.get(g, []), ob.get(g, [])
    pos = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    where = f" in {group} {g!r}" if group else ""
    return [
        row(
            name,
            k,
            "ranking" + (f" (by {by} within {group})" if by else " (row order)"),
            f"{len(bad)} rankings differ; first{where} at position {pos}: "
            f"{a[pos] if pos < len(a) else '-'} in the new run, {b[pos] if pos < len(b) else '-'} in the reference",
            cells=len(bad),
        )
    ]


def compare_png(name: str, new: Path, ref: Path) -> list[dict]:
    """Pixel differences between two PNG images (empty when identical)."""
    from matplotlib import image

    a, b = image.imread(new), image.imread(ref)
    if a.shape != b.shape:
        return [row(name, "", "pixels", f"image size differs: {a.shape} in the new run, {b.shape} in the reference")]
    diff = a != b
    px = diff.any(axis=-1) if diff.ndim == 3 else diff
    if not px.any():
        return []
    return [
        row(
            name,
            "",
            "pixels",
            f"{px.mean():.4%} of pixels differ",
            cells=int(px.sum()),
            rows=int(px.size),
            max_abs=float(np.abs(a.astype(float) - b.astype(float)).max()),
        )
    ]


def yaml_diff(a, b, path: str = "") -> list[str]:
    """Dotted keys whose values differ between two parsed YAML documents (keys in CONFIG_SKIP at any depth left out)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [
            k
            for key in sorted(set(a) | set(b), key=str)
            if str(key) not in CONFIG_SKIP
            for k in yaml_diff(a.get(key), b.get(key), f"{path}.{key}" if path else str(key))
        ]
    return [] if a == b else [path or "(root)"]


def compare_yaml(name: str, new: Path, ref: Path) -> list[dict]:
    """Keys that differ between two YAML files (empty when none)."""
    keys = yaml_diff(yaml.safe_load(new.read_text()), yaml.safe_load(ref.read_text()))
    return [row(name, "", "config keys", "keys differ: " + ", ".join(keys[:20]) + ("..." if len(keys) > 20 else ""), cells=len(keys))] if keys else []


def sha(p: Path) -> str:
    """SHA-256 hex digest of a file, read in chunks."""
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def compare_file(job: tuple[str, str, str, int]) -> tuple[list[dict], dict]:
    """One reference file against its counterpart in the new run (a worker's task), parsing on the given number of threads."""
    name, new_s, ref_s, threads = job
    _init(threads)
    new, ref = Path(new_s), Path(ref_s)
    t0 = time.perf_counter()
    info: dict = dict(file=name, rows=np.nan, within=[])
    try:
        if ref.suffix in (".csv", ".parquet"):
            fails, inf = compare_tables(name, new, ref)
            info.update(inf)
            for pat, key, group, by in RANKED:
                if pat.search(name):
                    fails += compare_ranking(name, new, ref, key, group, by)
                    break
        elif ref.suffix == ".png":
            fails = compare_png(name, new, ref)
        elif ref.suffix in (".yaml", ".yml"):
            fails = compare_yaml(name, new, ref)
        else:
            fails = [] if sha(new) == sha(ref) else [row(name, "", "bytes", "bytes differ")]
    except Exception as e:  # a file that cannot be read is a failure, not a crash of the whole comparison
        fails = [row(name, "", "error", f"{type(e).__name__}: {e}"[:300])]
    info["seconds"] = time.perf_counter() - t0
    return fails, info


# ---------------------------------------------------------------------------------------------------------------- driver
def run_files(base: Path) -> list[str]:
    """Every file under a run folder, as sorted relative paths."""
    out = []
    for d, _, files in os.walk(base, followlinks=True):
        for f in files:
            out.append((Path(d) / f).relative_to(base).as_posix())
    return sorted(out)


def _init(threads: int) -> None:
    pa.set_cpu_count(threads)
    pa.set_io_thread_count(threads)


def compare_runs(new: Path, ref: Path, jobs: int = 4, threads: int = 2, big_threads: int = 0) -> tuple[pd.DataFrame, list[dict], dict]:
    """Every reference file against the new run. Returns (failure rows, per-file info, a summary)."""
    ref_files, new_files = run_files(ref), run_files(new)
    new_set = set(new_files)
    tasks, fails, used = [], [], set()
    for r in ref_files:
        alt = r[:-4] + ".parquet" if r.endswith(".csv") else ""
        if r in new_set:
            tasks.append((r, str(new / r), str(ref / r), threads))
            used.add(r)
        elif alt and alt in new_set:
            tasks.append((r, str(new / alt), str(ref / r), threads))
            used.add(alt)
        else:
            fails.append(row(r, "", "missing", "missing in the new run"))
    tasks.sort(key=lambda t: -Path(t[2]).stat().st_size)
    # the few huge files take nearly all the time: once the rest are done the cores are free, so they get more threads
    tasks = [(n, a, b, max(t, big_threads) if Path(b).stat().st_size > BIG else t) for n, a, b, t in tasks]
    infos = []
    if jobs <= 1:
        _init(threads)
        results = [compare_file(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=jobs, initializer=_init, initargs=(threads,)) as ex:
            results = list(ex.map(compare_file, tasks))
    for f, i in results:
        fails += f
        infos.append(i)
    summary = dict(n_ref=len(ref_files), n_new=len(new_files), compared=len(tasks), only_new=sorted(set(new_files) - used))
    return pd.DataFrame(fails, columns=OUT_COLUMNS), infos, summary


def write_report(out: Path, new: Path, ref: Path, F: pd.DataFrame, infos: list[dict], summary: dict, seconds: float, jobs: int) -> str:
    """Write the comparison's findings (CSV) and its report; returns the report text."""
    out.parent.mkdir(parents=True, exist_ok=True)
    F.to_csv(out.with_suffix(".csv"), index=False)
    ok = F.empty
    failed_files = F.file.nunique() if len(F) else 0
    lines = [
        f"# compare_runs: {new.name} against {ref.name}",
        "",
        f"**{'PASS' if ok else 'FAIL'}**: {summary['compared']} of the reference's {summary['n_ref']} files compared"
        + (f", {failed_files} with failures ({len(F)} failure rows)" if not ok else ", every file equivalent")
        + f"; {summary['n_new']} files in the new run. {seconds:.0f} s on {jobs} processes.",
        "",
        "Rules (pipeline/perf/compare_runs.py): integers, text, bools, shares, verdicts, counts, regimes and ranks exact; floats "
        f"within {ATOL:g} absolute or {RTOL:g} relative, whichever is looser; rankings (narrow_next, p6_morris by mu_star) exact; "
        "PNG pixels exact; config.yaml by key (runs_dir, run_id excepted).",
        "",
    ]
    if not ok:
        lines += [
            "## Failures",
            "",
            "| File | Column | Rule | Cells | Rows | Largest abs. diff | Largest rel. diff | Detail |",
            "|---|---|---|---|---|---|---|---|",
        ]
        fmt = lambda v, f: "" if pd.isna(v) else format(v, f)
        for x in F.head(200).itertuples():
            lines.append(
                f"| {x.file} | {x.column} | {x.rule} | {fmt(x.cells, '.0f')} | {fmt(x.rows, '.0f')} | {fmt(x.max_abs_diff, '.3g')} "
                f"| {fmt(x.max_rel_diff, '.3g')} | {x.detail} |"
            )
        if len(F) > 200:
            lines.append(f"| ... {len(F) - 200} more rows in {out.with_suffix('.csv').name} | | | | | | | |")
        lines.append("")
    within = sorted((w for i in infos for w in i.get("within", [])), key=lambda w: -w[2])[:10]
    if within:
        lines += ["## Largest differences within tolerance", "", "| File | Column | Largest abs. diff | Largest rel. diff |", "|---|---|---|---|"]
        lines += [f"| {f} | {c} | {a:.3g} | {r:.3g} |" for f, c, a, r in within] + [""]
    elif ok:
        lines += ["Every compared value is identical (no difference within tolerance either).", ""]
    if summary["only_new"]:
        lines += ["## Files only in the new run", ""] + [f"- {f}" for f in summary["only_new"]] + [""]
    slow = sorted(infos, key=lambda i: -i["seconds"])[:5]
    lines += ["## Slowest files to compare", "", "| File | Rows | Seconds |", "|---|---|---|"]
    lines += [f"| {i['file']} | {'' if pd.isna(i['rows']) else int(i['rows'])} | {i['seconds']:.1f} |" for i in slow] + [""]
    text = "\n".join(lines)
    out.with_suffix(".md").write_text(text + "\n")
    return text


def main(argv: list[str] | None = None) -> int:
    """Command line: compare a new run with a reference run, file by file."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("new")
    ap.add_argument("--reference", required=True)
    ap.add_argument("--out", default="", help="output stem (default validation/perf/<new run's name>)")
    ap.add_argument(
        "--jobs", type=int, default=4, help="processes (files compared in parallel; the time is bounded by the largest file, so more add memory, not speed)"
    )
    ap.add_argument("--threads", type=int, default=2, help="threads per process for CSV parsing")
    ap.add_argument("--big-threads", type=int, default=0, help="threads for a file over 1 GB (default: the cores the other processes leave)")
    a = ap.parse_args(argv)
    new, ref = Path(a.new).resolve(), Path(a.reference).resolve()
    out = Path(a.out) if a.out else ROOT / "validation" / "perf" / new.name
    if out.suffix in (".csv", ".md"):
        out = out.with_suffix("")
    t0 = time.perf_counter()
    F, infos, summary = compare_runs(new, ref, a.jobs, a.threads, a.big_threads or max(a.threads, (os.cpu_count() or 2) - a.jobs + 1))
    text = write_report(out, new, ref, F, infos, summary, time.perf_counter() - t0, a.jobs)
    print(text)
    return 1 if len(F) else 0


if __name__ == "__main__":
    sys.exit(main())
