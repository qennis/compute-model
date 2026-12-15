"""Writes validation/restructure/px/CTS_INDEPENDENCE_px2.csv (lane PX2, D-RS-PX2-01 7): one row per parameter of the lane's 33, with
status (independent | cts_as_one_of_several | cts_only_no_primary_found), our values, CTS's value, the values before, the primary
evidence ids, the method and why ours differs. Old values and grades are read from the base commit's params / grades (77a0c153), new
ones from the working tree. Run from the repository root."""
import csv
import subprocess
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "77a0c153"
FILES = {"params/china_litho.csv", "params/china_etch.csv", "params/china_fleet.csv", "params/hillclimb_nda.csv"}


def table(path, rev=None):
    txt = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True, cwd=ROOT).stdout if rev else (ROOT / path).read_text()
    return list(csv.DictReader(StringIO(txt)))


def vals(rev=None):
    out = {}
    for f in FILES:
        for r in table(f, rev):
            out[r["param"]] = (r["value_low"], r["value_central"], r["value_high"])
    import yaml
    y = yaml.safe_load(subprocess.run(["git", "show", f"{rev}:configs/smic.yaml"], capture_output=True, text=True, cwd=ROOT).stdout if rev else (ROOT / "configs/smic.yaml").read_text())
    for k in ("litho.N_W0", "litho.M0", "etch.M0_rel"):
        v = y["overrides"][k]
        out[k + "@smic"] = tuple(str(x) for x in v)
    return out


def grades(rev=None):
    g = {}
    for r in table("evidence/tables/parameter_grades.csv", rev):
        g[r["param_id"]] = r["grade"]
    return g


