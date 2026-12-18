"""D-PILZ-BANDWIDTH-01..03: append the lane's parameter rows and derivations (judgement rows on the captured specs and the debate
rulings). Run once from the repo root; then python -m pipeline.derivations.generate --write. Idempotent: rows already present are kept."""
import csv
import json

H = 1979.0  # H100 SXM dense FP8 TFLOP/s (PBW-S-011/012, Q4-4-017): the H100e basis
TAG = "[lane PILZ bandwidth, 2026-12-17]"
R = []  # (param, file, block, unit, low, central, high, ids, reason)


def r(param, f, block, unit, lo, c, hi, ids, why):
    R.append((param, f, block, unit, lo, c, hi, ids, why))


M = "params/china_nonhbm.csv"
r("nonhbm.demand_cap_mcards_yr", M, "china_nonhbm", "M chips a year", 1.0, 2.75, 5.5,
  "PBW-D-001;PBW-D-003;RCC-017;RCC-018;PBW-D-019;PBW-D-013;PBW-D-009;PBW-D-010;CONVOUT-CTS-HBM-005;B6-015;RCC-008;RCC-010",
  "Read under model.nonhbm_count full (china.nonhbm_capc; D-PILZ-BANDWIDTH-01, -02, -02a). The most domestic non-HBM (LPDDR / HiBL-class) AI chips China absorbs a year, held constant in chips (so it grows in H100e with compute per chip made); beyond it chips the HBM tiers cannot supply are not made. Lead's ruling via debate (debate log bandwidth_nonhbm.csv in the lane work folder; decisions D-PILZ-BANDWIDTH-02, re-derived in -02a): the advocate's final 2.5M (1.0-6.0) and the skeptic's 3.0M (1.3-5.5) total low-bandwidth cap are both gross ceilings; with Nvidia's compliant shipments frozen (PBW-D-013) nothing is netted (the first ruling's ~0.5M post-freeze RTX flow had no source and is dropped), so the central is their midpoint, 2.75M. Low 1.0M: more than 1M low-bandwidth cards were absorbed in 2026 alone (RCC-017). High 5.5M: the total-cap 95th; 6M+ rests on an order book both sides discounted (RCC-008, RCC-010) and exceeds the whole 2025 market of 4M cards (PBW-D-001). Grade C testimony throughout, so the range is wide. Not netted in code against nonfab.compliant.")
r("nonhbm.h100e_per_card0", M, "china_nonhbm", "H100e per chip", round(804 / H, 4), round(1000 / H, 4), round(1000 / H, 4),
  "PBW-S-007;PBW-S-008;PBW-S-056;PBW-S-057;Q4-4-003;RRTL-015;PBW-S-011;PBW-S-012",
  "Read under model.nonhbm_count full. H100e of a domestic non-HBM chip at 2027Q1 (the 950PR): 1,000 TFLOP/s dense FP8 (Epoch chip_types PBW-S-008; Huawei keynote Q4-4-003) over the H100's 1,979 (PBW-S-012) = 0.505. Low: the 950DT as shipped in Huawei's Atlas 650E, 6.43 PFLOP/s FP8 over 8 chips = 804 TFLOP/s (PBW-S-057), the same logic die (RRTL-015): 0.406. High = central (the spec). Later chips (960PR) come in through compute per chip made, not this row.")

L = "params_levels/bandwidth.csv"
note = "Read only by pipeline/levels/bandwidth.py (params_levels/ is not read by the model). Memory bandwidth per H100e (TB/s per 8-bit dense H100-equivalent, H100 = 1,979 TFLOP/s, PBW-S-012) of "
def b(param, lo, c, hi, ids, what):
    r(param, L, "bandwidth", "share" if ".nonhbm_share." in param else "TB/s per H100e", round(lo, 3), round(c, 3), round(hi, 3), ids, note + what)

