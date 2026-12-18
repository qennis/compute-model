"""Addendum 6: A4 litho_bind_q under realloc mix (D-RS-ARTFIG2-05 a), A27 single layers and synergy (-05 b), and the rental
counterfactual outside the package (-06). China only, R0, seeds 1-5, one process; the loaded library and inputs are never changed.

Usage (repo root at the model build):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -W ignore validation/restructure/artfig2/src/addendum6.py \
      --part {a4mix,a27b,rental} --build <BUILD> --qexport ~/match_data/qexport/grid-<run> --out DIR [--n 2000]
  (--qexport: the realloc qexport for a4mix, the main one for rental; unused by a27b)
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a23_a27_states as st  # noqa: E402
from rgids import stock_tag  # noqa: E402  (the stock definition's wording, stockdef.py via rgids)

SEEDS = (1, 2, 3, 4, 5)
STEPS = {"2028": 8, "2030": 16}  # calendar steps: end-2028Q4, end-2030Q4 (the grid export's delay at step s)
NQ = 16
QS = (0.05, 0.25, 0.5, 0.75, 0.95)
TOL = 1e-9
PKG = "ndaa_fy27_final"
LEAK_ROW = "nonfab.rented.reach.NDAA10321e"
# A27 single layers (D-RS-ARTFIG2-05 b): state -> (override, kinds switched off)
A27B = {
    "goods": ("goods", ()),
    "all": (None, ()),
    "tools_k": (None, ("part", "service")),
    "parts_only": (None, ("tool", "service")),
    "service_only": (None, ("tool", "part")),
}
KEPT = {"tools_k": "tool", "parts_only": "part", "service_only": "service"}


class KindsOff(contextlib.AbstractContextManager):
    """Zeros bchina._Cuts.cut for the given kinds ('part' also zeros _Cuts.legal, the parts' legal clock); restored on exit."""

    def __init__(self, kinds):
        from model import bchina

        self.cls, self.kinds = bchina._Cuts, frozenset(kinds)

    def __enter__(self):
        cls, off = self.cls, self.kinds
        self.orig = (cls.cut, cls.legal)
        oc, ol = self.orig

        def cut(s, lever, item, kind=None):
            return np.zeros((s.N, s.T)) if (kind or item.split(":")[0]) in off else oc(s, lever, item, kind)

        def legal(s, lever, item):
            return np.zeros((s.N, s.T)) if "part" in off else ol(s, lever, item)

        if off:
            cls.cut, cls.legal = cut, legal
        return self

    def __exit__(self, *exc):
        self.cls.cut, self.cls.legal = self.orig
        return False


def quant(x, method="linear"):
    """Quantiles (QS) and the count of the non-NaN values of x."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return {f"p{int(round(q * 100)):02d}": float(np.quantile(x, q, method=method)) for q in QS} | {"n": int(len(x))}


def delays(run, base, cfg, grid):
    """China's installed delay (months) against the base run at each year in STEPS, per run."""
    from model import bseries
    from model.phase2 import lag_basis

    qs = grid.quarter_steps
    lag = 3 * bseries.lag(bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs], lag_basis(cfg))[0]
    return {y: lag[:, s] for y, s in STEPS.items()}


def check_qexport(qdir, combo, seed, n, d, checks):
    """Checks the recomputed delays d against the grid's qexport for one combo and seed; stops on a gap over TOL."""
    z = np.load(Path(qdir).expanduser() / combo / f"s{seed}.npz")
    assert np.array_equal(z["draw_ids"][:, 1], np.arange(n)) and np.all(z["draw_ids"][:, 0] == seed)
    gap = max(float(np.nanmax(np.abs(z["delay_china_installed"][:, s] - d[y]))) for y, s in STEPS.items())
    checks[f"{combo} s{seed}"] = gap
    if not gap <= TOL:
        raise SystemExit(f"check: {combo} seed {seed} differs from the qexport by {gap:g}")