old, new, gold, gnew = vals(BASE), vals(), grades(BASE), grades()
P = "PX2-A-AI-2010..2025, PX2-A-AE/DU/DE-2012..2025, PX2-A-CN-2010..2025 (ASML 20-F, A); PT-P-102/110/111 + PX2-SC-DRY/ALL-2022..2024 (Select Committee Table 8, A); PX2-CU-NL-* (China customs, B); PX2-FX-* (ECB, A)"
# param: (who, status, our_low, our_central, our_high, cts value, evidence, method, diff_and_why)
R = {
"litho.N_W0": ("CTS", "independent", "338", "384", "441", "343 (312-383) at 2026Q1, Chinese-owned (PT-CTS-101)", P + "; PX2-D-NW0; PX2-F-001, PX2-F-002",
    "Imports to China by year from primaries (2022-24 ASML units x Select Committee share; other years China's customs split at ASML's own prices, calibrated on 2022-24, k = 1.011; 2015-17 by value; 2010-14 by ASML's China sales share), 2026Q4 at the Q1-Q3 pace, times a Chinese-owned share by period (judgement bounded by the multinational fabs' records)",
    "Ours 338|384|441 (401 with 2022-26 at 'to China', the vintage rows' convention). Central 390 kept (between the two conventions; the own share is a judgement, so it cannot move the central); high widened 420 -> 440 to our bracket. CTS's 343 at 2026Q1 + 2026Q2-Q4 (our 49) = 392: agrees."),
"litho.M0": ("CTS", "independent", "9", "16", "24", "11 (9-14) in 2026Q1; ~90/yr 2024-25", "PX2-D-2026-FY; PX2-CU-NL-2026Q1..Q3; PX2-Q-001; PX2-A-*-2025",
    "2026's quarterly imports to China by the customs route: 13.7, 9.9, 23.7 (mean 15.8) x own share 0.90-1.00; ASML guides China to ~20% of 2026 revenue (from 29% in 2025)",
    "Kept 8|16|30, re-based (D-RS-PX2-03): 16 = our 2026 Q1-Q3 mean to China (15.8); 9-24 with own share 0.90-1.00. The old central used 0.84 = CTS count / trade count; that CTS input is gone. CTS's 2026Q1 11 vs our 13.7 to China."),
"litho_cn.vintage.2016": ("CTS", "cts_as_one_of_several", "18", "35", "56", "32 (20-47), before 2019", P,
    "To China 2010-2018: 87 (74-101) by routes R / V / C; x own share 0.25 / 0.40 / 0.55 (SK hynix Wuxi, Samsung Xi'an, Intel Dalian, TSMC Nanjing took most)",
    "Kept 32 (a weight; inside our 18-56): the split by owner is a judgement, so only CTS's count says 32; customs and ASML bound it."),
"litho_cn.vintage.2019": ("CTS", "cts_as_one_of_several", "8.5", "10.8", "13.9", "8 (6-11)", P, "To China 15.5 (customs route) x own share 0.55/0.70/0.90",
    "Kept 8 (at our low end): the owner split is a judgement; CTS's count is one input."),
"litho_cn.vintage.2020": ("CTS", "cts_as_one_of_several", "12.4", "15.8", "20.3", "15 (12-19)", P, "To China 22.5 x own share 0.55/0.70/0.90", "Kept 15: our central 15.8."),
"litho_cn.vintage.2021": ("CTS", "cts_as_one_of_several", "10.8", "13.8", "17.7", "16 (Table 7 chart reading, to China)", P + "; PT-P-118",
    "To China 19.7 (customs) and 16 (Select Committee chart, a reading) x own share", "Kept 16: inside ours; the chart reading and customs agree within 25%."),
"litho_cn.vintage.2022": ("CTS", "independent", "", "21", "", "21", "PT-P-109, PT-P-110 (A); PX2-CU-NL-2022 (customs route 14.8)",
    "ASML 81 ArFi x Select Committee 26% (PT, D-RS-PT-03)", "Kept: the customs route gives 14.8 (timing: revenue vs import date); the 2022-24 sum agrees within 1% (167.6 vs 166.3 uncalibrated)."),
"litho_cn.vintage.2023": ("CTS", "independent", "", "56", "", "57 (Table 7 chart)", "PT-P-111, PT-P-112 (A); customs route 67.0",
    "ASML 125 x 45% (PT, D-RS-PT-04)", "Kept 56. Customs route 67 (the Dec-2023 rush before the Dutch rule of Jan 2024 lands in imports)."),
"litho_cn.vintage.2024": ("CTS", "independent", "", "90", "", "90", "PT-P-102, PT-P-112 (A); customs route 85.8", "ASML 129 x 70% (PT)", "Kept 90."),
"litho_cn.vintage.2025": ("CTS", "independent", "", "95", "", "94 (78-114)", "PX2-D-2025-C; PX2-CU-NL-2025-U/V; PX2-A-*-2025; PX2-FX-2025",
    "Customs route: (V - N Pd)/(Pi - Pd) x k, ASML's 2025 prices; to China (upper bound for Chinese-owned, as 2022-24)",
    "94 -> 95 (ours 94.6): same definition as 2022-24 (to China); CTS's 94 is its Monte Carlo (Chinese-owned). Difference 1."),
"litho_cn.vintage.2026": ("CTS", "independent", "", "63", "", "58 = CTS's 2026Q1 11 + 47 (litho.M0 judgement)", "PX2-D-2026-FY; PX2-CU-NL-2026Q1..Q3",
    "2026Q1-Q3 customs route (13.7 + 9.9 + 23.7) + Q4 at the Q1-Q3 mean", "58 -> 63: no CTS input now; Q1 13.7 vs CTS 11; Q2-Q4 49 vs the 47 judgement."),
"litho.vintage.2026": ("CTS", "independent", "", "49", "", "(none; 47 was 0.75 x 62/yr)", "PX2-D-2026Q2Q4; PX2-CU-NL-2026Q2..Q3",
    "2026Q2-Q4 to China by the customs route, Q4 at the Q1-Q3 mean", "47 -> 49 (read only with model.foreign_fix off)."),
"litho.tool_lever": ("CTS", "independent", "", "NL", "", "ASML (NL)", "B17-004 (customs: Dutch origin 92.5% of litho imports, A); PX2-CU-NL-*",
    "Customs origin shares", "Kept NL."),
"litho.light_src.lever_us": ("CTS", "independent", "", "US", "", "Cymer", "B17-050-n1-g1; PT-P-114 (A)", "Maker's own page (PT)", "Kept."),
"litho.light_src.lever_jp": ("CTS", "independent", "", "JP", "", "Gigaphoton", "B17-050-n1-g1; PT-P-115 (A)", "Maker's own page (PT)", "Kept."),
"litho.gen_spares.lever": ("CTS", "independent", "", "NL", "", "Dutch rule", "B17-057-q1-g1; PT-P-113 (Staatscourant 2025-38653, A)", "Dutch regulation (PT)", "Kept."),
"litho.A_start": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-020 (CTS relays Yuliangsheng target)", "P2A-015 (The Information / Reuters), P2S-017 (FT)",
    "Judgement on two non-CTS secondaries", "Kept 0.5|1.25|3; CTS is one of three inputs."),
