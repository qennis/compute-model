"""Library entries -> v2 engine runs -> per-draw usd lines (D-RS-A2-03, D-RS-A2-04, D-RS-A2-05).

The row grammar of hits.west_econ (library/README.md leaves it to this module; rows are named in library_rows.csv, which a caller
passes to library.default_context as extra_rows: see context()):
    state: <v2 state id>                 a file of states_v2/ (pinned in PINS.csv)
    rows:
      contract: we.contract.<Tc>         the allocation stage-1 period, one of the engine's registered variants Tc0 / Tc3 / Tcinf
                                         (waterfall_v2.TC_VARIANTS). The engine computes all three in one run; the entry reads one.
      paired_seed: we.pair.seed_next     the entries this entry triggers (library.triggers) are read at seed (s mod 5) + 1, draw i,
                                         for this entry's draw (s, i) (D438-z9a's pairing; without it, the same (s, i))
An entry with triggers is the per-draw SUM of its own state's loss and each triggered entry's (D438-z9a: no composed state). Every
triggered entry must carry the same contract.

Draws: the engine keeps its own sequential generator (default_rng(seed), D-RS-EW01). Its run at seed s, row i is draw_id (s, i) of the
shared index (draws/); nothing is moved to the index's module streams (D-RS-A2-03). A grid cell's per-draw array is seed-major,
5 x 2,000, in draws.draw_ids() order.

Usd lines per draw (D-RS-A2-05), each by country (the engine's line_country) and in total, year_1 and year_2 windows:
    output_va      the engine's headline value added lost (block/<Tc>/headline/<w>, summed over blocks): the memo's loss rows
    gross_output   sum over user lines of headline VA lost / VA-GO of the line's industry (rc.vago.<cty>.<code>): the engine values
                   a line's loss as share x va_month, va_month = rc.go x rc.vago / 12 (the state headers), so the same share of the
                   line's gross output is VA / rc.vago
    supplier_va    gross_output of each line x rc.upva.<cty>.<code> (upstream value added per unit of gross output; dollar.py's
                   upstream_va rule)
    US other_uses (C0 antimony's residual line) has no industry row: it is in output_va and left out of gross_output and supplier_va
    (a lower bound there; its share is reported by the gate).
delayed_capex is not built: the v2 states have no capital-goods input or D337 capital cell (D-RS-A2-05).
"""

from __future__ import annotations

import csv
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from econ.west_econ import HERE, TCS

REPO = HERE.parent.parent
ROWS_CSV = HERE / "library_rows.csv"
SEEDS = (1, 2, 3, 4, 5)
TAG = "_LINESUB-sub"
WINDOWS = ("year_1", "year_2")
LINES = ("output_va", "gross_output", "supplier_va")


def rows() -> dict[str, dict]:
    """This module's library rows (library_rows.csv), keyed by row name."""
    with open(ROWS_CSV, newline="") as f:
        return {r["row"]: r for r in csv.DictReader(f)}


def context(**kw):
    """library.default_context with this module's rows (and nothing else changed)."""
    from library import default_context

    return default_context(extra_rows=tuple(rows()), **kw)


def _tc(row: str) -> str:
    tc = row.rsplit(".", 1)[-1]
    if not row.startswith("we.contract.") or tc not in TCS:
        raise ValueError(f"contract {row!r}: one of we.contract.{{{','.join(TCS)}}}")
    return tc


def plan(lib, entry_id: str) -> dict:
    """{entry, tc, terms: [(state, seed_shift)]}: the engine states an entry sums, each with its seed shift (0: draw (s, i);
    1: draw ((s mod 5) + 1, i))."""
    from library.triggers import expand

    fired = expand(lib, entry_id, n=1)  # west_econ pairings are unconditional (`always`); anything else is refused
    own = lib.get(entry_id)["hits"].get("west_econ") or {}
    r = own.get("rows") or {}
    if "state" not in own or "contract" not in r:
        raise ValueError(f"{entry_id}: hits.west_econ needs a state and rows.contract")
    unknown = set(r) - {"contract", "paired_seed"}
    if unknown:
        raise ValueError(f"{entry_id}: unknown west_econ rows {sorted(unknown)} (contract, paired_seed)")
    tc = _tc(r["contract"])
    shift = 1 if r.get("paired_seed") == "we.pair.seed_next" else 0
    if "paired_seed" in r and not shift:
        raise ValueError(f"{entry_id}: paired_seed must be we.pair.seed_next")
    terms = [(own["state"], 0)]
    for f in fired[1:]:
        if not f.mask.all() or f.at_q is not None:
            raise ValueError(f"{entry_id}: west_econ pairs only unconditional triggers (when: always, no at_q)")
        if len(f.path) > 2:
            raise ValueError(f"{entry_id}: a paired entry's own triggers are not summed ({' -> '.join(f.path)})")
        we = lib.get(f.entry)["hits"].get("west_econ") or {}
        if _tc((we.get("rows") or {}).get("contract", "")) != tc:
            raise ValueError(f"{entry_id}: paired {f.entry} has another contract variant")
        terms.append((we["state"], shift))
    return dict(entry=entry_id, tc=tc, terms=terms)


