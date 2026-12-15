"""AN-TRADE v3 (D-HC-69, 16 Nov 2026): the v2 table re-made on the rebuilt canonical rows (run p6-935d6759c35c). Commerce's rule is
now in the model's baseline as derived (rented_rule drawn, rule_prob 0.8|1|1, rule_reach 0.2|0.55|0.9, timing rows from the IFR),
with no nonfab.rented override anywhere. The rule's own column is rule_effect.py (default against the registered variant
rented_rule_none, calendar clock); MATCH, CSA + OVERWATCH, the staircase and the deal rows are items_v3.json (the v2 items without
rented_rule none), so MATCH is MATCH given the rule. The rule withdrawn by a deal is 0 by construction (access returns at once). The
West rows are AN-FOLD's (the West block reads no nonfab.rented row, so the rebuild leaves them as they were).

CORRECTION (2026-11-17 doc check; ADJ-16; the text below is kept as written): the lease rows described under "Clocks" (late_ramp,
wind_q 0.67 / 1 / 3.5, de facto continuation 0.10 / 0.25 / 0.45 on runoff_gf_prob) are IFR_PARSE's proposal and were NOT run in v3.
Run p6-935d6759c35c used the generic rows (D-HC-69: "wind_q and runoff_gf_prob: re-based, values kept"):
nonfab.rented.runoff_gf_prob 0.1 | 0.3 | 0.5 and nonfab.rented.wind_q 0.33 | 1.33 | 4 (params/hillclimb_v3.csv), with
rented_wind_shape linear and rented_runoff mixed (the run's config.yaml), and rule_reach 0.2 | 0.55 | 0.9, not 0.40 / 0.545 / 0.71.

Was: AN-TRADE v2 (Quinn-approved re-cut, 17 Nov 2026): the state table with each rule's own months (no West delay subtracted),
the West delay as its own row, dollars per state, and the re-runs (reach line, MATCH staircase, first call, H200 variants).

Clocks:
- IFR and both: years from 16 Nov 2026 (the rule's effective date). The model's first quarter is 2027Q1 = 0.5 quarter later;
  year t is read at calendar quarter 4t - 0.5 (linear between quarters). Items v_ifr*: cut start forced to 2027Q1, the new
  stream cut from the first step (rasa_lag_q ~0), the existing pool on late_ramp over wind_q 0.67 / 1 / 3.5 (nothing for the
  first half of the window, i.e. until about day 90, then a linear cut), de facto continuation 0.10 / 0.25 / 0.45 on
  runoff_gf_prob. Both = IFR (calendar) + MATCH given the rule (bill-clock pair v_both_bill - v_rental_bill, shifted per draw
  by its own cut start, 0 before it).
- MATCH only, CSA + OVERWATCH, staircase, first call, H200: years from the bill's drawn cut start (bill clock).
usage (cwd repo root): .venv-uv/bin/python -I docs/writeup/v3/tonight/v2/AN-TRADE/table_v3.py"""
import sys
import numpy as np, pandas as pd, pyarrow.parquet as pq
sys.path.insert(0, "."); sys.path.insert(0, "docs/writeup/v3/tonight/rt"); sys.path.insert(0, "docs/writeup/v3/tonight/v2/AN-FOLD")
G = "docs/writeup/v3/tonight/v2/AN-TRADE/gaps3/"; OUT = "docs/writeup/v3/tonight/v2/AN-TRADE/"
YRS = [1, 2, 4, 6]; N = 1000; KALL = list(range(31))
CUT = np.load(G + "cut_start_q.npy")
_cache = {}


def full(item, allied):
    key = (item, allied)
    if key not in _cache:
        d = pq.read_table(G + item + "_draws.parquet", columns=["allied", "series", "q_since_cut", "draw", "value"],
                          filters=[("series", "==", "delay_china_installed"), ("allied", "==", allied)]).to_pandas()
        M = d.pivot(index="draw", columns="q_since_cut", values="value").sort_index().to_numpy(float)
        assert M.shape[0] == N and M.shape[1] >= 31, key
        _cache[key] = M[:, :31]
    return _cache[key]


def at(M, qpos):
    """M (N x 31) read at fractional quarter positions qpos (scalar or per-draw array); 0 before quarter 0."""
    qpos = np.broadcast_to(np.asarray(qpos, float), (N,))
    lo = np.floor(qpos).astype(int); fr = qpos - lo
    def take(k):
        return np.where(k >= 0, M[np.arange(N), np.clip(k, 0, 30)], 0.0)
    return (1 - fr) * take(lo) + fr * take(lo + 1)


bill = lambda M: {y: at(M, 4 * y) for y in YRS}                       # bill clock, whole years
cal_ifr = lambda M: {y: at(M, 4 * y - 0.5) for y in YRS}               # calendar series (2027Q1 = 0), years from 16 Nov 2026
shift = lambda M: {y: at(M, 4 * y - 0.5 - CUT) for y in YRS}           # bill-clock MATCH series placed on the 16 Nov 2026 clock

import later
g = later.run_five("B")
W, FAB = g["W"], g["FAB"]
west = {"truce collapse (TC + fab)": {y: W["TC"][4 * y] + g["FABTC"][4 * y] for y in YRS},
        "lasting broad cut (R4)": {y: W["R4"][4 * y] for y in YRS},
        "R4, buyers named + fab (upper)": {y: W["R4t"][4 * y] + FAB[4 * y] for y in YRS},
        "deal (R4d)": {y: W["R4d"][4 * y] for y in YRS}}

