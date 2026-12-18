"""PILZ-MERGE mirror lane: UNLIKE_PUBLISHED.csv, every already-published China-vs-US (or West) number that compared unlike stock
definitions (China frontier-usable at T2k against the all-chips US), with its value once the US is counted on China's definition
(D-PILZ-MERGE-MIRROR-01; threshold China against the threshold-mirrored US, everything else at the published basis).

Inputs: validation/pilz/merge_mirror/UNLIKE_INVENTORY.csv (the inventory of the article pack 2026-12-09, the CTS pack 2026-12-09 and
the public repo v1.0.0; read-only scan) and RESULTS.csv of mirror.py (variant fu, paired per draw).
Usage: python validation/pilz/merge_mirror/src/unlike.py RESULTS.csv OUT.csv
"""

import csv
import re
import sys

import pandas as pd

FLAT = ("unchanged: a delay comparison (each side against its own path). The mirror factor is the same on the West's baseline and "
        "shocked paths and flat in time over end-2026..end-2030 on every draw, so it cancels from the West's delay and from China minus West")
CTS = "unchanged: the China side is all chips (stock_def all), so the comparison was already like for like (mirror factor 1)"


def fmt(x, kind):
    if kind == "us_level_beside_china":
        return f"{x:.0f}"
    return f"{x:.1f}"


def main(res_path, out_path):
    R = pd.read_csv(res_path)
    R = R[R.variant == "fu"]
    get = {(r.key, r.us_basis, r.basis): r for r in R.itertuples()}
    inv = list(csv.DictReader(open(sys.argv[3] if len(sys.argv) > 3 else "validation/pilz/merge_mirror/UNLIKE_INVENTORY.csv")))
    out = []
    for r in inv:
        w, kind, sk, ch, us_side = r["where"], r["quantity_kind"], r["source_key"], r["china_side"], r["us_side"]
        row = dict(where=w, id=r["id"], old_text=r["old_text"], old_value=r["old_value"], mirrored_value="", mirrored_range="",
                   recomputed_old="", note="")
        if "A15_data" in w or "A1_us" in w:  # figure data: the end-2030 point stands for the series (SERIES.csv has all 17)
            k_ = "ndaa" if "package" in r["old_text"] else "nnc"
            sk = {"multiple": f"multiple_{k_}_2030", "years_behind": f"lead_years_{k_}_2030"}.get(kind, "us_installed_2030")
        m = re.search(r"(multiple|lead_years|us_installed|lead_years_added)_(?:(nnc|ndaa)_)?(\d{4})(_avg_rate)?", sk + " " + r["id"])
        if "ALL CHIPS" in ch or "cts_pack" in w and kind in ("multiple", "years_behind", "us_level_beside_china"):
            row.update(mirrored_value=r["old_value"], note=CTS)
        elif kind in ("other",) and ("West" in us_side or "relative" in sk or "delay" in sk.lower() or "net_gap" in sk):
            row.update(mirrored_value=r["old_value"], note=FLAT)
        elif "overwatch" in r["id"].lower() or "FILL_A2" in w:
            row.update(mirrored_value=r["old_value"], note="unchanged: the AI OVERWATCH cap is half of US additions by statute (every chip), not a stock comparison")
        elif kind in ("gap_h100e", "ratio_pct") or ("GRID" in w and kind != "other"):
            fr = get.get(("china_over_west_installed_nnc_2030", "b", "mirrored"))
            row.update(note="GRID relative h100e cells (China / West ratio, China - West gap, 246 combos): West x the factor per draw "
                       "(grid.build mirrors them under us_stock_mirror on), so ratios rise by 1/s (s 0.59|0.76|0.90 drawn); recomputed in the "
                       "rebuilt grid, not here. Reference, no new controls, installed, end-2030: China / West "
                       + (f"{get[('china_over_west_installed_nnc_2030', 'b', 'unmirrored')].p50:.4f} -> {fr.p50:.4f}" if fr is not None else "n/a"))
        elif m:
            what, side, year, avg = m.group(1), m.group(2), m.group(3), m.group(4)
            basis = "tc" if us_side.strip().startswith("us_installed_shocked") else "b"
            k = {"nnc": "nnc", "ndaa": "pkg", None: None}[side]
            if "added" in sk or "added" in r["id"]:
                key = f"lead_years_added_pkg_{year}"
            elif what == "us_installed":
                key = f"us_installed_{year}"
            elif avg:
                key = f"lead_years_{k}_{year}_avg_rate"
            else:
                key = f"{what}_{k}_{year}"
            new, old = get.get((key, basis, "mirrored")), get.get((key, basis, "unmirrored"))
            if new is None:
                row.update(note=f"no result row for {key} ({basis})")
            else:
                d = get.get((key, basis, "diff_mirrored_minus_unmirrored"))
                row.update(mirrored_value=fmt(new.p50, kind), mirrored_range=f"{fmt(new.p05, kind)}-{fmt(new.p95, kind)}",
                           recomputed_old=f"{old.p50:.4g}",
                           note=f"{key}, US basis {'package + truce collapse (us_installed_shocked)' if basis == 'tc' else 'no new controls (us_installed_baseline)'}; "
                                f"paired per-draw change {d.p50:+.2f} ({d.p05:+.2f} to {d.p95:+.2f})" if d is not None else key)
        elif "A1 caption" in r["id"]:
            row.update(note="caption without a number: the A1_us / A1_us_log US line becomes the mirrored US (x s per draw; end-2030 rows above)")
        else:
            row.update(note="not mapped: check by hand")
        if ("A15_data" in w or "A1_us" in w) and row["mirrored_value"]:
            row["note"] = "figure series (17 quarter ends; the end-2030 point here, every point in SERIES.csv). " + row["note"]
        if "plan_final" in w or "keys.csv" in w:
            row["note"] = "DRAFT (article_build tgz, older build 1857fdc1). " + row["note"]
        out.append(row)
    with open(out_path, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        wr.writeheader()
        wr.writerows(out)
    print(len(out), "rows;", sum(1 for o in out if o["note"].startswith("not mapped")), "not mapped")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
