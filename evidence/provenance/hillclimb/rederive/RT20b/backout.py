"""RT20b: the deployment back-out. Installed domestic AI accelerators -> packages -> compute dies -> wafers -> a LOWER BOUND on the
AI share of SMIC's advanced lines (the logic part of fleet.logic.ai_use_share), 2025-26 and as a path.
Arithmetic only; every input is a cited evidence row (ids in comments) or a stated assumption. Conventions follow RT17/wafer_split.py
(gross dies per wafer, die areas, yields 0.3-0.5, SemiAnalysis capacity, CTS scanner weights).
Run: python3 backout.py > backout_out.txt"""
import math


def dpw(area_mm2, d=300.0):
    """Gross dies per 300 mm wafer (standard approximation, no edge exclusion): RT17/wafer_split.py's function."""
    return math.pi * (d / 2) ** 2 / area_mm2 - math.pi * d / math.sqrt(2 * area_mm2)


def wafers(dies, area, y):
    """Wafer starts needed for `dies` good dies."""
    return dies / (dpw(area) * y)


# ---------------------------------------------------------------------------------------------------------------------------------
print("== 1. Named deployments and tenders (cards = accelerator packages). Never added to the aggregates of section 2: they are subsets")
CARDS_PER_SERVER = 8   # RT20b-008 (China Telecom spec 'GPU>=8'); ASSUMED for the other operators' AI training servers
named = [
    # (label, cards, year, chip class, evidence, kind)
    ("China Telecom 2023-24, G series 1,977 servers x8",        1977 * CARDS_PER_SERVER, 2023, "910B", "RT20b-009,008", "tender"),
    ("China Mobile 2023-24 pkg 12, 1,250 servers x8",           1250 * CARDS_PER_SERVER, 2024, "910B", "RT20b-012", "tender"),
    ("China Unicom 2024, 2,503 servers x8",                     2503 * CARDS_PER_SERVER, 2024, "910B", "RT20b-011", "tender"),
    ("China Mobile 2024-25 pkg 1, 7,994 servers x8",            7994 * CARDS_PER_SERVER, 2024, "910B/C", "RT20b-010", "tender"),
    ("China Mobile 2026-27 supernodes, 6,208 cards (CANN)",     6208, 2026, "910C or 950", "RT20b-004", "tender"),
    ("China Mobile new-generation supernodes, 20,480 cards",    20480, 2026, "950 (not stated)", "RT20b-005,006", "tender"),
    ("Shaoguan (Greater Bay Area) 30 x 384 supernodes",         30 * 384, 2026, "910C", "Q4-2-044", "deployed"),
    ("China Mobile Beijing 950DT supernode, 1,024 cards",       1024, 2026, "950DT", "RT20b-007", "deployed"),
]
tot = 0
for lab, n, yr, chip, ev, kind in named:
    tot += n
    print(f"  {yr} {kind:8s} {n:>7,d} cards  {chip:17s} {lab}  [{ev}]")
print(f"  total named: {tot:,d} cards (2023-26)")
print("  not counted (no card count in the record): China Mobile 2025-26 inference servers, 7,058 units of which the CANN packages")
print("    are RMB 3.4bn of 5.1bn (RT20b-003); Huakun Zhenyu's 640 liquid-cooled nodes at Hohhot in 2023 (RT20b-013) are a DELIVERY")
print("    under a China Mobile tender, not extra cards (the double-count case: tender and deployment of one cluster).")
named_950 = 20480 + 1024
print(f"  of which 950-class at most {named_950:,d} cards (the 6,208 are left out: chip not stated)")

