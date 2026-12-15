"""Lane S0 (D-RS-S0-01): levels.stock0_share.* (the end-2026 in-China base stock split by source) re-derived from primary sources.

Writes research/S0/claims_s0.csv (the claims, ingested with collection S0) and research/S0/split_s0.csv (old -> new composition, the
range check and the CTS / IFP-free support of each range end). Reads evidence/tables/evidence.csv and Q4's vintage table
(research/Q4/vintage_stock.csv, the rows behind Q4-D-001-c1's 61 / 27 / 12).

Basis (the rows' own, pipeline/levels/china.py stock0): in-China base stock at end-2026, shipped (counted in the year sold), 8-bit
H100e, licensed without the RTX-class cards (conv.compliant_stock0), smuggled = data-centre chips, rented abroad out. Q4's convention
counts H200s held in Hong Kong as in China (its rows 8-9, "mostly Hong Kong"); kept.

What CTS / IFP base their split numbers on (CTS appendix A, Tables A26-A28 / A40, footnotes; read from capture C-0cb1973876a911b4):
- domestic: TrendForce's Huawei + Cambricon shipments (purchased, paywalled: not obtainable) x 1.35 for other designers, the multiplier
  based on IDC via Reuters (C, D1E-P-010..014), Enflame's prospectus (captured here, S0-P-002) and MetaX's annual report (Q4-1-015, A);
- licensed: Epoch's chip-sales data (units, B), AMD's China revenue at Epoch's price (A x B), H200 from NVIDIA's filings and FT / Reuters;
- smuggled: Epoch's smuggling model and chip-imports data (B), 2026 = 2 x Epoch's H1 imports (CTS's judgement).
IFP: Epoch for the end-2025 domestic stock and both Western legs; its 2026 domestic production tied to TrendForce (D1E-IFP-010, -011).
Q4's composition (the central) uses none of CTS / IFP: Epoch, the designers' filings, IDC relays, NVIDIA / AMD filings, FT / Bloomberg.

Primary updates to Q4's legs (each replaces a Q4 projection made before the primary existed):
1. Licensed H200s, calendar 2026 (Q4 rows 8-9: 10k | 20k | 36k to Aug (FT, C) + 0 | 10k | 60k Sep-Dec (projection on NVIDIA's zero
   guidance, D)). NVIDIA: no H200 revenue to 26 Apr 2026 (RDR-009, A); licensed H200 shipments under 1% of Data Center revenue in the
   quarter to 26 Jul 2026 (F2-005, A; Data Center revenue USD 89bn, RTT-013, B); Data Center Hopper shipments to China USD 2.4bn in
   Aug-Oct 2026 (D1E-P-004, A); outlook for Nov 2026-Jan 2027 assumes no Data Center compute revenue from China (S0-P-001, A). Units
   at Epoch's H100 / H200 price interval for 2025, 22k-30k, geometric mean 25.6k USD (PX1-P-022, B; 2026 taken at 2025's as PX1 does);
   H200 = 1.0 H100e at 8 bits (RC-031, B; Q4-4-018, A). May-Jul: FT's ~20,000 received by mid-Aug (Q6-2-003, C) as the central, 0 to
   the <1% cap as the range; Nov-Dec: 0 central per the guidance, Q4's 60k high kept (the Aug-Oct guidance was also zero).
2. Cambricon, 2026H2 (Q4 row 21: 90k | 150k | 400k units x 0.259 | 0.30 | 0.50 H100e, projection, D). Q3 2026 revenue RMB 3.531bn
   (ROUT-009, A) converted as Epoch converts Cambricon (units allocated in proportion to reported revenue, Q4-1-007; Epoch's H1 2026
   Siyuan 590 rows: 95,717 units, 24,763 H100e, D1E-P-002's capture): Q3 ~56k units; Q4 2026 (no filing yet) = half of Q4's H2
   projection.
No primary measures Huawei's 2026H2 shipments, the other designers' 2026 units, or 2026 smuggling: those legs stay Q4's (D).
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
E = {r["evidence_id"]: r for r in csv.DictReader((ROOT / "evidence/tables/evidence.csv").open())}
V = list(csv.DictReader((ROOT / "research/Q4/vintage_stock.csv").open()))
ROWS = ("domestic", "smuggled", "licensed")
OLD = {"domestic": (0.45, 0.61, 0.72), "smuggled": (0.14, 0.27, 0.57), "licensed": (0.08, 0.12, 0.21)}   # D-RS-D1E-04 / -06
PRIOR_D1 = {"domestic": (0.5, 0.61, 0.72), "smuggled": (0.18, 0.27, 0.38), "licensed": (0.08, 0.12, 0.18)}  # D-RS-D1-05
CTS_IFP = {  # research/D1E/split.csv: each source's mapped share (low, central, high)
    "domestic": {"CTS": (0.4594, 0.5434, 0.6209), "IFP": (0.4818, 0.5345, 0.5936)},
    "smuggled": {"CTS": (0.20, 0.3218, 0.55), "IFP": (0.1459, 0.3104, 0.5652)},
    "licensed": {"CTS": (0.1035, 0.1349, 0.1699), "IFP": (0.1074, 0.1552, 0.2092)},
}


def f(i, k="value"):
    return float(E[i][k])


# ---- Q4's legs (the central's basis) ----
def q4_legs():
    keep = [r for r in V if r["kind"] in ("stock", "proj")]
    legs = {k: [0.0, 0.0, 0.0] for k in ROWS}
    for r in keep:
        for j, c in enumerate(("h100e_low", "h100e_central", "h100e_high")):
            legs[r["stream"]][j] += float(r[c])
    return legs, keep


def q4_row(chip_startswith, period):
    r = next(r for r in V if r["chip_model"].startswith(chip_startswith) and r["period"] == period)
    return tuple(float(r[c]) for c in ("h100e_low", "h100e_central", "h100e_high"))


# ---- 1. licensed H200s, calendar 2026 ----
P_LO, P_C, P_HI = 22000.0, 25600.0, 30000.0        # PX1-P-022: Epoch's 2025 interval and geometric mean (USD per H100 / H200)
assert abs(f("PX1-P-022") - 30700) < 1                # the row's headline value is 2023's; its derivation text gives 2025's 22k-30k, ~25.6k
q3_usd = f("D1E-P-004") * 1e9                         # USD 2.4bn, Aug-Oct 2026
q2_cap_usd = 0.01 * 89e9                              # F2-005 (<1% of Data Center revenue) x RTT-013 (USD 89bn)
H200 = {
    "may_jul": (0.0, f("Q6-2-003"), q2_cap_usd / P_LO),               # FT ~20,000 (C); cap at the low price
    "aug_oct": (q3_usd / P_HI, q3_usd / P_C, q3_usd / P_LO),
    "nov_dec": (0.0, 0.0, q4_row("H200 141GB (further", "2026 Sep-Dec")[2]),  # guidance zero (S0-P-001); Q4's high 60k
}
h200_new = tuple(sum(v[j] for v in H200.values()) * 1.0 for j in range(3))  # x 1.0 H100e per H200 (RC-031)
h200_old = tuple(a + b for a, b in zip(q4_row("H200 141GB", "2026 to Aug"), q4_row("H200 141GB (further", "2026 Sep-Dec")))

# ---- 2. Cambricon 2026H2 ----
cam_h1_units, cam_h1_h100e = 47922 + 47795, 12398.0 + 12365.0           # Epoch's 2026 Q1 / Q2 Siyuan 590 rows (capture C-efd7a5221d1a2772)
cam_h1_rev = 9526401914.25 - 3530828294.64                               # ROUT-009: Q1-Q3 less Q3 = H1 2026 revenue
cam_q3_units = f("ROUT-009") / cam_h1_rev * cam_h1_units
cam_q3_h100e = cam_q3_units * cam_h1_h100e / cam_h1_units
cam_old = q4_row("Siyuan 590/690", "2026H2")
cam_new = tuple(cam_q3_h100e + 0.5 * x for x in cam_old)


def shares(lv):
    t = sum(lv.values())
    return {k: lv[k] / t for k in lv}


def one_at_a_time(legs):
    c = {k: legs[k][1] for k in legs}
    out = {}
    for k in legs:
        lo = shares({**c, k: legs[k][0]})[k]
        hi = shares({**c, k: legs[k][2]})[k]
        out[k] = (lo, shares(c)[k], hi)
    return out


old_legs, _ = q4_legs()
new_legs = {k: list(v) for k, v in old_legs.items()}
for j in range(3):
    new_legs["licensed"][j] += h200_new[j] - h200_old[j]
    new_legs["domestic"][j] += cam_new[j] - cam_old[j]
old_c = shares({k: old_legs[k][1] for k in ROWS})
new_c = shares({k: new_legs[k][1] for k in ROWS})
oaat_new = one_at_a_time(new_legs)
oaat_old = one_at_a_time(old_legs)

# D-RS-S0-02b (main's ruling): the same dollars at a second price independent of Epoch, Reuters' USD 27,000 per H200 (RDR-033, B)
P_REUTERS = 27000.0
assert "27,000" in E["RDR-033"]["quote"]
h200_reuters_c = H200["may_jul"][1] + q3_usd / P_REUTERS + H200["nov_dec"][1]
h200_reuters_q3 = q3_usd / P_REUTERS
h200_tariff_q3 = q3_usd / (P_REUTERS / 1.25)      # sensitivity: 27k read as the buyer's price incl. the 25% US charge (RENF-030)


def comp_with(h200_c=None, cam=True):
    lv = {k: new_legs[k][1] for k in ROWS}
    if h200_c is not None:
        lv["licensed"] += h200_c - h200_new[1]
    if not cam:
        lv["domestic"] += cam_old[1] - cam_new[1]
    return shares(lv)


new_c_reuters = comp_with(h200_reuters_c)
new_c_tariff = comp_with(H200["may_jul"][1] + h200_tariff_q3)
new_c_nocam = comp_with(cam=False)
for v in (new_c_reuters, new_c_nocam):          # the tariff reading is a sensitivity, not adopted (D-RS-S0-02c)
    assert all(round(v[k], 2) == round(new_c[k], 2) for k in ROWS), v       # CTS / IFP-free: Q4's legs with the primary updates, one stream at its low or high
NEW = {k: (OLD[k][0], round(new_c[k], 2), OLD[k][2]) for k in ROWS}
# D-RS-S0-02d (main's ruling on S0-F04, branch (a)): domestic's low widened to Q4's own leg at its low, rounded down (widen-only);
# 0.45 had been CTS's mapped low (0.4594) rounded down
DOM_LOW = math.floor(oaat_new["domestic"][0] * 100) / 100
assert DOM_LOW == 0.39 and DOM_LOW <= OLD["domestic"][0]
NEW["domestic"] = (DOM_LOW, NEW["domestic"][1], NEW["domestic"][2])
# D-RS-S0-02f (main's ruling after RRFIX's basis check: S0-D-004 and RDR-033 are one source; branch 2): the centrals go back to the
# pre-lane ones and each range is the union of every range the lane has had; the recomposed central above is context only
HAD = [OLD,                                                                                            # pre-lane
       {k: (OLD[k][0], round(new_c[k], 2), OLD[k][2]) for k in ROWS},                                  # 13b7fe64, 4173ae2e
       dict(NEW)]                                                                                      # 9c07d62d
NEW = {k: (min(h[k][0] for h in HAD), OLD[k][1], max(h[k][2] for h in HAD)) for k in ROWS}
assert NEW == {"domestic": (0.39, 0.61, 0.72), "smuggled": (0.14, 0.27, 0.57), "licensed": (0.08, 0.12, 0.21)}, NEW
# S0-F06: the Aug-Oct revenue per H200 below which the licensed central rounds to 0.15 (licensed share 0.145)
_base = new_legs["licensed"][1] - h200_new[1]
_h = 0.145 * (new_legs["domestic"][1] + new_legs["smuggled"][1]) / (1 - 0.145) - _base
FLIP_PRICE = q3_usd / (_h - H200["may_jul"][1])
assert 21800 < FLIP_PRICE < 22000, FLIP_PRICE
assert abs(sum(v[1] for v in NEW.values()) - 1.0) < 1e-9
for k in ROWS:                           # widen-only: the old ends stay (no primary narrows them); the new central lies inside
    assert NEW[k][0] <= NEW[k][1] <= NEW[k][2]


def end_support(k, which):
    """Which evidence reaches the row's current end: CTS / IFP-free (Q4's legs with the primary updates, one at a time), the D1-05 prior,
    or only CTS / IFP's mapped range."""
    j = 0 if which == "low" else 2
    end = NEW[k][j]
    free = oaat_new[k][j]
    prior = PRIOR_D1[k][j]
    reach = (lambda x: x <= end + 1e-9) if which == "low" else (lambda x: x >= end - 1e-9)
    rounded = math.floor(free * 100) / 100 if which == "low" else math.ceil(free * 100) / 100   # the end as the lane rounds it (outward)
    if reach(free) or abs(rounded - end) < 1e-9:
        return "cts_ifp_free", free
    if abs(prior - end) < 1e-9:
        return "prior", free
    who = [s for s, v in CTS_IFP[k].items() if reach(v[j]) or round(v[j] - 0.005 if which == "low" else v[j] + 0.005, 2) == end]
    return "only_" + "+".join(who), free


