"""RT20a: the HBM ceiling on AI logic wafers at SMIC's advanced lines (+ Guangdong Huawei-linked fabs), and on fleet.logic.ai_use_share.

Route: HBM available to Chinese AI accelerators (GB) -> logic silicon it can be packaged with (mm2 per GB of HBM, by product) ->
logic dies -> wafer starts at SMIC yields -> share of advanced capacity -> pooled with CXMT's HBM share at CTS's scanner weights.
A CEILING on HBM-carrying packages, not a point estimate. Packages that carry no HBM (950PR/960PR, LPDDR-class memory) are NOT bounded
by HBM and are added as a separate, stated term. Every input is a cited evidence id or a stated assumption (graded in the comments).
Conventions follow RT17/wafer_split.py (same dpw/wpm, same 60k/80k capacity, same C4-P03 weights). Arithmetic only.
Run: python3 ceiling.py
"""
import math

def dpw(area_mm2, d=300.0):
    """Gross dies per 300 mm wafer (RT17 convention, no edge exclusion)."""
    return math.pi * (d / 2) ** 2 / area_mm2 - math.pi * d / math.sqrt(2 * area_mm2)

def wpm(units, area, y):
    """Wafer starts a month for `units` dies a year at die yield y (RT17 convention)."""
    return units / (dpw(area) * y) / 12

C = ("low", "central", "high")   # corners of the CEILING (high = the most AI wafers the HBM supply could support)

# ---------------------------------------------------------------------------------------------------------------------------
# 1. Logic silicon per GB of HBM, by product (mm2 of AI logic die per GB of package HBM)
# ---------------------------------------------------------------------------------------------------------------------------
# 910B: one ~665 mm2 die, 64 GB (4 x 16 GB HBM2E stacks). 910C: two ~665 mm2 dies, 128 GB (8 stacks).
#   GB: Epoch (RT20a-002, B: '300,000 910Bs at 64 GB and 610,000 910Cs at 128 GB'); 910C 128 GB also Q4-4-006 (B); 16 GB stacks
#   RHBM2-010 (B); SemiAnalysis 13M stacks = 1.6M 910C -> 8.1 stacks (RHBM2-006, B). Die area: RVOL-010 (C, ~665), RASC-014 (C, 660x2).
# 950DT: two ~410 mm2 AI dies (RASC-001 A for the count, RASC-014 C for the area), 4 HBM sites (RHBL-001 A, RHBM2-014 B):
#   96 GB = 4 x 24 GB (RT20a-003, B) in 2026, 144 GB (RHBM2-017 A) later. The two IO dies are NOT counted (node unknown: assumption).
# 960DT (2027Q1, RHBM2-026 B): four 410 mm2 dies (RASC-015 C), twice the 950DT's memory (RHBM2-019 A; ROUT-004 B) -> 192-288 GB.
# Other designers (T-Head 810E 96 GB HBM2e, Q4-4-046 C; Moore Threads S5000 80 GB, Q4-4-027 C): die areas unknown; assumed to sit
#   inside the 5.7-10.4 mm2/GB span of Huawei's parts (assumption, D).
mm2_per_gb = {
    "910B": 665 / 64, "910C": 2 * 665 / 128,
    "950DT-96": 2 * 410 / 96, "950DT-144": 2 * 410 / 144,
    "960DT-192": 4 * 410 / 192, "960DT-288": 4 * 410 / 288,
}
print("== 1. AI logic die area per GB of HBM, by product")
for k, v in mm2_per_gb.items():
    print(f"  {k}: {v:.2f} mm2/GB")
HI_RATIO = mm2_per_gb["910C"]          # 10.39: the most logic per GB of any product (910-class)
NEW = {"low": mm2_per_gb["950DT-144"], "central": (mm2_per_gb["950DT-96"] + mm2_per_gb["950DT-144"]) / 2, "high": HI_RATIO}
OLD = {k: HI_RATIO for k in C}          # stockpiled HBM2E only fits 910B/910C-class parts (Epoch, RT20a-003): 10.39 either way

