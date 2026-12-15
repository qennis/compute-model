"""Merge researcher candidates with verifier verdicts and add verifier/CTS/derivation claims -> ../claims.csv"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ["claim_id", "cand_id", "workstream", "node", "component", "subsystem", "quantity", "value", "low", "high",
        "unit", "uncertainty_type", "source_title", "url", "date", "page_or_figure", "quote", "source_type",
        "provenance", "grade", "depends_on", "derivation", "verifier_status", "verifier_notes"]

cands = {}
for k in (1, 2, 3):
    for line in open(os.path.join(HERE, f"r{k}_candidates.jsonl")):
        if line.strip():
            r = json.loads(line)
            cands[r["cand_id"]] = r
verd = {}
for line in open(os.path.join(HERE, "verdicts.jsonl")):
    if line.strip():
        v = json.loads(line)
        verd[v["cand_id"]] = v
missing = sorted(set(cands) - set(verd))
assert not missing, f"unverified candidates: {missing}"

rows = []
for cid, r in cands.items():
    v = verd[cid]
    row = {c: r.get(c, "") for c in COLS}
    row["claim_id"] = cid.replace("Q2R", "Q2-")
    row["cand_id"] = cid
    row["verifier_status"] = v["status"]
    row["grade"] = v.get("grade", r.get("proposed_grade", ""))
    row["provenance"] = v.get("provenance", r.get("provenance", ""))
    if v.get("quote"):
        row["quote"] = v["quote"]
    if v.get("page"):
        row["page_or_figure"] = v["page"]
    notes = v.get("notes", "")
    if not v.get("quote") and v["status"] != "rejected" and "Verified" not in notes:
        notes = "Quote not re-verified verbatim by verifier. " + notes
    row["verifier_notes"] = notes
    rows.append(row)

CTS = dict(source_title="DUV Immersion Lithography (Brown & Khan, Center for Technology & Statecraft, 2026)",
           url="sourcing/CTS_DUV_2026.pdf", date="2026", source_type="analyst report", provenance="independent",
           grade="C", workstream="V", verifier_status="accepted", subsystem="", uncertainty_type="stated range")
extra = [
    dict(claim_id="Q2-V-001", node="generic 5nm", component="overlay", quantity="Overlay tolerance as share of feature size (leading edge, 5nm)",
         value="30%", unit="of feature size", source_title="How Overlay Keeps Pace With EUV Patterning (Semiconductor Engineering)",
         url="https://semiengineering.com/how-overlay-keeps-pace-with-euv-patterning", page_or_figure="body",
         quote="For leading-edge nodes like 5nm, overlay tolerance — typically 30% of feature size — must be kept below a few nanometers.",
         source_type="news", provenance="independent", grade="C", workstream="V", verifier_status="accepted",
         verifier_notes="Found by verifier while checking Q2-1-009."),
    dict(claim_id="Q2-V-002", node="SMIC N+2", component="features at risk", quantity="Ascend dies per 12-inch wafer (Morgan Stanley via TechNews)",
         value="78 (910B) / 39 (910C)", unit="dies per wafer", source_title="Morgan Stanley guts SMIC AI GPU revenue (TechNews Taiwan)",
         url="https://cdnfinance.technews.tw/2025/09/08/morgan-stanley-guts-smic-ai-gpu/", page_or_figure="body",
         quote="一片 12 吋晶圓可切割出 78 顆 910B 或 39 顆 910C",
         derivation="CTS die-per-wafer formula (d=294 mm, 3 mm edge exclusion): 78 dies <=> die area ~650 mm2, consistent with CTS p.83 (Q2-C-011).",
         source_type="news", provenance="third-party commercial", grade="C", workstream="V", verifier_status="accepted",
         verifier_notes="Translation: one 12-inch wafer yields 78 910B or 39 910C dies."),
    dict(CTS, claim_id="Q2-C-001", node="all", component="non-patterning yield", quantity="Line yield by node (P10/P50/P90)",
         value="28nm [95,98,99]; 16/14nm and 7nm [93,97,99]", unit="%", page_or_figure="Table 10, p.72",
         quote="Table 10: Line yield by node ... 28nm [95, 98, 99] 16/14nm [93, 97, 99] 7nm [93, 97, 99]"),
    dict(CTS, claim_id="Q2-C-002", node="all", component="non-patterning yield", quantity="Residual non-patterning yield",
         value="[88, 94, 99]", unit="%", page_or_figure="p.73",
         quote="After separating patterning losses, allowing for improved process control, and biasing moderately upward to reflect the assumption of a world-leading fab, we use [88, 94, 99]%."),
    dict(CTS, claim_id="Q2-C-003", node="all", component="non-patterning yield", quantity="Random-defect yield, 500 mm2 logic die, NXT:2100i/1980i (negative binomial, alpha=2, A=[400,450,475] mm2)",
         value="28nm [80,86,89]; 16/14nm [74,82,85]; 7nm [69,77,82]", unit="%", page_or_figure="p.73, Table 12 p.76",
         quote="Table 12: Random defect-limited yield for a 500mm² logic die ... 28nm [80, 86, 89] ... 16/14nm [74, 82, 85] ... 7nm [69, 77, 82]"),
    dict(CTS, claim_id="Q2-C-004", node="generic 7nm", component="non-patterning yield", quantity="Random killer-defect density at 7nm (immersion), scaled linearly with process length",
         value="0.06", low="0.05", high="0.09", unit="defects/cm2", page_or_figure="p.75",
         quote="We anchor estimates of D0,random on 7nm with immersion, for which we estimate D0 ≈ [0.05, 0.06, 0.09]. ... We linearly scale D0 to other nodes and to processes using NXT:1470"),
    dict(CTS, claim_id="Q2-C-005", node="all", component="critical layers", quantity="Effective process length (mask-equivalents), NXT:2100i/1980i",
         value="28nm [45,50,60]; 16/14nm [63,69,77]; 7nm [82,88,98]", unit="mask equivalents", page_or_figure="Table 11, p.75",
         quote="Table 11: Estimated effective process lengths ... 28nm [45, 50, 60] ... 16/14nm [63, 69, 77] ... 7nm [82, 88, 98]"),
    dict(CTS, claim_id="Q2-C-006", node="all", component="EPE statistics", quantity="Overlay-yield model: Y=[1-P(O,S)]^M(A,L), P=exp(-kappa(S/O)^2), M=sqrt(A/A0)(L/L0); kappa fitted to ASML 2014 (20nm, 100 mm2, 14 passes); 500 mm2 die",
         value="kappa=4.6; A0=100 mm2; L0=14", unit="-", page_or_figure="pp.69, 76-77",
         quote="Fitting these observations with A0 = 100 mm² and L0 = 14 yields κ = 4.6. ... assuming a mid-sized (500 mm²) logic die"),
    dict(CTS, claim_id="Q2-C-007", node="all", component="overlay", quantity="CTS's note that overlay loss is often dominated by one or two layers",
         value="", unit="", uncertainty_type="qualitative", page_or_figure="p.77",
         quote="industry experts indicate that actual overlay loss is often dominated by one or two product- and process-specific layers, while other layers with similarly tight specifications contribute little measurable loss."),
    dict(CTS, claim_id="Q2-C-008", node="all", component="CDU", quantity="Residual non-overlay patterning yield, NXT:2100i/1980i, all three nodes",
         value="[0.97, 0.98, 0.99]", unit="fraction", page_or_figure="p.78",
         quote="We estimate [0.97, 0.98, 0.99] for NXT:2100i and NXT:1980i at all three nodes"),
    dict(CTS, claim_id="Q2-C-009", node="all", component="reported yield", quantity="CTS die yield by tool and node, 500 mm2 logic (validation target)",
         value="2100i 28/16/7nm [69,77,82]/[64,72,78]/[59,68,75]; 1980i [69,77,82]/[64,72,78]/[49,60,68]; Yoverlay 1980i 7nm [77,89,96]",
         unit="%", page_or_figure="Table 9 p.70; Table 14 p.78",
         quote="NXT:1980i Best DUVi allowed into China under current rules [69, 77, 82] [64, 72, 78] [49, 60, 68] ... NXT:1980i [100] [99, 100, 100] [77, 89, 96]"),
    dict(CTS, claim_id="Q2-C-010", node="CXMT 1y/1z", component="reported yield", quantity="CTS Appendix D: HBM die 100 mm2; DUVi exposures per HBM wafer [15,19,23]; frontend yield leading fab 2100i [90,95,99], 1980i [85,90,95]; CXMT 2100i [35,45,55], 1980i [21,36,50]; SMIC N+2 2100i [30,40,50], 1980i [18,32,45]",
         value="see quantity", unit="%", page_or_figure="Tables 18, 20, 21, fn 125-134, pp.83-85",
         quote="Exposures per wafer [15, 19, 23] ... Dies per wafer ... assuming (i) a 100mm² die ... NXT:2050i/2100i [90, 95, 99] ... [35, 45, 55] ... NXT:1980i [85, 90, 95] ... [21, 36, 50]"),
    dict(CTS, claim_id="Q2-C-011", node="SMIC N+2", component="features at risk", quantity="Ascend 910C logic die area",
         value="650", unit="mm2", page_or_figure="p.83",
         quote="The Ascend 910C co-packages two 7nm logic dies, with a combined area of 1,300 mm², or roughly 650 mm² per die."),
]
D = dict(workstream="V", source_type="derivation", provenance="independent", verifier_status="accepted",
         uncertainty_type="derived bound", url="research/Q2/model/", source_title="Q2 verifier derivation")
extra += [
    dict(D, claim_id="Q2-D-001", node="all", component="EPE statistics", grade="C",
         quantity="Physical reading of CTS's kappa, and fits to the ASML 2014 and 2018 overlay-yield data",
         value="kappa=4.5 <=> window W=S with O=3 sigma; ASML 2018 fit W=2.20 nm, m=0.79; ASML 2014 kappa=4.6 at m=1 (4.5-6.9 with m free)",
         depends_on="Q2-C-006;Q2-1-025;Q2-1-013",
         derivation="For a 2-D Gaussian die-level overlay error with sigma=O/3 per axis, P(|o|>W)=exp(-W^2/(2 sigma^2))=exp(-4.5 W^2/O^2); CTS's exp(-kappa (S/O)^2) is this with W=S*sqrt(kappa/4.5). ASML 2018 slides 8-10 (O 5.35/3.26/2.1 nm -> 61/90/98% good die) fit Y=(1-exp(-a/O^2))^m with a=21.8 nm^2 (W=2.2 nm), m=0.79, predicted 0.61/0.90/0.99. ASML 2014 (loss <1% at 5 nm, ~4% at 6 nm): with m=1 (the slide's 100 mm2 / 14 passes) kappa=-ln(loss5); kappa=4.6 gives 1.0% and 4.1%, fitting both points. With m free, loss(5nm)=1% -> kappa 4.53 (m 0.93); 0.75% -> 5.5 (m 1.84); 0.5% -> 6.85 (m 4.74). Script: model/validate_cts.py."),
    dict(D, claim_id="Q2-D-002", node="SMIC N+2", component="critical layers", grade="C",
         quantity="SMIC N+2 pitches implied by SemiAnalysis N+3 shrink percentages", value="M0 ~40; M1 ~42; M2 ~42; CGP ~63; cell height 252", unit="nm",
         depends_on="Q2-2-003;Q2-2-004;Q2-2-005;Q2-2-006",
         derivation="M0 32.5/(1-0.19)=40.1; M1 38/(1-0.095)=42.0; M2 40/(1-0.05)=42.1; CGP 57/(1-0.095)=63.0; cell height 252 stated."),
    dict(D, claim_id="Q2-D-003", node="SMIC N+2", component="overlay", grade="C", quantity="Overlay window (OPO-spec equivalent) for SMIC N+2",
         value="3.1", low="2.5", high="3.8", unit="nm", depends_on="Q2-1-021;Q2-1-041;Q2-1-033;Q2-D-002",
         derivation="Generic 7nm spec 2.5/3.0/3.6 (ASML/CTS/IRDS) x tightest-pitch ratio 1.00-1.05 (N+2 M0-M2 40-42 nm vs N7 40 nm). Specs scale ~linearly with pitch (ITRS 0.2 x half pitch, Q2-1-038; Burn Lin 0.21 x poly half pitch, Q2-1-012)."),
    dict(D, claim_id="Q2-D-004", node="SMIC N+3", component="overlay", grade="C", quantity="Overlay window for SMIC N+3",
         value="2.5", low="2.0", high="3.0", unit="nm", depends_on="Q2-2-003;Q2-1-021;Q2-1-041;Q2-1-033",
         derivation="Generic 7nm spec x 32.5/40 (SAQP M0) = 2.0/2.4/2.9, rounded to 2.0/2.5/3.0; IRDS '5' node 3.0 nm (EUV-era, 28-30 nm M0) bounds the high end. Note SAQP lines are self-aligned; cuts and vias carry the overlay."),
    dict(D, claim_id="Q2-D-005", node="CXMT 1y/1z", component="overlay", grade="C", quantity="Overlay window for CXMT G4 (16nm-class DRAM)",
         value="3.3", low="2.5", high="4.0", unit="nm", depends_on="Q2-1-024;Q2-1-034;Q2-1-038;Q2-3-022;Q2-2-012",
         derivation="ASML D1xH 4 nm OPO (older 1x node); IRDS DRAM 3.4-3.6 nm 3 sigma at 17-18 nm half pitch; ITRS overlay ~0.2 x half pitch -> 3.2 nm at F=16; KLA 2-3 nm DRAM spec. Range spans them."),
    dict(D, claim_id="Q2-D-006", node="all", component="critical layers", grade="D",
         quantity="Overlay-critical exposure counts for SMIC N+3 and CXMT G4; N+3 random-defect yield",
         value="N+3 46 (38-55); G4 11 (9-16)", unit="exposures", depends_on="Q2-2-030;Q2-2-008;Q2-2-036;Q2-1-024;Q2-C-010",
         derivation="N+3: CTS 7nm 32/38/45 x 1.2 for extra M0 cut exposure (forum, D), via layers moving to 3-4 masks on some layers (Q2-2-036) and SAQP cuts. G4: ASML D1xH 21 immersion layers with 50% overlay-critical = ~10.5; CTS 15-23 immersion exposures per HBM wafer bounds the high end. N+3 Y_random: CTS 7nm Table 12 shifted down ~4 points for a longer process (unsourced)."),
    dict(D, claim_id="Q2-D-007", node="SMIC N+2", component="tool spec", grade="C",
         quantity="Today's on-product overlay at SMIC advanced lines and CXMT", value="SMIC 2.75 (2.0-3.5); CXMT 3.25 (2.5-3.75)", unit="nm (3 sigma)",
         depends_on="W1-144;W1-147;W1-167;Q2-1-041;Q2-3-021",
         derivation="SMIC Shanghai has ~24 NXT:1980i + 7 NXT:2050i (sourcing/B14.md, CTS Appendix E); critical layers plausibly on 2050i (SMO ~1.0 nm Q2-3-021; MMO ~1.5 nm from W1-147) -> OPO ~2.0 with process terms (CTS adds ~0.5 nm to 2100i's 1.3 nm MMO); 1980i class OPO 3.0-3.5 (CTS, Q2-1-041; 1980Di MMO 2.5 nm W1-144). CXMT is mostly NXT:1980i. Interview target."),
    dict(D, claim_id="Q2-D-008", node="all", component="focus", grade="D",
         quantity="Usable DOF by node (focus-dose window half-width F=DOF/2)", value="28nm 140; 16/14 110; 7nm/N+2 78; N+3 60; G4 70", unit="nm",
         depends_on="Q2-3-006;Q2-1-031;Q2-1-028;Q2-1-030",
         derivation="7nm-class: ASML/imec 10nm-node LELELE M1 DoF@5%EL 70-86 nm (A). 16/14: ArFi DP 22nm-node DOF ~100-130 nm (A). 28nm: no source; larger pitch -> 110-180 (D). N+3: tighter cut/via layers toward the resolution-limit DOF <50 nm at 38 nm CD (Q2-1-028) -> 45-80 (D). G4: 50-90 (D). E (half max EL) 4-6% from EL 10-12% (Q2-1-030)."),
    dict(D, claim_id="Q2-D-009", node="all", component="focus", grade="C", quantity="Today's total die-level focus error, 3 sigma",
         value="29", low="20", high="40", unit="nm", depends_on="Q2-1-026",
         derivation="XT:1900i: full-wafer focus 23 nm 3 sigma, lens IPD 11 nm, 3-day stability <13 nm -> RSS 28.6 nm. Low end assumes NXT-era improvement; high end adds product topography (both unsourced). Check: implies today's focus-window loss of 0-2% at P50 at all nodes, consistent with CTS's 1-3% residual (Q2-C-008); at the low-DOF P10 about 4% (7nm, N+2) and 30% (N+3), flagging the low DOF tail."),
    dict(D, claim_id="Q2-D-010", node="all", component="dose", grade="C", quantity="Today's die-level dose-equivalent CD error, 3 sigma",
         value="2.0", low="1.2", high="3.0", unit="% dose", depends_on="Q2-1-027;Q2-3-020;Q2-1-032;Q2-1-030",
         derivation="Global CDU 1.0-2.0 nm 3 sigma (XT:1900i 1.1 intrafield, spec 2.0; NXT:1950i <1 nm) / dose sensitivity 0.70-0.94 nm per % -> 1.1-2.9%."),
    dict(D, claim_id="Q2-D-011", node="all", component="drift mapping", grade="D",
         quantity="PROVISIONAL post-correction drift per quarter without OEM service (overlay, focus, CD)",
         value="overlay 0/0.33/1.0; focus 0/1/3; CD 0/0.12/0.35", unit="nm (3 sigma) per quarter",
         depends_on="W1-110;W1-129;W1-132;W1-012;W1-013;W1-121",
         derivation="No NXT tolerance+interval pair exists (Q1). Magnitude of a known uncontrolled error source / assumed time to reach it on product: overlay 4 nm (cooling-water pressure 3-4 nm W1-110; grid jump ~5 nm W1-129); focus 12 nm (level-sensor offsets 7-15 nm W1-132); CD 1.4 nm (E95 variation 30-60 fm W1-012 x ~3 nm per 100 fm W1-013). High: reached in 4 quarters; central: 12 quarters; low: fab loops hold (0). Replace with Q1 drift_estimates.csv."),
    dict(D, claim_id="Q2-D-012", node="all", component="design-rule margin", grade="D",
         quantity="Bottom-up overlay window W_bu = M - z_N*sigma_loc - CDg/2 (cross-check of the spec-based window)",
         value="see curves/cliff.csv W_bottomup", unit="nm", depends_on="Q2-2-042;Q2-1-004;Q2-1-035;Q2-1-008;Q2-1-019;Q2-1-027",
         derivation="M = pitch/4 of the tightest layer; sigma_loc 0.6/0.9/1.3 nm; N_feat 1e8/1e9/5e9 per layer per die (z_N = Phi^-1(1-1/N) = 5.6-6.4); CDg 3 sigma 1.1/2.0/2.7 nm."),
]
for e in extra:
    rows.append({c: e.get(c, "") for c in COLS})

with open(os.path.join(HERE, "..", "claims.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
from collections import Counter
print(len(rows), Counter(r["verifier_status"] for r in rows), Counter(r["grade"] for r in rows if r["verifier_status"] != "rejected"))
