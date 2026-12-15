"""The discrete fade and the fleet takeover (D-RS-E2-1..3): the 16-quarter months under the discrete fade form and the fleet takeover
response, beside the default, on the same draws; and the proof that both flags off leave the model's outputs byte-identical.

Variants (each a model-config setting on a deep copy of configs/toy.yaml; D-RS-E2-1, D-RS-E2-2):
    default            the canonical model as E2 ran it (fade_form continuous, fleet_takeover false). Every arm is pinned to
                       fade_form continuous unless it sets fade_form (D-RS-FADE-07: reach is the config's default since; the
                       committed results were computed on continuous)
    discrete           model.fade_form discrete: PM in-house, stockouts and hard-downs, no drift
    takeover           model.fleet_takeover true: service_local high, reallocation unlocked (takeover_realloc drawn), parts leak rising
    both               discrete and takeover together
  and, to take the takeover apart (sensitivities, not headline settings):
    takeover_norealloc        takeover with nothing unlocked (takeover_realloc none): the cover and parts legs only
    takeover_unlock_only      takeover's unlock only (takeover_legs unlock: no local cover, no reverse engineering)
    both_norealloc            discrete + takeover_norealloc
    takeover_mix / takeover_full   the unlocked policy at mix / full instead of drawn

The headline cell: the lead slice (p central, SMIC defect-limited; model.p6out LEAD), allied scenario M with retaliation TC (US holds,
no reprioritisation), relative delay in installed compute at 16 quarters after the cut (`relative_installed`, the grid's
delay_installed), and beside it compute in use (`relative_used_trend`, `relative_used_flat`); also M-mix, M-floor and M-full (the scenario's
own reallocation; under the takeover each draw takes the stronger of it and the unlocked policy, D-RS-E2-3). Draws 0..n-1 of the canonical stream (seed 1), morris workers 1, the
parameter table params/ + params_resp/ for every variant (rows are keyed by name, so adding params_resp/ moves no other row's draws;
`--proof` checks it). Per variant: median, 5% and 95% per draw, P(> 3), and paired on the same draws the median of the per-draw
differences from default with a paired bootstrap 95% interval (1,000 resamples, seed 0).

--proof DIR: the off-proof. Runs the default on this tree twice (table params/ only, and params/ + params_resp/) and compares every
series of every reported pair of the lead slice's chain (phase 8b chain_pairs) with the same run of the tree at DIR (an export of
a commit before the D-RS-E2 code, named by --ref: `git archive <sha> model configs params | tar -x -C DIR`), bit for bit; writes the comparison.

--diagnostics: the takeover's timing on scenario M and the discrete loss at the rows' centrals (validation/results/e2_diagnostics.csv).

Writes validation/results/e2_fade_takeover.csv (+ _draws.parquet, the per-draw values) and, with --proof,
validation/results/e2_off_proof.csv. Results seen: yes (a variant table, not a default).

Usage: python -m pipeline.validation.e2_fade_takeover [--draws 1000] [--variants default,discrete,...] [--proof DIR]
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "results" / "e2_fade_takeover.csv"
PROOF = ROOT / "validation" / "results" / "e2_off_proof.csv"
LABEL = "variant table (results seen); lane E2, D-RS-E2-1/2"
VARIANTS: dict[str, tuple[dict, str]] = {
    "default": ({}, "the canonical model: fade_form continuous, no takeover"),  # continuous pinned in variant_cfg (D-RS-FADE-07)
    "discrete": ({"fade_form": "discrete"}, "fade_form discrete: PM in-house; spare stockouts after the runway, hard-downs, a later cliff"),
    "takeover": ({"fleet_takeover": True}, "fleet_takeover: local cover high, reallocation unlocked (realloc.intensity drawn), parts leak rising"),
    "both": ({"fade_form": "discrete", "fleet_takeover": True}, "discrete and fleet_takeover together"),
    "takeover_norealloc": ({"fleet_takeover": True, "takeover_realloc": "none"}, "takeover's cover and parts legs only (nothing unlocked)"),
    "takeover_unlock_only": ({"fleet_takeover": True, "takeover_legs": "unlock"}, "takeover's unlock only (no cover, no reverse engineering)"),
    "both_norealloc": ({"fade_form": "discrete", "fleet_takeover": True, "takeover_realloc": "none"}, "discrete + takeover's cover and parts legs only"),
    "takeover_mix": ({"fleet_takeover": True, "takeover_realloc": "mix"}, "fleet_takeover, the unlocked policy mix"),
    "takeover_full": ({"fleet_takeover": True, "takeover_realloc": "full"}, "fleet_takeover, the unlocked policy full"),
}
PAIRS = [["M", "TC"], ["M-mix", "TC"], ["M-floor", "TC"], ["M-full", "TC"]]
SERIES = ("relative_installed", "relative_used_trend", "relative_used_flat")
Q = 16


def load(root: Path, dirs: tuple[str, ...]):
    """configs/toy.yaml, the parameter table from `dirs` and the grid, from the model package under `root`."""
    from model.core import load_params, make_grid

    cfg = yaml.safe_load(open(root / "configs" / "toy.yaml"))
    return cfg, load_params([root / d for d in dirs]), make_grid(cfg["horizon"])


def lead_cfg(cfg: dict, draws: int, pairs) -> dict:
    """The lead slice's ensemble config with the given report pairs, draws, workers 1 (sb_decomposition's construction)."""
    from model.p6out import LEAD, slice_cfg

    return slice_cfg(
        dict(
            cfg,
            phase2=dict(cfg[cfg["phase8b"]["block"]], report={"chain": pairs}),
            stochastic=dict(cfg["stochastic"], draws=draws),
            morris=dict(cfg["morris"], workers=1),
        ),
        *LEAD,
    )


def variant_cfg(cfg: dict, v: str, draws: int, pairs=PAIRS) -> dict:
    """The lead config for one fade/takeover variant."""
    c = lead_cfg(copy.deepcopy(cfg), draws, pairs)
    return dict(c, model=dict(c["model"], **{"fade_form": "continuous", **VARIANTS[v][0]}))  # D-RS-FADE-07: the D-RS-E2 arms on the continuous form


def run(table, cfg, grid, v: str, draws: int, pairs=PAIRS) -> dict:
    """Run one variant and return its stacked series."""
    from model import phase2

    _, _, stack, _ = phase2.ensemble(table, variant_cfg(cfg, v, draws, pairs), grid)
    return stack


def summary(x: np.ndarray, d: np.ndarray, reps: int = 1000, seed: int = 0) -> dict:
    """Quantiles of x and a bootstrap interval for its median difference from the default d."""
    rng = np.random.default_rng(seed)
    diff = x - d
    boot = np.array([np.median(diff[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(reps))])
    return dict(
        median=float(np.median(x)),
        p05=float(np.quantile(x, 0.05)),
        p95=float(np.quantile(x, 0.95)),
        mean=float(x.mean()),
        p_gt1=float((x > 1).mean()),
        p_gt3=float((x > 3).mean()),
        paired_median_change=float(np.median(diff)),
        paired_median_change_lo=float(np.quantile(boot, 0.025)),
        paired_median_change_hi=float(np.quantile(boot, 0.975)),
        diff_p05=float(np.quantile(diff, 0.05)),
        diff_p95=float(np.quantile(diff, 0.95)),
        n_draws=len(x),
    )


def git_sha() -> str:
    """The short commit id of HEAD."""
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def months(draws: int, variants) -> None:
    """Run each variant and write the 16-quarter months table."""
    cfg, table, grid = load(ROOT, ("params", "params_resp"))
    vals = {}
    for v in variants:
        t0 = time.time()
        st = run(table, cfg, grid, v, draws)
        vals[v] = {(a, r, s): np.asarray(st[a, r][s][:, Q], dtype=float) for a, r in PAIRS for s in SERIES}
        print(f"{v}: M/TC relative_installed@16 median {np.median(vals[v]['M', 'TC', 'relative_installed']):.3f} ({time.time() - t0:.0f} s)", flush=True)
    rows, per = [], []
    sha = git_sha()
    for v in variants:
        for (a, r, s), x in vals[v].items():
            d = vals["default"][a, r, s] if "default" in vals else x
            rows.append(dict(variant=v, what=VARIANTS[v][1], allied=a, retaliation=r, series=s, q_since_cut=Q, **summary(x, d), git=sha, status=LABEL))
            per.append(pd.DataFrame(dict(variant=v, allied=a, retaliation=r, series=s, draw=np.arange(len(x)), value=x)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False, float_format="%.4f")
    pd.concat(per).to_parquet(OUT.with_name("e2_fade_takeover_draws.parquet"), index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(
            out[out.series == "relative_installed"][
                ["variant", "allied", "median", "p05", "p95", "p_gt3", "paired_median_change", "paired_median_change_lo", "paired_median_change_hi"]
            ].to_string(index=False)
        )


def diagnostics(draws: int) -> None:
    """The takeover's timing on scenario M (share of draws it fires in; quarters from the cut's start to it, the litho group's service
    cut) and the discrete loss at the rows' centrals by quarters since the cut (scanner and process; without and with full reverse
    engineering): validation/results/e2_diagnostics.csv."""
    from model import batch, bchina, cert, phase2
    from model.china import active, with_measures
    from model.core import apply_overrides, sample, sampling_args, values

    cfg, table, grid = load(ROOT, ("params", "params_resp"))
    table = apply_overrides(table, cfg.get("overrides"))
    c = variant_cfg(cfg, "takeover", draws, [["M", "TC"]])
    names, X = sample(table, draws, c["stochastic"]["seed"], *sampling_args(c))
    p, N = bchina._columns(batch.values_batch(table, names, X))
    p = bchina._derived(p, c)
    c_A = cert.apply(dict(with_measures(phase2.specs(c)[0]["M"], c)), c)
    ca = active(c)
    tk = bchina._groups(p, ca, grid, bchina._Cuts(p, ca, grid, c_A, N), c_A, N, None)[ca["china"]["litho_group"]]["takeover"]
    off = tk["off"][:, 0][tk["fired"]]
    rows = [dict(item="takeover fires (scenario M, lead slice)", value=float(tk["fired"].mean()), unit="share of draws", draws=draws)]
    rows += [
        dict(item=f"takeover, quarters after the cut's start, p{int(q * 100):02d}", value=float(np.quantile(off, q)), unit="quarters", draws=draws)
        for q in (0.05, 0.5, 0.95)
    ]
    pc = {k: np.array([[float(v)]]) for k, v in values(table).items() if isinstance(v, (int, float))}
    T, b = grid.n, np.zeros(1, dtype=int)
    full = dict(re_spares=np.ones((1, T)), re_optics=np.ones((1, T)))
    for cls, table_ in (("scanner", "scanner_q1"), ("process", "etch")):
        for label, tk_ in (("no reverse engineering", None), ("full reverse engineering", full)):
            g = bchina._discrete_gone(pc, cfg, table_, np.ones(1, bool), b, tk_, tk_ is not None, 1, T, grid.dt_q)[0]
            rows += [
                dict(item=f"discrete loss at centrals, {cls}, {label}, {k} quarters after the cut", value=float(g[k]), unit="share of output", draws=0)
                for k in (0, 4, 8, 12, 16)
            ]
    t = pd.DataFrame(rows).assign(git=git_sha(), status=LABEL)
    t.to_csv(OUT.with_name("e2_diagnostics.csv"), index=False, float_format="%.4f")
    print(t.to_string(index=False))


def digest(stack: dict) -> dict:
    """sha256 of every series' bytes by pair, and the arrays themselves."""
    return {(a, r, s): (hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest(), np.asarray(x)) for (a, r), ser in stack.items() for s, x in ser.items()}


