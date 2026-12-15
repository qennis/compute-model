"""Build evidence/tables/interview_targets.csv and evidence/tables/open_questions.csv.

Merges every interview list and open question of research/Q1-Q7 (Q1's interview_targets.csv and the B5 question bank it cites,
each block's interview_questions.md, the SUMMARY sections on what remains unknown, Q5's elicitation questions) and the seven open
questions of the phase-6 status report (docs/reorg/p6status_completed.md); de-duplicates them (the merges are written out below,
each with its sources); and links each row to the model parameters it would narrow (a quantity the model does not have is named
in brackets). The voi_rank column is left empty here; pipeline.validation.voi fills it.

Usage: python -m pipeline.evidence.research_lists
"""

import csv
import fnmatch
import glob
import os
import re
import sys
from collections import OrderedDict, defaultdict

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "evidence/tables")
OUT_T = os.path.join(OUT_DIR, "interview_targets.csv")
OUT_Q = os.path.join(OUT_DIR, "open_questions.csv")

# ---------------------------------------------------------------------------------------------------------------------
# Parameter names: existing rows (params/*.csv, plus the SMIC/YMTC configs' own params) and NEW, names not in those tables.
# ---------------------------------------------------------------------------------------------------------------------
EXISTING = set()
for f in (
    glob.glob(os.path.join(ROOT, "params/*.csv")) + glob.glob(os.path.join(ROOT, "params_smic/*.csv")) + glob.glob(os.path.join(ROOT, "params_ymtc/*.csv"))
):
    with open(f, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            EXISTING.add(r["param"])
NEW = {
    "conv.fu.N_Z0_quarters.T2k",
    "conv.fu.share_new.T2k",
    "conv.rho_phys",
    "conv.life_econ_q",
    "nonfab.rented.rule_prob",
    "nonfab.rented.rule_reach",
    "nonfab.licensed.cap",
    "fold.q_fast",
    "fold.q_slow",
    "fold.relief_goods.S4281",
    "hbm.bond.share_kr",
    "ally.leakage.KR",
    "fleet.import_qual_lag_q",
}
assert not (NEW & EXISTING), NEW & EXISTING


def check_param(p):
    """Assert that a parameter name or glob names existing or declared-new parameters."""
    if p.startswith("[") and p.endswith("]"):
        return
    if "*" in p:
        assert any(fnmatch.fnmatchcase(n, p) for n in EXISTING), f"glob matches nothing: {p}"
        return
    assert p in EXISTING or p in NEW, f"unknown parameter: {p}"


# ---------------------------------------------------------------------------------------------------------------------
# Q1's interview list (39 rows) and the B5 question bank its `questions` column cites.
# ---------------------------------------------------------------------------------------------------------------------
with open(os.path.join(ROOT, "research/Q1/interview_targets.csv"), encoding="utf-8") as fh:
    Q1ROWS = list(csv.DictReader(fh))
Q1BYID = {r["target_id"]: r for r in Q1ROWS}
CODE_ROWS = defaultdict(list)
for r in Q1ROWS:
    for c in [x.strip() for x in r["questions"].split(";") if x.strip()]:
        CODE_ROWS[c].append(r["target_id"])
B5_FILE = os.path.join(ROOT, "sourcing/B5_interview_questions.md")
B5_TEXT = {}
with open(B5_FILE, encoding="utf-8") as fh:
    for line in fh:
        m = re.match(r"\| ([SBCDEFG]\d+) \| (.+?) \|", line)
        if m:
            B5_TEXT[m.group(1)] = m.group(2)
assert set(CODE_ROWS) <= set(B5_TEXT), set(CODE_ROWS) - set(B5_TEXT)

# ---------------------------------------------------------------------------------------------------------------------
# Source items for the open-questions table: id -> (short label, citation). A "(part)" use cites the item with a suffix.
# ---------------------------------------------------------------------------------------------------------------------
ITEMS: OrderedDict[str, str] = OrderedDict()


def item(iid, label, cite):
    """Register a source item: id -> (short label, citation)."""
    assert iid not in ITEMS, iid
    ITEMS[iid] = (label, cite)


S1 = "research/Q1/SUMMARY.md"
for i, (lab, txt) in enumerate(
    [
        ("no measured drift rate", "no measured drift rate for any scanner left without OEM service"),
        ("no OEM tolerance + interval pair", "no OEM tolerance + interval pair for any NXT class (c) calibration"),
        ("BaseLiner/GridMapper licences", "whether BaseLiner/GridMapper needs licences or ASML contact"),
        ("λ", "how often major interruptions happen per tool-quarter (λ)"),
        ("who in China can do the set-up", "who in China can perform post-interruption set-up calibration"),
        ("no Chinese third party servicing NXT", "no Chinese third party verifiably servicing NXT immersion tools"),
        ("no Chinese-fab uptime or overlay figure", "no uptime or overlay figure for any Chinese fab"),
        ("whole-tool evidence points both ways", "whole-tool evidence points both ways and is not quantified"),
    ],
    1,
):
    item(f"Q1S2.{i}", f"Q1 SUMMARY 2: {lab}", f"{S1}#2 What remains unknown ({txt})")
for i in range(1, 6):
    item(f"Q1S4.{i}", f"Q1 SUMMARY 4 q{i}", f"{S1}#4 Five questions only interviews can answer (question {i})")
for rid, lab in [
    ("R5-31", "identify CNAS's unnamed expert or basis"),
    ("R5-33", "basis of CTS's ~97% to ~90% availability"),
    ("R5-32", "basis for AEI's 'indefinitely'"),
    ("R5-39", "basis of the 'weeks or months' decline quote"),
    ("R5-20", "Nikon paper as a tolerance + interval pair"),
    ("R5-08", "TSMC/ASML paper: drift series and recalibration intervals"),
    ("R5-30", "did any non-ASML firm respond and qualify"),
    ("R5-38", "uptime reports from Chinese fabs"),
    ("R5-34", "FT's third-party upgrades: who, recalibrated, against what reference"),
    ("R5-37", "whether overlay or yield signatures reveal non-OEM upgrades"),
    ("R5-35", "fab-level denial of service and parts flows"),
    ("R5-15", "how far gas/energy stability runs when refills or PM are missed"),
    ("R5-17", "chamber end of life gradual or a cliff"),
    ("R5-10", "whether the fab can see table wear coming"),
]:
    item(f"Q1T.{rid}", f"Q1 target {rid} why ({lab})", f"research/Q1/interview_targets.csv#{rid} (why_relevant: {lab})")
for code in sorted(CODE_ROWS, key=lambda c: ("SBCDEF".index(c[0]), int(c[1:]))):
    item(f"B5.{code}", f"B5 {code}", f"sourcing/B5_interview_questions.md#{code} (cited in research/Q1/interview_targets.csv by {', '.join(CODE_ROWS[code])})")
for n in range(1, 15):
    item(f"Q2IQ.{n}", f"Q2 q{n}", f"research/Q2/interview_questions.md#{n}")
S2 = "research/Q2/SUMMARY.md#The biggest remaining uncertainty"
item("Q2S.op", "Q2 SUMMARY: SMIC's operating point", f"{S2} (SMIC's operating point)")
item("Q2S.sys", "Q2 SUMMARY next in line: systematic offset or scatter", f"{S2} (next in line: systematic offset or scatter)")
item(
    "Q2S.layers",
    "Q2 SUMMARY next in line: critical-layer count, one or two layers dominating",
    f"{S2} (next in line: overlay-critical layer count and whether one or two layers dominate)",
)
item("Q2S.cxmt", "Q2 SUMMARY next in line: CXMT window gap", f"{S2} (next in line: CXMT spec-based against bottom-up window)")
for n in range(1, 17):
    item(f"Q3IQ.{n}", f"Q3 q{n}", f"research/Q3/interview_questions.md#{n}")
for n in range(1, 7):
    item(f"Q3S.{n}", f"Q3 SUMMARY uncertainty {n}", f"research/Q3/SUMMARY.md#Biggest remaining uncertainties ({n})")
item(
    "Q3S.first",
    "Q3 SUMMARY implications: interview on whole-tool and parts channels first",
    "research/Q3/SUMMARY.md#Implications for the model (reach and derate unsourced: interview on those first)",
)
item("Q3S.struct", "Q3 SUMMARY implications: structural point on donor pools", "research/Q3/SUMMARY.md#Implications for the model (check one structural point)")
for n in range(1, 17):
    item(f"Q4IQ.{n}", f"Q4 q{n}", f"research/Q4/interview_questions.md#{n}")
for n in range(1, 7):
    item(f"Q4S.{n}", f"Q4 SUMMARY uncertainty {n}", f"research/Q4/SUMMARY.md#Biggest remaining uncertainties ({n})")
for x in ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "B1", "B2", "B3", "C1", "C2", "C3", "C4", "D1", "D2", "D3"]:
    item(f"Q5E.{x}", f"Q5 elicitation {x}", f"research/Q5/elicitation_protocol.md#4 Target questions ({x})")
for n in range(1, 5):
    item(f"Q5C.{n}", f"Q5 SUMMARY caveat {n}", f"research/Q5/SUMMARY.md#Caveats ({n})")
item("Q5C.live", "Q5 SUMMARY: next live data point", "research/Q5/SUMMARY.md#Caveats (next live data point)")
for n in range(1, 15):
    item(f"Q6IQ.{n}", f"Q6 q{n}", f"research/Q4/Q6/interview_questions.md#{n}")
for n in range(1, 6):
    item(f"Q6S.{n}", f"Q6 SUMMARY uncertainty {n}", f"research/Q4/Q6/SUMMARY.md#Biggest uncertainties ({n})")
for n in range(1, 15):
    item(f"Q7IQ.{n}", f"Q7 q{n}", f"research/Q7/interview_questions.md#{n}")
for n in range(1, 6):
    item(f"Q7S.{n}", f"Q7 SUMMARY uncertainty {n}", f"research/Q7/SUMMARY.md#Biggest uncertainties ({n})")
item("Q7S.limits", "Q7 SUMMARY limits: back-end consumables not examined", "research/Q7/SUMMARY.md#The record: Limits (back-end consumables were not examined)")
item("Q7S.facility", "Q7 SUMMARY: facility-layer caveats", "research/Q7/SUMMARY.md#Does the bill reach bonders and thinning tools? (facility layer: caveats)")
item(
    "Q7S.country",
    "Q7 SUMMARY: countrywide layer, two open readings",
    "research/Q7/SUMMARY.md#Does the bill reach bonders and thinning tools? (countrywide layer: two open readings)",
)
P6 = "docs/reorg/p6status_completed.md#7 Top 10 Sobol parameters, and questions for Quinn"
GAP_ROWS = [
    "Rest of the fleet: scanner uptime fade not node-scaled",
    "Process tools keep node_x",
    "Q1's centrals as modes or medians",
    "Bonder donor reach under decision 7",
    "Fold against hold under late certification",
    "SMIC etch diversion in place",
    "fleet.logic.ai_hbm_share narrower than the grade-C rule",
]
for n in range(1, 8):
    item(f"P6.{n}", f"phase 6 question {n}", f"{P6} (Questions for Quinn {n})")
    item(f"GAP4.{n}", f"GAP_LIST 4 row {n}", f"docs/GAP_LIST.md#4 Structure (open questions, not ranked): {GAP_ROWS[n - 1]}")

# ---------------------------------------------------------------------------------------------------------------------
# Open questions. Each: key, question (one sentence), kind, blocks, params, items (ids; "id|part" cites part of an item), note.
# ---------------------------------------------------------------------------------------------------------------------
OQS: list[dict] = []


def oq(key, question, kind, blocks, params, items, note=""):
    """Register an open question after checking its kind, parameters and source items."""
    assert kind in ("interview", "data", "structural", "decision for Quinn"), kind
    for p in params:
        check_param(p)
    for i in items:
        assert i.split("|")[0] in ITEMS, i
    OQS.append(dict(key=key, question=question, kind=kind, blocks=blocks, params=params, items=items, note=note))


DRIFT = "svc.scanner_q1.*.drift_q"
RECAL = "svc.scanner.*.recal"
III_A = "[regime iii-a: overlay step when the loop software stops (Q1 SUMMARY 5)]"
SMIC_DIV = "[SMIC etch diversion in place: stockpiled US tools moved between lines]"
UPTIME_ROWS = [
    "svc.scanner_q1.light_source.drift_q",
    "svc.scanner_q1.lens_heating_up.drift_q",
    "svc.scanner_q1.welle_up.drift_q",
    "svc.scanner_q1.immersion_up.drift_q",
    "svc.scanner_q1.handling.drift_q",
    "svc.scanner_q1.setup_up.drift_q",
    "svc.scanner_q1.matching_up.drift_q",
    "svc.scanner_q1.diagnostics.drift_q",
]

