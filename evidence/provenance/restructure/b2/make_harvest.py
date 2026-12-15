"""Harvest of lane B2's new parameter rows (params_econ/replacement_cost.csv, block replacement_cost), registered with
python -m pipeline.derivations.register_new (source "direct": each row carries its own derivation). Decision D-RS-B2-01..03
(analysis_plan/decisions.yaml) fixes what the rows mean:

- repl.rent.<side>.<YYYY>H<n>: the rental-equivalent price of one H100e for one hour in that half-year, USD, on the cheapest broad
  market route open to that side (West: marketplace/neocloud tiers and the cheapest chip per H100e, hyperscaler list rates
  excluded; China: China-market server rents). A lower-bound price: no shock premium.
- repl.buy.<side>.<YYYY>: purchase price of one H100e of new capacity in that year, USD (cheapest current chip per H100e).
- repl.decline_yr: annual fall of both prices per H100e after the evidence window (2027H2), from Epoch's price-performance trend.
- repl.hours_q: hours in a quarter.
"""
import csv
import json
from pathlib import Path

FILE, BLOCK = "params_econ/replacement_cost.csv", "replacement_cost"
FX = {"2024H1": "(fx1+fx2)/2", "2024H2": "(fx3+fx4)/2", "2025H1": "(fx5+fx6)/2", "2025H2": "(fx7+fx8)/2", "2026H1": "(fx9+fx10)/2",
      "2026H2": "fx11"}
FXIN = {f"fx{i + 1}": ["RC-023", v] for i, v in enumerate(
    [7.1885, 7.2410, 7.1641, 7.1896, 7.2728, 7.2331, 7.1570, 7.0889, 6.9218, 6.8048, 6.7406])}
H = 8 * 730          # GPU-hours in an 8-GPU server-month (730 hours a month = 8,760 / 12)
rows = []


def row(pid, unit, note, method, function, evidence, args, reason):
    rows.append(dict(param_id=pid, name=pid, context="main", file=FILE, block=BLOCK, unit=unit, placeholder="n", ledger_id="", note=note,
                     source="direct", method=method, function=f"pipeline.derivations.methods:{function}", evidence_ids=";".join(evidence),
                     args=json.dumps(args, ensure_ascii=False), reason=reason))


def computed(pid, unit, note, evidence, inputs, formula, values, reason, cap=None):
    a = dict(value_low=values[0], value_central=values[1], value_high=values[2], inputs=inputs, formula=formula)
    if cap:
        a["grade_cap"] = {"grade": cap[0], "reason": cap[1]}
    row(pid, unit, note, "transformation", "computed", evidence, a, reason)


def judgement(pid, unit, note, evidence, values, reason):
    row(pid, unit, note, "judgement", "judgement", evidence, dict(value_low=values[0], value_central=values[1], value_high=values[2]),
        reason)


RENT = "USD per H100e-hour"
BUY = "USD per H100e"
NEW = " [new row, restructure lane B2 (D-RS-B2-01), 2026-12-04]"
WN = ("West rental-equivalent price of one H100e-hour, {h}: cheapest broad market route (marketplace/neocloud, cheapest chip per "
      "H100e), hyperscaler list rates excluded; a lower-bound price with no shock premium. Read by pipeline.econ.replacement_cost.")
CN = ("China-market rental-equivalent price of one H100e-hour, {h}: 8-GPU server rents inside China converted at 730 hours a month and "
      "the half-year's average yuan rate; a lower-bound price with no shock premium. Prices China's capacity inside China (domestic, "
      "licensed, smuggled, compliant, stockpile); the rented_abroad source takes the West path (D-RS-B2-01). Bases differ inside the "
      "path: 2025 levels (40-60k yuan) are quoted before the cabinet and 2026 levels (80-90k) after it, so the 2025-26 step (+52%) "
      "overstates the source's own +20-30% and the 2025 centrals are probably about 20% low (their highs cover it); the 2026H2 central "
      "(14.9 yuan, SMM) includes VAT. Read by pipeline.econ.replacement_cost.")

