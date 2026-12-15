"""Headline drift waterfall (D-RS-GRID-41): the relative installed delay, S. 4281 x TC, from the canonical run p6-c9e2eca0895e (code
7c0eb5c5, q16 p50 8.20 on seed 1 x 1,000) to the frozen grid grid-20261205-90964eb6 (integration e4e38eff, match_s4281 + retal_tc,
q16 p50 7.25 on seeds 1-5 x 2,000), on the same draws.

Method (D-RS-GRID-41):
  * One evaluator, two paths, run inside a code tree exported from a commit (git archive; nothing in the repository changes):
      config  the canonical run's own reading: configs/toy.yaml, phase 6 sliced to the lead slice (p central, defect), pair M x TC,
              core.sample over params_dir (as model.run's p6 step and pipeline.restructure.pt_headline). Runs at every commit from
              7c0eb5c5 to e4e38eff.
      grid    the frozen grid's reading (grid.build.core_job's headline): library entries match_s4281 + retal_tc, the lead config,
              params + params_resp, the shared draw index with the A1 module rows (grid.build.batch_P). Only at e4e38eff.
    Both draw core.sample's per-name streams, so a draw i of seed s is the same draw at every commit for every row both commits carry.
  * Steps: the first-parent commits of restructure/integration between 7c0eb5c5 and e4e38eff whose model/, params/ or configs/toy.yaml
    differ (the config path reads nothing else), grouped into the named steps; inside a merge, a step a flag can switch (fleet_wear
    anchored vs consistent; scarce_life_held; west_binding_total) is split by evaluating the merge commit with the flag set back.
  * Rows: the paired per-draw delta (new - old) at q16 and q28, its median and p05-p95, and the change in the p50 (which telescopes
    exactly). The sum of the paired medians differs from the total change in the p50 (medians do not add): that is the residual row.
  * Plus the start's draw-set row (c9e2's code on seed 1 x 1,000 = 8.20 against the same code on seeds 1-5 x 2,000) and the smoke row
    (PX1's smoke, config path, seed 1 x 1,000 = 7.40, against the frozen grid's 7.25: draw set vs code).

Usage (from a checkout of restructure/int-waterfall, the repository at ~/MATCH):
  python validation/restructure/waterfall/waterfall.py eval --root <tree> --path config --seeds 1 2 3 4 5 --n 2000 --out x.npz [--set k=v]
  python validation/restructure/waterfall/waterfall.py run [--seeds 1 2 3 4 5] [--jobs 2] [--scratch DIR]
  python validation/restructure/waterfall/waterfall.py table [--scratch DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = Path(os.environ.get("MATCH_REPO", Path.home() / "MATCH"))
PY = str(REPO / ".venv-uv" / "bin" / "python")
OUT = HERE.parent / "WATERFALL.csv"
SCRATCH = Path(os.environ.get("WATERFALL_SCRATCH", Path.home() / "match_data" / "waterfall_scratch"))
START, END = "7c0eb5c5", "e4e38eff"
QS = (16, 28)
SERIES = {"relative": "relative_installed", "china": "delay_china_installed", "west": "delay_west_installed"}
TREE = ("model", "configs/toy.yaml", "params")  # what the config path reads (its hash decides whether a commit is evaluated)
EXPORT = (
    "model",
    "configs",
    "params",
    "params_resp",
    "params_retal",
    "params_smic",
    "params_ymtc",
    "params_econ",
    "params_china_econ",
    "params_levels",
    "analysis_plan",
    "docs/reorg/FIX_LOG.md",
    "library",
    "draws",
    "grid",
    "pipeline",
    "econ",
    "evidence/tables",
    "pyproject.toml",
)


# --- the evaluator (runs inside an exported tree) -------------------------------------------------------------------------------------


def evaluate(root: Path, path: str, seeds, n: int, sets: dict, out: Path) -> None:
    """Runs the headline in an exported tree on one path (config or grid) and saves the per-draw delay series."""
    import numpy as np
    import yaml

    sys.path.insert(0, str(root))
    os.chdir(root)
    from model import batch, bseries, core, phase2

    res = {}
    if path == "config":
        from model.p6out import LEAD, slice_cfg

        cfg = yaml.safe_load(open(root / "configs/toy.yaml"))
        cfg["params_dir"] = str(root / cfg["params_dir"])
        c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
        c["model"] = dict(c["model"], **sets)
        table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
        pair = ("M", "TC")
        phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]

        def draw(seed):
            names, X = core.sample(table, n, seed, *core.sampling_args(c))
            return batch.values_batch(table, names, X)
    else:
        from grid import build as gb
        from pipeline.restructure import policy_run as pr

        cfg0, table, grid_, lib = gb.setup()
        pr.set_cut_high(table)
        P_ = gb.plan(lib, cfg0)
        hc = [x for x in P_["core"] if x["combo"] == "+".join(gb.HEADLINE)]
        assert len(hc) == 1, [x["combo"] for x in P_["core"] if x["policy"] == gb.HEADLINE[0]]
        hc = hc[0]
        pair = (gb._scen(hc), hc["retal"])
        c = dict(
            cfg0,
            model=dict(cfg0["model"], **hc["cfg_model"], **sets),
            phase2={
                "headline": pair[0],
                "allied": {pair[0]: hc["c_A"]},
                "retaliation": {"R0": {}, pair[1]: dict(gb._mi(lib, pair[1]).c_Z)},
                "report": {"grid": [list(pair)]},
            },
        )

        def draw(seed):
            return gb.batch_P(table, c, seed, n)

    grid = core.make_grid(c["horizon"])
    for seed in seeds:
        P = draw(seed)
        ser, _ = bseries.series(P, c, grid, [pair])
        s = ser[pair]
        for side, k in SERIES.items():
            res[f"{side}_s{seed}"] = np.asarray(s[k][:, list(QS)], dtype=float)
    np.savez(out, **res)


# --- the chain (runs in the repository) -------------------------------------------------------------------------------------------------


def git(*a) -> str:
    """A git command's output in the repository."""
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True, check=True).stdout.strip()


