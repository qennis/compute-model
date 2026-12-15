"""Lane CONVOUT (D-RS-CONVOUT-02e; Fable CV-R3-F01/F02/U01): conv.output_mh100e_q's high 0.6 -> 0.66 (the union with the record's own
C readings at 2027Q1; the reading that sets it: CTS's made-in-China 80% interval converted, CONVOUT-D-003, 0.660); the carrying ids
cited; the HBM rows swapped for their superseding rows; the reason text corrected. Low and central unchanged."""
import csv, json
csv.field_size_limit(10**9)
P = "evidence/tables/derivations.csv"
rows = list(csv.reader(open(P, newline="")))
SWAP = {"CONVOUT-CTS-HBM-002": "CONVOUT-CTS-HBM-002-c1", "CONVOUT-CTS-HBM-004": "CONVOUT-CTS-HBM-004-c1"}
ADD = ["PT-CTS-016", "PT-CTS-017", "D1E-CTS-025", "CONVOUT-CTS-MIC-001", "CONVOUT-D-003"]
R3 = "[lane CONVOUT round 3, D-RS-CONVOUT-02c, 2026-12-06]"
R1 = "[lane CONVOUT, D-RS-CONVOUT-01a, 2026-12-06]"
NOTE = (
    "[lane CONVOUT round 3, D-RS-CONVOUT-02c/02e, 2026-12-06] WIDEN-ONLY (D-RS-CONVOUT-02 item 3), the default until main rules: "
    "0.19|0.36|0.66 (incumbent 0.19|0.36|0.50; round 2's 0.19|0.31|0.50 withdrawn; 02c's 0.60 raised under 02e). CENTRAL 0.36 kept. "
    "Round 2 moved it to 0.31 under the census-correction rule; that reading is withdrawn (Fable CV-R2-F01): Q4-D-006's ~0.6 H100e a "
    "unit is the central of Q4's registered 2026H2 mix row (research/Q4/vintage_stock.csv line 19: 0.46|0.6|0.79 a unit, grade D, "
    "'Per-unit is a mix assumption'), a judgement, not a transcription or arithmetic error, so census item 3 does not apply. Epoch's "
    "own figures imply 0.506 a unit for 2026H2 (CONVOUT-EPR-001, CONVOUT-EHUB-001; C, SemiAnalysis group), inside that range: "
    "context, recorded in Q4-D-006-c2. Held at Epoch's per-unit, Q4's chain gives 0.31-0.34 depending on unregistered choices "
    "(x 0.36/0.34: 0.31; +0.02: 0.32; others at Q4's rows 0.073-0.087: 0.33-0.34; CV-R2-F03). The record leans below 0.36: IFP 0.293 "
    "(ROUT-010; 0.271 from the measured 2026H1), CFR 0.295-0.308 (RAIU-G16, C), the bridge from 2026 actuals 0.271-0.343, median "
    "0.293 (CONVOUT-D-002-c1, C); TrendForce via CTS 0.497 (PT-CTS-017, C) leans above. None is a primary source or an on-basis A/B "
    "row (the A rows, Xu CONVOUT-XU-001/002 and Kessler CONVOUT-KES-001, give timing and a 2025 cap, not 2027Q1 output), so the range "
    "rule does not move the central. What would move it: a primary 2027Q1 (or 2026Q4) output figure from Huawei or Cambricon in "
    "H100e terms, or two independent A/B estimates of China's 2027Q1 domestic output. HIGH 0.50 -> 0.66 (widening carries), the "
    "union with the record's own C readings at 2027Q1. Only one C group lies above 0.50 at 2027Q1, TrendForce via CTS (PT-CTS-016/017, "
    "D1E-CTS-025, CONVOUT-CTS-MIC-001): central 0.497; TrendForce's own 2027 high 0.59; CTS's 1.15-1.7 factor high 0.63 (PT-CTS-017's "
    "stated range 0.42-0.63). The reading that sets the high: CTS's own 80% interval for chips made in China, end-2027 1.13M "
    "(780k-1.50M) B300e installed (CONVOUT-CTS-MIC-001), converted by CONVOUT-D-003 (the stock's high / median ratio carried to the "
    "2027Q1 reading): 0.497 x 1.50/1.13 = 0.660 (sensitivities 0.593 with the 2026 base held, 0.673 with each year at its own "
    "ratio); max(0.63, 0.660) = 0.66 (D-RS-CONVOUT-02e item 1). CFR's high (4M Ascend 950s, RAIU-G16) is 0.605 as a 2027 average "
    "but 0.41-0.43 at 2027Q1, inside 0.50: it does not carry the widening (CV-R3-F01). The reason that might have held 0.50, CTS's "
    "note that TrendForce's 2027 needs ~15M imported HBM stacks, ~11x Epoch's observed rate (CONVOUT-CTS-HBM-001, C), does not bound "
    "this row in CTS's own modelling: for 2027-2030 under controls 'a shortage of HBM ... does not reduce the number of chips made' "
    "(CONVOUT-CTS-HBM-003, B); in its 2028-2030 wafer-capacity model HBM sets bandwidth and the HBM / non-HBM split, not FP8 compute "
    "(CONVOUT-CTS-HBM-002-c1, B); with imports near the early-2026 rate 81% of 2027 output ships without HBM and the end-2030 "
    "production ratio stays 17x (Table G6, CONVOUT-CTS-HBM-004-c1, C). Whether TrendForce's 2027 number itself assumes an HBM supply "
    "is not known (paywalled) (CV-R3-U01). SemiAnalysis's HBM shipment figures are regraded by main (D-RS-CONVOUT-02d: 7M stacks 4Q24 "
    "D; 11.4M cumulative C; ~1.6M via Faraday/CoAsia C) and do not enter. LOW 0.19 kept (IFP's 2027Q1 low, ROUT-010). Costing on the "
    "merged integration model (ce964a8a): validation/restructure/convout/convout_merged_*.csv. ")
n = 0
for r in rows[1:]:
    if r[0] == "conv.output_mh100e_q":
        a = json.loads(r[4])
        assert (a["value_low"], a["value_central"], a["value_high"]) == ("0.19", "0.36", "0.6"), a
        assert r[5].startswith(R3) and R1 in r[5]
        ids = [SWAP.get(i, i) for i in r[3].split(";")]
        r[3] = ";".join(ids + [i for i in ADD if i not in ids])
        r[4] = json.dumps({"value_low": "0.19", "value_central": "0.36", "value_high": "0.66"})
        r[5] = NOTE + r[5][r[5].index(R1):]
        n += 1
assert n == 1
csv.writer(open(P, "w", newline=""), quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
print("applied")