# ---- Q1: SUMMARY sections 2 and 4, and asks in the interview list's why column -----------------------------------------
oq(
    "Q1_p",
    "After a wafer-table, WELLE or alignment-module swap on an NXT:1980i, what does the set-up calibration need (ASML reference "
    "wafers, service software, machine-constant access), could a fab or ex-ASML team in China do it, and to what overlay?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.setup.p_central", "svc.scanner_q1.setup.yield_loss", "svc.scanner_q1.setup.hours", "litho.stage_optics.r_keep"],
    ["Q1S4.1", "Q1S2.5", "B5.B14"],
    "Q1 SUMMARY calls this question p, the parameter the bracket hinges on.",
)
oq(
    "Q1_licence",
    "Does BaseLiner/GridMapper (or any NXT routine) check a licence, a dongle, a time limit or an ASML connection, and what "
    "stops working, and after how long, if the tool or its server is cut off from ASML?",
    "interview",
    ["Q1"],
    ["brick.possible", "brick.exposed_share", "brick.delay_q", III_A],
    ["Q1S4.2", "Q1S2.3", "B5.C1", "B5.C2", "B5.C3"],
)
oq(
    "Q1_lambda",
    "How many major interruptions (part swaps needing re-qualification) does an NXT:1980i see per year, and what sets them off: "
    "counters, conditions or failures?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.setup.lambda_q"],
    ["Q1S4.3", "Q1S2.4"],
    "No list names a respondent for λ: Q1 targets cited for B5 B1, B8, B14 and D6 (chamber ageing, table wear, set-up after a swap, "
    "module replacement intervals: all about part swaps) are linked to it as respondents.",
)
oq(
    "Q1_drift",
    "With the stability loop running but no OEM calibration, which overlay, focus or CD terms drift out first, at roughly what nm "
    "per month, and how long until a 2.5 nm matched-overlay layer goes out of spec?",
    "interview",
    ["Q1", "Q2"],
    [DRIFT],
    ["Q1S4.4", "Q1S2.1", "Q2IQ.13", "B5.S1", "B5.S4", "B5.D2"],
    "Q2 q13 asks the same rate as nm of OPO per quarter (after a missed PM, a lens or stage intervention, or worn matched reference "
    "wafers) and replaces grade-D Q2-D-011. Subsystem-specific B5 questions (B1, B2, B5, B7-B12, B15, B16) are separate rows, {B5_B1} to {B5_B16}.",
)
oq(
    "Q1_pm",
    "What does ASML's roughly semiannual PM on an NXT actually contain, and which of its items can't be done by fab staff (references, tooling, software)?",
    "interview",
    ["Q1"],
    [DRIFT, RECAL],
    ["Q1S4.5", "B5.S2", "B5.S3", "B5.S6"],
    "B5 notes that S2 (the fab's own routine) against S3 (the OEM's work on top) tests the table's main assumption.",
)
oq(
    "Q1_tolint",
    "Is there an OEM tolerance + interval pair for any NXT class (c) calibration, from which a tolerance ÷ interval bound on drift could be formed?",
    "data",
    ["Q1"],
    [DRIFT],
    ["Q1S2.2", "Q1T.R5-20", "Q1T.R5-08"],
    "Classed as data: the R5-08 and R5-20 papers (SPIE 7971, 7973) are the named candidates and are not yet read; their authors are the interview fallback.",
)
oq(
    "Q1_cn_servicers",
    "Which Chinese firms service immersion scanners today, how many field engineers do they (and Chinese third-party "
    "etch servicers) have, and on how many tools have they worked?",
    "interview",
    ["Q1", "Q3"],
    ["service.scanner.cover", "service.scanner.cover_growth_q", "service.scanner.cover_max", "service.etch.cover"],
    ["Q1S2.6", "B5.E3", "Q1T.R5-30", "Q3IQ.6|field-engineer headcount"],
    "Q3 q6 is split: its headcount half is here, its service-priority half is {Q3_6}.",
)
oq(
    "Q1_cn_fab_figures",
    "What uptime and overlay do Chinese fabs' immersion scanners actually achieve, given that no figure exists for any Chinese fab?",
    "interview",
    ["Q1"],
    ["curve.n2.*", "[uptime baseline of Chinese fabs' scanners]"],
    ["Q1S2.7", "Q1T.R5-38"],
    "Related, not merged: Q2's operating-point questions {Q2_2} (OPO actually run) and {Q2_4} (litho- or defect-limited).",
)
oq(
    "Q1_whole_tool",
    "Does an immersion fleet left without OEM service fade slowly (Russia's dry fleet was still buying parts about 2 years "
    "after the cut-off) or within about a year (CNAS, Bloomberg 2024, Xueqiu), and does the loss come as slow drift across every tool, "
    "tools going hard down one by one, or stable years and then a cliff?",
    "interview",
    ["Q1"],
    [DRIFT, "svc.scanner_q1.coupling.U", "svc.scanner_q1.coupling.r"],
    ["Q1S2.8", "B5.D3", "B5.D11"],
    "B5 D11 (any immersion scanner that ran more than six months with no OEM support, and what happened) is the case-finding form of the same question.",
)
oq(
    "Q1_basis",
    "What is the basis of the published whole-tool fade statements: the unnamed expert behind CNAS's 'maintenance about every "
    "six months' and 'significantly degrade DUVi fleet in just a year', CTS's availability dip from ~97% to ~90%, AEI's 'indefinitely', "
    "and the 'process of decline over weeks or months' quoted by Reuters?",
    "interview",
    ["Q1"],
    [DRIFT],
    ["Q1T.R5-31", "Q1T.R5-33", "Q1T.R5-32", "Q1T.R5-39"],
    "Q1's list calls identifying CNAS's expert or its basis 'the highest-value single question in the project' (R5-31). Related, "
    "not merged: {Q1_whole_tool} (whole-tool fade).",
)

# ---- Q1's interview list, by B5 question code (sourcing/B5_interview_questions.md) ---------------------------------------
oq(
    "B5_B1",
    "Between chamber swaps, how do dose and energy stability change as a light-source chamber ages, and how far past its pulse "
    "count can a chamber run before the scanner rejects the beam?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.light_source.drift_q", "svc.scanner_q1.dose.drift_q", "litho.light_src.mean_yr"],
    ["B5.B1", "Q1T.R5-15", "Q1T.R5-17"],
    "Subsystem instance of {Q1_drift}. Also informs λ ({Q1_lambda}): a chamber swap or light-source re-alignment is a major interruption.",
)
oq(
    "B5_B2",
    "How fast does bandwidth creep between line-narrowing module swaps, and does realigning the module need Cymer or Gigaphoton tools?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.bandwidth.drift_q", "svc.scanner.bandwidth.recal", "litho.light_src.r_keep"],
    ["B5.B2"],
    "Subsystem instance of {Q1_drift}.",
)
oq(
    "B5_B5",
    "Can the fab calibrate lens- and reticle-heating models for a new reticle or illumination setting with the software it has, with no OEM help?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.lens_heating.drift_q", "svc.scanner_q1.lens_heating_up.drift_q", "svc.scanner.lens.recal"],
    ["B5.B5"],
)
oq(
    "B5_B7",
    "If the daily or weekly monitor-wafer correction keeps running, what residual wafer-stage grid error builds up that only an OEM recalibration removes?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.grid.drift_q", "svc.scanner_q1.coupling.U"],
    ["B5.B7"],
    "Subsystem instance of {Q1_drift}.",
)
oq(
    "B5_B8",
    "How many wafers or months before wafer-table wear shows in overlay or focus, and is cleaning or a swap the fix?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.table.drift_q", "svc.scanner_q1.clamp.drift_q", "svc.scanner_q1.setup.lambda_q"],
    ["B5.B8", "Q1T.R5-10"],
    "A table swap triggers the set-up gate, so the answer also informs λ ({Q1_lambda}).",
)
oq("B5_B9", "What drifts in the reticle stage and clamp without a part failing?", "interview", ["Q1"], ["svc.scanner_q1.reticle.drift_q"], ["B5.B9"])
oq(
    "B5_B10",
    "How long does the level sensor's focus calibration hold, and what reference does resetting it need?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.level.drift_q", "svc.scanner.sensors.recal"],
    ["B5.B10"],
)
oq(
    "B5_B11",
    "How long does the alignment sensor and its baseline hold calibration without the OEM?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.alignment.drift_q", "svc.scanner.sensors.recal"],
    ["B5.B11|first half"],
    "B5 B11 is split: its second half (what third-party teams managed when they fitted alignment sensors on NXT:1980i tools) is in {B5_E4}.",
)
oq(
    "B5_B12",
    "How fast do defects rise as the immersion hood fouls, and is cleaning it a fab task?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.immersion.drift_q", "svc.scanner_q1.immersion_up.drift_q", "svc.scanner.immersion.recal"],
    ["B5.B12"],
)
oq(
    "B5_B15",
    "How long does a scanner fleet stay matched to 2.5 nm without OEM matching, and how much capacity is lost if each critical "
    "layer pair is tied to one tool and chuck instead?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.matching.drift_q", "svc.scanner_q1.matching_up.drift_q"],
    ["B5.B15"],
    "Its first half overlaps {Q1_drift} (time until a 2.5 nm matched-overlay layer goes out of spec); kept for the "
    "matching rows and the capacity question. Related: {Q2_3} (chuck-dedicated critical layers at SMIC).",
)
oq(
    "B5_B16",
    "What share of a scanner's unscheduled downs does the on-site team close alone, and for the rest, how much longer does repair "
    "take with no escalation, or is it never fixed?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.diagnostics.drift_q", "svc.scanner.diagnostics.recal"],
    ["B5.B16"],
)
oq(
    "B5_S5D4",
    "Does performance lost without service show up as downtime and slower throughput, as lost yield, or as rework, and how much of "
    "an overlay or focus excursion is caught at inspection and reworked rather than lost from final yield?",
    "interview",
    ["Q1"],
    [DRIFT, "[split of scanner drift between uptime, yield and rework]"],
    ["B5.S5", "B5.D4"],
    "B5: 'S5 and D4 split it between uptime and yield'.",
)
oq(
    "B5_S7",
    "What share of a subsystem's drift could a good Chinese team (fab staff, former OEM engineers, a third-party firm) correct on "
    "its own, today and after two years of practice?",
    "interview",
    ["Q1"],
    [
        RECAL,
        "svc.etch.*.recal",
        "service.scanner.cover",
        "service.scanner.cover_growth_q",
        "service.scanner.cover_max",
        "service.etch.cover",
        "service.etch.cover_growth_q",
    ],
    ["B5.S7"],
    "B5 asks S1-S8 for every scanner subsystem and, in Part F, for etch, deposition and metrology; hence both sets of rows.",
)
oq(
    "B5_S8D5",
    "How much sooner would the same drift make a scanner unusable for 7 nm-class multipatterning than for 28 nm work, and at what "
    "point is a tool no good for critical multipatterning layers but still fine for looser layers?",
    "interview",
    ["Q1"],
    ["curve.n2.*", "curve.n28.*", "svc.scanner_q1.immersion.node_x"],
    ["B5.S8", "B5.D5"],
    "Both are B5's node-sensitivity questions. Related, not merged: {P6_1} (node-scaling of the rest's uptime fade).",
)
oq(
    "B5_C4",
    "If the routine correction loops (monitor-wafer baseline, lens-heating calibration) stopped, how many days or weeks until a tool "
    "is out of specification for 7 nm-class layers, and for 28 nm layers?",
    "interview",
    ["Q1"],
    [III_A, "curve.n2.*", "curve.n28.*"],
    ["B5.C4"],
    "Related, not merged: {Q1_licence} (whether the loops can stop).",
)
oq(
    "B5_C5",
    "Does the scanner check that a module is a genuine, paired part (serial numbers, signed firmware)?",
    "interview",
    ["Q1"],
    ["litho.light_src.r_keep", "litho.stage_optics.r_keep", "litho.gen_spares.r_keep", "realloc.parts.yield"],
    ["B5.C5"],
)
oq(
    "B5_C6",
    "With no software updates, what can a fab no longer do with its scanners: hold the current node, or only move to the next one?",
    "interview",
    ["Q1"],
    ["[scanner software-updates row, left out in phase 6 as a brake on node progress]"],
    ["B5.C6"],
)
oq(
    "B5_D1",
    "On a serviced NXT:1980-class tool, what are typical availability and unscheduled hours a month, and what share of scheduled hours is done by ASML staff?",
    "interview",
    ["Q1"],
    ["svc.scanner_q1.diagnostics.drift_q", "service.local_cover", "[availability baseline of a serviced NXT]"],
    ["B5.D1"],
)
oq(
    "B5_D6",
    "Ranking scanner modules by how soon they stop a tool with no replacement, what is the usual replacement interval of the top five?",
    "interview",
    ["Q1"],
    ["litho.light_src.mean_yr", "litho.stage_optics.mean_yr", "litho.gen_spares.mean_yr", "svc.scanner_q1.setup.lambda_q"],
    ["B5.D6"],
    "Replacement intervals also inform λ ({Q1_lambda}), the rate of part swaps that need re-qualification.",
)
oq(
    "B5_D7",
    "Can anyone outside Cymer or Gigaphoton rebuild a laser chamber or line-narrowing module to specification, and what stops them?",
    "interview",
    ["Q1"],
    ["litho.light_src.r_keep"],
    ["B5.D7"],
)
oq(
    "B5_D8",
    "What share of failed scanner modules goes back for repair, where is it repaired, and what can the Beijing repair centre repair alone?",
    "interview",
    ["Q1"],
    ["litho.light_src.r_keep", "litho.stage_optics.r_keep", "litho.gen_spares.r_keep", "stock.cover_months"],
    ["B5.D8"],
)
oq(
    "B5_D9",
    "How many months of scanner spares does a large Chinese fab hold, and which modules have no spare on site?",
    "interview",
    ["Q1"],
    ["stock.cover_months", "stock.dedicated_months"],
    ["B5.D9"],
)
oq(
    "B5_E1",
    "Roughly how many of ASML's staff in China are field or support engineers, and how many could do second-line work alone?",
    "interview",
    ["Q1"],
    ["service.local_cover", "service.scanner.cover"],
    ["B5.E1"],
)
oq(
    "B5_E2",
    "If ASML had to stop, what share of its China field and support staff would move to a Chinese fab or service firm, and how soon?",
    "interview",
    ["Q1"],
    ["service.local_cover", "service.local_lag_q", "service.scanner.cover_growth_q", "service.scanner.cover_max"],
    ["B5.E2"],
)
oq(
    "B5_E4",
    "What have Chinese and third-party teams achieved on NXT immersion tools (stage, lens and alignment-sensor swaps, as in the FT's "
    "report of upgraded NXT:1980i tools), against what reference were the modules recalibrated, and what could they not do?",
    "interview",
    ["Q1"],
    [RECAL, "svc.scanner_q1.setup.p_central", "litho.stage_optics.r_keep"],
    ["B5.E4", "B5.B11|second half", "Q1T.R5-34", "Q1T.R5-37"],
)
oq(
    "B5_E5",
    "How long does it take to train an engineer to work alone on an NXT immersion tool?",
    "interview",
    ["Q1"],
    ["service.scanner.cover_growth_q", "default.group.service_learn_q"],
    ["B5.E5"],
)
oq(
    "B5_E7",
    "How many scanners can one experienced engineer keep running?",
    "interview",
    ["Q1"],
    ["service.scanner.cover", "service.scanner.cover_max"],
    ["B5.E7"],
)
oq(
    "B5_E8",
    "If a ban covered only named advanced fabs, how easily could parts, reference wafers or people from a legacy fab reach those tools?",
    "interview",
    ["Q1"],
    ["litho.covered_share", "scenario.cut_effectiveness"],
    ["B5.E8", "Q1T.R5-35"],
)
oq(
    "B5_F4",
    "At the Chinese advanced fabs, what happened to etch and deposition uptime and chamber matching in the first year after US "
    "vendor staff left in October 2022, and by the third year?",
    "interview",
    ["Q1"],
    ["etch.service_loss", "etch.service_tau_q", "svc.etch.chamber.drift_q", "default.group.service_learn_q"],
    ["B5.F4"],
)
oq(
    "B5_F5",
    "Who now does the etch, deposition and metrology service work at those fabs: fab engineers, former OEM staff at local firms, "
    "Japanese or Korean vendors, or nobody?",
    "interview",
    ["Q1"],
    ["service.etch.cover", "service.etch.cover_growth_q"],
    ["B5.F5"],
)
oq(
    "B5_F6",
    "Which etch and deposition service tasks proved hardest to replace: routine maintenance, chamber requalification, process "
    "tuning after a part change, software, or metrology calibration?",
    "interview",
    ["Q1"],
    ["svc.etch.chamber.drift_q", "svc.etch.rf.drift_q", "svc.etch.software.drift_q"],
    ["B5.F6"],
)
oq(
    "B5_F10",
    "Is the loss from missing etch service a one-off hit that is learned away, or does it keep growing as chambers age?",
    "interview",
    ["Q1"],
    ["default.group.service_recover", "default.group.service_learn_q", "etch.service_tau_q"],
    ["B5.F10"],
)
oq(
    "B5_F11",
    "How long can inspection and overlay metrology tools hold calibration without the vendor, and what does a fab lose first when they drift?",
    "interview",
    ["Q1"],
    ["svc.hbm_other.process.drift_q", "hbm_metro.service_loss", "hbm_metro.service_tau_q"],
    ["B5.F11"],
)