def tree_key(commit: str) -> str:
    """A hash of the config path's inputs (TREE) at a commit."""
    return hashlib.sha1(" ".join(git("rev-parse", *[f"{commit}:{p}" for p in TREE]).split()).encode()).hexdigest()[:12]


def chain_commits() -> list[str]:
    """START, then each first-parent commit up to END whose config-path inputs differ from the one before."""
    out, last = [START], tree_key(START)
    for c in git("rev-list", "--first-parent", "--reverse", f"{START}..{END}").split():
        k = tree_key(c)
        if k != last:
            out.append(c[:8])
            last = k
    if out[-1] != END[:8]:
        out.append(END)
    return out


def export(commit: str, scratch: Path) -> Path:
    """Exports a commit's code tree to the scratch directory (once) and returns it."""
    d = scratch / "trees" / commit[:8]
    if (d / ".done").exists():
        return d
    d.mkdir(parents=True, exist_ok=True)
    have = set(git("ls-tree", "--name-only", commit).split()) | {"evidence/tables"}
    paths = [p for p in EXPORT if p.split("/")[0] in have]
    a = subprocess.run(["git", "-C", str(REPO), "archive", commit, *paths], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(d)], input=a.stdout, check=True)
    (d / ".done").write_text(commit)
    return d


def job(commit: str, path: str, sets: dict, seeds, n: int, scratch: Path) -> Path:
    """One evaluation in a subprocess (skipped if its output exists); returns the output path."""
    tag = f"{commit[:8]}_{path}" + "".join(f"_{k}-{v}" for k, v in sorted(sets.items())) + f"_n{n}_s{''.join(map(str, seeds))}"
    out = scratch / "npz" / f"{tag}.npz"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    root = export(commit, scratch)
    cmd = [PY, str(HERE), "eval", "--root", str(root), "--path", path, "--n", str(n), "--out", str(out) + ".tmp.npz", "--seeds", *map(str, seeds)] + [
        x for k, v in sets.items() for x in ("--set", f"{k}={json.dumps(v) if isinstance(v, bool) else v}")
    ]
    t = time.time()
    env = dict(os.environ, NUMBA_NUM_THREADS="4", PYTHONPATH=str(root), MATCH_WORKERS="4")
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, env=env)
    log = scratch / "logs" / f"{tag}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(r.stdout + r.stderr)
    if r.returncode:
        print(f"FAILED {tag} (see {log})", flush=True)
        return out
    os.replace(str(out) + ".tmp.npz", out)
    print(f"done {tag} in {time.time() - t:.0f}s", flush=True)
    return out