FCAP = ("C", "Silicon Data term rates and forwards, not observed prices: the curve ran below realised rents in 64 of 68 H100 and 57 of "
        "68 B200 checks over Nov 2025-Nov 2026 (RC-011), so a 2027 value read off it is a judgement-grade lower bound.")
BAND = (" The 5-95 band of this row is a band for a LOWER BOUND, not a range for the 2027 price: rents held at late-Nov 2026 spot "
        "(B200 6.94-7.21, 2.75-2.85 per H100e) sit at or above its 95th percentile.")
# --- West rent --------------------------------------------------------------------------------------------------------------------
judgement("repl.rent.west.2024H1", RENT, WN.format(h="2024H1") + " Grade C (judgement).", ["RC-001", "RC-002", "R2-025"],
          ("2.5", "3.19", "7.92"),
          "Judgement 2.5|3.19|7.92. Silicon Data's history has only hyperscaler rates for 2024-01..05 (7.37-8.24, median 7.92; RC-001); its "
          "marketplace and neocloud series start in 2024-06/07 at 2.50-3.19 and 2.74-3.01 (RC-002). Specialist providers rented H100s in "
          "H1 too, unrecorded here; prices fell through 2024 (R2-025: about $8 early 2024 to $1.50-3.00 by late 2025). Low 2.5 = the first "
          "observed marketplace low (prices did not rise into H2); central 3.19 = the first observed marketplace high (H1 sat above H2); "
          "high 7.92 = the hyperscaler median, the price if no cheaper route was open." + NEW)
for h, eid, lo, c, hi, vals, extra in [
        ("2024H2", "RC-002", 2.50, 2.58, 2.99, ("2.5", "2.58", "2.99"), "neocloud median 2.99"),
        ("2025H1", "RC-003", 2.27, 2.29, 3.50, ("2.27", "2.29", "3.5"), "neocloud median 3.50; Silicon Data's own index read 2.30-2.60 in "
         "Jan-Feb 2025 (RC-005), inside the range"),
        ("2025H2", "RC-004", 1.92, 1.95, 3.33, ("1.92", "1.95", "3.33"), "neocloud median 3.33; the H100 index read 1.96 in late Nov 2025 "
         "(RC-011) and 2.00 on 9 Dec 2025 (R2-025), inside the range")]:
    computed(f"repl.rent.west.{h}", RENT, WN.format(h=h) + " Grade B (Silicon Data's tier history).", [eid] + (["RC-005"] if h == "2025H1" else
             ["RC-011", "R2-025"] if h == "2025H2" else []),
             {"lo": [eid, lo], "c": [eid, c], "hi": [eid, hi]}, {"low": "lo", "central": "c", "high": "hi"}, vals,
             f"Silicon Data's H100 tier history for {h} ({eid}): low = marketplace low {lo}, central = marketplace median {c} (the "
             f"cheapest broad route, close to the SDH100RT index), high = {extra}. Per H100e: H100 = 1.0 H100e (Q4-4-001); B200 rentals "
             "had not started (the B200 index begins Aug 2025)." + NEW)
computed("repl.rent.west.2026H1", RENT, WN.format(h="2026H1") + " Grade B.", ["RC-007", "RC-009", "RC-006", "Q4-4-001", "R2-025"],
         {"b_sep": ["RC-007", 5.62], "ytd": ["RC-007", 0.276], "b_may": ["RC-009", 5.41], "h_hi": ["RC-006", 2.79], "e": ["Q4-4-001", 2.527]},
         {"low": "round(b_sep/(1+ytd)/e, 2)", "central": "round(b_may/e, 2)", "high": "h_hi"}, ("1.74", "2.14", "2.79"),
         "The cheapest route per H100e in 2026H1 was the B200 (2.527 H100e per chip, Q4-4-001). Low: the B200 index on 1 Jan 2026, implied "
         "by 5.62 entering September up 27.6% year to date (RC-007): 5.62/1.276/2.527 = 1.74. Central: B200 index 5.41 on 29 May "
         "(RC-009)/2.527 = 2.14. High: the H100 index's series high 2.79 on 5 June (RC-006); the H100 index read 2.20 on 6 Jan (R2-025), "
         "inside." + NEW)
