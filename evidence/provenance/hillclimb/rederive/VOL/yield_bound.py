"""Block VOL, task B: a logic (front-end) bound on Huawei Ascend output from SMIC wafers, die area and defect density.

Run: nice -n 10 .venv-uv/bin/python docs/hillclimb/rederive/VOL/yield_bound.py  (writes yield_bound_out.txt beside this file)

Inputs (claim ids in claims.csv / evidence.csv):
- Dies per wafer: CTS's formula (Q2-C-* source, CTS DUV report p.84 note 123): DPW = d*pi*(d/(4S) - 1/sqrt(2S)), 300 mm wafer
  with 3 mm edge exclusion (d = 294 mm). Check: 665.6 mm2 gives 77 (Morgan Stanley: 78 910B dies a wafer, RVOL-016; CTS 76-85).
- Die areas: 910B/910C compute die 665.61 mm2 (Kurnalsalts die shot via Tom's Hardware, RVOL-020; Epoch ~665, RVOL-012);
  Ascend 950 two compute dies of ~400 mm2 (Epoch, RVOL-012; CTS p.121 'approximately 400 mm2'). Dan Kim's one-die
  reading of the 950PR is not carried (dropped 2026-10-29, Quinn): Huawei's own 950 white paper says 2 AI dies + 2 IO dies (block ASC, RASC-001).
- D0 (killer defects per cm2): TSMC-like 7nm immersion 0.05/0.06/0.09 (CTS, Q2-C-004). SMIC N+2: no measurement; inverted here
  from the reported Ascend yields on the 665 mm2 die, 20% (W4-044), ~30% (Morgan Stanley, Q2-3-009), ~40% (FT via TrendForce,
  Q2-3-008), so the calculator reproduces those reports by construction. Epoch's illustration (Kirin 9020, 137 mm2, at an assumed
  70%) implies Poisson D0 = 0.26 (RVOL-013). N+3: grid to 0.40.
- Packaging (2.5D assembly) yield 0.75 (CSIS: "roughly 75 percent of the Ascend 910Cs currently survive the advanced
  packaging process", block ASC RASC-026; Epoch uses 0.80) to 0.95.
- Ascend wafer starts a month at SMIC: 7k (2025), 13k (2026), 18k (2027) (Morgan Stanley via Wccftech, RVOL-016); 'at most 20k'
  (SemiAnalysis, RVOL-008); total SMIC 7nm-and-below 45k/60k/80k (SemiAnalysis, RVOL-008); China-wide 7/5nm 'fewer than 20,000'
  in Feb 2026 (Nikkei via TrendForce, RVOL-017).
"""
from __future__ import annotations

import math
from pathlib import Path

D_EFF = 294.0  # mm, 300 mm wafer less 3 mm edge exclusion each side (CTS)


def dpw(area_mm2: float, d: float = D_EFF) -> float:
    """Gross dies per wafer, CTS's formula (no scribe allowance)."""
    return d * math.pi * (d / (4 * area_mm2) - 1 / math.sqrt(2 * area_mm2))


def y_poisson(a_cm2: float, d0: float) -> float:
    return math.exp(-a_cm2 * d0)


def y_murphy(a_cm2: float, d0: float) -> float:
    x = a_cm2 * d0
    return ((1 - math.exp(-x)) / x) ** 2 if x > 0 else 1.0


def y_negbin(a_cm2: float, d0: float, alpha: float = 2.0) -> float:
    return (1 + a_cm2 * d0 / alpha) ** (-alpha)


MODELS = {"Poisson": y_poisson, "Murphy": y_murphy, "NegBin(a=2)": y_negbin}


