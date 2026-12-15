"""Block NDM (2026-11-01 night): write proposals.csv. Run from the repo root."""
import csv, json, pathlib
COLS = "param_id,name,current,current_method,action,proposed_method,function,evidence_ids,args,proposed,range_rule_basis,definition_fit,reason,confidence".split(",")
P = []
def p(**k): P.append(k)

# ---------------- supply_own ----------------
so_args = {"value_low": "1", "value_central": "1.35", "value_high": "2.2",
           "covers": {"RNDM-004": [1.49], "RNDM-005": [1.44], "RNDM-006": [1.34], "RNDM-007": [1.1, 1.09, 1.12], "RNDM-008": [1.74, 1.71, 1.76]}}
p(param_id="west.nd_magnet.supply_own", name="west.nd_magnet.supply_own", current="0.62|1.5|4.2", current_method="judgement",
  action="narrow", proposed_method="bounding", function="pipeline.derivations.methods:covers_evidence",
  evidence_ids="RNDM-004;RNDM-005;RNDM-006;RNDM-007;RNDM-008;RNDM-001;RNDM-002;RNDM-003;RNDM-009;P4S-017;P4A-051;MG1-001;MG1-004",
  args=json.dumps(so_args), proposed="1|1.35|2.2",
  range_rule_basis="RNDM-001 and RNDM-002/-003 (grade A: Zhenghai's and JL Mag's own exchange filings, capacity over output 1.09-1.19 for the two largest makers, about 16% of China's output) and RNDM-004/-005/-006 (grade B: SMM's monthly survey of China's sintered NdFeB plants, 1.34-1.49 in 2025-26); RNDM-007, -008 (grade C) lie inside. One grade-B producer (SMM) plus grade-A filings that measure part of the population: if the verifier holds that the A rows do not measure the quantity, the narrowing fails and the row should keep 0.62|1.5|4.2 as a judgement re-based on these ids.",
  definition_fit="model/west.py _sites (and bwest): ratio = west.nd_magnet.supply_own under model.nd_magnet_supply own (core.own_supply); capacity = ratio x the West's baseline demand, the Chinese part removed by china_share and spare_china_share under a cut. D-HC-32 E6 fixed the population: before a cut the West's buyers draw on world capacity of all origins, so the quantity is world sintered NdFeB capacity over world demand at t=0 (2027Q1), as T60 asks. China is about 94% of world sintered output (IEA via JL Mag's 2025 annual report; P4S-017), and the non-Chinese plants are small and ramping (IEA: their output covers about 14% of non-Chinese demand), so China's capacity over output is the world ratio to within a few hundredths. Output stands in for demand (no rationing outside the controls in 2025-26: SMM's operating rates fell for want of orders). Operating rate u gives capacity over output 1/u.",
  reason=("Narrowed on the record, 0.62|1.5|4.2 -> 1|1.35|2.2 (before: a judgement re-expressing the old product west.supply_slack x "
          "supply_ratio0, refitted by D-HC-27; no evidence row measured world capacity or its use). The quantity (D-HC-32 E6): world "
          "sintered NdFeB capacity, all origins, over world demand at t=0; China makes about 94% of it, so China's capacity over its "
          "output is the observable. The record, as capacity over output: SMM's monthly survey of China's sintered plants, operating "
          "rate 69.24% in August 2025 (1.44; RNDM-005), 67.3% in December 2025 (1.49; RNDM-004) and 74.9% in July 2026 (1.34; "
          "RNDM-006), grade B; industry estimates of 380 kt installed capacity against 340-350 kt output in 2025 (1.09-1.12; "
          "RNDM-007, Skillings, grade C) and an interviewer's 600 kt against a maker's forecast of 340-350 kt (1.71-1.76; RNDM-008, "
          "Asian Metal, grade C); the two largest makers' own filings, Zhenghai 30 kt at 84% and 88% use in 2025 (1.17; RNDM-001) "
          "and JL Mag 32 kt actual capacity at 90% or more in 2024 (1.09, at most 1.11; RNDM-002; 2025: 34.4 kt of blanks on "
          "38-40 kt, RNDM-003), grade A. Ends: low 1, no spare: capacity is never below output, demand was not rationed outside the "
          "controls, and the spare that exists is mostly in low grades ('low-end surplus and high-end shortage', SMM and the "
          "Sheensen interview) while the light-rare-earth feed is near balance (a broker's PrNd oxide balance of +0.5% in 2025 and "
          "-3% to -5% in 2026-27; RNDM-009, B), so the spare a cooling-motor buyer can qualify may be nil; under own_floor a draw "
          "below 1 would read as 1 anyway. Central 1.35: SMM's latest reading (July 2026, 1.34), "
          "the measure nearest t=0, between the leaders' 1.1-1.2 and SMM's 2025 trough of 1.49. High 2.2: above every "
          "reading (the highest, 1.76, is an unsourced nameplate figure) to allow for nameplate that SMM's base omits and for "
          "non-Chinese plants ramping below capacity. Grade: A/B rows inside the range; the narrowing rests on the makers' filings "
          "(A) and SMM (B). What would settle it further: an official or association statistic of China's sintered capacity and "
          "output (CREIA), a second independent survey of operating rates (Mysteel, Baiinfo, Asian Metal's level), and capacity "
          "and output of the non-Chinese plants in 2026-27."),
  confidence="medium")

