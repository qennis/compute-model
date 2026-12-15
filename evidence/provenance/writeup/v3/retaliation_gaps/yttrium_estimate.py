"""Yttrium channel: separate estimate, NOT a MATCH model output.

Months of US AI build-out delay from a Chinese yttrium cut that reaches the thermal-barrier coatings of gas turbines
bought for US AI data centres. Every input is a row of yttrium.csv (E rows). Triangular draws (low, mode, high).

delay(H) = E x k x W(H) x (1 - takeover)
  E        = west.src.gas.share x west.src.gas.input_dep   (share of new US AI power that waits on new coated turbines)
  k        = share of the US-AI turbine coating supply actually lost while short
             TC : d_tc x (1 - o_tc)                         (world licence squeeze, not targeted)
             R4 : d_r4 x (1 - reroute) x (1 - o_r4)         (targeted at the OEM coating chains)
  W(H)     = months short inside the first H months = max(0, min(relief, H) - stock)
  relief   = hold: months until non-Chinese oxide (or a qualified alternative coating) covers the turbine slice
             deal: min(hold relief, deal duration)
No catch-up after relief (a delayed turbine slot pushes the queue), as in optics_estimate.py.

Run: python3 yttrium_estimate.py   (numpy only; about a second)
"""
import numpy as np

N, SEED = 20000, 20261112
rng = np.random.default_rng(SEED)
tri = lambda lo, mode, hi: rng.triangular(lo, mode, hi, N)

gas_share = tri(0.20, 0.35, 0.60)      # E01 params/west.csv west.src.gas.share
input_dep = tri(0.30, 0.60, 1.00)      # E02 params/west.csv west.src.gas.input_dep
takeover = tri(0.0, 0.2, 0.5)          # E03 judgement: other power sources / chips-bound slack absorb part
stock = tri(3.0, 9.0, 24.0)            # E04 months; params west.yttrium.stock_months; Japan ~10-12 months (F17)
relief_hold = tri(9.0, 18.0, 36.0)     # E05 months from cut to first usable non-Chinese oxide or qualified coating
deal_len = tri(1.0, 3.0, 9.0)          # E06 months a 2025-style cut lasts before a deal restores flow
d_tc = rng.uniform(0.2, 0.6, N)        # E07 extra depth on today's remaining flow under TC
o_tc = tri(0.7, 0.9, 1.0)              # E08 share of the turbine slice's loss bought back (not targeted; tiny, high value)
d_r4 = tri(0.7, 0.95, 1.0)             # E09 depth on OEM coating chains under R4
reroute = tri(0.0, 0.3, 0.8)           # E10 params west.yttrium.reroute
o_r4 = tri(0.2, 0.6, 0.95)             # E11 outbid under a targeted cut (re-exporter liability, Ann. 2026 No. 1)

E = gas_share * input_dep
k_tc = d_tc * (1 - o_tc)
k_r4 = d_r4 * (1 - reroute) * (1 - o_r4)


def delay(k, relief, H):
    W = np.clip(np.minimum(relief, H) - stock, 0, None)
    return E * k * W * (1 - takeover)


def q(x):
    return f"{np.median(x):.2f} [{np.quantile(x, 0.05):.2f}-{np.quantile(x, 0.95):.2f}]"


rows = []
for case, k in (("TC", k_tc), ("R4", k_r4)):
    for branch, relief in (("hold", relief_hold), ("deal", np.minimum(relief_hold, deal_len))):
        for H, yr in ((24, 2), (48, 4)):
            x = delay(k, relief, H)
            rows.append((case, branch, yr, x))
            print(f"{case} {branch:4s} year {yr}: delay months median [5-95%] = {q(x)}; mean {x.mean():.2f}; "
                  f"P(>0) {np.mean(x > 0):.2f}; P(>1 month) {np.mean(x > 1):.3f}")

print(f"E (exposure) = {q(E)}")
print(f"k TC = {q(k_tc)};  k R4 = {q(k_r4)}")
print(f"P(stock outlasts hold relief) = {np.mean(stock >= relief_hold):.2f}")

# Worst corner: every input at its bad end (not a percentile)
wc = 0.60 * 1.0 * 1.0 * (1 - 0.0) * (1 - 0.0) * (36 - 3) * (1 - 0.0)
print(f"R4 hold worst corner (gas 0.6, dep 1, depth 1, no reroute, no outbid, stock 3, relief 36, no takeover): {wc:.1f} months")

# Dollars, separate estimate: price premium on the oxide the US AI turbines need (new units only)
gw = tri(5.0, 10.0, 15.0)              # E12 GW a year of gas turbines for (mostly US) data centres
kg_gw = tri(20.0, 60.0, 250.0)         # E13 kg Y2O3 per GW of new turbines (my arithmetic, D)
prem = tri(500.0, 1100.0, 1500.0)      # E14 USD/kg ex-China premium over China (F12-F14)
usd_m = gw * kg_gw * prem / 1e6
print(f"Y2O3 tonnes a year for data-centre turbines = {q(gw * kg_gw / 1000)}")
print(f"Price premium, USD m a year = {q(usd_m)}")

# Scale of delay in dollars (deferred spending, not loss): big-four capex 730bn/yr (optics.csv F27, C)
for case, branch, yr, x in rows:
    if yr == 2 and branch == "hold":
        print(f"{case} hold year 2: deferred big-four capex at 730bn/yr, USD bn = {q(x * 730 / 12)}")
