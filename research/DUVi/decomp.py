"""DUVi step 4: our model under the CTS report's assumptions, and the decomposition of the gap by blocks.

Run from the repository root:
  PYTHONPATH=. python research/DUVi/decomp.py run   --draws 1000 --workers 4 --out runs/duvi-r2-decomp-1000   (all 2^8 configurations)
  PYTHONPATH=. python research/DUVi/decomp.py check --draws 5                                                 (batch vs per-draw blocks)
  PYTHONPATH=. python research/DUVi/decomp.py shapley --out runs/duvi-r2-decomp-1000                          (decomposition.csv)

A configuration is the set of the eight blocks of research/DUVi/cts_assumptions.yaml that are at the report's setting ("theirs");
the others stay at the model as it is ("ours"). Every configuration runs the same draws (parameters have a random stream each,
keyed by name, so a swap moves a draw only through the rows it changes: common random numbers), with the China block only
(model.bchina, the batch twin of model.china), the baseline (no ban: imports at the pace of the configuration) and the ban
(the policy of the overlay; the SERVICE and REALLOC blocks set its servicing and reallocation keys). The West is not run: the
report has no West counterpart for what is compared, which is China's fab output and stock.
"""
import argparse
import copy
import itertools
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from model import bseries, phase2
from model.batch import values_batch
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "research/DUVi/cts_assumptions.yaml"
BLOCKS = ["TOOLS", "CONV", "COMPL", "PERF", "SERVICE", "REALLOC", "NONFAB", "STOCK"]
K_DELAY = (16, 28, 35)                       # quarters since the cut (2027Q1): 2030Q4, 2033Q4, 2035Q4
YEAR_STEPS = slice(32, 36)                   # the four quarters of 2035


RULES = {"current": {},
         "8b": {"service_reach": "q8", "cert_scenario": {"NL": "C-B-fast", "JP": "C-B-fast", "rest": "as_NL"}, "import_backlog": "once"},
         "phase8": {"service_reach": "broad", "cert_scenario": "legacy", "import_backlog": "twice"}}


def load(rules="current", service_ours="ca"):
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg = dict(cfg, phase2=cfg["phase6"])
    cfg["model"] = dict(cfg["model"], **RULES[rules])
    overlay = yaml.safe_load(open(OVERLAY))
    if service_ours == "cb":
        overlay["blocks"]["SERVICE"]["policy_ours"] = dict(overlay["blocks"]["SERVICE"]["policy_ours"], **{"imposed:NL": True})
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, overlay, table


def config_id(theirs):
    return "".join("T" if b in theirs else "O" for b in BLOCKS)


def build(cfg, overlay, table, theirs):
    """(cfg, table, ban) for the configuration whose blocks at theirs are `theirs`."""
    c = copy.deepcopy(cfg)
    c["model"].update(overlay["common"]["lead_slice"])
    over = dict(overlay["common"]["overrides"])
    ban = dict(overlay["policy"]["scenario"])
    for b in BLOCKS:
        blk = overlay["blocks"][b]
        if b in theirs:
            c["model"].update(blk["model"])
            over.update(blk["overrides"])
            ban.update(blk.get("policy_theirs", {}))
        else:
            ban.update(blk.get("policy_ours", {}))
    return c, apply_overrides(table, over), ban


def batch_inputs(cfg, table, draws):
    params, X = sample(table, draws, cfg["stochastic"]["seed"], *sampling_args(cfg))
    P = bseries.derived(values_batch(table, params, X), cfg)
    return P