def d0_from_yield(y: float, a_cm2: float, model: str) -> float:
    """Invert a yield model for D0 by bisection."""
    f = MODELS[model]
    lo, hi = 1e-6, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(a_cm2, mid) > y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main() -> str:
    out: list[str] = []
    p = out.append
    p("## 1. Dies per wafer (CTS formula, 294 mm usable diameter)")
    for name, a in [("910B/910C compute die", 665.61), ("950 compute die (Epoch ~400)", 400.0), ("950 die (upper, 430)", 430.0),
                    ("Kirin 9020/9030 (137)", 137.0)]:
        p(f"  {name:34s} {a:7.1f} mm2  DPW {dpw(a):6.1f}")

    p("\n## 2. D0 implied by the reported yields on the 665.6 mm2 die (the reports do not define 'yield')")
    a910 = 6.6561
    for y in (0.20, 0.30, 0.40, 0.50):
        p("  Y = %.2f : " % y + "  ".join(f"{m} {d0_from_yield(y, a910, m):.3f}" for m in MODELS))
    p("  Epoch illustration: Kirin 137 mm2 at 70%% -> Poisson D0 %.3f; its 800 mm2 yield %.3f (Epoch: 12%%)"
      % (d0_from_yield(0.70, 1.37, "Poisson"), y_poisson(8.0, d0_from_yield(0.70, 1.37, "Poisson"))))

    p("\n## 3. Die yield and good dies per wafer, by die and D0")
    d0s = (0.06, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40)
    for name, a in [("910B 665.6", 665.61), ("950 400", 400.0), ("950 430", 430.0)]:
        p(f"  {name}: DPW {dpw(a):.0f}")
        for m, f in MODELS.items():
            ys = [f(a / 100, d) for d in d0s]
            p(f"    {m:12s} Y  " + " ".join(f"D0={d:.2f}:{y:5.2f}" for d, y in zip(d0s, ys)))
            p(f"    {'':12s} GDW" + " ".join(f"        {dpw(a) * y:5.1f}" for y in ys))

    p("\n## 4. Packages a year from Ascend wafer starts (2 compute dies a package)")
    p("  Columns: wafer starts/month; D0; yield model; packaging yield -> packages/year (M)")
    rows = []
    for label, a, dies in [("910C (2 x 665.6)", 665.61, 2), ("950 (2 x 400)", 400.0, 2), ("950 (2 x 430)", 430.0, 2)]:
        for w in (7_000, 13_000, 18_000, 20_000):
            for d0 in (0.10, 0.20, 0.30, 0.40):
                vals = []
                for m, f in MODELS.items():
                    gd = w * 12 * dpw(a) * f(a / 100, d0)
                    vals.append((gd / dies * 0.75, gd / dies * 0.95))
                lo = min(v[0] for v in vals) / 1e6
                hi = max(v[1] for v in vals) / 1e6
                rows.append((label, w, d0, lo, hi))
                p(f"  {label:24s} {w:6d} wpm  D0 {d0:.2f}:  {lo:5.2f} - {hi:5.2f} M packages/yr")

    p("\n## 5. Wafer starts a month needed for the model's 2027Q1 Huawei output")
    # Model row conv.output_mh100e_q (Q4-D-006): 0.30 / 0.36 / 0.50 M H100e a quarter, all vendors; less ~0.06-0.08 non-Huawei
    # (vintage_stock.csv: Cambricon + others H1 2026 ~0.07M H100e/q). H100e per package: 950PR 0.505, 950DT ~0.46 (Epoch / product
    # pages); 910C 0.76-0.79; a 2027Q1 mix 0.50-0.60. 960DT (Q1 2027 'ready', 1.0) would halve the packages needed: not used here.
    for tag, tot, other in (("low", 0.30, 0.06), ("central", 0.36, 0.07), ("high", 0.50, 0.08)):
        hw = tot - other
        for per in (0.50, 0.60):
            pk_q = hw / per * 1e6
            dies_m = pk_q * 2 / 3          # compute dies a month
            p(f"  {tag:7s} {tot:.2f} M H100e/q (Huawei {hw:.2f}) at {per:.2f} H100e/pkg: {pk_q/1e6:.2f} M pkg/q = {pk_q*4/1e6:.2f} M/yr pace")
            for d0 in (0.10, 0.20, 0.30, 0.40):
                need = []
                for m, f in MODELS.items():
                    for pkg in (0.75, 0.95):
                        need.append(dies_m / (dpw(400.0) * f(4.0, d0) * pkg))
                p(f"      950 (2x400) D0 {d0:.2f}: {min(need)/1e3:5.1f} - {max(need)/1e3:5.1f} k wafer starts/month")
    return "\n".join(out)


if __name__ == "__main__":
    text = main()
    print(text)
    Path(__file__).with_name("yield_bound_out.txt").write_text(text + "\n")
