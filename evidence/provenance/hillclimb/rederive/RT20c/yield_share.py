"""RT20c (yield route): what the evidence on SMIC N+2/N+3 yields for large AI dies implies for fleet.logic.ai_use_share.

Arithmetic only. Every input is a cited evidence row (ids in comments) or a stated assumption.
Conventions are RT17's wafer_split.py: gross dies per 300 mm wafer without edge exclusion; wafer starts a month = good dies a
year / (DPW x yield) / 12; SMIC advanced capacity 60k wpm in 2026, 80k in 2027 (SemiAnalysis, RVOL-006); pooled share over the
AI fabs at CTS scanner medians SMIC 24 / CXMT 33 / Guangdong 6 (C4-P03) with CXMT's AI share 0.11 (RAIU-G12 0.086-0.131).

Yield model for moving a yield between die sizes: negative binomial with clustering alpha = 2, Y = (1 + A*D0/alpha)^-alpha,
the model CTS uses for its 500 mm2 logic die (Q2-C-003, CTS DUV report p.73-76; alpha = 2 is not in the capture's text, where
the formula is an image, but it reproduces CTS's 7nm row 82/77/69 at CTS's inputs, so it is confirmed by reproduction). Poisson Y = exp(-A*D0) (the model behind
Epoch's illustration, RVOL-011) and Murphy Y = ((1-exp(-A*D0))/(A*D0))^2 are shown for sensitivity. Inputs: die area A (cm2),
and D0 inverted from a reported yield at a stated die area.

Run: python3 yield_share.py   (writes yield_share_out.txt beside this file)
"""
import math
from pathlib import Path

OUT = []
def p(s=""):
    OUT.append(s)

def dpw(area_mm2, d=300.0):
    """Gross dies per 300 mm wafer (RT17 wafer_split.py convention, no edge exclusion)."""
    return math.pi * (d / 2) ** 2 / area_mm2 - math.pi * d / math.sqrt(2 * area_mm2)

def wpm(units, area, y):
    """Wafer starts a month for `units` good dies a year."""
    return units / (dpw(area) * y) / 12

def y_nb(a_cm2, d0, alpha=2.0):
    return (1 + a_cm2 * d0 / alpha) ** (-alpha)

def y_poisson(a_cm2, d0):
    return math.exp(-a_cm2 * d0)

def y_murphy(a_cm2, d0):
    x = a_cm2 * d0
    return ((1 - math.exp(-x)) / x) ** 2

MODELS = {"NegBin(a=2)": y_nb, "Poisson": y_poisson, "Murphy": y_murphy}

def d0_from(y, a_cm2, model="NegBin(a=2)"):
    f = MODELS[model]
    lo, hi = 1e-6, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(a_cm2, mid) > y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def scale(y, a_from, a_to, model="NegBin(a=2)"):
    """Yield at die area a_to (mm2) for the D0 that gives yield y at a_from (mm2)."""
    d0 = d0_from(y, a_from / 100, model)
    return MODELS[model](a_to / 100, d0)

A910, A950, A700, AKIRIN = 665.61, 410.0, 700.0, 107.0   # RVOL-016; RASC-014 (Epoch ~400, RVOL-010); J.P. Morgan unit (RT17-005); RASC-034

p("== 0. Gross dies per wafer (RT17 convention)")
for n, a in [("910B/910C compute die", A910), ("950 compute die", A950), ("J.P. Morgan 700 mm2-equivalent", A700), ("Kirin 9000S", AKIRIN), ("Kirin 9030", 140.0)]:
    p(f"  {n:32s} {a:7.1f} mm2  DPW {dpw(a):6.1f}")
p("  (Morgan Stanley uses 78 910B dies a wafer, Q2-3-009/RT20c-006; CSIS 'roughly 80', RASC-027.)")

