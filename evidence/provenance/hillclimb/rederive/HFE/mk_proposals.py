"""Block HFE proposals (written by script so the CSV quoting is right)."""
import csv, json, sys
COLS = "param_id,name,current,current_method,action,proposed_method,function,evidence_ids,args,proposed,range_rule_basis,definition_fit,reason,confidence".split(",")
J = lambda lo, c, hi: json.dumps({"value_low": lo, "value_central": c, "value_high": hi})
rows = [
 dict(param_id="realloc.mix.yield.hbm", current="0.25|0.2915|0.333", current_method="judgement", action="widen", proposed_method="judgement",
      function="pipeline.derivations.methods:judgement",
      evidence_ids="Q3-P18;Q3-D-025;Q3-D-013;RWEBRE-006;RWEBRE-007;Q2-C-010;Q7-A-095;Q7-A-092;RHFE-006;RHFE-007;RHFE-009",
      args=J("0.14", "0.2915", "0.333"), proposed="0.14|0.2915|0.333", range_rule_basis="widen only (low end down on grade-C inputs; central and high end unchanged)",
      definition_fit=("model/china.py allocate(): under realloc_hbm_yield the mix channel's tools moved to an HBM group give realloc.mix.yield.hbm of their "
                      "throughput and the donor loses all of it; the row's own definition is the share of a DRAM wafer's commodity bits it yields as HBM. "
                      "Computed at CXMT: (commodity die area / HBM core die area) x HBM front-end die yield x back-end (stack) yield x (8 core of 9 dies "
                      "per 8-hi stack, if the base die is made on the same wafers) / commodity die yield = (68.06/100) x 0.30-0.35 x 0.70 x 0.889-1 / "
                      "0.9-0.7. Low 0.6806 x 0.30 x 0.70 x 0.889 / 0.9 = 0.141; central 0.6806 x 0.325 x 0.70 x 0.944 / 0.8 = 0.183; high "
                      "0.6806 x 0.35 x 0.70 x 1 / 0.7 = 0.238. Area ratio stands for the gross-die ratio (smaller dies lose less at the edge, so the "
                      "true ratio is a little lower). The commodity die yield (0.7-0.9) is not in the record: a judgement."),
      reason=("Widened at the low end, 0.25|0.2915|0.333 -> 0.14|0.2915|0.333 (block HFE, 2026-10-29). The row is the share of a DRAM wafer's "
              "commodity bits that it yields as HBM when moved; the 1/4-1/3 range was set on the leaders' ratios at their maturity (Micron, HBM3E "
              "three times the silicon of DDR5 per bit, past 4:1 for HBM4E, Q3-D-025, A; SK hynix two to three times, RWEBRE-006, A; "
              "SemiAnalysis, RWEBRE-007), and its reason already says China's ratio is at least theirs. At CXMT's own inputs the share is lower: "
              "its 16 Gb DDR5 die is 68.06 mm2 (RHFE-009, an unofficial teardown, C), CTS assumes a 100 mm2 HBM die (Q2-C-010, C), the front-end "
              "(die) yield of its 8-hi HBM3 is about 30-35% and the back-end (stack) yield about 70% (Q7-A-095, Q7-A-092, RHFE-007, C; Hana: "
              "the front-end figure is a wafer yield, lower than commodity because the die is larger and the spec stricter, RHFE-006), with 8 "
              "core dies and possibly one base die per stack and a commodity die yield of 0.7-0.9 (judgement): 0.14-0.24, central about 0.18. "
              "Every input is grade C, so only the low end moves (widening); the central and high end stay. If the 30-35% were a per-stack "
              "rather than per-die yield (no source reads it so; Hana says wafer yield), the share would be about 0.45, above the high end, "
              "which the leaders' ratios cap at about 1/3. Would settle: CXMT's HBM bits per wafer or its HBM wafer starts with stack output."),
      confidence="medium"),
 dict(param_id="hbm.backend_headroom", current="0.12|0.44|1.6", current_method="judgement", action="keep", proposed_method="judgement",
      function="pipeline.derivations.methods:judgement",
      evidence_ids="Q7-A-055;Q7-A-092;Q7-A-095;Q7-A-001;Q7-A-100-c1;Q7-A-098;EVK32-Q7-A-081;Q7-A-094;Q7-A-054;RHB-016;RHB-017;RHB-018;RHBM2-006;RHBM2-007;RHBM2-008;RHBM2-009;RHBM2-013;RHBM2-014;RHBM2-015;RHBM2-016;RHBM2-017;RHBM2-023;RHBM2-024;RHBM2-027;RHBM2-028;Q2-C-010;RHFE-001;RHFE-004;RHFE-006;RHFE-007",
      args=J("0.12", "0.44", "1.6"), proposed="0.12|0.44|1.6", range_rule_basis="keep (no narrowing: grade-C inputs, one producer's allocation path)",
      definition_fit=("The row is the HBM chain's capacity at 2027Q1 over SMIC-logic chips (core.headroom_scale; china._chain_output min over the hbm "
                      "groups). Front-end check: CXMT's HBM allocation at 2027Q1 on SemiAnalysis's path is about 30-35k wafers a month (30k end-2026, "
                      "55k end-2027; Q7-A-094); good 8-hi stacks per wafer = 550-640 gross 100 mm2 dies (Q2-C-010) x 0.30-0.35 die yield / 8-9 dies "
                      "x 0.70 stack yield = 12.8-19.6 (Epoch's 359 GB a wafer, Q7-A-039, is about 22; SemiAnalysis's 2M stacks on its 2026 path about "
                      "10); at 4 stacks a 950DT and 400-670k logic chips a quarter (HBM2 section 3) the allocated front end supports B of about 0.43-1.3 "
                      "(central 35k x 3 x 15.4 / 4 / 535k = 0.76)."),
      reason=("Keep 0.12|0.44|1.6 (block HFE). A front-end check of the row (CXMT's DRAM wafers allocated to HBM, front-end and stack yields): on "
              "SemiAnalysis's allocation path (about 30-35k wafers a month at 2027Q1, Q7-A-094; Hana: only a few thousand of 265k at end-2025, "
              "RHFE-004) and its yields (35% die, 70% stack, Q7-A-095, RHFE-007), the allocated front end supports B of about 0.43-1.3 at "
              "2027Q1 (central 0.76), so the row's central 0.44 lies inside what the front end supplies and the front end does not bind at the "
              "central; the row's upper quarter (B above about 0.76) needs CXMT to allocate more than that path, which the government push "
              "Hana describes (RHFE-008) allows and nothing rules out (CXMT's total is 350k a month at end-2026, RHFE-001). Grade C and one "
              "producer's path, so no narrowing. Existing reason stands (block HBM2)."),
      confidence="medium"),
 dict(param_id="hbm.growth_q", current="0|0.16|0.22", current_method="transformation (adopt_claim)", action="keep", proposed_method="transformation",
      function="pipeline.derivations.methods:adopt_claim",
      evidence_ids="Q7-P27;c7-hbmgrowth-001;c7-hbmgrowth-003-q1;c7-hbmgrowth-005;c7-hbmgrowth-007;RHB-016;RHB-017;RHBM2-008;RHBM2-015;RHBM2-016;RHFE-001;RHFE-002;RHFE-003;RHFE-008;RHFE-012;RHFE-013",
      args="{}", proposed="0|0.16|0.22", range_rule_basis="keep",
      definition_fit=("Growth of the HBM chain's total capacity (yield, wafers moved to HBM, new lines). Front-end feasibility: in the toy baseline "
                      "(1,000 draws, docs/hillclimb/rederive/HFE/front_end_bind_out.txt) the HBM the chain can use (min of HBM and logic) needs "
                      "4-16% (p5-p95) of CXMT's DRAM wafers in 2027 and 10-52% in 2030 at 2026 yields, against Hana's 350k (2026), 420k (2027) and "
                      "about 500k (2028, held flat) a month (RHFE-001..003)."),
      reason=("Keep 0|0.16|0.22 (block HFE). CXMT's DRAM front end can carry the row's growth to 2030: at 2026 yields the HBM the model's "
              "baseline can use needs 10-52% (p5-p95, median 22%) of CXMT's DRAM wafer capacity in 2030 with that capacity held at Hana's 2028 "
              "level of about 500k a month (RHFE-001..003; 420k end-2027 is Hana's own projection), so total DRAM capacity does not cap the "
              "path; yield gains (25% overall now against the leaders' 80%) would lower the share further. The allocation is a choice CXMT makes "
              "against higher-margin commodity DRAM under government pressure (RHFE-008), which the low end 0 covers. Existing reason stands."),
      confidence="medium"),
 dict(param_id="hbm.pre_cut.US", current="0|0.7|1", current_method="transformation (widen_only_union)", action="re-base", proposed_method="transformation",
      function="pipeline.derivations.methods:widen_only_union", evidence_ids="Q7-P58;RHBM2-003;RHFE-010;RHFE-011",
      args=json.dumps({"prior": ["0", "0.5", "1"], "ends": ["low", "high"]}), proposed="0|0.7|1", range_rule_basis="keep values; evidence added",
      definition_fit=("The share of the HBM chain's US-lever tools (TSV etch, deposition, metrology) at fabs already without US vendors' service at "
                      "2027Q1 (model.china_pre_cut). CXMT is where the HBM chain's TSV and stacking tools sit (RHB-018: packaging by the IDMs). "
                      "TrendForce (RHFE-010/011) says US vendors withdrew field staff from CXMT's DRAM fabs from mid-February 2025 under rules covering "
                      "all its nodes: a share near 1 if it held; whether it held at 2027Q1 is not stated."),
      reason=("Keep 0|0.7|1, re-based (block HFE). The note's 'TrendForce, one secondary source, search summary' is now captured: TrendForce's "
              "report preview of 2025-02-14 says American equipment providers began withdrawing their personnel from CXMT's DRAM fabs from "
              "mid-February 2025 and that the BIS rules of 15 January cover all of CXMT's process nodes (RHFE-010, RHFE-011, B). That supports "
              "the central's direction (most US tools at CXMT already without US service); one firm's report from 2025, with no later statement "
              "on whether the withdrawal held to 2027Q1, does not narrow the range. Would settle: a US OEM's filing or call on CXMT service, or "
              "CXMT's own statement."),
      confidence="medium"),
 dict(param_id="fleet.logic.ai_hbm_share", current="0.3|0.5|0.65", current_method="transformation (widen_only_union)", action="keep", proposed_method="transformation",
      function="pipeline.derivations.methods:widen_only_union", evidence_ids="Q3-P04;C4-P02;RHFE-005",
      args=json.dumps({"prior": ["0.3", "0.45", "0.65"], "ends": ["low", "high"]}), proposed="0.3|0.5|0.65", range_rule_basis="keep",
      definition_fit=("Share of the AI subfleet's scanners at CXMT, read only by the yield-curve mix (china.py kept(): (1 - h) y(logic) + h y(hbm), "
                      "curve_hbm g4). Block HFE's structural reading: this is where CXMT's DRAM front end is in the model (its scanners, etch and tracks "
                      "are in the logic chain's pooled front-end groups, fleet.*.ai_fab_share includes CXMT), so the HBM front end is not absent but "
                      "pooled with logic. Hana: most CXMT DRAM is on G4 (RHFE-005), the curve the row selects."),
      reason=("Keep (block HFE). CXMT's DRAM front end sits in the logic chain's front-end groups (litho, etch, track) through fleet.*.ai_fab_share, "
              "with this row weighting the G4 yield curve; Hana confirms most CXMT DRAM is made on G4 (RHFE-005). No new count of CXMT's "
              "scanners (CTS remains the only one, C4-P02). Values unchanged."),
      confidence="medium"),
]
w = csv.DictWriter(open(sys.argv[1], "w", newline=""), fieldnames=COLS)
w.writeheader()
for r in rows:
    r.setdefault("name", r["param_id"]); w.writerow({k: r.get(k, "") for k in COLS})
