"""Block WSR: proposals.csv (one row per parameter examined). Run: python docs/hillclimb/rederive/WSR/mk_proposals.py"""
import csv, json, os

COLS = ["param_id", "name", "current", "current_method", "action", "proposed_method", "function", "evidence_ids", "args", "proposed",
        "range_rule_basis", "definition_fit", "reason", "confidence"]
J = lambda lo, c, hi: json.dumps({"value_low": lo, "value_central": c, "value_high": hi})
P = []
P.append(dict(
    param_id="west.dy_magnet.supply_growth", name="west.dy_magnet.supply_growth", current="0.02|0.03|0.06", current_method="judgement",
    action="widen", proposed_method="judgement", function="pipeline.derivations.methods:judgement",
    evidence_ids="RWSR-009;RWSR-001;RWSR-002;RWSR-003;RNDM-004;RWSR-010;RNDM-007;RWSR-006;RWSR-007;RWSR-004;RWSR-005;RWSR-008;RWSR-011;P4S-062-c1;RWM-205",
    args=J("0.01", "0.03", "0.06"), proposed="0.01|0.03|0.06",
    range_rule_basis="Widen only (low end 0.02 -> 0.01). Two independent grade-B analyst forecasts put the growth of the magnet rare-earth feed below the old low end: Adamas, supply-constrained consumption 5.2% a year = 0.0128 a quarter (RWSR-006), and Bloomberg Intelligence, demand about 7% a year = 0.0171 a quarter with supply short of it (RWSR-007); grade-A: China's heavy (ion-adsorption) mining quota unchanged at 19,150 t through 2022-24 (RWSR-004). Central and high unchanged: the measured all-grade output growth (RWSR-009, 0.024-0.030) sits at the central; nothing measures a high end, so it is kept, not narrowed.",
    definition_fit="model/west.py _sites (capacity = ratio x demand0 x max((1 + supply_growth)^(t dt), gate path) under model.west_supply_growth demand, the default; (1 + supply_growth)^(t dt) alone under absolute) and model/bwest.py (sgrow, capT): the growth a quarter of the supply capacity, all origins, of the dysprosium-grade sintered NdFeB magnets that serve the West's data-centre demand, from t=0 (2027Q1). The Chinese part of that capacity is removed by china_share (with sub_cover's ramp: non-Chinese additions sit there, not here) and its spare by spare_china_share. Evidence: RWSR-009/-010 measure China's (about 90% of world) sintered output and capacity growth for all grades, a neighbour (all grades, not Dy grades); RWSR-004/-005 bound the Dy-grade subset (flat Chinese heavy feed; GBD already on most leading output); RWSR-006/-007 are world forecasts of the magnet rare-earth feed and demand. None measures the quantity itself, so the method stays judgement.",
    reason=("Widened low end from 0.02 to 0.01; central 0.03 and high 0.06 kept (before 0.02|0.03|0.06, judgement, no evidence). The row is the "
            "growth a quarter of the supply capacity (all origins) of Dy-grade sintered NdFeB serving the West's data centres; non-Chinese additions "
            "are carried by sub_cover. Measured neighbour: China's sintered NdFeB output (all grades; about 90% of world) grew from 155,000 t in 2018 "
            "(RWSR-001, MIIT via Ningbo Yunsheng's annual report) to 207,100 t in 2021 (RWSR-003) and about 330,000 t in 2025 (RNDM-004, SMM): 0.027 a "
            "quarter over 2018-25, 0.024-0.030 by sub-period (RWSR-009), at the central. Installed capacity is estimated at 380,000 t (2025) rising to "
            "450,000 t (2027), 0.021 a quarter (RWSR-010 from RNDM-007, grade C). Dy grades are bounded by the heavy feed: China's ion-adsorption "
            "(medium and heavy) mining quota stayed at 19,150 t through 2022-24 while the light quota rose 25%, 21% and 6% (RWSR-004, China Northern "
            "Rare Earth's annual reports, grade A); grain-boundary diffusion cuts Dy and Tb per magnet by 50-70% (RWSR-005, JL Mag) but was already 87% "
            "of the leader's output in 2023. Forecasts put the feed's growth below the old low end: Adamas, consumption of magnet rare-earth oxides "
            "(supply-limited) 5.2% a year to 2040, 0.013 a quarter (RWSR-006); Bloomberg Intelligence, demand about 7% a year to 2030, 0.017 a "
            "quarter, with shortages persisting (RWSR-007). Non-Chinese heavy separation (Lynas 250 t Dy and 50 t Tb nameplate, P4S-062-c1; MP over 200 t "
            "Dy+Tb, RWM-205; Iluka Eneabba up to 750 t of heavy rare earths from 2027, RWSR-008) leaves the West 91% reliant on China for heavy rare "
            "earths in 2030 (Benchmark, RWSR-008): this bears on china_share and sub_cover, not on this rate. Low end 0.01 covers a feed-limited path "
            "(Adamas); the high 0.06 (26% a year) has no measurement and is kept by the range rule (no A/B source pins it; a leader's own expansion, "
            "JL Mag 40,000 t at end-2025 to 60,000 t planned at end-2027, RWSR-011, runs at 0.052). Under model.west_supply_growth demand (the default) capacity grows at the larger of this "
            "rate and the West's gate path, so the low end binds only in draws where the gate grows slower still. What would settle it: a "
            "statistic of Dy-grade (H/SH and above) sintered output or capacity by year (CREIA's magnet branch; SMM's grade split), or world Dy and Tb "
            "oxide supply by year (Adamas, Benchmark, CRU), 2025-30."),
    confidence="medium"))

here = os.path.dirname(os.path.abspath(__file__))
extra = os.path.join(here, "proposals_solar.json")
if os.path.exists(extra):
    P += json.load(open(extra))
with open(os.path.join(here, "proposals.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(P)
print(len(P), "proposals")