"litho.light_src.r": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-021 (Triolo relay of Open Source Securities)", "OEM refurbishment records, patent pages (PAT2)", "Judgement", "Kept; grade C."),
"litho.light_src.dom_end_yr": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-021", "PAT / PAT2 patent pages", "Judgement", "Kept; grade C."),
"litho.light_src.alpha": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-021", "PAT2 patent pages (RSLaser / CAS AOE filings)", "Judgement", "Kept; grade C."),
"litho.light_src.delta_q": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-021", "PAT2 patent pages", "Judgement", "Kept; grade C."),
"litho.stage_optics.delta_q": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-021", "PAT / PAT2 (SMEE, U-Precision filings)", "Judgement", "Kept; grade C."),
"litho.dom_jp_part.delta_q": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-021", "Kingsemi filings (localisation record)", "Judgement", "Kept; grade C."),
"litho.stage_optics.r_keep": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-066 (FT via relay)", "B5-011; ASML filings (no non-OEM module repair named)", "Judgement",
    "Kept; the FT article (19 Dec 2025) is paywalled and read only through relays (open, as PT)."),
"litho.service_loss": ("CTS", "cts_as_one_of_several", "", "", "", "P2S-066 (FT via relay)", "B13-001 (Reuters explainer), B5-001", "Adopted range of B13-001", "Kept; grade C."),
"litho.covered_share": ("CTS", "cts_only_no_primary_found", "", "", "", "343 Chinese-owned / ~396 with foreign (no split by firm)", "P2S-001-q1-g1, B14-006-q1-g1, PT-CTS-101",
    "Judgement (no count of scanners by fab exists)", "Kept; no primary splits scanners by fab (SMIC / Hua Hong report capacity, not tools; no multinational fab reports tool counts). Grade C."),
"litho.covered_share.SA6691": ("CTS", "cts_only_no_primary_found", "", "", "", "CTS fab table (B14_fabs)", "B14_fabs-*.1-g1 (CTS's allocation, C)",
    "Judgement on CTS's fab allocation", "Kept; the fab table is CTS's allocation of its own stock (forum ledgers, SemiAnalysis); no primary tool count by fab. Grade C."),
"etch.covered_share.SA6691": ("CTS", "cts_only_no_primary_found", "", "", "", "CTS fab table (B14_fabs-001.1)", "B14_fabs-001.1-g1", "Judgement",
    "Kept; vendors' China revenue (Lam, AMAT, KLA, TEL) does not split by customer or fab. Grade C."),
"etch.headroom": ("CTS", "cts_as_one_of_several", "", "", "", "B14: SMIC advanced 0.40/0.65/1.10, CXMT 0.85/1.0/1.25", "B14-024/025 (CTS, C); CSIS (direction, B); SMIC co-CEO 2025 results briefing",
    "Judgement", "Kept 0.45|0.75|1.6. No primary gives an etch-to-litho capacity ratio at a fab; AMEC / Naura report etch revenue and chambers shipped, Gartner (via AMEC) etch 22% of WFE value, neither a capacity ratio."),
"etch.M0_rel": ("CTS", "cts_as_one_of_several", "", "", "", "B20-004 (CTS scenarios)", "CU1-011 (customs dry-etch / litho import pace, 0.91, 0.63-1.74)",
    "Range covering the customs readings", "Kept; not read under the default (import_rate own)."),
