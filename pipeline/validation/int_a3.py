"""Integration A3 (D-RS-INT-A3-01..04): the takeover spec takeover_no_unlock, the takeover diagnostics, the lithowar Aishengna
cells as library combos, and the off-proof of the new mode.

Subcommands (each writes validation/restructure/int_a3/<name>.csv, plus a per-draw parquet where noted):

  takeover   takeover_no_unlock (model.takeover_legs no_unlock: D-RS-INT-TAKEOVER-ALPHA and -GATE) beside the default and the D-RS-E2 product
             form (takeover_norealloc) on the lead slice, M / M-mix / M-floor / M-full x TC, the 10,000 draws of the shared index
             (SPEC_v1 section 2: seeds 1..5 x 2,000; draw (s, i) is draw i of a run with stochastic.seed s, draws/index.py).
             Series relative_installed (the grid's delay_installed, relative), delay_china_installed, relative_used_trend/_flat.
  diag       the diagnostics (validation only, never the grid; D-RS-INT-TAKEOVER item 3): the takeover under the stronger-of join
             (D-RS-E2-3) with the unlocked policy drawn / mix / full / floor, the unlock only (takeover_legs unlock), the D-RS-E2 product
             form without the unlock and the spec, on the lead slice M / M-mix / M-floor / M-full x TC, 1,000 draws (seed 1).
  lithowar   items_lithowar.json's cells as library combos: policy match_ndaa6040_text (ndaa_text_measures + measures []),
             scenario.cut_start_q = 2 and nonfab.rented.rule_prob = 1 (the items' overrides), realloc_none / _mix / _full x R0,
             series delay_china_installed, with the responses resp_aishengna_f/_s, resp_teardown_denial_f/_s, resp_service_local_f/_s
             and the default (no response; -f: the policy's C-B-fast, -s: C-B-slow), 10,000 index draws. --check N: the same cells
             by today's names (the items' variant layering) on N draws of seed 1, bit for bit against the library path.
  offproof   the new mode off: every chain pair of the lead slice (phase8b chain_pairs) under the default, and M / M-mix / M-floor /
             M-full x TC under the D-RS-E2 takeover variants (fleet_takeover, takeover_unlock_only, takeover_norealloc), on this tree and on an
             export of the tree before (--ref; `git archive <ref> model configs params params_resp draws library | tar -x -C DIR`), bit for
             bit, params/ + params_resp/.

Medians and 5-95% are per draw; paired changes are per-draw differences from the default on the same draws (median and 5-95%).
Results seen: yes (variant tables; D-RS-INT-TAKEOVER item 4's labels travel with every takeover cell).

Usage: python -m pipeline.validation.int_a3 {takeover,diag,lithowar,offproof} [--draws N] [--seeds 1,2,3,4,5] [--workers 1]
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import pickle
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from pipeline.paths import comms_dir

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "int_a3"
DIRS = ("params", "params_resp")
PAIRS_TC = [["M", "TC"], ["M-mix", "TC"], ["M-floor", "TC"], ["M-full", "TC"]]
SERIES = ("relative_installed", "delay_china_installed", "relative_used_trend", "relative_used_flat")
QS = (8, 16, 24)
LABEL_TK = "variant, default off, results seen; one pseudonymous expert, grade C, internal use; conditional on a takeover; its probability is not estimated"
ITEMS = comms_dir() / "to_mini" / "items_lithowar.json"


def git_sha(root: Path = ROOT) -> str:
    """The short commit id of HEAD."""
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def load(dirs=DIRS):
    """The toy config, the params table from the given folders, and the time grid."""
    from model.core import apply_overrides, load_params, make_grid

    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    table = apply_overrides(load_params([ROOT / d for d in dirs]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def lead(cfg: dict, pairs, draws: int, seed: int, workers: int, block: str | None = None, allied_extra=None) -> dict:
    """The lead slice's config for the given pairs, draws and seed."""
    from model.p6out import LEAD, slice_cfg

    blk = dict(cfg[block or cfg["phase8b"]["block"]])
    if allied_extra:
        blk["allied"] = {**blk["allied"], **allied_extra}
    return slice_cfg(
        dict(
            cfg,
            phase2=dict(blk, report={"x": [list(p) for p in pairs]}),
            stochastic=dict(cfg["stochastic"], draws=draws, seed=seed),
            morris=dict(cfg["morris"], workers=workers),
        ),
        *LEAD,
    )