# ---------------------------------------------------------------------------------------------------------------------------------
print("== 2. Aggregates (the bound is built on these, one series at a time, never summed with section 1)")
# Epoch packages shipped: 910B 400k 2024 (Q4-1-001), 200k 2025 (Q4-1-003); 910C 50k 2024 (Q4-1-002), 600k 2025 (Q4-1-004),
# 427,971 2026H1 (Q4-1-005); 950PR 138k (108k-168k) 2026Q2 (Q4-1-006).
e910b = {"2024": 400e3, "2025": 200e3, "2026H1": 0.0}
e910c = {"2024": 50e3, "2025": 600e3, "2026H1": 427971.0}
e950_q2, e950_q2_p5 = 138e3, 108e3
# IDC via Reuters: Huawei 812k cards 2025 (Q4-1-019, Q4-1-042); 300k 2025H1 and 572k 2026H1 (Q4-1-035).
idc_hw = {"2025": 812e3, "2026H1": 572e3}
print(f"  Epoch Ascend packages: 2024 {e910b['2024']+e910c['2024']:,.0f}; 2025 {e910b['2025']+e910c['2025']:,.0f}; 2026H1 {e910c['2026H1']+e950_q2:,.0f} (910C {e910c['2026H1']:,.0f} + 950PR {e950_q2:,.0f})")
print(f"  IDC Huawei cards:      2025 {idc_hw['2025']:,.0f}; 2026H1 {idc_hw['2026H1']:,.0f}  (Epoch/IDC 2026H1 = {(e910c['2026H1']+e950_q2)/idc_hw['2026H1']:.3f})")
cum = e910b["2024"] + e910c["2024"] + idc_hw["2025"] + idc_hw["2026H1"]
print(f"  cumulative Huawei to 2026-06: {cum:,.0f} (Epoch 2024 + IDC 2025 + IDC 2026H1); named deployments are {tot/cum:.1%} of it")
# Huawei's own count of 384-card (910C) supernodes: >300 on 2025-09-18 (Q4-2-026-c1), 750+ on 2026-07-17 (RT20b-001), >1,000 on 2026-09-17 (Q6-2-026, Q4-4-009).
for d, n in (("2025-09-18", 300), ("2026-07-17", 750), ("2026-09-17", 1000)):
    print(f"  384-card supernodes {d}: >{n} = up to {n*384:,d} 910C packages (a pod holds UP TO 384: Q4-4-005)")
print(f"  check: 1,000 x 384 = 384,000 <= Epoch cumulative 910C {sum(e910c.values()):,.0f}: supernodes are a subset of shipments, not an addition")
print(f"  pace: (750-300) pods in 10 months = {(750-300)*384/10:,.0f} 910C a month; (1000-750) in 2 months = {(1000-750)*384/2:,.0f} a month")

# ---------------------------------------------------------------------------------------------------------------------------------
print("== 3. Whose dies? The TSMC die bank against the installed 910B/910C base")
BANK = 2.9e6          # RASC-023 (SemiAnalysis, B): 'more than 2.9M Ascend die'; RASC-025 (CSIS, B): more than 2M 910B dies
d_epoch = sum(e910b.values()) * 1 + sum(e910c.values()) * 2       # 910B one die, 910C two dies (Q2-C-011; RVOL-010)
# the die-heaviest mix the shipment record allows: every IDC 2025 card a 910C; 2026H1 IDC less Epoch's 950PR all 910C
d_max = (e910b["2024"] + 2 * e910c["2024"]) + 2 * idc_hw["2025"] + 2 * (idc_hw["2026H1"] - e950_q2_p5)
print(f"  910-class dies in packages shipped to 2026-06: Epoch mix {d_epoch/1e6:.2f}M; die-heaviest mix {d_max/1e6:.2f}M; die bank >{BANK/1e6:.1f}M")
print(f"  -> SMIC-made 910-class dies FORCED by the installed base: {max(0, d_epoch-BANK)/1e6:.2f}M (Epoch mix), {max(0, d_max-BANK)/1e6:.2f}M (heaviest mix)")
print("  every 910B/910C torn down so far carried TSMC dies (RASC-020, RASC-021). So the installed 910-class base proves NO SMIC wafer.")
# sensitivity: the bank at CSIS's 'more than 2 million' (RASC-025) instead of SemiAnalysis's 'more than 2.9M'
d_max_hi = (500e3 + 2 * 100e3) + 2 * idc_hw["2025"] + 2 * (idc_hw["2026H1"] - e950_q2_p5)   # Epoch's 2024 HIGHS (Q4-1-001/002)
print(f"  sensitivity, heaviest mix with Epoch's 2024 highs (910B 500k, 910C 100k): {d_max_hi/1e6:.2f}M dies, forcing {max(0, d_max_hi-BANK)/1e6:.2f}M. So 0.15M is not a ceiling.")
print(f"  headroom: the bank exceeds the Epoch-mix dies by {(BANK-d_epoch)/1e6:.2f}M ({(BANK-d_epoch)/BANK:.0%}). Pre-2024 910B, scrap, bad dies and stock all eat into it: zero is a floor, by a thin margin.")
forced_2m = d_epoch - 2.0e6
print(f"  sensitivity, bank at 2.0M (RASC-025's floor): {forced_2m/1e6:.2f}M SMIC-made dies forced by mid-2026 = "
      f"{wafers(forced_2m, 665, 0.5)/18:,.0f} wafer starts a month over 18 months (665 mm2, RVOL-010; yield 0.5). NOT in the bound: both sources say 'more than'.")
print(f"  the bank is {d_epoch/BANK:.0%} used by mid-2026 on the Epoch mix (SemiAnalysis: runs out about mid-2026, RASC-024):")
print("  from 2026H2 every Ascend installed needs a domestically made die. That is a statement about what comes next, not a count.")

