"""A23 (allied share of the FY27 NDAA package's end-2030 China delay) and A27 (MATCH's layers under Sec. 10323): named states as
run-time c_A overrides, China only (D-RS-ARTFIG2-02, D-RS-ARTFIG2-03).

No library entry and no model or parameter change: each state is a library entry's c_A dict copied and overridden in memory (the
pattern of pipeline/validation/sb_decomposition.py); the loaded library is never changed (tests/test_artfig2_states.py checks it).

Per run: China's frontier-usable installed delay at end-2030 (calendar quarter 16), months, against the no-new-controls path on the
same draws, as bseries.series computes delay_china_installed, but on the China block only (no West run).

Draws: grid.build.batch_P, seeds 1-5 x --n (2,000: the grid's 10,000), one process. Checks (the script stops if one fails):
- cut check: a wrapper on bchina._Cuts.cut / .legal records the largest cut per (kind, lever) and state; A23: every NL / JP / KR / SG
  cut is 0 in the US-only states and some is > 0 in the package states; A27: part and service cuts are 0 in goods, service cuts 0 and
  part cuts > 0 in goods_parts, service cuts > 0 in all;
- parity: on batch_P(seed 1, 200) the China-only delay of the reference state equals bseries.series' delay_china_installed at
  column 16 - cut to 1e-9.

Usage (from the repo root at the model build):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -W ignore \
      validation/restructure/artfig2/src/a23_a27_states.py --fig a23 --build <BUILD> --out DIR [--n 2000]
Writes DIR/<FIG>_draws.csv (one row per run), DIR/<FIG>_keys.csv (quantiles per key) and DIR/<FIG>_meta.json.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import subprocess
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SEEDS = (1, 2, 3, 4, 5)  # grid.build's seeds (D-RS-ARTFIG2-01b)
END2030 = 16  # calendar quarter index of end-2030 (step 0 = end-2026)
ALLIES = ("NL", "JP", "KR", "SG")
MIN_PKG_DELAY = 1.0  # months: runs below have no allied share (D-RS-ARTFIG2-02)
QS = (0.05, 0.25, 0.5, 0.75, 0.95)
PARITY_N = 200
TOL = 1e-9

FIGS = {
    # fig: (policy, reference state for parity, {state: (realloc response, override name or None, policy override or None)})
    "a23": (
        "ndaa_fy27_final",
        "pkg_none",
        {
            "pkg_none": ("realloc_none", None, None),
            "usonly_none": ("realloc_none", "usonly", None),
            "pkg_mix": ("realloc_mix", None, None),
            "usonly_mix": ("realloc_mix", "usonly", None),
        },
    ),
    "a27": (
        "match_ndaa10323",
        "all",
        {
            "goods": ("realloc_none", "goods", None),
            "goods_parts": ("realloc_none", "no_service", None),
            "all": ("realloc_none", None, None),
            "all_svcpod": ("realloc_none", None, "match_ndaa10323_svcpod"),
        },
    ),
}


# --- overrides (pure: no model run) --------------------------------------------------------------------------------------------------


def usonly(c_A: dict) -> dict:
    """The allied-origin levers off: NL, JP, KR, SG's whole-lever share 0 (every cut on them reads it). A copy."""
    missing = [L for L in ALLIES if L not in c_A]
    if missing:
        raise ValueError(f"usonly: c_A has no lever key for {missing}")
    stray = [k for k in c_A if k.startswith(("tool:", "part:"))]
    if stray:  # an item share would bypass the lever share (bchina._Cuts.whole takes the max of the two)
        raise ValueError(f"usonly: c_A sets item shares {stray}")
    return {**c_A, **{L: 0 for L in ALLIES}}