def stack_for(table, c, grid, keep) -> dict:
    """The ensemble's stacked series for config c, as arrays."""
    from model import phase2

    _, _, st, _ = phase2.ensemble(table, c, grid, keep=list(keep))
    return {pair: {s: np.asarray(x) for s, x in ser.items()} for pair, ser in st.items()}


def seeds_stack(table, cfg_fn, grid, seeds, n, keep) -> dict:
    """The stack over the index's draws: seed by seed (draws 0..n-1 of stochastic.seed s), concatenated seed-major."""
    parts = [stack_for(table, cfg_fn(s, n), grid, keep) for s in seeds]
    return {pair: {s: np.concatenate([p[pair][s] for p in parts]) for s in parts[0][pair]} for pair in parts[0]}


def summ(x: np.ndarray, d: np.ndarray | None) -> dict:
    """Quantiles, mean and threshold shares of x, and paired differences from d when given."""
    out = dict(
        p05=float(np.quantile(x, 0.05)),
        p50=float(np.median(x)),
        p95=float(np.quantile(x, 0.95)),
        mean=float(x.mean()),
        share_over_1m=float((x > 1).mean()),
        share_over_3m=float((x > 3).mean()),
        draws=len(x),
    )
    if d is not None:
        df = x - d
        out.update(
            paired_p05=float(np.quantile(df, 0.05)),
            paired_p50=float(np.median(df)),
            paired_p95=float(np.quantile(df, 0.95)),
            paired_mean=float(df.mean()),
            draws_changed=int((df != 0).sum()),
        )
    return out


def variant_runs(variants: dict, seeds, n, workers, pairs=PAIRS_TC, keep=SERIES) -> dict:
    """Run each variant's flags over the seeds and draws."""
    cfg, table, grid = load()
    res = {}
    for v, flags in variants.items():
        t0 = time.time()

        def cfg_fn(s, n_, flags=flags):
            c = lead(copy.deepcopy(cfg), pairs, n_, s, workers)
            return dict(c, model=dict(c["model"], **flags))

        res[v] = seeds_stack(table, cfg_fn, grid, seeds, n, keep)
        x = res[v][("M", "TC")]["relative_installed"][:, 16]
        print(f"{v}: M/TC relative_installed q16 p50 {np.median(x):.3f} ({len(x)} draws, {time.time() - t0:.0f} s)", flush=True)
    return res


def variant_table(res: dict, what: dict, name: str, ref="default", label=LABEL_TK) -> pd.DataFrame:
    """The variant runs' summary table at each reported quarter, written to the output folder."""
    rows, per = [], []
    for v, st in res.items():
        for (a, r), ser in st.items():
            for s, x in ser.items():
                for q in QS:
                    d = res[ref][(a, r)][s][:, q] if ref in res else None
                    rows.append(dict(variant=v, what=what[v], pair=f"{a} / {r}", series=s, q_since_cut=q, **summ(x[:, q], d), git=git_sha(), label=label))
                if s == "relative_installed":
                    per.append(pd.DataFrame({"variant": v, "pair": f"{a} / {r}", "series": s, "draw": np.arange(len(x)), "q16": x[:, 16]}))
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    pd.concat(per).to_parquet(OUT / f"{name}_draws.parquet", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 200):
        print(
            t[(t.series == "relative_installed") & (t.q_since_cut == 16)][
                ["variant", "pair", "p05", "p50", "p95", "paired_p50", "paired_p05", "paired_p95", "draws"]
            ].to_string(index=False)
        )
    return t