def seed_for(s: int, shift: int) -> int:
    """The seed a term is read at: s, or (s mod 5) + 1 for a paired (shifted) term."""
    return ((s % len(SEEDS)) + 1) if shift else s


# --- engine runs ----------------------------------------------------------------------------------------------------------------


def run_state(state: str, seed: int, out: Path, floor: float | None = None, draws: int = 2000) -> Path:
    """One entry-point run (python -m econ.west_econ); returns its output folder. floor: --alloc-sigma-floor (None: the entry point's
    default)."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    cmd = [sys.executable, "-m", "econ.west_econ", "--state", state, "--draws", str(draws), "--seed", str(seed), "--out", str(out)]
    if floor is not None:
        cmd += ["--alloc-sigma-floor", repr(floor)]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(REPO)))
    (out / "entry.log").write_text(" ".join(cmd) + "\n" + p.stdout + "\n--- stderr ---\n" + p.stderr)
    if p.returncode:
        raise RuntimeError(f"{state} seed {seed}: entry point exit {p.returncode} (see {out / 'entry.log'})")
    return out


def _rc() -> dict[str, float]:
    with open(REPO / "params_retal" / "retal_cost.csv", newline="") as f:
        return {r["param"]: float(r["value_central"]) for r in csv.DictReader(f) if r["param"].startswith(("rc.vago.", "rc.upva.")) and r["value_central"]}


def line_factors(z) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per engine line: (1 / VA-GO, upva / VA-GO, has_row) from rc.vago / rc.upva of the line's country and industry code (the user
    id's last token); a line with no row (US other_uses) gets 0, 0, False."""
    rc = _rc()
    inv, up, ok = [], [], []
    for c, u in zip(z["line_country"].astype(str), z["line_user"].astype(str)):
        code = u.rsplit("_", 1)[-1].lower()
        v, w = rc.get(f"rc.vago.{c.lower()}.{code}"), rc.get(f"rc.upva.{c.lower()}.{code}")
        if v is None or w is None or not v > 0:
            inv.append(0.0), up.append(0.0), ok.append(False)
        else:
            inv.append(1.0 / v), up.append(w / v), ok.append(True)
    return np.array(inv), np.array(up), np.array(ok)


def reduce_run(out: Path) -> dict[str, np.ndarray]:
    """A run's per-draw usd lines: key '<Tc>/<line>/<window>/<country or ALL>' -> (draws,), plus '<Tc>/excluded_va/<window>/ALL'
    (the VA of lines with no industry row, in output_va only)."""
    z = np.load(out / f"V2_SECTORS_DRAWS{TAG}.npz")
    inv, up, ok = line_factors(z)
    lc = z["line_country"].astype(str)
    bc = z["block_country"].astype(str)
    res = {}
    for tc in TCS:
        for w in WINDOWS:
            L = z[f"{tc}/headline/{w}"]  # draws x lines
            B = z[f"block/{tc}/headline/{w}"]  # draws x blocks
            go, sv = L * inv, L * up
            res[f"{tc}/output_va/{w}/ALL"] = B.sum(axis=1)
            res[f"{tc}/gross_output/{w}/ALL"] = go.sum(axis=1)
            res[f"{tc}/supplier_va/{w}/ALL"] = sv.sum(axis=1)
            res[f"{tc}/excluded_va/{w}/ALL"] = L[:, ~ok].sum(axis=1)
            for c in sorted(set(bc)):
                res[f"{tc}/output_va/{w}/{c}"] = B[:, bc == c].sum(axis=1)
                res[f"{tc}/gross_output/{w}/{c}"] = go[:, lc == c].sum(axis=1)
                res[f"{tc}/supplier_va/{w}/{c}"] = sv[:, lc == c].sum(axis=1)
    return res


