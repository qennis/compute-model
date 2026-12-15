"""Lane PX1 (D-RS-PX1-DEV-02, D-RS-PX1-05): west_core.sales.<y> rebuilt on NVIDIA's own unit statements (research/PX1/
claims_px1_c.csv): NVIDIA's filed compute revenue (A) over a revenue per B300e anchored on NVIDIA's unit statements (Hopper 4
million, Blackwell 3 million packages; A), Epoch's prices and mix (B) used only to split between those anchors; Broadcom's non-Google
custom accelerators added; calendar 2026 by calendar quarter, each priced at its own mix; the compute share of Data Center revenue
carried on its trend; 2027 on calendar 2027 with its own range. Rows edited in place in evidence/tables/derivations.csv (QUOTE_ALL).

Each formula is evaluated with pipeline.derivations.methods.formula_value, so the values written are what the generator's
`computed` method recomputes. Run from the repository root after make_claims_px1_c.py and ingest:
    python research/PX1/make_derivations_px1_c.py [--dry-run]
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.derivations.methods import fmt, formula_value  # noqa: E402

HERE = Path(__file__).resolve().parent
E = json.load(open(HERE / "epoch_inputs.json"))
A = json.load(open(HERE / "epoch_anchored.json"))
TAG = "lane PX1, D-RS-PX1-05 (D-RS-PX1-DEV-02), 2026-12-05"

I = dict(f23=["PX1-P-002", 11317], f24=["PX1-P-001", 38950], f25=["PX1-P-001", 102196], f26=["PX1-P-001", 162361],
         d26=["PX1-P-001", 193737], c4p=["PX1-P-003", 51.3],
         q1c=["PX1-P-004", 60.4], q1d=["PX1-P-005", 75.2], q2=["PX1-P-006", 89.0], q3=["PX1-P-007", 107.6], t3=["PX1-P-008", 115.8],
         o4=["PX1-P-009", 130.0], a=["PX1-P-020", 0.95], b=["PX1-P-020", 0.99], rub=["PX1-P-021", 75000], r=["PT-P-018", 3.5],
         b3=["PX1-P-027", E["b300"]], h1n=["PX1-P-045", E["NON"]["2026H1"]],
         u6=["PX1-P-202", 6000000], cB=["PX1-P-210", A["cumB"]],
         bq1=["PX1-P-220", 8.4], bq2=["PX1-P-221", 10.8], bq3=["PX1-P-108", 16.7], bq4=["PX1-P-222", 21.7],
         xs=["PX1-P-223", 0.675], gs=["PX1-P-224", 0.78], tp=["PX1-P-225", 12719],
         cm=["PX1-P-226", 203], gm=["PX1-P-227", 0.715], tn=["PX1-P-205", 1000])
for y in range(2022, 2026):
    I[f"pa{y % 100}"] = [f"PX1-P-{211 + y - 2022}", A[str(y)]]
    I[f"n{y % 100}"] = [f"PX1-P-{40 + y - 2022:03d}", E["NON"][str(y)]]
for q in range(1, 5):
    I[f"pq{q}"] = [f"PX1-P-{214 + q}", A[f"2026Q{q}"]]

HW = "((a + b) / 2)"
C1 = "(q1c / q1d)"
TR = f"(({C1} - f26 / d26) / 2.5)"                 # compute share's slope a quarter: FY2026 (centred 2.5 quarters back) to Q1 FY2027
C2, C3, C4 = f"({C1} + {TR})", f"({C1} + 2 * {TR})", f"({C1} + 3 * {TR})"
Q2c, Q3c, Q4c = f"(q2 * {C2})", f"(q3 * {C3})", f"(o4 * q3 / t3 * {C4})"       # fiscal 2027 compute, USD bn (Q4: 14 weeks)
CQ1 = f"(25 / 91 * c4p + 65 / 91 * q1c)"
CQ2 = f"(26 / 91 * q1c + 65 / 91 * {Q2c})"
CQ3 = f"(26 / 91 * {Q2c} + 66 / 91 * {Q3c})"
CQ4 = f"(25 / 91 * {Q3c} + 67 / 98 * {Q4c})"
NV26 = f"({HW} * 1000000000 * ({CQ1} / pq1 + {CQ2} / pq2 + {CQ3} / pq3 + {CQ4} / pq4))"
NON26 = f"(h1n * (1 + ({CQ3} + {CQ4}) / ({CQ1} + {CQ2})))"
BRG26 = "((bq1 / 3 + bq2 + bq3 + bq4 + bq4 * 2 / 3) * xs * (1 - gs) * 1000000000 / tp)"
FY27c = f"(q1c + {Q2c} + {Q3c} + {Q4c})"
D4 = "(o4 * q3 / t3 * 13 / 14)"                    # Q4 fiscal 2027 Data Center, 13-week equivalent


def growth(g):
    G = f"(1 + {g})"
    return f"({G} + {G} * {G} + {G} * {G} * {G} + {G} * {G} * {G} * {G})"


def cy27(g):
    return f"(11 / 12 * {D4} * {growth(g)} * {C4} + 1 / 12 * {FY27c})"


KB = "(u6 / 2 / cB)"


def p27(s):
    return f"(1 / ({s} / (rub / {KB} / r) + (1 - {s}) / (b3 / {KB})))"


def nv27(g, s):
    return f"({HW} * {cy27(g)} * 1000000000 / {p27(s)})"


OTH = f"(1 + ({NON26} + {BRG26}) / {NV26})"
CY = lambda n, prev: f"(11 / 12 * {n} + 1 / 12 * {prev})"  # noqa: E731
F = {2022: f"round(({HW} * f23 * 1000000 / pa22 + n22) / 1000) * 1000",
     2023: f"round(({HW} * {CY('f24', 'f23')} * 1000000 / pa23 + n23) / 1000) * 1000",
     2024: f"round(({HW} * {CY('f25', 'f24')} * 1000000 / pa24 + n24) / 1000) * 1000",
     2025: f"round(({HW} * {CY('f26', 'f25')} * 1000000 / pa25 + n25) / 1000) * 1000",
     2026: f"round(({NV26} + {NON26} + {BRG26}) / 1000) * 1000"}
F27 = {"low": f"round({nv27(0.04, 0.5)} * {OTH} / 100000) * 100000",
       "central": f"round({nv27(0.12, 0.6)} * {OTH} / 100000) * 100000",
       "high": f"round({nv27(0.21, 0.9)} * {OTH} / 100000) * 100000"}
USE26 = ["c4p", "q1c", "q1d", "q2", "q3", "t3", "o4", "f26", "d26", "a", "b", "pq1", "pq2", "pq3", "pq4", "h1n",
         "bq1", "bq2", "bq3", "bq4", "xs", "gs", "tp"]
USES = {2022: ["f23", "a", "b", "pa22", "n22"], 2023: ["f24", "f23", "a", "b", "pa23", "n23"],
        2024: ["f25", "f24", "a", "b", "pa24", "n24"], 2025: ["f26", "f25", "a", "b", "pa25", "n25"],
        2026: USE26, 2027: USE26 + ["rub", "r", "b3", "u6", "cB"]}
CTS_VAL = {2022: 250000, 2023: 590000, 2024: 2200000, 2025: 6300000, 2026: 17000000, 2027: 47000000}
names = {k: float(v[1]) for k, v in I.items()}
val = lambda e: formula_value(e, names)  # noqa: E731

# diagnostics used in the reasons
cq = [val(x) for x in (CQ1, CQ2, CQ3, CQ4)]
nv26, non26, brg26 = val(NV26), val(NON26), val(BRG26)
q4w = val(f"{HW} * 1000000000 * {CQ4} / pq4") / nv26
nv25 = val(f"{HW} * {CY('f26', 'f25')} * 1000000 / pa25")
pk27 = {}
for lab, g, s in (("low", 0.04, 0.5), ("central", 0.12, 0.6), ("high", 0.21, 0.9)):
    rev = val(cy27(g)) * names["a"] / names["a"] * val(HW)
    kb = val(KB)
    rub_p = rev * 1e9 * s / (names["rub"] / kb)
    b3_p = rev * 1e9 * (1 - s) / (names["b3"] / kb)
    pk27[lab] = (round(val(cy27(g)), 1), round(val(nv27(g, s)) / 1e6, 2), round((rub_p + b3_p) / 1e6, 2), round(rub_p / 1e6, 2))
# 2026 packages: Blackwell + Rubin GPUs (Rubin B300e / 3.5)
rub26 = sum(val(f"{HW} * 1000000000 * {c} / pq{i + 1}") * A[f"rubin_share_2026Q{i + 1}"] * A[f"2026Q{i + 1}"] / (names["rub"] / val(KB) / 3.5)
            / 3.5 for i, c in enumerate((CQ1, CQ2, CQ3, CQ4)))
commit_dc = names["cm"] / (1 - names["gm"]) * names["q3"] / names["t3"]
need47 = {s: 47e6 / val(OTH) * val(p27(s)) / val(HW) / val(C4) / 1e9 for s in (0.6, 0.9)}

COMMON = (
    "Units rest on NVIDIA's filed Data Center compute revenue (A: 10-K fiscal 2023-2026, PX1-P-001/-002; fiscal 2027 from its CFO "
    "commentaries and outlook, PX1-P-003..-009) and NVIDIA's own unit statements (A: the CEO at GTC Washington, 28 Oct 2025: 'So "
    "Hopper, in its entire life, 4,000,000 GPUs', excluding China, PX1-P-201; 6,000,000 Blackwell dies = 3,000,000 packages in the "
    "first 3.5 quarters of production, PX1-P-202). The revenue per B300e of each year (or calendar quarter) is Epoch's chip mix and "
    "prices (B, PX1-P-021..-027) rescaled so that Epoch's units meet those anchors: Hopper x {kH:.4f} (4,000,000 / {cH:,} of "
    "Epoch's H100 / H200 to October 2025, PX1-P-209), Blackwell and Rubin x {kB:.4f} (3,000,000 / {cB:,}, PX1-P-210); A100, A800, "
    "H800, H20 unanchored (PX1-P-211..-218). Epoch's prices thus only split between NVIDIA's anchors. Epoch's own caveats, quoted: "
    "its Blackwell total is '~15% lower than 3 million' and 'Our Blackwell price estimates could be slightly too high in general' "
    "(PX1-P-207); its Hopper prices were 'Adjusted upwards due to possible server revenue and CEO’s volume disclosure' (PX1-P-208), "
    "so its Hopper count is not an independent check of the prices and is not cited as one. Times the hardware share 0.97 (Epoch's "
    "95-99%, PX1-P-020). Calendar years: CY N = 11/12 FY(N+1) + 1/12 FY(N) (within 1% of a week-exact mapping). Plus AMD, Google's "
    "TPU and Amazon's Trainium from Epoch's per-chip rows (B, PX1-P-040..-045); from 2026, Broadcom's custom accelerators for "
    "customers other than Google (PX1-P-220..-225). Not covered: Microsoft Maia, Intel Gaudi and smaller US designers (no unit "
    "data; carried by west_core.sales_scale)."
).format(kH=A["kH"], cH=A["cumH"], kB=A["kB"], cB=A["cumB"])
WHY = {
    2022: "Only NVIDIA's fiscal 2023 is split into compute (FY2022 is not), so CY2022 = FY2023 (Feb 2022 - Jan 2023), one month late.",
    2023: "", 2024: "",
    2025: (f"NVIDIA {nv25 / 1e6:.3f}M B300e (Hopper anchored down 7%, Blackwell up 13%)."),
    2026: (f"By calendar quarter, day-weighted from NVIDIA's fiscal quarters (FY2026 Q4 compute 51.3; FY2027 Q1 compute 60.4; Q2 and "
           f"Q3 Data Center 89.0 and 107.6; Q4 the outlook 130.0 x Q3's Data Center share 107.6 / 115.8, 14 weeks), compute share "
           f"carried on its trend (NVIDIA stopped reporting it after Q1 fiscal 2027): 162,361 / 193,737 = 0.838 for fiscal 2026 to "
           f"0.803 in Q1 fiscal 2027, {val(TR):+.4f} a quarter, so {val(C2):.3f} / {val(C3):.3f} / {val(C4):.3f} for Q2-Q4 (holding "
           f"0.803 gives +{(val(C1) / val(C4) - 1) * 100:.0f}% on Q4). Calendar 2026 compute revenue {sum(cq):.1f} bn: "
           f"{cq[0]:.1f} / {cq[1]:.1f} / {cq[2]:.1f} / {cq[3]:.1f}, each quarter priced at its own mix (Q4 at Epoch's Q4 mix, Rubin "
           f"{A['rubin_share_2026Q4']:.1%} of revenue, {A['2026Q4']:,} USD per B300e, against {A['2026Q1']:,} in Q1): NVIDIA "
           f"{nv26 / 1e6:.3f}M B300e, of which calendar Q4 {q4w:.3f}. AMD, Google, Amazon: Epoch's complete H1 2026 (PX1-P-045) x "
           f"(1 + H2 / H1 of NVIDIA's compute revenue) = {non26 / 1e6:.3f}M (an assumption: Epoch's Q3 rows are missing for AMD and "
           f"Amazon). Broadcom's other customers: Broadcom's AI semiconductor revenue on calendar 2026 (8.4 / 3 + 10.8 + 16.7 + 21.7 "
           f"+ 2/3 x 21.7 held for Nov-Dec = {val('(bq1 / 3 + bq2 + bq3 + bq4 + bq4 * 2 / 3)'):.1f} bn, PX1-P-220/-221/-108/-222) x "
           f"XPU share 0.675 (Broadcom's management, as Epoch relays, PX1-P-223) x non-Google 0.22 (HSBC's 78% Google, as Epoch "
           f"relays, C, PX1-P-224; 19-31% against Epoch's own TPU rows in 2026 Q1-Q2) / 12,719 USD per B300e (a TPU v7, PX1-P-225) "
           f"= {brg26 / 1e6:.3f}M B300e ({brg26 / (nv26 + non26 + brg26):.1%} of 2026). Cross-check with NVIDIA's 20 million dies "
           f"(about 10 million Blackwell and Rubin packages) for calendar 2025-2026 on about 500 billion of business on the books in "
           f"Oct 2025 (PX1-P-203, a forward statement, networking included, PX1-P-206): about {nv25 / 1e6 * 0.9 + (nv26 - rub26 * 3.5) / 1e6 + rub26 / 1e6:.1f} "
           f"million packages here (Blackwell + Rubin, 2025-26) on about 528 billion of Blackwell and Rubin Data Center revenue. "
           f"Grade capped at C (the compute-share trend, the other designers' H2 and Broadcom's customer split are assumptions)."),
}
WHY[2027] = (
    "A forecast, on calendar 2027 (11/12 of fiscal 2028 + 1/12 of fiscal 2027). Fiscal 2028 Data Center revenue grows from Q4 fiscal "
    "2027's 13-week equivalent ({d4:.1f} bn: the outlook 130.0 x 107.6 / 115.8 x 13 / 14) at g a quarter: central g = 12% (the Q4 "
    "outlook's headline growth, PX1-P-009), low 4% (the same outlook on 13 weeks), high 21% (the fastest observed, Q2 to Q3 fiscal "
    "2027: 75.2 -> 89.0 -> 107.6 is +18% and +21%, PX1-P-005..-007). Compute share held at Q4 fiscal 2027's trend value "
    "{c4:.3f}; hardware 0.97. Mix: Rubin s of compute revenue (central 0.6, low 0.5, high 0.9: Rubin was {r3:.0%} of Q3 2026 and "
    "{r4:.0%} of Q4 2026 at Epoch's mix, so a ramp through 2027 averaging about 0.6: an assumption) at 75k per Rubin GPU of 3.5 B300e "
    "(Epoch, PX1-P-021; its central range 65k-86.5k, outer 60k-100k) and Blackwell Ultra at 43.2k (PX1-P-027), both rescaled by the "
    "Blackwell anchor ({kB:.4f}). Other US designers in 2026's proportion to NVIDIA (x {oth:.3f}). Calendar 2027 compute revenue / "
    "NVIDIA B300e / NVIDIA GPU packages / of which Rubin: low {L}; central {Cc}; high {H} (bn USD, M, M, M); 2026 had about "
    "{p26:.1f}M NVIDIA packages, so units grow in 2027 at every point of the range. Range: low = g 4% and s 0.5 (Data Center about "
    "{lowdc:.0f} bn in 2027, at or above the floor from the CEO's 'At least $1 trillion' for Blackwell and Rubin through 2027, "
    "PX1-P-205: 1,000 less calendar 2025-26 Blackwell and Rubin Data Center revenue, about 532, leaves about 468); high = g 21% and "
    "s 0.9, above the level NVIDIA's supply commitments imply (203 bn of supply and capacity for fiscal 2028, PX1-P-226, at the 71.5% "
    "outlook margin, PX1-P-227: about {cdc:.0f} bn of Data Center revenue if consumed in the year: an inference, grade C), which "
    "gives about {cu:.1f}M at s 0.6. The prior (CTS's 47M) is outside the range: at s 0.6 it needs about {n6:.0f} bn of NVIDIA "
    "compute revenue in calendar 2027 (about {n9:.0f} bn at s 0.9), against about {ccc:.0f} bn of compute that the filed commitments "
    "(A) support at the filed margin outlook (A); that inference (C) is what excludes it. The central moves on primary-anchored units "
    "(A revenue and outlook, A unit statements); the growth and the mix are the lane's (C). Drawn PERT (mode at the central, skewed "
    "up), times the common west_core.sales_scale. Grade capped at C.")

p = ROOT / "evidence" / "tables" / "derivations.csv"
rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
out = {}
for rw in rows:
    pid = rw["param_id"]
    if not pid.startswith("west_core.sales.") or pid == "west_core.sales_scale":
        continue
    y = int(pid.rsplit(".", 1)[1])
    old_args = json.loads(rw["args"])
    old_v = old_args.get("value_central")
    if y < 2027:
        v = fmt(val(F[y]))
        formula, vl, vh = {"central": F[y]}, "", ""
        disp = v
    else:
        vals = {k: fmt(val(e)) for k, e in F27.items()}
        formula, v, vl, vh = F27, vals["central"], vals["low"], vals["high"]
        disp = f"{vl} | {v} | {vh}"
        cu = val(f"{nv27(0.12, 0.6)} * {OTH}") * commit_dc / (val(cy27(0.12)) / val(C4)) / 1e6
        WHY[2027] = WHY[2027].format(d4=val(D4), c4=val(C4), r3=A["rubin_share_2026Q3"], r4=A["rubin_share_2026Q4"], kB=A["kB"],
                                     oth=val(OTH), L=pk27["low"], Cc=pk27["central"], H=pk27["high"],
                                     p26=(nv26 - rub26 * 3.5) / 1e6 + rub26 / 1e6, lowdc=val(cy27(0.04)) / val(C4), cdc=commit_dc,
                                     cu=cu, n6=need47[0.6] * val(C4), n9=need47[0.9] * val(C4), ccc=commit_dc * val(C4))
    ids = sorted({I[k][0] for k in USES[y]} | {"PX1-P-201", "PX1-P-202", "PX1-P-207", "PX1-P-208"}
                 | ({"PX1-P-203", "PX1-P-206"} if y == 2026 else set())
                 | ({"PX1-P-205", "PX1-P-226", "PX1-P-227", "PX1-P-010"} if y == 2027 else set()))
    args = {"inputs": {k: I[k] for k in USES[y]}, "formula": formula, "value_low": vl, "value_central": v, "value_high": vh,
            "prior": ["", fmt(CTS_VAL[y]), ""],
            "move_basis": {"evidence_ids": [i for i in ids if i in ("PX1-P-001", "PX1-P-002", "PX1-P-003", "PX1-P-004", "PX1-P-005",
                                                                    "PX1-P-006", "PX1-P-007", "PX1-P-008", "PX1-P-009", "PX1-P-201",
                                                                    "PX1-P-202", "PX1-P-205", "PX1-P-226", "PX1-P-227")],
                           "independent": "primaries: NVIDIA's filed revenue and outlook (A) and NVIDIA's own unit statements (A); "
                                          "Epoch's prices and mix (B) only split between the unit anchors; neither rests on "
                                          "TrendForce, CTS's base"}}
    if y >= 2026:
        args["grade_cap"] = {"grade": "C", "reason": ("the compute-share trend, the other designers' H2 2026 and Broadcom's customer "
                                                      "split are assumptions" if y == 2026 else
                                                      "a forecast: 2027 growth and the Rubin mix are the lane's assumptions")}
    old = rw["reason"]
    m = re.search(r"\[before lane PX1: .*\]$", old, flags=re.S)
    before = m.group(0) if m else f"[before lane PX1: {old}]"
    rw["method"], rw["function"], rw["evidence_ids"] = "transformation", "pipeline.derivations.methods:computed", ";".join(ids)
    rw["args"] = json.dumps(args, ensure_ascii=False)
    rw["reason"] = (f"[{TAG}] US-designed AI accelerators sold worldwide in {y}, B300e, re-derived from primary sources (note 194): "
                    f"{COMMON} {WHY[y]} Value {disp} B300e (D-RS-PX1-02 had {old_v}); CTS's TrendForce-based figure "
                    f"{CTS_VAL[y]:,} (USC1-CTS rows, graded C) is a cross-check only: ours / CTS = {float(v) / CTS_VAL[y]:.3f}. {before}")
    out[pid] = (CTS_VAL[y], old_v, disp, round(float(v) / CTS_VAL[y], 3))
for kk, x in sorted(out.items()):
    print(kk, x)
print("2027 low/central/high (CY27 compute bn, NV B300e M, NV packages M, Rubin packages M):", pk27)
print("commit DC", round(commit_dc), "need47", {k: round(v) for k, v in need47.items()}, "rubin26 pk", round(rub26), "q4w", round(q4w, 3))
if "--dry-run" not in sys.argv:
    with open(p, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