# ---------------------------------------------------------------------------------------------------------------------------------
print("== 4. Dies -> wafers: the lower bound")
A950, A_CAMB_LO, A_CAMB = 410.0, 410.0, 700.0   # RASC-014 (C); Cambricon die area is NOT in the record: 700 = RT17's reading of
#                                                 J.P. Morgan's 'large chips' (RT17-006), 410 = the 950's die, used as the floor
DIES_950 = 2                                     # RASC-001 (A): 2 AI dies per 950 package
print(f"  gross dies per wafer: 410 mm2 {dpw(410):.1f}; 700 mm2 {dpw(700):.1f}; 665 mm2 {dpw(665):.1f}")
# Cambricon: 117,436 units sold and 127,673 produced in FY2025, all lines (Q4-1-009, A); cloud about 110k (Q4-1-007, B);
# IDC 116k 2025 (Q4-1-020); 2026H1 5% of 2.008M (RT20b-016, Q4-1-034). One compute die a unit ASSUMED. Fab SMIC N+2 per TrendForce (Q3-D-029, C).
camb_2025, camb_2026h1 = 110e3, 0.05 * 2.008e6
print(f"  Cambricon units: 2025 {camb_2025:,.0f}; 2026H1 {camb_2026h1:,.0f}")

def row(label, dies_950, dies_camb, months, a_camb):
    out = []
    for y in (0.7, 0.5, 0.3):
        w = wafers(dies_950, A950, y) + wafers(dies_camb, a_camb, y)
        out.append(w / months)
    print(f"  {label}: {out[0]:,.0f} / {out[1]:,.0f} / {out[2]:,.0f} wafer starts a month at yield 0.7 / 0.5 / 0.3")
    return out

print(" T0 = products whose maker states domestic fabrication and that the record counts as shipped: Ascend 950 only (RASC-003, A)")
t0_2025 = [0.0, 0.0, 0.0]
print("  calendar 2025 installs: 0 (no 950 shipped; 910-class covered by the die bank)")
t0_yr = row("four quarters to 2026Q2, Epoch 5th pct 108k 950PR", e950_q2_p5 * DIES_950, 0, 12, A_CAMB_LO)
t0_yr_med = row("four quarters to 2026Q2, Epoch median 138k 950PR ", e950_q2 * DIES_950, 0, 12, A_CAMB_LO)
t0_q = row("2026Q2 alone as a run-rate (median 138k in 3 months)", e950_q2 * DIES_950, 0, 3, A_CAMB_LO)
print(f"  at yield 0.63 (RT20c's top for the 410 mm2 die): floor {wafers(e950_q2_p5 * DIES_950, A950, 0.63)/12:,.0f} a month = {wafers(e950_q2_p5 * DIES_950, A950, 0.63)/12/80000:.4f} of 80k. Yield 0.5 is RT17's top, not the fewest-wafers case.")
print("   (the run-rate reading assumes no pre-launch build of dies; mass production was due to begin in April 2026, RT20b-014, so it is NOT a floor)")
print(" T1 = T0 + Cambricon (fab per trade press, C; die area assumed)")
t1_2025_lo = row("calendar 2025, Cambricon 110k at 410 mm2", 0, camb_2025, 12, A_CAMB_LO)
t1_2025 = row("calendar 2025, Cambricon 110k at 700 mm2", 0, camb_2025, 12, A_CAMB)
t1_yr = row("four quarters to 2026Q2, 950 median + Cambricon 155k at 700 mm2", e950_q2 * DIES_950, camb_2025 / 2 + camb_2026h1, 12, A_CAMB)
t1_q = row("2026Q2 run-rate, 950 median + Cambricon 50k a quarter at 700 mm2", e950_q2 * DIES_950, camb_2026h1 / 2, 3, A_CAMB)
print(" T2 (sensitivity, NOT in the bound): other domestic designers, 2025 IDC cards, if all were made at SMIC")
# IDC 2025 (Q4-1-042): T-Head 265k, Kunlunxin 116k, Hygon/MetaX/Iluvatar 5/4/3% of 1.65M, remainder to 1.65M. No fab or die-area record:
others_2025 = 1.65e6 - 812e3 - 116e3
for a in (300.0, 500.0):
    print(f"  {others_2025:,.0f} cards, one die each, {a:.0f} mm2 (ASSUMED), yield 0.5: {wafers(others_2025, a, 0.5)/12:,.0f} wafer starts a month")

