"""Lane CONVOUT rounds 2-3 (D-RS-CONVOUT-02a, 02c, 02e): validation/restructure/convout/CONVOUT_SOURCES.csv gains an independence_group column
(main's ruling, 6 Dec: Epoch's Huawei volumes and SemiAnalysis are one group; Epoch Cambricon rests on Cambricon's filings), a
grade_ruling column (main's grading of Epoch rows), the rows ingested this round (CONVOUT-*, Q4-D-006-c1) and the rows the
second-model check found missing (CHECK_CONVOUT_FABLE.csv CV-U01: D1E-P-002, D1E-IFP-011, RT17-006). Counts are printed by code."""
import csv, re
csv.field_size_limit(10**9)
P = "validation/restructure/convout/CONVOUT_SOURCES.csv"
ev = {r["evidence_id"]: r for r in csv.DictReader(open("evidence/tables/evidence.csv"))}
rows = list(csv.DictReader(open(P)))
GROUP = {
    "ROUT-001": "IFP (Huawei HBM channels from Epoch/SemiAnalysis; 950PR to TrendForce)", "ROUT-002": "IFP", "ROUT-003": "IFP = Epoch chip types",
    "ROUT-005": "CTS (DUV report) via IFP", "ROUT-006": "IFP", "ROUT-007": "IFP", "ROUT-009": "Cambricon filings", "ROUT-010": "IFP (our projection)",
    "RAIU-G16": "CFR", "RVOL-031": "Epoch hub (Huawei: SemiAnalysis group; Cambricon: filings) + IDC", "Q4-D-006": "Epoch/SemiAnalysis (our derivation)",
    "Q4-1-035": "IDC", "Q4-1-005": "SemiAnalysis (Epoch Huawei)", "Q4-1-006": "SemiAnalysis (Epoch Huawei)", "Q4-1-038": "SemiAnalysis (Epoch Huawei)",
    "Q4-4-001": "Epoch chip types (unit)", "RHBM2-012": "SemiAnalysis (Epoch Huawei)", "EVK32-Q7-A-081": "Reuters (anonymous)", "Q4-1-034": "IDC",
    "Q4-1-007": "Cambricon filings", "PT-CTS-017": "CTS + TrendForce", "PT-CTS-016": "CTS + TrendForce", "D1E-CTS-024": "CTS + TrendForce",
    "D1E-CTS-025": "CTS", "D1E-IFP-010": "IFP + TrendForce", "RT20a-009": "Morgan Stanley", "RVOL-008": "SemiAnalysis (Epoch Huawei) / WSJ",
    "RT20b-014": "Reuters (anonymous)", "Q4-1-042": "IDC", "B9-016": "Epoch / Goldman", "D1E-CTS-009": "CTS + TrendForce", "RT20a-001": "SemiAnalysis",
    "CONVOUT-EPR-001": "SemiAnalysis (Epoch Huawei)", "CONVOUT-EPR-002": "SemiAnalysis (Epoch Huawei)", "CONVOUT-EPR-003": "SemiAnalysis (CXMT HBM path)",
    "CONVOUT-EHUB-001": "SemiAnalysis (Epoch Huawei)", "CONVOUT-EHUB-002": "Cambricon filings", "CONVOUT-EMETH-001": "Epoch method",
    "CONVOUT-EMETH-002": "Cambricon filings", "CONVOUT-KES-001": "US government", "CONVOUT-XU-001": "Huawei", "CONVOUT-XU-002": "Huawei",
    "CONVOUT-BBG-001": "Bloomberg (anonymous)", "CONVOUT-RTR-001": "Reuters (anonymous)", "CONVOUT-BRK-001": "broker channel notes",
    "CONVOUT-BRK-002": "broker channel notes", "CONVOUT-BRK-003": "broker channel notes", "Q4-D-006-c1": "SemiAnalysis (Epoch Huawei), our correction",
    "CONVOUT-D-002": "IFP + Epoch paths (our bridge)", "D1E-P-002": "SemiAnalysis (Epoch Huawei) + Cambricon filings", "D1E-IFP-011": "IFP + TrendForce",
    "RT17-006": "J.P. Morgan (relayed)"}