def run_a4mix(gb, cfg0, table, grid, lib, a, checks):
    """A4: litho_bind_q under the realloc mix (D-RS-ARTFIG2-05 a)."""
    from model import bseries

    qs = grid.quarter_steps
    labels = [grid.labels[s] for s in qs][:NQ]
    lg = cfg0["china"]["litho_group"]
    cls_of = {g: ("litho" if g == lg else "hbm" if spec["chain"] == "hbm" else "other_logic") for g, spec in cfg0["china"]["groups"].items()}
    rows, BQ = [], []
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        c_A, cfg = st.state_inputs(gb, lib, cfg0, PKG, "realloc_mix", None, None)
        Pd = bseries.derived(P, cfg)
        base = bseries._china(Pd, cfg, grid, None, None)
        run = bseries._china(Pd, cfg, grid, c_A, base)
        d = delays(run, base, cfg, grid)
        check_qexport(a.qexport, f"{PKG}+retal_tc+realloc_mix", seed, a.n, d, checks)
        c = np.vectorize(cls_of.get)(np.asarray(run["bind"])[:, qs][:, :NQ])
        for j, lab in enumerate(labels):
            for k in ("litho", "hbm", "other_logic"):
                BQ.append({"state": "mix", "quarter": lab, "class": k, "seed": seed, "count": int((c[:, j] == k).sum()), "n": a.n})
        il = c == "litho"
        rows.append(
            pd.DataFrame(
                {
                    "seed": seed,
                    "draw": np.arange(a.n),
                    "litho_bind_qidx_mix": np.where(il.any(axis=1), il.argmax(axis=1), np.inf),
                    "delay_ndaa_mix_2028": d["2028"],
                    "delay_ndaa_mix_2030": d["2030"],
                }
            )
        )
        print(f"seed {seed}", flush=True)
    D = pd.concat(rows, ignore_index=True)
    x = D["litho_bind_qidx_mix"].to_numpy()
    q = quant(x, "inverted_cdf")
    lab = lambda v: labels[int(v)] if np.isfinite(v) else "not by 2030Q4"  # noqa: E731
    K = [
        dict(
            key="litho_bind_q_mix",
            state="ndaa_fy27_final + realloc_mix",
            cls="Class U (range only)",
            date="2027Q1-2030Q4",
            unit="quarter litho first binds (per run)",
            p05=lab(q["p05"]),
            p95=lab(q["p95"]),
            n=q["n"],
            share_runs_never=float(np.mean(~np.isfinite(x))),
        )
    ]
    B = pd.DataFrame(BQ).groupby(["state", "quarter", "class"], sort=False)[["count", "n"]].sum().reset_index()
    B["share_of_runs"] = B["count"] / B["n"]
    return D, pd.DataFrame(K), {"A4mix_bind_by_quarter": B}, {"classes": cls_of, "quarter_labels": labels}


def run_a27b(gb, cfg0, table, grid, lib, a, checks):
    """A27: single layers and their synergy (D-RS-ARTFIG2-05 b)."""
    from model import bseries

    rec = {s: st.CutRecorder() for s in A27B}
    frames = []
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        base = None
        for s, (override, off) in A27B.items():
            c_A, cfg = st.state_inputs(gb, lib, cfg0, "match_ndaa10323", "realloc_none", override, None, bseries.derived(P, cfg0))
            Pd = bseries.derived(P, cfg)
            if base is None:
                base = bseries._china(Pd, cfg, grid, None, None)
            with KindsOff(off), rec[s]:
                cols[s] = delays(bseries._china(Pd, cfg, grid, c_A, base), base, cfg, grid)["2030"]
            print(f"seed {seed} {s} median {np.median(cols[s]):.2f}", flush=True)
        frames.append(pd.DataFrame(cols))
    for s, (_, off) in A27B.items():
        r = rec[s]
        mx = {k: r.max_of(kinds=(k, "part_legal") if k == "part" else (k,)) for k in ("tool", "part", "service")}
        checks[s] = mx
        bad = [k for k in off if mx[k] != 0.0] + ([KEPT[s]] if s in KEPT and not mx[KEPT[s]] > 0.0 else [])
        if bad:
            raise SystemExit(f"cut check failed for {s}: {mx}")
    D = pd.concat(frames, ignore_index=True)
    D["synergy"] = D["all"] - (D["goods"] + D["parts_only"] + D["service_only"])
    D["synergy_k"] = D["all"] - (D["tools_k"] + D["parts_only"] + D["service_only"])
    D["goods_minus_tools_k"] = D["goods"] - D["tools_k"]
    unit = f"months behind China's no-new-controls path, end-2030 ({stock_tag()})"  # stockdef wording; 9 Dec: frontier-usable installed
    K = [dict(key=f"layers_{s}_2030", state=s, unit=unit, **quant(D[s])) for s in A27B]
    for k, u in (
        ("synergy", "months, per run: all - (goods + parts_only + service_only)"),
        ("synergy_k", "months, per run: all - (tools_k + parts_only + service_only)"),
        ("goods_minus_tools_k", "months, per run: goods - tools_k"),
    ):
        K.append(dict(key=f"layers_{k}_2030", state=k, unit=u, **quant(D[k]), share_runs_above_0=float(np.mean(D[k] > 0))))
    return D, pd.DataFrame(K), {}, {}