"litho.N_W0@smic": ("CTS", "cts_as_one_of_several", "4", "7", "27", "SMIC Shanghai 25/31/36 ArFi (CTS Table 30, on SemiAnalysis and a forum ledger)",
    "PX2-S-001 (15,000 wpm FinFET installed end-2020, A); PX2-S-002 (SMSC 6,000 -> 35,000 wpm target, A); PX2-S-003",
    "Scanners = FinFET wafers a month x immersion exposures a wafer (32-45 at 7nm DUV) / (effective 100-200 wph against the NXT:1980i nominal 275, x 720 h x 0.8; not claimed: ASML's page carries the figure only in a script block): 2.8-7.8 per 10k wpm; 15k wpm (end-2020) to 35k (target)",
    "Kept 4|9|16: inside our bracket 4-27 (central ~7 at 15k wpm and 4.5 per 10k). The exposure count and effective throughput are engineering judgements, so CTS / SemiAnalysis remain one input."),
"litho.M0@smic": ("CTS", "cts_as_one_of_several", "0.4", "1.2", "3", "B20 (0.4|0.9|2.5 new + 0|0.6|2.5 diverted)", "PX2-S-001, PX2-S-002; PT-P-106/107 (SemiAnalysis, C)",
    "Growth of SMIC's 7nm-class capacity 2022Q4-2026Q2 (SemiAnalysis's 45k wpm end-2025, C; SMIC does not disclose it) x 2.8-7.8 tools per 10k wpm, over 14 quarters",
    "Kept 0.4|1.5|3.8: covers ours; SMIC's own filings stop at 2020 FinFET capacity."),
"etch.M0_rel@smic": ("CTS", "cts_only_no_primary_found", "", "", "", "B20-004 (0.8|2|5)", "B20-004-c1 (C)", "CTS scenario (B20)",
    "Kept; no SMIC-level primary. Country-level vendor data (AMAT / Lam China revenue roughly flat 2022-25 while ASML immersion units to China rose about 4x) do not support >1 for China as a whole; SMIC-specific (etch binding at SN1/SN2) rests on CTS / CSIS. Grade C."),
}
B = {  # param: (basis, cts_ifp_sets) (D-RS-PX2-04)
    "litho.N_W0": ("mixed", "low"), "litho.M0": ("mixed", "low"),
    **{f"litho_cn.vintage.{y}": ("mixed", "central") for y in (2016, 2019, 2020, 2021)},
    **{f"litho_cn.vintage.{y}": ("primary_derived", "none") for y in (2022, 2023, 2024, 2025, 2026)}, "litho.vintage.2026": ("primary_derived", "none"),
    "litho.tool_lever": ("primary_derived", "none"), "litho.light_src.lever_us": ("primary_derived", "none"), "litho.light_src.lever_jp": ("primary_derived", "none"),
    "litho.gen_spares.lever": ("primary_derived", "none"), "litho.A_start": ("mixed", "high"),
    **{k: ("own_judgement", "none") for k in ("litho.light_src.r", "litho.light_src.dom_end_yr", "litho.light_src.alpha", "litho.light_src.delta_q",
                                               "litho.stage_optics.delta_q", "litho.dom_jp_part.delta_q", "litho.stage_optics.r_keep", "litho.service_loss", "litho.covered_share")},
    "litho.covered_share.SA6691": ("cts_ifp_relay", "central"), "etch.covered_share.SA6691": ("mixed", "central"), "etch.headroom": ("mixed", "none"),
    "etch.M0_rel": ("primary_derived", "none"), "litho.N_W0@smic": ("cts_ifp_relay", "low;central;high"), "litho.M0@smic": ("cts_ifp_relay", "low;central;high"),
    "etch.M0_rel@smic": ("cts_ifp_relay", "low;central;high"),
}
# CTS cross-check (D-RS-PX2-04): CTS Table 37's province split (PX3-R-001..004, regraded C, cts_ifp_relay; research/PX2/fleet_derivation.csv rows
# xcheck_cts_*): own share and Chinese-owned imports at j = 0.85 (1.00-0.70). Moves and narrows nothing; widens nothing (the rows below cover it or carry no range).
X = {"litho.N_W0": "389 (365-422), inside 330-440", "litho.M0": "15.2 a quarter (9.5-23.0), inside 8-30",
     "litho_cn.vintage.2016": "40 (26-60) for 2010-18 (2015-18 shares 0.27 / 0.64 / 0.52 / 0.52)", "litho_cn.vintage.2019": "9.3 (share 0.60)",
     "litho_cn.vintage.2020": "15.4 (0.68)", "litho_cn.vintage.2021": "15.2 (0.77)",
     "litho_cn.vintage.2022": "17.0 (0.81, below the judgement 0.90-1.00 from 2022: the multinationals, Jiangsu chiefly, still took a fifth of 2022's value)",
     "litho_cn.vintage.2023": "54.2 (0.96)", "litho_cn.vintage.2024": "85.3 (0.945)", "litho_cn.vintage.2025": "91.9 (0.97)", "litho_cn.vintage.2026": "61.0 (0.968)"}