# ---- Q2 ------------------------------------------------------------------------------------------------------------------
N23 = ["curve.n2.*", "curve.n3.*"]
oq(
    "Q2_1",
    "On a 7nm-class DUV multipatterning flow (N7, or an N+2 analogue), what is the on-product overlay spec for the tightest layers "
    "(M0/M1 cut and block masks, V0/V1, the gate cut), and is it quoted as mean + 3σ or as 3σ?",
    "interview",
    ["Q2"],
    N23,
    ["Q2IQ.1"],
)
oq(
    "Q2_2",
    "What OPO is actually run on those layers after etch with full high-order corrections, and how does it differ between "
    "NXT:1980i-class and 2050i/2100i-class tools?",
    "interview",
    ["Q2"],
    N23,
    ["Q2IQ.2"],
)
oq(
    "Q2_3",
    "At SMIC N+2 and N+3, are the overlay-critical layers exposed on NXT:2050i or on NXT:1980i with matched-machine correction, and "
    "are critical layers chuck-dedicated?",
    "interview",
    ["Q2"],
    N23 + ["svc.scanner_q1.matching.drift_q", "svc.scanner_q1.matching_up.drift_q"],
    ["Q2IQ.3"],
)
oq(
    "Q2_4",
    "When yield is lost on a 7nm-class DUV multipatterning flow, what share is overlay or EPE, defectivity or parametric, and is "
    "SMIC's 30–40% Ascend yield litho-limited or defect-limited?",
    "interview",
    ["Q2"],
    N23 + ["[SMIC operating-point reading: defect- or litho-limited (model.smic_op slice)]"],
    ["Q2IQ.4", "Q2S.op"],
    "Q2 SUMMARY's biggest remaining uncertainty; {Q2_1} to {Q2_3} also bear on it.",
)
oq(
    "Q2_5",
    "Does die-level overlay failure begin roughly at the OPO spec, as CTS's 'window = spec' reading has it, and how steep is the "
    "curve: does a 3 → 4 nm OPO rise on a 650 mm² die cut overlay yield by about 28 points, or nearer 5–10?",
    "interview",
    ["Q2"],
    ["curve.*"],
    ["Q2IQ.5"],
)
oq(
    "Q2_6",
    "How many overlay-critical exposures does a 7nm-class all-DUV flow have, and how many does SMIC N+3 have (is CTS's count of 38 at 7nm reasonable)?",
    "interview",
    ["Q2"],
    N23,
    ["Q2IQ.6", "Q2S.layers|layer count"],
)
oq(
    "Q2_7",
    "Is overlay loss dominated by one or two layers, as CTS's experts say, and which: the M0 cut, V0, the gate cut, or the contact to gate?",
    "interview",
    ["Q2"],
    N23,
    ["Q2IQ.7", "Q2S.layers|one or two layers dominating"],
)
oq(
    "Q2_8",
    "For SAQP metal with cut masks, does a cut's EPE include the full overlay or about half of it, and what tip-to-tip and "
    "via-enclosure margins do the N+2 and N+3 design rules carry?",
    "interview",
    ["Q2"],
    N23,
    ["Q2IQ.8"],
)
oq(
    "Q2_9",
    "For DRAM (1z, CXMT G4), which layers are overlay-critical, what are their OPO specs, and does array repair recover "
    "overlay-driven failures (the spec-based window is 3.4 nm, the bottom-up one 1.2 nm)?",
    "interview",
    ["Q2"],
    ["curve.g4.*"],
    ["Q2IQ.9", "Q2S.cxmt"],
)
oq(
    "Q2_10",
    "What is the usable DOF at 5% exposure latitude on the tightest N+2 and N+3 layers, and the total on-product focus budget (3σ) including topography?",
    "interview",
    ["Q2"],
    ["curve.n2.focus.beta", "curve.n2.focus.d50", "curve.n3.focus.beta", "curve.n3.focus.d50"],
    ["Q2IQ.10"],
)
oq(
    "Q2_11",
    "How sensitive is CD to laser bandwidth (E95) and dose on those layers, and is about 3 nm of CD per 100 fm a fair figure?",
    "interview",
    ["Q2"],
    ["curve.n2.cd.beta", "curve.n2.cd.d50", "curve.n3.cd.beta", "curve.n3.cd.d50", "svc.scanner_q1.bandwidth.drift_q", "svc.scanner_q1.dose.drift_q"],
    ["Q2IQ.11"],
)
oq(
    "Q2_12",
    "Which scanner drifts do the fab's own loops (APC, BaseLiner on the fab's monitor wafers) remove fully and which leave a "
    "residual, and does that residual behave like a systematic offset (the linear variant) or scatter (the RSS variant)?",
    "interview",
    ["Q2"],
    ["[overlay drift mode: RSS default or linear variant (model.overlay_mode)]", "curve.n2.*", "svc.scanner_q1.coupling.U"],
    ["Q2IQ.12", "Q2S.sys"],
    "The choice moves the halving point by about 2× (Q2).",
)
oq(
    "Q2_14",
    "How long can a fab run on its own reference wafers and calibration recipes before matched-machine overlay drifts measurably, "
    "and can those references be remade without ASML?",
    "interview",
    ["Q2"],
    ["svc.scanner_q1.coupling.r", "svc.scanner_q1.coupling.U"],
    ["Q2IQ.14"],
)

# ---- Q3 ------------------------------------------------------------------------------------------------------------------
oq(
    "Q3_1",
    "How long does a Chinese team take to de-install, move, install and requalify an NXT:1980i to production overlay without ASML, "
    "what overlay, throughput or yield loss follows, and has it been done between operating fabs since 2022?",
    "interview",
    ["Q3"],
    ["realloc.tools.lag_q", "realloc.tools.derate", "realloc.tools.reach"],
    ["Q3IQ.1", "Q3S.3|scanners", "Q3S.first|whole tools"],
    "Q3 SUMMARY: interview on the whole-tool and parts channels first.",
)
oq(
    "Q3_2",
    "How many weeks does requalifying a moved etch or deposition chamber (Lam, TEL, AMAT, AMEC) take, with what yield or uptime "
    "loss, and is deposition slower than etch?",
    "interview",
    ["Q3"],
    ["realloc.tools.lag_q.etch", "realloc.tools.reach.etch"],
    ["Q3IQ.2", "Q3S.3|etch chambers"],
)
oq(
    "Q3_3",
    "Do Chinese fabs strip running mature-line tools for modules (stages, lenses, sensors, laser chambers, ESCs, RF generators), how "
    "many tools would a fab give up as parts donors, and what share of harvested parts work after transfer?",
    "interview",
    ["Q3", "Q1"],
    ["realloc.parts.reach", "realloc.parts.lag_q", "realloc.parts.ramp_q", "realloc.parts.ceiling", "realloc.parts.reach.etch", "realloc.parts.yield"],
    ["Q3IQ.3", "Q3S.4", "B5.D10", "Q3S.first|parts"],
    "B5 D10 (how many scanners out of 20 a fab would give up as parts donors each year) asks the donor side of the same channel.",
)
oq(
    "Q3_4",
    "In the SiEn / Pensun / Huawei Dongguan → SMIC SN2 transfer (2024Q4-2025Q1), how many etch, deposition and metrology tools of "
    "which vendors moved, how long from arrival to production, and were any pulled from running lines or left unused at the donors?",
    "interview",
    ["Q3"],
    ["realloc.tools.lag_q.etch", "realloc.tools.reach.etch", "idle.etch.share", SMIC_DIV],
    ["Q3IQ.4"],
    "Related, not merged: {P6_6} (a diversion-in-place row for SMIC's etch).",
)
oq(
    "Q3_5",
    "How does SMIC split N+2/N+3 starts between HiSilicon, other AI designers and phone SoCs, who decides, and how fast can the split change?",
    "interview",
    ["Q3"],
    ["realloc.mix.*", "fleet.logic.ai_use_share"],
    ["Q3IQ.5", "Q3S.6|mix reach and ceiling"],
)
oq(
    "Q3_6",
    "Are domestic servicers, Huawei-network engineers or SiCarrier staff sent to SMIC SN1/SN2 and CXMT first?",
    "interview",
    ["Q3"],
    ["realloc.service.*"],
    ["Q3IQ.6|service priority", "Q3S.6|service reach"],
    "Q3 q6 is split: its headcount half is merged into {Q1_cn_servicers}.",
)
oq(
    "Q3_7",
    "Has any ministry or local list since 2022 ranked fabs or AI lines for resist, specialty gas or chamber kits, like the 2022 Shanghai key-enterprise list?",
    "interview",
    ["Q3"],
    ["realloc.consumables.*", "realloc.intensity"],
    ["Q3IQ.7", "Q3S.6|intensity"],
)
oq(
    "Q3_8",
    "Is there a stated or informal floor on mature-node and commodity-DRAM output (contracts, auto and industrial supply, export "
    "earnings) that would limit stripping the rest of the fleet?",
    "interview",
    ["Q3"],
    ["realloc.rest_floor"],
    ["Q3IQ.8", "Q3S.6|rest floor"],
)
oq(
    "Q3_9",
    "How many etch, deposition, track and metrology tools are at SMIC SN1/SN2, CXMT Hefei and Beijing, PXW and SwaySure, and what is "
    "the etch-to-scanner ratio on SMIC's N+2 line (against 3.9 at Hua Hong Wuxi Fab 7)?",
    "interview",
    ["Q3"],
    ["fleet.etch.ai_fab_share", "etch.headroom"],
    ["Q3IQ.9", "Q3S.1"],
)
oq(
    "Q3_10",
    "Is SMIC SN's litho capacity really about 85k FinFET wpm against 20-45k output, and which group binds: etch, deposition, metrology, or parts and service?",
    "interview",
    ["Q3"],
    ["smic.litho.headroom", "idle.logic.share"],
    ["Q3IQ.10"],
)
oq(
    "Q3_11",
    "How many tools of each idle kind (crated or warehoused, installed but not released, running below capacity) are at SMIC SN, "
    "CXMT, Pensun, SiEn and Huawei Dongguan, and how much of SMIC's RMB 69bn Shanghai construction-in-progress is SN equipment awaiting "
    "qualification?",
    "interview",
    ["Q3"],
    ["idle.logic.share", "idle.etch.share", "idle.hbm.share", "fleet.import_qual_lag_q"],
    ["Q3IQ.11"],
)
oq(
    "Q3_12",
    "Which fabs hold the ~164 NXT:1980i-priced immersion scanners CTS cannot place (SMIC Jingcheng, SMIC Lingang, Huali Fab 5/6, unknown advanced lines)?",
    "interview",
    ["Q3"],
    ["fleet.logic.ai_fab_share", "fleet.logic.ai_hbm_share"],
    ["Q3IQ.12", "Q3S.2"],
    "fleet.logic.ai_hbm_share added: it is derived from the same CTS allocation (Q3 handoff, fleet split).",
)
oq(
    "Q3_13",
    "How long does qualification take at SMIC and CXMT for a new tool of a known model on an existing line, for a relocated tool, "
    "and for a domestic tool replacing a US one?",
    "interview",
    ["Q3"],
    ["fleet.import_qual_lag_q", "realloc.tools.lag_q.etch", "etch.qual_lag_q"],
    ["Q3IQ.13"],
)
oq(
    "Q3_14",
    "Where are CXMT's HBM TSV etch, thinning and TC-bonding tools, how many are there and from whom (who stacks CXMT's HBM, on what "
    "tools), and how many commodity-DRAM wafers a month could CXMT switch to HBM within four quarters?",
    "interview",
    ["Q3", "Q7"],
    [
        "hbm_tsv.N_W0",
        "hbm_thin.N_W0",
        "hbm_bond.N_W0",
        "hbm.bond.share_kr",
        "hbm.bond.share_jp",
        "hbm.bond.share_us",
        "fleet.hbm.ai_fab_share",
        "[HBM mix lag and ramp rows (proposed realloc.mix.lag_q.hbm, realloc.mix.ramp_q.hbm)]",
    ],
    ["Q3IQ.14", "Q7S.2"],
    "Q7 SUMMARY uncertainty 2 (who stacks CXMT's HBM, on what tools) asks the same thing.",
)
oq(
    "Q3_15",
    "What is the domestic share by tool count for etch and deposition at CXMT (press: under 20%) and YMTC Phase 3 (press: over 50%)?",
    "interview",
    ["Q3"],
    ["etch.A_rel_start", "etch.A_rel_end", "etch.us_vendor_share"],
    ["Q3IQ.15"],
)
oq(
    "Q3_16",
    "Which tools did CXMT remove in its 2024 upgrade (scrapped or resold), what remains at AMS Huai'an, which ex-Dehuai tools does "
    "Rongxin run, and which Huali Fab 6 / Fab 8a orders were halted by the April 2026 letters (and are any installed without service)?",
    "interview",
    ["Q3"],
    ["idle.logic.share", "idle.etch.share", "realloc.tools.reach"],
    ["Q3IQ.16"],
)
oq(
    "Q3_struct",
    "Is it intended that parts and consumables draw donors from the AI fabs' own non-AI pool as well as from the rest, while mix "
    "uses only that pool and whole tools only the rest?",
    "structural",
    ["Q3"],
    ["realloc.parts.reach", "realloc.consumables.reach", "realloc.mix.reach", "realloc.tools.reach"],
    ["Q3S.struct"],
)

