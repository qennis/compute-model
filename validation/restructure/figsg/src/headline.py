"""cts_pack/headline.csv on CALENDAR dates: end-2027, end-2028, end-2030; no new controls and each package.
Levels / multiple / years behind from the all-chips run (stock_def=all, China excl. rented abroad and compliant cards); delays from the
canonical run. One row per quantity x scenario x date, p05/p10/p50/p90/p95 over draws, with the run id.
usage: headline.py CANON_DIR ALL_DIR [--extra=DIR,..] [--all-extra=DIR,..] [--out=PATH]"""

import csv
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs as F

from pipeline.paths import release_dir

DATES = (("end-2027", 2028.0, "end-2027Q4"), ("end-2028", 2029.0, "end-2028Q4"), ("end-2030", 2031.0, "end-2030Q4"))


def main(argv):
    """Write headline.csv from the canonical and all-chips exports named in argv."""
    lst = lambda k: [Path(p).expanduser() for a in argv if a.startswith(k) for p in a.split("=", 1)[1].split(",") if p]
    pos = [a for a in argv if not a.startswith("--")]
    out = next((Path(a.split("=", 1)[1]).expanduser() for a in argv if a.startswith("--out=")), release_dir() / "cts_pack" / "headline.csv")
    E = F.Export(Path(pos[0]).expanduser(), None, Path(pos[1]).expanduser(), extra=lst("--extra="), all_extra=lst("--all-extra="))
    pts = F.cts_points()
    hist = [(xx, m) for xx, m, lo, hi, r in F.cts(pts, "HIST-US") if xx < 2027.0 - 1e-9]
    hist_src = "; ".join(f"CTS_POINTS {r['point_id']}" for xx, m, lo, hi, r in F.cts(pts, "HIST-US") if xx < 2027.0 - 1e-9)
    rows = []

    def add(q, scen, combo, run, date, unit, a, src):
        """Append one row of percentiles over draws."""
        a = np.asarray(a, float)
        v = dict(zip(("p05", "p10", "p50", "p90", "p95"), np.nanpercentile(a, F.PCT))) if np.isfinite(a).any() else {}
        rows.append(
            dict(
                quantity=q,
                scenario=scen,
                combo=combo,
                run=run,
                date=date,
                unit=unit,
                n_draws=len(a),
                **{k: f"{x:.6g}" for k, x in v.items()},
                share_inf=f"{np.mean(np.isinf(a)):.4f}",
                source=src,
            )
        )

    levels = [(F.NNC, "No new controls")] + E.pk_all()
    for combo, scen in levels:
        if not E.has_all(combo):
            continue
        cn, s_cn, us, s_us, basis = E.cn(combo)
        run = E.allx.rid(combo)
        ud = np.concatenate([[x for x, _ in hist], E.cn_dates])
        up = np.concatenate([np.tile([m for _, m in hist], (us.shape[0], 1)), us], axis=1)
        for lab, x, _ in DATES:
            t = int(np.argmin(np.abs(E.cn_dates - x)))
            assert abs(E.cn_dates[t] - x) < 1e-9
            for nm, arr, src in (("China installed AI compute (all chips, excl. rented abroad)", cn[:, t], s_cn), ("US installed AI compute", us[:, t], s_us)):
                add(nm, scen, combo, run, lab, "M H100e", arr, f"{src} [column {t}]")
                add(nm, scen, combo, run, lab, "M B300e", arr / F.HB, f"{src} [column {t}] / {F.HB} H100e per B300e")
            add("US ÷ China installed multiple (per draw)", scen, combo, run, lab, "x", us[:, t] / cn[:, t], f"({s_us}) / ({s_cn}) [column {t}]")
            lag, _at = F.years_behind(cn[:, t], up, ud, E.cn_dates[t])
            add(
                "Years behind (how many years earlier the US had China's level)",
                scen,
                combo,
                run,
                lab,
                "years",
                lag,
                f"years_behind({s_cn}; US: {hist_src} medians then {s_us}) [column {t}]",
            )
    for combo, scen in E.pkgs():
        X = E.owner(combo)
        cols = X.m["columns"]["delay"]
        for key, side, nm in (
            ("relative_installed", "china_instant", "Delay, China less West (months)"),
            ("delay_china_installed", "china_instant", "Delay, China alone (months)"),
            ("delay_west_installed", "west_instant", "Delay, West alone (months)"),
        ):
            if False:  # D-RS-FIGSG-01 rejected: the model's own delays are used
                d, cut, src = E.delay_scope(combo)
            elif False:  # China (pack basis) less the grid's West, same column
                dc, cut, s1 = E.delay_scope(combo)
                dw, _, s2 = E.delay(combo, "delay_west_installed")
                d, src = np.where(np.isfinite(dw), dc - dw, np.where(np.arange(dc.shape[1])[None, :] >= cut[:, None], dc, np.nan)), f"({s1}) - ({s2})"
            else:
                d, cut, src = E.delay(combo, key)
            for lab, _x, qlab in DATES:
                j = list(cols[side]).index(qlab)
                rr = E.rid(combo)
                add(
                    nm,
                    scen,
                    combo,
                    rr,
                    lab,
                    "months",
                    np.nan_to_num(d[:, j], nan=0.0),
                    f"{src} [column {j} = {qlab} at the {side.split('_')[0]} instant; NaN before the draw's cut read as 0; "
                    f"share past cut {np.mean(np.isfinite(d[:, j])):.3f}]",
                )
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["quantity", "scenario", "combo", "run", "date", "unit", "p05", "p10", "p50", "p90", "p95", "n_draws", "share_inf", "source"]
        )
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", out)


if __name__ == "__main__":
    main(sys.argv[1:])
