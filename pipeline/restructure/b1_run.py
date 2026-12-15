"""Step 2 of the v2 states' West run: West months and gw per v2 state, per draw (D-RS-B1-01 to -07).

Reads the per-draw cuts of step 1 (pipeline.restructure.b1_cuts: ~/match_data/restructure_b1/cuts.parquet) and runs the West block
(model.bwest through model.bseries._west, the batch twin of west.simulate) on the shared draws: seeds 1-5 x 2,000, each seed's
parameter set exactly model.core.sample(table, 2000, seed, *sampling_args(cfg)) (draws/README.md: draw (s, i) is bit for bit draw i of a
run at stochastic.seed s), cfg = configs/toy.yaml with phase2 = phase6, table = params/ with the config's overrides.

A state's text (c_Z): every West key of the state at its per-draw depth (b1.<key> rows added to the batch parameter set), sunset False
(the states are sustained snap-backs), cascade 0 (the allied nodes are cut by their own keys, node:<n>:<j>, D-RS-B1-02). A direct key's
v2 depth d is the share of today's China-origin flow withheld, so its text depth is the total pre_cut + (1 - pre_cut) d, which
retal_depth total turns back into d on the live supply (D-RS-B1-03). Rerouting is in d, so west.<j>.reroute is 0 for the four inputs
with a reroute row the states hit directly (gallium, germanium, faraday, yttrium) in every B1 run (D-RS-B1-04).

Variants (results per setting, never averaged; D-RS-B1-07):
  main         calendar start (the states' month 0 is January 2027 = the run's first quarter, cut_start_q 0), depth window `all`
               (months 0-23), the v2 twins for stock and recovery (D-RS-B1-05): west.<j>.stock_months = west.v2s.<cover row> x the input's
               direct China share (months of China-origin use to months of every site's use), west.<j>.soften_full_q =
               west.v2s.<j>.soften_full_q (dy_magnet, nd_magnet, faraday); each twin at its West row's own draw quantile (common random
               numbers, as core.retal_rows)
  west_rows    main with the West block's own stock and recovery rows
  drawn_start  main with the drawn scenario.cut_start_q (the policy's start, as the months headline pairs it)
  acute        main with depth window acute (months 0-5 held throughout)
  plateau      main with depth window plateau (months 12-23 held throughout)

Lines per draw, at q4, q8, q12, q16, q28 (quarters since the cut starts): months (diff) delay_installed, delay_in_use_trend,
delay_in_use_flat (the West's delay as phase2.series computes it: 3 x lag of the West's compute path, model.bseries.lag);
gw installed_power (baseline, shocked; GW = P_W x west.P_W0_gw) and power_short (max(0, baseline - shocked) GW). The variants keep
delay_installed and installed_power. Writes ~/match_data/restructure_b1/west_draws.npz (keys variant|state|axis|line|level|q<h>,
float32 (10,000,), seed-major) and validation/results/restructure_b1/B1_WEST_SUMMARY.csv.

--check-tc: the runner's West arithmetic against model.bseries.series on (M, TC) at the drawn start, seed 1, every series bit for bit.

Usage: python -m pipeline.restructure.b1_run [--cuts PATH] [--out DIR] [--workers 3] [--seeds 1,2,3,4,5] [--check-tc]
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from pipeline.paths import data_dir

ROOT = Path(__file__).resolve().parents[2]
DATA = data_dir() / "restructure_b1"
SUMMARY = ROOT / "validation" / "results" / "restructure_b1" / "B1_WEST_SUMMARY.csv"
N = 2000
SEEDS = (1, 2, 3, 4, 5)
HORIZONS = (4, 8, 12, 16, 28)
MEASURES = {"installed": "delay_installed", "used_trend": "delay_in_use_trend", "used_flat": "delay_in_use_flat"}
VARIANTS = {
    "main": ("v2", "calendar", "all"),
    "west_rows": ("west", "calendar", "all"),
    "drawn_start": ("v2", "drawn", "all"),
    "acute": ("v2", "calendar", "acute"),
    "plateau": ("v2", "calendar", "plateau"),
}
COVER = {
    "dy_magnet": "west.v2s.magnet.cover_months",
    "nd_magnet": "west.v2s.magnet.cover_months",
    "faraday": "west.v2s.faraday.cover_months",
    "gallium": "west.v2s.gallium.cover_months",
    "germanium": "west.v2s.germanium.cover_months",
}
SOFTEN = {"dy_magnet": "west.dy_magnet.soften_full_q", "nd_magnet": "west.nd_magnet.soften_full_q", "faraday": "west.soften_full_q"}
REROUTE0 = ("gallium", "germanium", "faraday", "yttrium")
GRADE = "D"  # the weakest input on every cell's path: the v2 blocks' China-origin volumes and reach (grade D in the states)


def setup():
    """The lead config, its params table and the model's quarter grid."""
    from model.core import apply_overrides, load_params, make_grid

    cfg0 = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    cfg = dict(cfg0, phase2=cfg0["phase6"])
    table = apply_overrides(load_params([ROOT / cfg0["params_dir"]]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def batch_params(table, cfg, seed):
    """One seed's N parameter draws, as the batch engine's values."""
    from model.batch import values_batch
    from model.core import sample, sampling_args

    names, X = sample(table, N, seed, *sampling_args(cfg))
    return values_batch(table, names, X)


def _set(P, row, x):
    """Set a row and any .v4 / .fcc twin of it (core.v4_rows copies a twin over its row inside the block)."""
    for r in (row, f"{row}.v4", f"{row}.fcc"):
        if r in P:
            P[r] = x
    P[row] = x


def _quantile_map(cfg, table, P, src, dst):
    """The draw of row `src` read through row `dst`'s range at the same quantile (core.retal_rows' rule)."""
    from model.core import _cdf, _from_quantile, row_family

    rng = lambda r: tuple(
        float(table.loc[r, k]) if table.loc[r, k] != "" else float(table.loc[r, "value_central"])  # noqa: E731
        for k in ("value_low", "value_central", "value_high")
    )
    (lo, mid, hi), (vlo, vmid, vhi) = rng(src), rng(dst)
    x = np.asarray(P[src], dtype=float)
    if lo < hi and vlo < vhi:
        u = _cdf(x, lo, mid, hi, row_family(cfg, src, lo, mid, hi))
        return np.where(x == mid, vmid, _from_quantile(u, vlo, vmid, vhi, row_family(cfg, dst, vlo, vmid, vhi)))
    return np.full(x.shape, vmid)


def _sites_spec(cfg):
    from model.core import v4_cfg

    c = v4_cfg(cfg)
    return (c["west"].get("sites_p3") if c["model"].get("west_inputs", "p2") == "p3" else None) or c["west"]["sites"]


def unmapped_note(state: str) -> str:
    """D-RS-B1-08: every West cell is a lower bound; the state's v2 blocks with no West key."""
    from econ.west_econ import STATES_DIR
    from pipeline.restructure.b1_cuts import NEITHER, read_map

    mp = read_map()
    parts = NEITHER.get(state, (state,))
    out = []
    for s in parts:
        st = yaml.safe_load(open(STATES_DIR / f"{s}.yaml"))
        hit = {(r["country"], r["v2_input"]) for r in mp if s in r["states"]}
        out += [f"{c}.{i}" for c, ins in st["countries"].items() for i in ins if (c, i) not in hit]
    return "lower bound: unmapped inputs " + (" ".join(out) if out else "none")


def effective(P, cfg):
    """The batch parameter set as the West block reads it (bwest.simulate's chain of row rules)."""
    from model.bwest import derived  # the batch twin of core.derived, as bwest.simulate calls it
    from model.core import derisk_rows, retal_rows, share_rows, subtier_rows, v4_cfg, v4_rows

    c = v4_cfg(cfg)
    return retal_rows(v4_rows(derisk_rows(subtier_rows(share_rows(derived(P, c), c), c), c), c), c)


def variant_params(P, cfg, table, rows: str, start: str):
    """P for one variant: reroute 0 on the directly hit inputs (always), the v2 twins (rows v2), cut start 0 (calendar)."""
    Q = copy.copy(P)
    for j in REROUTE0:
        if f"west.{j}.reroute" in Q:
            _set(Q, f"west.{j}.reroute", np.zeros(N))
    if rows == "v2":
        eff = effective(P, cfg)
        for j, cov in COVER.items():
            months = _quantile_map(cfg, table, P, f"west.{j}.stock_months", cov) * np.asarray(eff[f"west.{j}.china_share"], dtype=float)
            _set(Q, f"west.{j}.stock_months", months)
        delayed = set(_sites_spec(cfg).get("soften_delayed", []))
        for j, src in SOFTEN.items():
            full = _quantile_map(cfg, table, P, src, f"west.v2s.{j}.soften_full_q")
            if j in delayed:  # D-RS-B1-09: the limit's flat start (west.soften_delay) taken out, so the share made up at quarter 8
                w = np.minimum(np.asarray(eff["west.soften_delay"], dtype=float), 1 - 1e-9)  # is the schedule's m24 = 8 / full
                full = 8.0 / (w + (8.0 / full) * (1 - w))
            _set(Q, f"west.{j}.soften_full_q", full)
    if start == "calendar":
        Q["scenario.cut_start_q"] = np.zeros(N)
    return Q


def text(Q, cuts: dict, eff_pre):
    """The state's c_Z on Q (b1.<key> rows) for one window: {key: row}."""
    cz: dict[str, object] = {"sunset": False, "cascade": 0.0}
    for k, d in cuts.items():
        row = f"b1.{k}"
        if k.startswith("node:"):
            Q[row] = d
        else:
            pre = np.asarray(eff_pre.get(f"west.{k}.pre_cut", 0.0), dtype=float)
            Q[row] = pre + (1 - pre) * d
        cz[k] = row
    return cz


def west_lines(P, cfg, grid, base, run, keep_all=True):
    """{(axis, line, level, h): (N,)} as phase2.series / bseries.series compute the West side, plus gw."""
    from model.bseries import _level, _perf, cut_steps, lag
    from model.phase2 import lag_basis, lag_rule, ranged_cut_high, west_perf

    qs = grid.quarter_steps
    cut = cut_steps(P, grid) // grid.spq
    K = len(qs) - 1 - int(round(ranged_cut_high(cfg)))
    nq = len(qs)
    assert cut.min() >= 0 and cut.max() + K < nq
    flat = (np.arange(N)[:, None] * nq + cut[:, None] + np.arange(K + 1)[None, :]).reshape(-1)
    take = lambda x: np.broadcast_to(x, (N, nq)).reshape(-1)[flat].reshape(N, K + 1)  # noqa: E731
    perf, basis = _perf(P, cfg, grid), lag_basis(cfg)
    out = {}
    for m, name in MEASURES.items():
        if not keep_all and m != "installed":
            continue
        ws, w0 = west_perf(_level(run, m)[:, qs], perf, cfg), west_perf(_level(base, m)[:, qs], perf, cfg)
        d = 3 * take(lag(ws, w0, basis, lag_rule(cfg))[0])
        for h in HORIZONS:
            out["months", name, "diff", h] = d[:, h]
    gw = np.asarray(P["west.P_W0_gw"], dtype=float)[:, None]
    b, s = take(base["P_W"][:, qs]) * gw, take(run["P_W"][:, qs]) * gw
    for h in HORIZONS:
        out["gw", "installed_power", "baseline", h] = b[:, h]
        out["gw", "installed_power", "shocked", h] = s[:, h]
        if keep_all:
            out["gw", "power_short", "shocked", h] = np.maximum(0.0, b[:, h] - s[:, h])
    return out


def run_seed(args):
    """West months and gw for every variant and state, for one seed's draws and cuts."""
    seed, cuts_path, states = args
    from model.bseries import _west

    cfg, table, grid = setup()
    P = batch_params(table, cfg, seed)
    C = pd.read_parquet(cuts_path, filters=[("seed", "==", seed)])
    res = {}
    for v, (rows, start, window) in VARIANTS.items():
        Q = variant_params(P, cfg, table, rows, start)
        eff = effective(Q, cfg)
        base = _west(Q, cfg, grid)
        for st in states:
            c = C[(C.state == st) & (C.window == window)]
            cuts = {k: g.sort_values("i").depth.to_numpy() for k, g in c.groupby("key")}
            assert all(len(x) == N for x in cuts.values()), st
            Qs = copy.copy(Q)
            cz = text(Qs, cuts, eff)
            run = _west(Qs, cfg, grid, cz, base)
            for k, x in west_lines(Qs, cfg, grid, base, run, keep_all=(v == "main")).items():
                res[(v, st) + k] = x.astype(np.float32)
        print(f"seed {seed} variant {v} done", flush=True)
    return seed, res


def check_tc() -> int:
    """west_lines on (M, TC) against bseries.series at the drawn start, seed 1: delay_west_<m> bit for bit at every horizon."""
    from model import bseries, phase2
    from model.bseries import _west

    cfg, table, grid = setup()
    P = batch_params(table, cfg, 1)
    _, ret, _ = phase2.specs(cfg)
    base = _west(P, cfg, grid)
    run = _west(P, cfg, grid, dict(ret["TC"], sunset=False), base)
    mine = west_lines(dict(P, **{"west.P_W0_gw": np.ones(N)}), cfg, grid, base, run)
    ser, _ = bseries.series(P, cfg, grid, [["M", "TC"]])
    bad = 0
    for m, name in MEASURES.items():
        for h in HORIZONS:
            ok = np.array_equal(mine["months", name, "diff", h], ser["M", "TC"][f"delay_west_{m}"][:, h])
            bad += not ok
            print(f"{name} q{h}: {'identical' if ok else 'DIFFERS'}")
    return 1 if bad else 0


def q(x):
    """The 5th, 50th and 95th percentiles and the mean of x."""
    return dict(p05=float(np.quantile(x, 0.05)), p50=float(np.median(x)), p95=float(np.quantile(x, 0.95)), mean=float(x.mean()))


def summarise(allres: dict, out: Path, sha: str, cuts_sha: str) -> pd.DataFrame:
    """One summary row per variant, state, line and horizon, pooled over seeds."""
    from model.ties import gt, tol

    t = tol(setup()[0])
    notes = {st: unmapped_note(st) for st in {k[1] for k in allres}}
    rows = []
    for (v, st, axis, line, level, h), x in sorted(allres.items()):
        x = x.astype(float)
        r = dict(variant=v, state=st, side="west", axis=axis, line=line, level=level, horizon=f"q{h}", **q(x), n=len(x))
        if axis == "months":
            r |= dict(share_over_1m=float(gt(x, 1.0, t).mean()), share_over_3m=float(gt(x, 3.0, t).mean()))
        r |= dict(grade=GRADE, status="provisional", note=notes[st], module_sha=sha, cuts_sha256=cuts_sha[:16])  # D-RS-B1-08
        rows.append(r)
        if axis == "gw" and line == "installed_power" and level == "shocked":  # diff per draw, shocked - baseline
            b = allres[(v, st, axis, line, "baseline", h)].astype(float)
            rows.append(dict(r, level="diff", **q(x - b)))
    df = pd.DataFrame(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, float_format="%.6g")
    return df


def main(argv=None) -> int:
    """Run every seed (in parallel) and write the summary."""
    from pipeline.restructure.b1_cuts import STATES

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cuts", default=str(DATA / "cuts.parquet"))
    ap.add_argument("--out", default=str(DATA))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    ap.add_argument("--check-tc", action="store_true")
    a = ap.parse_args(argv)
    if a.check_tc:
        return check_tc()
    seeds = [int(s) for s in a.seeds.split(",")]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        res = dict(ex.map(run_seed, [(s, a.cuts, STATES) for s in seeds]))
    keys = sorted(res[seeds[0]])
    allres = {k: np.concatenate([res[s][k] for s in seeds]) for k in keys}  # seed-major, draw_ids order
    out = Path(a.out).expanduser()
    np.savez_compressed(
        out / "west_draws.npz",
        **{"|".join(map(str, k[:-1])) + f"|q{k[-1]}": x for k, x in allres.items()},
        seed=np.repeat(seeds, N),
        i=np.tile(np.arange(N), len(seeds)),
    )
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    cuts_sha = hashlib.sha256(Path(a.cuts).expanduser().read_bytes()).hexdigest()
    df = summarise(allres, SUMMARY, sha, cuts_sha)
    print(
        df[(df.variant == "main") & (df.horizon == "q16") & (df.line.isin(["delay_installed", "installed_power"]))][
            ["state", "line", "level", "p05", "p50", "p95"]
        ].to_string(index=False)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