# ---- Q4 ------------------------------------------------------------------------------------------------------------------
oq(
    "Q4_1",
    "How many Ascend packages were shipped in 2025 and 2026 (H1 reported, H2 projected) by model (910B, 910C, 950PR), and what share used TSMC dies?",
    "interview",
    ["Q4"],
    ["conv.N_Z0_quarters", "conv.fu.N_Z0_quarters.T2k", "conv.stock_growth_q"],
    ["Q4IQ.1", "Q4S.2"],
)
oq(
    "Q4_2",
    "Which products make up IDC's 2.2M 'Nvidia' accelerator cards shipped into China in 2025 and the 678k in H1 2026, and so what "
    "explains the gap between IDC's and Epoch's counts?",
    "interview",
    ["Q4"],
    ["conv.N_Z0_quarters", "conv.fu.N_Z0_quarters.T2k", "[IDC-high stock variant (stock_idc_high)]"],
    ["Q4IQ.2", "Q4S.3"],
)
oq(
    "Q4_3",
    "What do Cambricon's 857,057 片 of inventory at end-2025 count (dies, chips or boards), and who are its top five customers (88.7% of sales)?",
    "interview",
    ["Q4"],
    ["conv.N_Z0_quarters"],
    ["Q4IQ.3"],
)
oq(
    "Q4_4",
    "Roughly how many A100/A800/H800/H20 does a Chinese cloud operator's fleet hold, and how many V100/T4 are still in service?",
    "interview",
    ["Q4"],
    ["conv.N_Z0_quarters", "conv.life_econ_q"],
    ["Q4IQ.4"],
)
oq(
    "Q4_5",
    "Of the >1,000 Atlas 900 A3 SuperPoDs deployed, how many went to internet firms and AI labs, to telecom operators and to "
    "government or SOE centres, and are they fully populated with 384 NPUs?",
    "interview",
    ["Q4"],
    ["conv.fu.share_new.T2k", "conv.fu.N_Z0_quarters.T2k"],
    ["Q4IQ.5", "Q4S.4"],
)
oq(
    "Q4_6",
    "What share of telecom operators' wanka clusters' capacity is rented by frontier labs, and is their >90% in-network utilisation "
    "measured by card-hours or by racks?",
    "interview",
    ["Q4"],
    ["conv.fu.share_new.T2k", "conv.use_share"],
    ["Q4IQ.6"],
)
oq(
    "Q4_7",
    "What is the largest single cluster a Chinese AI lab can train on today, at home and abroad, what share of its compute is owned, "
    "rented in China or rented abroad, and has any frontier run used smuggled Blackwell hardware?",
    "interview",
    ["Q4"],
    ["conv.fu.N_Z0_quarters.T2k", "conv.rent_stock0", "nonfab.rented.share"],
    ["Q4IQ.7"],
)
oq(
    "Q4_8",
    "How many accelerators sit in local-government 智算中心 below 1,000 cards, and what is their card-hour utilisation (assumed 0.2-0.4, after CAICT's 36.8%)?",
    "interview",
    ["Q4"],
    ["conv.use_share", "conv.fu.share_new.T2k", "[use share of the scattered, non-frontier-usable pool (proposed conv.use_share_scattered)]"],
    ["Q4IQ.8"],
)
oq(
    "Q4_9",
    "How are smuggled servers clustered after delivery: single servers to SMEs, or aggregated into 1k+ clusters for labs?",
    "interview",
    ["Q4"],
    ["conv.fu.N_Z0_quarters.T2k"],
    ["Q4IQ.9", "Q4S.1|where smuggled chips sit"],
    "Q4 calls it the largest judgement in the frontier-usable share (0.2-0.65 at N = 2k).",
)
oq(
    "Q4_10",
    "What are the field failure and replacement rates of 910B/910C NPUs and their HBM per year, compared with A100/H100 in the same halls?",
    "interview",
    ["Q4"],
    ["conv.rho_phys"],
    ["Q4IQ.10", "Q4S.5|Ascend failure rates"],
)
oq(
    "Q4_11",
    "When a Chinese cloud marks an instance family 停售 (gn5, ebmgn7vx, GN6), what happens to the chips (kept for internal use, "
    "resold, scrapped), and at what age are GPUs physically decommissioned?",
    "interview",
    ["Q4"],
    ["conv.life_econ_q", "conv.life_max_q"],
    ["Q4IQ.11", "Q4S.5|economic life"],
)
oq(
    "Q4_12",
    "What fleet age do lessors assume for economic break-even of A100/H800 servers, and has it moved since the 2025 price trough?",
    "interview",
    ["Q4"],
    ["conv.life_econ_q"],
    ["Q4IQ.12", "Q4S.5|economic life"],
)
oq(
    "Q4_13",
    "Since 2025, how many A100/V100 servers have lessors kept past their planned refresh because new chips were unavailable, and "
    "what volumes of used A100/H100 servers trade each quarter, at what prices?",
    "interview",
    ["Q4"],
    ["conv.keep_share"],
    ["Q4IQ.13"],
)
oq(
    "Q4_14",
    "How many accelerators are repaired per month across the repair trade, and what share of failed cards is recovered?",
    "interview",
    ["Q4"],
    ["conv.rho_phys"],
    ["Q4IQ.14"],
)
oq(
    "Q4_15",
    "How many compute dies does the 950PR/950DT use and on what SMIC node, and is the 960 single- or dual-die?",
    "interview",
    ["Q4"],
    ["conv.chip_growth_q"],
    ["Q4IQ.15", "Q4S.6"],
)
oq(
    "Q4_16",
    "Is the 970's FP4 rating 8 PF (HC2025) or 14 PF (Epoch's report of a revision), and which number formats will 970/980 training use?",
    "interview",
    ["Q4"],
    ["conv.chip_growth_q"],
    ["Q4IQ.16"],
)

# ---- Q5 (elicitation protocol, not sent; SUMMARY caveats) -----------------------------------------------------------------
oq(
    "Q5_A1",
    "If MATCH is enacted and takes effect (asked separately for Scenario A, S. 4281 as written, and Scenario B, the House "
    "substitute) and a truce collapse follows, what is the probability that the US softens implementation at any time within 3 years?",
    "interview",
    ["Q5"],
    ["fold.prob"],
    ["Q5E.A1"],
)
oq(
    "Q5_A2",
    "Conditional on a fold, how many quarters pass from the start of the retaliation episode to the fold taking effect, including "
    "the statute slow mode and its weight under each bill text?",
    "interview",
    ["Q5"],
    ["fold.q", "fold.q_fast", "fold.q_slow", "[fast-mode share of fold.q per bill text (proposed fold.q_fast_share)]"],
    ["Q5E.A2", "Q5C.4", "Q5C.3|statute-like group n = 4"],
    "Q5 caveat 4: the slow mode and the per-text weights are judgement and 'the first thing the expert survey should test'.",
)
oq(
    "Q5_A3",
    "Conditional on a fold, what relief fraction applies to tool shipments?",
    "interview",
    ["Q5"],
    ["fold.relief_goods", "fold.relief_goods.S4281"],
    ["Q5E.A3"],
)
oq(
    "Q5_A4",
    "Conditional on a fold, what relief fraction applies to servicing, parts and software?",
    "interview",
    ["Q5"],
    ["fold.relief_service", "[service relief per bill text (e.g. proposed fold.relief_service.HSUB)]"],
    ["Q5E.A4"],
)
oq("Q5_A5", "Conditional on a fold, what share of China's retaliation does China itself remove?", "interview", ["Q5"], ["fold.retal_relief"], ["Q5E.A5"])
oq(
    "Q5_A6",
    "Conditional on a fold, by how many extra quarters does the executive delay the start of allied controls (certifying allies "
    "late, or issuing the allied-item regulations late) beyond what it would otherwise do?",
    "interview",
    ["Q5"],
    ["fold.cert_extra_q"],
    ["Q5E.A6"],
    "Related, not merged: {P6_5} (fold against hold under late certification).",
)
oq(
    "Q5_A7",
    "Is the 2025 sequence (MOFCOM's 9 Oct package, then the 10 Nov suspension of the Affiliates Rule) a good analogue for the time to "
    "fold, and what is one disanalogy?",
    "interview",
    ["Q5"],
    ["fold.q", "fold.q_fast"],
    ["Q5E.A7"],
)
oq(
    "Q5_B1",
    "Conditional on the US folding, what is the probability that the Netherlands, or Japan, relaxes its own comparable measure?",
    "interview",
    ["Q5"],
    ["allyfold.NL.follow_prob", "allyfold.JP.follow_prob"],
    ["Q5E.B1"],
)
oq(
    "Q5_B2",
    "Conditional on following, how many quarters after the US fold does the Netherlands, or Japan, relax?",
    "interview",
    ["Q5"],
    ["allyfold.NL.follow_lag_q", "allyfold.JP.follow_lag_q"],
    ["Q5E.B2"],
)
oq(
    "Q5_B3",
    "Conditional on following, what relief fractions do the Dutch and Japanese relaxations give for goods and for service?",
    "interview",
    ["Q5"],
    ["allyfold.NL.follow_relief_goods", "allyfold.NL.follow_relief_service", "allyfold.JP.follow_relief_goods", "allyfold.JP.follow_relief_service"],
    ["Q5E.B3"],
)
oq(
    "Q5_C1",
    "If China aims retaliation at the Netherlands (or Japan) specifically and the US does not fold, what is the probability that "
    "country relaxes its own MATCH-aligned measure?",
    "interview",
    ["Q5"],
    ["allyfold.NL.solo_prob", "allyfold.JP.solo_prob"],
    ["Q5E.C1"],
)
oq(
    "Q5_C2",
    "Conditional on such a solo move, what are its lag in quarters and its relief fractions for goods and for service?",
    "interview",
    ["Q5"],
    [
        "allyfold.NL.solo_lag_q",
        "allyfold.JP.solo_lag_q",
        "allyfold.NL.solo_relief_goods",
        "allyfold.NL.solo_relief_service",
        "allyfold.JP.solo_relief_goods",
        "allyfold.JP.solo_relief_service",
    ],
    ["Q5E.C2"],
)
oq(
    "Q5_C3",
    "If the US folds and China's retaliation is also aimed at the Netherlands, what is the probability that the Netherlands eases "
    "its own MATCH-aligned controls, and how many quarters after the US fold?",
    "interview",
    ["Q5"],
    ["allyfold.NL.solo_prob_fold", "allyfold.NL.solo_after_us_q"],
    ["Q5E.C3", "Q5C.3|joint Dutch-US structure on one non-SME case"],
    "Q5 caveat 3: the joint Dutch-US structure rests on one non-SME case (Nexperia).",
)
oq(
    "Q5_C4",
    "Conditional on a fold, what is the probability that the US reimposes a comparable measure, and how many quarters until it does?",
    "interview",
    ["Q5"],
    ["allyfold.reimpose_prob", "allyfold.reimpose_lag_q"],
    ["Q5E.C4"],
)
oq(
    "Q5_D1",
    "How many quarters pass from MATCH taking effect to a negotiated US concession on tool or service controls, if one occurs?",
    "interview",
    ["Q5"],
    ["concession.q"],
    ["Q5E.D1"],
)
oq(
    "Q5_D2",
    "Conditional on a concession, what relief fractions apply to China's retaliation, to goods and to service?",
    "interview",
    ["Q5"],
    ["concession.retal_relief", "concession.relief_goods", "concession.relief_service"],
    ["Q5E.D2"],
)
oq(
    "Q5_D3",
    "Conditional on a concession, what additional share of China's tool demand becomes licensable?",
    "interview",
    ["Q5"],
    ["concession.licensed_add"],
    ["Q5E.D3"],
)
oq(
    "Q5_quiet",
    "How many quiet holds are missing from the episode table, which was found by searching for known folds and holds (their "
    "absence would push the ever-fold shares down)?",
    "data",
    ["Q5"],
    ["fold.prob"],
    ["Q5C.1"],
)
oq(
    "Q5_cluster",
    "How far do the correlated Busan and London clusters, and nine of the twelve US folds falling in 2025–26, overstate the independent evidence on US folds?",
    "data",
    ["Q5"],
    ["fold.prob", "fold.q_fast"],
    ["Q5C.2"],
)
oq(
    "Q5_live",
    "Will BIS extend the Affiliates Rule stay before it lapses on 10 Nov 2026 (the next fold observation), with the truce running to 10 Jan 2027?",
    "data",
    ["Q5"],
    ["fold.prob", "fold.q_fast"],
    ["Q5C.live"],
)

# ---- Q6 (research/Q4/Q6) ------------------------------------------------------------------------------------------------
oq(
    "Q6_1",
    "How many accelerators at each Johor, Batam and Thailand site serve China-headquartered tenants, by chip model, and how much more is contracted for 2027?",
    "interview",
    ["Q6", "Q4"],
    ["nonfab.rented.share", "nonfab.rented.growth_q", "conv.N_Z0_quarters", "conv.fu.N_Z0_quarters.T2k", "conv.rent_stock0"],
    ["Q6IQ.1", "Q6S.1", "Q4S.1|offshore stock at 2027Q1"],
    "Q6 uncertainty 1 (Epoch's 2026 ramp against SemiAnalysis's conversion; whether the Johor ramp repeats in 2027) and Q4's "
    "offshore stock at 2027Q1 (extrapolated; about half the frontier-usable total at N = 10k) rest on the same site counts.",
)
oq(
    "Q6_2",
    "What are the Tencent-Oracle lease's chip model, sites, delivery schedule and termination or change-of-law clauses, and is it the "
    "capacity Epoch tags at Oracle Batam?",
    "interview",
    ["Q6"],
    ["nonfab.rented.share", "nonfab.rented.reach"],
    ["Q6IQ.2"],
    "Related, not merged: {Q6_overlap} (overlaps).",
)
oq(
    "Q6_3",
    "What share of offshore capacity runs pre-training of frontier models rather than post-training and inference, and is latency or data export a real limit?",
    "interview",
    ["Q6"],
    ["[share of rented compute used for frontier training (a flag in the Q6 handoff, not a discount)]", "conv.fu.N_Z0_quarters.T2k"],
    ["Q6IQ.3", "Q6S.2"],
)
oq(
    "Q6_4",
    "Did Commerce's August 2026 remote-access draft go to trade groups, what legal basis is assumed without RASA, and is the 'until "
    "further notice' grandfathering in the 31 May guidance expected to end?",
    "interview",
    ["Q6"],
    [
        "nonfab.rented.rule_prob",
        "nonfab.rented.rule_reach",
        "nonfab.rented.reach",
        "[remote-access rule: quarters from enactment to effect (proposed nonfab.rented.cut_lag_q)]",
    ],
    ["Q6IQ.4", "Q6S.4|whether a remote-access rule passes"],
)
oq(
    "Q6_5",
    "Is there any plan to mark up S.3519 or H.R.2683 in this Congress, and which text (the narrow Senate one or the broad House one) is likely?",
    "interview",
    ["Q6"],
    ["nonfab.rented.rule_prob", "nonfab.rented.rule_reach"],
    ["Q6IQ.5", "Q6S.4|whether a remote-access rule passes"],
)
oq(
    "Q6_6",
    "Is Malaysia (MITI, MIDA, Johor officials) planning any rule on Chinese tenants, not just on chip re-export, and how many projects "
    "are in the vetting queue?",
    "interview",
    ["Q6"],
    ["nonfab.rented.growth_q", "nonfab.rented.reach"],
    ["Q6IQ.6"],
)
oq(
    "Q6_7",
    "How many H200 approvals per firm have NDRC/MIIT granted since August 2026, and what is the test ('why domestic alternatives are not enough')?",
    "interview",
    ["Q6"],
    ["nonfab.licensed.fill_prob", "nonfab.licensed.share_ration"],
    ["Q6IQ.7", "Q6S.4|whether Beijing lifts the NDRC gate"],
)
oq(
    "Q6_8",
    "How many H200 units has Nvidia actually delivered to China and Hong Kong by quarter, how large is the H200 inventory staged for "
    "China (500k or 700k), and what makes up the $7.88bn China-HQ revenue in Q2 FY27?",
    "interview",
    ["Q6"],
    ["nonfab.licensed.share_ration", "nonfab.licensed.share_fill", "nonfab.licensed.cap"],
    ["Q6IQ.8"],
)
oq(
    "Q6_9",
    "How many MI325 has AMD imported into China since February 2026, and how many MI308 did it ship in Q4 2025, at what ASP?",
    "interview",
    ["Q6"],
    ["nonfab.licensed.share_ration"],
    ["Q6IQ.9"],
)
oq(
    "Q6_10",
    "How much power and rack space do Hong Kong data-centre operators have for licensed H200s kept outside the mainland?",
    "interview",
    ["Q6"],
    ["nonfab.licensed.share_ration", "nonfab.licensed.reach"],
    ["Q6IQ.10"],
)
oq(
    "Q6_11",
    "What were 2026 grey-market volumes and prices for B200/B300/GB300 servers by month, and where did the Malaysia route move after "
    "mid-2025 (Thailand, Indonesia, Taiwan, UAE)?",
    "interview",
    ["Q6"],
    ["nonfab.smuggled.share", "nonfab.smuggled.growth_q"],
    ["Q6IQ.11", "Q6S.3|2026 volume and where the Malaysia flow went"],
)
oq(
    "Q6_12",
    "What are GACC's monthly 2025-26 imports of HS 847150 by origin, with unit values, given that Comtrade stops at December 2024?",
    "data",
    ["Q6"],
    ["nonfab.smuggled.share", "nonfab.smuggled.growth_q"],
    ["Q6IQ.12", "Q6S.3|2026 volume"],
)
oq(
    "Q6_13",
    "What is the uptake of Nvidia's opt-in location-verification software, and how many buyers re-entered the Asian white list after changes?",
    "interview",
    ["Q6"],
    ["nonfab.smuggled.reach"],
    ["Q6IQ.13"],
)
oq(
    "Q6_14",
    "What is the ratio of detected to estimated diversion in closed DOJ/BIS cases, and is there seizure data beyond individual cases?",
    "interview",
    ["Q6"],
    ["nonfab.smuggled.reach"],
    ["Q6IQ.14"],
)
oq(
    "Q6_overlap",
    "How should the overlapping items be counted once: Megaspeed (rented or smuggled), Oracle Batam against the Tencent-Oracle "
    "lease, and the offshore stock against Q4's starting stock?",
    "data",
    ["Q6"],
    ["nonfab.rented.share", "nonfab.smuggled.share", "conv.N_Z0_quarters", "conv.rent_stock0"],
    ["Q6S.5"],
)