b("bw.dom_hbm.2027", 5.6, 7.5, 4.0 / (804 / H), "PBW-S-005;PBW-S-006;PBW-S-009;PBW-S-010;PBW-S-056;PBW-S-057;Q4-4-039;RHBM2-013;QS-TI-004;RASC-008;RT20a-005;CONVOUT-BRK-001;CONVOUT-BRK-002",
  "China's domestic HBM-class chips entering at 2027Q1 (linear to the 2030 row, held after), an H100e-weighted mix. Re-derived (D-PILZ-BANDWIDTH-03a, lead's ruling via debate, debate log bandwidth_domhbm.csv in the lane work folder) after the independent check: the 950DT alone (4.0 TB/s over 973 TFLOP/s, PBW-S-009/010, = 8.14) overstated a Q1 that is the first quarter of the 950DT ramp (large-scale supply from the turn of the year, QS-TI-004; 2026 DT share not high, CONVOUT-BRK-002; 960DT volume only from July 2027, CONVOUT-BRK-001), while the 910C's foreign HBM stockpile is modelled spent in 2026 (Epoch, RHBM2-012/013) so 2027 910C competes with the 950DT for CXMT HBM (RT20a-005). Advocate 8.0 (6.2-9.85), skeptic 7.0 (5.6-9.85); central their midpoint 7.5 (roughly 910C 20-25% at 3.2 / 1,504 = 4.21, PBW-S-005/006; 950DT 65-70%; others 10%); low 5.6 (a 65% 910C quarter); high the 950DT as shipped, 4.0 / 804 (PBW-S-056/057) = 9.85.")
b("bw.dom_hbm.2030", 6.0, 8.55, 38.4 / (7200 / H), "PBW-S-045;PBW-S-046;PBW-S-049;PBW-S-050;PBW-S-051;PBW-S-052;PBW-S-054;PBW-S-055;Q4-4-039;Q6-2-027",
  "China's domestic HBM-class chips entering at 2030Q1. Re-derived (D-PILZ-BANDWIDTH-03a, lead's ruling via debate): the mix of the Ascend 970 (2026 roadmap, 14.4 TB/s over 3,600 TFLOP/s, PBW-S-049/050, = 7.92; 2025 keynote 4,000, PBW-S-045/046, = 7.12) and the 980 (preliminary 38.4 / 7,200, PBW-S-051/052, = 10.55) on the one-generation-a-year cadence (970 2028, 980 2029; Q4-4-039, Q6-2-027) with slip risk. Advocate 9.4 (7.1-10.55: 980 60%), skeptic 7.7 (6.0-10.0: a year's slip, 970 with some 960DT); central their midpoint 8.55; low 6.0 by judgement (other designers' parts and slips), high the 980's 10.55.")
b("bw.dom_nonhbm.2027", 2.4 / (2000 / H), 1.4 / (1000 / H), 1.6 / (1000 / H), "PBW-S-007;PBW-S-008;PBW-D-017;RHBL-003;PBW-S-047;PBW-S-048",
  "China's domestic non-HBM chips entering in 2027. Central the 950PR's Atlas 350 card, 1.4 TB/s (PBW-D-017, RHBL-003) over 1,000 TFLOP/s (PBW-S-008) = 2.77; high the 1.6 TB/s spec (PBW-S-007) = 3.17; low the 960PR, 2.4 / 2,000 (PBW-S-047/048) = 2.37.")
b("bw.dom_nonhbm.2030", 1.8, 2.4 / (2000 / H), 1.6 / (1000 / H), "PBW-S-047;PBW-S-048;PBW-S-053;PBW-S-007",
  "China's domestic non-HBM chips entering in 2030. No non-HBM part after the 960PR is announced: central the 960PR, 2.4 / 2,000 (PBW-S-047/048, PBW-S-053) = 2.37; high the 950PR's 3.17; low 1.8 by judgement (a successor raising compute faster than its LPDDR-class memory).")
b("bw.smuggled.2027", 8.0 / (5000 / H), 3.35, 4.8, "PBW-S-011;PBW-S-013;PBW-S-014;PBW-S-017;PBW-S-018;PBW-S-022",
  "smuggled chips entering in 2027: central the H100 (3.35 / 1,979, PBW-S-011); high the H200 (4.8, PBW-S-013/014); low the B300 (8.0 / 5,000 = 3.17, PBW-S-017/018).")
b("bw.smuggled.2030", 19.2 / (17500 / H), 22.0 / (17500 / H), 3.35, "PBW-S-019;PBW-S-020;PBW-S-030;PBW-S-031;PBW-S-011;PBW-S-017",
  "smuggled chips entering in 2030: Rubin, 19.2 TB/s as shipped (PBW-S-019/031) or 22 preliminary (PBW-S-030) over 17,500 TFLOP/s (PBW-S-020) = 2.17-2.49; central 2.49, high the H100's 3.35 (older parts still moving).")