# ---------------------------------------------------------------------------------------------------------------------------
# 2. HBM available to Chinese AI packaging, GB a year (GB of stacks entering packaging; failed packages consume their stacks)
# ---------------------------------------------------------------------------------------------------------------------------
GB16 = 16
# 2a. Pre-control foreign stockpile entering 2026. 13M x 16 GB stacks (RHBM2-005/010, B; Samsung alone 11.4M, RHBM2-004;
#     RASC-035's 11.7M is Tom's Hardware's relay and matches neither SemiAnalysis figure). 80% to Huawei; Huawei used
#     (300k x 64 + 610k x 128) / 0.8 GB in late-2024/2025 (RT20a-002, B) -> remaining 280k 910C (RHBM2-011). Epoch also carries
#     150k 910C of 2025 smuggled + preserved stock into 2026 (430k total, RHBM2-013). The other 20% (2.6M stacks) is held outside
#     Huawei; its use in 2024-25 is not stated (low 0 left, central half, high all). Fully spent in 2026 (RHBM2-012, ROUT-006, B).
total_gb = 13e6 * GB16
hw_left = 0.8 * total_gb - (300e3 * 64 + 610e3 * 128) / 0.8
other = 0.2 * total_gb
stock26 = {"low": hw_left, "central": hw_left + 150e3 * 128 / 0.8 + 0.5 * other, "high": hw_left + 150e3 * 128 / 0.8 + other}
print("== 2. HBM supply (million GB a year)")
print(f"  stockpile: Huawei left entering 2026 {hw_left/1e6:.1f}M GB (= {hw_left*0.8/128/1e3:.0f}k 910C at 0.8 packaging yield;"
      f" Epoch 280k); non-Huawei 20% = {other/1e6:.1f}M GB")
# 2b. Domestic (CXMT + XMC). 2026: SemiAnalysis ~2M stacks (RHBM2-008, B; Tom's relay 2.2M, RHBM2-032) = 32M GB; Epoch's path
#     (64k Huawei wafers at 75% of CXMT + all XMC, XMC = CXMT/10, 359 shipped GB a wafer, Q7-A-039 C) = 29.7M GB shipped
#     = 37M GB at 0.8 packaging. Low: mass production slips out of 2026 (DigiTimes via Digital Today, RT20a-007, C; semi-connect
#     RT20a-008, D: 5k wpm test stage in July 2026) -> 0.5M stacks (judgement, D). High: CXMT's 50k wpm HBM plan for 2026
#     (RMGR-104 C, Q7-A-043 C), ramping 5k -> 50k (mean 27.5k) x 12 x 359 GB / 0.8 (judgement on the ramp, D).
def epoch_dom(huawei_wafers, hw_share_of_cxmt, gb_per_wafer):
    total_wafers = huawei_wafers * 1.1 / (hw_share_of_cxmt + 0.1)    # CXMT C + XMC 0.1C; Huawei takes share*C + 0.1C
    return total_wafers * gb_per_wafer / 0.8, total_wafers
d26_epoch, w26 = epoch_dom(64e3, 0.75, 359)
d28_epoch, w28 = epoch_dom(475e3, 0.65, 589)
w27 = math.sqrt(64e3 * 475e3) * 1.1 / (0.70 + 0.1)                 # 2027 not stated: geometric mid of Huawei wafers (assumption, D)
d27_epoch = w27 * math.sqrt(359 * 589) / 0.8
dom = {
    2026: {"low": 0.5e6 * GB16, "central": (2e6 * GB16 + d26_epoch) / 2, "high": 27.5e3 * 12 * 1.1 * 359 / 0.8},
    # 2027 low: Hana's conditional 3-4M HBM3E stacks (RMISS-013, C) at its low end, read as 16 GB stacks; central: Epoch path;
    # high: 1.5 x central (judgement, D).
    2027: {"low": 3e6 * GB16, "central": d27_epoch, "high": 1.5 * d27_epoch},
    # 2028 low: half the Epoch path (judgement, D: the 2026 slip repeats); central: Epoch (Q7-A-039, Q7-A-037: 100k wpm); high 1.5x.
    2028: {"low": 0.5 * d28_epoch, "central": d28_epoch, "high": 1.5 * d28_epoch},
}
print(f"  domestic, Epoch path: total HBM wafers {w26/1e3:.0f}k / {w27/1e3:.0f}k / {w28/1e3:.0f}k in 2026/27/28 ->"
      f" {d26_epoch/1e6:.0f} / {d27_epoch/1e6:.0f} / {d28_epoch/1e6:.0f}M GB entering packaging")
# 2c. Smuggled / grey market. Epoch 2026: 78k 950DT-96 (RT20a-004, C, 'highly speculative') -> 78k x 96 / 0.8 GB; high 3x
#     (B6-009's high). 2027-28: central flat; high 6x (Herald/The Information Nov 2026: 960DT 'will rely heavily' on Korean HBM,
#     RT20a-011, C; judgement on the multiple, D); low 0.
smug_c = 78e3 * 96 / 0.8
smug = {y: {"low": 0.0, "central": smug_c, "high": (3 if y == 2026 else 6) * smug_c} for y in (2026, 2027, 2028)}

