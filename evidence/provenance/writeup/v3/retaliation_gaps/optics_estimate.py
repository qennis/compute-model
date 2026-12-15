"""Optical transceivers: a separate estimate, NOT a MATCH model output.

Months of US AI build-out delay and dollars if China cuts finished optical modules or the Chinese-made parts inside them.
Rough arithmetic with triangular draws (low, mode, high); every input is a row in optics.csv (E.* rows).
Deterministic (seed 20261112), 20,000 draws, a second or two, a few MB. Run: python3 -I optics_estimate.py

Delay arithmetic (per draw):
  loss(m)  = share at risk x depth x max(0, 1 - m / R)   for month m after the cut, once stocks (s months) are used up;
             0 after a deal (month T_deal) in the "deal" variant
  lost     = sum over months of loss(m)                   (months of US AI additions that cannot be networked)
  delay    = lost x (1 - outbid) x essential              (months behind, at the addition rate of the time)
No catch-up after supply recovers and no growth in the addition rate (both would make the delay smaller); see optics.md.
"""
import numpy as np

N = 20_000
rng = np.random.default_rng(20261112)


def tri(lo, mode, hi):
    return rng.triangular(lo, mode, hi, N)


MONTHS = np.arange(0, 48) + 0.5           # mid-month


def lost_months(share, depth, stock, R, t_end=None, horizon=24):
    m = MONTHS[MONTHS < horizon][:, None]
    loss = share * depth * np.clip(1 - m / R, 0, None) * (m > stock)
    if t_end is not None:
        loss = loss * (m < t_end)
    return loss.sum(axis=0)


def q(x):
    return np.percentile(x, [5, 50, 95])


out = []

# ---- common rows ----
essential = tri(0.2, 0.6, 1.0)            # E.essential: compute lost per unit of missing optics (model row west.hw.optics.essential)
us_spend = 7.7 * 4 * tri(0.5, 0.6, 0.7)  # USD bn a year: Cignal USD 7.7bn a quarter x US share of demand (E.us_share)

# ---- TC: licence squeeze on Chinese-made parts wherever modules are made: passives (TFC-type) and isolator assembly
# beyond the crystal. NOT InP substrates or Faraday/garnet crystals: the model's TC already cuts inp and faraday
# (verify.md H2, 2026-11-12; before: 0.1/0.3/0.6 with isolators, rotators and InP inside) ----
a_tc = tri(0.05, 0.15, 0.4)               # E.tc.at_risk
d_tc = tri(0.15, 0.4, 0.75)               # E.tc.depth
s_tc = tri(0.5, 1.5, 3.0)                 # E.stock_months
R_tc = tri(4, 9, 18)                      # E.tc.recover_months
o_tc = tri(0.0, 0.3, 0.6)                 # E.tc.outbid
T_deal_tc = tri(1, 2.5, 4)                # E.deal_months
p_tc = tri(0.05, 0.15, 0.4)               # E.tc.premium

# ---- R4: firm-level stop of Chinese-HQ makers (incl. offshore plants) to US AI buyers, plus all Chinese-made parts ----
c_r4 = tri(0.4, 0.6, 0.7)                 # E.r4.china_hq_share (B10-002)
reach = tri(0.4, 0.75, 1.0)               # E.r4.reach
emb = tri(0.05, 0.2, 0.4)                 # E.r4.embedded: share of non-Chinese-HQ modules held up by Chinese-made parts
R_mod = tri(12, 18, 36)                   # E.r4.recover_months (Counterpoint 12-24, Cignal 'years')
R_par = R_tc                              # parts recover as in TC
o_r4 = tri(0.0, 0.25, 0.45)               # E.r4.outbid (reshuffle ceiling 0.44, derived in optics.md)
T_deal_r4 = tri(1, 3, 6)                  # E.r4.deal_months
p_r4 = tri(0.2, 0.5, 1.0)                 # E.r4.premium

for horizon, label in [(24, "y2"), (48, "y4")]:
    for case in ["holds", "deal"]:
        # TC
        tend = T_deal_tc if case == "deal" else None
        L = lost_months(a_tc, d_tc, s_tc, R_tc, tend, horizon)
        dly = L * (1 - o_tc) * essential
        dur = np.minimum(R_tc, T_deal_tc) if case == "deal" else R_tc
        # premium on the squeezed share of spend, x1.5 for spill-over to unsqueezed supply (judgement, E.tc.spill)
        usd = us_spend * a_tc * d_tc * p_tc * 1.5 * np.minimum(dur, horizon) / 12
        out.append(("TC", case, label, *q(dly), *q(usd)))
        # R4
        tend = T_deal_r4 if case == "deal" else None
        Ld = lost_months(c_r4 * reach, 1.0, s_tc, R_mod, tend, horizon)
        Le = lost_months((1 - c_r4) * emb, 1.0, s_tc, R_par, tend, horizon)
        dly = (Ld + Le) * (1 - o_r4) * essential
        dur = np.minimum(R_mod, T_deal_r4) if case == "deal" else R_mod
        usd = us_spend * p_r4 * np.minimum(dur, horizon) / 12 * (1 - c_r4 * reach)   # premium on what is still bought
        out.append(("R4", case, label, *q(dly), *q(usd)))

print("case,variant,horizon,delay_p05,delay_p50,delay_p95,usd_bn_p05,usd_bn_p50,usd_bn_p95")
for r in out:
    print(",".join([r[0], r[1], r[2]] + [f"{v:.2f}" for v in r[3:]]))

# reshuffle ceiling for R4 outbidding (central values)
u, c = 0.6, 0.6
nonchina_world = 1 - c * 1.0          # world supply outside Chinese-HQ makers, if world shares equal US shares
us_from_nonchina = u * (1 - c)
spare_to_us = nonchina_world - us_from_nonchina
print(f"reshuffle: non-Chinese supply held by non-US buyers {spare_to_us:.2f} of world; covers {spare_to_us / (u * c):.2f} of the US loss")
# the same ceiling at the central reach 0.75 (verify.md M2): the US loss is u * c * 0.75
print(f"reshuffle at reach 0.75: covers {spare_to_us / (u * c * 0.75):.2f} of the US loss")