p("\n== 1. Reported yields, each at its die, and the D0 each implies (NegBin a=2 / Poisson / Murphy, per cm2)")
REPORTS = [
    # label, yield, area mm2, ids, basis
    ("TrendForce/ChosunBiz: 910B ~20% (Jun 2024)", 0.20, A910, "RT20c-004", "die, defects"),
    ("Reuters via TrendForce: 910C ~20% (Nov 2024)", 0.20, A910, "W4-044", "undefined"),
    ("TrendForce relay: 910B ~50% (Nov 2024)", 0.50, A910, "RT20c-003", "undefined"),
    ("CSIS: 910B ~20% full-performance (early 2025)", 0.20, A910, "RASC-027, RT20c-001", "full-performance die (harmless defects counted)"),
    ("FT: Ascend ~40% (Feb 2025)", 0.40, A910, "Q2-3-008, RT20c-008", "undefined (CSIS: may include degraded dies)"),
    ("36Kr/IDC: 910C ~40% (early 2025)", 0.40, A910, "RASC-031", "undefined"),
    ("Morgan Stanley: 910B ~30% (Sep 2025)", 0.30, A910, "Q2-3-009, RT20c-005", "'wafer yield'"),
    ("Goldman: SMIC advanced 23% (2026)", 0.23, A910, "RAIU-G19", "node-wide, die unstated (read at 665 here)"),
    ("CSIS: Kirin 50-70% (mid 70: 0.60)", 0.60, AKIRIN, "RT20c-002", "phone SoC"),
    ("TD Cowen: SMIC 7nm 60-70% (mid 2025)", 0.65, AKIRIN, "RT20c-009", "process-wide, mostly phone dies (read at 107 here)"),
    ("Epoch illustration: Kirin 70% at 137", 0.70, 137.0, "RVOL-011", "assumption"),
]
for lab, y, a, ids, basis in REPORTS:
    d = [d0_from(y, a / 100, m) for m in MODELS]
    at665 = [MODELS[m](A910 / 100, dd) for m, dd in zip(MODELS, d)]
    at410 = [MODELS[m](A950 / 100, dd) for m, dd in zip(MODELS, d)]
    p(f"  {lab:46s} y={y:.2f} @{a:5.0f}: D0 " + "/".join(f"{x:.3f}" for x in d)
      + "  -> @665 " + "/".join(f"{x:.2f}" for x in at665) + "  @410 " + "/".join(f"{x:.2f}" for x in at410) + f"   [{ids}; {basis}]")
d014 = 0.14   # SemiAnalysis 2023: 'Allegedly their D0 is currently about ~0.14' (RT20c-011)
p(f"  SemiAnalysis D0 ~0.14 (Sep 2023, hearsay):  @665 " + "/".join(f"{MODELS[m](A910/100, d014):.2f}" for m in MODELS)
  + "  @410 " + "/".join(f"{MODELS[m](A950/100, d014):.2f}" for m in MODELS) + "  [RT20c-011]")
for lab, d in [("D0 0.05 (TSMC-like 7nm immersion)", 0.05), ("D0 0.06", 0.06), ("D0 0.09", 0.09)]:
    p(f"  CTS {lab:34s}:  @665 " + "/".join(f"{MODELS[m](A910/100, d):.2f}" for m in MODELS) + "  [Q2-C-004; a mature-fab reference, not SMIC]")
kir = [scale(y, a, A910, m) for (y, a) in [(0.50, AKIRIN), (0.70, AKIRIN), (0.60, AKIRIN), (0.65, AKIRIN), (0.70, 137.0)] for m in MODELS]
asc = [scale(y, A910, AKIRIN, m) for y in (0.20, 0.50) for m in MODELS]
p(f"  Reading: the phone-die reports (50-70% at 107-137 mm2) imply {min(kir):.2f}-{max(kir):.2f} at 665 mm2 by area scaling (all three")
p(f"  models), and the Ascend reports (20-50% at 665) imply {min(asc):.2f}-{max(asc):.2f} at 107 mm2: the two sets meet only at the low")
p("  end of the Ascend reports and the top of the phone-die reports, and only under clustering (NegBin). Phone-die yields do not")
p("  transfer to a 665 mm2 die without a clustering assumption; they are not used for the AI range, only for Kirin wafers (s.6).")

p("\n== 2. The yield range (usable compute dies, SMIC N+2, 2025-26), and its value at the 2026 die sizes (NegBin a=2)")
Y665 = {"low": 0.20, "central": 0.35, "high": 0.50}
Y = {}
for k, y in Y665.items():
    Y[k] = {"665": y, "410": scale(y, A910, A950), "700": scale(y, A910, A700)}
    p(f"  {k:7s}: 665 mm2 {y:.2f} | 410 mm2 (950) {Y[k]['410']:.2f} | 700 mm2-eq {Y[k]['700']:.2f}"
      f"   (Poisson 410: {scale(y, A910, A950, 'Poisson'):.2f}; Murphy 410: {scale(y, A910, A950, 'Murphy'):.2f})")