for k, v in X.items():
    t = R[k]
    R[k] = t[:8] + (t[8] + " CTS cross-check (D-RS-PX2-04; CTS Table 37's province split, PX3-R-001..004, C): Chinese-owned " + v + "; moves nothing.",)
# ---- D-RS-PX2-05 (Fable's check of PX2): reverts, widened bracket, labels -----------------------------------------------------------------
A26 = "PX2-A26-* (ASML 2026 quarterly press releases, A; net system sales breakdown slides, transcribed, B); PX2-FX-2026Q1..Q3 (ECB, A)"
R["litho.N_W0"] = ("CTS", "cts_as_one_of_several", "328", "377", "444", "343 (312-383) at 2026Q1, Chinese-owned (PT-CTS-101)", P + "; " + A26 + "; PX2-D-NW0-2; PX2-F-001, PX2-F-002",
    "Imports to China by year from primaries (2022-24 ASML units x Select Committee share; other years China's customs split at ASML's own prices, k = 1.011; 2026 at ASML's 2026 quarterly prices, Q4 at the Q1-Q3 pace) x a Chinese-owned share by period (judgement: before 2019 0.25 / 0.40 / 0.65, 2019-21 0.55 / 0.70 / 0.90, 2022 0.77 / 0.95 / 1.00, 2023-26 0.90 / 0.95 / 1.00; the pre-2019 high and the 2022 low widened to the CTS-relayed province cross-check, D-RS-PX2-05)",
    "330|390|440 -> 325|390|445: widened to our re-checked bracket 328|377|444 (D-RS-PX2-05; was 338|384|441). Central 390 = CTS's 343 at 2026Q1 + 47, kept (our 377 inside; the own share is a judgement, which cannot move a central). CTS sets the central; the ends are ours.")
R["litho.M0"] = ("CTS", "cts_as_one_of_several", "6.1", "13.9", "27.5", "11 (9-14) in 2026Q1; ~90/yr 2024-25", "PX2-D-2026Q1-P, PX2-D-2026Q2-P, PX2-D-2026Q3-P (covered); " + A26 + "; PX2-CU-NL-2026Q1..Q3; PX2-Q-001",
    "2026's quarters to China by the customs route at ASML's 2026 quarterly prices: 11.6, 8.2, 22.0 (mean 13.9), each +/-25%",
    "Kept 8|16|30. The derivation now covers our three quarters (covers_evidence) as well as CTS's 9-14. The central 16 is the 2026 trade pace x CTS's 0.84, not ours (our mean 13.9 at 2026 prices; 15.8 at 2025 prices was D-RS-PX2-03's basis): inside the quarters' error, so kept, and CTS sets it.")
R["litho_cn.vintage.2025"] = ("CTS", "cts_as_one_of_several", "70.9", "94.6", "118.2", "94 (78-114)", "PX2-D-2025-C2; PX2-CU-NL-2025-U/V; PX2-A-*-2025; PX2-FX-2025",
    "Customs route: k (V - N Pd)/(Pi - Pd), ASML's 2025 prices; to China; single-year method error +/-25%",
    "95 -> 94, reverted (D-RS-PX2-05, Fable FAIL 1): our 94.6 carries +/-25% (the route's yearly ratio to the Select Committee route was 1.44 / 0.85 / 1.06 in 2022-24), so a move of 1 is not supported; CTS's 94 is kept and ours is a cross-check that agrees.")