TK_WHAT = {
    "default": "the canonical model (fleet_takeover off)",
    "takeover_no_unlock": "the spec: cover + reverse-engineered parts; GATE (combo's policy and floor stand) and ALPHA (max, not product)",
    "takeover_norealloc": "E2's form of the same legs (takeover_realloc none; alpha x re-engineered share as a product)",
    "takeover": "diagnostic: the takeover, stronger-of join (D-RS-E2-3), unlocked policy drawn (realloc.intensity)",
    "takeover_unlock_only": "diagnostic: the unlock only (no cover, no reverse engineering), unlocked policy drawn",
    "takeover_mix": "diagnostic: the takeover, unlocked policy mix",
    "takeover_full": "diagnostic: the takeover, unlocked policy full",
    "takeover_floor": "diagnostic: the takeover, unlocked policy floor (realloc.rest_floor)",
}
TK_FLAGS = {
    "default": {},
    "takeover_no_unlock": {"fleet_takeover": True, "takeover_legs": "no_unlock"},
    "takeover_norealloc": {"fleet_takeover": True, "takeover_realloc": "none"},
    "takeover": {"fleet_takeover": True},
    "takeover_unlock_only": {"fleet_takeover": True, "takeover_legs": "unlock"},
    "takeover_mix": {"fleet_takeover": True, "takeover_realloc": "mix"},
    "takeover_full": {"fleet_takeover": True, "takeover_realloc": "full"},
    "takeover_floor": {"fleet_takeover": True, "takeover_realloc": "floor"},
}


def cmd_takeover(a):
    """The takeover_no_unlock table."""
    vs = ["default", "takeover_no_unlock", "takeover_norealloc"]
    res = variant_runs({v: TK_FLAGS[v] for v in vs}, a.seeds, a.draws, a.workers)
    variant_table(res, TK_WHAT, f"takeover_no_unlock_{len(a.seeds) * a.draws}")


def cmd_diag(a):
    """The takeover diagnostics table (validation only)."""
    res = variant_runs(TK_FLAGS, a.seeds, a.draws, a.workers)
    variant_table(
        res,
        TK_WHAT,
        f"takeover_diagnostics_{len(a.seeds) * a.draws}",
        label="diagnostic (validation only, never a grid cell; D-RS-INT-TAKEOVER item 3); " + LABEL_TK,
    )


# --- lithowar ------------------------------------------------------------------------------------------------------------------

LW_RESP = {
    "default_f": None,
    "default_s": None,
    "aish_f": "resp_aishengna_f",
    "aish_s": "resp_aishengna_s",
    "tdn_f": "resp_teardown_denial_f",
    "tdn_s": "resp_teardown_denial_s",
    "sloc_f": "resp_service_local_f",
    "sloc_s": "resp_service_local_s",
}
LW_POLICY = "match_ndaa6040_text"
REALLOC = {"M": "realloc_none", "M-mix": "realloc_mix", "M-full": "realloc_full"}
SLOW = {"cert_scenario": {"NL": "C-B-slow", "JP": "C-B-slow", "rest": "as_NL"}}


def lw_items() -> dict:
    """The lithowar items by name."""
    d = json.loads(ITEMS.read_text())
    return {it["name"]: it for it in d["items"]}


def lw_table(table, items):
    """The items' overrides (scenario.cut_start_q 2, nonfab.rented.rule_prob 1: the same in every lithowar item) on the table."""
    from model.core import apply_overrides

    ov = {json.dumps(it["overrides"], sort_keys=True) for it in items.values()}
    assert len(ov) == 1, ov
    return apply_overrides(table, json.loads(ov.pop())), json.loads(json.dumps(next(iter(items.values()))["overrides"]))


def lw_library_cfgs(cfg, lib):
    """{cell: (cfg_model overrides, {combo name: c_A})}: policy + realloc_* (+ the response) by library.to_model_inputs."""
    from library import to_model_inputs
    from pipeline.validation.a3_responses import combine

    pol = to_model_inputs(lib.get(LW_POLICY))
    out = {}
    for cell, resp in LW_RESP.items():
        allied, flags = {}, {}
        for name, rid in REALLOC.items():
            c_A, fl = combine(lib, pol.c_A, [rid] + ([resp] if resp else []))
            allied[name] = c_A
            flags = fl
        model = dict(pol.cfg_model)
        if cell == "default_s":
            model.update(SLOW)
        model.update(flags)  # a response's cert reading replaces the policy text's (D-RS-INT-A3-03)
        out[cell] = (model, allied)
    return out