# ---- Q7 ------------------------------------------------------------------------------------------------------------------
oq(
    "Q7_1",
    "For 8-high and 12-high HBM3/3E, what is the effective die attaches per hour per bonder for TC-NCF and for MR-MUF placement, and "
    "how many bonders does a 10k wafer-starts-per-month HBM line need?",
    "interview",
    ["Q7"],
    ["hbm_bond.N_W0", "[HBM bonder UPH]"],
    ["Q7IQ.1", "Q7S.1"],
    "UPH moves hbm_bond.N_W0 between 10 and 150 (Q7).",
)
oq(
    "Q7_2",
    "How many grinders, temporary bonders/debonders and TSV etchers per 10k wpm does an HBM line need, and is TSV etch time or TSV "
    "Cu-fill time the slowest front-side step?",
    "interview",
    ["Q7"],
    ["hbm_thin.N_W0", "hbm_tsv.N_W0", "hbm_depo.N_W0"],
    ["Q7IQ.2"],
)
oq(
    "Q7_3",
    "On Tongfu's Nantong 高带宽存储芯粒 line, are the five 热压键合机 run as thermocompression bonders (TC-CUF) or as placement heads "
    "before mass reflow, which vendor made them, and is the line accepted (验收) and running at its 3,000 wafers/month design?",
    "interview",
    ["Q7"],
    ["hbm.bond.share_kr", "hbm.bond.share_jp", "hbm.bond.share_us", "realloc.tools.reach.b21.hbm_bond", "hbm_bond.N_W0"],
    ["Q7IQ.3"],
    "Related, not merged: {P6_4} (bonder donor reach); Q7's handoff ties donor reach to the bonding mode.",
)
oq(
    "Q7_4",
    "How many TC bonders did Hanmi and ASMPT ship to Chinese customers in 2024, 2025 and 2026, to whom (CXMT directly, via a "
    "distributor, or to Tongfu), and who services them, from where?",
    "interview",
    ["Q7"],
    ["hbm.bond.share_kr", "hbm_bond.N_W0", "[service of Korean-made bonders at Chinese HBM lines]"],
    ["Q7IQ.4"],
)
oq(
    "Q7_5",
    "Do Hanmi, ASMPT and DISCO bonders and grinders contain US-origin controlled parts, software or ICs, how are they classified "
    "(3B991.b.3 or EAR99), and so when would the bills' US-content limb or the ally trigger reach them?",
    "interview",
    ["Q7"],
    [
        "ally.leakage.KR",
        "hbm.bond.share_kr",
        "[current-law FN5/advanced-node sub-case for bonders and thinners]",
        "[KR/SG ally-trigger timing (proposed ally.cert_q.KR, ally.cert_q.SG)]",
    ],
    ["Q7IQ.5", "Q7S.3"],
)
oq(
    "Q7_6",
    "Since December 2024, have US persons serviced tools at CXMT or at Chinese OSAT HBM lines under licence, or stopped, and what share "
    "of the US-vendor HBM-relevant fleet in China is already without OEM service?",
    "interview",
    ["Q7"],
    ["hbm.pre_cut.US"],
    ["Q7IQ.6"],
)
oq(
    "Q7_7",
    "Is the Pudong 芯浦天英 HBM packaging plant built and running (capacity, owner, and is it the 'existing Shanghai HBM packaging "
    "facility' Reuters describes), and what HBM DRAM wafer starts did CXMT run in 2026Q3?",
    "interview",
    ["Q7", "Q3"],
    ["hbm.backend_headroom", "hbm.growth_q", "hbm_*.N_W0"],
    ["Q7IQ.7", "Q3S.5"],
    "Q3 uncertainty 5 (CXMT's real HBM capacity: press from a few thousand to 60k wpm, filings silent) asks the same thing.",
)
oq(
    "Q7_8",
    "Which constraint currently limits CXMT's HBM output: wafer allocation, front-end die yield, TSV yield, stacking yield, bonder count, or test?",
    "interview",
    ["Q7"],
    ["hbm.backend_headroom", "hbm_*.headroom"],
    ["Q7IQ.8", "Q7S.4"],
)
oq(
    "Q7_9",
    "What do 'front' and 'back' cover in the 30%/70% and 35%/70% HBM yield splits, and why is the headline 25% when 30% × 70% gives 21%?",
    "interview",
    ["Q7"],
    ["hbm.backend_headroom", "[CXMT HBM front-end and back-end yields]"],
    ["Q7IQ.9"],
)
oq(
    "Q7_10",
    "Which domestic tools run on HBM lines today (TSV etch, liner, plating, CMP, temp bond, thinning, dicing, bonders, AOI), and "
    "what are their throughput and yield relative to the foreign incumbents?",
    "interview",
    ["Q7"],
    ["hbm_*.A_rel_start", "hbm_*.alpha_tool"],
    ["Q7IQ.10"],
)
oq(
    "Q7_11",
    "Has any domestic TC bonder (Quick, PrecixioNext, Qinghe) passed qualification on an HBM 8-high line, and when, for which customer type?",
    "interview",
    ["Q7"],
    ["hbm_bond.alpha_tool", "hbm_bond.qual_lag_q", "hbm_bond.A_rel_start"],
    ["Q7IQ.11", "Q7S.5|TC bonders"],
)
oq(
    "Q7_12",
    "What is the status of Hwatsing's GH300 acceptance for HBM-grade thinning (≤30 µm, TTV) and of its XMC validation?",
    "interview",
    ["Q7"],
    ["hbm_thin.alpha_tool", "hbm_thin.A_rel_start", "hbm_thin.qual_lag_q"],
    ["Q7IQ.12", "Q7S.5|thinning"],
)
oq(
    "Q7_13",
    "Since the Entity Listing, which US-origin parts do ACM's Shanghai ECP tools still need?",
    "interview",
    ["Q7"],
    ["hbm_depo.alpha_tool", "hbm_depo.A_rel_start", "hbm.depo.share_us", "[ACM's lever assignment (US parts in its China-made ECP tools)]"],
    ["Q7IQ.13"],
)
oq(
    "Q7_14",
    "Who supplies NCF or underfill, MUF compound, temporary-bond adhesive, grinding wheels and dicing blades to Chinese HBM lines, "
    "and how many months of stock do they hold?",
    "interview",
    ["Q7"],
    ["hbm_thin.wheel_blade.cover_months", "[HBM back-end consumables (NCF, underfill, MUF, temporary-bond adhesive): suppliers and stock cover]"],
    ["Q7IQ.14", "Q7S.limits"],
)
oq(
    "Q7_facility",
    "Does the bills' facility layer reach Chinese OSAT HBM stacking lines and ACM's China-made tools, given HR8170's broken "
    "joint-venture cross-reference, HouseSub's ambiguous CXMT-entity limb and a possible fab-only reading of 'production'?",
    "structural",
    ["Q7"],
    ["default.group.covered_share", "[facility-layer coverage of OSAT HBM stacking lines, by bill text]"],
    ["Q7S.facility"],
)
oq(
    "Q7_country",
    "Under the bills' countrywide layer, are non-TSV HBM back-end tools floor items through the 'already licensed to any "
    "destination' clause (S4281, HR8170, HouseSub), or do they fall to the sufficiency test?",
    "structural",
    ["Q7"],
    ["[countrywide reach of non-TSV HBM back-end tools, by bill text]"],
    ["Q7S.country"],
)

# ---- The phase-6 status report's seven questions for the owner -----------------------------------------------------------
oq(
    "P6_1",
    "Should the rest of the fleet's scanner uptime fade be node-scaled, given that uptime is now most of the rest's scanner fade and "
    "the choice decides whether the rest's cost is about 60% or much lower?",
    "structural",
    ["phase 6"],
    UPTIME_ROWS + ["[node factor on the rest of the fleet's scanner uptime fade]"],
    ["P6.1", "GAP4.1"],
    "Related, not merged: {B5_S8D5} (node sensitivity of scanner drift).",
)
oq(
    "P6_2",
    "Is there a process-tool equivalent of Q2's yield curves for etch, TSV, bonders and other HBM tools, or should node_x stay there?",
    "structural",
    ["phase 6"],
    ["svc.etch.chamber.node_x", "svc.tsv.profile.node_x", "svc.bond.alignment.node_x", "svc.hbm_other.process.node_x"],
    ["P6.2", "GAP4.2"],
    "Phase 7 prompt B.2 asks for Q7's evidence to replace node_x for the process tools.",
)
oq(
    "P6_3",
    "Are Q1's central drift values meant as modes (as built) or as medians, given that R2's independent triangular draws raised the "
    "headline by about 2.7 months at 16 quarters?",
    "decision for Quinn",
    ["phase 6"],
    [DRIFT],
    ["P6.3", "GAP4.3"],
)
oq(
    "P6_4",
    "Is B21's donor reach for bonders (0 | 0.1 | 0.3) right, now that bonders bind in 53% of draws at 16 quarters under full priority?",
    "decision for Quinn",
    ["phase 6"],
    ["realloc.tools.reach.b21.hbm_bond", "realloc.parts.reach.b21.hbm_bond"],
    ["P6.4", "GAP4.4"],
    "Related, not merged: {Q7_3} (Tongfu's bonding mode, on which Q7's handoff makes donor reach depend).",
)
oq(
    "P6_5",
    "Is the fold sitting slightly above hold (+0.1 months at 16 quarters) the intended reading of decision 9's 'late certification "
    "counts from the deadline' under the fold?",
    "decision for Quinn",
    ["phase 6"],
    ["fold.cert_extra_q", "ally.cert_q"],
    ["P6.5", "GAP4.5"],
)
oq(
    "P6_6",
    "Should the model gain a diversion-in-place row for SMIC's etch (stockpiled US tools moved between lines), so the backtest can "
    "reproduce the 2025 step and test the etch channel?",
    "structural",
    ["phase 6"],
    [SMIC_DIV],
    ["P6.6", "GAP4.6"],
    "Related, not merged: {Q3_4} (the SiEn / Pensun / Huawei Dongguan → SN2 transfer).",
)
oq(
    "P6_7",
    "Should fleet.logic.ai_hbm_share be widened to the grade-C width (about 0.2 | 0.45 | 0.7) from the 0.3 | 0.45 | 0.65 it was built "
    "at, since all of R1's headline effect runs through it?",
    "decision for Quinn",
    ["phase 6"],
    ["fleet.logic.ai_hbm_share"],
    ["P6.7", "GAP4.7"],
    "Q3's handoff proposes 0.33 | 0.50 | 0.65 for the same row.",
)

# ---------------------------------------------------------------------------------------------------------------------
# B5 code -> open questions (for Q1's targets), and interview-question items -> open questions (for the other lists).
# ---------------------------------------------------------------------------------------------------------------------
KEY2OQ = {}
for n, q in enumerate(OQS, 1):
    q["id"] = f"OQ-{n:03d}"
    KEY2OQ[q["key"]] = q
ITEM2KEYS = defaultdict(list)
for q in OQS:
    for i in q["items"]:
        ITEM2KEYS[i.split("|")[0]].append(q["key"])
# every source item is used at least once
unused = [i for i in ITEMS if i not in ITEM2KEYS]
assert not unused, unused


def oqs_for(item_id):
    """The open-question keys a source item supports (at least one)."""
    ks = ITEM2KEYS[item_id]
    assert ks, item_id
    return ks


# ---------------------------------------------------------------------------------------------------------------------
# Interview targets.
# ---------------------------------------------------------------------------------------------------------------------
TARGETS: list[dict] = []
T_ITEMS: OrderedDict[str, str] = OrderedDict()  # source mention id -> citation: one per respondent description per question (or per list header)


def t_item(tid, cite):
    """Register a target source mention: id -> citation."""
    assert tid not in T_ITEMS, tid
    T_ITEMS[tid] = cite


# Subsystem filter for Q1 rows: the scanner rows each Q1 subsystem label covers (china.subsystems.scanner_q1 in configs/toy.yaml),
# the B13b alias holding each row's Chinese correction, and the litho part group each label belongs to.
SUB_ROWS = {
    "software and calibration": ["setup", "setup_up", "matching", "matching_up", "diagnostics"],
    "stage metrology (encoders/interferometers)": ["grid"],
    "wafer stage": ["grid", "table", "clamp"],
    "alignment sensor": ["alignment"],
    "level sensor": ["level"],
    "projection lens": ["lens_ageing", "lens_heating", "lens_heating_up", "welle", "welle_up"],
    "projection lens: lens heating": ["lens_heating", "lens_heating_up"],
    "projection lens: aberration/ageing": ["lens_ageing"],
    "reticle stage": ["reticle"],
    "immersion hood and water": ["immersion", "immersion_up"],
    "wafer and reticle handling": ["handling"],
    "light source": ["light_source", "bandwidth", "dose"],
    "light source: chamber": ["light_source", "dose"],
    "light source: line narrowing/bandwidth": ["bandwidth"],
    "light source: gas management": ["light_source", "dose"],
    "illumination and dose": ["dose"],
}
ALIAS = {
    "light_source": "light_source",
    "bandwidth": "bandwidth",
    "dose": "lens",
    "lens_ageing": "lens",
    "lens_heating": "lens",
    "lens_heating_up": "lens",
    "welle": "lens",
    "welle_up": "lens",
    "grid": "stages",
    "table": "stages",
    "clamp": "stages",
    "reticle": "stages",
    "level": "sensors",
    "alignment": "sensors",
    "immersion": "immersion",
    "immersion_up": "immersion",
    "handling": "handling",
    "setup": "calibration",
    "setup_up": "calibration",
    "matching": "calibration",
    "matching_up": "calibration",
    "diagnostics": "diagnostics",
}
PART_GROUP = {
    "light_source": "light_src",
    "bandwidth": "light_src",
    "dose": "light_src",
    "lens_ageing": "stage_optics",
    "lens_heating": "stage_optics",
    "lens_heating_up": "stage_optics",
    "welle": "stage_optics",
    "welle_up": "stage_optics",
    "grid": "stage_optics",
    "table": "stage_optics",
    "clamp": "stage_optics",
    "reticle": "stage_optics",
    "level": "stage_optics",
    "alignment": "stage_optics",
    "immersion": "gen_spares",
    "immersion_up": "gen_spares",
    "handling": "gen_spares",
}
COUPLED = {"grid", "lens_ageing", "reticle", "alignment", "level"}  # china.coupling.rows
ETCH_ONLY = {"svc.etch.*.recal", "service.etch.cover", "service.etch.cover_growth_q"}


