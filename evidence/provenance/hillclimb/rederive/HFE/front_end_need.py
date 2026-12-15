"""Block HFE: can CXMT's DRAM front end bind the HBM chain in 2027-2030? Per draw, the HBM chain's wafer need as a share of CXMT's
DRAM front-end capacity, against the scenario's loss of the AI subfleet's front-end groups (litho, etch, track: the pool CXMT's DRAM
lines sit in, fleet.logic.ai_hbm_share)."""
import sys, time, yaml, numpy as np
from model import batch, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
n = int(sys.argv[1]); scen = sys.argv[2]
cfg = yaml.safe_load(open("configs/toy.yaml")); table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"]); grid = make_grid(cfg["horizon"])
names, X = sample(table, n, 11, *sampling_args(cfg)); P = batch.values_batch(table, names, X)
rng = np.random.default_rng(5)
T = 16  # 2027Q1..2030Q4
q = np.arange(T)
cap_cxmt = np.interp(q + 0.5, [-0.5, 3.5, 7.5, 11.5, 15.5], [350e3, 420e3, 500e3, 500e3, 500e3])   # wpm (Hana: 35/42/50 man; flat after 2028, conservative)
res = []
t0 = time.time()
spec = phase2.specs(cfg)[0][scen]
for i in range(n):
    p = batch.draw(P, i)
    base = china.simulate(p, cfg, grid)
    m = china.simulate(p, cfg, grid, spec, base=base)
    L_abs = rng.uniform(400e3, 670e3)          # SMIC-logic chips a quarter at 2027Q1 (HBM2 section 3; RVOL / SemiAnalysis)
    dies = rng.uniform(550, 640); yF = rng.uniform(0.30, 0.35); yB = 0.70; per_stack = rng.choice([8, 9]); stacks_chip = 4
    good_stacks_wafer = dies * yF / per_stack * yB
    logic0 = min(base["chips"][g][0] for g in ("litho", "etch", "track"))
    hbm_b = np.array(base["H"][:T])                                     # HBM chain capacity, chips (logic cap0 = 1 units)
    logic_b = np.array([min(base["chips"][g][t] for g in ("litho", "etch", "track")) for t in range(T)])
    used = np.minimum(hbm_b, logic_b)                                   # HBM the baseline can use (it never needs more than logic)
    need_wpm = used / logic0 * L_abs * stacks_chip / good_stacks_wafer / 3.0
    S = need_wpm / cap_cxmt                                              # share of CXMT's DRAM front end HBM needs
    fe = np.array([min(m["chips"][g][t] / base["chips"][g][t] for g in ("litho", "etch", "track")) for t in range(T)])   # front-end groups kept
    reach = p["realloc.mix.reach"]
    res.append((S, fe, reach, used[0] / logic_b[0]))
S = np.array([r[0] for r in res]); fe = np.array([r[1] for r in res]); reach = np.array([r[2] for r in res])
print(f"{n} draws, scenario {scen}, {time.time()-t0:.0f}s")
for y, sl in (("2027", slice(0, 4)), ("2028", slice(4, 8)), ("2029", slice(8, 12)), ("2030", slice(12, 16))):
    s = S[:, sl].max(1); f = fe[:, sl].min(1)
    print(y, "need share of CXMT DRAM front end p5/50/95/max:", np.round(np.percentile(s, [5, 50, 95, 100]), 3),
          "| front-end groups kept p1/5/50:", np.round(np.percentile(f, [1, 5, 50]), 3),
          "| P(kept < need):", np.mean(fe[:, sl] < S[:, sl]).round(4), "P(kept*reach < need):", np.mean(fe[:, sl] * reach[:, None] < S[:, sl]).round(4))