p("  low = CSIS full-performance 20% (RASC-027) and the 2024 TrendForce/Reuters 20% (RT20c-004, W4-044);")
p("  central = Morgan Stanley 30% (Q2-3-009, RT20c-005) to FT/IDC 40% (Q2-3-008, RT20c-008, RASC-031), SemiAnalysis D0 0.14 -> 0.39 (RT20c-011);")
p("  high = TrendForce-relay 910B 50% (RT20c-003) and the binning margin: the 950 ships 28/32-of-36-core parts (RASC-004), so")
p("  usable > full-performance for 2026; but CSIS says demand for degraded chips is low in Huawei's case (RT20c-001), which")
p("  argues the 910B/910C usable yield is near 20%. The central 0.35 is an assumed midpoint. N+3 for the 950 would sit lower")
p("  (TrendForce N+3/N+4 ~20%, RT17-010; AEI 5nm-class ~20%, W4-036): carried by the low corner.")

p("\n== 3. AI wafer starts at SMIC in 2026 implied by each die-volume reading, across the yield range")
CAP26 = 60000
cases = {}
# (a) J.P. Morgan, good-die reading: Huawei 825k + Cambricon 325k '700 mm2-equivalent' dies (RT17-005, RT17-006)
for k in Y:
    cases.setdefault("JPM good dies (H 825k + Cambricon 325k @700)", {})[k] = wpm(825e3 + 325e3, A700, Y[k]["700"])
# (b) Bloomberg: Huawei ~1.6M dies in 2026, two chip types, yields already netted (Q4-1-024); + Cambricon 325k @700 (RT17-006)
for k in Y:
    lo = wpm(1.6e6, A950, Y[k]["410"]) + wpm(325e3, A700, Y[k]["700"])
    hi = wpm(1.6e6, A910, Y[k]["665"]) + wpm(325e3, A700, Y[k]["700"])
    cases.setdefault("Bloomberg 1.6M Huawei dies (410-665) + Cambricon", {})[k] = (lo, hi)
# (c) Epoch/WSJ 1.5M packages (RVOL-008/009): 1.07M 950 (2 x 410) + 0.43M 910C (2 x 665), packaging yield 0.75 (RASC-026),
#     all assumed SMIC-made in 2026 (upper: some 910C dies may still be TSMC stock, RASC-029); + Cambricon 325k @700
for k in Y:
    w = wpm(1.07e6 * 2 / 0.75, A950, Y[k]["410"]) + wpm(0.43e6 * 2 / 0.75, A910, Y[k]["665"]) + wpm(325e3, A700, Y[k]["700"])
    cases.setdefault("Epoch 1.5M packages (/0.75 pkg) + Cambricon", {})[k] = w
for lab, d in cases.items():
    row = []
    for k in ("low", "central", "high"):
        v = d[k]
        row.append(f"{k} y: {v[0]/1e3:.1f}-{v[1]/1e3:.1f}k" if isinstance(v, tuple) else f"{k} y: {v/1e3:.1f}k")
    p(f"  {lab:50s} " + " | ".join(row) + " wpm")
p("  (low yield -> MORE wafers: the 'low' column is the high-wafer corner.)")
p(f"  Morgan Stanley: 13.0k wpm (RVOL-013); CTS: 2.5-4.2k wpm for Ascend 950 at 30-50% die yield (RMGR-101).")

p("\n== 4. The yield at which each volume fills Morgan Stanley's 13k wpm (all at 665 mm2-equivalent area)")
ms = 13000 * 12
for lab, dies_area in [("JPM 1.15M x 700 mm2", 1.15e6 * 700), ("Bloomberg 1.6M x 410-665 + Cambricon 325k x 700", None),
                       ("Epoch 1.5M pkgs /0.75 + Cambricon", (1.07e6 * 2 / 0.75) * 410 + (0.43e6 * 2 / 0.75) * 665 + 325e3 * 700)]:
    if dies_area is None:
        for a in (410, 665):
            eq = (1.6e6 * a + 325e3 * 700) / A910
            p(f"  {lab} (Huawei @{a}): {eq/1e6:.2f}M 665-eq dies -> required yield at 665 = {eq / (ms * dpw(A910)):.2f}")
        continue
    eq = dies_area / A910
    p(f"  {lab}: {eq/1e6:.2f}M 665-eq dies -> required yield at 665 = {eq / (ms * dpw(A910)):.2f}")
y_ms = 0.30
p(f"  Morgan Stanley on its own terms: 13k wpm x 12 x 78 dies x {y_ms:.2f} = {13000*12*78*y_ms/1e6:.2f}M good 910B-class dies in 2026"
  f" (= {13000*12*78*y_ms/2/1e6:.2f}M 910C-equivalent die pairs), against Bloomberg's 1.6M Huawei dies (Q4-1-024)")
