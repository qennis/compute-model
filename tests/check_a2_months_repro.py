"""Lane A2 months-model gate (D-RS-A2-02, D-RS-A2-04): the retal_* library entries against configs/toy.yaml and the canonical run.

  (1) input identity: to_model_inputs(entry).c_Z == phase2.specs(<block>)[1][<text>] for every config block that defines the text;
  (2) numbers at the canonical run's draws (p6-4199c1bd08bb, seed 1, 1,000 draws, phase6 lead slice p central / defect-limited):
      phase2.ensemble with the block's retaliation texts replaced by the library's c_Z, West delay on installed compute;
      (a) under the canonical run's config.yaml: west_delay5.csv (R2w, R2w6, R3, TC; every column) and headline_table5.csv's
          delay_west_installed quantiles for (M-fold, TCf), byte for byte;
      (b) under today's configs/toy.yaml: the library's arrays == the config's own texts' arrays, byte for byte; against the canonical
          table, reported (draws differing, largest difference);
  (3) the trigger evaluator: p=fold.prob, u=fold.u on the canonical draws (after core.derived) == p5_draw_info.csv's fold column.
usage: MATCH_WORKERS=3 PYTHONPATH=. .venv/bin/python tests/check_a2_months_repro.py --report validation/restructure/a2/MONTHS_REPRO.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CANON = os.environ.get("CANON", "runs/p6-4199c1bd08bb")  # integration: CANON=runs/p6-3a18d479370d (the canonical run)
SLICE = "slice_p-central_op-defect"
ENTRIES = {
    "retal_r0": "R0",
    "retal_r1": "R1",
    "retal_r2": "R2",
    "retal_r2w": "R2w",
    "retal_r2w6": "R2w6",
    "retal_r3": "R3",
    "retal_tc": "TC",
    "retal_tcf": "TCf",
    "retal_r4": "R4",
}
PAIRS = [("M", "R2w"), ("M", "R2w6"), ("M", "R3"), ("M", "TC"), ("M", "R4"), ("M-fold", "TCf")]


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def west_stack(cfg: dict, texts: dict | None):
    """(params, X, stack, info) of the phase6 lead slice over PAIRS; texts replaces the block's retaliation texts (c_Z by name)."""
    from model import p6out, phase2
    from model.core import apply_overrides, load_params, make_grid

    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    grid = make_grid(cfg["horizon"])
    c = p6out.slice_cfg(cfg, *p6out.LEAD)
    pc = dict(c["phase6"], report={"west": [list(p) for p in PAIRS]})
    if texts is not None:
        ret = dict(pc["retaliation"])
        for r, cz in texts.items():
            ret[r] = {"label": f"library {r}", **cz}  # no base: the library's c_Z is already resolved
        pc["retaliation"] = ret
    c = dict(c, phase2=pc)
    params, X, stack, info = phase2.ensemble(table, c, grid, keep=[f"delay_west_{phase2.HEAD}"])
    return table, params, X, {k: v[f"delay_west_{phase2.HEAD}"] for k, v in stack.items()}, info, c


