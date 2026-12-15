"""Block HFE: per draw and quarter (2027Q1-2030Q4), CXMT's DRAM front end's capacity in HBM chips' worth against the model's
domestic HBM chain (back end) and logic chain, in the baseline and under the scenario. The front end is CXMT's whole DRAM wafer
capacity (Hana: 350k wpm end-2026, 420k end-2027, 500k 2028, held flat after) times the share movable to HBM (allocation path
floor, else realloc.mix.reach), times what the scenario keeps of the AI subfleet's front-end groups (litho, etch, track; CXMT's lines
are in that pool, fleet.logic.ai_hbm_share), optionally to a power k (CXMT more exposed than the pool)."""
import sys, time, yaml, numpy as np
from model import batch, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
n = int(sys.argv[1]); scen = sys.argv[2]; k = float(sys.argv[3]); flat = sys.argv[4] == "alloc"
cfg = yaml.safe_load(open("configs/toy.yaml")); table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"]); grid = make_grid(cfg["horizon"])
names, X = sample(table, n, 11, *sampling_args(cfg)); P = batch.values_batch(table, names, X)
rng = np.random.default_rng(5); T = 16; q = np.arange(T)
cap = np.interp(q + 0.5, [-0.5, 3.5, 7.5, 15.5], [350e3, 420e3, 500e3, 500e3])
alloc = np.interp(q + 0.5, [-0.5, 3.5, 7.5, 15.5], [30e3, 55e3, 100e3, 100e3 * 1.16 ** 8])     # SemiAnalysis allocation path (wpm), 0.16/q after 2028
spec = phase2.specs(cfg)[0][scen]; LG = ("litho", "etch", "track")
B, M = [], []
for i in range(n):
    p = batch.draw(P, i)
    base = china.simulate(p, cfg, grid); m = china.simulate(p, cfg, grid, spec, base=base)
    L_abs = rng.uniform(400e3, 670e3); gsw = rng.uniform(550, 640) * rng.uniform(0.30, 0.35) / rng.choice([8, 9]) * 0.70
    logic0 = min(base["chips"][g][0] for g in LG)
    chips_per_wafer = gsw / 4 / L_abs * logic0            # model chip units per DRAM wafer
    share = alloc / cap if flat else np.maximum(alloc / cap, p["realloc.mix.reach"])
    for out, res, kept in ((base, B, np.ones(T)), (m, M, np.array([min(m["chips"][g][t] / base["chips"][g][t] for g in LG) for t in range(T)]))):
        fe = (kept ** k) * cap * share * 3 * chips_per_wafer
        hbm = np.array(out["H"][:T]); logic = np.array([min(out["chips"][g][t] for g in LG) for t in range(T)])
        res.append((fe < np.minimum(hbm, logic), np.minimum(1, fe / np.minimum(hbm, logic))))
for name, R in (("baseline", B), (scen, M)):
    bind = np.array([r[0] for r in R]); ratio = np.array([r[1] for r in R])
    print(name, "k", k, "share", "alloc path only" if flat else "max(alloc, mix.reach)",
          "| P(front end binds) by year:", [bind[:, s].mean().round(3) for s in (slice(0, 4), slice(4, 8), slice(8, 12), slice(12, 16))],
          "| mean HBM-chain output kept where it binds:", [ratio[:, s][bind[:, s]].mean().round(3) if bind[:, s].any() else None for s in (slice(0, 4), slice(4, 8), slice(8, 12), slice(12, 16))])