if __name__ == "__main__":
    print("H200 2026 old", [round(x) for x in h200_old], "new", [round(x) for x in h200_new], {k: [round(x) for x in v] for k, v in H200.items()})
    print("Cambricon 2026H2 old", [round(x) for x in cam_old], "new", [round(x) for x in cam_new], "Q3 units", round(cam_q3_units), "Q3 H100e", round(cam_q3_h100e))
    print("legs old", {k: [round(x) for x in v] for k, v in old_legs.items()})
    print("legs new", {k: [round(x) for x in v] for k, v in new_legs.items()})
    print("central old", {k: round(v, 4) for k, v in old_c.items()}, "new", {k: round(v, 4) for k, v in new_c.items()})
    print("Reuters", round(h200_reuters_q3), round(h200_reuters_c), {k: round(v, 4) for k, v in new_c_reuters.items()},
          "tariff q3", round(h200_tariff_q3), {k: round(v, 4) for k, v in new_c_tariff.items()},
          "no Cambricon", {k: round(v, 4) for k, v in new_c_nocam.items()})
    print("one-at-a-time new", {k: tuple(round(x, 4) for x in v) for k, v in oaat_new.items()})
    rows = []
    for k in ROWS:
        sl, fl = end_support(k, "low")
        sh, fh = end_support(k, "high")
        rows.append(dict(row=f"levels.stock0_share.{k}", old_low=OLD[k][0], old_central=OLD[k][1], old_high=OLD[k][2],
                         new_low=NEW[k][0], new_central=NEW[k][1], new_high=NEW[k][2],
                         q4_central=round(old_c[k], 4), recomposed_central=round(new_c[k], 4),
                         recomposed_central_reuters_price=round(new_c_reuters[k], 4), recomposed_central_tariff_read=round(new_c_tariff[k], 4),
                         recomposed_central_no_cambricon=round(new_c_nocam[k], 4),
                         level_old_central_h100e=round(old_legs[k][1]), level_new_central_h100e=round(new_legs[k][1]),
                         cts_ifp_free_low=round(fl, 4), cts_ifp_free_high=round(fh, 4), low_rests_on=sl, high_rests_on=sh,
                         cts_low=CTS_IFP[k]["CTS"][0], cts_central=CTS_IFP[k]["CTS"][1], cts_high=CTS_IFP[k]["CTS"][2],
                         ifp_low=CTS_IFP[k]["IFP"][0], ifp_central=CTS_IFP[k]["IFP"][1], ifp_high=CTS_IFP[k]["IFP"][2]))
    with (HERE / "split_s0.csv").open("w", newline="") as fh_:
        w = csv.DictWriter(fh_, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