R["litho_cn.vintage.2026"] = ("CTS", "cts_as_one_of_several", "37.5", "55.7", "79.8", "58 = CTS's 2026Q1 11 + 47 (judgement)", "PX2-D-2026-FY2; " + A26 + "; PX2-CU-NL-2026Q1..Q3",
    "2026Q1-Q3 by the customs route at ASML's own 2026 quarterly prices (Pi USD 99.4 / 96.2 / 93.9m, Pd 14.4 / 16.2 / 13.5m): 11.6 + 8.2 + 22.0, Q4 at their mean; Q4 at min / max and +/-25% method error for the range",
    "63 -> 58, reverted (D-RS-PX2-05): with ASML's 2026 prices captured, ours is 55.7 (37-80), not 63 (which used 2025 prices); 58 is inside and a move of 2 inside that error is not supported. The price assumption is named: ASML's 2026 quarters.")
R["litho.vintage.2026"] = ("CTS", "independent", "28.8", "44.1", "65.3", "(none; 47 was 0.75 x 62/yr)", "PX2-D-2026Q2Q4-2; " + A26 + "; PX2-CU-NL-2026Q2..Q3",
    "2026Q2-Q4 to China by the customs route at ASML's 2026 prices, Q4 at the Q1-Q3 mean, +/-25%",
    "49 -> 47, reverted to the judgement (D-RS-PX2-05): ours at 2026 prices is 44.1 (29-65), 47 inside. Read only with model.foreign_fix off.")
R["litho.N_W0@smic"] = R["litho.N_W0@smic"][:1] + ("cts_only_no_primary_found",) + R["litho.N_W0@smic"][2:8] + (
    "Kept 4|9|16 (adopt_range of B20-001, CTS's scenario). Relabelled cts_only (D-RS-PX2-05, Fable FAIL 2): SMIC's own filings (PX2-S-001..003) bracket it (4-27) but do not determine it, so they are not put into the derivation.",)
R["litho.M0@smic"] = R["litho.M0@smic"][:1] + ("cts_only_no_primary_found",) + R["litho.M0@smic"][2:8] + (
    "Kept 0.4|1.5|3.8 (smic_inflow on B20-001..003, CTS's scenarios). Relabelled cts_only (D-RS-PX2-05): SMIC's filings stop at 2020 FinFET capacity and do not determine the inflow.",)
for k in ("litho_cn.vintage.2016", "litho_cn.vintage.2019", "litho_cn.vintage.2020", "litho_cn.vintage.2021", "litho_cn.vintage.2022",
          "litho_cn.vintage.2023", "litho_cn.vintage.2024", "litho_cn.vintage.2025", "litho_cn.vintage.2026"):
    t = R[k]
    R[k] = t[:8] + (t[8] + " Mixed convention (D-RS-PX2-05, corrected D-RS-PX2-06): 2016-21 and 2025 Chinese-owned (CTS), 2026 CTS's 11 + 47, only 2022-24 to China (upper bound; ~5% heavy against the other years, up to 30% in 2022); open item.",)
B.update({"litho.N_W0": ("mixed", "central"), "litho.M0": ("mixed", "central"), "litho_cn.vintage.2025": ("cts_ifp_relay", "central"),
          "litho_cn.vintage.2026": ("mixed", "central"), "litho.vintage.2026": ("own_judgement", "none"),
          "litho.covered_share": ("mixed", "central"), "litho.covered_share.SA6691": ("mixed", "central"), "etch.covered_share.SA6691": ("mixed", "central")})

# D-RS-PX2-06 (Fable's re-check): litho.vintage.2026's 47 is 0.75 x (trade pace x CTS's 0.84)
R["litho.vintage.2026"] = ("CTS", "cts_as_one_of_several") + R["litho.vintage.2026"][2:5] + ("47 = 0.75 x (2026 trade pace x CTS's 0.84)",) + R["litho.vintage.2026"][6:8] + (
    "49 -> 47, reverted to the judgement (D-RS-PX2-05): ours at 2026 prices is 44.1 (29-65), 47 inside. The 47 is 0.75 x (trade pace x CTS's 0.84), so CTS sets the central (D-RS-PX2-06). Read only with model.foreign_fix off.",)