RULING = {i: "C (main 6 Dec: Epoch Huawei volumes)" for i in ["Q4-1-005", "Q4-1-006", "Q4-1-038", "RVOL-008", "CONVOUT-EPR-001", "CONVOUT-EPR-002",
          "CONVOUT-EPR-003", "CONVOUT-EHUB-001", "D1E-P-002"]}
RULING.update({"CONVOUT-EHUB-002": "B at best (main 6 Dec: Epoch Cambricon, ASP assumptions)", "Q4-1-007": "B at best (main 6 Dec)"})
NEW = [  # id, role, on_basis, basis_note, rests_on, conv
 ("CONVOUT-EPR-001", "round2", "context", "Huawei only, 2026 annual, H100e (dense 8-bit)", "Epoch (SemiAnalysis)", "Huawei 2026 0.22/q; 2026H2 0.2365/q with H1 actuals"),
 ("CONVOUT-EPR-002", "round2", "context", "Huawei 2026 units by memory type", "Epoch", "n/a"),
 ("CONVOUT-EPR-003", "round2", "context", "Huawei, domestic-HBM-only scenario, 2027 annual", "Epoch (SemiAnalysis CXMT path)", "0.4M/yr = 0.10/q in 2027 (a floor scenario)"),
 ("CONVOUT-EHUB-001", "round2", "context", "Huawei only, 2026H1 actual sales, H100e", "Epoch (SemiAnalysis)", "Q1 0.2024, Q2 0.2047 /q"),
 ("CONVOUT-EHUB-002", "round2", "context", "Cambricon only, 2026H1, H100e", "Epoch revenue model on Cambricon filings", "0.0124/q"),
 ("CONVOUT-EMETH-001", "round2", "context", "Epoch's method note on Commerce's 200k (2025)", "Epoch", "n/a"),
 ("CONVOUT-EMETH-002", "round2", "context", "Cambricon 2025 units (relay of the annual report)", "Cambricon annual report via Epoch", "n/a"),
 ("CONVOUT-KES-001", "round2", "context", "Huawei 2025 capacity, chips (US government)", "none", "<=200k chips in 2025 (<=0.04/q at 0.76): against Epoch ~800k; unresolved"),
 ("CONVOUT-XU-001", "round2", "context", "Timing: 950DT volume supply end-2026/early-2027", "none (Huawei)", "Q1 2027 not above trend"),
 ("CONVOUT-XU-002", "round2", "context", "950PR volume not yet large; supply-bound", "none (Huawei)", "n/a"),
 ("CONVOUT-BBG-001", "round2", "context", "Huawei 2026 plan, 910C units", "none", "600k x 0.76 = 0.11/q (910C only)"),
 ("CONVOUT-RTR-001", "round2", "context", "Huawei 2026 plan, 950PR units", "none", "750k x 0.505 = 0.09/q"),
 ("CONVOUT-BRK-001", "round2", "context", "Huawei 2026 shipments, 2027 plan, 960 timing (broker)", "none", "2026 0.76M H100e = 0.19/q; 2027 plan 3M"),
 ("CONVOUT-BRK-002", "round2", "context", "Huawei 2026 shipments, 2027 plan (broker)", "none", "n/a"),
 ("CONVOUT-BRK-003", "round2", "context", "Huawei 2026 expectation (Mar 2026)", "none", "n/a"),
 ("Q4-D-006-c1", "round2", "partial", "Same quantity and date; our corrected derivation (per unit 0.506)", "Epoch (SemiAnalysis)", "0.314"),
 ("CONVOUT-D-002", "round2", "partial", "Same quantity and date; our bridge from 2026 actuals (four paths)", "IFP; Epoch", "0.303 (0.271-0.343)"),
 ("D1E-P-002", "missing_round1", "context", "Huawei + Cambricon, 2026H1 sold, H100e (Epoch)", "Epoch", "431,900/2 = 0.216/q"),
 ("D1E-IFP-011", "missing_round1", "context", "IFP's +30% for other designers", "IFP + TrendForce", "n/a"),
 ("RT17-006", "missing_round1", "context", "Cambricon 2026 chips at SMIC (J.P. Morgan, relayed)", "none", "n/a"),
 ("D1E-IFP-002", "missing_round1", "partial", "Duplicate of ROUT-001 (IFP 2026, all designers, H100e)", "IFP", "as ROUT-001"),
 ("D1E-CTS-001", "missing_round1", "context", "Installed stock end-2026, Chinese-designed made in China, B300e", "CTS", "n/a (stock, installed basis)"),
 ("D1E-CTS-002", "missing_round1", "context", "Installed stock end-2026, Chinese-designed made abroad, B300e", "CTS", "n/a (stock)"),
 ("Q4-4-035", "missing_round1", "context", "Epoch Huawei units per quarter and H100e per unit, 2024Q1-2026Q2", "Epoch (SemiAnalysis)", "n/a (same rows as CONVOUT-EHUB-001)"),
 ("F2-D01", "missing_round1", "context", "600k H200 in quarters of 2027Q1 output: uses this row as denominator", "our derivation", "n/a (a dependant, not a source)"),
 ("ROUT-005-c1", "round2", "context", "CTS DUV report Table 45: 2027 lithography-bounded capacity, Baseline, P10/P50/P90 1/2/3M H100-eq (dense 16-bit); a scenario capacity, not a cap", "CTS (read directly)", "0.25 / 0.50 / 0.75 a quarter on average in 2027"),
]
CTS = {"ROUT-001": "IFP; TrendForce", "ROUT-002": "IFP; TrendForce", "D1E-IFP-011": "IFP; TrendForce", "CONVOUT-D-002": "IFP (paths 1-3)"}
CTS.update({"D1E-IFP-002": "IFP; TrendForce", "D1E-CTS-001": "CTS; TrendForce", "D1E-CTS-002": "CTS; TrendForce", "ROUT-005-c1": "CTS"})
# --- round 3 (D-RS-CONVOUT-02c) ------------------------------------------------------------------------------------------------
NEW += [
 ("Q4-D-006-c2", "round3", "partial", "Same quantity and date; Q4-D-006 restated (0.30|0.36|0.50), no error: the ~0.6 a unit is Q4's registered mix judgement (0.46|0.6|0.79, D); Epoch's 0.506 as context inside it", "Q4 judgements; Epoch (SemiAnalysis) units", "0.36 (0.31-0.34 at Epoch's per-unit, by unregistered choices)"),
 ("CONVOUT-D-002-c1", "round3", "partial", "Same quantity and date; our bridge from 2026 actuals, three paths (Q4-D-006-c1's path dropped)", "IFP; Epoch", "0.293 (0.271-0.343)"),
 ("CONVOUT-CTS-HBM-001", "round3", "context", "Imported HBM stacks for 2027 (15M, 7-26M), ~11x Epoch's observed rate: HBM stacks, not H100e of output", "CTS + TrendForce", "n/a: does not bound 8-bit output (CONVOUT-CTS-HBM-002/003)"),
 ("CONVOUT-CTS-HBM-002", "round3", "context", "Modelling statement: HBM does not limit production; it sets bandwidth and the HBM/non-HBM split, not FP8 compute", "CTS", "n/a (why the HBM note cannot hold the high at 0.50)"),
 ("CONVOUT-CTS-HBM-003", "round3", "context", "Modelling statement: an HBM shortage does not reduce the number of chips made", "CTS", "n/a"),
 ("CONVOUT-CTS-HBM-004", "round3", "context", "Sensitivity: imports near the early-2026 rate leave 81% of 2027 output without HBM; production ratio unchanged (17x)", "CTS + TrendForce", "n/a (output unchanged)"),
 ("CONVOUT-CTS-HBM-005", "round3", "context", "TrendForce's 2027 split: 25% (18-38%) of output without HBM", "CTS + TrendForce", "n/a"),
]
CTS.update({"CONVOUT-D-002-c1": "IFP (paths 1-2; path 3's growth rate)", "CONVOUT-CTS-HBM-001": "CTS; TrendForce", "CONVOUT-CTS-HBM-002": "CTS",
            "CONVOUT-CTS-HBM-003": "CTS", "CONVOUT-CTS-HBM-004": "CTS; TrendForce", "CONVOUT-CTS-HBM-005": "CTS; TrendForce"})
