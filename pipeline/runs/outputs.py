"""Per-draw outputs of a run as Parquet, keyed by run_id.

For a run folder: every slice's p5_draws.csv (the lead slice keeps it: the outputs at the claim quarters for every reported pair,
the draw's events, and the drawn parameter values) becomes
- outputs/draws.parquet          long: run_id, slice, draw, allied, retaliation, series, q_since_cut, value
- outputs/draw_parameters.parquet wide: run_id, slice, draw, one column per drawn parameter
- outputs/draw_info.parquet       wide: run_id, slice, draw, regime and event indicators
and p6_robustness_draws.parquet (.csv in older runs; every spec and bottleneck rule) becomes outputs/robustness_draws.parquet
(streamed by DuckDB).
The summary tables are views over these in the database (pipeline.evidence.build_db).

Usage: python -m pipeline.runs.outputs runs/<run_id>
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_COL = re.compile(r"^(?P<allied>[^|]+)\|(?P<retaliation>[^|]+)\|(?P<series>[^|]+)\|(?P<q>\d+)$")


CHUNK = 1000        # draws of a slice's p5_draws.csv converted at a time


def _append(writers: dict, path: Path, df: pd.DataFrame) -> None:
    """df appended to the Parquet file at path, as df.to_parquet(path, index=False) writes it (pyarrow, snappy; the schema of the
    first part): one part gives that file byte for byte."""
    table = pa.Table.from_pandas(df, preserve_index=False)
    if path not in writers:
        writers[path] = pq.ParquetWriter(str(path), table.schema, compression="snappy")
    writers[path].write_table(table)


def convert(run_dir: Path, part: str = "all") -> None:
    """Convert a run's per-draw outputs to Parquet in run_dir/outputs.

    part: slices (the per-draw Parquet of the slices), robustness (robustness_draws.parquet) or all. The pipeline makes the two
    parts in two jobs, each as soon as its part of the run is written."""
    run_id = run_dir.name
    out = run_dir / "outputs"
    out.mkdir(exist_ok=True)
    slices = sorted(run_dir.glob("slice_*/p5_draws.csv")) or sorted(run_dir.glob("p5_draws.csv")) if part in ("all", "slices") else []
    writers: dict = {}
    for f in slices:
        sl = f.parent.name.removeprefix("slice_") if f.parent != run_dir else "default"
        n, types = 0, None
        # CHUNK draws at a time, each part appended to the three files (the whole long table is ~3 GB in pandas at 1,000 draws;
        # docs/perf/PERF_LOG.md); a run of at most CHUNK draws is one part, byte-identical to a single to_parquet write
        for d in pd.read_csv(f, chunksize=CHUNK):
            if types is None:
                types = d.dtypes
            else:       # a later part read as the first was (read_csv infers the types of each part on its own)
                d = d.astype(types)
            d.insert(0, "draw", range(n, n + len(d)))
            n += len(d)
            outcols = [c for c in d.columns if OUTPUT_COL.match(c)]
            info_cols = [c for c in d.columns if c not in outcols and c != "draw" and (d[c].dtype == object or d[c].dtype == bool or c.startswith(("china_power", "regime", "mem_", "licensed", "brick", "fold", "follow", "solo", "reimpose", "nonfab_", "west_stage")))]
            par_cols = [c for c in d.columns if c not in outcols and c not in info_cols and c != "draw"]
            m = d[["draw"] + outcols].melt(id_vars="draw", var_name="col", value_name="value")
            parts = m.col.str.extract(OUTPUT_COL)
            _append(writers, out / "draws.parquet", pd.DataFrame(dict(run_id=run_id, slice=sl, draw=m.draw, allied=parts.allied,
                                                                         retaliation=parts.retaliation, series=parts.series,
                                                                         q_since_cut=parts.q.astype(int), value=m.value)))
            del m, parts
            _append(writers, out / "draw_parameters.parquet", d[["draw"] + par_cols].assign(run_id=run_id, slice=sl))
            info = d[["draw"] + info_cols].assign(run_id=run_id, slice=sl)
            _append(writers, out / "draw_info.parquet", info.astype({c: str for c in info.columns if c.startswith("west_stage")}))
        print(f"{f.relative_to(ROOT)}: {len(outcols)} outputs, {len(par_cols)} parameters, {len(info_cols)} info columns, {n} draws")
    for w in writers.values():
        w.close()
    robust = sorted(run_dir.glob("p*_robustness_draws.csv")) + sorted(run_dir.glob("p*_robustness_draws.parquet")) if part in ("all", "robustness") else []
    for rob in robust:
        dest = out / "robustness_draws.parquet"
        con = duckdb.connect()
        # the model writes the table as Parquet; older runs have it as CSV
        src = f"read_parquet('{rob}')" if rob.suffix == ".parquet" else f"read_csv_auto('{rob}', sample_size=-1)"
        con.execute(f"COPY (SELECT '{run_id}' AS run_id, * FROM {src}) TO '{dest}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        n = (con.execute(f"SELECT count(*) FROM '{dest}'").fetchone() or (0,))[0]
        print(f"{rob.relative_to(ROOT)} -> {dest.relative_to(ROOT)} ({n} rows, {dest.stat().st_size / 1e6:.0f} MB)")


def main() -> None:
    """Command line: convert a run folder's per-draw outputs to Parquet."""
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--part", choices=["all", "slices", "robustness"], default="all")
    args = ap.parse_args()
    convert(Path(args.run_dir).resolve(), args.part)


if __name__ == "__main__":
    main()