def run_rental(gb, cfg0, table, grid, lib, a, checks):
    """The rental counterfactual outside the package (D-RS-ARTFIG2-06)."""
    from model import bseries

    low = float(table.loc[LEAK_ROW, "value_low"])
    mi = gb._mi(lib, PKG)
    assert mi.c_A.get("reach:CHIPS_rented") == LEAK_ROW, mi.c_A.get("reach:CHIPS_rented")
    frames = []
    for seed in SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
        Pd = bseries.derived(P, cfg)
        base = bseries._china(Pd, cfg, grid, None, None)
        d = delays(bseries._china(Pd, cfg, grid, dict(mi.c_A), base), base, cfg, grid)
        check_qexport(a.qexport, f"{PKG}+retal_tc", seed, a.n, d, checks)
        cfg_l = dict(cfg, model=dict(cfg["model"], rented_rule="none"))
        P_l = dict(P, **{LEAK_ROW: np.full(a.n, low)})
        Pd_l = bseries.derived(P_l, cfg_l)
        assert np.all(np.asarray(Pd_l[LEAK_ROW]) == low)
        base_l = bseries._china(Pd_l, cfg_l, grid, None, None)
        d_l = delays(bseries._china(Pd_l, cfg_l, grid, dict(mi.c_A), base_l), base_l, cfg_l, grid)
        for y in STEPS:
            cols[f"delay_ndaa_{y}"], cols[f"rental_leaky_{y}"] = d[y], d_l[y]
        frames.append(pd.DataFrame(cols))
        print(f"seed {seed} pkg {np.median(d['2028']):.2f} leaky {np.median(d_l['2028']):.2f}", flush=True)
    D = pd.concat(frames, ignore_index=True)
    moved = float(np.max(np.abs(D["rental_leaky_2028"] - D["delay_ndaa_2028"])))
    checks["max_abs_leaky_minus_pkg_2028"] = moved
    if not moved > 0.0:
        raise SystemExit("check: the counterfactual equals the package in every run")
    lab = "counterfactual outside the package: 19 Nov rule off, statute rented reach at its low"
    K = []
    for y in STEPS:
        D[f"rental_leaky_minus_pkg_{y}"] = D[f"rental_leaky_{y}"] - D[f"delay_ndaa_{y}"]
        for k in (f"rental_leaky_{y}", f"rental_leaky_minus_pkg_{y}"):
            q = quant(D[k])
            K.append(
                dict(
                    key=k,
                    state="rental_leaky",
                    label=lab,
                    cls="named state (range only)",
                    date=f"end-{y}Q4",
                    unit=f"months behind China's no-new-controls path ({stock_tag()})" + (", per run vs the package" if "minus" in k else ""),
                    p05=q["p05"],
                    p95=q["p95"],
                    n=q["n"],
                )
            )
    return D, pd.DataFrame(K), {}, {"leak_row": LEAK_ROW, "leak_value": low, "rented_rule": "none"}


PARTS = {"a4mix": (run_a4mix, "D-RS-ARTFIG2-05"), "a27b": (run_a27b, "D-RS-ARTFIG2-05"), "rental": (run_rental, "D-RS-ARTFIG2-06")}


def main(argv=None):
    """Command line: run one part and write its outputs."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--part", choices=sorted(PARTS), required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--qexport", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    gb, cfg0, table, grid, lib = st.setup()
    fn, dec = PARTS[a.part]
    checks = {}
    D, K, extra, info = fn(gb, cfg0, table, grid, lib, a, checks)
    run_id = f"artfig2-{a.part} seeds 1-5 n {len(D)} (scripts {head}, model {a.build}, R0, China only)"
    K["n_draws_total"], K["run_id"] = len(D), run_id
    tag = a.part.upper()
    D.to_csv(out / f"{tag}_draws.csv", index=False)
    K.to_csv(out / f"{tag}_keys.csv", index=False)
    for nm, df in extra.items():
        df.to_csv(out / f"{nm}.csv", index=False)
    meta = {
        "part": a.part,
        "build": a.build,
        "git_head": head,
        "run_id": run_id,
        "n": len(D),
        "seeds": list(SEEDS),
        "decision": dec,
        "checks": checks,
        **info,
        "seconds": round(time.time() - t0),
    }
    (out / f"{tag}_meta.json").write_text(json.dumps(meta, indent=1, default=str))
    print(f"done {meta['seconds']}", flush=True)


if __name__ == "__main__":
    main()