def union_params(keys, subsystems=None, domain=("scanner", "etch")):
    """Union of the open questions' params. For a Q1 row naming specific subsystems (no 'whole tool'), the generic scanner drift and
    correction rows are narrowed to its subsystems' rows, and the litho part groups and reference coupling to those it touches.
    domain: a scanner-only Q1 row drops the etch service rows, an etch-only one the scanner service rows."""
    specific = bool(subsystems) and "whole tool" not in subsystems
    rows = []
    if specific:
        for s_ in subsystems:
            for r in SUB_ROWS[s_]:
                if r not in rows:
                    rows.append(r)
    groups = {PART_GROUP[r] for r in rows if r in PART_GROUP}
    out = []
    for k in keys:
        for p in KEY2OQ[k]["params"]:
            if p in ETCH_ONLY and "etch" not in domain:
                continue
            if "scanner" not in domain and (p.startswith("svc.scanner") or p.startswith("service.scanner")):
                continue
            cand = [p]
            if specific:
                m = re.match(r"litho\.(light_src|stage_optics|gen_spares)\.", p)
                if p == DRIFT:
                    cand = [f"svc.scanner_q1.{r}.drift_q" for r in rows]
                elif p == RECAL:
                    cand = list(dict.fromkeys(f"svc.scanner.{ALIAS[r]}.recal" for r in rows))
                elif m and m.group(1) not in groups:
                    cand = []
                elif p.startswith("svc.scanner_q1.coupling.") and not (set(rows) & COUPLED):
                    cand = []
            for c in cand:
                check_param(c)
                if c not in out:
                    out.append(c)
    return out


def ordered(keys):
    """Unique keys in table order."""
    ks = list(dict.fromkeys(keys))
    return sorted(ks, key=lambda k: int(KEY2OQ[k]["id"][3:]))


def target(who, category, why, keys, sources, mentions, priority="", flag="", note="", params=None):
    """Register an interview target after checking its question keys and source mentions."""
    keys = ordered(keys)
    for k in keys:
        assert k in KEY2OQ, k
    for m in mentions:
        assert m in T_ITEMS, m
    TARGETS.append(
        dict(
            who=who,
            category=category,
            why=why,
            keys=keys,
            sources=sources,
            mentions=mentions,
            priority=priority,
            flag=flag,
            note=note,
            params=params if params is not None else union_params(keys),
        )
    )


CODE2KEYS = {
    "S1": ["Q1_drift"],
    "S2": ["Q1_pm"],
    "S3": ["Q1_pm"],
    "S4": ["Q1_drift"],
    "S5": ["B5_S5D4"],
    "S6": ["Q1_pm"],
    "S7": ["B5_S7"],
    "S8": ["B5_S8D5"],
    "B1": ["B5_B1"],
    "B2": ["B5_B2"],
    "B5": ["B5_B5"],
    "B7": ["B5_B7"],
    "B8": ["B5_B8"],
    "B9": ["B5_B9"],
    "B10": ["B5_B10"],
    "B11": ["B5_B11", "B5_E4"],
    "B12": ["B5_B12"],
    "B14": ["Q1_p"],
    "B15": ["B5_B15"],
    "B16": ["B5_B16"],
    "C1": ["Q1_licence"],
    "C2": ["Q1_licence"],
    "C3": ["Q1_licence"],
    "C4": ["B5_C4"],
    "C5": ["B5_C5"],
    "C6": ["B5_C6"],
    "D1": ["B5_D1"],
    "D2": ["Q1_drift"],
    "D3": ["Q1_whole_tool"],
    "D4": ["B5_S5D4"],
    "D5": ["B5_S8D5"],
    "D6": ["B5_D6"],
    "D7": ["B5_D7"],
    "D8": ["B5_D8"],
    "D9": ["B5_D9"],
    "D10": ["Q3_3"],
    "D11": ["Q1_whole_tool"],
    "E1": ["B5_E1"],
    "E2": ["B5_E2"],
    "E3": ["Q1_cn_servicers"],
    "E4": ["B5_E4"],
    "E5": ["B5_E5"],
    "E7": ["B5_E7"],
    "E8": ["B5_E8"],
    "F4": ["B5_F4"],
    "F5": ["B5_F5"],
    "F6": ["B5_F6"],
    "F10": ["B5_F10"],
    "F11": ["B5_F11"],
}
# every code's open questions really carry that code as a source item
for c, ks in CODE2KEYS.items():
    for k in ks:
        assert any(i.split("|")[0] == f"B5.{c}" for i in KEY2OQ[k]["items"]), (c, k)
assert set(CODE2KEYS) == set(CODE_ROWS), set(CODE_ROWS) ^ set(CODE2KEYS)
# No list names a respondent for lambda (Q1 SUMMARY 4 q3): the codes whose answers end in part swaps are linked to it (see its note).
CODE_EXTRA = {"B1": ["Q1_lambda"], "B8": ["Q1_lambda"], "B14": ["Q1_lambda"], "D6": ["Q1_lambda"]}

# Asks in Q1's why column (same block), and links the why text supports to other blocks' questions.
WHY_KEYS = {
    "R5-31": ["Q1_basis"],
    "R5-32": ["Q1_basis"],
    "R5-33": ["Q1_basis"],
    "R5-39": ["Q1_basis"],
    "R5-20": ["Q1_tolint"],
    "R5-08": ["Q1_tolint"],
    "R5-30": ["Q1_cn_servicers"],
    "R5-38": ["Q1_cn_fab_figures"],
    "R5-34": ["B5_E4"],
    "R5-37": ["B5_E4"],
    "R5-35": ["B5_E8"],
    "R5-15": ["B5_B1"],
    "R5-17": ["B5_B1"],
    "R5-10": ["B5_B8"],
}
CROSS_KEYS = {
    "R5-14": (["Q2_1", "Q2_2", "Q2_3"], "the why text's 'fab-side view of overlay budgets and matching'"),
    "R5-24": (["Q3_1"], "the why text's 'what refurbishment and requalification they quote'"),
    "R5-25": (["Q3_1"], "the why text's 'what ASML requires to re-certify a used NXT'"),
    "R5-38": (["Q3_12"], "the why text's 'source of the SMIC NXT:1980i fleet estimate used by CTS'"),
}

# Pools: the respondents a list names for all of its questions.
Q2POOL = [k for k in KEY2OQ if any(i.startswith("Q2IQ.") for i in KEY2OQ[k]["items"])]
Q3POOL = [k for k in KEY2OQ if any(i.startswith("Q3IQ.") for i in KEY2OQ[k]["items"])]
Q5PANEL = [k for k in KEY2OQ if any(i.startswith("Q5E.") for i in KEY2OQ[k]["items"])]
assert len(Q5PANEL) == 17, Q5PANEL


def iq(block, n):
    """The open-question keys of interview question n of a block."""
    return oqs_for(f"{block}IQ.{n}")


Q2WHY = (
    "Q2 names them as respondents for all 14 of its questions: overlay specs and the OPO actually run on 7nm-class DUV "
    "multipatterning layers, SMIC's operating point, critical-layer counts and which layers dominate, EPE and design-rule margins, "
    "DOF and CD sensitivity, and how scanner drift without ASML reaches product."
)
Q3WHY = (
    "Q3 names them as respondents for all 16 of its insider questions: moving and requalifying scanners and chambers without the "
    "OEM, cannibalisation, SMIC's allocation and service and consumables priority, the rest floor, tool counts and idle tools at "
    "the AI fabs, qualification times, CXMT's HBM line, domestic shares and stranded tools."
)
Q5WHY = (
    "Member of Q5's expert-elicitation panel (draft, not sent): the US fold's probability, timing and depth under S. 4281 and the "
    "House substitute, the Netherlands and Japan following or folding alone, reimposition, and a voluntary concession "
    "(sections A-D, one-to-one with fold.*, allyfold.* and concession.* rows)."
)
Q2HDR = "research/Q2/interview_questions.md#Who to ask"
Q3HDR = "research/Q3/interview_questions.md#Who to ask"
Q5HDR = "research/Q5/elicitation_protocol.md#1 Panel"
Q4F = "research/Q4/interview_questions.md"
Q6F = "research/Q4/Q6/interview_questions.md"
Q7F = "research/Q7/interview_questions.md"

# Every respondent description in the lists (Q1: one per row; Q2, Q3: the 'Who to ask' header; Q5: the panel; Q4, Q6, Q7: per question).
for r in Q1ROWS:
    t_item(f"Q1.{r['target_id']}", f"research/Q1/interview_targets.csv#{r['target_id']}")
for d in [
    "litho and process-integration engineers at TSMC, Samsung or GlobalFoundries with 7nm-class DUV multipatterning experience",
    "former SMIC or CXMT litho staff",
    "ASML application engineers",
    "KLA or ASML overlay-metrology people",
]:
    t_item(f"Q2.{d}", f"{Q2HDR} ({d})")
for d in [
    "former SMIC/CXMT/Hua Hong equipment and fab-ops engineers",
    "domestic toolmakers' field-service managers (AMEC, NAURA, Piotech, ACM)",
    "Chinese third-party scanner servicers and refurbishers",
    "used-equipment dealers",
    "former ASML/Lam/AMAT China field-service staff",
]:
    t_item(f"Q3.{d}", f"{Q3HDR} ({d})")
for n, d in [
    (1, "Huawei"),
    (1, "SMIC"),
    (1, "analysts with fab data"),
    (2, "IDC"),
    (3, "Cambricon"),
    (4, "Cloud operators"),
    (5, "Huawei Cloud / sales"),
    (6, "Telecom operators"),
    (7, "AI labs"),
    (8, "Local government / 智算中心 operators"),
    (9, "Smuggling intermediaries / grey-market lessors"),
    (10, "Ascend operators"),
    (11, "Cloud operators"),
    (12, "Lessors (莲花, 宏景, 青云 and others)"),
    (13, "Lessors and secondary-market dealers"),
    (14, "Repair firms"),
    (15, "Huawei"),
    (15, "teardown firms"),
    (16, "Huawei"),
]:
    t_item(f"Q4.{n}.{d}", f"{Q4F}#{n} ({d})")
for d in [
    "former BIS/Commerce/USTR/NSC/State officials",
    "Hill staff (Banking, HFAC, Senate Foreign Relations)",
    "export-control lawyers",
    "China political-economy analysts",
    "semiconductor-industry analysts",
    "Dutch and Japanese trade-policy specialists (at least 2 each)",
    "one or two rare-earth supply-chain analysts",
]:
    t_item(f"Q5.{d}", f"{Q5HDR} ({d})")
for n, d in [
    (1, "Operators (DayOne, Bridge, Oracle, Nscale, Aolani)"),
    (3, "Lab engineers"),
    (4, "Commerce/BIS"),
    (5, "Senate Banking staff"),
    (6, "Malaysia MITI/MIDA and Johor officials"),
    (7, "NDRC/MIIT practice"),
    (8, "Nvidia"),
    (9, "AMD"),
    (10, "Hong Kong data-centre operators"),
    (11, "Grey-market brokers and Shenzhen resellers"),
    (12, "Customs data analysts"),
    (13, "Nvidia"),
    (14, "DOJ/BIS"),
]:
    t_item(f"Q6.{n}.{d}", f"{Q6F}#{n} ({d})")
for n, d in [
    (1, "HBM process engineer at an HBM maker"),
    (1, "TC-bonder applications engineer (Hanmi, ASMPT, Hanwha, SEMES, K&S)"),
    (2, "DISCO or Accretech field engineer"),
    (3, "OSAT equipment lead (Tongfu, JCET, Huatian) or a former Tongfu Nantong engineer"),
    (4, "Hanmi or ASMPT China sales / field-service manager"),
    (4, "Korean equipment-industry analyst (Hana, Merrill)"),
    (5, "Hanmi / ASMPT / DISCO product-compliance staff"),
    (5, "export-control counsel advising them"),
    (6, "US toolmaker China service manager (Lam, AMAT, KLA)"),
    (7, "CXMT investor relations"),
    (7, "Shanghai Pudong officials"),
    (7, "SemiAnalysis memory analyst"),
    (7, "TrendForce memory analyst"),
    (9, "ChosunBiz reporter (Hwang Min-gyu)"),
    (9, "the SemiAnalysis author"),
    (10, "process-integration or equipment engineer at CXMT, XMC or Tongfu"),
    (10, "AMEC / NAURA / Hwatsing / KingSemi sales engineer"),
    (11, "Quick / PrecixioNext / Qinghe management"),
    (12, "Hwatsing (thinning)"),
    (13, "ACM Research / ACM Shanghai"),
    (14, "Materials buyer at a Chinese OSAT"),
]:
    t_item(f"Q7.{n}.{d}", f"{Q7F}#{n} ({d})")