p("  Not modelled, each raising the required yield (verifier, RT20c_VERIFY s.3): other designers inside Morgan Stanley's all-AI")
p("  13k; a wafer-start-to-die lag (~1.26x); line yield (~0.9, assumed); Morgan Stanley's own 78 dies a wafer. Stacked: 0.15-0.24")
p("  for J.P. Morgan and Bloomberg, 0.41 for Epoch. Area-scaled TD Cowen 60-70% (phone-die, s.1) gives 0.07-0.16 at 665 mm2.")
p("  So the 13k is below every DIRECTLY reported Ascend yield on these inputs, with a thin margin at the Bloomberg-665 corner.")
p("  (the per-die area of a 2026 mix with 950s is smaller than 665, which raises the count further). The area-equivalent check above")
p("  is the cleaner one: it holds the product mix fixed.")

p("\n== 5. SMIC AI share of 2026 advanced capacity (60k) and the pooled share (RT17 conventions)")
w = dict(smic=24, cxmt=33, gd=6)
def pooled(a, gd):
    return (w["smic"] * a + w["cxmt"] * 0.11 + w["gd"] * gd) / sum(w.values())
rows = []
for lab, d in cases.items():
    for k in ("low", "central", "high"):
        v = d[k]
        vv = v if isinstance(v, tuple) else (v, v)
        for x in vv:
            rows.append((lab, k, x))
for lab, d in cases.items():
    for k in ("high", "central", "low"):
        v = d[k]
        vs = v if isinstance(v, tuple) else (v,)
        txt = []
        for x in vs:
            a = x / CAP26
            txt.append(f"wafers {x/1e3:.1f}k a_SMIC {a:.3f} pooled(GD=SMIC) {pooled(a, a):.3f} pooled(GD=0.5) {pooled(a, 0.5):.3f}")
        p(f"  {lab[:36]:36s} yield {k:7s}: " + " ;; ".join(txt))
allw = [r[2] for r in rows]
lo_w, hi_w = min(allw), max(allw)
cen = [cases["JPM good dies (H 825k + Cambricon 325k @700)"]["central"],
       sum(cases["Bloomberg 1.6M Huawei dies (410-665) + Cambricon"]["central"]) / 2,
       cases["Epoch 1.5M packages (/0.75 pkg) + Cambricon"]["central"]]
cw = sum(cen) / len(cen)
p(f"  Span over volumes x yields: {lo_w/1e3:.1f}k-{hi_w/1e3:.1f}k wpm; a_SMIC {lo_w/CAP26:.3f}-{hi_w/CAP26:.3f};"
  f" pooled (GD=SMIC) {pooled(lo_w/CAP26, lo_w/CAP26):.3f}-{pooled(hi_w/CAP26, hi_w/CAP26):.3f}")
p(f"  Central yield, mean of the three volume readings: {cw/1e3:.1f}k wpm; a_SMIC {cw/CAP26:.3f}; pooled (GD=SMIC) {pooled(cw/CAP26, cw/CAP26):.3f};"
  f" pooled (GD=0.5) {pooled(cw/CAP26, 0.5):.3f}")
for k in ("low", "central", "high"):
    vals = [cases["JPM good dies (H 825k + Cambricon 325k @700)"][k], sum(cases["Bloomberg 1.6M Huawei dies (410-665) + Cambricon"][k]) / 2,
            cases["Epoch 1.5M packages (/0.75 pkg) + Cambricon"][k]]
    m = sum(vals) / 3 / CAP26
    p(f"  Mean of the three readings at the {k} yield ({Y665[k]:.2f} at 665): a_SMIC {m:.3f}; pooled (GD=SMIC) {pooled(m, m):.3f}")
p("  -> the pooled central depends on the yield taken: 0.09-0.14, not a point at 0.100.")
p(f"  Morgan Stanley 13k: a_SMIC {13/60:.3f}; pooled (GD=SMIC) {pooled(13/60, 13/60):.3f}; pooled (GD=0.5) {pooled(13/60, 0.5):.3f}")
p(f"  CTS logic 2.5-4.2k: a_SMIC {2.5/60:.3f}-{4.2/60:.3f}")
p("  Logic-fab share (SMIC + Guangdong only, what the mix result reads; RT17 definition_fit), central yield:")
for gd in ("SMIC", 0.5):
    a = cw / CAP26
    g = a if gd == "SMIC" else gd
    p(f"    GD={gd}: (24 x {a:.3f} + 6 x {g:.3f}) / 30 = {(24*a + 6*g)/30:.3f}")

p("\n== 6. Kirin (phone) wafers: RT17's yield inputs against the yield evidence")
for units, area, y in [(50e6, 107, 0.70), (60e6, 140, 0.60), (65e6, 140, 0.50)]:
    p(f"  {units/1e6:.0f}M dies, {area} mm2, y {y:.2f}: {wpm(units, area, y)/1e3:.1f}k wpm")
