"""PILZ-1234 lane 4: China's growth in compute per chip made (per unit of fab chain capacity), from the historical series and the
ruled judgements (D-PILZ-CHIPGAIN-01, debate validation/pilz/debates/pilz_1234_2026-12-17/chipgain_growth.csv). Monte Carlo, 200,000 draws, seed 20261217.

  near (2027 to conv.growth_break_yr) = (1 + design) (1 + node_near) (1 + yield_near) (1 + ai_near) - 1
  late (from the break)               = (1 + design x late_design) (1 + node_late) (1 + yield_late) (1 + ai_late) - 1
- ai_near / ai_late: the AI wafer share of SMIC's advanced logic, which conv.chip_growth_q's definition includes (independent check,
  item 3d): s(q) = min(s_max, s0 (1 + g)^q) to the drawn break, then at g x late share to 2035Q4; the term is the average growth a
  quarter of s before and after the break (saturation lowers it).
- design: 8-bit ops per mm2 of SMIC silicon at a fixed node. w x world + (1 - w) x huawei: world = a bootstrap draw of the series'
  ops-per-transistor rate (fit per_btr, FIT.csv); huawei = Huawei's own per-mm2 rate at a fixed node, uniform over the RULING range;
  w = the weight on the world rate (uniform over the RULING range).
- node_near: one SMIC density step (N+2 -> N+3), x step, of which the share `net` raises compute per unit of fab capacity (the rest
  goes to extra masks / litho passes per wafer), spread over the 16 quarters 2027-30: step^(net / 16) - 1.
- yield_near / yield_late: the existing decomposition's yield term (Q4-D-005-c1: 0.03|0.05|0.11, Goldman B9-001-c1 / Morgan
  Stanley Q2-3-009), PERT; late: Goldman's 50% (2030) -> 75% (2035) = 0.020 a quarter, PERT over the RULING range. Not re-derived here.
Writes validation/pilz/chipgain/CHINA_RATE.csv (component and total quantiles).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
D = ROOT / "validation/pilz/chipgain"
N = 200_000
SEED = 20261217
# the ruling (D-PILZ-CHIPGAIN-01; lead's ruling via debate): ranges are 5th-95th-like ends of uniform / PERT draws
RULING = {
    "w": (0.10, 0.45),  # weight on the world ops-per-transistor rate (skeptic 0.15, advocate 0.4)
    "huawei": (0.0, 0.02),  # Huawei's own per-mm2 rate at a fixed node, per quarter
    "step": (1.10, 1.25),  # N+2 -> N+3 density step
    "net": (0.0, 0.7),  # share of the step that raises compute per unit of fab capacity
    "late_design": (0.4, 0.9),  # design term after the break as a share of the near one
    "node_late": (0.0, 0.004),  # node term after the break, per quarter
    "yield_near": (0.03, 0.05, 0.11),  # PERT low, mode, high (Q4-D-005-c1)
    "yield_late": (0.01, 0.02, 0.035),  # PERT (Goldman 50% -> 75%, 2030-35)
    # the AI wafer share of SMIC's advanced logic (D-PILZ-CHIPGAIN-07, debate chipgain_aishare.csv): s(q) = min(s_max, s0 (1 + g)^q)
    "ai_s0": (0.10, 0.21, 0.35),  # PERT: share at 2027Q1 (RAIU-G20 0.225 from RVOL-013 / B14_fabs-001.5; CTS 0.10, B14-005-q1-g1)
    "ai_g": (0.0, 0.035, 0.09),  # PERT: growth a quarter while unsaturated (RAIU-G20 0.009 / 0.086, RAIU-G22 0.036, RAIU-G23 0.046)
    # PERT: ceiling (D-PILZ-CHIPGAIN-10). CTS Table 49 (capture C-be18e22295c9cb4a, RMGR-103's page): the allocation tracks the
    # outside-China share, 45% / 52% / 57% in 2030 and 53% / 72% / 89% in 2035; central at 2035's 0.72, high at its 0.89 (0.90), low
    # widened to the skeptic's 0.30 (a sticky phone floor; RAIU-G23's 0.355 by 2031) since CTS's path is a scenario, not a measurement
    "ai_smax": (0.30, 0.72, 0.90),
    "ai_late": (0.5, 1.0),  # uniform: g after the break as a share of g (Goldman's additions step down after 2031, RAIU-G18)
    "break_yr": (2029.0, 2031.0, 2033.0),  # PERT: conv.growth_break_yr, to split the share path into near and late averages
}
END_Q = 36  # quarters 2027Q1 -> 2035Q4 (the horizon)


def pert(rng, lo, mode, hi, n):
    a = 1 + 4 * (mode - lo) / (hi - lo)
    b = 1 + 4 * (hi - mode) / (hi - lo)
    return lo + (hi - lo) * rng.beta(a, b, n)


def fit_pert(target):
    """PERT (low, mode, high), rounded to 0.001, whose 5th / 50th / 95th percentiles are closest to `target` (written as
    p05 = low, p50 = mode, p95 = high in the *_pert_fit rows)."""
    from scipy import stats
    from scipy.optimize import minimize

    def q(par):
        lo, mo, hi = par
        if not lo < mo < hi:
            return np.full(3, 9.0)
        a = 1 + 4 * (mo - lo) / (hi - lo)
        b = 1 + 4 * (hi - mo) / (hi - lo)
        return lo + (hi - lo) * stats.beta.ppf([0.05, 0.5, 0.95], a, b)

    t = np.asarray(target)
    x0 = np.array([t[0] - (t[1] - t[0]), t[1], t[2] + (t[2] - t[1])])
    r = minimize(lambda par: float(np.sum((q(par) - t) ** 2)), x0, method="Nelder-Mead", options=dict(xatol=1e-7, fatol=1e-12))
    return tuple(round(float(v), 3) for v in r.x)


def world_rate_draws(rng, n):
    """Bootstrap draws of the series' ops-per-transistor rate per quarter (fit per_btr's sample)."""
    d = pd.read_csv(D / "CHIP_DATASET.csv")
    for c in ("release_year", "ops_per_btr"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    from fit import SAME_SILICON

    bt = d[(d.in_pkg_fit == "y") & d.ops_per_btr.notna() & d.release_year.notna() & ~d.chip.isin(SAME_SILICON)]
    x, y = bt.release_year.to_numpy(float), np.log(bt.ops_per_btr.to_numpy(float))
    m = len(x)
    out = np.empty(n)
    k = 0
    while k < n:
        i = rng.integers(0, m, m)
        if len(set(x[i])) < 2:
            continue
        out[k] = np.polyfit(x[i], y[i], 1)[0]
        k += 1
    return np.expm1(out / 4)


def main():
    rng = np.random.default_rng(SEED)
    R = RULING
    u = lambda lo, hi: rng.uniform(lo, hi, N)  # noqa: E731
    world = rng.choice(world_rate_draws(np.random.default_rng(SEED + 1), 4000), N)
    w, hw = u(*R["w"]), u(*R["huawei"])
    design = w * world + (1 - w) * hw
    node_near = u(*R["step"]) ** (u(*R["net"]) / 16) - 1
    y_near = pert(rng, *R["yield_near"], N)
    # the AI share term: average growth a quarter of s(q) before and after the drawn break
    s0, g, smax = pert(rng, *R["ai_s0"], N), pert(rng, *R["ai_g"], N), pert(rng, *R["ai_smax"], N)
    smax = np.maximum(smax, s0)
    g_late = g * u(*R["ai_late"])
    qb = np.clip((pert(rng, *R["break_yr"], N) - 2027.0) * 4, 1, END_Q - 1)
    s_b = np.minimum(smax, s0 * (1 + g) ** qb)
    s_end = np.minimum(smax, s_b * (1 + g_late) ** (END_Q - qb))
    ai_near = (s_b / s0) ** (1 / qb) - 1
    ai_late = (s_end / s_b) ** (1 / (END_Q - qb)) - 1
    near = (1 + design) * (1 + node_near) * (1 + y_near) * (1 + ai_near) - 1
    late_design = design * u(*R["late_design"])
    node_late = u(*R["node_late"])
    y_late = pert(rng, *R["yield_late"], N)
    late = (1 + late_design) * (1 + node_late) * (1 + y_late) * (1 + ai_late) - 1
    qs = (0.05, 0.5, 0.95)
    rows = []
    for name, x in (("world_ops_per_transistor", world), ("design_near", design), ("node_near", node_near), ("yield_near", y_near),
                    ("ai_share_near", ai_near), ("near_q", near), ("design_late", late_design), ("node_late", node_late), ("yield_late", y_late), ("ai_share_late", ai_late), ("ai_share_2035", s_end), ("late_q", late),
                    ("late_over_near", late / near)):
        p = np.quantile(x, qs)
        rows.append(dict(component=name, p05=p[0], p50=p[1], p95=p[2], mean=float(np.mean(x))))
    out = pd.DataFrame(rows)
    # the PERT (low, mode, high) the model draws (core.sample, dist pert) whose 5th / 50th / 95th match the Monte Carlo's
    for name, x in (("near_q", near), ("late_q", late)):
        lo, mo, hi = fit_pert(np.quantile(x, qs))
        rows_p = dict(component=f"{name}_pert_fit", p05=lo, p50=mo, p95=hi, mean=np.nan)
        out = pd.concat([out, pd.DataFrame([rows_p])], ignore_index=True)
    out["ruling"] = str(R)
    out.to_csv(D / "CHINA_RATE.csv", index=False, float_format="%.5g")
    print(out[["component", "p05", "p50", "p95", "mean"]].to_string(index=False))


if __name__ == "__main__":
    main()