# ---------------------------------------------------------------------------------------------------------------------------------
print("== 5. The lower bound as a share")
CAP = {"end-2025": 45000, "2026": 60000, "2027": 80000}     # SemiAnalysis 7nm-and-below capacity (RVOL-006)
W = dict(smic=24, cxmt=33, gd=6)                             # CTS scanner medians (C4-P03), as RT17
LAG_MONTHS = 8                                               # wafer start to packaged Ascend, J.P. Morgan via Tom's Hardware (RT20b-015)
print(f"  timing: an install in quarter Q is a wafer started about {LAG_MONTHS} months earlier. Installs to 2026Q2 measure starts to about 2025Q4,")
print("  five quarters before the row's 2027Q1 reading. The record of installs cannot see wafer starts after about 2026Q1.")

def shares(label, w):
    s = "  " + label + ": "
    s += "; ".join(f"/{c/1e3:.0f}k {w/c:.4f}" for c in CAP.values())
    print(s)

for lab, vec in (("T0 2025", t0_2025), ("T0 4Q to 2026Q2 (p5)", t0_yr), ("T0 4Q to 2026Q2 (median)", t0_yr_med), ("T0 2026Q2 run-rate", t0_q),
                 ("T1 2025 (410 mm2)", t1_2025_lo), ("T1 2025 (700 mm2)", t1_2025), ("T1 4Q to 2026Q2", t1_yr), ("T1 2026Q2 run-rate", t1_q)):
    for y, w in zip((0.7, 0.5, 0.3), vec):
        shares(f"{lab:26s} yield {y}", w)

def pooled(a_smic, a_cxmt, a_gd):
    return (W["smic"] * a_smic + W["cxmt"] * a_cxmt + W["gd"] * a_gd) / sum(W.values())

print("  pooled over the AI fabs (SMIC 24, CXMT 33, Guangdong 6). This route says nothing about CXMT or the Guangdong fabs:")
for lab, w, cap in (("floor: T0 4Q to 2026Q2 (p5), yield 0.5, over 2027 capacity", t0_yr[1], 80000),
                    ("T1 4Q to 2026Q2, yield 0.5, over end-2025 capacity", t1_yr[1], 45000),
                    ("T1 2026Q2 run-rate, yield 0.5, over end-2025 capacity", t1_q[1], 45000),
                    ("T1 2026Q2 run-rate, yield 0.5, over 2026 capacity", t1_q[1], 60000),
                    ("T1 2026Q2 run-rate, yield 0.3, over end-2025 capacity", t1_q[2], 45000)):
    a = w / cap
    print(f"  {lab}: a_SMIC {a:.4f}; logic fabs (SMIC+Guangdong, Guangdong 0) {a*24/30:.4f}; pooled, CXMT 0 {pooled(a,0,0):.4f}; pooled, CXMT 0.086 (RAIU-G12, RT17's low) {pooled(a,0.086,0):.4f}")

# ---------------------------------------------------------------------------------------------------------------------------------
print("== 6. The path IF the stated plans are met (plans and forecasts, NOT installs, so NOT part of the bound)")
# Reuters: Huawei plans about 750k 950PR in 2026, full shipments in 2026H2 (RT20b-014, RHBM2-029). Epoch 2026 median 1.5M Ascend =
# 750k 950PR + 430k 910C + 320k 950DT (RHBM2-013, Q4-1-038). Cambricon targets 500k in 2026 (RT20b-017, Q3-D-029).
p950_2026 = 750e3 + 320e3
h2_950 = p950_2026 - e950_q2                      # 950 packages left for 2026H2 on Epoch's median
print(f"  2026 950 packages on Epoch's median: {p950_2026:,.0f}; shipped by Q2 {e950_q2:,.0f}; left for 2026H2 {h2_950:,.0f} (run-rate {2*h2_950:,.0f} a year)")
for lab, pk, camb in (("calendar 2026 (950 1.07M + Cambricon 300k)", p950_2026, 300e3), ("2026H2 run-rate (950 1.86M a year + Cambricon 500k)", 2 * h2_950, 500e3)):
    for y in (0.7, 0.5, 0.3, 0.2):
        w = (wafers(pk * DIES_950, A950, y) + wafers(camb, A_CAMB, y)) / 12
        print(f"  {lab}, yield {y}: {w/1e3:.1f}k wafer starts a month = {w/60000:.3f} of 60k, {w/80000:.3f} of 80k")
print("  Morgan Stanley's 13k a month for 2026 (RVOL-013) needs yield near 0.2 on the 2026H2 run-rate. That is below RT20c's area-scaled")
print("  range for the 410 mm2 die (0.32-0.63, RT20c-021), so the gap between the 0.10 and 0.22 readings is in volume or definition")
print("  (capacity allocation against die output), not in yield. CTS's 2.5-4.2k (RMGR-101) is the 950 at Epoch's calendar-2026 volume and")
print("  yield 0.5-0.3. T1 adds Cambricon on trade press (C): the 950-only tier T0 is the proof, T1 a plausible floor.")
