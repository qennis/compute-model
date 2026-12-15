"""Step 1 of the v2 states' West run: the v2 retaliation states as West input cuts (c_Z), per draw (D-RS-B1-01, -03, -04).

For every v2 state and draw_id (seed, i) of the shared index (draws/: seeds 1-5 x 2,000), the depth of each West key the state hits:

  d(t) = clip((G(t) - L(t)) / Osum, 0, 1)      per v2 block (country x input), month t = 0..23 of the state

G is the block's gross cut (every buyer class's China-origin flow x reach x (1 - approval once its delay has passed)), L the rerouting
through third countries, Osum the block's China-origin flow (t/month): the share of China's supply to that country's users that is
denied and not rerouted. Stocks and substitution are left to the West block (its own stock and recovery rows; the v2 twins under
D-RS-B1-05), so nothing is counted twice. The scalar depth a West key takes is d averaged over a window of the state's months:
all (0-23, the default), acute (0-5) or plateau (12-23). Blocks are mapped to West keys by pipeline/restructure/b1_v2_to_west_map.csv
(direct: c_Z[<input>], China's direct supply; node: c_Z[node:<n>:<input>], an allied node's Chinese upstream of one input). Where two
blocks map to one key the larger depth is taken (complements at the same makers; the lower end of their union).

The engine is econ/west_econ/waterfall_v2.py, unchanged (pinned). run_input is called block by block exactly as the release C runs
call it (python -m econ.west_econ: line file ENGINE_ALLCES_D435H, SIGMA_D435, unresolved as sub; rng default_rng(seed), srng seed + 7919,
lsrng seed + LINE_SUB_SEED_OFFSET), so draw i of seed s is the engine's draw i at --seed s --draws 2000 (the legacy-module rule of
draws/README.md). check() proves it against the engine's own V2_STEP_DRAWS for one state and seed.

neither_tolerated / neither_policed (D438-z9a, no new state): per draw the union of S2_<dial> at seed s and the C0 state of the same dial
at seed s + 1 (the release's construction, for independence); a key both hit takes 1 - (1 - a)(1 - b).

Usage:
  python -m pipeline.restructure.b1_cuts build --out ~/match_data/restructure_b1/cuts.parquet [--workers 3]
  python -m pipeline.restructure.b1_cuts check --state S2_tolerated --seed 1 --scratch DIR
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
MAP = Path(__file__).with_name("b1_v2_to_west_map.csv")
SEEDS = (1, 2, 3, 4, 5)
N = 2000
WINDOWS = {"all": slice(0, 24), "acute": slice(0, 6), "plateau": slice(12, 24)}
BASE_STATES = [
    "C0_S1_tolerated",
    "C0_S1_tolerated_origin",
    "C0_S4_policed",
    "C0_S4_policed_relabel_ev",
    "S2_tolerated",
    "S2_policed",
    "S0q_squeezed",
    "S4_policed",
]
NEITHER = {"neither_tolerated": ("S2_tolerated", "C0_S1_tolerated"), "neither_policed": ("S2_policed", "C0_S4_policed")}
STATES = BASE_STATES + list(NEITHER)


def read_map(path: Path = MAP) -> list[dict]:
    """The v2-input -> West-key map, with each row's states as a list."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["states"] = r["states"].split(";")
        assert r["role"] in ("direct", "node"), r
        assert (r["role"] == "node") == r["west_key"].startswith("node:"), r
    return rows


def blocks(state: str, seed: int, n: int = N) -> dict:
    """{(country, input): (Osum (n,), d (n, 24))} for every block of the state: the engine's run_input in the release order."""
    from econ.west_econ import LINE_SIGMA, LINE_SIGMA_MAP, LINE_SUB, STATES_DIR, check_pins

    bad = check_pins()
    if bad:
        raise SystemExit("refused: econ/west_econ inputs differ from PINS.csv: " + "; ".join(bad))
    from econ.west_econ import waterfall_v2 as wf

    st = yaml.safe_load(open(STATES_DIR / f"{state}.yaml"))
    try:
        line_sub, _ = wf.load_line_sub(str(LINE_SUB), str(LINE_SIGMA), state, st, "sub", str(LINE_SIGMA_MAP))
    except ValueError as e:  # C0_S4_policed_relabel_ev has no rows in the line file; the line draws come from their own
        if "no row for state" not in str(e):  # generator and touch neither G nor L nor the rng stream (checked: line_file_free)
            raise
        line_sub = None
    rng, srng = np.random.default_rng(seed), np.random.default_rng(seed + 7919)
    lsrng = np.random.default_rng(seed + wf.LINE_SUB_SEED_OFFSET)
    out = {}
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for c, inputs in st["countries"].items():
            for name, inp in inputs.items():
                kw = dict(lines=line_sub.get((c, name), {}), lsrng=lsrng) if line_sub is not None else {}
                r = wf.run_input(name, inp, c, n, rng, False, sens=[], srng=srng, sens_defaults=None, tcc=None, **kw)
                gl = r["G"] - r["L"]
                d = np.where(r["Osum"][:, None] > 1e-12, gl / np.maximum(r["Osum"][:, None], 1e-12), 0.0)
                out[c, name] = (r["Osum"], np.clip(d, 0.0, 1.0), r["G"], gl)
    return out


