"""AN-TRADE: one state table, no odds. Columns: MATCH only, CSA + OVERWATCH, the Commerce rental rule (IFR RIN 0694-AK50) only,
both (MATCH + IFR). Each against "neither" (rented_rule none in both arms, no measures).

Clocks:
- bill clock: years from the bill's drawn cut start (scenario.cut_start_q, 2027Q1-2028Q2): MATCH only, CSA + OVERWATCH.
- calendar clock: years from 2027Q1: the IFR (items c_rental_ifr*: scenario.cut_start_q forced to 0 so the rule's lever starts
  at 2027Q1; the rule was published about a month earlier, so that month is missed) and both (IFR on the calendar clock plus
  MATCH given the rule, shifted per draw by the draw's own cut start; zero before it).
West delays (rule-independent) are on the clock of the retaliation's start and shown once; nets subtract them at the same
index (retaliation assumed to start when the first rule in the column takes effect).
Post-processing of gaprun_t items (items_p_match.json, items_p_rental.json, items_cal.json) on run p6-26d4113353cf code, plus
AN-FOLD's later.run_five("B") for the West delays and the licence / H200 sweetener.
usage (cwd repo root): .venv/bin/python -I docs/writeup/v3/tonight/v2/AN-TRADE/table.py"""
import sys
import numpy as np, pandas as pd, pyarrow.parquet as pq
sys.path.insert(0, "."); sys.path.insert(0, "docs/writeup/v3/tonight/rt"); sys.path.insert(0, "docs/writeup/v3/tonight/v2/AN-FOLD")
G = "docs/writeup/v3/tonight/v2/AN-TRADE/gaps/"; OUT = "docs/writeup/v3/tonight/v2/AN-TRADE/"
QQ = [4, 8, 16, 24]; N = 1000; KALL = list(range(31))
CUT = np.load(G + "cut_start_q.npy")          # each draw's cut start, whole quarters after 2027Q1 (same streams in every item)


def get(item, allied, qq=QQ):
    d = pq.read_table(G + item + "_draws.parquet", columns=["allied", "series", "q_since_cut", "draw", "value"],
                      filters=[("series", "==", "delay_china_installed"), ("allied", "==", allied), ("q_since_cut", "in", qq)]).to_pandas()
    o = {q: g.sort_values("draw").value.to_numpy(float) for q, g in d.groupby("q_since_cut")}
    assert set(o) == set(qq) and all(len(v) == N for v in o.values()), (item, allied)
    return o


def to_cal(full):
    """bill clock (dict over all q_since_cut) -> calendar quarters QQ: value at q - cut start, 0 before the cut."""
    M = np.stack([full[k] for k in KALL], axis=1)
    out = {}
    for t in QQ:
        k = t - CUT
        out[t] = np.where(k >= 0, M[np.arange(N), np.clip(k, 0, 30)], 0.0)
    return out


import later
g = later.run_five("B")
W, FAB, X = g["W"], g["FAB"], g["X"]
s1 = {q: float(np.median(X["M-mix"]["M"][q] - X["M-mix"]["R0"][q])) for q in (8, 16, 24)}
assert abs(s1[8] - 0.96) < 0.01 and abs(s1[16] - 4.36) < 0.01 and abs(s1[24] - 12.08) < 0.01, s1
west = {"TC + fab": {q: W["TC"][q] + g["FABTC"][q] for q in QQ}, "R4": {q: W["R4"][q] for q in QQ},
        "R4 targeted + fab (upper)": {q: W["R4t"][q] + FAB[q] for q in QQ}, "deal (R4d)": {q: W["R4d"][q] for q in QQ}}
xm = X["M-mix"]
sweet = {q: (xm["wdr"][q] - xm["R0r"][q]) - (xm["wd"][q] - xm["R0"][q]) for q in QQ}
sweet_norel = {q: (xm["wdc"][q] - xm["R0c"][q]) - (xm["wd"][q] - xm["R0"][q]) for q in QQ}

