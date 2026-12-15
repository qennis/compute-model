"""The shared draw index (SPEC_v1 section 2): one draw index for both cores and both econ modules.

A draw is draw_id = (seed, i): seeds 1..5 x i in 0..1999 (SEEDS, N_PER_SEED), 10,000 draws in seed-major order. Every module reads
its parameter draws from one file, draw_parameters.parquet:

  * shared rows (the model's params/ table, every ranged row): drawn once with model.core.sample under the config's sampling
    arguments (copulas, tied rows, families), seed by seed. core.sample keys each row's stream by (seed, crc32(row)) and draw i is
    position i of it, so draw (s, i) is bit for bit draw i of a run made today with stochastic.seed s (any draw count > i).
  * module rows (a module's own table, e.g. the dollar engine's): row r of module m at draw (s, i) is position i of the stream
    default_rng([s, crc32(m), crc32(r)]), mapped through the row's family (model.core.judged under the config's distribution).
    Adding a module, a row or draws changes no other value.

Columns: seed, i, then one column per shared row (its name), then one per module row ("<module>::<row>"). The file's metadata
(key b"match_draws") holds the seeds, the draw count, the modules and their rows, and hashes of the config and the tables.

API (import from `draws`):
    draw_ids(seeds=SEEDS, n=N_PER_SEED) -> DataFrame[seed, i]
    build(out, cfg=None, table=None, seeds=SEEDS, n=N_PER_SEED, modules=None) -> Path      modules: {name: params-like table}
    read(path, rows=None, module=None, seeds=None) -> DataFrame       index (seed, i); module rows under their bare names
    batch_values(path, table, module=None, seeds=None) -> (ids, P)    P as model.batch.values_batch gives it (the cores' input)
    meta(path) -> dict
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
SEEDS = (1, 2, 3, 4, 5)
N_PER_SEED = 2000
SEP = "::"
META_KEY = b"match_draws"


def draw_ids(seeds=SEEDS, n: int = N_PER_SEED) -> pd.DataFrame:
    """Every draw_id, seed-major: seed s draws 0..n-1, then the next seed."""
    return pd.DataFrame({"seed": np.repeat(np.asarray(seeds, dtype=np.int64), n), "i": np.tile(np.arange(n, dtype=np.int64), len(seeds))})


def load_cfg(config: str | Path = ROOT / "configs/toy.yaml") -> dict:
    """A run config, read from YAML."""
    return yaml.safe_load(Path(config).read_text())


def load_table(cfg: dict, root: Path = ROOT) -> pd.DataFrame:
    """The parameter table a run under `cfg` reads (model.run: load_params then the config's overrides)."""
    from model import core

    return core.apply_overrides(core.load_params(root / cfg["params_dir"]), cfg.get("overrides"))


def _hash(obj) -> str:
    if isinstance(obj, pd.DataFrame):
        b = obj.to_csv().encode()
    else:
        b = json.dumps(obj, sort_keys=True, default=str).encode()
    return hashlib.sha256(b).hexdigest()[:16]


def shared_matrix(table: pd.DataFrame, cfg: dict, seeds=SEEDS, n: int = N_PER_SEED) -> tuple[list[str], np.ndarray]:
    """(names, X): every ranged row of `table` for every draw_id, X[(k * n) + i] = draw (seeds[k], i)."""
    from model import core

    args = core.sampling_args(cfg)
    names, blocks = None, []
    for s in seeds:
        nm, X = core.sample(table, n, int(s), *args)
        assert names is None or nm == names, "sample's row order differs between seeds"
        names = nm
        blocks.append(X)
    return list(names or []), np.vstack(blocks)


def module_matrix(
    module: str, table: pd.DataFrame, cfg: dict, seeds=SEEDS, n: int = N_PER_SEED, tied: dict[str, str] | None = None, streams: str = "module"
) -> tuple[list[str], np.ndarray]:
    """(names, X) of a module's own ranged rows.

    streams "module" (default): row r at draw (s, i) is position i of default_rng([s, crc32(module), crc32(r)]) through r's family
    (model.core.judged under the config's distribution). `tied` {row: anchor}: the row takes its anchor's quantile, mapped through
    its own range and family (comonotonic, as core.sample's tied); an anchor that is not ranged lends the quantile its own stream
    would have had.
    streams "legacy": the module's rows exactly as the module draws them today, model.core.sample(table, n, s, ...) under the
    config's sampling arguments with `tied` added to the config's ties (streams keyed (s, crc32(r)), the config's copulas and
    families): the dollar step's pipeline.retal.draws.draw, bit for bit (tests/test_draw_index.py)."""
    from model import core

    assert SEP not in module and module, f"bad module name {module!r}"
    assert streams in ("module", "legacy"), streams
    r = core.ranged(table)
    if streams == "legacy":
        dist, common, triangular, split, cfg_tied, uniform, floor = core.sampling_args(cfg)
        allt = {**(cfg_tied or {}), **(tied or {})}
        blocks = []
        names: list[str] = list(r)
        for s in seeds:
            nm, Xs = core.sample(table, n, int(s), dist=dist, common=common, triangular=triangular, split=split, tied=allt, uniform=uniform, cut_floor=floor)
            assert list(nm) == names
            blocks.append(Xs)
        return names, np.vstack(blocks) if blocks else np.empty((0, len(names)))
    dist = core.sampling_args(cfg)[0]
    m = zlib.crc32(module.encode())
    tied = {k: a for k, a in (tied or {}).items() if k in r}
    for k, a in tied.items():
        assert a in table.index, f"tied row {k!r}: anchor {a!r} is not in the module's table"
        assert a not in tied, f"tied row {k!r}: anchor {a!r} is itself tied"
    X = np.empty((len(seeds) * n, len(r)))
    for j, (name, (lo, mid, hi)) in enumerate(r.items()):
        fam = core.judged(dist, name, lo, mid, hi)
        key = tied.get(name, name)
        for b, s in enumerate(seeds):
            u = np.random.default_rng([int(s), m, zlib.crc32(key.encode())]).random(n)
            X[b * n : (b + 1) * n, j] = core._from_quantile(u, lo, mid, hi, fam)
    return list(r), X


def build(
    out: str | Path,
    cfg: dict | None = None,
    table: pd.DataFrame | None = None,
    seeds=SEEDS,
    n: int = N_PER_SEED,
    modules: dict[str, pd.DataFrame] | None = None,
    module_options: dict[str, dict] | None = None,
) -> Path:
    """Write draw_parameters.parquet at `out` (a file path, or a directory to put it in). Returns the file's path.
    module_options {module: {"tied": {row: anchor}, "streams": "module" | "legacy"}}: module_matrix's options per module."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    cfg = cfg if cfg is not None else load_cfg()
    table = table if table is not None else load_table(cfg)
    out = Path(out)
    if out.suffix != ".parquet":
        out = out / "draw_parameters.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    ids = draw_ids(seeds, n)
    names, X = shared_matrix(table, cfg, seeds, n)
    cols: dict[str, np.ndarray] = {"seed": ids.seed.to_numpy(), "i": ids.i.to_numpy()}
    cols.update({nm: X[:, j] for j, nm in enumerate(names)})
    mods = {}
    for m, t in sorted((modules or {}).items()):
        opt = (module_options or {}).get(m, {})
        mn, mX = module_matrix(m, t, cfg, seeds, n, **opt)
        mods[m] = {"rows": mn, "table_sha": _hash(t), "streams": opt.get("streams", "module"), "tied": opt.get("tied") or {}}
        cols.update({f"{m}{SEP}{nm}": mX[:, j] for j, nm in enumerate(mn)})
    from model import core

    info = {
        "seeds": [int(s) for s in seeds],
        "n_per_seed": int(n),
        "n": int(len(ids)),
        "shared_rows": len(names),
        "modules": mods,
        "table_sha": _hash(table),
        "sampling_sha": _hash(core.sampling_args(cfg)),
        "order": "seed-major",
    }
    tbl = pa.table(cols).replace_schema_metadata({META_KEY: json.dumps(info).encode()})
    pq.write_table(tbl, out)
    return out


def meta(path: str | Path) -> dict:
    """The draw file's metadata (seeds, draw count, modules and their rows, hashes)."""
    import pyarrow.parquet as pq

    return json.loads(pq.read_schema(path).metadata[META_KEY])


def read(path: str | Path, rows=None, module: str | None = None, seeds=None) -> pd.DataFrame:
    """The draws, indexed by (seed, i): the shared rows (all, or `rows`), plus `module`'s own rows under their bare names (a module
    row shadows a shared row of the same name). seeds: only those seeds' draws."""
    import pyarrow.parquet as pq

    schema_names = pq.read_schema(path).names
    shared = [c for c in schema_names if c not in ("seed", "i") and SEP not in c]
    own = {c.split(SEP, 1)[1]: c for c in schema_names if module and c.startswith(f"{module}{SEP}")}
    if module and not own and module not in meta(path)["modules"]:
        raise KeyError(f"module {module!r} has no rows in {path}")
    if rows is None:
        want = {c: c for c in shared if c not in own} | own
    else:
        missing = [r for r in rows if r not in own and r not in shared]
        if missing:
            raise KeyError(f"rows not in {path}: {missing[:10]}{' ...' if len(missing) > 10 else ''}")
        want = {r: own.get(r, r) for r in rows}
    filters = None
    if seeds is not None:
        have = meta(path)["seeds"]
        bad = [s for s in seeds if int(s) not in have]
        if bad or not len(seeds):
            raise KeyError(f"seeds {bad or '(none)'} not in {path} (it has {have})")
        filters = [("seed", "in", [int(s) for s in seeds])]
    df = pq.read_table(path, columns=["seed", "i", *dict.fromkeys(want.values())], filters=filters).to_pandas()
    df = df.set_index(["seed", "i"])
    if seeds is not None:  # in the order asked for (draw_ids(seeds)'s), not the file's
        df = df.loc[[int(s) for s in seeds]]
    return pd.DataFrame({k: df[v].to_numpy() for k, v in want.items()}, index=df.index)


def batch_values(path: str | Path, table: pd.DataFrame, module: str | None = None, seeds=None) -> tuple[pd.DataFrame, dict]:
    """(ids, P): the cores' batch parameter set over the index's draws (model.batch.values_batch: every drawn row an (N,) array,
    every fixed row its value), for `table` (the run's table: a row held fixed there, e.g. by an override, keeps its fixed value).
    A module's own rows (module=...) are added as drawn arrays. A ranged row of `table` that the file lacks is an error (a table
    that differs from the one the index was built from, e.g. an override given as a range)."""
    from model import batch, core

    df = read(path, module=module, seeds=seeds)
    r = core.ranged(table)
    missing = [k for k in r if k not in df.columns]
    if missing:
        raise KeyError(f"ranged rows of the table not in {path}: {missing[:10]}{' ...' if len(missing) > 10 else ''}")
    drawn = [c for c in df.columns if c in r or c not in table.index]
    P = batch.values_batch(table, drawn, df[drawn].to_numpy())
    return df.index.to_frame(index=False), P


def main(argv=None) -> None:
    """Build the shared draw index from the command line."""
    ap = argparse.ArgumentParser(description="Build the shared draw index (draw_parameters.parquet).")
    ap.add_argument("out", help="file (.parquet) or directory")
    ap.add_argument("--config", default=str(ROOT / "configs/toy.yaml"))
    ap.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    ap.add_argument("--n", type=int, default=N_PER_SEED)
    ap.add_argument("--module", action="append", default=[], help="name=params_dir (a module's own table), repeatable")
    ap.add_argument(
        "--dollar-step",
        default=None,
        metavar="NAME",
        help="add the dollar step's table (params_retal/, its headline "
        "table and ties, pipeline.retal.draws) as module NAME, drawn as the step draws it today (streams legacy)",
    )
    a = ap.parse_args(argv)
    from model import core

    cfg = load_cfg(a.config)
    mods = {m.split("=", 1)[0]: core.load_params(m.split("=", 1)[1]) for m in a.module}
    opts: dict[str, dict] = {}
    if a.dollar_step:
        t, tied = dollar_step_table()
        mods[a.dollar_step] = t
        opts[a.dollar_step] = {"tied": tied, "streams": "legacy"}
    print(build(a.out, cfg, seeds=a.seeds, n=a.n, modules=mods, module_options=opts))


def dollar_step_table(params_dir: str | Path = ROOT / "params_retal") -> tuple[pd.DataFrame, dict[str, str]]:
    """The dollar step's drawn table and its ties, as pipeline.retal.dollar.compute builds them (params.headline_table of
    params.load; pipeline.retal.draws.ties: each .loo_rbN twin on its row, the three US telecom optical-module rows together)."""
    from pipeline.retal import params
    from pipeline.retal.draws import ties

    t = params.headline_table(params.load(Path(params_dir)))
    return t, ties(t)


if __name__ == "__main__":
    main()