def no_service(c_A: dict) -> dict:
    """Servicing off: service:<L> = 0 for US and the allies (the lever's own servicing row, read where it has no leak:<L>) and
    service_cbc:<L> = 0 for the allies (the factor read where it has one). A copy."""
    out = dict(c_A, **{"service:US": 0.0})
    for L in ALLIES:
        out[f"service:{L}"] = 0.0
        out[f"service_cbc:{L}"] = 0.0
    return out


def part_off_keys(part_names, groups, repair) -> dict:
    """off:<item> for every part item: part:<name>, the toolmakers' components part:dom_<group>, and the repair items."""
    keys = {f"off:part:{n}": True for n in part_names}
    keys.update({f"off:part:dom_{g}": True for g in groups})
    keys.update({f"off:{it}": True for _, it in repair})
    return keys


def goods(c_A: dict, part_names, groups, repair) -> dict:
    """Tools only: every part item off and servicing off. A copy."""
    return {**no_service(c_A), **part_off_keys(part_names, groups, repair)}


# --- the model ----------------------------------------------------------------------------------------------------------------------


class CutRecorder(contextlib.AbstractContextManager):
    """Records the largest |cut| per (kind, lever) while active (wraps bchina._Cuts.cut and .legal; restored on exit)."""

    def __init__(self):
        from model import bchina

        self.cls, self.rec = bchina._Cuts, {}

    def _note(self, kind, lever, res):
        key = (kind, lever if isinstance(lever, str) else "per-draw")
        m = float(np.max(np.abs(res))) if np.size(res) else 0.0
        self.rec[key] = max(self.rec.get(key, 0.0), m)

    def __enter__(self):
        cls, rec = self.cls, self
        self.orig = (cls.cut, cls.legal)
        oc, ol = self.orig

        def cut(s, lever, item, kind=None):
            res = oc(s, lever, item, kind)
            rec._note(kind or item.split(":")[0], lever, res)
            return res

        def legal(s, lever, item):
            res = ol(s, lever, item)
            rec._note("part_legal", lever, res)
            return res

        cls.cut, cls.legal = cut, legal
        return self

    def __exit__(self, *exc):
        self.cls.cut, self.cls.legal = self.orig
        return False

    def max_of(self, kinds=None, levers=None) -> float:
        v = [m for (k, L), m in self.rec.items() if (kinds is None or k in kinds) and (levers is None or L in levers)]
        return max(v) if v else 0.0


def setup():
    """The grid's config, parameter table, grid and library, with the cut ceiling set as in the grid."""
    from grid import build as gb
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    return gb, cfg0, table, grid, lib


def state_inputs(gb, lib, cfg0, policy, realloc, override, policy_override, P=None):
    """(c_A, cfg) of one state; P (derived) is needed for the goods override's part names."""
    from pipeline.validation.a3_responses import combine

    mi = gb._mi(lib, policy_override or policy)
    c_A, flags = combine(lib, dict(mi.c_A), [realloc])
    cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **flags))
    if override == "usonly":
        c_A = usonly(c_A)
    elif override == "no_service":
        c_A = no_service(c_A)
    elif override == "goods":
        from model import bchina
        from model.china import repair_items

        names = [s[1] for s in bchina._part_specs(P, cfg)]
        c_A = goods(c_A, names, list(cfg["china"]["groups"]), repair_items(P, cfg))
    elif override is not None:
        raise ValueError(override)
    return c_A, cfg


def end2030(Pd, cfg, grid, c_A, base):
    """China-only delay (months) at end-2030 per run, and the run."""
    from model import bseries
    from model.phase2 import lag_basis

    run = bseries._china(Pd, cfg, grid, c_A, base)
    qs = grid.quarter_steps
    zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
    return 3 * bseries.lag(zs, z0, lag_basis(cfg))[0][:, END2030]