# ---- columns: S1 path, S3 path, S4 path, secondary (fabs change nothing)
match_full = get("p_match", "M-mix", KALL); match_cal = to_cal(match_full)
given_full = {k: get("p_both_ifr", "M-mix", KALL)[k] - get("p_rental_ifr", "Moff", KALL)[k] for k in KALL}   # MATCH given the rule
given_cn_full = {k: get("p_both_ifr_cnone", "M-mix", KALL)[k] - get("p_rental_ifr", "Moff", KALL)[k] for k in KALL}
given_M_full = {k: get("p_both_ifr", "M", KALL)[k] - get("p_rental_ifr", "Moff", KALL)[k] for k in KALL}
ifr = get("c_rental_ifr", "Moff"); ifr_fold = get("c_rental_ifr_fold", "Moff-sun")
gc, gcn, gM = to_cal(given_full), to_cal(given_cn_full), to_cal(given_M_full)
COLS = {
    "MATCH only [bill clock]": dict(S1=get("p_match", "M-mix"), S3=get("p_match_cnone", "M-mix"), S4=get("p_match", "M-mix-wd"),
                                    M=get("p_match", "M")),
    "CSA + OVERWATCH [bill clock]": dict(S1=get("p_csaov", "Moff"), S3=get("p_csaov", "Moff"), S4=get("p_csaov_fold", "Moff-sun")),
    "IFR rental rule only [calendar clock]": dict(S1=ifr, S3=ifr, S4=ifr_fold),
    # both: IFR on the calendar clock + MATCH given the rule at its own cut start. Allies fold: MATCH's allied layer off.
    # Fold: both withdrawn (IFR fold path; MATCH withdrawn leaves about 0, p_both_ifr_fold).
    "both, MATCH + IFR [calendar clock]": dict(S1={q: ifr[q] + gc[q] for q in QQ}, S3={q: ifr[q] + gcn[q] for q in QQ},
                                               S4={q: ifr_fold[q] + to_cal(get("p_match", "M-mix-wd", KALL))[q] for q in QQ},
                                               M={q: ifr[q] + gM[q] for q in QQ}),
}
fmt = lambda x: f"{np.median(x):.1f} [{np.percentile(x, 25):.1f} to {np.percentile(x, 75):.1f}]"
rows, raw = [], []
def add(col, s, v):
    rows.append(dict(column=col, state=s, **{f"y{q // 4}": fmt(v[q]) for q in QQ}))
    raw.extend(dict(column=col, state=s, y=q / 4, median=np.median(v[q]), p25=np.percentile(v[q], 25), p75=np.percentile(v[q], 75),
                    mean=v[q].mean(), below0=(v[q] < 0).mean()) for q in QQ)
for col, c in COLS.items():
    m = c["S1"]
    add(col, "S1 no retaliation", m)
    for w in ("TC + fab", "R4", "R4 targeted + fab (upper)"):
        add(col, f"S2 retaliation, West holds: net of West delay, {w}", {q: m[q] - west[w][q] for q in QQ})
    add(col, "S3 allies fold, US holds (no cut)" + (" (no allied layer: = S1)" if c["S3"] is m else ""), c["S3"])
    add(col, "S4 fold back to no rule after deal.q", c["S4"])
    add(col, "S5 fold past baseline: + licences reopened + H200 released", {q: c["S4"][q] + sweet[q] for q in QQ})
    add(col, "S5' fold past baseline, no H200 release", {q: c["S4"][q] + sweet_norel[q] for q in QQ})
    if "M" in c:
        add(col, "S1, fabs change nothing (M)", c["M"])
REF = [*[(f"West delay: {k}", v) for k, v in west.items()],
       ("sweetener: licences reopened + H200 released (months lost)", sweet),
       ("sweetener: licences reopened, no release", sweet_norel),
       ("MATCH only on the calendar clock (reference)", match_cal),
       ("MATCH given the IFR, calendar clock (both minus IFR)", gc),
       ("IFR on the bill clock (rule from the drawn cut start; previous table)", get("p_rental_ifr", "Moff")),
       ("check: IFR bill-clock paths read at quarters since the rule started (should match calendar S1)",
        {q: get("p_rental_ifr", "Moff", KALL)[q] for q in QQ}),
       ("sensitivity: IFR, every existing lease wound down (bill clock)", get("p_rental_ifr_wind", "Moff")),
       ("reference: generic rental rule rows (old, bill clock)", get("p_rental_generic", "Moff"))]
for lab, v in REF:
    add("rule-independent / reference", lab, v)
t = pd.DataFrame(rows)
t.to_csv(OUT + "state_table.csv", index=False); pd.DataFrame(raw).round(3).to_csv(OUT + "state_table_raw.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 80)
print(t.to_string(index=False))
