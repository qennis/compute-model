"""The responses (D-RS-A3-01..08) as library entries, and their reproduction gate.

Responses (library/responses/*.yaml) are combined with shocks by combo id (SPEC_v1 sections 1 and 3) instead of being baked into
scenario names (M-mix, M-full-fold, ...) or run as named model variants (idle_tools, no_stockpile, ...). This module:

  * `response_keys(lib)`, `policy_core(spec, lib)`: the China settings and model flags the response entries own, and a policy text
    with them removed (configs/toy.yaml's texts carry `realloc` in the text: M has realloc none, M-mix realloc mix);
  * `combine(lib, policy_cA, response_ids)`: a policy text plus response entries -> (c_A, cfg_model overrides), refusing two responses
    that set the same key differently (realloc_mix + realloc_full);
  * the gate (`python -m pipeline.validation.a3_responses`): today's scenario-name combos (old path: phase6's allied/retaliation names,
    model variants by name, phase2.ensemble drawing its own parameters) against the library combos (new path: policy text with the
    response keys stripped + response entries; parameters read from the shared draw index, draws/), on the same draws, every series
    of every pair compared bit for bit. Results: validation/results/a3_responses_repro.csv (one row per pair x series) and
    validation/results/a3_responses_months.csv (the combos' 4/8/16/28-quarter medians, new path).

The policy texts (M, M-fold) and the retaliations (TC, TCf) are the config's phase6 blocks, named here p6.<name>: stand-ins for
the policy and shock library ids, so this gate isolates the response layer. Import surface: library.*, draws.*, and the model's engines.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import draws
from library import Library, LibraryError, combo_id, load_library, to_model_inputs

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation/results"
RESP_DIRS = ("params_resp",)

# The response entries against today's named variants (configs/toy.yaml variants; "default" = the config as it is).
FLAG_GATE = {
    "idle_tools": "idle_tools",
    "idle_tools_net_ai": "idle_tools_net_ai",
    "service_local": "service_local",
    "buy_ahead": "default",  # the config default (D-HC-49); also the variants surge / pullforward, which equal it
    "buy_ahead_none": "no_stockpile",
    "demand_response": "default",  # the config default (block DR)
    "demand_response_none": "demand_response_off",
    "fleet_takeover": "fleet_takeover",  # the fleet-takeover variant (D-RS-E2-2), where its flag is in the config (D-RS-A3-09)
    "takeover_no_unlock": "takeover_no_unlock",  # the spec (D-RS-INT-TAKEOVER, D-RS-INT-A3-01)
    "resp_teardown_denial": "teardown_denial",  # D362 (D-RS-INT-A3-03)
}
REALLOC = {"none": "realloc_none", "mix": "realloc_mix", "floor": "realloc_floor", "full": "realloc_full"}
# phase6's headline pairs: (policy text with its fold, reallocation policy, retaliation) -> today's allied name
HOLD = ("M", "TC")
FOLD = ("M-fold", "TCf")


def today_name(text: str, pol: str) -> str:
    """phase6's allied name of a text under a policy: M + mix -> M-mix, M-fold + full -> M-full-fold."""
    if pol == "none":
        return text
    return f"M-{pol}" + text[1:]


def response_keys(lib: Library) -> tuple[set, set]:
    """(China setting keys, config model flags) that some response entry sets: a policy text does not carry them."""
    ca, fl = set(), set()
    for i in lib.ids(kind="response"):
        mi = to_model_inputs(lib.get(i))
        ca |= set(mi.c_A)
        fl |= set(mi.cfg_model)
    return ca, fl


def policy_core(spec: dict, lib: Library) -> dict:
    """A config text (resolved c_A) with the keys response entries own removed (realloc)."""
    ca, _ = response_keys(lib)
    return {k: v for k, v in spec.items() if k not in ca}


def combine(lib: Library, policy_cA: dict, response_ids) -> tuple[dict, dict]:
    """policy c_A + response entries -> (c_A, cfg_model). A key the policy already sets, or two responses set differently, is an
    error: a combo has one value per key."""
    c_A = dict(policy_cA)
    flags: dict = {}
    who: dict = {}
    errors = []
    for r in response_ids:
        e = lib.get(r)
        if e["kind"] != "response":
            errors.append(f"{r}: a {e['kind']}, not a response")
            continue
        if e["status"] != "example":
            errors.append(f"{r}: status {e['status']} (only example entries run)")
            continue
        mi = to_model_inputs(e)
        for k, v in mi.c_A.items():
            if k in c_A and (k in who or k in policy_cA) and c_A[k] != v:
                errors.append(f"{r}: {k}={v!r} clashes with {who.get(k, 'the policy')}'s {c_A[k]!r}")
            c_A[k], who[k] = v, r
        for k, v in mi.cfg_model.items():
            if k in flags and flags[k] != v:
                errors.append(f"{r}: model.{k}={v!r} clashes with {who[('m', k)]}'s {flags[k]!r}")
            flags[k], who[("m", k)] = v, r
    if errors:
        raise LibraryError(errors)
    return c_A, flags