# sweeteners on the new basis (MATCH withdrawn and licences reopened; bill clock from MATCH's cut start)
wd = full("h_norel", "M-mix-wd")
sw = {"licences reopened, Beijing keeps rationing": full("h_norel", "M-mix-wdc") - wd,
      "+ H200 stock released, US licence cap binds": full("h_rel_cap", "M-mix-wdc") - wd,
      "+ H200 stock released, cap lifted": full("h_rel_nocap_only", "M-mix-wdc") - wd,
      "+ H200 stock released, cap lifted, lands in one quarter": full("h_rel_nocap", "M-mix-wdc") - wd}
SW = sw["+ H200 stock released, US licence cap binds"]; SWN = sw["licences reopened, Beijing keeps rationing"]

ifr = np.load(G + "rule_effect_draws.npy")[:, :31]; ifr_fold = np.zeros_like(ifr)      # rule withdrawn: 0 by construction
given = full("p_match", "M-mix")                 # MATCH with the rule in the baseline (the world as it is)
given_cn = full("p_match_cnone", "M-mix")
given_M = full("p_match", "M")
mwd = full("p_match", "M-mix-wd")
COLS = {
    "MATCH only": dict(clock="bill", S1=bill(full("p_match", "M-mix")), S3=bill(full("p_match_cnone", "M-mix")),
                       S4=bill(mwd), M=bill(full("p_match", "M")), sw=bill(SW), swn=bill(SWN)),
    "CSA + OVERWATCH": dict(clock="bill", S1=bill(full("p_csaov", "Moff")), S3=None, S4=bill(full("p_csaov_fold", "Moff-sun")),
                            sw=bill(SW), swn=bill(SWN)),
    "Commerce's rule (IFR)": dict(clock="from 16 Nov 2026", S1=cal_ifr(ifr), S3=None, S4=cal_ifr(ifr_fold), sw=bill(SW), swn=bill(SWN)),
    "Both (MATCH + IFR)": dict(clock="from 16 Nov 2026", S1={y: cal_ifr(ifr)[y] + shift(given)[y] for y in YRS},
                               S3={y: cal_ifr(ifr)[y] + shift(given_cn)[y] for y in YRS},
                               S4={y: cal_ifr(ifr_fold)[y] + shift(mwd)[y] for y in YRS},
                               M={y: cal_ifr(ifr)[y] + shift(given_M)[y] for y in YRS}, sw=bill(SW), swn=bill(SWN)),
}
STATES = ["S1 China does not retaliate", "S2 China cuts inputs, the West holds (each rule's own months; West delay in its own row)",
          "S3 Allies fold, US holds", "S4 Washington folds back to no rule", "S5 Fold past baseline: licences reopened + H200 released",
          "S5' Fold, licences reopened, Beijing keeps rationing", "S1 if China's fabs change nothing"]
raw = []
def add(col, clock, s, v):
    for y in YRS:
        x = v[y]
        raw.append(dict(column=col, clock=clock, state=s, y=y, median=np.median(x), p25=np.percentile(x, 25), p75=np.percentile(x, 75),
                        p10=np.percentile(x, 10), p90=np.percentile(x, 90), mean=x.mean(), below0=(x < 0).mean()))
for col, c in COLS.items():
    k = c["clock"]
    add(col, k, STATES[0], c["S1"]); add(col, k, STATES[1], c["S1"])
    add(col, k, STATES[2] + ("" if c["S3"] is not None else " (no allied layer: = S1)"), c["S3"] if c["S3"] is not None else c["S1"])
    add(col, k, STATES[3], c["S4"])
    add(col, k, STATES[4], {y: c["S4"][y] + c["sw"][y] for y in YRS})
    add(col, k, STATES[5], {y: c["S4"][y] + c["swn"][y] for y in YRS})
    if "M" in c:
        add(col, k, STATES[6], c["M"])
for lab, v in west.items():
    add("West delay from retaliation, whichever rule set it off", "from the retaliation's start", lab, v)
for lab, M in sw.items():
    add("Deal sweetener (months lost; rule-independent)", "from the deal", lab, bill(M))
add("reference", "from 16 Nov 2026", "MATCH only on the 16 Nov 2026 clock", shift(full("p_match", "M-mix")))
add("reference", "bill", "first call on every tool (M-full), MATCH only", bill(full("p_match", "M-full")))
# staircase (MATCH alone, bill clock; cumulative rungs)
for lab, it, a in [("rung 1: tool imports only", "s_goods", "LADg-mix"), ("rung 2: + spare parts", "s_parts", "M-mix"),
                   ("rung 3: + servicing (facility)", "s_svc", "M-mix"), ("as written (full servicing)", "p_match", "M-mix"),
                   ("as written, allied servicing partly complied with", "s_partial", "M-mix")]:
    add("MATCH staircase (AI work first)", "bill", lab, bill(full(it, a)))
for lab, it, a in [("rung 1: tool imports only", "s_goods", "LADg"), ("rung 2: + spare parts", "s_parts", "M"),
                   ("rung 3: + servicing (facility)", "s_svc", "M"), ("as written (full servicing)", "p_match", "M")]:
    add("MATCH staircase (fabs change nothing)", "bill", lab, bill(full(it, a)))
R = pd.DataFrame(raw)
R.round(3).to_csv(OUT + "state_table_v3_raw.csv", index=False)
slope = pd.read_csv(OUT + "reach_line_v3.csv")      # rule_effect.py --reach-line (held slice of rule_reach)
fmt = lambda d: f"{d['median']:.1f} [{d.p25:.1f} to {d.p75:.1f}]"
T = R.assign(cell=R.apply(fmt, axis=1)).pivot_table(index=["column", "clock", "state"], columns="y", values="cell", aggfunc="first", sort=False)
T.to_csv(OUT + "state_table_v3.csv")
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 90); pd.set_option("display.max_rows", 200)
print(T.to_string())