def outcomes(cfg, table, ban, grid, draws):
    """Per-draw outcomes of the configuration (a DataFrame, one row per draw)."""
    P = batch_inputs(cfg, table, draws)
    base = bseries._china(P, cfg, grid)
    cut = bseries._china(P, cfg, grid, ban, base)
    qs = grid.quarter_steps
    out0 = base["chip_rate"][:, 0]
    scale = np.asarray(P["conv.output_mh100e_q"]) / np.maximum(out0, 1e-12)      # M H100e a quarter per unit of the model's output
    M = lambda run, key: np.asarray(run[key])[:, qs]
    row = {}
    for tag, run in (("base", base), ("cut", cut)):
        row[f"F_{tag}"] = M(run, "made")[:, YEAR_STEPS].sum(axis=1) * scale          # fab-made AI compute added in 2035, M H100e
        row[f"I_{tag}"] = M(run, "inflow")[:, YEAR_STEPS].sum(axis=1) * scale        # non-fab compute added in 2035
        row[f"C_{tag}"] = M(run, "C")[:, -1] * scale                                  # installed compute, end of 2035
        row[f"F27_{tag}"] = M(run, "made")[:, 0:4].sum(axis=1) * scale
    row["ratio_F"] = row["F_cut"] / np.maximum(row["F_base"], 1e-12)
    row["ratio_C"] = row["C_cut"] / np.maximum(row["C_base"], 1e-12)
    dz, below = bseries.lag(M(cut, "C"), M(base, "C"))
    dm, belowm = bseries.lag(M(cut, "made"), M(base, "made"))
    for k in K_DELAY:
        row[f"delay_C_q{k}"] = 3.0 * dz[:, k]
        row[f"delay_F_q{k}"] = 3.0 * dm[:, k]
    row["censored_C_q35"] = below[:, 35].astype(float)
    row["censored_F_q35"] = belowm[:, 35].astype(float)
    row["bind_base_2035"] = [str(b) for b in np.asarray(base["bind"])[:, 35]]
    row["bind_cut_2035"] = [str(b) for b in np.asarray(cut["bind"])[:, 35]]
    pb = np.asarray(base["power_bound"])
    row["power_bound_base"] = pb.reshape(len(out0), -1).any(axis=1).astype(float)
    df = pd.DataFrame(row)
    df.insert(0, "draw", np.arange(len(df)))
    return df


def _task(args):
    theirs, draws, rules, service_ours = args
    cfg, overlay, table = load(rules, service_ours)
    c, t, ban = build(cfg, overlay, table, theirs)
    grid = make_grid(c["horizon"])
    phase2._CUT_HIGH["v"] = 0.0
    t0 = time.time()
    df = outcomes(c, t, ban, grid, draws)
    df.insert(0, "config", config_id(theirs))
    for b in BLOCKS:
        df[b] = "theirs" if b in theirs else "ours"
    return df, time.time() - t0