GROUP.update({"Q4-D-006-c2": "Q4 judgements on Epoch/SemiAnalysis units (our restatement)", "CONVOUT-D-002-c1": "IFP + Epoch paths (our bridge)",
              **{f"CONVOUT-CTS-HBM-00{k}": "CTS net assessment (TrendForce-based)" for k in range(1, 6)}})
# --- round 3 fixes (D-RS-CONVOUT-02e; Fable CV-R3-*) ------------------------------------------------------------------------------
NEW += [
 ("CONVOUT-CTS-MIC-001", "round3e", "context", "CTS's own Monte Carlo: chips made in China (A + B), 8-bit B300e INSTALLED at end-2027, 1.13M (780k-1.50M), 80% interval; a stock, not the 2027Q1 flow", "CTS + TrendForce", "via CONVOUT-D-003: high/median 1.327 on 0.497 = 0.660 (sets the high)"),
 ("CONVOUT-D-003", "round3e", "partial", "Same quantity and date; our conversion of PT-CTS-016/017 levels with CTS's made-in-China interval (one producer, C)", "CTS + TrendForce", "0.497 (0.343-0.660); sensitivities 0.593 (2026 held), 0.673 (per-year ratios)"),
 ("CONVOUT-CTS-HBM-002-c1", "round3e", "context", "As HBM-002, re-scoped: CTS's 2028-2030 wafer-capacity section (for 2027 CTS takes TrendForce as given)", "CTS", "n/a"),
 ("CONVOUT-CTS-HBM-004-c1", "round3e", "context", "As HBM-004, one contiguous Table G6 excerpt; the 17x is the END-2030 production ratio", "CTS + TrendForce", "n/a (output unchanged at end-2030)"),
]
CTS.update({"CONVOUT-CTS-MIC-001": "CTS; TrendForce", "CONVOUT-D-003": "CTS; TrendForce", "CONVOUT-CTS-HBM-002-c1": "CTS",
            "CONVOUT-CTS-HBM-004-c1": "CTS; TrendForce"})