# Q1 rows: names kept only where the source names a public author (journalists, report and paper authors, patent inventors,
# authors of the cited public posts); others replaced by their role.
WHO_OVERRIDE = {
    "R5-33": "Nicholas Brown and Saif M. Khan (Center for Technology & Statecraft), 'DUV Immersion Lithography: The Foundation of the "
    "US AI Advantage' (Sept 2026), and the report's acknowledged reviewers",
    "R5-37": "Chief Strategy Officer, TechInsights (quoted by FT on Chinese results 'without full access')",
    "R5-39": "Partner, DGA-Albright Stonebridge Group (quoted in Reuters 2024-04-04: 'a process of decline over weeks or months'); "
    "Marc Hijink, NRC technology journalist; an Isaiah Research analyst",
    "R5-40": "President, ASML China",
    "R5-25": "ASML refurbished-systems / mature-products business development: Manager Mature Product Sales (in ASML's PAS 5500 story) "
    "and the global, surplus-systems, US, China and Asia business-development contacts",
}
NAME_NOTE = "Names in the source that are not public authors omitted (quoted or listed contacts, reviewers)."
WHY_OVERRIDE = {
    "R5-39": "The DGA-Albright Stonebridge partner's quote is the only named-source decline timeframe in B13; ask what it rests on. "
    "Hijink: Dutch ASML coverage. Isaiah Research: pace of China after 2022.",
}
AFFIL_APPEND = {"R5-01": "now at Chinese fabs or service firms, or still at ASML", "R5-12": "ChangXin Memory Technologies (Hefei)", "R5-28": "Stanford SNF"}
MERGE_Q1 = {
    "R5-01": dict(
        who="former ASML China field-service staff",
        mentions=["Q3.former ASML/Lam/AMAT China field-service staff"],
        src=[f"{Q3HDR} (former ASML/Lam/AMAT China field-service staff: ASML part)"],
        keys=Q3POOL,
        why=" Also named by Q3 (former ASML China field-service staff) for all 16 of its insider questions.",
        note="Merged: Q3's 'former ASML/Lam/AMAT China field-service staff' (ASML part; the Lam/AMAT part is merged into the row for R5-05).",
    ),
    "R5-03": dict(
        who="ASML application engineers",
        mentions=["Q2.ASML application engineers"],
        src=[f"{Q2HDR} (ASML application engineers)"],
        keys=Q2POOL,
        why=" Also named by Q2 (ASML application engineers) for all 14 of its questions on overlay margins and how drift reaches product.",
        note="Merged: Q2's 'ASML application engineers' (Q1 asks for former staff). Q2's 'KLA or ASML overlay-metrology people' is its own row.",
    ),
    "R5-05": dict(
        who="former Lam/AMAT China field-service staff",
        mentions=["Q3.former ASML/Lam/AMAT China field-service staff"],
        src=[f"{Q3HDR} (former ASML/Lam/AMAT China field-service staff: Lam/AMAT part)"],
        keys=Q3POOL,
        why=" Also named by Q3 (former Lam/AMAT China field-service staff) for all 16 of its insider questions.",
        note="Merged: Q3's 'former ASML/Lam/AMAT China field-service staff' (Lam/AMAT part; Q1's row is the US persons withdrawn in October 2022).",
    ),
    "R5-24": dict(
        who="used-equipment dealers",
        mentions=["Q3.used-equipment dealers"],
        src=[f"{Q3HDR} (used-equipment dealers)"],
        keys=Q3POOL,
        why=" Also named by Q3 (used-equipment dealers) for all 16 of its insider questions.",
        note="Merged: Q3's 'used-equipment dealers'.",
    ),
    "R5-37": dict(
        who="teardown firms",
        mentions=["Q4.15.teardown firms"],
        src=[f"{Q4F}#15 (Huawei / teardown firms: teardown firms)"],
        keys=iq("Q4", 15),
        why=" Q4 asks teardown firms how many compute dies the 950PR/950DT use, on what SMIC node, and whether the 960 is single- or dual-die.",
        note="Merged: Q4 q15's 'teardown firms'.",
    ),
    "R5-38": dict(
        who="SemiAnalysis memory analyst; the SemiAnalysis author (HBM yield split)",
        mentions=["Q7.7.SemiAnalysis memory analyst", "Q7.9.the SemiAnalysis author"],
        src=[f"{Q7F}#7 (SemiAnalysis memory analyst, also q8: 'same people')", f"{Q7F}#9 (the SemiAnalysis author)"],
        keys=iq("Q7", 7) + iq("Q7", 8) + iq("Q7", 9),
        why=" Q7 asks SemiAnalysis's memory analyst about CXMT's Pudong plant, its 2026Q3 HBM wafer starts and what binds its "
        "HBM output, and the author of the 35%/70% split what 'front' and 'back' cover.",
        note="Merged: Q7 q7-q8's 'SemiAnalysis ... memory analyst' and q9's 'the SemiAnalysis author'.",
    ),
}
for r in Q1ROWS:
    rid = r["target_id"]
    codes = [x.strip() for x in r["questions"].split(";") if x.strip()]
    keys = [k for c in codes for k in CODE2KEYS[c]] + WHY_KEYS.get(rid, [])
    extra = [c for c in codes if c in CODE_EXTRA]
    keys += [k for c in extra for k in CODE_EXTRA[c]]
    notes = [f"Question ids from its B5 codes ({'; '.join(codes)}){' and its why text' if rid in WHY_KEYS else ''}."]
    if extra:
        notes.append(f"{KEY2OQ['Q1_lambda']['id']} (λ, no respondent named in any list) linked through B5 {', '.join(extra)}.")
    who = WHO_OVERRIDE.get(rid, r["name_or_role"])
    if rid in WHO_OVERRIDE:
        notes.append(NAME_NOTE)
    if AFFIL_APPEND.get(rid):
        who = f"{who}, {AFFIL_APPEND[rid]}"
    why = WHY_OVERRIDE.get(rid, r["why_relevant"])
    sources = [f"research/Q1/interview_targets.csv#{rid}"]
    mentions = [f"Q1.{rid}"]
    if rid in CROSS_KEYS:
        ck, why_txt = CROSS_KEYS[rid]
        keys += ck
        notes.append(f"Also linked to {', '.join(KEY2OQ[k]['id'] for k in ck)} from {why_txt}.")
    subs = [x.strip() for x in r["subsystems"].split(";") if x.strip()]
    domain = ("etch",) if rid == "R5-05" else (("scanner", "etch") if any(c.startswith("F") for c in codes) else ("scanner",))
    merged = MERGE_Q1.get(rid)
    if merged:
        who = f"{who}; {merged['who']}"
        why = why + merged["why"]
        sources += merged["src"]
        mentions += merged["mentions"]
        keys += merged["keys"]
        notes.insert(1, merged["note"])
        subs = None  # type: ignore[assignment]    # a merged row answers its other list's questions too: keep the generic rows
        if rid in ("R5-01", "R5-24"):  # merged with Q3's pool, which is asked about etch servicers too
            domain = ("scanner", "etch")
    params = union_params(ordered(keys), subs, domain)
    target(who, r["category"], why, keys, sources, mentions, r["priority"], r["compliance_flag"], " ".join(notes), params)

# Q2's pool (header 'Who to ask'); 'ASML application engineers' is merged into R5-03 above.
for who, cat, note in [
    (
        "litho and process-integration engineers at TSMC, Samsung or GlobalFoundries with 7nm-class DUV multipatterning experience",
        "fab litho engineer",
        "Not merged with Q1's named author teams at TSMC (R5-08), Samsung (R5-09, R5-10) and GlobalFoundries (R5-11).",
    ),
    ("former SMIC or CXMT litho staff", "fab litho engineer", "Not merged with Q1's current SMIC and CXMT author teams (R5-14, R5-12)."),
    (
        "KLA or ASML overlay-metrology people",
        "OEM staff",
        "Its ASML part overlaps Q1's former ASML application / overlay-integration engineers (R5-03); kept whole as Q2 lists it.",
    ),
]:
    target(who, cat, Q2WHY, Q2POOL, [f"{Q2HDR} ({who})"], [f"Q2.{who}"], note=note)

# Q3's pool; 'used-equipment dealers' is merged into R5-24, 'former ASML/Lam/AMAT China field-service staff' into R5-01 and R5-05.
for who, cat, note in [
    ("former SMIC/CXMT/Hua Hong equipment and fab-ops engineers", "fab engineer", ""),
    ("domestic toolmakers' field-service managers (AMEC, NAURA, Piotech, ACM)", "domestic toolmaker", ""),
    (
        "Chinese third-party scanner servicers and refurbishers",
        "third-party servicer",
        "Not merged with Q1's named firms Xinyidong (R5-22) and Dongwei / Tanyue (R5-23).",
    ),
]:
    target(who, cat, Q3WHY, Q3POOL, [f"{Q3HDR} ({who})"], [f"Q3.{who}"], note=note)

# Q4.
target(
    "Huawei; Huawei Cloud / sales",
    "chip vendor",
    "Ascend packages shipped by model in 2025 and 2026H1 and the share on TSMC dies (Q4 q1); who received the >1,000 Atlas 900 A3 "
    "SuperPoDs and whether they are fully populated (q5); the 950PR/950DT's compute dies and SMIC node and whether the 960 is single- "
    "or dual-die (q15); the 970's FP4 rating and the number formats 970/980 training will use (q16).",
    iq("Q4", 1) + iq("Q4", 5) + iq("Q4", 15) + iq("Q4", 16),
    [f"{Q4F}#1 (Huawei)", f"{Q4F}#5 (Huawei Cloud / sales)", f"{Q4F}#15 (Huawei)", f"{Q4F}#16 (Huawei)"],
    ["Q4.1.Huawei", "Q4.5.Huawei Cloud / sales", "Q4.15.Huawei", "Q4.16.Huawei"],
    note="Merged: Q4 q1, q15 and q16 ('Huawei') and q5 ('Huawei Cloud / sales').",
)
target(
    "SMIC",
    "chipmaker",
    "Ascend packages shipped by model in 2025 and 2026H1 and the share using TSMC dies (Q4 q1).",
    iq("Q4", 1),
    [f"{Q4F}#1 (SMIC)"],
    ["Q4.1.SMIC"],
)
target(
    "analysts with fab data",
    "analyst/journalist",
    "Ascend packages shipped by model in 2025 and 2026H1 and the share using TSMC dies (Q4 q1).",
    iq("Q4", 1),
    [f"{Q4F}#1 (analysts with fab data)"],
    ["Q4.1.analysts with fab data"],
)
target(
    "IDC",
    "analyst/journalist",
    "Which products make up its 2.2M 'Nvidia' accelerator cards shipped into China in 2025 and the 678k in H1 2026 (Q4 q2).",
    iq("Q4", 2),
    [f"{Q4F}#2 (IDC)"],
    ["Q4.2.IDC"],
)
target(
    "Cambricon",
    "chip vendor",
    "What its 857,057 片 of inventory at end-2025 count, and its top five customers (Q4 q3).",
    iq("Q4", 3),
    [f"{Q4F}#3 (Cambricon)"],
    ["Q4.3.Cambricon"],
)
target(
    "Cloud operators",
    "compute operator",
    "Their A100/A800/H800/H20 holdings and the V100/T4 still in service (Q4 q4); what happens to chips when an instance family is "
    "marked 停售 and at what age GPUs are physically decommissioned (q11).",
    iq("Q4", 4) + iq("Q4", 11),
    [f"{Q4F}#4 (Cloud operators)", f"{Q4F}#11 (Cloud operators)"],
    ["Q4.4.Cloud operators", "Q4.11.Cloud operators"],
    note="Merged: Q4 q4 and q11.",
)
target(
    "Telecom operators",
    "compute operator",
    "Share of their wanka clusters' capacity rented by frontier labs, and whether their >90% utilisation is by card-hours or racks (Q4 q6).",
    iq("Q4", 6),
    [f"{Q4F}#6 (Telecom operators)"],
    ["Q4.6.Telecom operators"],
)
target(
    "AI labs; lab engineers",
    "AI lab",
    "The largest cluster they can train on at home and abroad, owned against rented compute, and any frontier run on smuggled Blackwell "
    "hardware (Q4 q7); what share of offshore capacity runs frontier pre-training and whether latency or data export limit it (Q6 q3).",
    iq("Q4", 7) + iq("Q6", 3),
    [f"{Q4F}#7 (AI labs)", f"{Q6F}#3 (Lab engineers)"],
    ["Q4.7.AI labs", "Q6.3.Lab engineers"],
    note="Merged: Q4 q7 ('AI labs') and Q6 q3 ('Lab engineers').",
)
target(
    "Local government / 智算中心 operators",
    "compute operator",
    "Accelerators in centres below 1,000 cards and their card-hour utilisation (Q4 q8).",
    iq("Q4", 8),
    [f"{Q4F}#8 (Local government / 智算中心 operators)"],
    ["Q4.8.Local government / 智算中心 operators"],
)
target(
    "Smuggling intermediaries / grey-market lessors; grey-market brokers and Shenzhen resellers",
    "grey market",
    "How smuggled servers are clustered after delivery (Q4 q9); 2026 grey-market volumes and prices of B200/B300/GB300 servers and "
    "where the Malaysia route moved (Q6 q11).",
    iq("Q4", 9) + iq("Q6", 11),
    [f"{Q4F}#9 (Smuggling intermediaries / grey-market lessors)", f"{Q6F}#11 (Grey-market brokers and Shenzhen resellers)"],
    ["Q4.9.Smuggling intermediaries / grey-market lessors", "Q6.11.Grey-market brokers and Shenzhen resellers"],
    note="Merged: Q4 q9 and Q6 q11.",
)
target(
    "Ascend operators",
    "compute operator",
    "Field failure and replacement rates of 910B/910C NPUs and their HBM, against A100/H100 in the same halls (Q4 q10).",
    iq("Q4", 10),
    [f"{Q4F}#10 (Ascend operators)"],
    ["Q4.10.Ascend operators"],
)
target(
    "Lessors (莲花, 宏景, 青云 and others); lessors and secondary-market dealers",
    "compute operator",
    "The fleet age they assume for economic break-even of A100/H800 servers (Q4 q12); servers kept past their planned refresh, and "
    "used A100/H100 server volumes and prices (q13).",
    iq("Q4", 12) + iq("Q4", 13),
    [f"{Q4F}#12 (Lessors)", f"{Q4F}#13 (Lessors and secondary-market dealers)"],
    ["Q4.12.Lessors (莲花, 宏景, 青云 and others)", "Q4.13.Lessors and secondary-market dealers"],
    note="Merged: Q4 q12 and q13.",
)
target(
    "Repair firms",
    "secondary market",
    "Accelerators repaired per month across the trade and the share of failed cards recovered (Q4 q14).",
    iq("Q4", 14),
    [f"{Q4F}#14 (Repair firms)"],
    ["Q4.14.Repair firms"],
)

# Q5's elicitation panel (merged with Q6's Senate Banking staff and Q7's export-control counsel).
for who, cat, extra_keys, extra_src, extra_m, extra_why, note in [
    ("former BIS/Commerce/USTR/NSC/State officials", "government (former)", [], [], [], "", ""),
    (
        "Hill staff (Banking, HFAC, Senate Foreign Relations); Senate Banking staff",
        "government",
        iq("Q6", 5),
        [f"{Q6F}#5 (Senate Banking staff)"],
        ["Q6.5.Senate Banking staff"],
        " Q6 asks Senate Banking staff whether S.3519 or H.R.2683 will be marked up in this Congress and which text.",
        "Merged: Q6 q5's 'Senate Banking staff'.",
    ),
    (
        "export-control lawyers; export-control counsel advising Hanmi / ASMPT / DISCO",
        "lawyer",
        iq("Q7", 5) + ["Q7_facility", "Q7_country"],
        [f"{Q7F}#5 (export-control counsel advising them)"],
        ["Q7.5.export-control counsel advising them"],
        " Q7 asks counsel advising Hanmi, ASMPT and DISCO whether their bonders and grinders contain US-origin controlled content and how they are classified.",
        "Merged: Q7 q5's 'export-control counsel advising them'. Also linked to the two legal readings in Q7's SUMMARY (QIDS_LEGAL), which name no respondent.",
    ),
    ("China political-economy analysts", "policy analyst", [], [], [], "", ""),
    ("semiconductor-industry analysts", "analyst/journalist", [], [], [], "", ""),
    ("Dutch and Japanese trade-policy specialists (at least 2 each)", "policy analyst", [], [], [], "", ""),
    ("one or two rare-earth supply-chain analysts", "analyst/journalist", [], [], [], "", ""),
]:
    base = who.split("; ")[0]
    note = note.replace("QIDS_LEGAL", f"{KEY2OQ['Q7_facility']['id']}, {KEY2OQ['Q7_country']['id']}")
    target(who, cat, Q5WHY + extra_why, Q5PANEL + extra_keys, [f"{Q5HDR} ({base})"] + extra_src, [f"Q5.{base}"] + extra_m, note=note)

