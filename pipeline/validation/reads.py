"""The parameters no decision depends on (FIX-047): the canonical configuration's lead slice run draw by draw, on the run's own draws
(its sampler, seed and config), under the plan's decision pairs, in two stages.

1. **Never read**: a parameter dict that records every row it is asked for (the device of tests/test_model.py's
   test_every_reallocation_row_is_read; rows read by their table range through p["_rows"] count too).
2. **Read but moving nothing**: a row can be read and its value then discarded (west.inp.supply_ratio0 under west_supply own_gate:
   model/west.py reads every input's supply_ratio0, then replaces it with supply_own where an input has one). Each row read in stage 1
   is moved, draw by draw, to whichever of its low and high is farther from the draw's value, and the decisions' output (the relative
   installed-compute delay of every decision pair, every quarter) is compared with the draw's own; a row stops being tested at the
   first draw it changes. A row that changes nothing in any of the draws moves no decision.

Stage 2 runs on the batch engine (model.bseries): for each draw, one batch call per block of
up to BLOCK rows, row 0 the draw itself and each other row the draw with one parameter moved; a row's output is compared exactly with
row 0's. The batch engine gives each row what the per-draw code gives it, bit for bit, so the set is the per-draw code's (`inert`, kept
as the reference; MATCH_BATCH=0 uses it; tests/test_reads.py compares the two). The check depends only on the config, the parameters,
the model code and the plan, so the pipeline runs it before the model (rule no_effect, build/no_effect.json, which voi reads).

Either way the row's value of information is exactly zero, whatever its regression estimate says (an estimate above the permutation
floor is noise, or a copula partner's signal it carries): pipeline.validation.voi scores it zero and marks it in worth_learning.csv.
A row that matters only in a branch rarer than the draws can see is called inert; its value of information is then below what so
rare a branch could carry.

Usage: python -m pipeline.validation.reads [--draws 50]   (prints the learnable rows no decision depends on, by stage)
       python -m pipeline.validation.reads --out build/no_effect.json [--workers N]   (every row, for voi --no-effect)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
DRAWS = 50
BLOCK = 250  # rows per batch call in inert_batch
_CTX: dict = {}


class Recorded(dict):
    """A parameter dict that records each row it is asked for (copy.copy keeps the type, so model.core.derived's copy records too)."""

    seen: set[str]

    def __getitem__(self, k):
        self.seen.add(k)
        return dict.__getitem__(self, k)

    def get(self, k, d=None):
        self.seen.add(k)
        return dict.get(self, k, d)

    def __contains__(self, k):
        self.seen.add(k)
        return dict.__contains__(self, k)


def decision_pairs(spec: dict) -> list[tuple[str, str]]:
    """The (allied, retaliation) pairs the plan's decisions read, claim assertions and policy choice together."""
    pairs = [tuple(x) for k in ("claim_assertion", "policy_choice") for x in spec[k]["pairs"]]
    return list(dict.fromkeys(pairs))


def lead_cfg(cfg: dict) -> dict:
    """The configuration the canonical run's lead slice (p central, defect-limited) is run with: the config's phase6 block, as p6out
    does."""
    from model.p6out import LEAD, slice_cfg

    return slice_cfg(dict(cfg, phase2=cfg["phase6"]), *LEAD)


def _init(table, cfg, grid, params, X, pairs) -> None:
    _CTX.update(table=table, cfg=cfg, grid=grid, params=params, X=X, pairs=pairs)


def _output(over: dict) -> np.ndarray:
    """The decisions' output at one parameter set: every decision pair's relative installed-compute delay, by quarter since the cut."""
    from model import phase2
    from model.core import values

    c = _CTX
    s = phase2.series(values(c["table"], over), c["cfg"], c["grid"], c["pairs"])[0]
    return np.concatenate([s[pr]["relative_installed"] for pr in c["pairs"]])


def _reads(i: int) -> set[str]:
    from model import phase2
    from model.core import values

    c = _CTX
    p = Recorded(values(c["table"], dict(zip(c["params"], c["X"][i]))))
    p.seen = set()
    p["_rows"] = Recorded(p["_rows"])  # rows read by their table range (drift rows, the 3(c)(3) reach cells): recorded too
    p["_rows"].seen = p.seen
    phase2.series(p, c["cfg"], c["grid"], c["pairs"])
    return p.seen


def _base(i: int) -> np.ndarray:
    return _output(dict(zip(_CTX["params"], _CTX["X"][i])))


def _moves(task: tuple) -> bool:
    """Whether moving one row to its farther bound in draw i changes the decisions' output (base: the draw's own output)."""
    name, i, far, base = task
    over = dict(zip(_CTX["params"], _CTX["X"][i])) | {name: far}
    return not np.array_equal(_output(over), base)


def _sample(table, cfg: dict):
    from model.core import sample, sampling_args

    ec = cfg["stochastic"]
    return sample(table, ec["draws"], ec["seed"], *sampling_args(cfg))


def read_rows(table, cfg: dict, grid, pairs: list[tuple[str, str]], draws: int = DRAWS, workers: int | None = None) -> set[str]:
    """Stage 1: every parameter row read in the first `draws` of the run's own sample, under `pairs`."""
    params, X = _sample(table, cfg)
    with ProcessPoolExecutor(workers or os.cpu_count() or 8, initializer=_init, initargs=(table, cfg, grid, params, X, pairs)) as ex:
        return set().union(*ex.map(_reads, range(min(draws, len(X)))))


def inert(table, cfg: dict, grid, pairs: list[tuple[str, str]], names: list[str], draws: int = DRAWS, workers: int | None = None) -> set[str]:
    """Stage 2: the rows among `names` (sampled rows) whose move to their farther bound changes the decisions' output in none of the
    first `draws` draws."""
    from model.core import ranged

    params, X = _sample(table, cfg)
    col = {n: j for j, n in enumerate(params)}
    R = ranged(table)
    left = [n for n in names if n in col and n in R]
    with ProcessPoolExecutor(workers or os.cpu_count() or 8, initializer=_init, initargs=(table, cfg, grid, params, X, pairs)) as ex:
        for i in range(min(draws, len(X))):
            if not left:
                break
            base = next(ex.map(_base, [i]))
            far = [R[n][0] if abs(X[i, col[n]] - R[n][0]) > abs(X[i, col[n]] - R[n][2]) else R[n][2] for n in left]
            moved = list(ex.map(_moves, [(n, i, f, base) for n, f in zip(left, far)], chunksize=8))
            left = [n for n, m in zip(left, moved) if not m]
    return set(left)


def _moved_block(task: tuple) -> list[bool]:
    """One batch call: row 0 draw i itself, row r the draw with moves[r - 1] = (column, value) applied; for each moved row, whether
    its decisions' output differs from row 0's (np.array_equal, as _moves)."""
    from model.batch import values_batch
    from model.bseries import series
    from model.scenarios import _CONTEXT

    table, cfg, grid, params, pairs, X = _CONTEXT
    i, moves = task
    rows = np.repeat(X[i : i + 1], len(moves) + 1, axis=0)
    for r, (j, v) in enumerate(moves, 1):
        rows[r, j] = v
    s = series(values_batch(table, params, rows), cfg, grid, pairs)[0]
    Y = np.concatenate([s[pr]["relative_installed"] for pr in pairs], axis=1)
    return [not np.array_equal(Y[r], Y[0]) for r in range(1, len(rows))]


def inert_batch(
    table, cfg: dict, grid, pairs: list[tuple[str, str]], names: list[str], draws: int = DRAWS, workers: int | None = None, block: int = BLOCK
) -> set[str]:
    """`inert` on the batch engine: the same rows, draws, farther bounds and exact comparison, each draw's candidates moved in
    blocks of up to `block` rows a batch call (each block carrying the unmoved draw as its row 0); a row stops being tested at the
    first draw it changes. workers: processes (1: this one)."""
    from model.core import ranged
    from model.scenarios import _init as _ctx_init

    params, X = _sample(table, cfg)
    col = {n: j for j, n in enumerate(params)}
    R = ranged(table)
    left = [n for n in names if n in col and n in R]
    ctx = (table, cfg, grid, params, pairs, X)
    nw = max(1, workers or 1)
    pool = Pool(nw, initializer=_ctx_init, initargs=ctx) if nw > 1 else None
    if pool is None:
        _ctx_init(*ctx)
    try:
        for i in range(min(draws, len(X))):
            if not left:
                break
            far = [R[n][0] if abs(X[i, col[n]] - R[n][0]) > abs(X[i, col[n]] - R[n][2]) else R[n][2] for n in left]
            moves = [(col[n], f) for n, f in zip(left, far)]
            k = max(math.ceil(len(moves) / block), min(nw, len(moves)))
            edges = np.linspace(0, len(moves), k + 1).round().astype(int)
            tasks = [(i, moves[a:b]) for a, b in zip(edges[:-1], edges[1:]) if b > a]
            res = pool.map(_moved_block, tasks, chunksize=1) if pool else [_moved_block(t) for t in tasks]
            moved = [m for r in res for m in r]
            left = [n for n, m in zip(left, moved) if not m]
    finally:
        if pool is not None:
            pool.close()
            pool.join()
    return set(left)


def _inert(table, cfg: dict, grid, pairs, names, draws, workers) -> set[str]:
    """inert_batch on the batch engine (the default), the per-draw `inert` under MATCH_BATCH=0."""
    from model import bseries

    return (inert_batch if bseries.enabled() else inert)(table, cfg, grid, pairs, names, draws, workers)


def _setup():
    from model.core import apply_overrides, load_params, make_grid

    from .voi import decisions

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return table, lead_cfg(cfg), make_grid(cfg["horizon"]), decision_pairs(decisions())


def no_effect(names: list[str] | None = None, draws: int = DRAWS, workers: int | None = None) -> tuple[list[str], list[str]]:
    """(never read, read but moving nothing): the canonical configuration's rows (among `names`, default every row) no decision
    depends on, each sorted."""
    table, c, grid, pairs = _setup()
    names = list(table.index) if names is None else list(names)
    seen = read_rows(table, c, grid, pairs, draws, workers)
    never = sorted(n for n in names if n not in seen)
    still = sorted(_inert(table, c, grid, pairs, [n for n in names if n in seen], draws, workers))
    return never, still


def write_no_effect(path: Path, draws: int = DRAWS, workers: int | None = None) -> dict:
    """Both stages on every row of the table, before any run (they read only the config, the parameters, the model code and the
    plan): {draws, read: every row read, inert: the read rows moving nothing}, written to `path` as JSON. no_effect(names) is then
    `from_file(path, names)` for any names."""
    t0 = time.perf_counter()
    table, c, grid, pairs = _setup()
    seen = read_rows(table, c, grid, pairs, draws, workers)
    t1 = time.perf_counter()
    still = _inert(table, c, grid, pairs, [n for n in table.index if n in seen], draws, workers)
    t2 = time.perf_counter()
    print(f"reads: stage 1 (rows read) {t1 - t0:.1f} s, stage 2 (inert, {len(still)} rows) {t2 - t1:.1f} s", file=sys.stderr, flush=True)
    out = dict(draws=draws, read=sorted(str(k) for k in seen), inert=sorted(still))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=0) + "\n")
    return out