def parity(gb, lib, cfg0, table, grid, fig) -> float:
    """The parity check: the China-only delay against bseries.series on seed 1; returns the largest gap."""
    from model import bseries

    policy, ref, states = FIGS[fig]
    realloc, override, pov = states[ref]
    P = gb.batch_P(table, cfg0, 1, PARITY_N)
    c_A, cfg = state_inputs(gb, lib, cfg0, policy, realloc, override, pov, bseries.derived(P, cfg0))
    Pd = bseries.derived(P, cfg)
    d = end2030(Pd, cfg, grid, c_A, bseries._china(Pd, cfg, grid, None, None))
    cfg_s = dict(cfg, phase2={"headline": ref, "allied": {ref: c_A}, "retaliation": {"R0": {}}, "report": {"grid": [[ref, "R0"]]}})
    ser, _ = bseries.series(P, cfg_s, grid, [(ref, "R0")])
    s = ser[(ref, "R0")]["delay_china_installed"]
    cut = bseries.cut_steps(Pd, grid) // grid.spq
    gap = float(np.max(np.abs(s[np.arange(PARITY_N), END2030 - cut] - d)))
    if not gap <= TOL:
        raise SystemExit(f"parity: China-only delay differs from bseries.series by {gap:g}")
    return gap


def cut_check(fig, rec: dict) -> dict:
    """The registered cut checks; returns the maxima, stops on a failure."""
    out = {}
    if fig == "a23":
        for s, r in rec.items():
            out[s] = {"allied_max": r.max_of(levers=ALLIES), "us_max": r.max_of(levers=("US",))}
        bad = [s for s in out if s.startswith("usonly") and out[s]["allied_max"] != 0.0] + [
            s for s in out if s.startswith("pkg") and not out[s]["allied_max"] > 0.0
        ]
    else:
        for s, r in rec.items():
            out[s] = {"part_max": r.max_of(kinds=("part", "part_legal")), "service_max": r.max_of(kinds=("service",)), "tool_max": r.max_of(kinds=("tool",))}
        bad = []
        if out["goods"]["part_max"] != 0.0 or out["goods"]["service_max"] != 0.0:
            bad.append("goods")
        if out["goods_parts"]["service_max"] != 0.0 or not out["goods_parts"]["part_max"] > 0.0:
            bad.append("goods_parts")
        if not out["all"]["service_max"] > 0.0:
            bad.append("all")
    if bad:
        raise SystemExit(f"cut check failed for {bad}: {out}")
    return out


def stock_basis(qexport=None) -> str:
    """The stock words of the delay unit (packid / stockdef): 'frontier-usable installed' under a frontier-usable export (the 9 Dec
    wording), 'all installed AI chips' under the all-chips definition; `qexport` (an export dir) picks the export's own definition."""
    here = str(Path(__file__).resolve().parent)
    if here not in __import__("sys").path:
        __import__("sys").path.append(here)
    import packid  # noqa: PLC0415

    return packid.stock_words("{short} installed", "{short}", qexport or None)