# --- the gate -----------------------------------------------------------------------------------------------------------------


def _digest(x: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()[:16]


def _summ(stack_pair: dict) -> dict:
    """series -> (dtype, shape, sha), plus the arrays the months table reads (kept small)."""
    return {s: (str(x.dtype), x.shape, _digest(x)) for s, x in stack_pair.items()}


MONTHS = ("delay_china_installed", "delay_west_installed", "relative_installed", "relative_used_trend", "relative_used_flat")


def _months_rows(stack_pair, combo, slice_tag, path):
    rows = []
    for s in MONTHS:
        if s not in stack_pair:
            continue
        x = stack_pair[s]
        for k in (4, 8, 12, 16, 28):
            if k < x.shape[1]:
                v = x[:, k]
                rows.append(
                    dict(
                        path=path,
                        slice=slice_tag,
                        combo=combo,
                        series=s,
                        q_since_cut=k,
                        p05=np.quantile(v, 0.05),
                        p50=np.quantile(v, 0.5),
                        p95=np.quantile(v, 0.95),
                        mean=v.mean(),
                    )
                )
    return rows


def run_gate(slices=(("central", "defect"),), index_path=None, workers=3, flag_slices=(("central", "defect"),), only=None, on_old=None):
    """on_old(set, slice, variant, stack): called with today's-names stack of each set before it is dropped (D-RS-INT-A3-04: the
    canonical-run comparison reads it there instead of running today's names again)."""
    from model import bseries, phase2
    from model.core import apply_overrides, load_params, make_grid
    from model.p6out import slice_cfg
    from model.scenarios import variant_cfg

    os.environ.setdefault("MATCH_WORKERS", str(workers))
    cfg = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    # the table: params/, plus params_resp/ where it exists (the takeover and discrete-fade rows, read only under their flags;
    # rows are keyed by name, so they move no other row's draws: the D-RS-E2 off-proof, and this gate's default cells against D-RS-A3-08's)
    dirs = [ROOT / cfg["params_dir"]] + [ROOT / d for d in RESP_DIRS if (ROOT / d).is_dir()]
    table = apply_overrides(load_params(dirs if len(dirs) > 1 else dirs[0]), cfg.get("overrides"))
    grid = make_grid(cfg["horizon"])
    lib = load_library()
    pc = cfg["phase6"]
    allied, _retal, _ = phase2.specs(dict(cfg, phase2=pc))
    cores = {t: policy_core(allied[t], lib) for t in (HOLD[0], FOLD[0])}
    for t, core in cores.items():  # the stripped text and today's text differ only in the response key
        assert {k: v for k, v in allied[t].items() if k != "realloc"} == core, t

    n = cfg["stochastic"]["draws"]
    seed = cfg["stochastic"]["seed"]
    if index_path is None or not Path(index_path).exists():
        index_path = draws.build(index_path or (ROOT / "build/draws"), cfg, table=table)
    idx = draws.read(index_path, seeds=[seed])
    missing = [r for r in table.index if r not in idx.columns and r in set(phase2.ranged(table))]
    assert not missing, f"the draw index {index_path} lacks ranged rows of the table (build it with this table): {missing[:5]}"
    print(f"draw index {index_path}: {len(idx)} draws of seed {seed}; the gate reads i < {n}", flush=True)

    repro, months = [], []

    def one(tag, slice_tag, variant, resp_extra):
        """today's pairs under `variant` against the combos (policy core + realloc_* + resp_extra) on the index's draws."""
        base = slice_cfg(cfg, *slice_tag)
        old_pairs, new_pairs, new_allied, label = [], [], {}, {}
        for text, ret in (HOLD, FOLD):
            for pol, rid in REALLOC.items():
                resp = [rid, *resp_extra]
                c_A, flags = combine(lib, cores[text], resp)
                combo = combo_id(f"p6.{text}", f"p6.{ret}", *sorted(resp))
                old = (today_name(text, pol), ret)
                old_pairs.append(old)
                new_pairs.append((combo, ret))
                new_allied[combo] = c_A
                label[combo] = old
        c_old = variant_cfg(dict(base, phase2=dict(pc, report={"gate": old_pairs})), variant)
        model_new = dict(base["model"], **flags)
        c_new = dict(base, model=model_new, phase2=dict(pc, allied={**pc["allied"], **new_allied}, report={"gate": new_pairs}))
        t0 = time.time()
        params, X, st_old, _ = phase2.ensemble(table, c_old, grid)
        t1 = time.time()
        Xi = idx[list(params)].to_numpy()[:n]
        same_x = X.shape == Xi.shape and np.array_equal(X, Xi)
        if on_old is not None:
            on_old(tag, slice_tag, variant, st_old)
        old_d = {p: _summ(st_old[p]) for p in old_pairs}
        old_m = {p: {s: st_old[p][s] for s in MONTHS if s in st_old[p]} for p in old_pairs}
        del st_old
        st_new, _ = bseries.ensemble_stack(table, c_new, grid, params, Xi, new_pairs)
        t2 = time.time()
        print(f"[{tag} {slice_tag}] old {t1 - t0:.0f}s, new {t2 - t1:.0f}s; X identical: {same_x}", flush=True)
        for combo, ret in new_pairs:
            old = label[combo]
            dn = _summ(st_new[combo, ret])
            do = old_d[old]
            for s in sorted(set(do) | set(dn)):
                a, b = do.get(s), dn.get(s)
                eq = a is not None and b is not None and a == b
                mad = np.nan
                if s in old_m[old] and s in st_new[combo, ret]:
                    mad = float(np.nanmax(np.abs(old_m[old][s] - st_new[combo, ret][s]))) if old_m[old][s].size else 0.0
                repro.append(
                    dict(
                        set=tag,
                        slice=f"p-{slice_tag[0]}_op-{slice_tag[1]}",
                        variant_today=variant,
                        pair_today=f"{old[0]} / {old[1]}",
                        combo=combo,
                        series=s,
                        draws=n,
                        x_identical=same_x,
                        in_today=a is not None,
                        in_combo=b is not None,
                        bit_identical=eq,
                        max_abs_diff_months=mad,
                        sha_today=a[2] if a else "",
                        sha_combo=b[2] if b else "",
                    )
                )
            months.extend(_months_rows(st_new[combo, ret], combo, f"p-{slice_tag[0]}_op-{slice_tag[1]}", "combo"))
            months.extend(_months_rows(old_m[old], f"{old[0]} / {old[1]} [{variant}]", f"p-{slice_tag[0]}_op-{slice_tag[1]}", "today"))
        del st_new

    for sl in slices:
        if only in (None, "realloc"):
            one("realloc", sl, "default", [])
    vocab = set(cfg["model"])
    for sl in flag_slices:
        for resp, variant in FLAG_GATE.items():
            if lib.get(resp)["status"] != "example" or not set(to_model_inputs(lib.get(resp)).cfg_model) <= vocab:
                print(f"[{resp}] not run: {lib.get(resp)['status']} or its flags are not in this config", flush=True)
                continue
            if only in (None, "flags", resp):
                one(resp, sl, variant, [resp])
    return pd.DataFrame(repro), pd.DataFrame(months)


def main(argv=None):
    """Command line: run the responses' reproduction gate."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--index", default=None, help="draw_parameters.parquet (built there if missing; default build/draws/)")
    ap.add_argument("--all-slices", action="store_true", help="the realloc set at all six p x operating-point slices (else the lead)")
    ap.add_argument("--only", default=None, help="realloc | flags | one response id")
    ap.add_argument("--flag-all-slices", action="store_true", help="the flag responses at all six slices too (else the lead)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    cfg = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    sl = cfg["phase6"]["slices"]
    slices = [(p, op) for p in sl["p"] for op in sl["smic_op"]] if a.all_slices else [("central", "defect")]
    fsl = slices if a.flag_all_slices else [("central", "defect")]
    repro, months = run_gate(slices, a.index, a.workers, flag_slices=fsl, only=a.only)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sfx = f"_{a.only}" if a.only else ""
    repro.to_csv(out / f"a3_responses_repro{sfx}.csv", index=False)
    months.to_csv(out / f"a3_responses_months{sfx}.csv", index=False, float_format="%.6g")
    bad = repro[~repro.bit_identical]
    print(f"{len(repro)} series compared ({repro.combo.nunique()} combos x slices); not bit-identical: {len(bad)}")
    if len(bad):
        print(bad.groupby(["set", "series"]).max_abs_diff_months.max().to_string())
    return 0 if bad.empty else 1


if __name__ == "__main__":
    raise SystemExit(main())