def from_file(path: Path, names: list[str], draws: int = DRAWS) -> tuple[list[str], list[str]]:
    """no_effect(names, draws) from write_no_effect's file: the same two sorted lists (a row's verdict does not depend on the other
    rows tested beside it)."""
    d = json.loads(Path(path).read_text())
    if d["draws"] != draws:
        raise ValueError(f"{path}: made on {d['draws']} draws, not {draws}")
    seen, still = set(d["read"]), set(d["inert"])
    return sorted(n for n in names if n not in seen), sorted(n for n in names if n in still)


def main() -> None:
    """Command line: the rows never read and the rows read but moving nothing (or write both stages to --out)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=DRAWS)
    ap.add_argument("--workers", type=int, default=None, help="processes (default: every core)")
    ap.add_argument("--out", help="write both stages on every row to this JSON file (build/no_effect.json; voi --no-effect)")
    a = ap.parse_args()
    if a.out:
        write_no_effect(Path(a.out), a.draws, a.workers)
        return
    from .voi import kind

    never, still = no_effect(draws=a.draws)
    for label, rows in (("never read", never), ("read but moving no decision output", still)):
        rows = [k for k in rows if kind(k) == "learnable"]
        print(f"{len(rows)} learnable rows {label} in {a.draws} draws:")
        print("\n".join(rows))


if __name__ == "__main__":
    main()
