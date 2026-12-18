"""PILZ-1234 lane 4: fits on the chip dataset (CHIP_DATASET.csv). Rates are log-linear slopes, reported per quarter as
exp(slope / 4) - 1, with 5-95% intervals from a bootstrap over chips (2,000 resamples, seed 20261217).

Decomposition (8-bit dense throughput per package, the H100e basis):
  ops / package = (ops / mm2 of compute silicon) x (mm2 of compute silicon / package)
  ops / mm2     = (ops / transistor: design and number formats) x (transistors / mm2: the node)
- pkg      : log(ops / package) on year, every 8-bit chip in the package fit (in_pkg_fit y)
- area     : log(compute mm2 / package) on year (chips with a die area)
- per_mm2  : log(ops / mm2) on year (in_area_fit y: no derated bins, no re-released or repackaged dies)
- same_node: log(ops / mm2) on year with a fixed effect per node class (the within-node slope: design at a fixed node)
- per_btr  : log(ops / transistor) on year (chips with a transistor count; AMD's counts include IO dies), without re-released
             same silicon (SAME_SILICON); per_btr_all with it
- density  : log(transistors / mm2) on year (chips with both)
- pairs    : explicit same-node and same-vendor steps (rate between two chips), listed with their reason
- huawei_* : the same fits on Huawei's own series (910 -> 970, the 960 / 970 on Huawei's roadmap and one expert call)
Writes validation/pilz/chipgain/FIT.csv and FIT_PAIRS.csv.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
D = ROOT / "validation/pilz/chipgain"
B = 2000
SEED = 20261217
# the same silicon re-released (a memory or clock upgrade of a die already in the series): H200 = GH100 (H100), B300 = the Blackwell
# die pair (B200; FP8 unchanged), MI325X = MI300X. Out of the per-transistor fit the rate is read from (per_btr), since a re-release
# says nothing about design over time (the same rule as EXCLUDE_AREA in chip_dataset.py); per_btr_all keeps them for comparison.
SAME_SILICON = ("H200", "B300", "MI325X")


def q(slope_yr):
    return np.expm1(np.asarray(slope_yr) / 4.0)


def ols_slope(x, y, fe=None):
    """Slope of y on x (with optional fixed effects: a column per level)."""
    cols = [x]
    if fe is None:
        cols.append(np.ones_like(x))
    else:
        for lv in sorted(set(fe)):
            cols.append((fe == lv).astype(float))
    X = np.column_stack(cols)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta[0]


def boot(df, ycol, fe_col=None, min_within=False):
    rng = np.random.default_rng(SEED)
    x, y = df.release_year.to_numpy(float), np.log(df[ycol].to_numpy(float))
    fe = df[fe_col].to_numpy() if fe_col else None
    est = ols_slope(x, y, fe)
    n = len(df)
    bs = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        if fe is not None:  # keep resamples where some class has two distinct years (else the slope is not identified)
            ok = any(len(set(x[i][fe[i] == lv])) > 1 for lv in set(fe[i]))
            if not ok:
                continue
        elif len(set(x[i])) < 2:
            continue
        bs.append(ols_slope(x[i], y[i], fe[i] if fe is not None else None))
    bs = np.array(bs)
    return est, np.quantile(bs, 0.05), np.quantile(bs, 0.95), n


def main():
    d = pd.read_csv(D / "CHIP_DATASET.csv")
    num = lambda c: pd.to_numeric(d[c], errors="coerce")  # noqa: E731
    for c in ("release_year", "ops8_tops", "compute_area_mm2", "ops_per_mm2", "ops_per_btr", "density_mtr_mm2"):
        d[c] = num(c)
    pk = d[(d.in_pkg_fit == "y") & d.release_year.notna() & d.ops8_tops.notna()]
    ar = d[(d.in_area_fit == "y") & d.release_year.notna() & d.ops_per_mm2.notna()]
    rows = []

    def add(name, df, ycol, fe=None, note=""):
        est, lo, hi, n = boot(df, ycol, fe)
        rows.append(dict(fit=name, y=ycol, fixed_effects=fe or "", n_chips=n, chips=";".join(df.chip), slope_log_per_yr=est,
                         x_per_yr=np.exp(est), rate_q=q(est), rate_q_p05=q(lo), rate_q_p95=q(hi), note=note))

    add("pkg", pk, "ops8_tops", note="8-bit dense ops per package, every chip in the package fit (Western and Chinese)")
    nh = pk[pk.vendor != "Huawei"]
    add("pkg_nonhuawei", nh, "ops8_tops", note="the same without Huawei")
    nv = pk[pk.chip.isin(["T4", "A100", "H100 SXM", "B200", "B300", "Rubin (VR200)"])]
    add("pkg_nvidia_flagship", nv, "ops8_tops", note="NVIDIA's datacenter line with an 8-bit path, T4 to Rubin")
    ca = ar[ar.compute_area_mm2.notna()]
    add("area", ca, "compute_area_mm2", note="compute silicon per package (chips with a die area)")
    add("per_mm2", ar, "ops_per_mm2", note="ops per mm2 of compute silicon (in_area_fit; nodes mixed)")
    sn = ar[ar.node_class.notna() & (ar.node_class != "")]
    add("same_node", sn, "ops_per_mm2", fe="node_class", note="within-node-class slope of ops per mm2: design at a fixed node")
    sn_nh = sn[sn.vendor != "Huawei"]
    add("same_node_nonhuawei", sn_nh, "ops_per_mm2", fe="node_class", note="the same without Huawei")
    bt = d[(d.in_pkg_fit == "y") & d.ops_per_btr.notna() & d.release_year.notna()]
    add("per_btr", bt[~bt.chip.isin(SAME_SILICON)], "ops_per_btr", note="ops per transistor (design and formats; AMD's counts include IO dies), without the re-released same silicon (H200, B300, MI325X): the rate china_rate.py reads")
    add("per_btr_all", bt, "ops_per_btr", note="the same with the re-released same silicon kept (for comparison)")
    add("per_btr_nvidia", bt[bt.vendor == "NVIDIA"], "ops_per_btr", note="NVIDIA only, T4 to Rubin")
    de = d[(d.in_area_fit == "y") & d.density_mtr_mm2.notna() & d.release_year.notna()]
    add("density", de, "density_mtr_mm2", note="realised transistors per mm2 (the node and the layout)")
    hw = d[(d.vendor == "Huawei") & d.release_year.notna() & d.ops8_tops.notna()]
    add("huawei_pkg", hw, "ops8_tops", note="Huawei 910 (2019) to 970 (2028 roadmap)")
    hwa = hw[hw.in_area_fit == "y"]
    add("huawei_per_mm2", hwa, "ops_per_mm2", note="Huawei per mm2, 910 / 910B / 950 / 970 (nodes: TSMC N7+, SMIC N+2, N+3)")
    hws = hwa[hwa.chip.isin(["Ascend 910B", "Ascend 950PR"])]
    add("huawei_same_node", hws, "ops_per_mm2", note="Huawei at SMIC N+2: 910B (2023) to 950 (2026)")
    hwr = hw[hw.chip.isin(["Ascend 950PR", "Ascend 960", "Ascend 970"])]
    add("huawei_roadmap_pkg", hwr, "ops8_tops", note="Huawei roadmap per package, 950 (2026Q1) to 970 (2028Q4)")
    hwra = hw[hw.chip.isin(["Ascend 950PR", "Ascend 970"])]
    add("huawei_roadmap_per_mm2", hwra, "ops_per_mm2", note="Huawei roadmap per mm2, 950 (N+2) to 970 (N+3): design and one node step")
    F = pd.DataFrame(rows)
    F.to_csv(D / "FIT.csv", index=False, float_format="%.5g")

    # explicit steps
    def r(a, b, col, why):
        A, Bb = d.set_index("chip").loc[a], d.set_index("chip").loc[b]
        yrs = Bb.release_year - A.release_year
        ratio = Bb[col] / A[col]
        return dict(from_chip=a, to_chip=b, metric=col, years=yrs, ratio=ratio, rate_q=np.expm1(np.log(ratio) / (4 * yrs)) if yrs > 0 else np.nan, why=why)

    P = pd.DataFrame([
        r("H100 SXM", "B200", "ops_per_btr", "NVIDIA 4N -> 4NP (same 5/4nm class): per transistor"),
        r("B200", "B300", "ops_per_btr", "NVIDIA 4NP, Blackwell -> Blackwell Ultra: per transistor (FP8 unchanged)"),
        r("B300", "Rubin (VR200)", "ops_per_btr", "NVIDIA 4NP -> 3nm: per transistor (design; FP8 path rebuilt)"),
        r("T4", "H100 SXM", "ops_per_btr", "NVIDIA 12nm -> 4N: per transistor (INT8 -> FP8 tensor cores)"),
        r("MI300X", "MI355X", "ops_per_btr", "AMD N5 -> N3P XCDs: per transistor (package incl. IO dies)"),
        r("A100", "H100 SXM", "ops_per_mm2", "NVIDIA N7 -> 4N: per mm2 (node + design)"),
        r("Ascend 910", "Ascend 910B", "ops_per_mm2", "Huawei TSMC N7+ -> SMIC N+2: per mm2 (a less dense node; design)"),
        r("Ascend 910B", "Ascend 950PR", "ops_per_mm2", "Huawei SMIC N+2 -> N+2: per mm2 (same node: design; INT8-equivalent -> FP8)"),
        r("Ascend 950PR", "Ascend 960", "ops_per_mm2", "Huawei roadmap: the same die four times (expert call): per mm2"),
        r("Ascend 950PR", "Ascend 970", "ops_per_mm2", "Huawei roadmap: N+2 -> N+3, 410 -> 660 mm2 dies (expert call): per mm2"),
        r("Ascend 950PR", "Ascend 970", "ops8_tops", "Huawei roadmap per package (2026Q1 -> 2028Q4)"),
        r("Ascend 910B", "Ascend 970", "ops8_tops", "Huawei per package, 910B (2023) -> 970 (2028 roadmap)"),
        r("Ascend 910B", "Ascend 970", "compute_area_mm2", "Huawei compute silicon per package, 910B -> 970"),
    ])
    P.to_csv(D / "FIT_PAIRS.csv", index=False, float_format="%.5g")
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(F[["fit", "n_chips", "x_per_yr", "rate_q", "rate_q_p05", "rate_q_p95"]].to_string(index=False))
        print(P[["from_chip", "to_chip", "metric", "years", "ratio", "rate_q"]].to_string(index=False))


if __name__ == "__main__":
    main()
