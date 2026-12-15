#!/usr/bin/env python3
"""stock_split.csv, retirement.csv, chip_growth.csv from verified claims + researcher drafts. Run from research/Q4."""
import csv, json
C = json.load(open("work/stock_corners.json")); M = json.load(open("work/stock_mc.json"))
f = lambda x: round(x/1e6, 2)
W = []
def add(**k): W.append(k)
# ---------------- Route B: by stream (verifier) ----------------
anch = {
 "licensed_nvidia": ("H20/A800/H800 bought mainly by ByteDance, Alibaba, Tencent, Baidu (FT order book, Q4-1-026; IDC: Internet >65-69% of accelerated-server value, Q4-2-020/022); Alibaba Zhangbei 213k H20 in one site (Q4-2-007); ByteDance 9.6-12.3k-GPU runs (Q4-2-010/011); DeepSeek 2,048 H800 run (Q4-2-001). Shares are ASSUMPTIONS anchored on these.", "Q4-1-026; Q4-2-020; Q4-2-022; Q4-2-007; Q4-2-010; Q4-2-011; Q4-2-001"),
 "pre2023_nvidia": ("A100/A800 2020-22: Fire-Flyer 2 10k A100 (Q4-2-002); ByteDance MegaScale 12,288 Ampere (Q4-2-010); remainder in enterprise/university clusters (Acme 2-2.4k, Q4-3-002).", "Q4-2-002; Q4-2-010; Q4-3-002"),
 "smuggled": ("Delivered as servers in batches of tens to hundreds (Q6 cases: Taiwan 130 servers, 700 servers financed for one buyer); end users mostly unidentified; DeepSeek 'access to ~50k Hopper' incl. H100 (Q4-2-023). Wide ASSUMPTION.", "Q4-2-023; Q6-3-030; Q6-3-013"),
 "huawei": ("Floor for >=10k: Epoch-tracked 910C sites (VNET/ByteDance Ulanqab 161k, Huawei Horinger 118k, Wuhu 101k = 380k packages, ~290k H100e, Q4-2-004/005/006) plus Telecom's 4 all-domestic wanka clusters (Q4-2-043/044); SuperPoDs: 300 (Sep 2025) to >1,000 (Sep 2026) x up to 384 910C, buyers 'ISP, telecoms, manufacturing' (Q4-2-026, Q4-4-009); 910B sold widely to state telecom and local centres (Q4-1-032, Q4-2-036). State-funded centres must use domestic chips (Q4-3-030), which pulls part of the inflow to scattered sites.", "Q4-2-004; Q4-2-005; Q4-2-006; Q4-2-026; Q4-4-009; Q4-2-043; Q4-2-044; Q4-1-032; Q4-2-036; Q4-3-030"),
 "cambricon": ("Top-5 customers 88.7% of 2025 sales (Q4-1-011); buyers unnamed (head internet firms per press, not verified).", "Q4-1-011"),
 "other_domestic": ("T-Head PPU captive to Alibaba Cloud and Kunlunxin P800 in Baidu's 32k cluster (Q4-1-020, Q4-2-012) vs Hygon DCU (信创/state) and smaller vendors (MetaX, Iluvatar: concentrated customers, Q4-1-014/015).", "Q4-1-020; Q4-2-012; Q4-1-014; Q4-1-015"),
}
S = {
 "licensed_nvidia": [(0.70,0.85,0.95),(0.60,0.80,0.90),(0.25,0.45,0.65)],
 "pre2023_nvidia":  [(0.40,0.60,0.80),(0.30,0.50,0.70),(0.10,0.25,0.40)],
 "smuggled":        [(0.25,0.50,0.75),(0.20,0.40,0.65),(0.05,0.15,0.35)],
 "huawei":          [(0.40,0.60,0.80),(0.35,0.50,0.70),(0.26,0.35,0.50)],
 "cambricon":       [(0.40,0.70,0.90),(0.35,0.60,0.85),(0.10,0.30,0.50)],
 "other_domestic":  [(0.35,0.55,0.75),(0.25,0.45,0.65),(0.10,0.25,0.40)],
}
stock_central = {"licensed_nvidia":0.42,"pre2023_nvidia":0.06,"smuggled":1.01,"huawei":1.68,"cambricon":0.10,"other_domestic":0.54}
for k,(note,cl) in anch.items():
    for t,nm in enumerate(["T1k","T2k","T10k"]):
        l,c,h = S[k][t]
        add(route="B (verifier, by stream)", segment=k, location="in_china", threshold=nm, share_low=l, share_central=c, share_high=h,
            basis="share of the stream's H100e in clusters >= threshold owned or rented by frontier labs or hyperscalers",
            stream_stock_end2026_central_Mh100e=stock_central[k], grade="D (shares) / A-C (anchors)", claim_ids=cl, notes=note)
