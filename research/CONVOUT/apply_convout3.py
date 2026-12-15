"""Lane CONVOUT round 3 (D-RS-CONVOUT-02c): conv.output_mh100e_q's derivation returns to `judgement` (it holds judgements; the
census-correction reading of round 2 is withdrawn) and is committed WIDEN-ONLY per D-RS-CONVOUT-02 item 3: 0.19|0.31|0.5 (round 2)
-> 0.19|0.36|0.6; against the pre-lane incumbent 0.19|0.36|0.5 only the high widens. Round 2's note is replaced; round 1's note and
the PX3 reason are kept."""
import csv, json
csv.field_size_limit(10**9)
P = "evidence/tables/derivations.csv"
rows = list(csv.reader(open(P, newline="")))
SWAP = {"Q4-D-006-c1": "Q4-D-006-c2", "CONVOUT-D-002": "CONVOUT-D-002-c1"}
ADD = ["CONVOUT-CTS-HBM-001", "CONVOUT-CTS-HBM-002", "CONVOUT-CTS-HBM-003", "CONVOUT-CTS-HBM-004", "CONVOUT-CTS-HBM-005"]
R2 = "[lane CONVOUT round 2, D-RS-CONVOUT-02a/02b, 2026-12-06]"
R1 = "[lane CONVOUT, D-RS-CONVOUT-01a, 2026-12-06]"
NOTE = (
    "[lane CONVOUT round 3, D-RS-CONVOUT-02c, 2026-12-06] WIDEN-ONLY (D-RS-CONVOUT-02 item 3), the default until main rules: "
    "0.19|0.36|0.60 (incumbent 0.19|0.36|0.50; round 2's 0.19|0.31|0.50 withdrawn). CENTRAL 0.36 kept. Round 2 moved it to 0.31 under "
    "the census-correction rule; that reading is withdrawn (Fable CV-R2-F01): Q4-D-006's ~0.6 H100e a unit is the central of Q4's "
    "registered 2026H2 mix row (research/Q4/vintage_stock.csv line 19: 0.46|0.6|0.79 a unit, grade D, 'Per-unit is a mix "
    "assumption'), a judgement, not a transcription or arithmetic error, so census item 3 does not apply. Epoch's own figures imply "
    "0.506 a unit for 2026H2 (CONVOUT-EPR-001, CONVOUT-EHUB-001; C, SemiAnalysis group), inside that range: context, recorded in "
    "Q4-D-006-c2. Held at Epoch's per-unit, Q4's chain gives 0.31-0.34 depending on unregistered choices (x 0.36/0.34: 0.31; +0.02: "
    "0.32; others at Q4's rows 0.073-0.087: 0.33-0.34; CV-R2-F03). The record leans below 0.36: IFP 0.293 (ROUT-010; 0.271 from the "
    "measured 2026H1), CFR 0.295-0.308 (RAIU-G16, C), the bridge from 2026 actuals 0.271-0.343, median 0.293 (CONVOUT-D-002-c1, C); "
    "TrendForce via CTS 0.497 (PT-CTS-017, C) leans above. None is a primary source or an on-basis A/B row (the A rows, Xu "
    "CONVOUT-XU-001/002 and Kessler CONVOUT-KES-001, give timing and a 2025 cap, not 2027Q1 output), so the range rule does not move "
    "the central. What would move it: a primary 2027Q1 (or 2026Q4) output figure from Huawei or Cambricon in H100e terms, or two "
    "independent A/B estimates of China's 2027Q1 domestic output. HIGH 0.50 -> 0.60 (widening carries): C producers lie above 0.50 at "
    "2027Q1 (TrendForce via CTS 0.59-0.63 on its own range and CTS's factor, PT-CTS-017; CFR's high 4M Ascend 950s = 0.605 a quarter on "
    "the 2027 average, RAIU-G16). The reason that might have held 0.50, CTS's note that TrendForce's 2027 needs ~15M imported HBM "
    "stacks, ~11x Epoch's observed rate (CONVOUT-CTS-HBM-001, C), does not bound this row: the same source models HBM as setting "
    "memory bandwidth and the HBM / non-HBM split, not 8-bit compute output (CONVOUT-CTS-HBM-002/003, B), and with imports near the "
    "early-2026 rate 81% of 2027 output ships without HBM and its production ratio is unchanged (CONVOUT-CTS-HBM-004, C; CV-R2-F02). "
    "LOW 0.19 kept (IFP's 2027Q1 low, ROUT-010). Costing on the merged integration model (ce964a8a): "
    "validation/restructure/convout/convout_merged_*.csv. ")
n = 0
for r in rows[1:]:
    if r[0] == "conv.output_mh100e_q":
        a = json.loads(r[4])
        assert (a["value_low"], a["value_central"], a["value_high"]) == ("0.19", "0.31", "0.5"), a
        assert r[5].startswith(R2) and R1 in r[5]
        r[1], r[2] = "judgement", "pipeline.derivations.methods:judgement"
        ids = [SWAP.get(i, i) for i in r[3].split(";")]
        r[3] = ";".join(ids + [i for i in ADD if i not in ids])
        r[4] = json.dumps({"value_low": "0.19", "value_central": "0.36", "value_high": "0.6"})
        r[5] = NOTE + r[5][r[5].index(R1):]
        n += 1
assert n == 1
csv.writer(open(P, "w", newline=""), quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
print("applied")
