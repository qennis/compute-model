"""NUMBERS_ADD6.txt from the addendum-6 run outputs (addendum6.py --part a4mix / a27b / rental) on the final code.
Usage: python numbers_add6.py ADD6_DIR OUT_TXT   (also writes ADD6_DIR/NUMBERS_ADD6_keys.csv: one row per number quoted)
Run identity and dating from artfig/src/packenv.py via rgids.py (MATCH_BUILD, MATCH_GRID_RUN, MATCH_GRID_COMMIT, MATCH_PACK_DATE,
MATCH_NDAA_TEXT, MATCH_GRID_NOTE); the stock wording from stockdef.py. Defaults = the 9 Dec pack's text."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rgids import AT, BUILD, GRID_COMMIT, GRID_NOTE, GRID_RUN, model_checkout, packenv  # noqa: E402
import stockdef  # noqa: E402  (artfig/src, on the path via rgids)

d, out = Path(sys.argv[1]), Path(sys.argv[2])
A = pd.read_csv(d / "A4MIX_keys.csv").iloc[0]
BQ = pd.read_csv(d / "A4mix_bind_by_quarter.csv")
L = pd.read_csv(d / "A27B_draws.csv")
R = pd.read_csv(d / "RENTAL_draws.csv")
M = {p: json.loads((d / f"{p}_meta.json").read_text()) for p in ("A4MIX", "A27B", "RENTAL")}
K = []


def k(key, v, note=""):
    """Records a quoted number in the keys file and returns it."""
    K.append(dict(key=key, value=v, note=note))
    return v


def sh(q, c):
    """The share of runs (percent) in the binding-quarter table for quarter q and class c."""
    r = BQ[(BQ.quarter == q) & (BQ["class"] == c)]
    return 100 * float(r.share_of_runs.iloc[0])


def mq(x):
    """Median, 5th and 95th percentile of x."""
    x = np.asarray(x, float)
    return np.median(x), np.quantile(x, 0.05), np.quantile(x, 0.95)


f1 = lambda v: f"{v:.1f}"  # noqa: E731
# PILZ-MERGE packs3 (final check A06): MATCH_MONTHS_1DP=1 -> months at most 1 decimal ('<0.1' below 0.1); unset: the old 2 decimals
_M1 = __import__("os").environ.get("MATCH_MONTHS_1DP", "") == "1"
D2 = ".1f" if _M1 else ".2f"
f2 = ((lambda v: ("0" if v == 0 else "<0.1" if 0 < v < 0.1 else ">-0.1" if -0.1 < v < 0 else f"{v:.1f}")) if _M1
      else (lambda v: f"{v:.2f}" if abs(v) < 0.1 else f"{v:.1f}"))  # noqa: E731
lay = {}
mn = {}
for s in ("tools_k", "parts_only", "service_only", "all"):
    m, a, b = mq(L[s])
    mn[s] = k(f"add6_layers_{s}_2030_mean", float(np.mean(L[s])))
    if s == "all":  # the Sec. 10323 headline run: median allowed
        lay[s] = f"{f1(k(f'add6_layers_{s}_2030_p50', m))} ({f2(k(f'add6_layers_{s}_2030_p05', a))}-{f1(k(f'add6_layers_{s}_2030_p95', b))})"
    else:  # layer states are named states: range only
        lay[s] = f"{f2(k(f'add6_layers_{s}_2030_p05', a))}-{f1(k(f'add6_layers_{s}_2030_p95', b))}"
msyn = k("add6_synergy_mean", float(np.mean(L.synergy)))
sm, sa, sb = mq(L.synergy)
sp = 100 * float(np.mean(L.synergy > 0))
same = bool(np.all(L.goods_minus_tools_k == 0))
r28, r30 = R.rental_leaky_2028, R.rental_leaky_2030
g28, g30 = R.rental_leaky_minus_pkg_2028, R.rental_leaky_minus_pkg_2030
run_ids = "; ".join(M[p]["run_id"] for p in M).replace(f"model {AT}", model_checkout())
_bw = f"model code {BUILD}" + (f", grid outputs committed at {GRID_COMMIT}" if GRID_COMMIT else "")
_stock = f"{stockdef.HEADLINE_SHORT} installed compute" if stockdef.HEADLINE_DEF == "fu" else stockdef.HEADLINE_LABEL
txt = f"""ARTFIG2 addendum 6 numbers, regenerated on the final code. {packenv.ESTIMATES_AS_OF} ({_bw}; run {GRID_RUN}: {GRID_NOTE}; {packenv.NDAA_TEXT}). ChinaTalk compute model.
10,000 runs (seeds 1-5 x 2,000), China alone, {_stock}, R0. Ranges are 5th-95th percentiles. Shares are shares of model runs, not probabilities. Levers start no earlier than enactment + 150 days (2027Q3-2028Q2).
Decisions: D-RS-ARTFIG2-05 (a, b), D-RS-ARTFIG2-06 (c); D-RS-CUTSTART-01. Script: validation/restructure/rgnum/src/addendum6.py + numbers_add6.py (branch restructure/combo-a5). Data: data_ADD6/. Runs: {run_ids}.

