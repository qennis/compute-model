"""Grid states for FILL_A3 (D-RS-ARTFIG2-09): per-quarter China delay series, per-run differences and FILL_A3 rows from the
grid-20261209-50709811 per-draw exports (read-only; no model run).

Usage:
    python grid_a3.py EXPORT_DIR OUT_DIR
    python grid_a3.py fill A3G_DIR OUT_CSV        (FILL_A3.csv rows from A3G_series.csv; FILL_A2's columns)
Writes OUT_DIR/A3G_series.csv (per combo / difference, per column 0..16: quantiles, mean, share at zero) and OUT_DIR/A3G_meta.json.
Column s of delay_china_installed is the end of label s - 1: column 0 = end-2026, 8 = end-2028, 16 = end-2030 (D-RS-ARTFIG2-08).
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEEDS = (1, 2, 3, 4, 5)
COMBOS = {
    "fold_allies": "match_ndaa10323_fold_allies+retal_tcf",
    "fold_us": "match_ndaa10323_fold+retal_tcf",
    "s10323": "match_ndaa10323+retal_tc",
    "pkg_h200": "ndaa_fy27_final_h200+retal_tc",
    "pkg": "ndaa_fy27_final+retal_tc",
}
DIFFS = {
    "d_allies_minus_fold_us": ("fold_allies", "fold_us"),
    "d_s10323_minus_fold_allies": ("s10323", "fold_allies"),
    "d_s10323_minus_fold_us": ("s10323", "fold_us"),
    "d_pkg_h200_minus_pkg": ("pkg_h200", "pkg"),
}
LABELS = ["end-2026"] + [f"end-{y}Q{q}" for y in range(2027, 2031) for q in range(1, 5)]


def load(exp, combo, key):
    """One export array, seeds concatenated."""
    return np.concatenate([np.load(f"{exp}/{combo}/s{s}.npz")[key] for s in SEEDS])


def main(exp, out):
    """Per-quarter China delay series and per-run differences per combo; writes A3G_series.csv and A3G_meta.json."""
    exp, out = Path(exp), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    X, ids = {}, None
    for k, c in COMBOS.items():
        v, cut = load(exp, c, "delay_china_installed"), load(exp, c, "cut")
        pre = np.arange(v.shape[1])[None, :] < cut[:, None]  # quarters before the run's cut (D-RS-ARTFIG2-09a)
        if not np.array_equal(np.isnan(v), pre):
            raise SystemExit(f"{c}: NaN not exactly the pre-cut quarters")
        X[k] = np.where(pre, 0.0, v)  # no controls yet: 0 months of delay
        d = load(exp, c, "draw_ids")
        if ids is None:
            ids = d
        elif not np.array_equal(ids, d):
            raise SystemExit(f"draw_ids differ for {c}")
    for k, (a, b) in DIFFS.items():
        X[k] = X[a] - X[b]
    rows = []
    for k, v in X.items():
        for s in range(v.shape[1]):
            x = v[:, s]
            q = np.nanquantile(x, [0.05, 0.25, 0.5, 0.75, 0.95])
            rows.append(
                dict(
                    series=k,
                    combo=COMBOS.get(k, " minus ".join(COMBOS[c] for c in DIFFS.get(k, ()))),
                    step=s,
                    label=LABELS[s],
                    n=int(np.isfinite(x).sum()),
                    n_nan=int(np.isnan(x).sum()),
                    p05=q[0],
                    p25=q[1],
                    p50=q[2],
                    p75=q[3],
                    p95=q[4],
                    mean=float(np.nanmean(x)),
                    share_zero=float(np.mean(np.abs(x) < 1e-9)),
                )
            )
    T = pd.DataFrame(rows)
    T.to_csv(out / "A3G_series.csv", index=False)
    man = json.loads((exp / "manifest.json").read_text())
    meta = dict(
        run_id=man["run_id"],
        git_head=man["git_head"],
        export_dir=str(exp),
        seeds=list(SEEDS),
        n=int(ids.shape[0]),
        array="delay_china_installed",
        columns="0 = end-2026, 8 = end-2028, 16 = end-2030",
        decision="D-RS-ARTFIG2-09",
    )
    (out / "A3G_meta.json").write_text(json.dumps(meta, indent=1))
    print(T[T.step.isin([8, 16])][["series", "label", "p05", "p50", "p95", "mean", "share_zero"]].round(2).to_string())


FILL_LEVELS = [
    ("fold_allies", "delay_fold_allies", "Sec. 10323 folded by the executive with the allies following (match_ndaa10323_fold_allies+retal_tcf)"),
    ("fold_us", "delay_fold_us", "Sec. 10323 folded by the executive, US only (match_ndaa10323_fold+retal_tcf)"),
    ("s10323", "delay_s10323", "Sec. 10323 alone (match_ndaa10323+retal_tc)"),
    ("pkg_h200", "delay_pkg_h200", "FY27 NDAA package + the H200 stock released, no fold (ndaa_fy27_final_h200+retal_tc)"),
    ("pkg", "delay_pkg", "FY27 NDAA package (ndaa_fy27_final+retal_tc)"),
]
FILL_DIFFS = [
    ("d_allies_minus_fold_us", "diff_fold_allies_minus_fold_us", "fold with allies following minus US-only fold"),
    ("d_pkg_h200_minus_pkg", "diff_pkg_h200_minus_pkg", "package + H200 minus package"),
]



def _m1(v: float) -> str:
    """Months at most 1 decimal (artstyle.fmt_months): 0 -> '0'; 0 < |v| < 0.1 -> '<0.1' / '>-0.1'."""
    v = float(v)
    if v == 0:
        return "0"
    if abs(v) < 0.1:
        return "<0.1" if v > 0 else ">-0.1"
    return f"{v:.1f}"


def _diff_text(r) -> str:
    """FILL_A3 named-state difference text. MATCH_MONTHS_1DP=1 (PILZ-MERGE packs3, final check A06; set by merge_packs env.sh): months
    at most 1 decimal (the precision rule); unset: the earlier 2-decimal text (older packs rebuild bit for bit)."""
    import os
    if os.environ.get("MATCH_MONTHS_1DP", "") == "1":
        return f"{_m1(r.p05)} to {_m1(r.p95)} months (5-95%); mean {_m1(r['mean'])}; {100 * r.share_zero:.0f}% of runs at 0"
    return f"{r.p05:.2f} to {r.p95:.2f} months (5-95%); mean {r['mean']:.2f}; {100 * r.share_zero:.0f}% of runs at 0"


def fill(d, out):
    """FILL_A3.csv rows from A3G_series.csv."""
    d = Path(d)
    T = pd.read_csv(d / "A3G_series.csv")
    m = json.loads((d / "A3G_meta.json").read_text())
    src = (
        f"~/match_data/qexport/{m['run_id']} (D-RS-QX-01); run {m['run_id']} seeds 1-5 n {m['n']}; "
        f"validation/restructure/artfig2/src/grid_a3.py; D-RS-ARTFIG2-09"
    )
    unit = "months of China's installed-compute delay at {} (calendar), per run; static China; {}"
    rows = []
    for yr, step in (("2028", 8), ("2030", 16)):
        for k, key, lab in FILL_LEVELS:
            r = T[(T.series == k) & (T.step == step)].iloc[0]
            rows.append(
                dict(
                    key=f"{key}_{yr}",
                    value_text=f"{r.p05:.1f}{' to ' if r.p05 < 0 else '-'}{r.p95:.1f} months",
                    unit=unit.format(f"end-{yr}", lab),
                    stat="5-95 range only",
                    source=src,
                    status="filled",
                )
            )
        for k, key, lab in FILL_DIFFS:
            r = T[(T.series == k) & (T.step == step)].iloc[0]
            rows.append(
                dict(
                    key=f"{key}_{yr}",
                    value_text=_diff_text(r),
                    unit=unit.format(f"end-{yr}", lab + ", same runs (negative = less delay)"),
                    stat="5-95 + mean (named-state difference)",
                    source=src,
                    status="filled",
                )
            )
    rows.append(
        dict(
            key="delay_fold_h200_2030",
            value_text="superseded",
            unit="see delay_pkg_h200_* and diff_pkg_h200_minus_pkg_*",
            stat="status",
            source="FILL_A2_runs2.csv delay_fold_h200_2030 (match_ndaa10323_fold_h200+retal_tcf); D-RS-ARTFIG2-09",
            status="replaced by H200 alone, per the owner's one-thing-at-a-time rule",
        )
    )
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows)[["key", "value_text"]].to_string())


if __name__ == "__main__":
    if sys.argv[1] == "fill":
        fill(*sys.argv[2:])
    else:
        main(*sys.argv[1:])