computed("repl.rent.west.2026H2", RENT, WN.format(h="2026H2") + " Grade B. The central (7 Sep, B200 5.69) sits below the half's later B200 readings (6.94 on 24 Nov, RC-009; 7.21 on 29 Nov, RC-011; 2.75-2.85 per H100e): acceptable for a lower bound, and the PERT mean (2.39) lands near it.", ["RC-007", "RC-008", "RC-009", "RC-010", "RC-011", "Q4-4-001"],
         {"b_aug": ["RC-007", 5.58], "b_sep": ["RC-008", 5.69], "h_nov": ["RC-009", 3.10], "e": ["Q4-4-001", 2.527]},
         {"low": "round(b_aug/e, 2)", "central": "round(b_sep/e, 2)", "high": "h_nov"}, ("2.21", "2.25", "3.1"),
         "Low: B200 index August low 5.58 (RC-007)/2.527 = 2.21. Central: B200 spot 5.69 on 7 Sep (RC-008)/2.527 = 2.25, mid-half. High: "
         "H100 index 3.10 on 24 Nov (RC-009; 3.08 on 29 Nov, RC-011). The B200 at 6.94-7.21 in late Nov (2.75-2.85 per H100e) and the "
         "B300 at 7.58 (RC-010; 3.00 per H100e) lie inside." + NEW)
computed("repl.rent.west.2027H1", RENT, WN.format(h="2027H1") + " Grade C (capped: term curve; forwards have run below realised rents)." + BAND,
         ["RC-009", "RC-011", "Q4-4-001"],
         {"b24": ["RC-009", 5.68], "b12": ["RC-009", 6.44], "h_nov": ["RC-009", 3.10], "e": ["Q4-4-001", 2.527]},
         {"low": "round(b24/e, 2)", "central": "round(b12/e, 2)", "high": "h_nov"}, ("2.25", "2.55", "3.1"),
         "From Silicon Data's term curve of 24 Nov 2026 (RC-009): central = B200 12-month term 6.44/2.527 = 2.55 (the average price of a "
         "B200-hour Dec 2026-Nov 2027); low = B200 24-month term 5.68/2.527 = 2.25; high = H100 spot 3.10 held (rents rose 57% in the "
         "year to Nov 2026 and the curve ran below realised rents in 64 of 68 checks, RC-011)." + NEW, cap=FCAP)
computed("repl.rent.west.2027H2", RENT, WN.format(h="2027H2") + " Grade C (capped: term curve and forward)." + BAND, ["RC-008", "RC-009", "RC-011", "Q4-4-001"],
         {"f12": ["RC-008", 5.03], "b24": ["RC-009", 5.68], "h_nov": ["RC-009", 3.10], "e": ["Q4-4-001", 2.527]},
         {"low": "round(f12/e, 2)", "central": "round(b24/e, 2)", "high": "h_nov"}, ("1.99", "2.25", "3.1"),
         "Low: B200 term-implied forward 12 months out on 7 Sep 2026, 5.03 (RC-008)/2.527 = 1.99, the lowest forward on the record for "
         "late 2027. Central: B200 24-month term on 24 Nov 2026, 5.68/2.527 = 2.25 (RC-009). High: H100 spot 3.10 held. The H100 curve's "
         "forward for Nov 2027, about 2.60 (RC-011), lies inside." + NEW, cap=FCAP)

# --- China rent ---------------------------------------------------------------------------------------------------------------
def fx_inputs(h):
    names = [n for n in FXIN if n in FX[h].replace("(", " ").replace(")", " ").replace("+", " ").replace("/", " ").split()]
    return {n: FXIN[n] for n in names}


