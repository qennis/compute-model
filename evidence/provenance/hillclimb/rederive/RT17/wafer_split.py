"""RT17: bottom-up wafer split on SMIC's 7nm-class lines and the pooled AI share of the AI fabs (fleet.logic.ai_use_share).
Arithmetic only; every input is a cited evidence row (ids in comments) or a stated assumption. Run: python3 wafer_split.py"""
import math

def dpw(area_mm2, d=300.0):
    """Gross dies per 300 mm wafer (standard approximation, no edge exclusion)."""
    return math.pi * (d / 2) ** 2 / area_mm2 - math.pi * d / math.sqrt(2 * area_mm2)

def wpm(units, area, y):
    """Wafer starts a month for `units` good dies a year."""
    return units / (dpw(area) * y) / 12

print("== 1. Kirin (phone SoC) wafers on SMIC N+2/N+3, 2026")
# Huawei phones: <50M 2025, ~60M plan 2026 (RAIU-G09); IDC 46.7M China 2025 (RAIU-G08). Kirin die 107-140 mm2 (RASC-034, RASC-033, RVOL-024).
# Yield on small dies 50-70% (Q2-3-024 'below 50%' in 2023; RVOL-011 Epoch's 70% assumption).
for units, area, y in [(50e6, 107, 0.70), (60e6, 140, 0.60), (65e6, 140, 0.50)]:
    print(f"  {units/1e6:.0f}M dies, {area} mm2 (DPW {dpw(area):.0f}), yield {y:.2f}: {wpm(units, area, y)/1e3:.1f}k wpm")

print("== 2. AI accelerator wafers on SMIC N+2/N+3, 2026")
A700 = dpw(700)
# JP Morgan via Tom's Hardware (RT17-005): Huawei 800-850k '700 mm2-equivalent' dies in 2026; Cambricon 300-350k large chips (RT17-006).
for lab, units in [("Huawei JPM", 825e3), ("Cambricon JPM", 325e3)]:
    gross = units / A700 / 12
    print(f"  {lab}: {units/1e3:.0f}k dies, DPW(700)={A700:.0f}: gross-die reading {gross/1e3:.2f}k wpm; good-die reading y0.5 {wpm(units,700,.5)/1e3:.2f}k, y0.3 {wpm(units,700,.3)/1e3:.2f}k")
# Epoch/WSJ 1.5M Ascend packages in 2026 (RVOL-008), 950-class two ~410 mm2 dies (RASC-014, RVOL-010); yield 30-50% (Q2-3-009, RMGR-101)
for y in (0.5, 0.3):
    print(f"  Huawei 1.5M packages x2 dies, 410 mm2 (DPW {dpw(410):.0f}), y{y}: {wpm(3e6,410,y)/1e3:.1f}k wpm")
print("  Morgan Stanley (RVOL-013): 7k / 13k / 18k wpm AI wafer starts in 2025 / 2026 / 2027")

lo_ai = 825e3 / A700 / 12 + 325e3 / A700 / 12 + 0          # JPM, GROSS-die reading (the floor; good-die reading is the more natural one), no other designers
ce_ai = wpm(3e6, 410, 0.4) + wpm(325e3, 700, 0.4) + 1000    # Epoch volume, yield 0.4; Cambricon; others 1k (judgement)
hi_ai = 13000                                               # Morgan Stanley 2026: all AI wafers at SMIC (other designers included; verifier fix 4)
print(f"  AI wafers 2026: low {lo_ai/1e3:.1f}k, central {ce_ai/1e3:.1f}k, high {hi_ai/1e3:.1f}k wpm")

print("== 3. SMIC AI share, 2026")
cap = 60000   # SemiAnalysis 2026 advanced capacity (RVOL-006 / RHBM2-009 / B14_fabs-001.2)
kir = {"low": 24000, "central": 17000, "high": 10000}       # Kirin wafers paired against AI so the share's corners are wide
for k, ai in zip(("low", "central", "high"), (lo_ai, ce_ai, hi_ai)):
    print(f"  {k}: AI/capacity {ai/cap:.3f}; AI/(AI+Kirin) starts {ai/(ai+kir[k]):.3f}")
print(f"  MS 2027: 18k/80k = {18/80:.3f}")

print("== 4. Pooled share over the AI fabs (C4-P03 scanner medians: SMIC Shanghai 24, CXMT 33, Guangdong 6)")
w = dict(smic=24, cxmt=33, gd=6)
cases = {"low": (lo_ai/cap, 0.086, 0.2), "central": (ce_ai/cap, 0.11, 0.5), "high": (hi_ai/cap, 0.131, 0.8),
         "central, GD at SMIC's share": (ce_ai/cap, 0.11, ce_ai/cap), "MS 2027": (0.225, 0.131, 0.5)}
for k, (a, c, g) in cases.items():
    s = (w["smic"]*a + w["cxmt"]*c + w["gd"]*g) / sum(w.values())
    print(f"  {k}: a_SMIC {a:.3f}, a_CXMT {c:.3f} (RAIU-G12 0.086/0.131), a_GD {g:.2f} (judgement) -> pooled {s:.3f}")

print("== 5. SMIC's own revenue bound on any single customer, 2025 (RT17-001, RT17-002, RT17-004, RT17-015, RT17-016)")
rev = 9326.799e6; top = 0.080 * rev
print(f"  top customer <= 8.0% x US${rev/1e9:.3f}bn = US${top/1e9:.3f}bn (main-business base is RMB 66.58bn; ratio applied to US$ revenue)")
asp12 = 907 * 2.25
print(f"  SMIC 2025 average per 12-inch equivalent = 907 x 2.25 (SMIC's own definition, RT17-016) = US${asp12:.0f}")
for p in (5000, 10000, 15000):
    print(f"  at US${p} a 7nm-class wafer: {top/p/12/1e3:.1f}k wpm for the top customer")
for need in (17000, 31000):
    print(f"  Huawei at {need/1e3:.0f}k wpm (Kirin 10-24k, from 2026 phone counts: a YEAR MISMATCH against FY2025 revenue; + MS AI 7k in 2025) needs price <= US${top/(need*12):.0f} a wafer if it were one customer")
top5 = 0.358 * rev
print(f"  top five <= 35.8% x US${rev/1e9:.3f}bn = US${top5/1e9:.2f}bn: at US$10k / US$5k a wafer {top5/10000/12/1e3:.1f}k / {top5/5000/12/1e3:.1f}k wpm")
print("  -> at the analysts' volumes Huawei cannot be SMIC's single top customer; spread over several top-five entities the volumes fit")