(a) A4 mix, Class U, range only: litho_bind_q_mix runs from {k("add6_litho_bind_q_mix_p05", A.p05)} (5th pct) to '{k("add6_litho_bind_q_mix_p95", A.p95)}' (95th pct). Litho never binds by 2030Q4 in {k("add6_litho_never_pct", round(100 * A.share_runs_never)):.0f}% of runs.
    Litho binds in {k("add6_litho_bind_2028Q4_pct", sh("2028Q4", "litho")):.0f}% of runs in 2028Q4 and {k("add6_litho_bind_2030Q4_pct", sh("2030Q4", "litho")):.0f}% in 2030Q4 (HBM {k("add6_hbm_bind_2028Q4_pct", sh("2028Q4", "hbm")):.0f}% / {k("add6_hbm_bind_2030Q4_pct", sh("2030Q4", "hbm")):.0f}%, other logic {k("add6_otherlogic_bind_2028Q4_pct", sh("2028Q4", "other_logic")):.0f}% / {k("add6_otherlogic_bind_2030Q4_pct", sh("2030Q4", "other_logic")):.0f}%).
    Check: the mix delays equal the final qexport (ndaa_fy27_final+retal_tc+realloc_mix) exactly (max gap {max(M["A4MIX"]["checks"].values()):g}).
(b) A27 layers alone, Sec. 10323 alone, static China (no reallocation), end-2030 delay in months:
    tools only {lay["tools_k"]}; parts only {lay["parts_only"]}; servicing only {lay["service_only"]} (5-95, range only: layer states); all three (the Sec. 10323 headline run) {lay["all"]}.
    Per-run synergy = all - (tools + parts alone + servicing alone): 5-95 range {k("add6_synergy_p05", sa):.1f} to {k("add6_synergy_p95", sb):+.1f}, above 0 in {k("add6_synergy_pos_pct", sp):.0f}% of runs; in means {mn["all"]:{D2}} = {mn["tools_k"]:{D2}} + {mn["parts_only"]:{D2}} + {mn["service_only"]:{D2}} {"-" if msyn < 0 else "+"} {abs(msyn):{D2}}.
    Read: on average the layers add up (mean synergy {msyn:+{D2}} months), with no systematic synergy. The sign varies run by run.
    The kind-based tools state equals 'goods' in every run{"" if same else " (CHECK FAILED)"}.
(c) rental_leaky, a counterfactual outside the package: the 19 Nov rule is switched off (base and package) and the statute's rented reach sits at its low end, 0.262.
    rental_leaky_2028 is {f1(k("add6_rental_leaky_2028_p05", np.quantile(r28, 0.05)))}-{f1(k("add6_rental_leaky_2028_p95", np.quantile(r28, 0.95)))} months; rental_leaky_2030 is {f1(k("add6_rental_leaky_2030_p05", np.quantile(r30, 0.05)))}-{f1(k("add6_rental_leaky_2030_p95", np.quantile(r30, 0.95)))} months (range only).
    Per-run gap against the package as built ({f1(k("add6_pkg_2028_p50", np.median(R.delay_ndaa_2028)))} / {f1(k("add6_pkg_2030_p50", np.median(R.delay_ndaa_2030)))} months median at 2028 / 2030):
    {k("add6_gap_2028_p05", np.quantile(g28, 0.05)):+.1f} to {k("add6_gap_2028_p95", np.quantile(g28, 0.95)):+.1f} months at 2028 and {k("add6_gap_2030_p05", np.quantile(g30, 0.05)):+{D2}} to {k("add6_gap_2030_p95", np.quantile(g30, 0.95)):+.1f} months at 2030.
    The gap is positive because, with the rule gone from the baseline, the package's rented reach does the work the rule did.
    Check: the package-as-built delays equal the final qexport exactly (max gap {max(v for kk, v in M["RENTAL"]["checks"].items() if kk.startswith("ndaa")):g}).
"""
out.write_text(txt)
pd.DataFrame(K).to_csv(d / "NUMBERS_ADD6_keys.csv", index=False)
print(txt)