computed("repl.rent.china.2024H1", RENT, CN.format(h="2024H1") + " Grade C.", ["RC-020", "RC-023"],
         {"r_oct": ["RC-020", 75000], "r_lo": ["RC-020", 120000], "r_hi": ["RC-020", 180000], **fx_inputs("2024H1")},
         {k: f"round({v}/{H}/({FX['2024H1']}), 2)" for k, v in (("low", "r_oct"), ("central", "r_lo"), ("high", "r_hi"))},
         ("1.78", "2.85", "4.27"),
         "H100 8-GPU node rent in China (RC-020): 120,000-180,000 yuan a month at the start of 2024, 75,000 by Oct 2024. Per H100e-hour "
         "(H100 = 1.0 H100e): yuan/month / 8 / 730, at the 2024H1 average rate (7.1885+7.2410)/2 (RC-023). Central 120,000 (the low end of "
         "the January quote; rents fell through the half), low 75,000 (the October level), high 180,000." + NEW)
computed("repl.rent.china.2024H2", RENT, CN.format(h="2024H2") + " Grade C.", ["RC-020", "RC-023"],
         {"r_oct": ["RC-020", 75000], "r_lo": ["RC-020", 120000], **fx_inputs("2024H2")},
         {k: f"round({v}/{H}/({FX['2024H2']}), 2)" for k, v in (("low", "r_oct"), ("central", "r_oct"), ("high", "r_lo"))},
         ("1.79", "1.79", "2.86"),
         "Oct 2024 node rent 75,000 yuan a month (RC-020) as low and central; high 120,000 (the early-2024 low end, if the October level "
         "was a trough). At the 2024H2 average rate (7.1641+7.1896)/2." + NEW)
for h, central_note in (("2025H1", "no 2025H1 quote found; the late-2025 levels and the Oct 2024 level bracket it"),
                        ("2025H2", "rents bottomed in late 2025 and rose 20-30% from Oct 2025 to Apr 2026 (RC-021)")):
    vals = {"2025H1": ("0.94", "1.3", "1.77"), "2025H2": ("0.96", "1.32", "1.8")}[h]
    computed(f"repl.rent.china.{h}", RENT, CN.format(h=h) + " Grade C.", ["RC-021", "RC-020", "RC-023"],
             {"r_min": ["RC-021", 40000], "r_norm": ["RC-021", 55000], "r_oct24": ["RC-020", 75000], **fx_inputs(h)},
             {k: f"round({v}/{H}/({FX[h]}), 2)" for k, v in (("low", "r_min"), ("central", "r_norm"), ("high", "r_oct24"))}, vals,
             f"H100 8-GPU server rent in China: lowest 40,000-50,000 and normal 50,000-60,000 yuan a month before the 2026 rise (RC-021; "
             f"these may exclude the cabinet, so they suit a lower bound); {central_note}. Low 40,000, central 55,000 (the normal level's "
             f"midpoint), high 75,000 (the Oct 2024 level, RC-020). At the {h} average rate." + NEW)
computed("repl.rent.china.2026H1", RENT, CN.format(h="2026H1") + " Grade C.", ["Q6-3-009", "RC-021", "RC-023", "Q4-4-001"],
         {"b300": ["Q6-3-009", 190000], "r80": ["RC-021", 80000], "r90": ["RC-021", 90000], "e": ["Q4-4-001", 2.527], **fx_inputs("2026H1")},
         {"low": f"round(b300/{H}/e/({FX['2026H1']}), 2)", "central": f"round(r80/{H}/({FX['2026H1']}), 2)",
          "high": f"round(r90/{H}/({FX['2026H1']}), 2)"}, ("1.88", "2", "2.25"),
         "Low: B300 8-GPU server rent in China, up to 190,000 yuan a month on a one-year contract in Apr 2026 (Q6-3-009), per H100e "
         "(2.527 per B300, Q4-4-001): the cheapest China route per H100e. Central: H100 server 'a little over 80,000' a month (RC-021), "
         "high 90,000 (the top of 80-90k with cabinet). At the 2026H1 average rate (6.9218+6.8048)/2." + NEW)
