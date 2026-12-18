"""PILZ-MERGE item 8 (h200): H200_RECON.csv, the reconciliation of 'US-approved and warehoused in Hong Kong' (D-PILZ-MERGE-H200-01):
each count of licensed H200s for China, its stage, value and range, as-of date, grade, source and evidence ids (all in
evidence/tables/evidence.csv). Usage (worktree root): python validation/pilz/merge_h200/src/recon.py"""

import csv
from pathlib import Path

OUT = Path(__file__).parents[1] / "H200_RECON.csv"
COLS = ["stage", "count_m", "low_m", "high_m", "unit", "as_of", "grade", "source", "evidence_ids", "model_row", "note"]
ROWS = [
    ("requested (US licence applications)", 3.44416, "", "", "M H200 + MI325X", "2026-05-11", "A", "HFAC ECRA disclosure (BIS data), 19 Nov 2026", "PMH200-P06", "", "Demand, not supply."),
    ("licensed (approved by BIS)", 0.879868, "", "", "M H200 + MI325X", "2026-05-11", "A", "HFAC ECRA disclosure (BIS data), 19 Nov 2026", "PMH200-P01;PMH200-P02;PMH200-P03;PMH200-P04;PMH200-P05", "nonfab.licensed.cap (0.4|0.85|1 M H100e, kept)", "No H200 / MI325X split. Named: Tencent 150k, Alibaba 75k, Baidu 43k, BYD 4k. US cap 50% of US shipments (PMH200-P09); CNAS about 850k (PMH200-P10, D)."),
    ("ordered by Chinese buyers", 2.0, "1.0", "", "M H200", "2026-01", "C", "Reuters (via The Standard); FT via Reuters", "PMH200-P13;PMH200-P14;EVK32-Q6-2-037", "", "Demand."),
    ("approved by Beijing to buy", 0.4, "", "", "M H200", "2026-01-28", "C", "Reuters (via Yahoo)", "PMH200-P15;PMH200-P16;Q6-2-032", "", "Conditional (NDRC); then a customs bar and 'special circumstances' (PMH200-P11, P12, P24); expected total under 0.2M (F2-003, C)."),
    ("in Hong Kong (stored, awaiting import approval)", 0.5, "0.4", "0.7", "M H200", "2026-11-05", "C", "FT (Aug, about 500,000) via investingLive; Reuters (Nov, about 600,000) via AJOT", "PMH200-P23;F2-001;EVK32-Q6-2-014", "h200.hk_stock_m (0.4|0.5|0.7, kept)", "One anonymous-source report each; owner not stated (FT: 'their H200 stock'). Not in HK's recorded HS 8471 imports (PMH200-C01): transhipment or other codes."),
    ("billed (sold) by NVIDIA to China, cumulative", 0.12, "0.075", "0.165", "M H200", "2026-10-25", "B", "NVIDIA 10-Q Q3 FY27 and calls (A) with an assumed USD 20-32k a chip; Lutnick, sworn, 'about 127,000' (B)", "PMH200-D01;PMH200-F01;PMH200-F13;PMH200-F14;PMH200-F15;PMH200-F16;PMH200-P38", "", "Q2 FY27 under 34k; Q3 FY27 USD 2.4bn = about 92k (the model's '85k shipped-not-arrived'); from Nov 2026 none (PMH200-F03)."),
    ("delivered into use in China (mainland or HK data centres)", 0.03, "0.02", "0.05", "M H200", "2026-12", "C", "FT (ByteDance, Tencent about 10k each); Reuters (several firms about 10k each)", "PMH200-D02;PMH200-P22;Q6-2-003;F2-002;PMH200-P21", "end-2026 stock: Q4's composition about 30k licensed H200 (levels.stock0_share.licensed, output only; unchanged)", "CTS: 52k (26k-98k) installed by end-2026."),
    ("billed, not delivered (held in HK by buyers)", 0.09, "0.025", "0.145", "M H200", "2026-12", "C", "derivation", "PMH200-D03", "", "billed - delivered."),
    ("gap: reported HK stock not matched by NVIDIA billing", 0.41, "0.255", "0.675", "M H200", "2026-11", "D", "derivation", "PMH200-D04-c1", "", "A gap, not an established stock: reported HK stock less billed-not-delivered. Robust: NVIDIA billed at most about 0.165M whatever the price. Not established: that these sit in HK as licensed unbilled chips (one anonymous report each; FT says the buyers' stock; intermediaries outside China would not show as China revenue). NVIDIA no longer ships H200s into China (PMH200-F03, A); H200 charge only USD 0.4bn (PMH200-F02)."),
    ("enters use in China in 2027 (Beijing's gates)", 0.075, "0.01", "0.5", "M H200", "2027", "D", "judgement", "PMH200-D05", "h200.hk_admit_2027 (0.02|0.15|1, new) x h200.hk_stock_m", "Central is the PERT mode, 0.15 x 0.5M = 75k; the DRAWN median is about 0.12M H200 (5th-95th 0.03-0.30M; RESULTS.csv h200_admitted_2027_m). CTS: all about 0.6M in 2027 (240k B300e), and 0.2M even with licences revoked: a disagreement, not our high end (admit 1 is the PERT endpoint, near-zero weight)."),
]

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(COLS)
    w.writerows(ROWS)
print(OUT)