def west5(stack, cfg) -> pd.DataFrame:
    """west_delay5.csv's rows (model/p5out.py section 6) from the stack."""
    from model import ties
    from model.p2out import _q

    t = ties.tol(cfg)
    rows = []
    for a, r in PAIRS[:5]:
        d = stack[a, r]
        rows.append(
            pd.DataFrame(
                dict(
                    retaliation=r,
                    **_q(d),
                    p99=np.quantile(d, 0.99, axis=0),
                    share_over_1_month=ties.gt(d, 1, t).mean(axis=0),
                    share_over_3_months=ties.gt(d, 3, t).mean(axis=0),
                )
            )
        )
    return pd.concat(rows, ignore_index=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    from econ.west_econ.entries import context
    from library import load_library, to_model_inputs
    from library.triggers import fires
    from model import phase2
    from model.core import derived, values

    lib = load_library(ctx=context())
    cur = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    can = yaml.safe_load(git_show(f"{CANON}/config.yaml"))
    rows = []

    def add(check, item, passed, detail):
        rows.append(dict(check=check, item=item, passed=passed, detail=detail))
        print(f"{'PASS' if passed else ('FAIL' if passed is False else 'INFO')}  {check:22s} {item:28s} {detail}", flush=True)

    # (1) input identity
    cz = {}
    for eid, r in ENTRIES.items():
        cz[r] = to_model_inputs(lib.get(eid)).c_Z
        blocks = [b for b in cur if b.startswith("phase") and r in (cur[b].get("retaliation") or {})]
        bad = [b for b in blocks if phase2.specs(dict(cur, phase2=cur[b]))[1][r] != cz[r]]
        add(
            "input_identity",
            f"{eid} ({r})",
            bool(blocks) and not bad,
            f"c_Z equal in {', '.join(b for b in blocks if b not in bad)}"
            + (f"; DIFFERENT in {bad}" if bad else "")
            + ("; no block defines it" if not blocks else ""),
        )
    lib_texts = {r: cz[r] for _, r in PAIRS}

    # (2a) the canonical config, library texts
    _, _, _, st_can, _, _ = west_stack(can, lib_texts)
    ref_txt = git_show(f"{CANON}/{SLICE}/west_delay5.csv").splitlines()
    ref5 = pd.read_csv(io.StringIO("\n".join(ref_txt)), float_precision="round_trip")
    new5 = west5(st_can, can)
    new_txt = new5.to_csv(index=False).splitlines()  # written as p5out writes it (to_csv, index=False)
    for r in ("R2w", "R2w6", "R3", "TC", "R4"):
        x = ref5[ref5.retaliation == r].drop(columns="retaliation").to_numpy()
        y = new5[new5.retaliation == r].drop(columns="retaliation").to_numpy()
        tx = [ln for ln in ref_txt if ln.startswith(r + ",")]
        ty = [ln for ln in new_txt if ln.startswith(r + ",")]
        add(
            "canonical_cfg",
            f"west_delay5 {r}",
            x.shape == y.shape and np.array_equal(x, y) and tx == ty,
            f"{x.size} cells equal as floats; {len(ty)} csv lines equal as text: {tx == ty}",
        )
    head = pd.read_csv(io.StringIO(git_show(f"{CANON}/{SLICE}/headline_table5.csv")), float_precision="round_trip")
    h = head[(head.allied == "M-fold") & (head.retaliation == "TCf") & (head.series == f"delay_west_{phase2.HEAD}")]
    q = np.quantile(st_can["M-fold", "TCf"], phase2.QS, axis=0)
    cols = [f"p{int(round(100 * x)):02d}" for x in phase2.QS]
    got = np.array([[q[j, k] for j in range(len(cols))] for k in h.q_since_cut])
    add(
        "canonical_cfg",
        "headline_table5 TCf west",
        len(h) > 0 and np.array_equal(h[cols].to_numpy(), got),
        f"{len(h)} rows x {cols}; max |diff| {np.abs(h[cols].to_numpy() - got).max() if len(h) else float('nan'):.3g}",
    )

    # (2b) today's config: library texts == the config's own texts; then against the canonical table
    _, _, _, st_lib, _, _ = west_stack(cur, lib_texts)
    table, params, X, st_cfg, info, c = west_stack(cur, None)
    for p in PAIRS:
        add("current_cfg", f"library == config {p[1]}", np.array_equal(st_lib[p], st_cfg[p]), f"{st_lib[p].shape} per-draw delay array")
    for p in PAIRS[:5]:
        d = np.abs(st_lib[p] - st_can[p])
        n = int((d.max(axis=1) > 0).sum())
        add(
            "current_vs_canonical",
            p[1],
            None,
            f"draws differing {n} of {len(d)}; max |diff| {d.max():.4g} months"
            + (
                (
                    "; cause: FIX-105 (D352) added hf to west.effective_shares after p6-4199c1bd08bb (D-RS-A2-02)"
                    if p[1] == "R3"
                    else "; config / model changes since p6-4199c1bd08bb (not attributed here; the library == config check above holds)"
                )
                if n
                else "; identical"
            ),
        )

    # (3) the trigger evaluator on the canonical draws
    from model import p6out
    from model.core import apply_overrides, load_params, sample, sampling_args

    tcan = apply_overrides(load_params(ROOT / can["params_dir"]), can.get("overrides"))
    ccan = p6out.slice_cfg(can, *p6out.LEAD)
    nm, Xc = sample(tcan, can["stochastic"]["draws"], can["stochastic"]["seed"], *sampling_args(ccan))
    P = {"fold.u": [], "fold.prob": []}
    for x in Xc:
        p = derived(values(tcan, dict(zip(nm, x))), ccan)
        P["fold.u"].append(p["fold.u"])
        P["fold.prob"].append(p["fold.prob"])
    P = {k: np.array(v) for k, v in P.items()}
    f = fires({"entry": "retal_tcf", "when": "p=fold.prob", "u": "fold.u"}, P)
    di = pd.read_csv(io.StringIO(git_show(f"{CANON}/{SLICE}/p5_draw_info.csv")), float_precision="round_trip")
    add(
        "trigger_evaluator",
        "p=fold.prob u=fold.u",
        np.array_equal(f, di["fold"].to_numpy(bool)),
        f"{int(f.sum())} of {len(f)} draws fire; canonical info.fold {int(di['fold'].sum())}",
    )

    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    with open(a.report, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["check", "item", "passed", "detail"])
        w.writeheader()
        w.writerows(rows)
    nfail = sum(r["passed"] is False for r in rows)
    print(f"{len(rows)} checks, {nfail} failed")
    return 1 if nfail else 0


if __name__ == "__main__":
    raise SystemExit(main())