def proof(head_root: Path, draws: int, ref: str) -> None:
    """Default on this tree (params/ only; params/ + params_resp/) against the tree at head_root, every series of every chain pair."""
    cfg0 = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    pairs = [list(x) for x in cfg0["phase8b"]["chain_pairs"]]
    res = {}
    for label, dirs in (("e2 params", ("params",)), ("e2 params+params_resp", ("params", "params_resp"))):
        cfg, table, grid = load(ROOT, dirs)
        res[label] = digest(run(table, cfg, grid, "default", draws, pairs))
        print(f"{label}: {len(res[label])} series", flush=True)
    # the tree before E2, in its own process (its own model package)
    code = (
        "import sys, pickle, yaml, hashlib, numpy as np; sys.path.insert(0, sys.argv[1]);"
        "from pathlib import Path; from model.core import load_params, make_grid; from model import phase2;"
        "from model.p6out import LEAD, slice_cfg; R = Path(sys.argv[1]); cfg = yaml.safe_load(open(R / 'configs/toy.yaml'));"
        "pairs = [list(x) for x in cfg['phase8b']['chain_pairs']];"
        "c = slice_cfg(dict(cfg, phase2=dict(cfg[cfg['phase8b']['block']], report={'chain': pairs}), stochastic=dict(cfg['stochastic'], draws=int(sys.argv[2])), morris=dict(cfg['morris'], workers=1)), *LEAD);"
        "_, _, st, _ = phase2.ensemble(load_params([R / 'params']), c, make_grid(cfg['horizon']));"
        "pickle.dump({(a, r, s): np.asarray(x) for (a, r), ser in st.items() for s, x in ser.items()}, open(sys.argv[3], 'wb'))"
    )
    tmp = head_root / "e2_head_stack.pkl"
    subprocess.run([sys.executable, "-c", code, str(head_root), str(draws), str(tmp)], cwd=head_root, check=True)
    import pickle

    head = {k: (hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest(), x) for k, x in pickle.load(open(tmp, "rb")).items()}
    tmp.unlink()
    rows = []
    for label, dg in res.items():
        keys = sorted(set(dg) | set(head))
        missing = [k for k in keys if k not in dg or k not in head]
        same = [k for k in keys if k in dg and k in head and dg[k][0] == head[k][0]]
        maxd = max((float(np.nanmax(np.abs(dg[k][1] - head[k][1]))) if dg[k][1].size else 0.0 for k in keys if k in dg and k in head), default=0.0)
        rows.append(
            dict(
                comparison=f"{label} vs {ref}",
                reference=ref,
                pairs=len(pairs),
                series=len(keys),
                bytes_identical=len(same),
                missing=len(missing),
                max_abs_diff=maxd,
                draws=draws,
                git=git_sha(),
                verdict="byte-identical" if len(same) == len(keys) and not missing else "DIFFERS",
            )
        )
    t = pd.DataFrame(rows)
    if PROOF.exists():  # keep the comparisons against other references
        old = pd.read_csv(PROOF)
        t = pd.concat([old[old.get("reference", pd.Series(dtype=str)) != ref], t]) if "reference" in old else t
    PROOF.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(PROOF, index=False)
    print(t.to_string(index=False))
    if (t.verdict != "byte-identical").any():
        raise SystemExit("off-proof failed")


def main(argv: list[str] | None = None) -> None:
    """Command line: the variant months, the off-proof or the diagnostics."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--proof", default=None, help="an export of the tree before lane E2: run the off-proof against it instead")
    ap.add_argument("--ref", default="the tree before E2", help="the name of the --proof tree (its commit)")
    ap.add_argument("--diagnostics", action="store_true", help="the takeover's timing and the discrete loss at centrals instead")
    a = ap.parse_args(argv)
    if a.diagnostics:
        diagnostics(a.draws)
    elif a.proof:
        proof(Path(a.proof), a.draws, a.ref)
    else:
        vs = a.variants.split(",")
        assert vs[0] == "default", "default first (the paired differences read it)"
        months(a.draws, vs)


if __name__ == "__main__":
    main()