GROUP.update({"CONVOUT-CTS-MIC-001": "CTS net assessment (TrendForce-based)", "CONVOUT-D-003": "CTS + TrendForce (our conversion)",
              "CONVOUT-CTS-HBM-002-c1": "CTS net assessment (TrendForce-based)", "CONVOUT-CTS-HBM-004-c1": "CTS net assessment (TrendForce-based)"})
have = {r["evidence_id"] for r in rows}
cols = [c for c in rows[0].keys() if c not in ("independence_group", "grade_ruling")]
for i, role, ob, bn, ro, conv in NEW:
    if i in have:
        continue
    r = ev[i]
    m = re.search(r"captures_2026-12-06/(\S+) \((manifest\w+\.csv)\), sha256 ([0-9a-f]{64})", r["notes"])
    e = re.search(r"evkit capture (C-[0-9a-f]{16})", r["notes"])
    k = re.search(r"Capture (C-[0-9a-f]{16}) \(evkit; payload sha256 ([0-9a-f]{64})\)", r["notes"])
    cap = (f"{m.group(1)}:{m.group(3)}:{m.group(2)}" if m else f"{k.group(1)}:{k.group(2)}:sha256_ok" if k
           else f"{e.group(1)} (evkit, see raw/manifests/captures.csv)" if e else "uncaptured (derivation or no capture row)")
    rows.append(dict(zip(cols, [i, role, r["grade"], r["source_title"][:120], r["as_of"], r["value"], r["low"], r["high"],
                                r["unit"] or r["unit_text"], r["quantity"][:200], ob, bn, ro, CTS.get(i, "no"), "no", conv, cap])))