b("bw.licensed", 8.0 / (5000 / H), 4.8, 4.8, "PBW-S-013;PBW-S-014;RWEBRE-010;RWEBRE-013;PBW-S-017",
  "the licensed stream from 2027: the H200 (4.8 / 1,979, PBW-S-013/014; IFP's licensed chip, RWEBRE-010/013); low a Blackwell-class licensed part at the B300's 3.17 (PBW-S-017).")
b("bw.compliant", 1.398 / 0.303, 1.398 / 0.303, 1.792 / 0.30, "RCC-020;RCC-024;RCC-028;PBW-S-042;RCC-023;PBW-S-044",
  "the export-compliant RTX-class cards: RTX PRO 5500 / 6000D 1.398 TB/s (RCC-020, RCC-028) at the TPP-4,800 ceiling of 0.303 H100e (RCC-024) = 4.61 (central and low); high the RTX 5090D, 1.792 TB/s (PBW-S-042) at 0.30 H100e (RCC-023) = 5.97 (the RTX PRO 5000, 1.344 / 0.26, PBW-S-044 and RCC-023, is 5.17).")
b("bw.stockpile", 1.6 / (800 / H), 3.2 / (1504 / H), 1.228 / (376 / H), "PBW-S-005;PBW-S-006;PBW-S-003;PBW-S-004;Q4-4-031",
  "the stockpile of foreign-made Ascend dies with stockpiled HBM: central the 910C, 3.2 / 1,504 (PBW-S-005/006) = 4.21; high the 910B on Epoch's 1.228 TB/s and 376 TOP/s (PBW-S-003/004) = 6.46; low the 910B on 1.6 TB/s and 800 TOP/s (Q4-4-031) = 3.96.")
b("bw.rented", 8.0 / (5000 / H), 3.35, 4.8, "PBW-S-011;PBW-S-013;PBW-S-017",
  "compute rented abroad (Western cloud parts): central the H100 3.35 (PBW-S-011); high the H200 4.8 (PBW-S-013); low the B300 3.17 (PBW-S-017).")
b("bw.stock0.domestic", 1.6 / (1000 / H), 3.2 / (1504 / H), 1.228 / (376 / H), "PBW-S-005;PBW-S-006;PBW-S-003;PBW-S-004;PBW-S-007;PBW-S-008;Q4-4-047",
  "the end-2026 domestic stock: mostly 910C (Epoch's 2025-26 shipments, Q4-4-047) at 4.21 (PBW-S-005/006); low the 950PR 3.17 (PBW-S-007/008); high the 910B on Epoch's figures 6.46 (PBW-S-003/004).")
b("bw.stock0.smuggled", 8.0 / (5000 / H), 3.35, 4.8, "PBW-S-011;PBW-S-013;PBW-S-017",
  "the end-2026 smuggled stock: H100 3.35 central (PBW-S-011), H200 4.8 high (PBW-S-013), Blackwell 3.17 low (PBW-S-017).")
b("bw.stock0.licensed", 4.8, 14.0, 4.0 / (296 / H), "PBW-S-001;PBW-S-002;PBW-S-038;PBW-S-039;PBW-D-005;PBW-D-006;RWEBRE-013;PBW-S-013",
  "the end-2026 licensed stock: the H20 is 4.0 TB/s over 296 TFLOP/s (PBW-S-001/002, PBW-S-038/039) = 26.7 (high: all H20); low 4.8 (all H200 / H800-class). Central 14 by arithmetic: about 1.65M H20 (1M in 2024 and a 600-700k stockpile, PBW-D-005/006) x 0.15 H100e = 0.25M H100e at 26.7, plus about 0.3M H100e of H800 / A800 / H200 (RWEBRE-013) at about 4: (0.25 x 26.7 + 0.31 x 4) / 0.56 = 14.1.")
