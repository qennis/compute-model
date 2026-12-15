"""Lane CONVOUT round 2 (D-RS-CONVOUT-02a): conv.output_mh100e_q's derivation becomes `computed` on Q4-D-006-c1 (the census-correction
rule, CONVENTIONS.md section 2, items 1 and 3): central 0.36 -> 0.31; low 0.19 (IFP's 2027Q1 low, ROUT-010) and high 0.5 kept."""
import csv, json, sys
csv.field_size_limit(10**9)
P = "evidence/tables/derivations.csv"
rows = list(csv.reader(open(P, newline="")))
NEW_IDS = ["Q4-D-006-c1", "CONVOUT-D-002", "CONVOUT-EPR-001", "CONVOUT-EPR-003", "CONVOUT-EHUB-001", "CONVOUT-EHUB-002",
           "CONVOUT-XU-001", "CONVOUT-XU-002", "CONVOUT-BRK-001", "CONVOUT-KES-001"]
args = {"inputs": {"e26": ["Q4-D-006-c1", "880000"], "h1": ["Q4-D-006-c1", "407092"], "oth": ["Q4-D-006-c1", "0.06"],
                   "c36": ["Q4-D-006-c1", "0.36"], "c34": ["Q4-D-006-c1", "0.34"], "lo": ["ROUT-010", "0.192"]},
        "formula": {"low": "round(lo, 2)", "central": "round(((e26 - h1) / 2000000 + oth) * c36 / c34, 2)", "high": "0.5"},
        "value_low": "0.19", "value_central": "0.31", "value_high": "0.5"}
NOTE = ("[lane CONVOUT round 2, D-RS-CONVOUT-02a/02b, 2026-12-06] Central 0.36 -> 0.31 under the census-correction rule (CONVENTIONS.md "
        "section 2, items 1 and 3); low 0.19 and high 0.50 kept (the high pending main's ruling, below). Before: 0.19|0.36|0.5 (judgement). The "
        "central traced to Q4-D-006 (Epoch's 2026H2 Huawei 934k units x ~0.6 H100e = 0.28 a quarter + others ~0.06 = 0.34, 'rising into 2027' "
        "to 0.36). Epoch's own figures give 0.506 a unit for 2026H2, not 0.6: 1.5M units = 880,000 H100e for 2026 (CONVOUT-EPR-001), 407,092 "
        "H100e on 565,971 units in 2026H1 (CONVOUT-EHUB-001), so 472,908 H100e on 934,029 units in H2. Q4-D-006-c1 corrects it; recomputed with "
        "its own judgements held (others 0.06; rise 0.36/0.34): (0.2365 + 0.06) x 0.36 / 0.34 = 0.314, rounded 0.31 (formula in args). With the "
        "correction no cited evidence supports 0.36. The '+~15%' that kept 0.36 after the error was found (re-derivation RVOL) has no evidence id, "
        "and the row's own earlier derivation is not a producer (CHECK_CONVOUT_FABLE.csv CV-F03). External producers at 2027Q1 (mid-year "
        "placement, log-linear to mid-2027Q1): IFP 0.293 (ROUT-010; the line from the measured 2026H1, 0.271); CFR 0.295 on its own 2026 path or "
        "0.308 on IFP's 2026 base (RAIU-G16, C; the conversion uses IFP's 0.4M non-Huawei); TrendForce via CTS 0.497 (PT-CTS-016/017, C; 0.36-0.59 "
        "on TrendForce's own 2027 Huawei + Cambricon range, 0.43 on CTS's made-in-China base). They are not mutually independent (IFP uses Epoch and "
        "TrendForce). Median of the three centrals 0.30; the stated bridge from 2026 actuals (CONVOUT-D-002) spans 0.271-0.343, median 0.303. "
        "Timing: the 950DT reaches volume supply only around the turn of 2026/27 and the 950PR's volume is 'not yet large' (Huawei, Eric Xu, "
        "2026-12-01, CONVOUT-XU-001/002, A); the 960 reaches volume from July 2027 and HBM binds (broker note, CONVOUT-BRK-001, C). The rule moves "
        "the central whatever the grade; the width is kept. Epoch's Huawei volumes are graded C and share SemiAnalysis's independence group (main's "
        "ruling, 6 Dec); Cambricon B; Kessler's 2025 cap (<=200k Ascend, CONVOUT-KES-001, A) is set against Epoch's ~800k, which Epoch calls 'out "
        "of step' (CONVOUT-EMETH-001); unresolved, and 2025 only. HIGH: round 1's reason for 0.50 (the DUV-i bound caps TrendForce) is withdrawn "
        "(CV-F01): CTS's report gives 1 / 2 / 3M H100-eq (P10/P50/P90, dense 16-bit) for 2027 as a lithography-bounded capacity under the present "
        "allocation, not a cap (ROUT-005-c1, read from the report). TrendForce via CTS (C) reaches 0.59-0.63 at 2027Q1; the reason that could hold "
        "0.50 is CTS's own note that TrendForce's 2027 needs ~15M imported HBM stacks, about 11x Epoch's observed rate. Options for main: keep 0.50, "
        "or widen to 0.60 (widening carries); both effect tables in validation/restructure/convout/. ")
n = 0
for r in rows[1:]:
    if r[0] == "conv.output_mh100e_q":
        assert json.loads(r[4])["value_central"] == "0.36"
        ids = r[3].split(";")
        r[1], r[2] = "transformation", "pipeline.derivations.methods:computed"
        ids = ["ROUT-005-c1" if i == "ROUT-005" else i for i in ids]
        r[3] = ";".join(ids + [i for i in NEW_IDS if i not in ids])
        r[4] = json.dumps(args)
        r[5] = NOTE + r[5]
        n += 1
assert n == 1
csv.writer(open(P, "w", newline=""), quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
print("applied")