computed("repl.rent.china.2026H2", RENT, CN.format(h="2026H2") + " Grade B/C.", ["RC-021", "Q4-3-028", "Q4-3-023", "RC-023"],
         {"r80": ["RC-021", 80000], "h100": ["Q4-3-028", 14.9], "h200": ["Q4-3-028", 22.92], **fx_inputs("2026H2")},
         {"low": f"round(r80/{H}/{FX['2026H2']}, 2)", "central": f"round(h100/{FX['2026H2']}, 2)", "high": f"round(h200/{FX['2026H2']}, 2)"},
         ("2.03", "2.21", "3.4"),
         "Central: SMM's H100 index, about 14.9 yuan per card-hour in Oct 2026 (Q4-3-028). Low: 80,000 yuan per server-month (RC-021) = "
         "13.7 yuan per card-hour. High: H200 on a five-year contract, 22.92 yuan per card-hour (Q4-3-028; H200 = 1.0 H100e). AutoDL's "
         "retail H800 at 9.98 yuan per card-hour (Q4-3-023) is an H800 PCIe (756 dense half-precision TFLOPS, 0.76 H100e), 13.1 yuan per "
         "H100e-hour, inside. At the 2026Q3 average rate 6.7406 (the latest quarter in RC-023)." + NEW)
for h in ("2027H1", "2027H2"):
    judgement(f"repl.rent.china.{h}", RENT, CN.format(h=h) + " Grade C (judgement).", ["Q6-3-009", "Q4-3-028", "RC-021", "RC-011"],
              ("1.88", "2.21", "3.4"),
              "Judgement 1.88|2.21|3.4: no forward price for China's market. Low = the cheapest 2026 route per H100e (B300 rent, "
              "repl.rent.china.2026H1 low); central = the late-2026 H100 level held (repl.rent.china.2026H2 central); high = the H200 "
              "long-contract rate (2026H2 high). China's rents rose with the West's in 2026 (RC-021: +20-30% Oct 2025-Apr 2026; RC-011: "
              "+57% in the West over the year) and the West's curve prices only a mild dip for 2027." + NEW)

# --- Buy ----------------------------------------------------------------------------------------------------------------------
WB = "West purchase price of one H100e of new capacity in {y}, USD (cheapest current Nvidia chip per H100e; list/estimated prices). Read by pipeline.econ.replacement_cost (basis buy)."
CB = ("China-market purchase price of one H100e of new capacity in {y}, USD (cheapest route open in China: domestic Ascend, licensed or "
      "grey-market Nvidia). Read by pipeline.econ.replacement_cost (basis buy).")
GREY = (" Excludes the late-2026 grey-market quotes (H200 server over 6M yuan, F2-004, about 111,000 USD per H100e; B300 over 17M yuan, "
        "RTT-010, about 125,000): by late 2026 the observed grey price per H100e was more than twice this row's high.")
DCAP = ("C", "One year of Epoch's price-performance trend applied to a 2026 price: a judgement about 2027 built from graded inputs.")
computed("repl.buy.west.2024", BUY, WB.format(y=2024) + " Grade B.", ["RC-030", "RC-025"],
         {"h100": ["RC-030", 25000], "h_hi": ["RC-025", 40000]}, {"low": "h100", "central": "h100", "high": "h_hi"},
         ("25000", "25000", "40000"),
         "H100 (1.0 H100e) was the cheapest chip per H100e in 2024 (B200 shipped from 2025). Low and central: Epoch's cost per H100, "
         "25,000 (RC-030); high: 40,000, the top of partners' 2023 peak prices (RC-025)." + NEW)