def npz_equal(a: Path, b: Path) -> tuple[int, int, list[str]]:
    """(arrays compared, arrays equal, the differing keys) of two .npz files, byte for byte."""
    za, zb = np.load(a), np.load(b)
    keys = sorted(set(za.files) | set(zb.files))
    diff = [
        k
        for k in keys
        if k not in za.files or k not in zb.files or za[k].dtype != zb[k].dtype or za[k].shape != zb[k].shape or za[k].tobytes() != zb[k].tobytes()
    ]
    return len(keys), len(keys) - len(diff), diff


def run_and_reduce(
    states, work: Path, floor: float | None, refs: dict[str, Path] | None = None, seeds=SEEDS, jobs: int = 4, keep: bool = False
) -> tuple[dict, list[dict]]:
    """Every (state, seed) through the entry point (<= jobs at once), each reduced to its usd lines, compared with a reference root
    when refs gives one for the state (V2_SECTORS_DRAWS and V2_STEP_DRAWS array by array), then its .npz arrays deleted (unless keep).
    Returns ({(state, seed): reduced}, comparison rows)."""
    assert jobs <= 4, "at most 4 processes"

    def one(st, s):
        free = shutil.disk_usage(work).free / 2**30
        if free < 2:
            raise RuntimeError(f"{free:.1f} GB free: stopped before {st} seed {s}")
        out = run_state(st, s, work / f"seed{s}" / st, floor)
        red = reduce_run(out)
        row = dict(state=st, seed=s, floor="default" if floor is None else floor, ref="", sector_arrays="", step_arrays="", identical="")
        ref = (refs or {}).get(st)
        if ref is not None:
            rd = ref / f"seed{s}" / st
            n, eq, d = npz_equal(out / f"V2_SECTORS_DRAWS{TAG}.npz", rd / f"V2_SECTORS_DRAWS{TAG}.npz")
            ns, eqs, ds = npz_equal(out / f"V2_STEP_DRAWS{TAG}.npz", rd / f"V2_STEP_DRAWS{TAG}.npz")
            row.update(ref=str(ref), sector_arrays=f"{eq}/{n}", step_arrays=f"{eqs}/{ns}", identical=not d and not ds, detail="; ".join((d + ds)[:6]))
        if not keep:
            for f in out.glob("V2_*DRAWS*.npz"):
                f.unlink()
        return (st, s), red, row

    work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        done = list(ex.map(lambda a: one(*a), [(st, s) for s in seeds for st in states]))
    return {k: r for k, r, _ in done}, [row for _, _, row in done]


def entry_draws(lib, entry_id: str, reduced: dict, seeds=SEEDS) -> dict[str, np.ndarray]:
    """An entry's per-draw usd lines over the draw index (seed-major), from reduced runs: '<line>/<window>/<country>' -> (5 x 2,000,)
    (and 'excluded_va/<window>/ALL'). A triggered term is read at its paired seed."""
    p = plan(lib, entry_id)
    out: dict[str, list] = {}
    keys = None
    for s in seeds:
        parts = [reduced[(st, seed_for(s, sh))] for st, sh in p["terms"]]
        ks = sorted({k.split("/", 1)[1] for part in parts for k in part if k.startswith(p["tc"] + "/")})
        keys = ks if keys is None else keys
        for k in ks:
            out.setdefault(k, []).append(sum(part.get(f"{p['tc']}/{k}", 0.0) for part in parts))
    return {k: np.concatenate(v) for k, v in out.items() if len(v) == len(seeds)}


def pooled(x: np.ndarray, n_seeds: int = len(SEEDS)) -> dict:
    """The release pooling (tools/memo/memo_numbers.py): per seed np.percentile 5 / 50 / 95 and the mean, then the mean of the seeds."""
    xs = np.split(np.asarray(x, float), n_seeds)
    per = [dict(q05=np.percentile(v, 5), median=np.percentile(v, 50), q95=np.percentile(v, 95), mean=np.mean(v)) for v in xs]
    return {k: float(np.mean([d[k] for d in per])) for k in ("median", "q05", "q95", "mean")}