CONV = {"PT-CTS-017": "2027 1.1M B300e = 2.78M H100e = 0.695/q avg; from 2026 0.282-0.284/q, log-linear to 2027Q1 = 0.495-0.497 (CTS x1.15..1.7: 0.42-0.63; TrendForce's own 2027 Huawei+Cambricon 820k (480k-1.08M) B300e x 1.35: 0.36-0.59; on CTS's made-in-China 2026 base (307,768 B300e, 31% made abroad): 0.43). Above CTS's DUV Baseline P50 (2M, ROUT-005-c1), inside its P90 (3M); CTS notes it needs ~15M imported HBM stacks, ~11x Epoch's observed rate",
        "RAIU-G16": "CFR median 2M x 0.505 + IFP's 0.4M others = 1.41M in 2027 (0.3525/q avg); at 2027Q1: 0.295 on CFR's own 2026 path, 0.308 on IFP's 2026 base (CV-F02; round 1's ~0.32 corrected); high 4M -> 0.605/q avg",
        "Q4-D-006": "not a producer (the row's own earlier derivation, CV-F03); as written 0.34 at 2026H2 'rising'; corrected in Q4-D-006-c1"}
GROUP.update({"D1E-IFP-002": "IFP", "D1E-CTS-001": "CTS + TrendForce", "D1E-CTS-002": "CTS + TrendForce", "Q4-4-035": "SemiAnalysis (Epoch Huawei)",
              "F2-D01": "our derivation (dependant)", "ROUT-005-c1": "CTS (DUV report)"})
RULING.update({"RT20a-001": "C (main 6 Dec, round 2: SemiAnalysis + Epoch-Huawei one source group; the stale 2026 ~0.25-0.3M 910C, about 0.06M H100e a quarter, is one chip type, Huawei only, 2025 vintage: not on the row basis, does not widen the low; STG-SEMI-* rows to be cited once lane stgingest ingests them)", "Q4-4-035": "C (main 6 Dec: Epoch Huawei volumes)"})
for r in rows:
    if r["evidence_id"] in CONV:
        r["converted_to_2027Q1_mh100e_q"] = CONV[r["evidence_id"]]
    if r["evidence_id"] == "ROUT-005":
        r["converted_to_2027Q1_mh100e_q"] = "superseded by ROUT-005-c1: 2M is the P50 (1-3M) of a lithography-bounded capacity under present allocation, dense 16-bit H100-eq; not a cap"