def keys_of(state: str, bl: dict, mp: list[dict]) -> dict:
    """{west_key: {window: depth (n,)}} for one state from its blocks (the larger depth where two blocks map to one key)."""
    out: dict = {}
    for r in mp:
        if state not in r["states"]:
            continue
        b = bl.get((r["country"], r["v2_input"]))
        if b is None:
            raise KeyError(f"{state}: the map names {r['country']}.{r['v2_input']}, which the state does not have")
        for w, sl in WINDOWS.items():
            x = b[1][:, sl].mean(axis=1)
            cur = out.setdefault(r["west_key"], {}).get(w)
            out[r["west_key"]][w] = x if cur is None else np.maximum(cur, x)
    return out


def unmapped(state: str, bl: dict, mp: list[dict]) -> list[str]:
    """The v2 inputs a state cuts that no map row carries."""
    hit = {(r["country"], r["v2_input"]) for r in mp if state in r["states"]}
    return [f"{c}.{i}" for c, i in bl if (c, i) not in hit]


def _one(args):
    state, seed = args
    mp = read_map()
    bl = blocks(state, seed)
    ks = keys_of(state, bl, mp)
    rows = [pd.DataFrame(dict(seed=seed, i=np.arange(N), state=state, window=w, key=k, depth=x)) for k, d in ks.items() for w, x in d.items()]
    info = [
        dict(
            state=state,
            seed=seed,
            block=f"{c}.{i}",
            mapped=(c, i) not in [tuple(u.split(".", 1)) for u in unmapped(state, bl, mp)],
            osum_p50=float(np.median(b[0])),
            depth_all_p50=float(np.median(b[1].mean(axis=1))),
        )
        for (c, i), b in bl.items()
    ]
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(), info


def build(out: Path, workers: int = 3) -> None:
    """Build the per-draw cuts for every state and seed and write them."""
    jobs = [(s, k) for s in BASE_STATES for k in SEEDS] + [(s, 6) for s in BASE_STATES if s.startswith("C0_") and s in {v[1] for v in NEITHER.values()}]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_one, jobs))
    df = pd.concat([r[0] for r in res], ignore_index=True)
    info = pd.DataFrame([x for r in res for x in r[1]])
    parts = [df[df.seed.isin(SEEDS)]]
    for name, (s2, c0) in NEITHER.items():
        a = df[(df.state == s2)].copy()
        b = df[(df.state == c0)].copy()
        b["seed"] = b["seed"] - 1  # C0 at seed s + 1 joins S2 at seed s (D438-z9a)
        b = b[b.seed.isin(SEEDS)]
        m = a.merge(b, on=["seed", "i", "window", "key"], how="outer", suffixes=("_a", "_b"))
        m["depth"] = 1 - (1 - m.depth_a.fillna(0.0)) * (1 - m.depth_b.fillna(0.0))
        parts.append(m.assign(state=name)[["seed", "i", "state", "window", "key", "depth"]])
    cuts = pd.concat(parts, ignore_index=True).sort_values(["state", "window", "key", "seed", "i"], kind="stable")
    out.parent.mkdir(parents=True, exist_ok=True)
    cuts.to_parquet(out, index=False)
    info.to_csv(out.with_name("blocks_info.csv"), index=False, float_format="%.6g")
    print(f"{out}: {len(cuts)} rows, {cuts.state.nunique()} states")


def check(state: str, seed: int, scratch: Path) -> int:
    """The extraction against the engine's own per-draw steps (V2_STEP_DRAWS: gross and after_rerouting by window), bit for bit."""
    d = Path(tempfile.mkdtemp(dir=scratch))
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    subprocess.run(
        [sys.executable, "-m", "econ.west_econ", "--state", state, "--draws", str(N), "--seed", str(seed), "--out", str(d)],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
    )
    z = np.load(d / "V2_STEP_DRAWS_LINESUB-sub.npz", allow_pickle=True)
    labels = list(zip(z["block_country"], z["block_input"]))
    bl = blocks(state, seed)
    wins = {"months_0_3": slice(0, 3), "months_0_6": slice(0, 6), "year_1": slice(0, 12), "year_2": slice(12, 24)}
    bad = 0
    for k, (c, i) in enumerate(labels):
        _, _, G, GL = bl[str(c), str(i)]
        for w, sl in wins.items():
            for step, X in (("gross", G), ("after_rerouting", GL)):
                if not np.array_equal(z[f"step/{step}/{w}"][:, k], X[:, sl].sum(axis=1)):
                    bad += 1
                    print(f"DIFFERS {c}.{i} {step} {w}")
    print(f"check {state} seed {seed}: {len(labels)} blocks x 4 windows x 2 steps, {bad} differ")
    for f in d.iterdir():
        f.unlink()
    d.rmdir()
    return 1 if bad else 0


def main(argv=None) -> int:
    """Build the cuts, or check one state's."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--workers", type=int, default=3)
    c = sub.add_parser("check")
    c.add_argument("--state", required=True)
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--scratch", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        build(Path(a.out).expanduser(), a.workers)
        return 0
    return check(a.state, a.seed, Path(a.scratch))


if __name__ == "__main__":
    raise SystemExit(main())