computed("repl.buy.west.2025", BUY, WB.format(y=2025) + " Grade B.", ["RC-025", "RC-032", "RC-031", "Q4-4-001"],
         {"b_lo": ["RC-025", 30000], "b200": ["RC-032", 37000], "h200": ["RC-031", 25000], "e": ["Q4-4-001", 2.527]},
         {"low": "round(b_lo/e)", "central": "round(b200/e)", "high": "h200"}, ("11872", "14642", "25000"),
         "B200 per H100e (2.527): low = Huang's 30,000 (RC-025)/2.527; central = Epoch's GB200-based 37,000 (RC-032)/2.527; high = H200 "
         "at 25,000 per H100e (RC-031), the price if Blackwell supply was not open to the buyer." + NEW)
computed("repl.buy.west.2026", BUY, WB.format(y=2026) + " Grade B.", ["RC-025", "RC-032", "RC-033", "Q4-4-001"],
         {"b_lo": ["RC-025", 30000], "b200": ["RC-032", 37000], "b300": ["RC-033", 43000], "e": ["Q4-4-001", 2.527]},
         {"low": "round(b_lo/e)", "central": "round(b200/e)", "high": "round(b300/e)"}, ("11872", "14642", "17016"),
         "Low and central as 2025 (B200 per H100e); high = Epoch's GB300-based B300 price 43,000 (RC-033)/2.527." + NEW)
computed("repl.buy.west.2027", BUY, WB.format(y=2027) + " Grade C (capped).", ["RC-025", "RC-032", "RC-033", "RC-024", "Q4-4-001"],
         {"b_lo": ["RC-025", 30000], "b200": ["RC-032", 37000], "b300": ["RC-033", 43000], "d": ["RC-024", 0.245], "e": ["Q4-4-001", 2.527]},
         {"low": "round(b_lo/e*(1-d))", "central": "round(b200/e)", "high": "round(b300/e)"}, ("8963", "14642", "17016"),
         "No 2027 price on the record (Rubin has no cost in Epoch's table). Central and high held at 2026; low = 2026 low after one year of "
         "Epoch's all-GPU price-performance trend, 1-2^(-1/2.46) = 0.245 (RC-024)." + NEW, cap=DCAP)
computed("repl.buy.china.2024", BUY, CB.format(y=2024) + " Grade C. The low (Ascend 910C) is a Q4-only route: Epoch dates the 910C "
         "2024-10-15, and the 910B sold before it costs about 78,900 per H100e (15,000 / 0.19); for Q1-Q3 the grey-market H100 is the "
         "cheapest route.", ["RC-034-g1", "Q6-3-024", "RC-023", "Q4-4-001"],
         {"c910": ["RC-034-g1", 20000], "e": ["Q4-4-001", 0.76], "grey": ["Q6-3-024", 2750000], "peak": ["Q6-3-024", 420000],
          **fx_inputs("2024H1")},
         {"low": "round(c910/e)", "central": f"round(grey/8/({FX['2024H1']}))", "high": "peak/8"}, ("26316", "47645", "52500"),
         "What Chinese buyers paid for H100s in 2024 (Q6-3-024): central = the mainland grey-market server price, 2.7-2.8M yuan by Apr "
         "2024 (value 2,750,000), per GPU at the 2024H1 rate = 47,645; high = the peak, more than 420,000 USD per server (52,500 per GPU). "
         "Low: Ascend 910C at Epoch's 20,000 (RC-034-g1)/0.76 H100e = 26,316, open from Q4 2024 only (released 2024-10-15). Nvidia's "
         "official 280,000-300,000 USD server price is not used: the chip was barred from China (checker CHECK_b2, e8cc941)." + NEW)
