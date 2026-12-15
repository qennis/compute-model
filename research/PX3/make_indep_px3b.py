"""Lane PX3b (D-RS-PX3b-02/-03): writes research/PX3/indep_x_px3b.csv, the five rows re-examined in round 2 (read last by
make_independence.py, so these rows replace the earlier ones). Values and grades are unchanged; reasons are prepended to the
earlier ones. Run from the repository root."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
import io, subprocess
old = pd.read_csv(io.StringIO(subprocess.run(["git", "show", "3ca1e868:validation/restructure/px/CTS_INDEPENDENCE_px3.csv"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)).set_index("param_id")
NAT = ("CTS's footnotes traced (DUVi report, Tables 24-40, notes 137-144, refs [229]-[249]). CTS's by-fab allocation (Tables 29-33) "
       "rests on: Jiufu Technology's scanner-foundation presentation (an anonymous Scribd upload, ref [234]/[249]; its page images "
       "could not be captured here, so CTS's Table 40 stays the only reading of it), SemiAnalysis (Sep 2023), Sino Defence Forum "
       "ledgers, Sigmaintell, Zhihu, and GACC province imports (CTS's relay). CTS's national 2021-24 flows (its Table 38, by model, "
       "16 / 21 / 57 / 90) are its reading of the House Select Committee's Table 7, a by-model stacked chart of ASML immersion units "
       "'to China' (printed p. 29; measured 16.0 / 21.0 / 53.9 / 90.0, PT-P-118, B; PX3-R-118, B). Our own arithmetic check on the "
       "2022-24 totals, independent of CTS's chart reading: the Committee's Table 8 shares (26 / 45 / 70%, PX3-R-119..121, A) x ASML's "
       "20-F units (81 / 125 / 129, PX3-R-104..106, A) = 21.06 / 56.25 / 90.30 (PX3-R-122..124, B), agreeing within the shares' "
       "rounding, not exactly (2023: 55.6-56.9 against the chart's ~54 and CTS's 57). That is national; no filing, customs table or "
       "government record we could reach gives scanners, scanner imports or lithography capex by fab. ")

R = {}
R["fleet.logic.ai_fab_share"] = dict(
    status="cts_only_no_primary_found", basis="cts_ifp_relay", cts_ifp_sets="low;central;high",
    ids="PX3-R-118;PT-P-118;PX3-R-119;PX3-R-120;PX3-R-121;PX3-R-104;PX3-R-105;PX3-R-106;PX3-R-122;PX3-R-123;PX3-R-124;PX3-R-001;PX3-R-002;PX3-R-003;PX3-R-004",
    why="D-RS-PX3b-02 / -04 (round 2): " + NAT + "The share of China's fleet at AI fabs is CTS's by-fab model output (343 total; SMIC "
        "Shanghai 31, CXMT 42, Guangdong 6 and other allocations). Values 0.18|0.33|0.53 and grade C kept; still cts_only. Open: a "
        "fab-level scanner count from a primary (an environmental-impact assessment listing scanners, a company filing, or a GACC "
        "query by consignee province).")
R["fleet.logic.ai_inflow_share"] = dict(
    status="cts_only_no_primary_found", basis="cts_ifp_relay", cts_ifp_sets="low;central;high",
    ids="PX3-R-118;PT-P-118;PX3-R-119;PX3-R-120;PX3-R-121;PX3-R-104;PX3-R-105;PX3-R-106;PX3-R-122;PX3-R-123;PX3-R-124;Q3-I-108-c1;Q3-I-040",
    why="D-RS-PX3b-02 / -04 (round 2): " + NAT + "B20-011's 30 / 22 / 11% are CTS's by-fab allocation of those national flows; the "
        "national flow (Table 7, checked by our Table 8 arithmetic, PX3-R-122..124) fixes the denominator for 2022-24 only, not the AI fabs' part of it. "
        "Q3-I-108-c1 (filings over customs, inputs A) stays an upper-bound check. Values 0.11|0.22|0.35 and grade C kept; still "
        "cts_only.")
R["fleet.logic.ai_hbm_share"] = dict(
    status="cts_only_no_primary_found", basis="cts_ifp_relay", cts_ifp_sets="low;central;high",
    ids="PX3-R-115;PX3-R-116;PX3-R-117;RHFE-005",
    why="D-RS-PX3b-02 / -04 (round 2): CTS's CXMT count (Table 29: 29 / 42 / 53) rests on Jiufu's foundation list (ref [234], not "
        "capturable here) with a capex cross-check on CXMT's prospectus; SMIC Shanghai's (25 / 31 / 36) on SemiAnalysis and forum "
        "ledgers. Primaries read: CXMT's prospectus, machinery RMB 203.0bn gross / 159.2bn net at 30 Jun 2025 (PX3-R-115, A); SMIC's "
        "notice on SMIC South, net assets RMB 57.5bn at 30 Sep 2025 (PX3-R-116, A). Capital weight CXMT / (CXMT + SMIC South) 0.73-0.78 "
        "(PX3-R-117, C): money, not scanners; the two sides differ in date (30 Jun vs 30 Sep 2025) and kind (machinery book value vs "
        "equity); SMIC South's machinery is not disclosed (net assets stand in), and SMIC's other advanced "
        "lines and the Huawei-linked fabs, which lower the share, are left out. It says CXMT is the larger capital pool, consistent "
        "with a share near or above the central; it is not a reading of the row (a different quantity), so it neither moves nor "
        "widens it. No filing gives scanners by fab (CXMT's prospectus gives no wafer capacity or tool count). Values 0.3|0.5|0.65 and "
        "grade C kept; still cts_only. Eligible under the amended rule's branch (b) (ELIGIBILITY_SNAPSHOT: b, C -> D with Q3-P04 "
        "as D); not applied here.")
R["allyfold.JP.follow_relief_service"] = dict(
    status="independent", basis="own_judgement", cts_ifp_sets="none",
    ids="PX3-R-111;PX3-R-112;PX3-R-113;PX3-R-114;W2-156;W2-157;W2-158",
    why="D-RS-PX3b-03 (round 2): MODEL CONSTRUCT, NO OBSERVABLE. The row is the share of Japan's servicing cut that Japan gives "
        "back when the US folds: a political response that has not happened, so nothing measures it. It is our judgement (B19-008), "
        "grade C at best. CTS gives no figure: B19-008's citation (CTS pp. 51-52) holds Box 1 and section 9, nothing on Japanese "
        "servicing, so CTS sets no end; status cts_only_no_primary_found -> independent (of CTS; D-RS-PX3-01 item 4: "
        "cts_only means the figure is CTS's), basis own_judgement. The premise is now read against a capture: METI's Q&A (Wayback "
        "copy C-e6ea09e4f64a5d80; METI's own server 403, unblock tier 502): A35 / A36 the minimum technology for installation, "
        "operation, maintenance and repair needs no licence (also when the provider is not the exporter), but performance-improving "
        "technology and repair technology equivalent to design / manufacturing technology may need one; A38 object-code programs "
        "without source code need none; A40 repair without function upgrade needs none (PX3-R-111..114, A). So Japan's servicing "
        "control is narrow today; the row's share applies to a cut the scenario imposes. Tokyo Electron's FY2026 statements give "
        "China revenue, not servicing terms; no Nikon / Canon statement on China servicing was found. Values 0.2|0.6|1 and grade C "
        "kept.")
R["econ.cn.cn_owned_share"] = dict(
    status="cts_only_no_primary_found", basis="cts_ifp_relay", cts_ifp_sets="low;central",
    ids="PX3-R-118;PT-P-118;PX3-R-119;PX3-R-120;PX3-R-121;PX3-R-104;PX3-R-105;PX3-R-106;PX3-R-122;PX3-R-123;PX3-R-124;PX3-R-110;PX3-R-005;PX3-R-006;PX3-R-012",
    why="D-RS-PX3b-02 / -04 (round 2): CTS's 343 of 396 = its customs model for 2012-20 and 2025-26 plus its reading of the Select "
        "Committee's Table 7 chart for 2021-24 (its Table 38, 16 / 21 / 57 / 90), taken as Chinese-owned (CTS note 144: 'The data "
        "appears to exclude DUVi sales to multinational fabs in China'), less its province-based multinational estimate (42 / 52 / "
        "67). Read now: Table 7 says 'to China' (PX3-R-118; measured 16.0 / 21.0 / 53.9 / 90.0, PT-P-118) and Table 8 'Sales to the "
        "PRC', its note 113 'sales specific to China' (PX3-R-119..121); our arithmetic check, Table 8 x ASML's 20-F units, gives "
        "21.06 / 56.25 / 90.30 (PX3-R-122..124, B), agreeing with the chart's totals within rounding. Neither table says foreign-owned "
        "fabs are excluded: that is CTS's inference, not the report's words. If they are included, CTS's own customs model puts "
        "foreign-owned purchases in 2022-24 at about 2-7 tools, giving 0.848 / 0.855 / 0.861 (PX3-R-110, C): inside the row. The "
        "multinational stock (52) is still CTS's province subtraction; no primary counts scanners at Samsung Xi'an, SK hynix Wuxi / "
        "Dalian or TSMC Nanjing. "
        "Values 0.75|0.86|0.94 and grade C kept; still cts_only.")

rows = []
for p, d in R.items():
    o = old.loc[p]
    rows.append(dict(param_id=p, who=o.who, status=d["status"], our_low=o.our_low, our_central=o.our_central, our_high=o.our_high,
                     cts_ifp_value=o.cts_ifp_value, old_low=o.our_low, old_central=o.our_central, old_high=o.our_high,
                     primary_evidence_ids=d["ids"], method=o.method,
                     diff_and_why=d["why"] + " Earlier reason (" + o.status + "): " + str(o.diff_and_why),
                     grade_before=o.grade_after, grade_after=o.grade_after, basis=d["basis"], cts_ifp_sets=d["cts_ifp_sets"]))
pd.DataFrame(rows).to_csv(ROOT / "research/PX3/indep_x_px3b.csv", index=False)
print(pd.DataFrame(rows)[["param_id", "status", "our_low", "our_central", "our_high", "grade_after"]].to_string())
