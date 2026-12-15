"""Writes validation/restructure/px/CTS_INDEPENDENCE_px1.csv (lane PX1, D-RS-PX1-01 item 5): per west_core.* / west.* row of
to_mini/CTS_IFP_DEPENDENT_ROWS.csv, its status, our values, CTS's, the old values (restructure/integration 77a0c153), the primary
evidence, the method and the difference. Old values and grades are read from the base commit with git, new ones from the tree.
Run from the repository root: python research/PX1/make_independence_px1.py
"""
import csv
import io
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "77a0c153"
OUT = ROOT / "validation" / "restructure" / "px" / "CTS_INDEPENDENCE_px1.csv"
COLS = ["param_id", "who", "status", "our_low", "our_central", "our_high", "cts_ifp_value", "old_low", "old_central", "old_high",
        "primary_evidence_ids", "method", "diff_and_why", "grade_before", "grade_after", "basis", "cts_ifp_sets"]


def table(text, key):
    return {r[key]: r for r in csv.DictReader(io.StringIO(text))}


def git_show(path):
    return subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def params(text):
    return {r["param"]: r for r in csv.DictReader(io.StringIO(text))}


old_p = {**params(git_show("params/west_core.csv")), **params(git_show("params/west.csv"))}
new_p = {**params((ROOT / "params/west_core.csv").read_text()), **params((ROOT / "params/west.csv").read_text())}
old_g = table(git_show("evidence/tables/parameter_grades.csv"), "param_id")
new_g = table((ROOT / "evidence/tables/parameter_grades.csv").read_text(), "param_id")
new_d = table((ROOT / "evidence/tables/derivations.csv").read_text(), "param_id")

SALES_CTS = {2022: 250000, 2023: 590000, 2024: 2200000, 2025: 6300000, 2026: 17000000, 2027: 47000000}
NV = ("PX1-P-001..-009 (NVIDIA filings and outlook, A); PX1-P-201/-202-g1 (NVIDIA's CEO: 4M Hopper ex-China, 6M Blackwell dies; B: a machine-transcript relay of the keynote); "
      "PX1-P-209..-218 (Epoch's units and anchored price per B300e, B); PX1-P-020..-027, -040..-045 (Epoch, B)")
EPOCH_CAVEAT = ("Epoch's prices only split between NVIDIA's unit anchors; its own caveats are quoted, not its Hopper match: Blackwell "
                "'~15% lower than 3 million', 'Our Blackwell price estimates could be slightly too high in general' (PX1-P-207); "
                "Hopper prices 'Adjusted upwards due to possible server revenue and CEO’s volume disclosure' (PX1-P-208).")
# D-RS-PX1-09 (adversary AC-01): the other designers' share of each year's value (formula with their inputs set to zero)
NON = {y: f" Basis mixed (D-RS-PX1-09, AC-01): the other designers are {s} of the value, on {w}; that part rests on one B "
          "secondary (the range rule applied per component: an open item for the lead)."
       for y, s, w in [(2022, "5%", "Epoch's rows alone (B)"), (2023, "15%", "Epoch's rows alone (B)"),
                       (2024, "33%", "Epoch's rows alone (B)"), (2025, "29%", "Epoch's rows alone (B)"),
                       (2026, "33% (32% of the 2022Q4-2026 sales behind the end-2026 stock)",
                        "Epoch's rows (B; 3.27M, H2 grown as NVIDIA's) and Broadcom's non-Google XPUs (0.78M: Broadcom A x XPU share B x HSBC's Google share C)"),
                       (2027, "33%", "2026's ratio (Epoch B, Broadcom A / B / C)")]}
