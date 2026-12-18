"""Mirror lane proposal: US (and West) large-cluster share of installed H100e by year-end 2024..2030.
usage: python -I mk_proposal.py EVIDENCE_DIR  (reads epoch_us_clusters.csv, epoch_us_datacenters.csv, epoch_owner_shares.csv; writes proposal.csv)
US installed totals end-2026..2030 (M H100e, p05/p50/p95 over 2000 draws) are from ~/match_data/qexport/grid-20261209-bb59b233/baseline/s1.npz
(us_installed_end2026_baseline; us_installed_baseline columns 3, 7, 11, 15 = end-2027..end-2030), copied here as constants."""
import csv
import sys
from pathlib import Path

import pandas as pd

GRID = {2026: (26.88, 38.65, 52.07), 2027: (71.76, 104.57, 140.82), 2028: (135.04, 198.79, 270.60), 2029: (215.99, 334.56, 481.62),
        2030: (312.14, 522.25, 832.47)}
F_US = (0.70, 0.75, 0.80)          # PZMR-005 / B8-014
C_IN = (0.80, 0.90, 0.97)          # PZMR-029: share of large owners' chips in >=2k clusters (judgement)
N_OTHER = (0.15, 0.30, 0.50)       # PZMR-029: share of 'Other' in frontier-serving large clusters (judgement)
INCUMBENT = (0.50, 0.75, 0.90)     # validation/pilz/allcompute/src/allcompute.py US_SHARES (assumed)
WEST_SHIFT = (-0.03, -0.02, -0.01)  # judgement from PZMR-004 (allies 12-14% of West H100e, lower large share)


def main(ev):
    ev = Path(ev)
    gc = pd.read_csv(ev / "epoch_us_clusters.csv")
    dc = pd.read_csv(ev / "epoch_us_datacenters.csv")
    ow = pd.read_csv(ev / "epoch_owner_shares.csv").set_index("End date")
    dcu = dc[dc.region == "us"].set_index("year_end")["h100e"] / 1e6
    within = gc[(gc.region == "us") & (gc.owners == "all")].set_index("year_end")["share_ge2k"]
    within_w = gc[(gc.region == "west") & (gc.owners == "all")].set_index("year_end")["share_ge2k"]
    world = ow["world"] / 1e6
    tot = {2024: (F_US[0] * world["2024-06-30"], F_US[1] * world["2024-09-30"], F_US[2] * world["2024-12-31"]),
           2025: (F_US[0] * world["2025-06-30"], F_US[1] * world["2025-09-30"], F_US[2] * world["2025-12-31"]), **GRID}
    L = {2024: ow.loc["2024-12-31", "large_share_of_non_china"], 2025: ow.loc["2025-12-31", "large_share_of_non_china"]}
    rows = []
    for y in range(2024, 2031):
        lo_t, mid_t, hi_t = tot[y]
        lb = (dcu[y] / hi_t, dcu[y] / mid_t, dcu[y] / lo_t)
        Ly = L.get(y)
        disc = tuple(Ly * c + (1 - Ly) * n for c, n in zip(C_IN, N_OTHER)) if Ly is not None else (None,) * 3
        if y <= 2026:
            p = INCUMBENT
            status = "incumbent retained: evidence-consistent, not evidence-pinned"
            why = ("Central not moved: the disclosure-route central rests on one independent B source family (Epoch owners/data-centre hubs) plus "
                   "lane judgement (c, n), and the A primaries (Nvidia, Meta, Microsoft, AWS, CoreWeave) are context, not quantities on the row's basis; "
                   "under CONVENTIONS section 2(a) a central moves only on a primary on-basis source or two independent A/B sources. "
                   "Nothing to widen: the evidence band lies inside 0.50-0.90.")
        else:
            p = (0.45, 0.75, 0.92)
            status = "widened judgement (no site-level evidence for this year)"
            why = ("Widen-only: p05 0.50->0.45 because Nvidia's non-hyperscaler customers led growth as revenue diversified (PZMR-022) and the Epoch "
                   "site lower bound is horizon-truncated after 2027 (PZMR-008); p95 0.90->0.92 because the large-owner share rose 0.67 (2022Q1) -> 0.82 "
                   "(2025Q4) (PZMR-017) and the tracked US pipeline is gigawatt campuses (PZMR-009). Central kept.")
        f = lambda t: "; ".join("" if v is None else f"{v:.2f}" for v in t)
        method = (f"Lower bound (site route, PZMR-030): Epoch-tracked US AI data-centre H100e {dcu[y]:.2f}M / US installed {lo_t:.1f}|{mid_t:.1f}|{hi_t:.1f}M "
                  f"= {f(lb)} (high total..low total){' [2024-25 totals = f_us 0.70|0.75|0.80 x Epoch world sold compute lagged 2|1|0 quarters, PZMR-005/018/019]' if y <= 2025 else ' [grid-20261209 baseline US installed p05|p50|p95]'}"
                  f"{'; horizon-truncated (PZMR-008), not a binding floor' if y >= 2027 else ''}. "
                  f"Upper reference (PZMR-003): within-dataset share in GPU clusters dataset {within.get(min(y, 2025)):.3f}{' (2025 value; dataset ends mid-2025)' if y > 2025 else ''} "
                  f"(biased up: dataset covers 10-20% of aggregate and selects large clusters, PZMR-001). "
                  + (f"Disclosure route (PZMR-029): L={Ly:.3f} x c 0.80|0.90|0.97 + (1-L) x n 0.15|0.30|0.50 = {f(disc)}. " if Ly is not None else
                     "Disclosure route: no owner-share data for this year (Epoch owners hub ends 2025Q4). ")
                  + why)
        rows.append(dict(region="US", year_end=y, p05=p[0], p50=p[1], p95=p[2], status=status,
                         site_lower_bound_mid=round(lb[1], 3), disclosure_low=None if disc[0] is None else round(disc[0], 3),
                         disclosure_mid=None if disc[1] is None else round(disc[1], 3), disclosure_high=None if disc[2] is None else round(disc[2], 3),
                         within_dataset_share=round(within.get(min(y, 2025)), 3), incumbent="0.5|0.75|0.9",
                         claim_ids="PZMR-001;003;005;006;008;009;017;018;019;021;022;029;030", method=method))
        pw = tuple(round(a + b, 2) for a, b in zip(p, WEST_SHIFT))
        rows.append(dict(region="West (US + allies)", year_end=y, p05=pw[0], p50=pw[1], p95=pw[2], status="widened judgement (US row shifted)",
                         site_lower_bound_mid=None, disclosure_low=None, disclosure_mid=None, disclosure_high=None,
                         within_dataset_share=round(within_w.get(min(y, 2025)), 3), incumbent="0.5|0.75|0.9 (US value, applied to West)",
                         claim_ids="PZMR-004;PZMR-016",
                         method=("US row shifted by -0.03|-0.02|-0.01 (judgement): in the GPU clusters dataset allies are 12-14% of West H100e with a within-dataset "
                                 "large-cluster share of 0.77 (2024) / 0.85 (2025) vs US 0.98 (PZMR-004), and allied compute leans to public HPC and sovereign "
                                 "projects; 0.13 x (0.98-0.81) = ~0.02. No West installed total in the grid export, so no West site lower bound.")))
    with open(ev / "proposal.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(pd.DataFrame(rows).drop(columns=["method", "claim_ids", "incumbent"]).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
