"""Writes research/PT/trace.csv (lane PT, D-RS-PT-01 item 6): one row per inventory row of research/D1E/cts_inventory.csv marked open
(102 rows that feed a parameter other than the China split), with what CTS cites for the figure, the primary rows that now carry it,
CTS's judgement rows, the status (traced / partly / untraced / context only) and why, and the parameter change.

The inventory is research/D1E/cts_inventory.csv (merged from restructure/integration, D-RS-PT-04); the tracing is TRACE below,
keyed by evidence id. Rows not in TRACE are written with status "untraced (not reached)".
Run from the repository root: python research/PT/make_trace.py
"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INV = ROOT / "research" / "D1E" / "cts_inventory.csv"   # on this branch since the merge of restructure/integration (D-RS-PT-04)
COLS = ["evidence_id", "grade", "feeds", "cts_document", "cts_location", "cts_cites", "primary_rows", "cts_judgement_rows", "status", "why",
        "parameter_change", "decision"]
CTSC = "CTS compute net assessment (techstatecraft.org/compute)"
CTSD = "CTS DUVi report (techstatecraft.org/duv; sourcing/CTS_DUV_2026.pdf)"
TF = ("TrendForce AI accelerator shipment data, Oct 2026 edition (purchased by CTS)", "paywalled: TrendForce not inspected (no sign-in); "
      "relay graded C; Epoch's chip-sales data (B, independent of TrendForce) as the check")
TRACE: dict[str, dict] = {}


def t(ids, **kw):
    for i in ids.split():
        TRACE[i] = kw


# --- West core and west.gate0 (D-RS-PT-02) ------------------------------------------------------------------------------------------
t("USC1-CTS-011 USC1-CTS-012 USC1-CTS-013", cts_document=CTSC, cts_location="Appendix A, Table A38", cts_cites=TF[0],
  primary_rows="PT-P-004, PT-P-005, PT-P-006 (Epoch, B); PT-P-003 (Epoch, B)",
  cts_judgement_rows="PT-CTS-002..005 (TrendForce via CTS, C); PT-CTS-012..015 (TrendForce x CTS's 1.35, C)", status="partly",
  why=TF[1] + "; Epoch / TrendForce 0.87 (2023), 0.88 (2024), 0.82 (2025), inside the band",
  parameter_change="west_core.sales.<y>, cn_sales.<y>: values unchanged, evidence re-pointed to the relays, B -> C", decision="D-RS-PT-02")
t("USC1-CTS-014", cts_document=CTSC, cts_location="Appendix A, Table A38 (2026 forecast)", cts_cites=TF[0],
  primary_rows="PT-P-007 (Epoch Jan-Sep 2026, B)", cts_judgement_rows="PT-CTS-006 (C), PT-CTS-016 (C)", status="partly",
  why=TF[1] + "; Epoch's Jan-Sep 2026 at CTS's 65% by September = 0.66 of TrendForce, below the old band",
  parameter_change="west_core.sales.2026, cn_sales.2026: unchanged, B -> C; west_core.sales_scale widened in D-RS-PT-02, reverted to "
  "0.6875 | 1 | 1.3125 in D-RS-PT-04 (the comparison not like for like; sensitivity 0.605-0.77 in the reason)", decision="D-RS-PT-02; D-RS-PT-04")
t("USC1-CTS-015", cts_document=CTSC, cts_location="Appendix A, Table A38 (2027 forecast); Appendix G", cts_cites=TF[0] + " (2027 forecast)",
  primary_rows="none (no independent 2027 series)", cts_judgement_rows="PT-CTS-007 (C), PT-CTS-017 (C)", status="partly", why=TF[1],
  parameter_change="west_core.sales.2027, cn_sales.2027: unchanged, B -> C; ship_growth_yr unchanged", decision="D-RS-PT-02")
t("USC1-CTS-018", cts_document=CTSC, cts_location="Appendix A, B300e conventions", cts_cites="NVIDIA specifications (B300 5,000 FP8 TFLOP/s)",
  primary_rows="PT-P-001 (NVIDIA GB300 NVL72 specs, A); PT-P-002 (NVIDIA H100 specs, A); PT-P-003 (Epoch, B)", cts_judgement_rows="",
  status="partly", why="NVIDIA gives FP8 with sparsity for both chips; the ratio 2.52653 equals the dense ratio only if the B300's dense FP8 "
  "is 5,000 TFLOP/s, CTS's statement (NVIDIA's FP4 line shows a 1.33x sparsity gain for the B300); Epoch's figure is the same arithmetic",
  parameter_change="west_core.h100e_per_b300e 2.5 -> 2.52653; grade C (rests on CTS's dense figure)", decision="D-RS-PT-02; D-RS-PT-04")
t("USC1-CTS-019", cts_document=CTSC, cts_location="Appendix A, installation lag", cts_cites="Epoch's quarterly chip-sales data; Epoch AI Chip Owners lag",
  primary_rows="PT-P-008..010 (Epoch Jan-Sep shares, B); PT-P-011 (Epoch AI Chip Owners, B)", cts_judgement_rows="", status="traced",
  why="Epoch's Jan-Sep shares 0.586 / 0.626 / 0.676 reproduce CTS's 59 / 62 / 68%", parameter_change="west_core.install_lag_q unchanged",
  decision="D-RS-PT-02")
t("USC1-CTS-020", cts_document=CTSC, cts_location="Appendix A, Monte Carlo", cts_cites="none (CTS's judgement)",
  primary_rows="PT-P-004..007 (Epoch / TrendForce check, B)", cts_judgement_rows="PT-CTS-020 (C)", status="traced (a judgement)",
  why="CTS's own band; checked against Epoch", parameter_change="west_core.sales_scale: widened in D-RS-PT-02, reverted in D-RS-PT-04 "
  "(0.6875 | 1 | 1.3125); B -> C", decision="D-RS-PT-02; D-RS-PT-04")
t("USC1-CTS-002", cts_document=CTSC, cts_location="Appendix A, Table A1", cts_cites="CTS's own model (TrendForce supply allocated by AI MW added)",
  primary_rows="PT-P-012, PT-P-013 (Epoch chip imports, B; check)", cts_judgement_rows="", status="CTS model output (graded C, checked)",
  why="a model output, as D1e kept them; Epoch's customs arrivals 0.720 (to 2026Q2), 0.777 (H1 2026) inside 0.59-0.85",
  parameter_change="west_core.us_share unchanged; west_core.allies_share unchanged (Epoch allies 0.113, PT-P-019)", decision="D-RS-PT-02")
t("USC1-CTS-022 USC1-CTS-024 USC1-CTS-027 USC1-CTS-028 USC1-CTS-029", cts_document=CTSC, cts_location="Appendix A, Tables A29-A32; US section",
  cts_cites="FERC 2025 State of the Markets (2023-24 additions); SemiAnalysis Datacenter Industry Model (2025-26); SemiAnalysis Mar 2024 (AI share)",
  primary_rows="PT-P-014 (FERC, A); PT-P-015 (SemiAnalysis, B); PT-P-016 (SemiAnalysis Mar 2024, B)", cts_judgement_rows="PT-CTS-021 (C)",
  status="partly", why="FERC's yearly additions are chart bars (Figure 5), not in the text; SemiAnalysis's 2026 total and its US AI shares are in "
  "the paid model / subscriber part (not inspected); CTS's AI shares are its judgement", parameter_change="west_core.gw0.us unchanged (B -> C)",
  decision="D-RS-PT-02")
t("USC1-CTS-026", cts_document=CTSC, cts_location="Appendix A, Table A29", cts_cites="SemiAnalysis Mar 2024 projections (about 80% AI)",
  primary_rows="PT-P-016 (B; world: 90% of growth AI)", cts_judgement_rows="PT-CTS-021 (C)", status="partly",
  why="the US projections are in SemiAnalysis's subscriber part (paywalled)", parameter_change="west.gate0 unchanged", decision="D-RS-PT-02")
t("USC1-CTS-030", cts_document=CTSC, cts_location="Appendix G, sidenote 116", cts_cites="SemiAnalysis's 2027-28 forecasts (51.2 GW ex-China, 38 GW US)",
  primary_rows="PT-P-015, PT-P-017 (SemiAnalysis, B)", cts_judgement_rows="PT-CTS-022 (C)", status="partly",
  why="the regional additions behind 73-78% (2028) are in SemiAnalysis's charts and paid model",
  parameter_change="west_core.us_flow_ratio.2027/2028 unchanged (B -> C); west.gate0 unchanged", decision="D-RS-PT-02")
t("USC1-CTS-031 USC1-CTS-032", cts_document=CTSC, cts_location="Appendix G, sidenote 117", cts_cites="CTS DUVi report Tables 17-18 (dies per wafer, yield); die areas",
  primary_rows="PT-P-018 (Epoch R200 = 3.50 B300e, B)", cts_judgement_rows="PT-CTS-030 (C)", status="traced (a computation)",
  why="CTS's own computation; die areas 'about 800 mm²' not sourced in the text",
  parameter_change="west_core.b300e_per_wafer.n4/n3, n3_eff, n3_share unchanged (B -> C for the wafer rows)", decision="D-RS-PT-02")


# --- DUVi report: imports, stock, fab allocation, servicing rule, light source (D-RS-PT-03) ----------------------------------------
D3 = "D-RS-PT-03"
SCT = "House Select Committee, Selling the Forges of the Future (2025), Tables 7-8"
ASMLD = "ASML annual reports (ArFi units; sales by region)"
t("B14-013-q1 B14-015-q1", cts_document=CTSD, cts_location="Appendix E, Table 25 (2022, 2024)", cts_cites=SCT + "; " + ASMLD,
  primary_rows="PT-P-109 / PT-P-112 (ASML ArFi units 81 / 129, A) x PT-P-110 / PT-P-102 (PRC unit share 26% / 70%, A); PT-P-101 (A)",
  cts_judgement_rows="", status="traced (upper bound)", why="ASML units x the Select Committee's PRC share = 21.1 / 90.3, CTS's 21 / 90; "
  "'to China' includes multinational fabs, so for Chinese-owned fabs these are upper readings (CTS's inference, note 144)",
  parameter_change="litho_cn.vintage.2022 / .2024: computed from the primaries, values unchanged (21, 90), grade C (capped: CTS's inference)",
  decision="D-RS-PT-03; D-RS-PT-04")
t("B14-014-q1 RS1-005 RS1-006", cts_document=CTSD, cts_location="Appendix E, Table 25 (2023); Section 5", cts_cites=SCT,
  primary_rows="PT-P-118 (Table 7 measured: FY2023 53.9, about 6 / 15 / 33; B); PT-P-111 x PT-P-112 = 56.25 (A)", cts_judgement_rows="",
  status="partly", why="Table 7 is an unlabelled chart; measured, FY2023 reads 53.9, not CTS's 57 (6 / 16 / 35); the computed route gives 56",
  parameter_change="litho_cn.vintage.2023 57 -> 56 (computed, A primaries; grade C, upper bound); ally.leakage.window_q unchanged (B -> C)",
  decision="D-RS-PT-03; D-RS-PT-04")
t("B14-012-q1", cts_document=CTSD, cts_location="Appendix E, Table 25 (2021)", cts_cites=SCT, primary_rows="PT-P-118 (Table 7 measured, FY2021 16.0; B)",
  cts_judgement_rows="", status="traced", why="chart only (no FY2021 share in Table 8)", parameter_change="litho_cn.vintage.2021 unchanged",
  decision=D3)
t("B14-009-q1 B14-010-q1 B14-011-q1 B14-016-q1 B14-017-q1 B17-023-q1 P2S-001-q1 B14-006-q1 P2S-002-q1", cts_document=CTSD,
  cts_location="Appendix E, Tables 24-25 and 'China's aggregate installed base'", cts_cites="CTS's Monte Carlo on " + ASMLD + ", China's "
  "province customs (GACC query portal), the Select Committee, multinational-fab estimates", primary_rows="PT-P-104, PT-P-105, PT-P-112 (ASML, A); "
  "PT-P-101/102/110/111 (A); the project's customs series TRADE-A3 (A)", cts_judgement_rows="PT-CTS-101 (C)", status="CTS model output (graded C, inputs traced)",
  why="the model step (pricing, province customs draws, multinational subtraction) is CTS's; GACC's province portal is a query interface, "
  "not captured; graded C as a CTS model output (D-RS-PT-04)", parameter_change="litho.M0, litho.N_W0, litho.covered_share, litho_cn.vintage.2016/2019/"
  "2020/2025/2026, litho.vintage.2026, ally.leak_floor_cb.NL: unchanged", decision=D3)
t("P2S-003-q1", cts_document=CTSD, cts_location="Section 5 (p. 40)", cts_cites=SCT + " (26% in 2022); ASML for 2024-26",
  primary_rows="PT-P-110 (26%, A), PT-P-111 (45%), PT-P-102 (70% FY2024)", cts_judgement_rows="PT-CTS-101 (C; 60-70% to 2026Q1)", status="partly",
  why="26% and 70% (FY2024) traced; 2025-26Q1 is CTS's extension", parameter_change="litho.M0 unchanged", decision=D3)
t("B14_fabs-001.1 B14_fabs-001.2 B20-001 B20-002 B20-003", cts_document=CTSD, cts_location="Appendix E, Table 24 / Table 30 (SMIC Shanghai)",
  cts_cites="SemiAnalysis 12 Sep 2023 (public part); SemiAnalysis's 60k WPM (paid); Sino Defence Forum ledger; Sigmaintell 2025",
  primary_rows="PT-P-106, PT-P-107 (SemiAnalysis public text, C: hearsay); PT-P-108 (forum, D)", cts_judgement_rows="", status="partly",
  why="no primary counts scanners by fab; 60k WPM is paid SemiAnalysis content; sigmamirror.com refused (TLS certificate); Zhihu note [237] "
  "returned 402 (paywall)", parameter_change="etch.headroom, litho.M0@smic, litho.N_W0@smic: unchanged", decision=D3)
t("B14_fabs-001.5 B14_fabs-002.1 B14_fabs-002.5-c1 B14_fabs-003.1 B14_fabs-003.5-c1 B14_fabs-007.1 B14_fabs-010.1 B14_fabs-011.1 "
  "B14_fabs-012.1 B14_fabs-013.1 B14_fabs-014.1 B14_fabs-016.1 B14_fabs-018.1 B14_fabs-019.1 B14_fabs-020.1 C4-P02",
  cts_document=CTSD, cts_location="Appendix E, Table 24 (by fab)", cts_cites="CTS's allocation of its own stock (forum ledgers, SemiAnalysis, "
  "Sigmaintell, Zhihu)", primary_rows="PT-P-106 (C), PT-P-108 (D)", cts_judgement_rows="PT-CTS-101 (C)", status="CTS model output (graded C)",
  why="CTS's allocation; no primary counts scanners by fab", parameter_change="litho.covered_share.SA6691, fleet.logic.ai_fab_share: unchanged",
  decision=D3)
t("B14-002-q1 B14-005-q1 C4-P01 C4-P03 RMGR-101 RMGR-102 RMGR-103", cts_document=CTSD, cts_location="Appendix F, AI allocation",
  cts_cites="SemiAnalysis (SMIC 60k WPM; paid), Epoch (Huawei volumes; CXMT 30k wafers, Epoch tracing it to SemiAnalysis), CXMT prospectus",
  primary_rows="PT-P-107 (SemiAnalysis public 2023, C); D1E-P-001/002 (Epoch, B); CXMT prospectus captured (C-733a484370f19861): no "
  "monthly wafer capacity in its text", cts_judgement_rows="PT-CTS-102 (C)", status="partly",
  why="the 5/10/20% is CTS's judgement on paid SemiAnalysis numbers", parameter_change="fleet.logic.ai_use_share, ai_fab_share: unchanged",
  decision=D3)
t("B17-057-q1", cts_document=CTSD, cts_location="p. 10, footnote 8; notes [99], [101], [133]", cts_cites="Netherlands, Regeling van 20 november 2025",
  primary_rows="PT-P-113 (Staatscourant 2025-38653, 3E806 / 3B801.f.6, A)", cts_judgement_rows="", status="traced",
  why="the 'minimum technical support' exception is not in the regulation's text (not traced)", parameter_change="litho.gen_spares.lever unchanged",
  decision=D3)
t("B17-050-n1", cts_document=CTSD, cts_location="p. 10, footnote 14", cts_cites="Cymer and Gigaphoton",
  primary_rows="PT-P-114 (ASML / Cymer page, A), PT-P-115 (Gigaphoton products, A)", cts_judgement_rows="", status="traced", why="",
  parameter_change="litho.light_src.lever_jp / lever_us unchanged", decision=D3)
t("P2S-021-q1", cts_document=CTSD, cts_location="Section 3, note [83]", cts_cites="Triolo, American Affairs, Feb 2026 (citing Open Source Securities, 2020)",
  primary_rows="PT-P-116 (Triolo, C)", cts_judgement_rows="", status="partly",
  why="Triolo cites a 2020 broker note (Open Source Securities), not publicly reachable", parameter_change="litho.light_src.*, stage_optics.delta_q, "
  "dom_jp_part.delta_q: unchanged", decision=D3)
t("B13b-001-c1 P2S-066-q1 B5-011 B13b_subsystems-015.2-c1", cts_document=CTSD, cts_location="p. 42, note [134]",
  cts_cites="Olcott, Financial Times, 19 Dec 2025", primary_rows="none", cts_judgement_rows="", status="untraced",
  why="FT paywalled (captured C-9e682967d7aa7636: 'Subscribe to unlock'; no sign-in); read through relays (Cryptopolitan, Tom's Hardware)",
  parameter_change="service.scanner.cover / cover_max, litho.stage_optics.r_keep, litho.service_loss: unchanged (judgements); P2S-066-q1 "
  "regraded B -> C (a relay of the paywalled article). OPEN: service.scanner.cover_max (VOI rank 16) and .cover (rank 74) need the FT "
  "article itself (a reader with FT access)", decision="D-RS-PT-03; D-RS-PT-04")

t("B18-001-c1", cts_document=CTSD, cts_location="pp. 10, 50, note [10]", cts_cites="Bloomberg, 21 May 2024", primary_rows="PT-P-117 (Bloomberg public "
  "header, C)", cts_judgement_rows="", status="partly", why="Bloomberg body for subscribers (no sign-in); the public text names EUV only",
  parameter_change="brick.possible unchanged", decision=D3)
CTXT = ("context only: the row's figure is the project's own judgement or arithmetic and no figure in it comes from CTS (CTS is cited for "
        "qualitative context); the row's own figure may still feed a derivation")
t("B13b-016-c1 B13b_subsystems-002.2-c1 B13b_subsystems-002.4-c1 B13b_subsystems-003.1-c1 B13b_subsystems-003.2-c1 B13b_subsystems-003.4 "
  "B13b_subsystems-004.1-c1 B13b_subsystems-004.2 B13b_subsystems-004.4-c1 B13b_subsystems-009.1-c1 B13b_subsystems-009.2-c1 "
  "B13b_subsystems-009.4-c1 B13b_subsystems-010.1-c1 B13b_subsystems-010.2-c1 B13b_subsystems-010.4-c1 B13b_subsystems-011.1-c1 "
  "B13b_subsystems-011.4-c1 B13b_subsystems-012.2-c1 B13b_subsystems-015.1-c1 B13b_subsystems-015.4-c1 B13b_subsystems-016.1-c1 "
  "B13b_subsystems-016.4-c1", cts_document=CTSD, cts_location="Section 3, notes 93-99 (subsystem challenges); p. 17", cts_cites="none (CTS's own "
  "engineering description; its note 31 is on HBM, not overlay)", primary_rows="", cts_judgement_rows="", status="context only",
  why=CTXT + "; the overlay budgets in B13b-016 come from ASML's NXT:1980Di page (read in block B13). Of the 27 context-only rows, 12 "
  "feed derivations with their own (project) figures: svc.scanner.bandwidth.recal (adopt_claim on -002.2), lens / stages / calibration "
  "drift_q and lens.recal (computed from -003.1, -004.1, -003.2, -004.2, -009.1, -015.1, -016.1), stages.recal (covers -009.2), and "
  "B19-008, B19-017, B5-001 (adopt_range)", parameter_change="svc.*: unchanged",
  decision=D3)
t("B19-008 B19-017 B5-001 P2S-020 Q2-2-042", cts_document=CTSD, cts_location="various", cts_cites="", primary_rows="", cts_judgement_rows="",
  status="context only", why=CTXT, parameter_change="unchanged", decision=D3)
t("B18-013 B18-015-c1 B20-004-c1 B20-011", cts_document=CTSD, cts_location="pp. 40, 54-55, 117-118; Table 25", cts_cites="CTS's scenarios "
  "and Table 25 (ASML, Select Committee)", primary_rows="PT-P-102, PT-P-104, PT-P-112 (A) for the 60-70% share and ASML's ArFi units",
  cts_judgement_rows="PT-CTS-101 (C)", status="partly", why="the project's arithmetic on CTS's table and scenarios; the table's 2022-24 "
  "years trace to A primaries, the scenario paths are CTS's", parameter_change="import.pullforward_share, surge.delivery_cap, etch.M0_rel, "
  "fleet.logic.ai_inflow_share: unchanged", decision=D3)
t("Q2-C-010", cts_document=CTSD, cts_location="Tables 18, 20, 21 (pp. 83-85)", cts_cites="CTS's engineering assumptions (exposures per wafer, "
  "dies per wafer for a 100 mm2 die, tool availability)", primary_rows="", cts_judgement_rows="", status="untraced (CTS's assumptions)",
  why="the table notes give CTS's own assumptions; ASML throughput specs not re-read in this lane", parameter_change="hbm.backend_headroom, "
  "realloc.mix.yield.hbm: unchanged (judgements with many other rows)", decision=D3)


def main() -> None:
    inv = INV.read_text()
    rows = [r for r in csv.DictReader(io.StringIO(inv)) if r["tracing"].startswith("open")]
    out = ROOT / "research" / "PT" / "trace.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            tr = TRACE.get(r["evidence_id"], dict(status="untraced (not reached)"))
            w.writerow({"evidence_id": r["evidence_id"], "grade": r["grade"], "feeds": r["feeds"], **{k: tr.get(k, "") for k in COLS[3:]}})
    n = sum(1 for r in rows if r["evidence_id"] in TRACE)
    print(f"{len(rows)} rows, {n} with a trace -> {out}")


if __name__ == "__main__":
    main()