add(route="B", segment="rented abroad", location="offshore", threshold="all", share_low=1, share_central=1, share_high=1,
    basis="campus-scale single-site rentals (Bridge MY06, Oracle Batam, DayOne Johor)", stream_stock_end2026_central_Mh100e=1.64,
    grade="D (2027Q1 level) / C (Oct 2026 sites)", claim_ids="Q4-2-008; Q4-2-009; Q6-D-001", notes="Counted frontier-usable at every threshold; MOST REVOCABLE (Q6: remote-access rule P 0.03/0.10/0.25 by end-2027).")
for nm,key,mk in [("T1k","sh1","fu1"),("T2k","sh2","fu2"),("T10k","sh10","fu10")]:
    add(route="B result", segment="ALL in-China", location="in_china", threshold=nm,
        share_low=round(C["low"][key],2), share_central=round(C["central"][key],2), share_high=round(C["high"][key],2),
        basis=f"CORNER ENVELOPE low/central/high; MC P10-P90 (independent rows) {M[key][0]:.2f}-{M[key][2]:.2f}", stream_stock_end2026_central_Mh100e="",
        grade="D", claim_ids="Q4-D-002", notes=f"Frontier-usable stock at 2027Q1: in-China {f(C['low'][mk+'c'])}/{f(C['central'][mk+'c'])}/{f(C['high'][mk+'c'])}M H100e; with offshore {f(C['low'][mk])}/{f(C['central'][mk])}/{f(C['high'][mk])}M.")
# ---------------- Route A: R2 top-down on MIIT EFLOPS ----------------
for row in csv.DictReader(open("work/r2/draft_stock_split.csv", encoding="utf-8")):
    if row["owner_type"].startswith("ALL"):
        thr = "T1k" if "1k" in row["basis"] else "T2k" if "2k" in row["basis"] else "T10k" if "10k" in row["basis"] else "owner-only"
        add(route="A result (R2, top-down)", segment=row["owner_type"], location=row["location"], threshold=thr,
            share_low=float(row["share_low"])/100, share_central=float(row["share_central"])/100, share_high=float(row["share_high"])/100,
            basis="compute share of MIIT 2,185 EFLOPS (mid-2026); corner envelope", stream_stock_end2026_central_Mh100e="", grade="C/D",
            claim_ids="Q4-2-047; Q4-2-048; Q4-2-049; Q4-2-050", notes=row["notes"])
    else:
        add(route="A (R2, owner x cluster size)", segment=row["owner_type"]+" | "+row["cluster_class"], location=row["location"], threshold="cell",
            share_low=row["share_low"], share_central=row["share_central"], share_high=row["share_high"], basis=row["basis"],
            stream_stock_end2026_central_Mh100e="", grade="C (sizes) / D (user fractions)",
            claim_ids=__import__("re").sub(r"(?<!Q6)R([124])-", lambda m: "Q4-"+m.group(1)+"-", row["cand_ids"]).replace("Q4-2-030","Q4-2-041"),
            notes="flags T1k/T2k/T10k = "+row["frontier_usable_T1k"]+"/"+row["frontier_usable_T2k"]+"/"+row["frontier_usable_T10k"]+". "+row["notes"])