supply = {}
for y in (2026, 2027, 2028):
    supply[y] = {}
    for k in C:
        st = stock26[k] if y == 2026 else 0.0
        supply[y][k] = (st, dom[y][k], smug[y][k])
        print(f"  {y} {k}: stockpile {st/1e6:.0f} + domestic {dom[y][k]/1e6:.0f} + smuggled {smug[y][k]/1e6:.0f}"
              f" = {sum(supply[y][k])/1e6:.0f}M GB")

# ---------------------------------------------------------------------------------------------------------------------------
# 3. Logic dies and wafers. Die inventory carried into 2026 (TSMC die bank >2.9M dies, RASC-023, mostly spent by mid-2026,
#    RASC-024; SMIC 2025 dies left unpackaged for want of HBM, RHBM2-007) lowers 2026 wafer need: low 0.5M, central 0.2M, high 0
#    665 mm2 dies (judgement, D). Yields (die yield on SMIC N+2/N+3 for large dies): Morgan Stanley 910B ~30% 2025, 70% by 2027
#    at the earliest (Q2-3-009, C); CTS 30-50% (RMGR-101, B); N+3/N+4 ~20% (RT17-010, C). Lower yield = more wafers, so the high
#    corner of the ceiling takes the low yield.
# ---------------------------------------------------------------------------------------------------------------------------
YIELD = {2026: {"low": 0.5, "central": 0.4, "high": 0.3},
         2027: {"low": 0.6, "central": 0.45, "high": 0.3},
         2028: {"low": 0.7, "central": 0.5, "high": 0.3}}
INV = {"low": 0.5e6, "central": 0.2e6, "high": 0.0}
# Non-HBM packages (not bounded by HBM): 950PR 750k in 2026 (RHBM2-029 C; RVOL-009 C), two 410 mm2 dies (same die as 950DT,
# RRTL-015 A). 960PR from 2027Q3 (RHBM2-026), four dies, no volume anywhere: 2027-28 central holds 750k two-die-equivalent
# packages, high doubles it (judgement, D).
# Low corner: half the target (375k; the target 'is expected to fall short of demand', RHBM2-029; the 950PR was in mass
# production from 2026Q1, RHBL-007), not 0: a zero would need HiBL to be CXMT HBM (~96M GB for 750k), which the low corner's
# 8M GB of domestic HBM cannot supply (verifier fix 3). Packages are SHIPPED units: starts = shipped / 0.8 packaging yield
# (RT20a-002), consistent with the HBM term, which counts GB entering packaging (verifier fix 3).
PKG_Y = 0.8
PR = {2026: {"low": 375e3, "central": 750e3, "high": 750e3},
      2027: {"low": 375e3, "central": 750e3, "high": 1.5e6},
      2028: {"low": 375e3, "central": 750e3, "high": 1.5e6}}
CAP = {2026: 60e3, 2027: 80e3, 2028: 100e3}   # SMIC 7nm-and-below wspm: SemiAnalysis 60k/80k (RHBM2-009, RVOL-006); 2028 the Nikkei
                                              # ~100k target (RAIU-E03) as the denominator (assumption, D)
GD = 6 / 24                                   # Guangdong fabs' capacity relative to SMIC Shanghai's, CTS scanner medians (C4-P03)
CXMT = {2026: {"low": 10e3 / 350e3, "central": 30e3 / 350e3, "high": 50e3 / 350e3},   # CXMT HBM wafers / DRAM capacity at year end:
        2027: {"low": 30e3 / 420e3, "central": 55e3 / 420e3, "high": 80e3 / 420e3},   # SA path Q7-A-094/037, RAIU-G12/G15; low MS 10k
        2028: {"low": 55e3 / 500e3, "central": 100e3 / 500e3, "high": 150e3 / 500e3}}  # (RAIU-G15 note); high = plan 50k (RMGR-104), then +50%
W = dict(smic=24, cxmt=33, gd=6)              # C4-P03