def quant(x) -> dict:
    """Quantiles (p05..p95) and the count of the finite values."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return {f"p{int(round(q * 100)):02d}": float(np.quantile(x, q)) for q in QS} | {"n": int(len(x))}


def keys(fig, D: pd.DataFrame) -> list[dict]:
    """The per-key quantile rows of one figure from its per-run draws."""
    rows = []
    unit = f"months behind China's no-new-controls path, end-2030 ({stock_basis()})"
    if fig == "a23":
        for r in ("none", "mix"):
            pk, us = D[f"pkg_{r}"].to_numpy(), D[f"usonly_{r}"].to_numpy()
            ok = pk >= MIN_PKG_DELAY
            sh = np.where(ok, 1 - us / np.where(ok, pk, 1.0), np.nan)
            D[f"allied_share_{r}"] = sh
            cls = "static" if r == "none" else "Class U (range only)"
            rows.append(
                dict(
                    key=f"allied_share_{r}_2030",
                    unit="share of the package's delay (1 - US-only / package), per run",
                    state=f"realloc_{r}",
                    cls=cls,
                    **quant(sh),
                    excluded_pkg_below_1m=int((~ok).sum()),
                    share_runs_below_0=float(np.mean(sh[ok] < 0)),
                    share_runs_above_1=float(np.mean(sh[ok] > 1)),
                )
            )
            for s, x in ((f"pkg_{r}", pk), (f"usonly_{r}", us)):
                rows.append(dict(key=f"delay_{s}_2030", unit=unit, state=s, cls=cls, **quant(x)))
    else:
        for s in ("goods", "goods_parts", "all", "all_svcpod"):
            rows.append(dict(key=f"layers_{s}_2030", unit=unit, state=s, cls="static", **quant(D[s])))
        for k, a, b in (("parts", "goods_parts", "goods"), ("servicing", "all", "goods_parts"), ("svcpod", "all_svcpod", "all")):
            rows.append(
                dict(
                    key=f"layers_increment_{k}_2030", unit="months, per-run difference " + f"{a} - {b}", state=f"{a} - {b}", cls="static", **quant(D[a] - D[b])
                )
            )
    return rows


def main(argv=None):
    """Run one figure's states with the checks and write its draws, keys and meta files."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fig", choices=sorted(FIGS), required=True)
    ap.add_argument("--build", required=True, help="the model build's short hash (labels every output)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000, help="draws per seed (seeds 1-5)")
    a = ap.parse_args(argv)
    from model import bseries

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    gb, cfg0, table, grid, lib = setup()
    policy, ref, states = FIGS[a.fig]
    gap = parity(gb, lib, cfg0, table, grid, a.fig)
    print(f"parity {gap:g}", flush=True)
    rec = {s: CutRecorder() for s in states}
    frames = []
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        bases = {}
        for s, (realloc, override, pov) in states.items():
            c_A, cfg = state_inputs(gb, lib, cfg0, policy, realloc, override, pov, bseries.derived(P, cfg0))
            Pd = bseries.derived(P, cfg)
            # the response sits in c_A ({'realloc': ...}), so every state's cfg is the policy's: one no-new-controls base per seed
            # (the grid's base_z: c_A None)
            ck = json.dumps(cfg["model"], sort_keys=True, default=str)
            if ck not in bases:
                bases[ck] = bseries._china(Pd, cfg, grid, None, None)
            with rec[s]:
                cols[s] = end2030(Pd, cfg, grid, c_A, bases[ck])
            cols.setdefault("cut_q", bseries.cut_steps(Pd, grid) // grid.spq)
            print(f"seed {seed} {s} median {np.median(cols[s]):.2f} ({time.time() - t0:.0f} s)", flush=True)
        frames.append(pd.DataFrame(cols))
    checks = cut_check(a.fig, rec)
    D = pd.concat(frames, ignore_index=True)
    K = pd.DataFrame(keys(a.fig, D))
    run_id = f"artfig2-{a.fig} seeds 1-5 n {len(D)} (scripts {head}, model {a.build}, {policy}, R0, China only)"
    K["n_draws_total"], K["run_id"], K["date"] = len(D), run_id, "2030Q4"
    D.to_csv(out / f"{a.fig.upper()}_draws.csv", index=False)
    K.to_csv(out / f"{a.fig.upper()}_keys.csv", index=False)
    meta = {
        "fig": a.fig,
        "policy": policy,
        "states": {s: list(v) for s, v in states.items()},
        "retaliation": "R0",
        "seeds": list(SEEDS),
        "n_per_seed": a.n,
        "n": len(D),
        "build": a.build,
        "git_head": head,
        "run_id": run_id,
        "parity_max_abs": gap,
        "cut_checks": checks,
        "decision": {"a23": "D-RS-ARTFIG2-02", "a27": "D-RS-ARTFIG2-03"}[a.fig],
        "seconds": round(time.time() - t0),
    }
    (out / f"{a.fig.upper()}_meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']}", flush=True)


if __name__ == "__main__":
    main()