b("bw.dom.nonhbm_share.2027", 0.10, 0.26, 0.45, "CONVOUT-CTS-HBM-005;RVOL-009;Q4-4-002;Q4-4-047;RRTL-015;Q4-4-039;PBW-D-018;RHBL-008",
  "(share, not TB/s) the product floor: the share of domestic chips made without HBM by choice (the PR line for prefill and recommendation, RRTL-015), whatever the HBM supply; the bandwidth reads max(this share, the run's HBM-short share). Lead's ruling via debate (debates/bandwidth_nonhbm.csv): the median of the final centrals (advocate 0.28, skeptic 0.25, TrendForce via CTS 25%, CONVOUT-CTS-HBM-005); range the union of the final ranges. Huawei's H1 2026 actual ~24% (Q4-4-047), Q2 2026 45% (Q4-4-002), plan 50% (RVOL-009) under HBM shortage.")
b("bw.dom.nonhbm_share.2030", 0.05, 0.21, 0.45, "CONVOUT-CTS-HBM-005;Q4-4-039;PBW-D-018;RRTL-015",
  "(share, not TB/s) the product floor in 2030 (linear from 2027): lead's ruling via debate, the median of the final centrals (0.22, 0.20) and the union of the final ranges; no non-HBM part after the 960PR is announced, so the range is wide.")
b("bw.west.2022_24", 3.35, 3.35, 4.8, "PBW-S-011;PBW-S-013",
  "the West core's cohorts installed 2022Q4-2024 (Hopper): H100 3.35 (PBW-S-011) to H200 4.8 (PBW-S-013).")
b("bw.west.2025_26", 8.0 / (5000 / H), 8.0 / (5000 / H), 3.9, "PBW-S-015;PBW-S-016;PBW-S-017;PBW-S-018;PBW-S-022;PBW-S-023;PBW-S-025;PBW-S-028;PBW-S-013",
  "the West core's cohorts installed 2025-2026 (Blackwell, Blackwell Ultra): B200 and B300 8 TB/s over 5,000 TFLOP/s dense FP8 (PBW-S-015..018; NVIDIA PBW-S-022/023/025/028) = 3.17; high 3.9 for an H200 tail (4.8, PBW-S-013).")
b("bw.west.2027", 19.2 / (17500 / H), 22.0 / (17500 / H), 8.0 / (5000 / H), "PBW-S-019;PBW-S-020;PBW-S-030;PBW-S-031;PBW-S-017",
  "the West core's cohorts installed in 2027 (Rubin): 19.2 TB/s as shipped (PBW-S-031) to 22 (PBW-S-030) over 17,500 TFLOP/s (PBW-S-020) = 2.17-2.49, central 2.49; high the B300's 3.17 for a Blackwell tail.")
b("bw.west.2028on", 1.5, 31.9 / (34722 / H), 22.0 / (17500 / H), "PBW-S-036;PBW-S-037;PBW-S-030;PBW-S-020",
  "the West core's cohorts installed from 2028 (Rubin Ultra and later): Rubin Ultra 31.9 TB/s per package over 34,722 TFLOP/s (PBW-S-036/037) = 1.82 (central); high Rubin's 2.49; low 1.5 by judgement (no Feynman bandwidth is published).")

if __name__ == "__main__":
    pr = "evidence/tables/parameter_rows.csv"
    dv = "evidence/tables/derivations.csv"
    have = {x["param_id"] for x in csv.DictReader(open(pr, encoding="utf-8"))}
    rowno = {}
    with open(pr, "a", newline="", encoding="utf-8") as fp, open(dv, "a", newline="", encoding="utf-8") as fd:
        wp, wd = (csv.writer(x, quoting=csv.QUOTE_ALL, lineterminator="\n") for x in (fp, fd))  # the tables end lines in \n
        for param, f, block, unit, lo, c, hi, ids, why in R:
            rowno[f] = rowno.get(f, 0) + 1
            if param in have:
                continue
            dec = "D-PILZ-BANDWIDTH-02" if param.startswith("nonhbm.") else "D-PILZ-BANDWIDTH-03"
            wp.writerow([param, param, "main", f, str(rowno[f]), block, unit, "n", "", f"New row (lane PILZ bandwidth, {dec}). {why}", ""])
            args = {"value_low": str(lo), "value_central": str(c), "value_high": str(hi)}
            wd.writerow([param, "judgement", "pipeline.derivations.methods:judgement", ids, json.dumps(args), f"{TAG} {dec}. New row. {why}"])
    print(len(R), "rows")