# ---------------- stock_months ----------------
p(param_id="west.nd_magnet.stock_months", name="west.nd_magnet.stock_months", current="1|2.5|12", current_method="bounding (widened_range)",
  action="re-base", proposed_method="judgement", function="pipeline.derivations.methods:judgement",
  evidence_ids="RNDM-010;RNDM-011;RNDM-012;RNDM-013;RNDM-014;B2-006;B10-033;P4S-007",
  args=json.dumps({"value_low": "1", "value_central": "2.5", "value_high": "12"}), proposed="1|2.5|12",
  range_rule_basis="keep (no narrowing: every measured number is of a neighbouring population, automakers, auto suppliers and a US motor maker, none of data-centre cooling makers)",
  definition_fit="model/west.py _sites: X = months[j] / 3 x demand0[j]: the West's data-centre builders' own stock of the input (here held as magnets and magnet-bearing motors in the cooling equipment chain) in months of their whole use, at t=0 (2027Q1). The 2025 record measures how long the stocks of other magnet users lasted after China's controls of 4 April 2025, not data-centre cooling makers' stocks.",
  reason=("Values 1|2.5|12 kept, re-based as a judgement on the 2025 record (before: bounding by widened_range on B2-006 and "
          "B10-033, 1.2 months of cumulative US import shortfall). How long magnet users' stocks lasted after China's controls of "
          "4 April 2025: automakers 'typically maintain a 2-4 month inventory', some depleted after two months (SMM, June 2025; "
          "RNDM-010, B); European auto suppliers' lines and plants shut by 4 June 2025, 'further impacts expected in the coming "
          "weeks as inventories deplete' (CLEPA; RNDM-011, B), so under two months for the first; Indian automakers' stocks expected to run out by mid-July 2025, 3.4 months in (ICRA via IANS; RNDM-014, B); a US motor maker's shipments "
          "were hit inside the quarter the controls began (Regal Rexnord 10-Q, Q2 2025; RNDM-012, A: under 3 months; the same "
          "sentence's 'project timing in the data center market' is a separate cause, not a magnet effect); automakers and "
          "suppliers 2-3 months (P4S-007, C). So the central 2.5 and the low 1 sit on the record for magnet users in 2025. The high "
          "12 is kept: no data-centre cooling maker's stock is on record, and after 2025 the chain holds more ('customers were "
          "requiring more inventory to be available throughout the system', Neo Performance Materials, Q4 2025 call; RNDM-013, A, "
          "direction only), so stocks at t=0 may sit well above 2025's; every number above is of a neighbouring population and "
          "cannot narrow the row. What would settle it: a data-centre cooling or motor maker's statement of magnet or motor stock "
          "in months (Vertiv, Trane, Carrier, Johnson Controls, Daikin, Danfoss, Grundfos, ebm-papst, Regal Rexnord), or a survey "
          "of HVAC makers' rare-earth inventories after 2025."),
  confidence="medium")

out = pathlib.Path(__file__).with_name("proposals.csv")
import importlib.util, sys
extra = pathlib.Path(__file__).with_name("proposals_exposure.json")
if extra.exists():
    P.extend(json.loads(extra.read_text()))
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, COLS); w.writeheader()
    for r in P: w.writerow({k: r.get(k, "") for k in COLS})
print(len(P), "proposals ->", out)