p("  CSIS (RT20c-002) 50-70% and TD Cowen (RT20c-009) 60-70% for SMIC 7nm phone-class dies support RT17's 0.5-0.7.")

p("\n== 7. Trajectory to 2028: yield paths and the AI wafers for a given die output")
paths = {
    "Morgan Stanley 30% (2025) -> 70% (2027, 'at the earliest')": {2025: 0.30, 2026: 0.30 * (0.70 / 0.30) ** 0.5, 2027: 0.70, 2028: 0.70},
    "Goldman 23% (2026) -> 50% (2030) -> 75% (2035), geometric": {2026: 0.23, 2027: 0.23 * (0.50 / 0.23) ** 0.25, 2028: 0.23 * (0.50 / 0.23) ** 0.5},
    "FT 20% (2024) -> 40% (2025), target 60%": {2024: 0.20, 2025: 0.40, 2026: 0.60},
}
for lab, path in paths.items():
    p("  " + lab + ": " + ", ".join(f"{yr} {v:.2f}" for yr, v in path.items()))
gq_ms = (0.70 / 0.30) ** (1 / 8) - 1
gq_gs = (0.50 / 0.23) ** (1 / 16) - 1
p(f"  Yield growth a quarter: Morgan Stanley {gq_ms:.3f}; Goldman {gq_gs:.3f}. At a fixed die output the AI wafers FALL at that rate;")
p("  (1 + share growth) = (1 + die-output growth) / ((1 + yield growth)(1 + capacity growth)) (ai_use_growth_q is a share of capacity).")
# 2027 example: CFR 2M Ascend 950 packages in 2027 (RAIU-G16), 2 x 410 mm2, packaging 0.75; Cambricon 465k @700 (JPM 2027, RT17-006); capacity 80k (RVOL-006)
for lab, y665 in [("Goldman 2027", paths["Goldman 23% (2026) -> 50% (2030) -> 75% (2035), geometric"][2027]), ("central 0.35 held", 0.35),
                  ("Morgan Stanley 2027", 0.70)]:
    y410, y700 = scale(y665, A910, A950), scale(y665, A910, A700)
    w27 = wpm(2e6 * 2 / 0.75, A950, y410) + wpm(465e3, A700, y700)
    a27 = w27 / 80000
    p(f"  2027, CFR 2M 950 pkgs + Cambricon 465k, yield@665 {y665:.2f} (410: {y410:.2f}): {w27/1e3:.1f}k wpm, a_SMIC {a27:.3f} of 80k,"
      f" pooled(GD=SMIC) {pooled(a27, a27):.3f}")
p("  Like for like on CFR's path (RAIU-G16: 1M 950s in 2026, 2M in 2027; 60k then 80k; Cambricon 325k then 465k):")
gpath = paths["Goldman 23% (2026) -> 50% (2030) -> 75% (2035), geometric"]
mpath = paths["Morgan Stanley 30% (2025) -> 70% (2027, 'at the earliest')"]
def smic_share(pk, camb, y665, cap):
    return (wpm(pk * 2 / 0.75, A950, scale(y665, A910, A950)) + wpm(camb, A700, scale(y665, A910, A700))) / cap
for lab, y26, y27 in [("held 0.35", 0.35, 0.35), ("Goldman", gpath[2026], gpath[2027]), ("Morgan Stanley", mpath[2026], mpath[2027])]:
    a26, a27 = smic_share(1e6, 325e3, y26, 60000), smic_share(2e6, 465e3, y27, 80000)
    p(f"    {lab:15s}: a_SMIC 2026 {a26:.3f} -> 2027 {a27:.3f}, growth {(a27/a26)**0.25-1:+.3f} a quarter")
for y in (0.20, 0.35, 0.50):
    p(f"  CFR high (4M 950 pkgs in 2027) at yield@665 {y:.2f}: a_SMIC {smic_share(4e6, 465e3, y, 80000):.3f} of 80k")
p("  -> the yield route does not fix the sign or size of ai_use_growth_q (about -0.07 to +0.09 a quarter by base).")
p("  Morgan Stanley 2027: 18k of 80k = 0.225 (RVOL-013), i.e. its own wafer path rises even as its yield more than doubles:")
p(f"  18k x 12 x 78 x 0.70 = {18000*12*78*0.70/1e6:.1f}M good 910B-class dies in 2027.")

text = "\n".join(OUT)
print(text)
Path(__file__).with_name("yield_share_out.txt").write_text(text + "\n")