with open("stock_split.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.DictWriter(fh, fieldnames=list(W[0].keys())); w.writeheader(); w.writerows(W)
print("stock_split rows", len(W))

# ---------------- retirement.csv ----------------
R = [
 dict(mechanism="physical", quantity="unrepaired loss per accelerator-quarter (constant hazard)", low=0.0005, central=0.001, high=0.003, life_q_low=2000, life_q_central=1000, life_q_high=333,
      evidence="Replacement: NCSA Delta A100 0.0009/q (SOURCING_LEADS line 229, primary; no Q4 claim id); Blue Waters 2.9% over 35 q = 0.0008/q (SOURCING_LEADS line 539, primary). Events: Llama 3 GPU+HBM3 interruptions 0.0227/q (Q4-3-001, A); Acme (China) 0.0109 job failures/q (Q4-3-002, A); Fire-Flyer uncorrectable Xid 0.0014/q, all hardware Xid 0.0084/q (Q4-3-025, A); C4 0.012-0.029/q (Q4-3-005, B); Delta memory-error events A100 0.0077, H100 0.0246/q (Q4-3-036, A). Event rates are 1.6-9x (Fire-Flyer), 12x (Acme) and 25x (Llama 3) the replacement rate. Repair share ~0.88 from Delta (0.0009 replacements / 0.0077 memory-error events), applied to other fleets' events as an ASSUMPTION. Central = 0.0084 x 0.12 = 0.0010 (matches the two replacement rates); high = Llama 3 events x 0.12 = 0.0027; low 0.0005 is an ASSUMPTION (half the measured replacement rate).",
      claim_ids="Q4-3-001; Q4-3-002; Q4-3-005; Q4-3-025; Q4-3-036; SL:line229; SL:line539", grade="B (central: two primary US fleets, record) / C (high) / D (low)", form="h_p constant per quarter, all ages; no wear-out observed to 35-39 q (Titan, Blue Waters, TaihuLight). Applies under scarcity too.",
      analogue="mixed: US fleets A; Chinese clusters (Acme, Fire-Flyer, C4) give events only"),
 dict(mechanism="physical", quantity="fault EVENTS per accelerator-quarter (not loss; for downtime/availability)", low=0.0014, central=0.0109, high=0.029, life_q_low="", life_q_central="", life_q_high="",
      evidence="Fire-Flyer uncorrectable (low), Acme job failures (central), C4 all crashes in a new cluster (high).", claim_ids="Q4-3-025; Q4-3-002; Q4-3-005", grade="A/B",
      form="Do not add to retirement; at most an availability factor 0.97-0.995.", analogue="n (Chinese clusters)"),
 dict(mechanism="physical", quantity="Ascend 910B/910C failure or attrition rate", low="", central="", high="", life_q_low="", life_q_central="", life_q_high="",
      evidence="NOT FOUND. CloudMatrix and Pangu papers report MFU but no per-NPU failure rates.", claim_ids="", grade="none", form="Use the GPU rates; interview item.", analogue=""),
 dict(mechanism="economic", quantity="economic retirement hazard (1/economic life) for AI accelerators, no scarcity", low=0.025, central=0.036, high=0.05, life_q_low=40, life_q_central=28, life_q_high=20,
      evidence="Break-even: 莲花控股's own impairment forecast for 540 GPU servers turns operating profit negative in year 5 (Q4-3-032, A as a document; an interested party's forecast). Fleet age ~24-28 q at that point rests on the servers being ~2 years old at end-2025 (Q4-3-031), and equates operating-profit break-even with retirement (an ASSUMPTION). Observed: Tencent/Alibaba/Huawei clouds still sell P4/P40/V100 instances 9-10 years after launch (Q4-3-006/007/026, A; censored); Alibaba stopped selling an A100 bare-metal SKU at ~19-22 q (Q4-3-035, B; chip launch dates from memory; stop-sale, not scrapping); 青云 scraps servers at end of 5-year life (Q4-3-040, A). Western: Azure V100 30 q, China North 3 37 q; K80 26-27 q (record). Accounting lives (not retirement): 3-5 to 2-10 years; Chinese filers lengthening (德赛西威 3->7, UCloud 4->5, Kingsoft 3-4 -> 3-5) (Q4-3-009..021, -031, -034, -039, -042).",
      claim_ids="Q4-3-032; Q4-3-006; Q4-3-007; Q4-3-026; Q4-3-035; Q4-3-040; Q4-3-039; Q4-3-042; Q4-3-010; SL:line220", grade="C (central) / B (range ends)",
      form="Age-based: cohort retires around L_e with spread SD ~ L_e/4 (avoid cliffs). Equivalent to conv.rho read as 1/L_e. Drivers: rent per FLOP vs new chips, power and rack quota, not opex (opex break-even not reached for V100 at 1.88 yuan/h).", analogue="mixed"),
 dict(mechanism="economic", quantity="accounting useful life of servers / compute equipment, Chinese filers (NOT retirement)", low="", central=20, high="", life_q_low=12, life_q_central=20, life_q_high=40,
      evidence="Alibaba 3-5 y (Q4-3-009); Baidu 3-6 (Q4-3-011); Kingsoft 3-5 (Q4-3-010); JD 3-5 (Q4-3-013, C); Tencent 2-10 (Q4-3-034); 宏景 算力设备 5 (Q4-3-016); 莲花 8 (Q4-3-031); tax floor 3 (Q4-3-022). A lower bound on service life, as in the West.",
      claim_ids="Q4-3-009; Q4-3-010; Q4-3-011; Q4-3-013; Q4-3-014..021; Q4-3-022; Q4-3-031; Q4-3-034", grade="A (Q4-3-013 C)", form="Lower bound only.", analogue="n"),
 dict(mechanism="scarcity", quantity="keep_share: share of the new-chip shortfall made up by keeping chips past economic life (compute terms)", low=0.0, central=0.25, high=0.6, life_q_low="", life_q_central="", life_q_high="",
      evidence="Direction (B): old chips rent near or above compute parity: A100 bare-metal 6.6 yuan/card-h vs H200 22.9 (ratio 0.29, slightly below the BF16 ratio 0.315) and vs H100 ~14.9 (0.44, above; H100 leg from a second SMM page not re-opened) (Q4-3-028); used A100 8-GPU servers 1.16M yuan (Q4-3-029); FT: A100 servers tripled in China (record); Alibaba/Baidu/Tencent raised AI compute prices 5-34% in Apr 2026 (Q4-3-037); compute-lessor contract prices recovering from 2026Q1 (Q4-3-033); repair market ~a dozen firms, one 500 chips/month (Q4-3-041); Azure China V100 extended +7 q (record). Against: retail list prices for V100/A800/H800 fell 2025-26 (Q4-3-024); state-funded centres <30% built must remove foreign chips (Q4-3-030); stop-sale of old SKUs (Q4-3-008). Size cap: an old chip is 0.13-0.5 of a new one and needs 1.8-3.3x the power per unit compute (record).",
      claim_ids="Q4-3-028; Q4-3-029; Q4-3-037; Q4-3-033; Q4-3-041; Q4-3-024; Q4-3-030; Q4-3-008; SL keep_share", grade="B (direction) / C (size)",
      form="Applies to the economic hazard only: h_e,t = h_e x (1 - k x s_t/(s_t+eps)) or, as now, keep chips past L_e for share k of the shortfall up to conv.life_max_q; physical loss unchanged. Equivalent life stretch: L_e x (1 + lambda s_t) with lambda ~ k/(1-k) = 0 / 0.33 / 1.5.", analogue="mixed"),
 dict(mechanism="scarcity", quantity="net retirement hazard under full scarcity (h_e x (1-keep) + h_p)", low=0.0105, central=0.028, high=0.053, life_q_low=95, life_q_central=36, life_q_high=19,
      evidence="Derived: 0.025 x (1-0.6) + 0.0005 = 0.0105; 0.036 x 0.75 + 0.001 = 0.028; 0.05 x 1 + 0.003 = 0.053. Capped by conv.life_max_q (35/40/60).",
      claim_ids="Q4-D-004", grade="C", form="", analogue=""),
]
with open("retirement.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.DictWriter(fh, fieldnames=list(R[0].keys())); w.writeheader(); w.writerows(R)
print("retirement rows", len(R))

# ---------------- chip_growth.csv ----------------
G=[]
mapid=lambda s: s.replace("R4-","Q4-4-").replace("R1-","Q4-1-").replace("R2-","Q4-2-")
for row in csv.DictReader(open("work/r4/draft_chip_growth.csv", encoding="utf-8")):
    row["cand_ids"]=mapid(row["cand_ids"]); row["section"]="spec"; G.append(row)
keys=list(G[0].keys())
for row in csv.DictReader(open("work/r4/growth_steps.csv", encoding="utf-8")):
    r={k:"" for k in keys}; r["section"]="growth_step"; r["chip"]=" -> ".join([row.get("from",""),row.get("to","")]) if row.get("from") else str(row)[:80]
    r["notes"]="; ".join(f"{k}={v}" for k,v in row.items()); r["cand_ids"]=mapid(row.get("cand_ids","") or row.get("sources",""))
    G.append(r)
summ=[
 ("PROPOSED per package (design), Ascend", "0.03 / 0.10 / 0.19 per quarter", "Low: mix-weighted H100e per Ascend shipped 2025->2026H1 +2.9%/q (Q4-4-047, C) and 910B->910C per die +2.9%/q. Central: Huawei roadmap FP8 950PR->970 +13.4%/q (HC2025 dates, Q4-4-003, A) shaded for the 910C->950 per-package fall (-11%/q, Q4-4-021/022 vs Q4-4-006) and Nvidia's 8.6-12.5%/q BF16 per generation. High: 960DT pull-in (HC2026, Q4-4-008) 950PR->960DT +18.9%/q."),
 ("PROPOSED per die / per wafer, Ascend", "0.00 / 0.05 / 0.09 per quarter", "910B->910C per die +2.9%/q (two dies per package). 910C die (0.38 H100e, INT8) -> 950 die over 3.5 q, IF the 950 is a single compute die (not published): +5.6%/q with the product-page 0.92 PF FP8 (0.46 H100e), +8.5%/q with the keynote 1 PF (0.505); INT8 vs FP8 not like for like. Density gain only ~1.2x to 2029 (record). Die count of 950/960: interview item."),
 ("Nvidia comparison", "0.086 / 0.12 / 0.125 BF16 per GPU-generation; 0.12 measured (MLPerf)", "V100->A100->H100->B200->Rubin dense BF16 (Q4-4-016..019, -032, -033, A); MLPerf A100->H100 3.1x, Hopper->Blackwell 2.2x per GPU (Q4-4-042, -026, A)."),
 ("Measured Ascend vs Nvidia", "910C = 0.89-0.90 of an H100 serving DeepSeek-R1 (per package; Huawei-run)", "Q4-4-012/013 (B); peak 8-bit ratio 0.76; Pangu Ultra 50%+ MFU on 8,192 910B-class NPUs (Q4-4-015, A); DeepSeek-relayed 60% (Q4-4-024, D)."),
]
for a,b,c in summ:
    r={k:"" for k in keys}; r["section"]="summary"; r["chip"]=a; r["notes"]=b+" | "+c; G.append(r)
with open("chip_growth.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(G)
print("chip_growth rows", len(G))