print("== 3. HBM-bound AI logic wafers, non-HBM term, and shares")
res = {}
for y in (2026, 2027, 2028):
    for k in C:
        st, dm, sm = supply[y][k]
        area_old = st * OLD[k]
        area_new = (dm + sm) * NEW[k]
        inv = INV[k] * 665 if y == 2026 else 0.0
        # wafers: old-style area on 665 mm2 dies, new-style on 410 mm2 dies, at the year's yield
        yv = YIELD[y][k]
        hbm_w = (max(0.0, area_old - inv) / 665) / (dpw(665) * yv) / 12 + (area_new / 410) / (dpw(410) * yv) / 12
        pr_w = wpm(2 * PR[y][k] / PKG_Y, 410, yv)
        ai = hbm_w + pr_w
        smic = ai / CAP[y]                          # all AI logic at SMIC (RT17 basis)
        logic = ai / (CAP[y] * (1 + GD))            # SMIC + Guangdong capacity
        pooled = ((W["smic"] + W["gd"]) * logic + W["cxmt"] * CXMT[y][k]) / sum(W.values())
        res[(y, k)] = dict(hbm_w=hbm_w, pr_w=pr_w, ai=ai, smic=smic, logic=logic, pooled=pooled)
        pk = (area_old / (2 * 665) + area_new / 820) / 1e6
        print(f"  {y} {k}: HBM-bound {hbm_w/1e3:.1f}k wpm (~{pk:.2f}M two-die-equivalent package starts) + non-HBM {pr_w/1e3:.1f}k"
              f" = {ai/1e3:.1f}k wpm | /SMIC {CAP[y]/1e3:.0f}k: {smic:.3f} | /SMIC+GD: {logic:.3f} | CXMT {CXMT[y][k]:.3f}"
              f" | pooled {pooled:.3f}")

print("== 4. The row's read point (2027Q1 ~ mean of the 2026 and 2027 annual flows) and the path")
for k in C:
    p27q1 = (res[(2026, k)]["pooled"] + res[(2027, k)]["pooled"]) / 2
    l27q1 = (res[(2026, k)]["logic"] + res[(2027, k)]["logic"]) / 2
    g = (res[(2028, k)]["pooled"] / res[(2026, k)]["pooled"]) ** (1 / 8) - 1
    gl = (res[(2028, k)]["logic"] / res[(2026, k)]["logic"]) ** (1 / 8) - 1
    # from the model's own start (2027Q1) to the 2028 annual value (read as mid-2028: 6 quarters), and 2027 -> 2028 (4 quarters)
    g_rp = (res[(2028, k)]["pooled"] / p27q1) ** (1 / 6) - 1
    gl_rp = (res[(2028, k)]["logic"] / l27q1) ** (1 / 6) - 1
    g_78 = (res[(2028, k)]["pooled"] / res[(2027, k)]["pooled"]) ** (1 / 4) - 1
    gl_78 = (res[(2028, k)]["logic"] / res[(2027, k)]["logic"]) ** (1 / 4) - 1
    print(f"  {k}: pooled ceiling at 2027Q1 ~{p27q1:.3f} (logic fabs {l27q1:.3f})")
    print(f"     growth a quarter: 2026->2028 pooled {g:.3f}, logic {gl:.3f}; 2027Q1->2028 pooled {g_rp:.3f}, logic {gl_rp:.3f};"
          f" 2027->2028 pooled {g_78:.3f}, logic {gl_78:.3f}")
print("  row: 0.05|0.10|0.33, growth 0|0.04|0.10 a quarter (params/china_fleet.csv:4-5)")

print("== 5. Checks against stated volumes")
print(f"  SemiAnalysis 2026, HBM-limited: ~300k 910C (RT20a-001) = {300e3*128/1e6:.0f}M GB at 128 GB; our 2026 central supply"
      f" {sum(supply[2026]['central'])/1e6:.0f}M GB = {sum(supply[2026]['central'])*0.8/128/1e3:.0f}k 910C-equivalents")
print(f"  Epoch 2026 HBM packages: 430k 910C + 240k + 80k 950DT-96 (RHBM2-013) = {(430e3*128+320e3*96)/1e6:.0f}M GB shipped")
print(f"  Morgan Stanley 2027: 4.8M domestic AI chips (RT20a-009); our 2027 central packages incl. non-HBM:"
      f" {(sum(supply[2027]['central'])*NEW['central']/820*0.8 + 750e3)/1e6:.2f}M two-die-equivalents shipped; high"
      f" {(sum(supply[2027]['high'])*NEW['high']/820*0.8 + 1.5e6)/1e6:.2f}M")
print(f"  Morgan Stanley's own 4.8M chips over its 18k wpm x 12 = {4.8e6/(18e3*12):.1f} chips a wafer"
      f" (two 410 mm2 dies at yield {2*4.8e6/(18e3*12*dpw(410)):.2f}): large packages, not small chips")
print(f"  Morgan Stanley AI wafers at SMIC 13k (2026) / 18k (2027) wpm (RVOL-013) vs our ceiling high"
      f" {res[(2026,'high')]['ai']/1e3:.1f}k / {res[(2027,'high')]['ai']/1e3:.1f}k")