# Q6.
target(
    "Operators (DayOne, Bridge, Oracle, Nscale, Aolani)",
    "compute operator",
    "Accelerators at each Johor, Batam and Thailand site serving China-headquartered tenants, by chip model, and 2027 contracts "
    "(Q6 q1); Oracle for the Tencent-Oracle lease's terms (q2).",
    iq("Q6", 1) + iq("Q6", 2),
    [f"{Q6F}#1 (Operators)", f"{Q6F}#2 (Tencent-Oracle lease: no respondent named)"],
    ["Q6.1.Operators (DayOne, Bridge, Oracle, Nscale, Aolani)"],
    note="Q6 q2 names no respondent; linked here because Oracle is in this row.",
)
target(
    "Commerce/BIS",
    "government",
    "Whether the August 2026 remote-access draft went to trade groups, its legal basis without RASA, and whether the grandfathering ends (Q6 q4).",
    iq("Q6", 4),
    [f"{Q6F}#4 (Commerce/BIS)"],
    ["Q6.4.Commerce/BIS"],
)
target(
    "Malaysia MITI/MIDA and Johor officials",
    "government",
    "Any planned rule on Chinese tenants and the vetting queue (Q6 q6).",
    iq("Q6", 6),
    [f"{Q6F}#6 (Malaysia MITI/MIDA and Johor officials)"],
    ["Q6.6.Malaysia MITI/MIDA and Johor officials"],
)
target(
    "NDRC/MIIT (H200 approval practice)",
    "government",
    "H200 approvals per firm since August 2026 and the test applied (Q6 q7).",
    iq("Q6", 7),
    [f"{Q6F}#7 (NDRC/MIIT practice)"],
    ["Q6.7.NDRC/MIIT practice"],
)
target(
    "Nvidia",
    "chip vendor",
    "H200 units delivered to China and Hong Kong by quarter, the H200 inventory staged for China and the $7.88bn "
    "China-HQ revenue (Q6 q8); uptake of its location-verification software and buyers re-entering the Asian white list (q13).",
    iq("Q6", 8) + iq("Q6", 13),
    [f"{Q6F}#8 (Nvidia)", f"{Q6F}#13 (Nvidia)"],
    ["Q6.8.Nvidia", "Q6.13.Nvidia"],
    note="Merged: Q6 q8 and q13.",
)
target(
    "AMD",
    "chip vendor",
    "MI325 imports into China since February 2026, and MI308 units shipped in Q4 2025 and their ASP (Q6 q9).",
    iq("Q6", 9),
    [f"{Q6F}#9 (AMD)"],
    ["Q6.9.AMD"],
)
target(
    "Hong Kong data-centre operators",
    "compute operator",
    "Power and rack space for licensed H200s kept outside the mainland (Q6 q10).",
    iq("Q6", 10),
    [f"{Q6F}#10 (Hong Kong data-centre operators)"],
    ["Q6.10.Hong Kong data-centre operators"],
)
target(
    "Customs data analysts",
    "analyst/journalist",
    "GACC's monthly 2025-26 HS 847150 imports by origin with unit values (Q6 q12).",
    iq("Q6", 12),
    [f"{Q6F}#12 (Customs data analysts)"],
    ["Q6.12.Customs data analysts"],
)
target(
    "DOJ/BIS",
    "government",
    "Ratio of detected to estimated diversion in closed cases, and seizure data beyond individual cases (Q6 q14).",
    iq("Q6", 14),
    [f"{Q6F}#14 (DOJ/BIS)"],
    ["Q6.14.DOJ/BIS"],
)

# Q7.
Q7_12WHY = (
    "Die attaches per hour per bonder for TC-NCF and MR-MUF and bonders per 10k wspm line (Q7 q1); grinders, temporary bonders "
    "and TSV etchers per 10k wpm and the slowest front-side step (q2, 'same people')."
)
target(
    "HBM process engineer at an HBM maker",
    "fab engineer",
    Q7_12WHY,
    iq("Q7", 1) + iq("Q7", 2),
    [f"{Q7F}#1 (HBM process engineer at an HBM maker)", f"{Q7F}#2 (same people)"],
    ["Q7.1.HBM process engineer at an HBM maker"],
)
target(
    "TC-bonder applications engineer (Hanmi, ASMPT, Hanwha, SEMES, K&S)",
    "OEM staff",
    Q7_12WHY,
    iq("Q7", 1) + iq("Q7", 2),
    [f"{Q7F}#1 (TC-bonder applications engineer)", f"{Q7F}#2 (same people)"],
    ["Q7.1.TC-bonder applications engineer (Hanmi, ASMPT, Hanwha, SEMES, K&S)"],
)
target(
    "DISCO or Accretech field engineer",
    "OEM staff",
    "Grinders, temporary bonders/debonders and TSV etchers per 10k wpm on an HBM line, and whether TSV etch or Cu fill is the slowest front-side step (Q7 q2).",
    iq("Q7", 2),
    [f"{Q7F}#2 (DISCO or Accretech field engineer)"],
    ["Q7.2.DISCO or Accretech field engineer"],
)
target(
    "OSAT equipment lead (Tongfu, JCET, Huatian) or a former Tongfu Nantong engineer",
    "OSAT",
    "Whether Tongfu Nantong's five 热压键合机 run as TC-CUF bonders or as placement heads before mass reflow, their vendor, and whether "
    "the line is accepted and running at its 3,000 wafers/month design (Q7 q3).",
    iq("Q7", 3),
    [f"{Q7F}#3 (OSAT equipment lead)"],
    ["Q7.3.OSAT equipment lead (Tongfu, JCET, Huatian) or a former Tongfu Nantong engineer"],
)
for who in ["Hanmi or ASMPT China sales / field-service manager", "Korean equipment-industry analyst (Hana, Merrill)"]:
    target(
        who,
        "OEM staff" if who.startswith("Hanmi") else "analyst/journalist",
        "TC bonders shipped to Chinese customers in 2024-26, to whom, and who services them from where (Q7 q4).",
        iq("Q7", 4),
        [f"{Q7F}#4 ({who})"],
        [f"Q7.4.{who}"],
    )
target(
    "Hanmi / ASMPT / DISCO product-compliance staff",
    "OEM staff",
    "Whether their TC bonders and grinders contain US-origin controlled parts, software or ICs, and their classification (Q7 q5).",
    iq("Q7", 5),
    [f"{Q7F}#5 (Hanmi / ASMPT / DISCO product-compliance staff)"],
    ["Q7.5.Hanmi / ASMPT / DISCO product-compliance staff"],
)
target(
    "US toolmaker China service manager (Lam, AMAT, KLA)",
    "OEM staff",
    "Whether US persons have serviced tools at CXMT or Chinese OSAT HBM lines under licence since December 2024, and the share of the "
    "US-vendor HBM-relevant fleet in China already without OEM service (Q7 q6).",
    iq("Q7", 6),
    [f"{Q7F}#6 (US toolmaker China service manager)"],
    ["Q7.6.US toolmaker China service manager (Lam, AMAT, KLA)"],
    note="Not merged with Q1's former US-person field service engineers (R5-05): a current manager, not former staff.",
)
for who, cat in [("CXMT investor relations", "chipmaker"), ("Shanghai Pudong officials", "government"), ("TrendForce memory analyst", "analyst/journalist")]:
    target(
        who,
        cat,
        "Whether the Pudong 芯浦天英 HBM packaging plant is built and running, at what capacity and owned by whom, and CXMT's HBM "
        "DRAM wafer starts in 2026Q3 (Q7 q7); which constraint limits CXMT's HBM output (q8, 'same people').",
        iq("Q7", 7) + iq("Q7", 8),
        [f"{Q7F}#7 ({who})", f"{Q7F}#8 (same people)"],
        [f"Q7.7.{who}"],
    )
target(
    "ChosunBiz reporter (Hwang Min-gyu)",
    "analyst/journalist",
    "What 'front' and 'back' cover in the 30%/70% HBM yield split and why the headline is 25% (Q7 q9).",
    iq("Q7", 9),
    [f"{Q7F}#9 (ChosunBiz reporter)"],
    ["Q7.9.ChosunBiz reporter (Hwang Min-gyu)"],
)
target(
    "process-integration or equipment engineer at CXMT, XMC or Tongfu",
    "fab engineer",
    "Which domestic tools run on HBM lines today and their throughput and yield against the foreign incumbents (Q7 q10).",
    iq("Q7", 10),
    [f"{Q7F}#10 (process-integration or equipment engineer at CXMT, XMC or Tongfu)"],
    ["Q7.10.process-integration or equipment engineer at CXMT, XMC or Tongfu"],
)
target(
    "AMEC / NAURA / Hwatsing / KingSemi sales engineer",
    "domestic toolmaker",
    "Which domestic tools run on HBM lines today and their throughput and yield against the foreign incumbents (Q7 q10).",
    iq("Q7", 10),
    [f"{Q7F}#10 (AMEC / NAURA / Hwatsing / KingSemi sales engineer)"],
    ["Q7.10.AMEC / NAURA / Hwatsing / KingSemi sales engineer"],
    note="Not merged with Q3's domestic toolmakers' field-service managers (a different role; overlapping firms).",
)
target(
    "Quick / PrecixioNext / Qinghe management",
    "domestic toolmaker",
    "Whether any domestic TC bonder has passed qualification on an HBM 8-high line, when, and for which customer type (Q7 q11).",
    iq("Q7", 11),
    [f"{Q7F}#11 (Quick / PrecixioNext / Qinghe management)"],
    ["Q7.11.Quick / PrecixioNext / Qinghe management"],
)
target(
    "Hwatsing (thinning)",
    "domestic toolmaker",
    "Status of GH300 acceptance for HBM-grade thinning and of the XMC validation (Q7 q12).",
    iq("Q7", 12),
    [f"{Q7F}#12 (Hwatsing)"],
    ["Q7.12.Hwatsing (thinning)"],
)
target(
    "ACM Research / ACM Shanghai",
    "domestic toolmaker",
    "Which US-origin parts its Shanghai ECP tools still need since the Entity Listing (Q7 q13).",
    iq("Q7", 13),
    [f"{Q7F}#13 (ACM Research / ACM Shanghai)"],
    ["Q7.13.ACM Research / ACM Shanghai"],
)
target(
    "Materials buyer at a Chinese OSAT",
    "OSAT",
    "Suppliers and months of stock cover for NCF or underfill, MUF compound, temporary-bond adhesive, grinding wheels and dicing blades on HBM lines (Q7 q14).",
    iq("Q7", 14),
    [f"{Q7F}#14 (Materials buyer at a Chinese OSAT)"],
    ["Q7.14.Materials buyer at a Chinese OSAT"],
)

# Every respondent description in the lists is used by some row.
used = {m for t in TARGETS for m in t["mentions"]}
assert used == set(T_ITEMS), set(T_ITEMS) ^ used

# ---------------------------------------------------------------------------------------------------------------------
# Which targets could answer each question (for the report only), then write the tables.
# ---------------------------------------------------------------------------------------------------------------------
for n, t in enumerate(TARGETS, 1):
    t["id"] = f"IT-{n:03d}"

QCOLS = ["question_id", "question", "kind", "blocks", "params", "sources", "dedup_note", "voi_rank"]
TCOLS = ["target_id", "who", "category", "why", "question_ids", "params", "sources", "priority_in_source", "compliance_flag", "dedup_note", "voi_rank"]


def cite(i):
    """The citation of a source item, with its part when the id names one ('id|part')."""
    base, _, part = i.partition("|")
    c = ITEMS[base][1]
    return f"{c} [part: {part}]" if part else c


qrows = []
for q in OQS:
    bases = list(dict.fromkeys(i.split("|")[0] for i in q["items"]))
    note = ""
    if len(bases) > 1:
        labels = []
        for i in q["items"]:
            b, _, part = i.partition("|")
            labels.append(ITEMS[b][0] + (f" [{part}]" if part else ""))
        note = f"Merged {len(bases)} source items: " + "; ".join(labels) + "."
    if q["note"]:
        note = (note + " " + re.sub(r"\{(\w+)\}", lambda m_: KEY2OQ[m_.group(1)]["id"], q["note"])).strip()
    split = [i for i in q["items"] if "|" in i]
    qrows.append(
        {
            "question_id": q["id"],
            "question": q["question"],
            "kind": q["kind"],
            "blocks": "; ".join(q["blocks"]),
            "params": "; ".join(q["params"]),
            "sources": "; ".join(cite(i) for i in q["items"]),
            "dedup_note": note,
            "voi_rank": "",
        }
    )
trows = []
for t in TARGETS:
    trows.append(
        {
            "target_id": t["id"],
            "who": t["who"],
            "category": t["category"],
            "why": t["why"],
            "question_ids": "; ".join(KEY2OQ[k]["id"] for k in t["keys"]),
            "params": "; ".join(t["params"]),
            "sources": "; ".join(t["sources"]),
            "priority_in_source": t["priority"],
            "compliance_flag": t["flag"],
            "dedup_note": t["note"],
            "voi_rank": "",
        }
    )

# Sanity: no semicolons inside list elements, unique questions, every question id resolves.
for q in OQS:
    for i in q["items"]:
        assert ";" not in cite(i), (q["id"], i)
    for p in q["params"]:
        assert ";" not in p, (q["id"], p)
for t in TARGETS:
    for s_ in t["sources"]:
        assert ";" not in s_, (t["id"], s_)
for r in qrows:
    assert r["question"].strip().endswith("?"), r["question_id"]
assert len({r["question"] for r in qrows}) == len(qrows)
for r in trows:
    for p in r["params"].split("; "):
        if p:
            check_param(p)

os.makedirs(os.path.dirname(OUT_Q), exist_ok=True)
with open(OUT_Q, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=QCOLS, lineterminator="\n")
    w.writeheader()
    w.writerows(qrows)
with open(OUT_T, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=TCOLS, lineterminator="\n")
    w.writeheader()
    w.writerows(trows)

# ---------------------------------------------------------------------------------------------------------------------
# Report.
# ---------------------------------------------------------------------------------------------------------------------
n_items = len(ITEMS)
n_split = sum(1 for i in ITEMS if len(ITEM2KEYS[i]) > 1)
n_merged_rows = sum(1 for q in OQS if len({i.split("|")[0] for i in q["items"]}) > 1)
print(
    f"open_questions.csv: {len(qrows)} rows from {n_items} source items "
    f"({n_items - len(qrows)} fewer rows than items; {n_merged_rows} rows merge 2+ items; {n_split} items split across 2+ rows)"
)
by_kind: defaultdict[str, int] = defaultdict(int)
for q in OQS:
    by_kind[q["kind"]] += 1
print("  by kind:", dict(by_kind))
by_src: defaultdict[str, int] = defaultdict(int)
for item_key in ITEMS:
    by_src[item_key.split(".")[0]] += 1
print("  source items by origin:", dict(by_src))
n_t = len(T_ITEMS)
n_tm = sum(1 for t in TARGETS if len(t["mentions"]) > 1)
n_tsplit = sum(1 for m in T_ITEMS if sum(m in t["mentions"] for t in TARGETS) > 1)
print(
    f"interview_targets.csv: {len(trows)} rows from {n_t} source mentions "
    f"({n_t - len(trows)} fewer rows than mentions; {n_tm} rows merge 2+ mentions; {n_tsplit} mention split across 2 rows)"
)
by_tsrc: defaultdict[str, int] = defaultdict(int)
for mention in T_ITEMS:
    by_tsrc[mention.split(".")[0]] += 1
print("  target mentions by origin:", dict(by_tsrc))
answered = {k for t in TARGETS for k in t["keys"]}
print("  questions with no target:", len([q for q in OQS if q["key"] not in answered]), [q["id"] + ":" + q["kind"] for q in OQS if q["key"] not in answered])
brackets = sorted({p for q in OQS for p in q["params"] if p.startswith("[")})
print(f"  bracketed (not in model): {len(brackets)}")
for b in brackets:
    print("   ", b)