R = {}
for y, c in SALES_CTS.items():
    R[f"west_core.sales.{y}"] = dict(
        status="independent", cts=c, basis="mixed", sets="none",
        ev=NV + ("; PX1-P-108, -220..-223, -224-g1, -225 (Broadcom, A; XPU share as Epoch relays, B; HSBC's Google share, C)" if y >= 2026 else "")
        + ("; PX1-P-203-g1/-206 (20M dies, cross-check)" if y == 2026 else "")
        + ("; PX1-P-205 (CEO: 'At least $1 trillion' through 2027, A); PX1-P-226/-227 (supply commitments, margin, A)" if y == 2027 else ""),
        method=("NVIDIA's filed Data Center compute revenue on calendar years x hardware share / compute revenue per B300e anchored "
                "on NVIDIA's unit statements (Epoch's mix and prices only split between the anchors) + AMD, Google TPU, Amazon "
                "Trainium (Epoch's rows)"
                + ("; by calendar quarter, each at its own mix; compute share on its trend; others' H2 grown as NVIDIA's; "
                   "Broadcom's non-Google XPUs added" if y == 2026 else "")
                + ("; calendar 2027 = 11/12 FY2028 + 1/12 FY2027; Data Center from Q4 FY2027's 13-week base at 12% a quarter "
                   "(4-21%), Rubin 0.6 of revenue (0.5-0.9); own range, PERT" if y == 2027 else "")),
        why={2022: "Ours is NVIDIA's fiscal 2023 compute revenue (A100 era) - CTS's TrendForce count is twice it; only 2022Q4 enters the stock.",
             2023: "TrendForce counts more designers and possibly units at other weights. Hopper units now pinned to NVIDIA's 4 million "
                   "(Epoch's 4.29M to Oct 2025 x 0.933). " + EPOCH_CAVEAT,
             2024: "As 2023.",
             2025: "Blackwell pinned to NVIDIA's 3 million packages to Oct 2025 (Epoch's 2.65M x 1.134): NVIDIA's units +12% on D-RS-PX1-02. "
                   + EPOCH_CAVEAT,
             2026: "12.23M (D-RS-PX1-02: 10.49M): the Blackwell anchor (+13%), Q4 at its own mix, Broadcom's other customers (0.78M) "
                   "against the falling compute share (-4% on Q4). CTS / TrendForce's 17M would need about 21.5k per B300e (all Rubin "
                   "prices) on NVIDIA's revenue; the CEO's 20M dies (10M packages) for 2025-26 match about 10.7M here.",
             2027: "21.3 | 27.2 | 39.4M (D-RS-PX1-02: 22.8M point, fiscal 2028). CTS's 47M (TrendForce's Oct 2026 forecast) needs about "
                   "1,000 bn of Data Center revenue in 2027 at Rubin 0.6 (850 at 0.9) against about 660 bn that NVIDIA's 203 bn of "
                   "fiscal 2028 supply commitments support (inference C): outside the range. Units grow 2026 -> 2027 at every point "
                   "(NVIDIA packages 7.3M -> 7.5-8.5M)."}[y] + NON[y])
for y, c in {2022: 11000, 2023: 15000, 2024: 68000, 2025: 220000, 2026: 450000, 2027: 1100000}.items():
    epoch = {2024: "Epoch Huawei + Cambricon 74k B300e x CTS's 1.35 = 100k", 2025: "Epoch 220k x 1.35 = 297k",
             2026: "Epoch H1 171k (Huawei 161k, Cambricon 10k), x 2 x 1.35 = 462k"}.get(y)
    R[f"west_core.cn_sales.{y}"] = dict(
        status="cts_only_no_primary_found", cts=c, basis="cts_ifp_relay", sets="central",
        ev="PT-P (Epoch chip sales, B: cross-check only)" if epoch else "",
        method="kept: the formula reads CTS's row alone (TrendForce Huawei + Cambricon x CTS's 1.35 for other Chinese designers)",
        why=(f"Cross-check only: {epoch} (it disagrees). One B secondary cannot move a point (range rule); value kept, grade C. "
             "Read by the base's end-location shares and the end-2026 anchor." if epoch else
             "No public unit data for Chinese designers this year (Epoch starts in 2024; Cambricon's reports give revenue only); "
             "CTS's TrendForce relay kept, grade C."))

