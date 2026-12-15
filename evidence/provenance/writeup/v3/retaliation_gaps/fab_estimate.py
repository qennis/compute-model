"""Western fab and HBM materials: a separate estimate, NOT a MATCH model output.

Months of US AI build-out delay if China cuts the materials that non-Chinese fabs (TSMC incl. Arizona, Samsung,
SK hynix, Micron, Intel) need for AI accelerators and HBM. Rough arithmetic with triangular draws (low, mode, high);
every input is an E.* row in fab.csv. Deterministic (seed 20261112), 20,000 draws, about a second, a few MB.
Run: python3 -I fab_estimate.py > fab_estimate_output.txt

Flow channels (WF6/tungsten, HF/fluorochemicals, yttria coatings, neon), per draw and month m after the cut:
  short(m) = share at risk x depth x max(0, 1 - m / R)       material short, recovering linearly by month R;
             0 while chain stocks last (m < S); 0 after a deal (m >= T) in the "deal" branch
  ai(m)    = short(m) x essential x (1 - protect)            share of AI wafer output lost (fabs steer the shortage
                                                              onto NAND, commodity DRAM and mature logic first)
  chips land in service L months later; months that land after the horizon are not counted
  delay    = sum over months of ai(m) x bind                 bind: share of a chip shortfall that becomes a compute
                                                              shortfall (the rest is absorbed by the chip margin
                                                              over power)
Channels combined month by month as 1 - prod(1 - ai_c) (shortfalls on different wafers; the max would be lower).
Tool channel (rare-earth magnets in fab tools, slowing new fab and HBM capacity):
  delay_Y  = k x c x G_Y x bind x share of the window's tool shipments that fall in the shortage
  k: months of tool-delivery slip; c: share of AI chip output growth from new capacity; G_Y: growth of AI chip output
  from month 9 (install and ramp) to 12Y, at annual rate g.
No catch-up after recovery, no growth in the addition rate inside the flow channels (both would make delays smaller).
"""
import numpy as np

N = 20_000
rng = np.random.default_rng(20261112)


def tri(lo, mode, hi):
    return rng.triangular(lo, mode, hi, N) if hi > lo else np.full(N, float(mode))


M = np.arange(0, 60) + 0.5  # mid-month


def ai_path(share, depth, S, R, ess, protect, t_end=None):
    m = M[:, None]
    short = share * depth * np.clip(1 - m / R, 0, None) * (m >= S)
    if t_end is not None:
        short = short * (m < t_end)
    return np.clip(short * ess * (1 - protect), 0, 1)          # months x draws


def delay(path, L, bind, horizon):
    land = M[:, None] + L
    return (path * (land < horizon)).sum(axis=0) * bind


def q(x):
    return np.percentile(x, [5, 50, 95])


# ---- common rows -------------------------------------------------------------------------------------------------
bind = tri(0.3, 0.7, 1.0)          # E.bind
L = tri(3, 9, 18)                  # E.lead (west.hw.chips.lead_q 1/3/6 quarters)
dc_depth_TC = None                 # TC depth drawn per channel on one shared quantile, as the model does
u = rng.random(N)
def tc_depth(u):                   # retal.TC.depth 0.15 / 0.75 / 1 (triangular inverse CDF on a shared quantile)
    lo, mo, hi = 0.15, 0.75, 1.0
    fc = (mo - lo) / (hi - lo)
    return np.where(u < fc, lo + np.sqrt(u * (hi - lo) * (mo - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mo)))
dTC = tc_depth(u)
T_TC = tri(1, 2.5, 4)              # E.deal.TC
T_R4 = tri(1, 3, 6)                # E.deal.R4

# ---- channel inputs ----------------------------------------------------------------------------------------------
# WF6 / tungsten
w_feed = tri(0.6, 0.8, 0.95)       # E.w.feed: share of non-Chinese WF6 resting on Chinese tungsten feed (B18 proposal)
w_pre = tri(0.1, 0.45, 0.9)        # E.w.pre: already withheld today (west.tungsten.pre_cut)
w_rer_TC = tri(0, 0.4, 1.0)        # E.w.reroute.TC (west.tungsten.reroute)
w_rer_R4 = tri(0, 0.2, 0.5)        # E.w.reroute.R4 (cascade 1: third-country route targeted)
w_gas = tri(0.03, 0.06, 0.12)      # E.w.cngas: Chinese WF6 gas as share of non-China fabs' supply (R4 only)
w_S = tri(2, 5, 8)                 # E.w.stock (B: Japanese makers ran 5-6 months)
w_R = tri(6, 12, 24)               # E.w.R
w_ess = tri(0.7, 0.9, 1.0)         # E.w.ess
w_p_TC = tri(0.5, 0.8, 0.95)       # E.protect.TC
w_p_R4 = tri(0.3, 0.6, 0.85)       # E.protect.R4
# HF and fluorochemicals (NF3, etch gases); R4 only (no control on fluorspar or HF exists)
h_cn = tri(0.48, 0.8, 0.95)        # E.h.cn (west.hf.china_share)
h_rer = tri(0, 0.2, 0.5)           # E.h.reroute
h_S = tri(1, 2, 4)                 # E.h.stock
h_R = tri(6, 12, 24)               # E.h.R (B10: 2/4/8 quarters)
h_ess = tri(0.5, 0.8, 1.0)         # E.h.ess
h_p = tri(0.3, 0.6, 0.85)          # E.protect.R4
# Yttria / YF3 chamber coatings
y_cn = tri(0.8, 0.9, 1.0)          # E.y.cn
y_pre = tri(0.3, 0.6, 0.9)         # E.y.pre (already withheld; Japan near zero, US ~2/3 of obligations)
y_rer = tri(0, 0.1, 0.3)           # E.y.reroute
y_S = tri(3, 6, 12)                # E.y.stock (inventory plus coating life left on parts in service)
y_R = tri(12, 24, 36)              # E.y.R (no non-Chinese oxide before 2028)
y_ess = tri(0.1, 0.3, 0.6)         # E.y.ess (alternative coatings, longer part life, more particles)
y_p_TC = tri(0.3, 0.6, 0.85)       # E.y.protect
y_p_R4 = tri(0.2, 0.5, 0.8)
# Neon and rare gases; R4 only
n_cn = tri(0.3, 0.5, 0.8)          # E.n.cn
n_rer = tri(0, 0.2, 0.5)
n_S = tri(2, 4, 8)                 # E.n.stock
n_R = tri(3, 6, 12)                # E.n.R (2022: replaced within a year)
n_ess = tri(0.2, 0.5, 0.8)         # E.n.ess (recycling, lower purge)
n_p = tri(0.3, 0.6, 0.85)
# Rare-earth magnets in fab tools
k_TC = tri(0, 0.25, 1)             # E.k.TC months of tool slip
k_R4 = tri(0.25, 1, 3)             # E.k.R4
c_new = tri(0.5, 0.7, 0.9)         # E.c_new
g = tri(0.3, 0.5, 0.8)             # E.g
mag_S = tri(3, 6, 12)              # E.mag.stock
mag_R = tri(12, 24, 48)            # E.mag.R