computed("repl.buy.china.2025", BUY, CB.format(y=2025) + " Grade C.", ["Q6-3-025", "RC-034-g1", "RC-022", "RC-023", "Q4-4-001"],
         {"b200": ["Q6-3-025", 489000], "e": ["Q4-4-001", 2.527], "c910": ["RC-034-g1", 20000], "e2": ["Q4-4-001", 0.76],
          "h200": ["RC-022", 2450000], **fx_inputs("2025H1")},
         {"low": "round(b200/8/e)", "central": "round(c910/e2)", "high": f"round(h200/8/({FX['2025H1']}))"}, ("24189", "26316", "42224"),
         "Low: grey-market B200 8-GPU system, roughly 489,000 USD in July 2025 (Q6-3-025), per H100e. Central: Ascend 910C per H100e "
         "(RC-034-g1). High: an H200 server bought for 2,450,000 yuan in Feb 2025 (RC-022) per GPU, at the 2025H1 rate." + NEW)
computed("repl.buy.china.2026", BUY, CB.format(y=2026) + " Grade C." + GREY, ["RC-034-g1", "RDR-033", "Q6-3-007", "RC-023", "Q4-4-001"],
         {"c910": ["RC-034-g1", 20000], "e2": ["Q4-4-001", 0.76], "h200": ["RDR-033", 27000], "b300": ["Q6-3-007", 7000000],
          "e": ["Q4-4-001", 2.527], **fx_inputs("2026H1")},
         {"low": "round(c910/e2)", "central": "h200", "high": f"round(b300/8/e/({FX['2026H1']}))"}, ("26316", "27000", "50451"),
         "Low: Ascend 910C per H100e (RC-034-g1). Central: the H200 at about 27,000 USD a chip in Chinese orders (RDR-033; 1.0 H100e). High: "
         "a B300 server at about 7,000,000 yuan in Apr 2026 (Q6-3-007) per H100e at the 2026H1 rate. Grey-market quotes far above this "
         "(H200 server over 6,000,000 yuan in Oct 2026, F2-004; B300 over 17,000,000 in Shenzhen, RTT-010) are left out of a lower bound." + NEW)
computed("repl.buy.china.2027", BUY, CB.format(y=2027) + " Grade C (capped)." + GREY, ["RC-034-g1", "RDR-033", "Q6-3-007", "RC-024", "RC-023", "Q4-4-001"],
         {"c910": ["RC-034-g1", 20000], "e2": ["Q4-4-001", 0.76], "d": ["RC-024", 0.245], "h200": ["RDR-033", 27000],
          "b300": ["Q6-3-007", 7000000], "e": ["Q4-4-001", 2.527], **fx_inputs("2026H1")},
         {"low": "round(c910/e2*(1-d))", "central": "h200", "high": f"round(b300/8/e/({FX['2026H1']}))"}, ("19868", "27000", "50451"),
         "As 2026, with the low after one year of Epoch's price-performance trend (0.245, RC-024)." + NEW, cap=DCAP)

judgement("repl.decline_yr", "share a year", "Annual fall of the price per H100e (rent and buy, both sides) after 2027H2, the end of the "
          "evidence window. Grade C (judgement).", ["RC-024", "RC-011"], ("0", "0.245", "0.285"),
          "Judgement 0|0.245|0.285. Epoch: FLOP/s per dollar doubles every 2.46 years over 470 GPUs (RC-024), a fall of 1-2^(-1/2.46) = "
          "0.245 a year in price per unit of compute (central); ML GPUs 2.07 years, 0.285 (high). Low 0: in 2026 rents per GPU rose 57% "
          "(RC-011) and the price per H100e did not fall, so a flat path is possible. Applied only beyond the evidence (from 2028Q1)." + NEW)
row("repl.hours_q", "hours per quarter", "Hours in a quarter: 365.25 days x 24 / 4. Read by pipeline.econ.replacement_cost.", "definitional constant",
    "definitional_constant", [], {"factors": [365.25, 24, 0.25]}, "Hours in an average quarter: 365.25 x 24 / 4 = 2,191.5." + NEW)

COLS = ["param_id", "name", "context", "file", "block", "unit", "placeholder", "ledger_id", "note", "source", "method", "function",
        "evidence_ids", "args", "reason"]
with open(Path(__file__).with_name("harvest_b2.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