OTHER = {
    "west_core.sales_scale": ("cts_only_no_primary_found", "+-25% (80%) on TrendForce", "PX1 robustness rows (px1_sales.csv)",
                              "kept: the formula reads CTS's judgement (USC1-CTS-020-g1) alone",
                              "Values CTS's; basis restated: it now carries the anchored series' remaining unit uncertainty (one at a "
                              "time 0.98-1.11 on 2026; the Blackwell anchor read through September +11%) and the designers not covered. "
                              "Not narrowed (the range rule bars narrowing on C); 2027 has its own range on top.",
                              "cts_ifp_relay", "low;central;high"),
    "west_core.h100e_per_b300e": ("independent", "about 2.5 (dense 5,000 FP8 TFLOP/s a B300)", "PX1-P-104; PT-P-002; PT-P-001 (NVIDIA, A)",
                                  "computed: Blackwell Ultra dense FP8 5 PF (NVIDIA's table) / H100 SXM 1,979 TF dense",
                                  "Same value; NVIDIA itself states the B300's dense FP8 (5 PF), which lane PT had only from CTS.",
                                  "primary_derived", "none"),
    "west_core.b300e_per_wafer.n4": ("cts_only_no_primary_found", "24", "PX1-P-101; PX1-P-102 (NVIDIA, ASML, A: geometry, cross-check only); USC1-CTS-031-g1",
                                     "kept: the formula reads CTS's 24 alone (the range rule: a judged yield cannot move a central); primary geometry found and disagrees (D-RS-PX1-09, AC-05)",
                                     "The primary geometry (56.8 gross dies of 858 mm2 a 300 mm wafer, two a GPU) gives 12-17 at an honest "
                                     "yield of 0.42-0.6 (Poisson at 0.1 defects per cm2: 0.42); D-RS-PX1-03's 0.85 yield (and its "
                                     "'about 0.92' sentence) had landed on CTS's 24. Diagnostic only (implied wafers): any printed "
                                     "implied-wafers figure is on CTS's 24.",
                                     "cts_ifp_relay", "central"),
    "west_core.b300e_per_wafer.n3": ("cts_only_no_primary_found", "85", "PX1-P-101..-105 (NVIDIA, ASML A; die count relayed B: geometry, cross-check only); USC1-CTS-032-g1",
                                     "kept: the formula reads CTS's 85 alone; primary geometry found and disagrees (D-RS-PX1-09, AC-05)",
                                     "The primary geometry x 3.5 B300e a Rubin gives 42-60 at a yield of 0.42-0.6. Diagnostic only: any "
                                     "printed implied-wafers figure is on CTS's 85.",
                                     "cts_ifp_relay", "central"),
    "west_core.n3_eff": ("independent", "about 3.5 compute per wafer (CTS: 85 / 24)", "PX1-P-104..-106 (NVIDIA, Lenovo, A); USC1-POWER-032 (NVIDIA 142 kW, A); PX1-P-240..-242 (NVIDIA 40K Rubin GPUs in 100 MW, A; implied 2.76-3.51, B: disclosed)",
                         "computed: (Rubin 17.5 / B300 5 PF) / (VR NVL72 227 kW / the model's GB300 NVL72 base 142 kW) = 2.19, to one decimal",
                         "Central 2.2 (as before PX1), now on primary specifications and the model's own GB300 base (D-RS-PX1-03's 2.08 "
                         "used Lenovo's 135 kW). CTS gives compute per wafer only, not per kW. Grade C (low end judgement). NVIDIA's own "
                         "at-scale figure (40K Rubin GPUs in 100 MW with MaxLPS) implies 2.76 (IT) to 3.51 (facility), inside the "
                         "range; a power-managed operating point on an unstated basis, so it does not move the central (D-RS-PX1-09, AC-08).",
                         "mixed", "none"),
    "west_core.n3_share": ("cts_as_one_of_several", "(none: CTS gives no node split)", "USC1-SUPPLY-015",
                           "kept: judgement 0.3-0.9",
                           "No public node split of AI wafer starts (TSMC reports revenue by node, not by product). Read only for "
                           "wafer cuts and the diagnostic.", "own_judgement", "none"),
    "west_core.install_lag_q": ("cts_as_one_of_several", "65% of a year's sales installed by its end (one quarter)",
                                "PT-P-008..-011 (Epoch, B); USC1-CTS-019-g1",
                                "kept: one quarter (0.5-2), judgement",
                                "The 59 / 62 / 68% shares are Epoch's (CTS relays them); the choice of one quarter is CTS's reading. "
                                "Epoch's own AI Chip Owners lag shortens: one quarter in H1 2025, 0.8 in Q3, 0.4 in Q4 2025 (PT-P-011, one "
                                "buyer, CoreWeave): inside 0.5-2, below the central. One B secondary cannot move the central.",
                                "mixed", "central"),
    "west_core.ship_growth_yr": ("cts_as_one_of_several", "47M (2027) as the base", "USC1-SUPPLY-005-c1 (Goldman via TrendForce News, C; the same house as CTS's base); USC1-ACCEL-037 (Epoch, B)",
                                 "kept: judgement 0 | 0.4 | 1 a year after 2027",
                                 "Reason updated (D-RS-PX1-06): on the PX1 sales series compute per CoWoS wafer is 9.6 (2026) and 10.0 "
                                 "(2027) B300e, +4%, so Goldman's +27% wafers give about +32% for 2028 (the old reason's +29% / +65% read "
                                 "CTS's sales); Epoch's 2.5x a year is the other reading; 0.4 sits between. Grade D.",
                                 "own_judgement", "none"),
    "west_core.us_share": ("cts_only_no_primary_found", "0.75 (0.67-0.80 p10-p90)", "PT-P-012, -013 (Epoch customs-based arrivals, B; cross-check)",
                           "kept: the formula reads CTS's model output alone, widened",
                           "Epoch's customs-based arrivals: US 0.720 of the world to mid-2026, 0.777 in H1 2026 (about 0.74 to end-2026), "
                           "inside the range; they corroborate but do not enter the value. One B secondary cannot move the central.",
                           "cts_ifp_relay", "central"),
    "west_core.allies_share": ("cts_only_no_primary_found", "0.097 (84.7% - 75%)", "PT-P-019 (Epoch, B; cross-check)",
                               "kept: CTS's shares' difference; range judgement 0.05-0.15",
                               "Epoch's arrivals give the allies 0.113 to mid-2026, inside the range; one B secondary, value kept.",
                               "cts_ifp_relay", "central"),
    "west_core.us_flow_ratio.2027": ("cts_only_no_primary_found", "82% (70-87%) of ex-China AI MW added", "PT-P-015, -017 (SemiAnalysis public, B; cross-check)",
                                     "kept: CTS's judgement on SemiAnalysis's forecasts (the formula reads CTS's rows)",
                                     "SemiAnalysis's regional additions are in its paid model; its public text (US 38 GW IT added in 2027, "
                                     "ex-US gaining in 2028) is consistent but gives no share. No primary for a future share.",
                                     "cts_ifp_relay", "low;central;high"),
    "west_core.us_flow_ratio.2028": ("cts_only_no_primary_found", "76% (63-84%)", "PT-P-015, -017 (SemiAnalysis public, B; cross-check)",
                                     "kept: CTS's judgement on SemiAnalysis's forecasts", "As 2027.", "cts_ifp_relay", "low;central;high"),
    "west_core.gw0.us": ("cts_as_one_of_several", "25 GW IT added 2023-26 (x PUE)", "PT-P-014 (FERC, A); USC1-POWER-013 (LBNL, A); "
                         "USC1-POWER-029/-030 (Epoch hub, B)", "kept: range over three methods (D-RS-C2-06)",
                         "FERC: more than 50 GW of US data centres in service at end-2025, +24% a year; LBNL PUE 1.145; Epoch's hub "
                         "30-40 GW: all inside 25-45. The AI share of US capacity has no primary (SemiAnalysis's is paid).",
                         "mixed", "low"),
    "west.gate0": ("cts_as_one_of_several", "82% x 85% (CTS shares in C1's upper reading)", "USC1-POWER-011, -013, -031; CM1-011; PT-P-015..-017",
                   "kept: covers_evidence (D-RS-C2-06)",
                   "CTS's shares enter one of several readings of the 2027 build-out (SemiAnalysis's 51.2 GW, LBNL's 17.4 GW a year); "
                   "no primary for the AI share of future additions.", "mixed", "high"),
}
rows = []
for pid in [r["param_id"] for r in csv.DictReader(open(Path.home() / "match_comms/to_mini/CTS_IFP_DEPENDENT_ROWS.csv"))
            if r["param_id"].startswith(("west_core.", "west."))]:
    o, n = old_p[pid], new_p[pid]
    e = R.get(pid)
    if e:
        status, cts, ev, method, why, basis, sets = e["status"], e["cts"], e["ev"], e["method"], e["why"], e["basis"], e["sets"]
    else:
        status, cts, ev, method, why, basis, sets = OTHER[pid]
    rows.append(dict(param_id=pid, who="CTS", status=status, our_low=n["value_low"], our_central=n["value_central"],
                     our_high=n["value_high"], cts_ifp_value=cts, old_low=o["value_low"], old_central=o["value_central"],
                     old_high=o["value_high"], primary_evidence_ids=ev, method=method, diff_and_why=why,
                     grade_before=old_g[pid]["grade"], grade_after=new_g[pid]["grade"], basis=basis, cts_ifp_sets=sets))
# Round 2 (lane PX1b, D-RS-PX1B-01 item 6): research/PX1B/indep_px1b.csv overlays its rows' status, CTS value, evidence, method,
# difference, basis and sets; values, old values and grades stay as computed above.
PX1B = ROOT / "research/PX1B/indep_px1b.csv"
if PX1B.exists():
    over = {r["param_id"]: r for r in csv.DictReader(open(PX1B, newline="", encoding="utf-8"))}
    for r in rows:
        o = over.get(r["param_id"])
        if o:
            r.update(status=o["status"], cts_ifp_value=o["cts_ifp_value"], primary_evidence_ids=o["primary_evidence_ids"],
                     method=o["method"], diff_and_why=o["diff_and_why"], basis=o["basis"], cts_ifp_sets=o["cts_ifp_sets"])
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows;", {s: sum(r["status"] == s for r in rows) for s in {r["status"] for r in rows}})