def cmd_lithowar(a):
    """The lithowar runs."""
    from library import load_library

    cfg, table0, grid = load(("params",))
    items = lw_items()
    table, ov = lw_table(table0, items)
    lib = load_library()
    cells = lw_library_cfgs(cfg, lib)
    pairs = [[n, "R0"] for n in REALLOC]
    keep = ("delay_china_installed",)
    res = {}
    for cell, (model, allied) in cells.items():
        t0 = time.time()

        def cfg_fn(s, n_, model=model, allied=allied):
            c = lead(copy.deepcopy(cfg), pairs, n_, s, a.workers)
            ph = dict(c["phase2"], allied={**c["phase2"]["allied"], **allied})
            return dict(c, model=dict(c["model"], **model), phase2=ph)

        res[cell] = seeds_stack(table, cfg_fn, grid, a.seeds, a.draws, keep)
        print(f"{cell}: M q16 p50 {np.median(res[cell][('M', 'R0')]['delay_china_installed'][:, 16]):.3f} ({time.time() - t0:.0f} s)", flush=True)
    rows, per = [], []
    for cell, st in res.items():
        ref = "default_" + cell[-1]
        for (n, r), ser in st.items():
            x = ser["delay_china_installed"]
            for q in (8, 12, 16, 24):
                rows.append(
                    dict(
                        cell=cell,
                        response=LW_RESP[cell] or "(none: the policy alone)",
                        policy=LW_POLICY,
                        combo="+".join([LW_POLICY, REALLOC[n]] + ([LW_RESP[cell]] if LW_RESP[cell] else [])),
                        lithowar_pair=f"{n} / {r}",
                        series="delay_china_installed",
                        q_since_cut=q,
                        **summ(x[:, q], res[ref][(n, r)]["delay_china_installed"][:, q]),
                        overrides=json.dumps(ov, sort_keys=True),
                        git=git_sha(),
                    )
                )
            per.append(pd.DataFrame({"cell": cell, "pair": f"{n} / {r}", "draw": np.arange(len(x)), "q16": x[:, 16]}))
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.DataFrame(rows)
    nm = f"lithowar_aishengna_{len(a.seeds) * a.draws}"
    t.to_csv(OUT / f"{nm}.csv", index=False, float_format="%.6g")
    pd.concat(per).to_parquet(OUT / f"{nm}_draws.parquet", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 200):
        print(t[t.q_since_cut == 16][["cell", "lithowar_pair", "p05", "p50", "p95", "paired_p50", "paired_p05", "paired_p95"]].to_string(index=False))


def cmd_lithowar_check(a):
    """Today's-names path of the six items (variant + variants_also layered on the model block; the pairs' names from the phase
    block; the items' overrides) against the library path on the same draws (seed 1, a.draws), every pair, bit for bit."""
    from library import load_library

    cfg, table0, grid = load(("params",))
    items = lw_items()
    table, _ = lw_table(table0, items)
    lib = load_library()
    cells = lw_library_cfgs(cfg, lib)
    pairs = [[n, "R0"] for n in REALLOC]
    rows = []
    for name, it in items.items():
        model_old = dict(cfg["variants"][it["variant"]])
        for extra in it["variants_also"]:
            model_old.update(extra)
        c = lead(copy.deepcopy(cfg), it["pairs"], a.draws, 1, a.workers)
        old = stack_for(table, dict(c, model=dict(c["model"], **model_old)), grid, it["series"])
        model, allied = cells[name]
        c2 = lead(copy.deepcopy(cfg), pairs, a.draws, 1, a.workers)
        new = stack_for(
            table, dict(c2, model=dict(c2["model"], **model), phase2=dict(c2["phase2"], allied={**c2["phase2"]["allied"], **allied})), grid, it["series"]
        )
        for n, r in it["pairs"]:
            for s in it["series"]:
                x, y = old[(n, r)][s], new[(n, r)][s]
                rows.append(
                    dict(
                        item=name,
                        pair=f"{n} / {r}",
                        series=s,
                        draws=len(x),
                        bit_for_bit=bool(np.array_equal(x, y)),
                        max_abs_diff=float(np.abs(x - y).max()),
                        p50_q16=float(np.median(y[:, 16])),
                        git=git_sha(),
                    )
                )
        print(name, [r["bit_for_bit"] for r in rows[-3:]], flush=True)
    t = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT / f"lithowar_names_vs_library_s1_{a.draws}.csv", index=False)
    print(t.to_string(index=False))


# --- off-proof -----------------------------------------------------------------------------------------------------------------