def run(draws, workers, out, rules="current", service_ours="ca"):
    out = Path(out)
    (out / "outputs").mkdir(parents=True, exist_ok=True)
    cfg, overlay, table = load(rules, service_ours)
    subsets = [set(s) for k in range(len(BLOCKS) + 1) for s in itertools.combinations(BLOCKS, k)]
    done = {p.stem for p in (out / "outputs").glob("cfg_*.parquet")}
    todo = [s for s in subsets if f"cfg_{config_id(s)}" not in done]
    # the resolved configuration of every configuration, for the verifier (config.yaml of the run folder holds the common parts)
    (out / "configs").mkdir(exist_ok=True)
    for s in subsets:
        c, t, ban = build(cfg, overlay, table, s)
        doc = dict(config=config_id(s), blocks_at_theirs=sorted(s), model={k: v for k, v in c["model"].items()},
                   overrides={k: v for k, v in sorted(_changed(table, t).items())}, ban=ban, draws=draws)
        (out / "configs" / f"cfg_{config_id(s)}.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, width=140))
    (out / "config.yaml").write_text(yaml.safe_dump(dict(
        command=" ".join(sys.argv), draws=draws, rules=rules, rules_model=RULES[rules], service_ours=service_ours, seed=cfg["stochastic"]["seed"], horizon=cfg["horizon"], blocks=BLOCKS,
        overlay=str(OVERLAY.relative_to(ROOT)), base_config="configs/toy.yaml (phase6 scenario block)", overlay_content=overlay,
        note="256 configurations, one file each in configs/ and outputs/; params_used.csv is the model's own table (blocks at ours)."),
        sort_keys=False, width=140))
    table.to_csv(out / "params_used.csv")
    print(f"{len(todo)} of {len(subsets)} configurations to run, {draws} draws, {workers} workers", flush=True)
    t0 = time.time()
    with Pool(workers) as pool:
        for df, secs in pool.imap_unordered(_task, [(s, draws, rules, service_ours) for s in todo]):
            df.to_parquet(out / "outputs" / f"cfg_{df.config.iloc[0]}.parquet", index=False)
            print(f"[{time.time() - t0:7.0f}s] {df.config.iloc[0]} {secs:5.1f}s  F_cut p50 {df.F_cut.median():8.2f}  ratio_F {df.ratio_F.median():.3f}", flush=True)
    allp = pd.concat([pd.read_parquet(p) for p in sorted((out / "outputs").glob("cfg_*.parquet"))], ignore_index=True)
    allp.to_parquet(out / "outputs" / "draws.parquet", index=False)
    print("wrote", out / "outputs" / "draws.parquet", len(allp), "rows")


def _changed(t0, t1):
    diff = {}
    for name in t1.index:
        a, b = tuple(t0.loc[name, ["value_low", "value_central", "value_high"]]), tuple(t1.loc[name, ["value_low", "value_central", "value_high"]])
        if a != b:
            diff[name] = [x for x in b]
    return diff


def check(draws):
    """The batch twin against the per-draw block on the first `draws` draws of four configurations (all ours, all theirs, two mixed)."""
    from model import china
    from model.batch import draw
    cfg, overlay, table = load()
    for theirs in (set(), set(BLOCKS), {"TOOLS", "COMPL", "PERF"}, {"SERVICE", "REALLOC", "NONFAB", "STOCK"}):
        c, t, ban = build(cfg, overlay, table, theirs)
        grid = make_grid(c["horizon"])
        P = batch_inputs(c, t, draws)
        base = bseries._china(P, c, grid)
        cut = bseries._china(P, c, grid, ban, base)
        worst = 0.0
        for i in range(draws):
            p = draw(P, i)
            b0 = china.simulate(p, c, grid)
            b1 = china.simulate(p, c, grid, ban, base=b0)
            for k in ("C", "made", "chip_rate"):
                worst = max(worst, float(np.max(np.abs(b0[k] - base[k][i]))), float(np.max(np.abs(b1[k] - cut[k][i]))))
        print(f"{config_id(theirs)}: largest |batch - per-draw| over C, made, chip_rate, base and ban: {worst:.3g}")


REPLAY = ({"TOOLS", "CONV", "COMPL", "PERF", "SERVICE", "REALLOC", "NONFAB", "STOCK"}, set(), {"REALLOC"}, {"SERVICE"}, {"SERVICE", "REALLOC"})


def replay(draws, ref):
    """The phase-8 rules (--rules phase8) on a few configurations against duvi-r2's own per-configuration summary (config_summary.csv of
    runs/duvi-r2-decomp-1000: its per-draw outputs are not kept), and the same configurations on phase 8b's rules beside them."""
    ref = pd.read_csv(ROOT / ref / "config_summary.csv").set_index("config")
    cols = ["F_cut", "F_base", "ratio_F", "delay_F_q35", "delay_C_q28"]
    worst = 0.0
    for theirs in REPLAY:
        cid = config_id(theirs)
        line = []
        for rules in ("phase8", "current"):
            cfg, overlay, table = load(rules)
            c, t, ban = build(cfg, overlay, table, theirs)
            grid = make_grid(c["horizon"])
            phase2._CUT_HIGH["v"] = 0.0
            df = outcomes(c, t, ban, grid, draws)
            for o in cols:
                p50, mean = float(df[o].median()), float(df[o].mean())
                if rules == "phase8" and draws == 1000:
                    worst = max(worst, abs(p50 - ref.loc[cid, f"{o}_p50"]), abs(mean - ref.loc[cid, f"{o}_mean"]))
                line.append(f"{rules}:{o} {p50:.4f}")
        print(cid, "  ".join(f"r2:{o} {ref.loc[cid, f'{o}_p50']:.4f}" for o in cols), "|", "  ".join(line), flush=True)
    if draws == 1000:
        print(f"largest |phase8 replay - duvi-r2| over the p50s and means: {worst:.3g}")


# Diagnostics on the all-theirs configuration (not blocks, not part of the Shapley values): one structural simplification of ours at a time,
# toward the report's structure, to see how much of what is left between our model on their assumptions and their own numbers each carries.
PROBES = {
    "all theirs (the reference)": ({}, {}),
    "imports productive on arrival (no qualification pipeline)": ({"import_qual": "arrival"}, {}),
    "no part failures (mean lives 1,000 years)": ({}, {"litho.light_src.mean_yr": 1000.0, "litho.stage_optics.mean_yr": 1000.0, "litho.gen_spares.mean_yr": 1000.0,
                                                      "litho.dom_jp_part.mean_yr": 1000.0}),
    "no idle or warehoused-tool pool, no AI inflow rule": ({"ai_inflow": "fleet", "idle_kinds": False}, {}),
    "arrival and no part failures": ({"import_qual": "arrival"}, {"litho.light_src.mean_yr": 1000.0, "litho.stage_optics.mean_yr": 1000.0,
                                                                    "litho.gen_spares.mean_yr": 1000.0, "litho.dom_jp_part.mean_yr": 1000.0}),
}


PROBES2 = {
    "all theirs (the reference)": ({}, {}),
    "all theirs, and the three pieces of ours it still holds set to their old rules (arrival, ai_inflow fleet, idle_tools false)":
        ({"import_qual": "arrival", "ai_inflow": "fleet", "idle_tools": False}, {}),
}


def probe(draws, out, probes=None, csv="residual_probe.csv"):
    probes = probes or PROBES
    out = Path(out)
    (out / "outputs").mkdir(parents=True, exist_ok=True)
    cfg, overlay, table = load()
    frames = []
    for name, (flags, over) in probes.items():
        c, t, ban = build(cfg, overlay, table, set(BLOCKS))
        c["model"].update(flags)
        t = apply_overrides(t, over)
        grid = make_grid(c["horizon"])
        phase2._CUT_HIGH["v"] = 0.0
        df = outcomes(c, t, ban, grid, draws)
        df.insert(0, "probe", name)
        frames.append(df)
        print(f"{name}: F_cut {df.F_cut.median():.1f}  F_base {df.F_base.median():.1f}  ratio_F {df.ratio_F.median():.3f}  delay_F_q35 {df.delay_F_q35.median():.1f}", flush=True)
    allp = pd.concat(frames, ignore_index=True)
    allp.to_parquet(out / "outputs" / "draws.parquet", index=False)
    (out / "config.yaml").write_text(yaml.safe_dump(dict(command=" ".join(sys.argv), draws=draws, seed=cfg["stochastic"]["seed"], horizon=cfg["horizon"],
                                                         overlay=str(OVERLAY.relative_to(ROOT)), configuration="all blocks at theirs (TTTTTTTT)",
                                                         probes={k: dict(model=v[0], overrides=v[1]) for k, v in probes.items()}, ban=ban),
                                                    sort_keys=False, width=140))
    table.to_csv(out / "params_used.csv")
    q = allp.groupby("probe", sort=False)[["F_cut", "F_base", "ratio_F", "delay_F_q35", "C_cut", "C_base", "ratio_C", "delay_C_q16", "delay_C_q28"]].median()
    q.to_csv(ROOT / "research/DUVi" / csv, float_format="%.6g")
    print(q.round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "check", "shapley", "probe", "probe2", "replay"])
    ap.add_argument("--rules", choices=sorted(RULES), default="current")
    ap.add_argument("--service-ours", choices=["ca", "cb"], default="ca")
    ap.add_argument("--ref", default="runs/duvi-r2-decomp-1000")
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="runs/duvi-r2-decomp-1000")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.draws, a.workers, ROOT / a.out, a.rules, a.service_ours)
    elif a.cmd == "replay":
        replay(a.draws, a.ref)
    elif a.cmd == "probe":
        probe(a.draws, ROOT / a.out)
    elif a.cmd == "probe2":
        probe(a.draws, ROOT / a.out, PROBES2, "theirs_structure_probe.csv")
    elif a.cmd == "check":
        check(a.draws)
    else:
        print("use research/DUVi/shapley.py")