# round 3: superseded rows, the withdrawn census reading, Fable's U01/U02 caveats, the U03 title (D-RS-CONVOUT-02c)
R3 = {
 "Q4-D-006-c1": ("converted_to_2027Q1_mh100e_q", "SUPERSEDED by Q4-D-006-c2 (D-RS-CONVOUT-02c): its 'arithmetic error' reading is withdrawn; the 0.6 a unit was Q4's registered judgement (CV-R2-F01); 0.314 rested on an unregistered x 0.36/0.34 (CV-R2-F03)"),
 "CONVOUT-D-002": ("converted_to_2027Q1_mh100e_q", "SUPERSEDED by CONVOUT-D-002-c1 (path 4, Q4-D-006-c1's chain, dropped): 0.293 (0.271-0.343)"),
 "Q4-D-006": ("converted_to_2027Q1_mh100e_q", "not a producer (the row's own earlier derivation, CV-F03); as written 0.34 at 2026H2 'rising' to 0.36; its ~0.6 a unit is Q4's registered mix judgement (vintage_stock.csv line 19, 0.46|0.6|0.79, D), not an error; restated in Q4-D-006-c2"),
}
CAVEAT = {
 "CONVOUT-EPR-001": "CAVEAT CV-R2-U01 (unverified): Epoch computes the 880,000 from TPP, not shown to be dense 8-bit / 1,979 (910C 0.808 on TPP vs 0.760; the hub's 910C rows 0.788 a unit); Epoch's stated channels give 824k (8-bit) or 845k (TPP), 870k / 892k scaled to 1.5M; 880,000 and 1.5M are 2-s.f. roundings; the 2026H2 figure is a September forecast minus October actuals, not a measure. ",
 "CONVOUT-EHUB-001": "CAVEAT CV-R2-U01: the hub's 910C rows are 0.788 H100e a unit (202,416 / 256,783), not 0.760. ",
 "ROUT-005-c1": "CAVEAT CV-R2-U02 (unverified): the dense 16-bit vs dense 8-bit difference 'under 10%' holds for the 910C (0.809 vs 0.760, +6.4%); for the 950 it assumes FP16 = half FP8 (Epoch's table leaves the 950's 16-bit field blank; not shown from a capture); the quote is whitespace-normalised ('1/1/2' where the PDF text has '1 / 1 / 2'), numbers identical. ",
}
for r in rows:
    if r["evidence_id"] in R3:
        r[R3[r["evidence_id"]][0]] = R3[r["evidence_id"]][1]
    if r["evidence_id"] in CAVEAT and not r["basis_note"].startswith("CAVEAT"):
        r["basis_note"] = CAVEAT[r["evidence_id"]] + r["basis_note"]
    if r["evidence_id"].startswith("CONVOUT-EMETH"):
        r["source"] = "Epoch AI, Data on AI chip sales: documentation, Methodology page (S-6789fa2cfa; title corrected, source_corrections.csv, CV-R2-U03)"
# round 3 fixes (D-RS-CONVOUT-02e): ids now cited (CV-R3-F02), superseded HBM rows, CFR at 2027Q1 (CV-R3-F01)
for r in rows:
    if r["evidence_id"] in ("PT-CTS-016", "PT-CTS-017", "D1E-CTS-025"):
        r["role"] = "cited"
    if r["evidence_id"] == "CONVOUT-CTS-HBM-002":
        r["converted_to_2027Q1_mh100e_q"] = "SUPERSEDED by CONVOUT-CTS-HBM-002-c1 (as_of 2028-2030; CV-R3-U01)"
    if r["evidence_id"] == "CONVOUT-CTS-HBM-004":
        r["converted_to_2027Q1_mh100e_q"] = "SUPERSEDED by CONVOUT-CTS-HBM-004-c1 (contiguous Table G6 quote; 17x is end-2030; CV-R3-U01)"
    if r["evidence_id"] == "RAIU-G16" and "inside 0.50" not in r["converted_to_2027Q1_mh100e_q"]:
        r["converted_to_2027Q1_mh100e_q"] += "; the high 0.605 is a 2027 AVERAGE: at 2027Q1 by the same conversion 0.41-0.43, inside 0.50, so it does not carry the widening (CV-R3-F01)"
    if r["evidence_id"] == "PT-CTS-017" and "sets the high" not in r["converted_to_2027Q1_mh100e_q"]:
        r["converted_to_2027Q1_mh100e_q"] += "; with CTS's own made-in-China interval (CONVOUT-D-003) 0.343-0.660: the high 0.66 is set here (D-RS-CONVOUT-02e)"
for r in rows:
    r["independence_group"] = GROUP.get(r["evidence_id"], "")
    r["grade_ruling"] = RULING.get(r["evidence_id"], "")
    assert r["independence_group"], r["evidence_id"]
w = csv.DictWriter(open(P, "w", newline=""), cols + ["independence_group", "grade_ruling"], lineterminator="\n")
w.writeheader(); w.writerows(rows)
cap = sum(1 for r in rows if not r["capture"].startswith("uncaptured"))
print(f"{len(rows)} rows; captured {cap}; uncaptured {len(rows) - cap}; groups {len({r['independence_group'] for r in rows})}")