out = []
res = {}
for case in ["TC", "R4"]:
    for branch in ["holds", "deal"]:
        T = None if branch == "holds" else (T_TC if case == "TC" else T_R4)
        if case == "TC":
            paths = {
                "wf6": ai_path(w_feed * (1 - w_pre) * (1 - w_rer_TC), dTC, w_S, w_R, w_ess, w_p_TC, T),
                "yttria": ai_path(y_cn * (1 - y_pre), dTC, y_S, y_R, y_ess, y_p_TC, T),
            }
            k = k_TC
        else:
            paths = {
                "wf6": ai_path(np.minimum(1, w_feed * (1 - w_rer_R4) + w_gas), 1.0, w_S, w_R, w_ess, w_p_R4, T),
                "hf": ai_path(h_cn * (1 - h_rer), 1.0, h_S, h_R, h_ess, h_p, T),
                "yttria": ai_path(y_cn * (1 - y_rer), 1.0, y_S, y_R, y_ess, y_p_R4, T),
                "neon": ai_path(n_cn * (1 - n_rer), 1.0, n_S, n_R, n_ess, n_p, T),
            }
            k = k_R4
        # magnets: tool shipments slip only while the magnet shortage lasts (after stocks, before recovery or a deal)
        end = mag_R if T is None else np.minimum(mag_R, T)
        dur = np.clip(end - mag_S, 0, None)
        union = 1 - np.prod([1 - p for p in paths.values()], axis=0)
        new_only = ["yttria"] if case == "TC" else ["yttria", "neon"]   # not in the model at all
        union_new = 1 - np.prod([1 - paths[c] for c in new_only], axis=0)
        for Y in (2, 4):
            H = 12 * Y
            G = (1 + g) ** (np.clip(H - 9, 0, None) / 12) - 1
            mag = k * c_new * G * bind * np.clip(dur / (H - 9), 0, 1)
            per = {c: delay(p, L, bind, H) for c, p in paths.items()}
            per["magnets_tools"] = mag
            per["all"] = delay(union, L, bind, H) + mag
            per["not_in_model"] = delay(union_new, L, bind, H) + mag
            for c, v in per.items():
                lo, md, hi = q(v)
                res[(case, branch, Y, c)] = (md, lo, hi)
                out.append(f"{case:3s} {branch:5s} y{Y} {c:14s} median {md:5.2f}  [5-95%] {lo:5.2f}-{hi:5.2f}"
                           f"  P(>1 month) {np.mean(v > 1):.3f}")

print("Separate estimate, NOT a MATCH model output. Months of US AI build-out delay (fab and HBM materials).")
print(f"draws {N}, seed 20261112")
print("\n".join(out))

# ---- dollars: WF6 price premium attributable to US AI chips (the only material with a sourced price path) -----------
wf6_t = tri(8000, 9000, 10000)        # E.wf6.world_t
nonchina_use = tri(0.5, 0.6, 0.7)     # E.wf6.nonchina_use
p0 = 300_000 / 7.1 / 1e9              # USD bn per t at early-2026 spot (F.wf6.price)
prem = {"TC": tri(0.5, 2, 4), "R4": tri(2, 4, 8)}   # E.wf6.prem: multiple of p0 added, on top of 2026's rise
ai_share = tri(0.05, 0.15, 0.4)       # west.hf.dc_share, used for WF6 too
us_share = tri(0.5, 0.6, 0.7)
print("\nWF6 price premium attributable to US AI chips, USD bn a year (separate estimate):")
for case in ["TC", "R4"]:
    v = wf6_t * nonchina_use * p0 * prem[case] * ai_share * us_share
    lo, md, hi = q(v)
    print(f"{case}: median {md:.3f} [5-95%] {lo:.3f}-{hi:.3f}")
cap = 730 / 12
print(f"\nScale: one month of big-four capex = USD {cap:.0f}bn (deferred, not lost).")