def jobs_list(seeds, n):
    """Every evaluation the table needs: (commit, path, sets, seeds, n)."""
    J = [(c, "config", {}, seeds, n) for c in chain_commits()]
    J += [(END, "grid", {}, seeds, n)]
    for c, sets in SPLITS:
        J.append((c, "config", sets, seeds, n))
    J += [(START, "config", {}, (1,), 1000), (END, "config", {}, (1,), 1000), (END, "grid", {}, (1,), 1000), (PX1_SMOKE, "config", {}, (1,), 1000)]
    return J


# flag splits inside a merge (D-RS-GRID-41): evaluate the merge commit with the flag set back to the rule before
SPLITS = [
    ("77a0c153", {"fleet_wear": "anchored"}),  # B4a: consistent (D-RS-B4A-04) vs anchored (D-RS-B4A-01)
    ("26558c5c", {"scarce_life_held": False}),  # fix2: scarce_life_held (D-RS-FIX2-03a) off
    ("26558c5c", {"scarce_life_held": False, "west_binding_total": "parts"}),  # and the binding ratio (D-RS-FIX2-01) back
]
PX1_SMOKE = "3558a74b"  # PX1's smoke (D-RS-PX1-05: relative q16 p50 7.404, seed 1 x 1,000; run on 0f4d750e + its working tree, committed as 3558a74b)


def main(argv=None) -> int:
    """Command line: eval, run or table."""
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eval")
    e.add_argument("--root", required=True)
    e.add_argument("--path", choices=("config", "grid"), required=True)
    e.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    e.add_argument("--n", type=int, default=2000)
    e.add_argument("--set", action="append", default=[])
    e.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    r.add_argument("--n", type=int, default=2000)
    r.add_argument("--jobs", type=int, default=2)
    r.add_argument("--list", action="store_true")
    t = sub.add_parser("table")
    t.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    t.add_argument("--n", type=int, default=2000)
    t.add_argument("--relabel", action="store_true", help="rewrite the step rows' labels / D-numbers / notes only (no arrays needed)")
    a = ap.parse_args(argv)
    if a.cmd == "eval":
        sets = {}
        for kv in a.set:
            k, v = kv.split("=", 1)
            sets[k] = json.loads(v) if v in ("true", "false") or v.replace(".", "", 1).isdigit() else v
        evaluate(Path(a.root).resolve(), a.path, a.seeds, a.n, sets, Path(a.out))
        return 0
    if a.cmd == "run":
        J = jobs_list(tuple(a.seeds), a.n)
        if a.list:
            for j in J:
                print(j[0], j[1], j[2], j[3], j[4])
            return 0
        t0 = time.time()
        with ThreadPoolExecutor(a.jobs) as ex:
            list(ex.map(lambda j: job(*j, SCRATCH), J))
        print(f"run: {len(J)} evaluations in {time.time() - t0:.0f}s")
        return 0
    from waterfall_table import build_table, relabel  # the table (validation/restructure/waterfall/waterfall_table.py)

    if a.relabel:
        relabel(OUT)
        return 0
    build_table(tuple(a.seeds), a.n, SCRATCH, OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