_HEAD_CODE = r"""
import sys, pickle, copy, yaml, numpy as np
R = sys.argv[1]; sys.path.insert(0, R)
from pathlib import Path
from model.core import apply_overrides, load_params, make_grid
from model import phase2
from model.p6out import LEAD, slice_cfg
jobs = pickle.load(open(sys.argv[2], 'rb'))
R = Path(R); cfg = yaml.safe_load(open(R / 'configs/toy.yaml'))
table = apply_overrides(load_params([R / 'params', R / 'params_resp']), cfg.get('overrides')); grid = make_grid(cfg['horizon'])
out = {}
for tag, flags, pairs, draws in jobs:
    c = slice_cfg(dict(cfg, phase2=dict(cfg[cfg['phase8b']['block']], report={'x': pairs}), stochastic=dict(cfg['stochastic'], draws=draws),
                       morris=dict(cfg['morris'], workers=int(sys.argv[4]))), *LEAD)
    c = dict(c, model=dict(c['model'], **flags))
    _, _, st, _ = phase2.ensemble(table, c, grid)
    out[tag] = {(a, r, s): np.asarray(x) for (a, r), ser in st.items() for s, x in ser.items()}
pickle.dump(out, open(sys.argv[3], 'wb'))
"""


def proof_jobs(cfg, draws):
    """The off-proof jobs: the default chain pairs and the takeover variants."""
    chain = [list(x) for x in cfg["phase8b"]["chain_pairs"]]
    return [("default (chain pairs)", {}, chain, draws)] + [
        (v, TK_FLAGS[v], PAIRS_TC, draws) for v in ("takeover", "takeover_unlock_only", "takeover_norealloc")
    ]


def cmd_offproof(a):
    """The off-proof: the same jobs on this tree and on an exported earlier tree."""
    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    jobs = proof_jobs(cfg, a.draws)
    OUT.mkdir(parents=True, exist_ok=True)
    jf = OUT / "_proof_jobs.pkl"
    pickle.dump(jobs, open(jf, "wb"))
    res = {}
    for root, tag in ((ROOT, "this tree"), (Path(a.head), a.ref)):
        tmp = OUT / f"_proof_{'new' if root == ROOT else 'head'}.pkl"
        if not tmp.exists():
            subprocess.run([sys.executable, "-c", _HEAD_CODE, str(root), str(jf), str(tmp), str(a.workers)], cwd=root, check=True)
        res[tag] = pickle.load(open(tmp, "rb"))
        print(f"{tag}: done", flush=True)
    jf.unlink()
    for f in OUT.glob("_proof_*.pkl"):
        f.unlink()
    rows = []
    new, head = res["this tree"], res[a.ref]
    for tag, _, pairs, _ in jobs:
        keys = sorted(set(new[tag]) | set(head[tag]))
        same = [
            k
            for k in keys
            if k in new[tag]
            and k in head[tag]
            and new[tag][k].shape == head[tag][k].shape
            and hashlib.sha256(np.ascontiguousarray(new[tag][k]).tobytes()).digest() == hashlib.sha256(np.ascontiguousarray(head[tag][k]).tobytes()).digest()
        ]
        rows.append(
            dict(
                run=tag,
                flags=json.dumps(TK_FLAGS.get(tag, {})),
                pairs=len(pairs),
                series=len(keys),
                bytes_identical=len(same),
                draws=a.draws,
                this_tree=git_sha(),
                reference=a.ref,
                verdict="byte-identical" if len(same) == len(keys) else "DIFFERS",
            )
        )
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "offproof.csv", index=False)
    print(t.to_string(index=False))
    if (t.verdict != "byte-identical").any():
        raise SystemExit("off-proof failed")


def main(argv=None):
    """Command line: takeover, diag, lithowar, lithowar_check or offproof."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["takeover", "diag", "lithowar", "lithowar_check", "offproof"])
    ap.add_argument("--draws", type=int, default=None)
    ap.add_argument("--seeds", default=None)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--head", default=None, help="offproof: the exported tree before")
    ap.add_argument("--ref", default="restructure/integration 62f36498")
    a = ap.parse_args(argv)
    big = a.cmd in ("takeover", "lithowar")
    a.draws = a.draws or (2000 if big else 1000)
    a.seeds = [int(s) for s in (a.seeds or ("1,2,3,4,5" if big else "1")).split(",")]
    os.environ.setdefault("MATCH_WORKERS", str(a.workers))
    {"takeover": cmd_takeover, "diag": cmd_diag, "lithowar": cmd_lithowar, "lithowar_check": cmd_lithowar_check, "offproof": cmd_offproof}[a.cmd](a)


if __name__ == "__main__":
    main()