B["litho.vintage.2026"] = ("mixed", "central")
# ---- D-RS-PX2-07 (adversary round, AC-03 / AC-04 / AC-11) ----------------------------------------------------------------------------
for k in ("litho_cn.vintage.2016", "litho_cn.vintage.2019", "litho_cn.vintage.2020", "litho_cn.vintage.2021", "litho_cn.vintage.2025", "litho_cn.vintage.2026"):
    t = R[k]
    R[k] = t[:1] + ("cts_only_no_primary_found",) + t[2:8] + (t[8] + " AC-03 (D-RS-PX2-07): the derivation reads CTS alone, so cts_only (as PX1's us_share / cn_sales); our customs-route figures are cross-checks that bracket it and enter no value.",)
    B[k] = ("mixed" if k.endswith("2026") else "cts_ifp_relay", "central")
for k, (v, c, pc) in {"litho_cn.vintage.2022": ("21", "17.0", "+24%"), "litho_cn.vintage.2023": ("56", "54.2", "+3%"), "litho_cn.vintage.2024": ("90", "85.3", "+5.5%")}.items():
    t = R[k]
    R[k] = t[:8] + (t[8] + f" AC-04 (D-RS-PX2-07): the units arithmetic is CTS-free (independent kept), but reading 'sold to the PRC' as Chinese-owned is CTS's inference (cts_ifp_sets 'interpretation'): {v} is {pc} heavy against the CTS-relayed Chinese-owned cross-check {c}.",)
    B[k] = (B[k][0], "interpretation")
t = R["litho.N_W0"]
R["litho.N_W0"] = t[:6] + (t[6].replace("PX2-D-NW0-2", "PX2-D-NW0-3 (C; supersedes PX2-D-NW0-2, AC-11)"),) + t[7:]
cols = ["param_id", "who", "status", "our_low", "our_central", "our_high", "cts_ifp_value", "old_low", "old_central", "old_high", "primary_evidence_ids", "method",
        "diff_and_why", "grade_before", "grade_after", "basis", "cts_ifp_sets"]
ids = [r["param_id"] for r in csv.DictReader(open(Path.home() / "match_comms/to_mini/CTS_IFP_DEPENDENT_ROWS.csv")) if r["param_id"].split(".")[0] in ("litho", "litho_cn", "etch")]
assert set(ids) == set(R) == set(B), (set(ids) ^ set(R), set(ids) ^ set(B))
out = ROOT / "validation/restructure/px/CTS_INDEPENDENCE_px2.csv"
out.parent.mkdir(parents=True, exist_ok=True)
# ---- later rounds (lane PX2b, D-RS-PX2-08..14): whole rows from research/PX2/indep_*.csv replace the rows above, the latest file last -----
OVR = {}
for f_ in sorted((ROOT / "research/PX2").glob("indep_*.csv")):
    for r_ in csv.DictReader(open(f_, newline="")):
        assert r_["param_id"] in R, (f_, r_["param_id"])
        OVR[r_["param_id"]] = [r_[c] for c in cols]
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    for p in ids:
        if p in OVR:
            w.writerow(OVR[p])
            continue
        who, st, lo, ce, hi, cts, ev, meth, why = R[p]
        o, n = old.get(p, ("", "", "")), new.get(p, ("", "", ""))
        if not (lo or ce or hi):
            lo, ce, hi = n
        w.writerow([p, who, st, lo, ce, hi, cts, *o, ev, meth, why, gold.get(p, ""), gnew.get(p, ""), *B[p]])
from collections import Counter
st = {p: (OVR[p][2], OVR[p][15], OVR[p][16]) if p in OVR else (R[p][1], B[p][0], B[p][1]) for p in ids}
print(Counter(v[0] for v in st.values())); print(Counter(v[1] for v in st.values())); print(Counter(v[2] for v in st.values()))
