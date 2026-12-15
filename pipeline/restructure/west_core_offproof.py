"""West core off-proof (D-RS-C2-04): with model.west_core absent (the default), the model's outputs are byte for byte those of the code
before the West core was added. Run once on the tree before (a `git archive` of the parent commit) and once on this tree, then compare the files.

What it writes to --out (a CSV, one row per output, its SHA-256 over the raw float64 bytes / string leaves):
  - the phase-6 small replication (pipeline.runs.replicate.run: 40 draws, the headline and China's no-retaliation pairs);
  - bwest.simulate, the default configuration: the baseline and every retaliation text of configs/toy.yaml with sunset True and False,
    on 200 draws (seed 3), every output leaf;
  - west.simulate per draw (draws 0-2): the baseline and R4, every leaf;
  - bseries.series on the phase-6 headline pairs at 100 draws (seed 5): every per-draw series and the info frame;
  - the parameter table the default reads (params/), and phase2.west_perf on a fixed array.

Usage: python -m pipeline.restructure.west_core_offproof --root <tree> --out <file.csv>   (cwd: the tree, so `model` is its own)
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def _h(x) -> str:
    if isinstance(x, pd.DataFrame):
        return hashlib.sha256(pd.util.hash_pandas_object(x, index=True).values.tobytes() + repr(list(x.columns)).encode()).hexdigest()
    a = np.asarray(x)
    if a.dtype == object or a.dtype.kind in "US":
        return hashlib.sha256(repr(a.tolist()).encode()).hexdigest()
    return hashlib.sha256(np.ascontiguousarray(a).tobytes() + repr(a.shape).encode() + a.dtype.str.encode()).hexdigest()


def _leaves(x, path):
    if isinstance(x, dict):
        for k in sorted(x, key=str):
            if str(k) in ("_P", "_flags"):  # private: the batch it was made from, and the settings (not outputs)
                continue
            yield from _leaves(x[k], f"{path}/{k}")
    elif isinstance(x, (list, tuple)) and x and not np.isscalar(x[0]) and not isinstance(x[0], str):
        for i, v in enumerate(x):
            yield from _leaves(v, f"{path}[{i}]")
    else:
        yield path, x


def main(argv=None) -> None:
    """Write the model's outputs for one tree, for byte comparison."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default=None, help="a configs/toy.yaml variant applied to the config (e.g. west_core_buildout)")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    sys.path.insert(0, str(root))
    from model import batch, bseries, bwest, core, phase2, west
    from pipeline.runs import replicate

    assert Path(core.__file__).resolve().is_relative_to(root), core.__file__
    rows = []
    add = lambda name, x: rows.append(dict(output=name, sha256=_h(x)))  # noqa: E731
    rep = replicate.run(a.variant) if a.variant else replicate.run()
    add("replicate_headline_40", rep)
    cfg = yaml.safe_load(open(root / "configs/toy.yaml"))
    if a.variant:
        from model.scenarios import variant_cfg

        cfg = variant_cfg(cfg, a.variant)
    cfg["params_dir"] = str(root / cfg["params_dir"])
    table = core.apply_overrides(core.load_params(cfg["params_dir"]), cfg.get("overrides"))
    # the West core's own rows (D-RS-C2-14 moves them into params/) are read only under west_core stockflow: hashed apart
    add("params_table", table[~table.index.str.startswith("west_core.")].reset_index())
    grid = core.make_grid(cfg["horizon"])
    names, X = core.sample(table, 200, 3, *core.sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    _, R, _ = phase2.specs(cfg)
    base = bwest.simulate(P, cfg, grid)
    for p, x in _leaves(base, "bwest/base"):
        add(p, x)
    for r, cz in R.items():
        for s in (False, True):
            out = bwest.simulate(P, cfg, grid, {**cz, "sunset": s}, base)
            for p, x in _leaves(out, f"bwest/{r}/sunset={s}"):
                add(p, x)
    for i in range(3):
        b1 = west.simulate(batch.draw(P, i), cfg, grid)
        s1 = west.simulate(batch.draw(P, i), cfg, grid, R["R4"], b1)
        for tag, o in (("base", b1), ("R4", s1)):
            for p, x in _leaves(o, f"west/{i}/{tag}"):
                add(p, x)
    pc = dict(cfg["phase6"])
    c6 = dict(cfg, phase2=pc)
    names6, X6 = core.sample(table, 100, 5, *core.sampling_args(c6))
    pairs = [tuple(x) for x in pc["report"]["headline"]]
    ser, info = bseries.series(batch.values_batch(table, names6, X6), c6, grid, pairs)
    for (al, r), d in ser.items():
        for k, v in sorted(d.items()):
            add(f"series/{al}/{r}/{k}", v)
    add("series/info", info)
    add("west_perf", phase2.west_perf(np.arange(1.0, 9.0).reshape(2, 4), 1.05 ** np.arange(4), cfg))
    pd.DataFrame(rows).to_csv(a.out, index=False)
    print(f"{len(rows)} outputs -> {a.out}")


if __name__ == "__main__":
    main()
