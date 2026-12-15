"""Reviewed evidence links for derivations the bootstrap left as judgement.

Two reviews, each recorded in derivation_links.csv under its `review` label.

"step 3" (step3). The bootstrap linked a parameter to evidence only through ledger ids, claim ids and sourcing rows of the same
name. This review of judgement rows found many whose values come from a sourcing row filed under another name (B13b's
service.domestic_capacity_* rows, B15's reach rows, B21's reach rows behind the b21 rows, B6's memory rows, B11's node rows), and
B13b subsystem rows that the range rule widened. The decisions are listed here, as data, and applied to
evidence/tables/derivations.csv; each is checked against the values before it is applied:
- adopted: the parameter's values equal the evidence row's -> transformation (adopt_range, or table_columns for B13b's columns);
- widened: the parameter's range contains the evidence row's, with the same central -> bounding (widened_range);
- informed: the evidence informed a judgement whose values differ -> judgement, with the evidence ids and a note.
A link whose check fails is not applied, and is reported. Values never change: the params files regenerate byte for byte.

"phase 7 B.4" (phase7). A second review of the 836 judgement rows found evidence for 304 of them, much of it filed under another
name or cited by collection only. Its decisions are the P7_* tables below, as data, each checked against the values before it
is applied:
- adopted: the values are the evidence's -> transformation: adopt_range (the row's low, central and high), table_value (a point
  value that is the row's central), or adopt_values (the numbers, or for a lever the phrase naming it, that the row states);
- widened: the range contains the evidence row's, with the same central -> bounding: widened_range, or covers_evidence when the
  row has no low, central and high of its own;
- bounding: the range covers every number the evidence states for the quantity -> bounding (covers_evidence);
- informed: the evidence informed a judgement but does not give its values -> judgement, with the evidence ids and, in its reason,
  the nearest evidence and why it does not suffice.
Values the rows give only through arithmetic (a sum of rows, a weighted mean, 1 - w, a unit conversion) are a transformation by
`computed`, which evaluates a formula over the numbers the rows write, but only where the formula itself is written down: in the
parameter row's note, the evidence row's notes or the sourcing memo it cites (the reason says where). Where the values follow a rule
no document states (node_x's 0.5 and 2.5 times the central), or the evidence gives only part of them, the judgement is kept and its
reason names the evidence and the rule.
Besides the methods' own checks, a link is applied only if the derivation it writes gives exactly the values of the judgement it
replaces, and every number it relies on is written as a number in the cited row (not as part of another, as 4 in 0.04). Listed
with their reason and not applied: links whose evidence measures another quantity, and parameters held for other steps (those in
evidence/tables/proposals.csv, and the fix candidates the review found to contradict their A/B evidence), or whose evidence a later
review or correction has superseded (held() in phase7).
Writes evidence/tables/derivations.csv and evidence/tables/derivation_links.csv (each review's list and the outcome of each check;
the step-3 record is kept as it was written). `check` (tests/test_evidence.py): the committed tables hold every second-review link.

Usage: python -m pipeline.derivations.links
"""

from __future__ import annotations

import csv
import fnmatch
import json
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .methods import Context, call, writes_number

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
LINKS = TABLES / "derivation_links.csv"
F = "pipeline.derivations.methods:"
STEP3, PHASE7 = "step 3", "phase 7 B.4"
COLUMNS = ["param_id", "review", "relation", "evidence_ids", "values", "outcome"]

ADOPTED = {  # param -> sourcing evidence row with the same values under another name (file cited in the row's note unless stated)
    "conv.use_share_end": "B9-012",
    "nonfab.stockpile.end_yr": "B9b-006",
    "fleet.etch.ai_fab_share": "B14-018",
    "realloc.consumables.reach": "B15-026",
    "realloc.tools.reach": "B15-016",
    "realloc.service.reach": "B15-014",
    "realloc.parts.reach.etch": "B15-010",
    "realloc.tools.reach.etch": "B15-018",
    "realloc.parts.yield": "B15-012",
    "realloc.parts.reach.hbm": "B15-035",
    "realloc.tools.reach.hbm": "B15-035",
    "service.scanner.cover": "B13b-001",
    "service.scanner.cover_growth_q": "B13b-004",
    "service.scanner.cover_max": "B13b-006",
    "service.etch.cover_growth_q": "B13b-005",
    "service.hbm.cover": "B13b-003",
    "service.local_lag_q": "B18-018",
    "fold.q": "B18-023",
    "fold.relief_goods": "B18-024",
    "import.pullforward_share": "B18-013",
    "allyfold.reimpose_prob": "B19-017",
    "allyfold.reimpose_lag_q": "B19-018",
    "fleet.logic.ai_divert_q": "B20-012",
    "mem.import_stock_q": "B6-007",
    "mem.import_flow": "B6-009",
    "mem.alt_inference_value": "B6-015",
    "mem.alt_training_value": "B6-016",
    "mem.inference_share": "B6-017",
    "mem.inference_share_end": "B6-019",
    "mem.alt_b_ramp_q": "B6-014",
    "realloc.tools.reach.b21.hbm_tsv": "B21-028",
    "realloc.tools.reach.b21.hbm_depo": "B21-030",
    "realloc.tools.reach.b21.hbm_thin": "B21-032",
    "realloc.tools.reach.b21.hbm_bond": "B21-034",
    "realloc.tools.reach.b21.hbm_metro": "B21-037",
    "realloc.parts.reach.b21.hbm_tsv": "B21-029",
    "realloc.parts.reach.b21.hbm_depo": "B21-031",
    "realloc.parts.reach.b21.hbm_thin": "B21-033",
    "realloc.parts.reach.b21.hbm_bond": "B21-036",
    "realloc.parts.reach.b21.hbm_metro": "B21-038",
    "concession.licensed_add": "B9b-009",
    "concession.retal_relief": "B3-026",
    "retal.R1.acute_q": "B3-012",
    "west.perf_growth_q": "B9-010",
    "node.JP.dy_magnet.share": "B11-001",
    "node.JP.dy_magnet.upstream": "B11-005",
    "node.EU.dy_magnet.upstream": "B11-025",
    "node.JP.gallium.upstream": "B11-012",
    "node.EU.gallium.upstream": "B11-024",
    "node.JP.inp.upstream": "B11-015",
    "node.JP.faraday.upstream": "B11-016",
    "node.KR.battery.upstream": "B10-058",
    "west.dy_magnet.japan_share": "B3-019",
    "west.gallium.japan_share": "B3-020",
    "node.JP.gallium.share": "B3-020",
}
WIDENED = {  # param -> evidence row whose range the parameter contains, same central (widened by the range rule or on a second source)
    "fleet.logic.ai_use_share": "B14-005",
    "retal.TC.depth": "B3-009",
}
INFORMED = {  # param -> evidence rows that informed a judgement with different values
    "service.hbm.cover_growth_q": ["B13b-005"],
    "west.optics_module.soften_full_q": ["B10-007"],
    "west.nd_magnet.stock_months": ["B2-006"],
    "west.nd_magnet.design_out": ["B2-007"],
    "west.nd_magnet.design_lag_q": ["B2-008"],
    "west.nd_magnet.soften_full_q": ["B3-002"],
}
# B13b's subsystem table (sourcing/B13b_subsystems.csv): the model's svc.<table>.<subsystem>.<field> rows -> row
B13B_ROWS = {
    ("scanner", "light_source"): 1,
    ("scanner", "bandwidth"): 2,
    ("scanner", "lens"): 4,
    ("scanner", "stages"): 7,
    ("scanner", "sensors"): 10,
    ("scanner", "immersion"): 12,
    ("scanner", "handling"): 13,
    ("scanner", "calibration"): 15,
    ("scanner", "diagnostics"): 18,
    ("etch", "chamber"): 19,
    ("etch", "rf"): 20,
    ("etch", "software"): 21,
    ("tsv", "profile"): 22,
    ("bond", "alignment"): 23,
    ("hbm_other", "process"): 24,
}
B13B_FIELDS = {"recal": (2, "china_recal_"), "drift_q": (1, "drift_q_")}


def _f(x: str) -> float | None:
    return None if x in ("", None) else float(x)


def step3(D: pd.DataFrame, fields: dict[str, dict]) -> list[dict[str, str]]:
    """Apply the step-3 links to D (indexed by param_id), in place, as step 3 first applied them; one outcome row per link."""
    links: list[tuple[str, str, str, list[str] | None]] = [(p, "adopted", e, None) for p, e in ADOPTED.items()]
    links += [(p, "widened", e, None) for p, e in WIDENED.items()]
    links += [(p, "informed", ";".join(es), None) for p, es in INFORMED.items()]
    for (table, sub), n in B13B_ROWS.items():
        for field, (q, prefix) in B13B_FIELDS.items():
            links.append((f"svc.{table}.{sub}.{field}", "b13b", f"B13b_subsystems-{n:03d}.{q}", [prefix + k for k in ("low", "central", "high")]))
    out_rows = []
    for pid, relation, eid, cols in links:
        if pid not in D.index:
            out_rows.append(dict(param_id=pid, relation=relation, evidence_ids=eid, outcome="parameter not found"))
            continue
        d = D.loc[pid]
        if d.method != "judgement":
            out_rows.append(dict(param_id=pid, relation=relation, evidence_ids=eid, outcome=f"left as {d.method} (not a judgement)"))
            continue
        a = json.loads(d.args)
        v = (a["value_low"], a["value_central"], a["value_high"])
        first = eid.split(";")[0]
        f = fields[first]
        cl, cc, ch = cols or ["low", "central", "high"]
        ev = (f.get(cl, ""), f.get(cc, ""), f.get(ch, ""))
        try:
            pv, evv = tuple(_f(x) for x in v), tuple(_f(x) for x in ev)
        except ValueError:
            out_rows.append(dict(param_id=pid, relation=relation, evidence_ids=eid, outcome="not numeric"))
            continue
        equal = all((x is None and y is None) or (x is not None and y is not None and abs(x - y) < 1e-12) for x, y in zip(pv, evv))
        contains = False
        if None not in pv and None not in evv:
            plo, pc, phi = (float(x) for x in pv)  # type: ignore[arg-type]
            elo, ec, ehi = (float(x) for x in evv)  # type: ignore[arg-type]
            contains = plo <= elo + 1e-12 and phi >= ehi - 1e-12 and abs(pc - ec) < 1e-12
        ids = ";".join(dict.fromkeys(eid.split(";") + [i for i in d.evidence_ids.split(";") if i]))
        src = f.get("source", "")[:120] or "B13b's subsystem table (sourcing/B13b_subsystems.csv)"
        if relation in ("adopted", "b13b") and equal:
            if cols:
                D.loc[pid, ["method", "function", "evidence_ids", "args", "reason"]] = [
                    "transformation",
                    F + "table_columns",
                    ids,
                    json.dumps({"columns": cols, **({} if ev == v else {"display": list(v)})}),
                    f"B13b's subsystem row {first} ({src}), adopted as it stands (reviewed link, 2026-10-16).",
                ]
            else:
                args = {} if ev == v else {"display": list(v)}
                D.loc[pid, ["method", "function", "evidence_ids", "args", "reason"]] = [
                    "transformation",
                    F + "adopt_range",
                    ids,
                    json.dumps(args),
                    f"The values of sourcing row {first} ({f.get('parameter', '')}: {src}), filed under another name, adopted as they stand (reviewed link, 2026-10-16).",
                ]
            outcome = "applied: transformation"
        elif relation in ("widened", "b13b") and contains:
            args = {**a, **({"columns": cols} if cols else {})}
            D.loc[pid, ["method", "function", "evidence_ids", "args", "reason"]] = [
                "bounding",
                F + "widened_range",
                ids,
                json.dumps(args),
                f"Evidence row {first} ({ev[0]}|{ev[1]}|{ev[2]}) widened to the project's width rule or on a second source, central kept "
                f"(reviewed link, 2026-10-16; the row's note records the change).",
            ]
            outcome = "applied: bounding"
        elif relation == "informed" or relation == "b13b":
            D.loc[pid, ["evidence_ids", "reason"]] = [
                ids,
                d.reason + f" Informed by {eid} (values differ: {ev[0]}|{ev[1]}|{ev[2]}; reviewed link, 2026-10-16).",
            ]
            outcome = "applied: informed (judgement kept)"
        else:
            outcome = f"check failed ({relation}: parameter {v}, evidence {ev}); not applied"
        out_rows.append(dict(param_id=pid, relation=relation, evidence_ids=eid, outcome=outcome))
    return out_rows


# --- the second review of the judgement rows ("phase 7 B.4") -----------------------------------------------------------------------

P7_TAG = "phase-7 review, 2026-10-16"
P7_MARK = " Nearest evidence (phase-7 review, 2026-10-16): "
REDERIVED = re.compile(r"\[re-derivation (R[A-Z][A-Z0-9]*), [0-9-]+ \(D-HC-41\)")  # apply_rederive's record of the corpus re-derivation
NO_EVIDENCE = "No evidence row supports the values."
STEP3_INFORMED = re.compile(r" Informed by [\w.;-]+ \(values differ: [^)]*; reviewed link, 2026-10-16\)\.")
VALUED = ("adopt_values", "covers_evidence", "widened_range", "computed")  # methods that carry the values in their arguments

# param -> (evidence ids, the row read first; the method and its arguments; reason). Values are those of the judgement replaced.
P7_ADOPTED: dict[str, tuple[str, dict[str, Any], str]] = {
    "conv.use_share_end_yr": (
        "B9-012",
        {"function": "adopt_values", "from": {"B9-012": [2030]}},
        "B9-012 is China's use share in 2030 (0.5|0.75|0.95), the row conv.use_share_end adopts. The year by which that share is reached is the row's own date, 2030",
    ),
    "etch.tool_lever": (
        "B12-028",
        {"function": "adopt_values", "from": {"B12-028": ["USA+SGP+MYS 56.5%"]}},
        "B12-028, the 2025 customs origin of China's etch and deposition imports: US brands (made in the US, Singapore and Malaysia) 56.5%, Japan 23.4%, Korea and Taiwan 15.3%. The toy has one lever per tool group, and US brands are the largest; the row's note names Japan (TEL) as the second",
    ),
    "etch.esc.lever": (
        "B12-068;P1A-007",
        {"function": "adopt_values", "from": {"B12-068": ["Supports etch.esc.lever = JP"], "P1A-007": ["Japan = 84.68% of global production"]}},
        "Japan makes 84.7% of the world's electrostatic chucks (P1A-007, citing QY Research), and B12-068 says this supports etch.esc.lever = JP",
    ),
    "etch.rf_gen.lever": (
        "P1A-010",
        {"function": "adopt_values", "from": {"P1A-010": ["MKS and AE (both US) dominate"]}},
        "P1A-010: MKS and AE, both US firms, dominate plasma RF power in China; domestic makers hold under 12%, mostly in new domestic tools",
    ),
    **{
        f"litho_cn.vintage.{y}": (e, {"function": "table_value", "column": "central"}, t)
        for y, e, t in (
            (
                "2016",
                "B14-009",
                "B14-009 (CTS Table 25): Chinese-owned fabs bought 20|32|47 immersion tools before 2019, placed in 2016. The weight is the central; the model's weights carry no range",
            ),
            (
                "2019",
                "B14-010",
                "B14-010 (CTS Table 25): Chinese-owned fabs bought 6|8|11 immersion tools in 2019. The weight is the central; the model's weights carry no range",
            ),
            (
                "2020",
                "B14-011",
                "B14-011 (CTS Table 25): Chinese-owned fabs bought 12|15|19 immersion tools in 2020. The weight is the central; the model's weights carry no range",
            ),
            ("2021", "B14-012", "B14-012 (CTS Table 25, from the Select Committee's shipment data): Chinese-owned fabs bought 16 immersion tools in 2021"),
            ("2022", "B14-013", "B14-013 (CTS Table 25, from the Select Committee's shipment data): Chinese-owned fabs bought 21 immersion tools in 2022"),
            (
                "2023",
                "B14-014",
                "B14-014 (CTS Table 25, from the Select Committee's shipment data): Chinese-owned fabs bought 57 immersion tools in 2023: 35 NXT:1980i, 16 NXT:2050i and 6 NXT:2100i",
            ),
            ("2024", "B14-015", "B14-015 (CTS Table 25, from the Select Committee's shipment data): Chinese-owned fabs bought 90 NXT:1980i in 2024"),
            (
                "2025",
                "B14-016",
                "B14-016 (CTS Table 25): Chinese-owned fabs bought 78|94|114 immersion tools in 2025. The weight is the central; the model's weights carry no range",
            ),
        )
    },
    "hbm_bond.tool_lever": (
        "B12-053;B21-015",
        {"function": "adopt_values", "from": {"B12-053": ["Supports hbm_bond.tool_lever = KR"]}},
        "B12-053: Japan has 12.7% of world die attach, against Hanmi 23.6%, Besi 26.4% and ASMPT 16.4%, and the row says this supports hbm_bond.tool_lever = KR. B21-015: Hanmi has over 70% of TC bonders, 90% for HBM3E",
    ),
    "hbm_depo.tool_lever": (
        "B21-006",
        {"function": "adopt_values", "from": {"B21-006": ["AMAT (PVD, CVD, Reflexion CMP), Lam (Sabre 3D ECP, PECVD)"]}},
        "B21-006 puts US vendors (AMAT, Lam) at about half of China's installed TSV liner, Cu-fill and CMP tools, domestic tools included (0.3|0.5|0.75). The toy has one lever per tool group: the US",
    ),
    "hbm_metro.tool_lever": (
        "B21-022;B21-023",
        {"function": "adopt_values", "from": {"B21-022": ["KLA ~63% of global metrology/inspection (2024)"]}},
        "B21-022 puts US vendors (KLA, Onto) at 0.25|0.45|0.65 of China's HBM back-end metrology, and B21-023 Israeli ones (Camtek, Nova) at 0.1|0.25|0.45; Israel is not a lever in the model. The toy has one lever per tool group: the US",
    ),
    "hbm_thin.tool_lever": (
        "B12-052;B21-010",
        {"function": "adopt_values", "from": {"B12-052": ["Supports hbm_thin.tool_lever = JP"]}},
        "B12-052: Disco has 87% of world dicing and Japan 72-86% of China's grinder imports, and the row says this supports hbm_thin.tool_lever = JP. B21-010 puts Japan at 0.6|0.85|0.97 of China's thinning tools",
    ),
    "hbm_thin.wheel_blade.lever": (
        "B12-075",
        {"function": "adopt_values", "from": {"B12-075": ["Supports hbm_thin.wheel_blade.lever = JP"]}},
        "B12-075: Japan supplies 74.1% of China's imports of dicing blades and grinding wheels, and the row says this supports hbm_thin.wheel_blade.lever = JP",
    ),
    "hbm_tsv.tool_lever": (
        "B21-001",
        {"function": "adopt_values", "from": {"B21-001": ["KLA/SPTS (UK-made, US-owned; counted US)"]}},
        "B21-001 puts US vendors (Lam Syndion, AMAT, KLA/SPTS) at 0.2|0.5|0.8 of China's installed TSV etch fleet; by customs origin, US-brand plants send roughly 0.45-0.6 of its etch imports and Japan 30-42%. The toy has one lever per tool group: the US",
    ),
    "mem.alt_b_start_yr": (
        "B6-013",
        {"function": "adopt_values", "from": {"B6-013": [2029, 2032, "never"]}, "coded": {"2040": "never"}},
        "B6-013 puts the first volume year of a better capacity tier at 2029|2032|never. 'Never' (not within 2035) is written as 2040, a year past the model's horizon",
    ),
    "litho.tool_lever": (
        "B17-004;P2S-001",
        {"function": "adopt_values", "from": {"B17-004": ["2025 92.5"]}},
        "B17-004 (China customs, grade A): Dutch-origin tools were 92.5% of China's lithography imports in 2025 and 92.6% in Jan-Aug 2026, Japan 6.3%; P2S-001: about 343 ASML immersion tools at Chinese-owned fabs",
    ),
    "litho.light_src.lever_us": (
        "B17-050;P2A-052",
        {"function": "adopt_values", "from": {"B17-050": ["Cymer (US) or Gigaphoton (JP). US and Japan levers, not Dutch"]}},
        "B17-050: the light source is Cymer's (US) or Gigaphoton's (JP), on the US and Japanese levers, not the Dutch one; both are ASML-qualified on NXT immersion tools (P2A-052). This row is Cymer's",
    ),
    "litho.light_src.lever_jp": (
        "B17-050;P2A-052",
        {"function": "adopt_values", "from": {"B17-050": ["Cymer (US) or Gigaphoton (JP). US and Japan levers, not Dutch"]}},
        "B17-050: the light source is Cymer's (US) or Gigaphoton's (JP), on the US and Japanese levers, not the Dutch one; both are ASML-qualified on NXT immersion tools (P2A-052). This row is Gigaphoton's",
    ),
    "litho.dom_jp_part.lever": (
        "P2A-016;P2A-040",
        {"function": "adopt_values", "from": {"P2A-016": ["many critical components still imported from Japan"]}},
        "P2A-016 and P2A-040: 'many' (Tom's Hardware, citing the FT) or 'some' (The Information) critical components of China's domestic immersion tools are still imported from Japan. The part itself is not named",
    ),
    "track.tool_lever": (
        "B12-041",
        {"function": "adopt_values", "from": {"B12-041": ["TEL 92.6% and SCREEN 2.6% of world"]}},
        "B12-041: Tokyo Electron has 92.6% and SCREEN 2.6% of the world track market, and Japanese vendors about 0.9 of Chinese purchases, Kingsemi 7.9%",
    ),
    "litho.resist.dom_share0": (
        "B12-060;B12-063",
        {"function": "adopt_values", "from": {"B12-060": [0.01], "B12-063": [0.01]}},
        "B12-060 and B12-063: domestic ArF resist is under 1% of China's supply. The value is that bound",
    ),
    "svc.scanner_q1.setup.lambda_q": (
        "Q1-DRIFT-015;W1-130;W1-212",
        {"function": "adopt_values", "from": {"Q1-DRIFT-015": [0.1, 0.2, 0.3]}},
        "Q1's drift table, set-up row (Q1-DRIFT-015): major interruptions at 0.1|0.2|0.3 per tool-quarter, B13b's figure, an assumption the row grades D. Each needs a set-up calibration on reference wafers, W1-130 and W1-212",
    ),
    "svc.scanner_q1.setup.yield_loss": (
        "Q1-DRIFT-015",
        {"function": "adopt_values", "from": {"Q1-DRIFT-015": [0, 0.2, 0.33]}},
        "Q1's drift table, set-up row (Q1-DRIFT-015): v, the share of a tool's yield-value lost when qualification is not restored after an event, 0|0.2|0.33, an assumption the row grades D",
    ),
    "svc.scanner_q1.setup.hours": (
        "Q1-DRIFT-015;W1-127;W4-023",
        {"function": "adopt_values", "from": {"Q1-DRIFT-015": [0, 160, 500]}},
        "Q1's drift table, set-up row (Q1-DRIFT-015): 0|160|500 extra hours per major event, an assumption the row grades D. 160 h is W1-127's upper figure for one event type (a wafer-table swap, grade A), applied to all; 500 h is about three weeks, the EOTS turnaround in W4-023",
    ),
    "scenario.substitute_lag_q": (
        "TEXT_DIFF-003.5",
        {"function": "adopt_values", "from": {"TEXT_DIFF-003.5": [1, "scenario.substitute_lag_q (1 quarter: 240 days against 150)"]}},
        "The House substitute's deadlines are 240 days against 150 in the other texts (sec. 3(f)(1)-(2)); the bill-text row maps that to scenario.substitute_lag_q, one quarter",
    ),
    "west.battery.lever": (
        "P3S-019;P3S-016",
        {"function": "adopt_values", "from": {"P3S-019": ["MOFCOM No. 58"]}},
        "P3S-019: China's battery export controls (MOFCOM No. 58, October 2025) cover Li-ion batteries, cells and packs; suspended to 10 January 2027. The lever Z is that Chinese control",
    ),
    "west.yttrium.lever": (
        "P4A-003",
        {"function": "adopt_values", "from": {"P4A-003": ["MOFCOM Ann. 18"]}},
        "P4A-003: China's controls on medium and heavy rare earths (MOFCOM Ann. 18, April 2025) include yttrium and are still in force, outside the truce. The lever Z is that Chinese control",
    ),
    "west.optics_module.dc_share": (
        "B11-052",
        {"function": "adopt_range"},
        "The values of sourcing row B11-052: data centres' share of high-speed datacom optics demand, 0.4|0.7|0.85 (Coherent's segment mix, about 79%; a supplier's sales mix, not a share of demand), filed under another name",
    ),
    "west.hf.design_out": (
        "B10-129;B10-128",
        {"function": "table_value", "column": "central"},
        "B10-129 puts the share of fab HF use that can be redesigned away at 0|0|0.05 (own reasoning): there is no substitute for HF in oxide etch and clean (B10-128). The value is the central; the 0.05 high is not carried",
    ),
    "west.nd_magnet.design_lag_q": (
        "B10-038;B2-008",
        {"function": "adopt_range"},
        "The values of sourcing row B10-038: the redesign lag for NdFeB magnets, 2|6|16 quarters (ferrite EC fans, induction motors with drives), carried over unchanged from the dysprosium row, B2-008",
    ),
}
P7_WIDENED: dict[str, tuple[str, dict[str, Any], str]] = {
    "conv.power_lag_q": (
        "B7-003",
        {"function": "widened_range"},
        "B7-003 puts the time from order to an energised data-centre hall at 2|4|6 quarters (SemiAnalysis: 100 MW in about 12 months; permitting adds 3-6 months). The range contains it, with the same central; it is wider, 0-10, because grid connections take longer where power is short, as the row's note says",
    ),
    "etch.esc.mean_yr": (
        "P1A-049",
        {"function": "covers_evidence", "covers": {"P1A-049": [1, 2]}},
        "P1A-049: an ESC is typically replaced every 12-24 months (18 in a case study), a cycle of 1-2 years. The range covers it; the central, 1.5 years, is the 18-month case study, and the range was widened to 0.83-2.7 years for the robustness phase, as the row's note records",
    ),
    "service.etch.cover": (
        "B13b-002",
        {"function": "widened_range"},
        "B13b-002 puts the share of etch and deposition tools that fab staff and domestic servicers cover today at 0.5|0.8|1.0 (grade B for the direction, C for the number). The central is that row's; the low was widened to 0.2 by the phase-5 width rule, as the row's note records",
    ),
    "svc.scanner.stages.recal": (
        "B13b_subsystems-007.2;B13b_subsystems-008.2;B13b_subsystems-009.2",
        {
            "function": "covers_evidence",
            "covers": {"B13b_subsystems-007.2": [0.4, 0.7, 0.9], "B13b_subsystems-008.2": [0.4, 0.7, 0.9], "B13b_subsystems-009.2": [0.5, 0.8, 1.0]},
        },
        "B13b's three stage rows put the share of drift Chinese servicers can correct at 0.4|0.7|0.9 (position measurement), 0.4|0.7|0.9 (wafer table) and 0.5|0.8|1.0 (reticle stage). The range covers all three; the central, 0.72, is their mean weighted by drift (phase 4), and the low was widened to 0.28 by the phase-5 width rule",
    ),
    "svc.tsv.profile.node_x": (
        "B13b_subsystems-022.4",
        {"function": "covers_evidence", "covers": {"B13b_subsystems-022.4": [1.0, 2]}},
        "B13b's TSV etch row gives a node sensitivity of 1 (no mature-node comparison applies) and says taller stacks may raise it 1-2 times. The range, 1-2, covers both; the central is the row's 1",
    ),
    "svc.hbm_other.process.node_x": (
        "B13b_subsystems-024.4",
        {"function": "covers_evidence", "covers": {"B13b_subsystems-024.4": [1.0]}},
        "B13b's row for the other HBM back-end tools gives a node sensitivity of 1. The central is that value; the high, 2, is an allowance, as for the TSV etch row, svc.tsv.profile.node_x",
    ),
    "node.JP.tungsten.upstream": (
        "B11-013;B18-031",
        {"function": "widened_range"},
        "B11-013 puts China's share of the Japanese WF6 makers' tungsten input at 0.6|0.85|0.95 (inferred). The central and high are that row's; the low was widened to 0.3 on B18-031, which finds the reported stop of July 2026 unconfirmed and proposes widening downward",
    ),
    "west.hf.stock_months": (
        "B10-123",
        {"function": "widened_range"},
        "B10-123 puts fab HF stocks at 1|2|4 months (own reasoning: a hazardous liquid with limited storage). The range contains it, with the same central; its high, 6, is above the row's 4",
    ),
    "west.nd_magnet.stock_months": (
        "B10-033;B2-006",
        {"function": "widened_range"},
        "B10-033 puts NdFeB magnet stocks at 1|2.5|6 months (B2: US imports ran 1.2 months short in 2025). The range contains it, with the same central; its high, 12, is the dysprosium row's (B2-006), from which it was copied",
    ),
    "west.nd_magnet.resp_lag_q": (
        "B10-036",
        {"function": "widened_range"},
        "B10-036 puts the lag of non-Chinese magnet supply at 4|8|16 quarters (5-6 kt of new nameplate by end-2028 on top of about 17 kt Japanese-owned). The range contains it, with the same central; its low, 2, is below the row's 4",
    ),
    "west.nd_magnet.design_out": (
        "B10-039;B2-007",
        {"function": "widened_range"},
        "B10-039 puts the share of NdFeB magnet use that can be redesigned away at 0.5|0.7|0.95 (drives have no magnet-free design), carried over from the dysprosium row. The range contains it, with the same central; its low, 0, is the dysprosium row's (B2-007), from which it was copied",
    ),
}
P7_BOUNDING: dict[str, tuple[str, dict[str, Any], str]] = {
    "etch.rf_gen.dom_share0": (
        "P1A-010",
        {"function": "covers_evidence", "covers": {"P1A-010": [0.061, 0.038]}},
        "P1A-010: domestic makers had under 12% of China's plasma RF power market in 2024, the leading one 6.1% of the semiconductor segment and 3.8% of the total. The range, 0-0.12, covers these; the central, 0.01, is lower because, as the row's note says, those sales go into new domestic tools, not the installed Western fleet",
    ),
    "etch.us_vendor_share": (
        "B12-028",
        {"function": "covers_evidence", "covers": {"B12-028": [0.56, 0.66, 0.76]}},
        "B12-028 puts the US-brand share of China's etch and deposition imports at 0.56|0.66|0.76 (2025 customs origin: USA, Singapore and Malaysia 56.5%, Japan 23.4%). The range, 0.5-0.8, covers it; the central, 0.62, comes from Gartner's 2009 world etch shares, a little below the row's 0.66",
    ),
    "etch.sic_ring.jp_share": (
        "B12-070",
        {"function": "covers_evidence", "covers": {"B12-070": [0.15, 0.3, 0.5]}},
        "B12-070 puts the share of SiC etch rings made in Japan, and so reachable by a Japanese rule, at 0.15|0.3|0.5 (the main solid-SiC ring plant is Tokai Carbon's in Korea). The range, 0.15-1, covers it, but the central, 1, is far above the row's 0.3: the row's note keeps it at the phase-2 value under the widen-only rule",
    ),
    "realloc.tools.derate": (
        "B15-021;B15-024",
        {"function": "covers_evidence", "covers": {"B15-021": [0.7, 0.95, 1.0], "B15-024": [0.5, 0.85, 1.0]}},
        "B15-021 puts a relocated scanner of the same model at 0.7|0.95|1.0 of a native one's output, and B15-024 a relocated etch tool at 0.5|0.85|1.0. The range covers both; the central, 0.9, lies between their centrals, and the low was widened to 0.1 by the phase-5 width rule. Older immersion tools (B15-022, 0|0.5|0.9) reach below the low",
    ),
    "ally.leakage.JP": (
        "B17-032;B17-033",
        {"function": "covers_evidence", "covers": {"B17-032": [0.2, 0.9, 1.0], "B17-033": [0.9, 1.0]}},
        "B17-032 puts the share of Japan's 2023 tool controls that still reached China at 0.2|0.9|1.0 (Japan-origin tools ran 1.5 times their pre-control level), and B17-033 servicing leakage at 0.9|1.0|1.0 (Japan has no servicing rule). The range covers both; the row's note lowers the central to 0.6, by its own reasoning, for a mirror with a policy of denial",
    ),
    "ally.leakage.decay_q": (
        "B17-034",
        {"function": "covers_evidence", "covers": {"B17-034": [1, 4, 12, 1.3, 3.3, 8]}},
        "B17-034 puts the quarters for leakage to run off at 1|4|12: under a ban with a grandfather window it was gone in 1.3 quarters (3.3 from the announcement); under licensing it did not run off in 8. The range, 0.5-20, covers these; the central, 2, is below the row's 4",
    ),
    "litho.M0": (
        "B14-017;P2S-002;P2S-003;B14-016",
        {"function": "covers_evidence", "covers": {"B14-017": [9, 11, 14]}},
        "B14-017 (CTS Table 25): Chinese-owned fabs imported 9|11|14 immersion tools in 2026Q1. The range, 8-30 a quarter, covers it, and the 2024-25 pace of about 90 a year, 22.5 a quarter (P2S-002, P2S-003, B14-016). The central, 16, is the 2026 Jan-Aug trade pace times 0.84, as the row's note works it out",
    ),
    "litho.resist.jp_share": (
        "B12-060;B12-061",
        {"function": "covers_evidence", "covers": {"B12-060": [0.6, 0.76, 0.9], "B12-061": [0.5, 0.6, 0.7]}},
        "B12-060 puts Japanese firms' share of the ArF resist sold in China at 0.6|0.76|0.9 (by ownership), and B12-061 the share made in Japan at 0.5|0.6|0.7 (customs: 58-62%). The range covers both; the central, 0.7, lies between them. The high, the row's note says, needs Tokyo to reach its firms' plants in Korea and Taiwan",
    ),
    "scenario.sunset_q": (
        "TEXT_DIFF-003.6;TEXT_DIFF-004.6;P1S-026",
        {"function": "covers_evidence", "covers": {"TEXT_DIFF-003.6": [16, 17, 20]}},
        "The House texts end the Act five years after enactment (TEXT_DIFF-003.6, the substitute; TEXT_DIFF-004.6, H.R. 8170 as introduced). With the cuts starting 150 to 300 days after enactment they run about 16.7 to 18.4 quarters; the bill-text row maps this to 16|17|20 quarters after the cuts begin. The Senate texts have no sunset",
    ),
    "scenario.waiver_q": (
        "TEXT_DIFF-001.5;TEXT_DIFF-004.5;TEXT_DIFF-002.5",
        {"function": "covers_evidence", "covers": {"TEXT_DIFF-001.5": [0, 1]}},
        "The texts allow one waiver of the certification deadline of not more than 90 days (S. 4281 sec. 3(c)(4); H.R. 8170 sec. 3(d); SA 6691 the same, with a 30-day deferral). The bill-text row maps it to 0 to 1 quarter; the central, 0 (not used), is an executive decision",
    ),
    "node.stock_q": (
        "B18-028;B11-009;B11-014",
        {"function": "covers_evidence", "covers": {"B18-028": [1.5, 2, 4]}},
        "B18-028: Japanese WF6 makers kept delivering for 1.5|2|4 quarters after their Chinese feed was cut (5-6 months observed). The range, 1.5-8, covers it, and Japan's magnet buffer of 6-24 months (B11-009, 2-8 quarters); B11-014's tungsten buffer of 4-7 months reaches just below the low. The central lies between the magnet and WF6 cases",
    ),
    "node.soften_ceiling": (
        "B11-033;B11-034",
        {"function": "covers_evidence", "covers": {"B11-033": [0.3, 0.8, 1.0], "B11-034": [0, 0.3, 0.8]}},
        "B11-033 puts new non-Chinese supply after eight years at 0.3|0.8|1.0 of the lost Chinese supply for rare earths, and B11-034 at 0|0.3|0.8 for heavy rare earths. The range, 0-1, covers both; the central, 0.5, lies between them",
    ),
    "west.transformer.china_share": (
        "P3S-001;P3S-047;TD-010",
        {"function": "covers_evidence", "covers": {"P3S-001": [0.022], "P3S-047": [0.065], "TD-010": [0.021]}},
        "China supplied 2.2% of US imports of large power transformers in 2025 (P3S-001; 2.1% in the customs data, TD-010) and 6.5% of medium-voltage switchgear (P3S-047). The range, 0.015-0.2, covers these; the central, 0.04, is the top of the row's estimate for units over 100 MVA",
    ),
    "west.battery.stock_months": (
        "P3S-063;P3S-065",
        {"function": "covers_evidence", "covers": {"P3S-063": [2], "P3S-065": [3, 12]}},
        "P3S-063: one developer's safe-harboured battery stock is about 2 months of US installs; P3S-065 puts the stock at roughly 3-12 months (an inference). The range, 1-12, covers both; the central is the one-developer figure",
    ),
    "west.battery.sub_end_yr": (
        "P3S-067;P3S-064",
        {"function": "covers_evidence", "covers": {"P3S-067": [2028]}},
        "P3S-067 (Benchmark): US battery-storage cell demand outstrips North American production until 2028; P3S-064 (Wood Mackenzie) expects the sourcing rules to bite for two to four years from 2026. The range, 2028-2033, covers both; the central is 2029",
    ),
    "west.electronics.stock_months": (
        "B10-069;B10-094;B17-069;P4S-042",
        {"function": "covers_evidence", "covers": {"B10-069": [0.5, 1.5, 3], "B10-094": [0.5, 2, 4], "B17-069": [0.5, 0.75, 2]}},
        "B10 puts stocks of boards at 0.5|1.5|3 months (B10-069) and of legacy power chips at 0.5|2|4 (B10-094); B17-069 has 'a few weeks', 0.5|0.75|2, for the chips. The range, 0.5-6, covers all three; the central is the power-chip row's. P4S-042 adds that MLCC lead times run 20 weeks and more",
    ),
    "west.electronics.sub_cover": (
        "B10-073;B10-083;B10-091;B10-098;P4S-028;P4S-065",
        {"function": "covers_evidence", "covers": {"B10-073": [0.3, 0.6, 0.9], "B10-083": [0.4, 0.7, 0.9], "B10-091": [0.5, 0.8, 1], "B10-098": [0.6, 0.9, 1]}},
        "B10 puts the share of Chinese supply replaceable in two to three years at 0.3|0.6|0.9 for boards, 0.4|0.7|0.9 for passives, 0.5|0.8|1 for server subassemblies and 0.6|0.9|1 for legacy power chips (own reasoning). The range, 0-1, covers all four; the central, 0.5, is below each of their centrals. P4S-028 and P4S-065 put new South-East Asian board capacity in 2027-28",
    ),
    "west.transformer.dc_share": (
        "B11-051",
        {"function": "covers_evidence", "covers": {"B11-051": [0.1, 0.3, 0.4]}},
        "B11-051 puts data centres' share of electrical equipment demand at 0.1|0.3|0.4 (one supplier's orders and one scenario; no transformer-only share found). The range, 0.05-0.4, covers it; the central, 0.15, is half the row's",
    ),
    "west.dy_magnet.dc_share": (
        "B11-047;P4S-063",
        {"function": "covers_evidence", "covers": {"B11-047": [0.01, 0.03, 0.1], "P4S-063": [0.03]}},
        "B11-047 and P4S-063 (IEA): data centres are about 3% of magnet rare-earth demand by 2030 (0.01|0.03|0.1). The range, 0.003-0.1, covers it; the central, 0.02, is lower because, as the row's note says, hard drives are about 0.4% of world NdFeB use",
    ),
    "west.dy_magnet.resp_lag_q": (
        "B11-029;B11-028",
        {"function": "covers_evidence", "covers": {"B11-029": [1, 2, 4]}},
        "B11-029 (US customs, grade A): existing allied magnet capacity responded in 1|2|4 quarters (US imports from Japan rose from 12-19 t a month to 35-46 t from August 2025). The range, 1-16, covers it; the central, 3, lies between that and new capacity, which B11-028 puts at 6|12|20 quarters; its high, 20, lies above this row's 16",
    ),
    "west.battery.dc_share": (
        "B11-049",
        {"function": "covers_evidence", "covers": {"B11-049": [0.05, 0.1, 0.25]}},
        "B11-049 puts data centres' share of battery demand at 0.05|0.1|0.25 (75% of behind-the-meter storage, which is 14% of deployments). The range, 0.02-0.5, covers it; the central, 0.2, is twice the row's",
    ),
    "west.gallium.dc_share": (
        "B11-048",
        {"function": "covers_evidence", "covers": {"B11-048": [0.05, 0.11, 0.2]}},
        "B11-048 (IEA, IMF) puts data centres at 0.05|0.11|0.2 of gallium demand by 2030, against 2024 demand. The range, 0.02-0.3, covers it; the central is 0.1",
    ),
    "west.tungsten.design_lag_q": (
        "B10-143",
        {"function": "covers_evidence", "covers": {"B10-143": [6, 7, 8]}},
        "B10-143 (Korea Times): qualifying other WF6 suppliers takes 18-24 months, 6|7|8 quarters, and the row says it supports this one. The range, 4-20, covers it; the central is 8",
    ),
    "west.yttrium.pre_cut": (
        "P4S-011;P4S-013",
        {"function": "covers_evidence", "covers": {"P4S-011": [0.5]}},
        "P4S-011: China's exports of yttrium, dysprosium and terbium ran about 50% below the prior twelve months after April 2025; P4S-013: yttrium oxide to the US was 29 t in July 2026, against often more than 50 and sometimes more than 100 t a month before. The range, 0.3-0.95, covers the 50% fall and the 0.42-0.71 that P4S-013's tonnages imply; the central, 0.7, is at their top",
    ),
    "west.use_share": (
        "B9-013",
        {"function": "covers_evidence", "covers": {"B9-013": [0.6, 0.8, 0.95]}},
        "B9-013 puts the share of the West's installed compute in use at 0.6|0.8|0.95 (no fleet figure; Gartner load factor 0.6-0.7; on-demand capacity sold out). The range, 0.6-1, covers it; the central, 0.95, is at the row's high",
    ),
    "west.faraday.japan_share": (
        "B3-023",
        {"function": "covers_evidence", "covers": {"B3-023": [0.3, 0.5, 0.9]}},
        "B3-023 puts Japan's share of Faraday rotator supply at 0.3|0.5|0.9 (US and Japanese firms hold 'the vast majority'; Japan's own share is not given). The range is the row's; the central is 0.6 against its 0.5",
    ),
    "west.slack.priority": (
        "B11-044;B11-045",
        {"function": "covers_evidence", "covers": {"B11-044": [0.2, 0.6, 0.95], "B11-045": [0, 0.3, 0.8]}},
        "B11-044 puts the share of a shortage AI data centres avoid by being served first at 0.2|0.6|0.95 for commercially sold inputs, and B11-045 at 0|0.3|0.8 for magnets, where defence and carmakers come first. The range, 0-0.95, covers both; the central lies between them",
    ),
    "node.JP.faraday.share": (
        "B3-023",
        {"function": "covers_evidence", "covers": {"B3-023": [0.3, 0.5, 0.9]}},
        "B3-023 puts Japan's share of Faraday rotator supply at 0.3|0.5|0.9, a share of the US and Japanese supply together. The range is the row's; the central is 0.6 against its 0.5",
    ),
    "node.SEA.electronics.upstream": (
        "B11-026;B10-076",
        {"function": "covers_evidence", "covers": {"B11-026": [0.3, 0.5, 0.8]}},
        "B11-026 puts China's share of Vietnam's electronics inputs at 0.3|0.5|0.8, and the range is that row's. The central, 0.55, is B10-076's (grade A: Chinese laminate is 60% of Thai and 29% of Malaysian imports, glass cloth 56% and 87%), whose range, 0.29-0.87, is a little wider",
    ),
    "west.optics_module.china_share": (
        "B10-001;B10-002",
        {"function": "covers_evidence", "covers": {"B10-001": [0.5, 0.6, 0.67], "B10-002": [0.4, 0.6, 0.7]}},
        "B10-001 (Cignal AI) puts Chinese-headquartered makers at 0.5|0.6|0.67 of world datacom optics, and B10-002 at 0.4|0.6|0.7 of US hyperscalers' supply. The range, 0.3-0.7, covers both; the central, 0.55, is below their 0.6",
    ),
    "west.optics_module.design_lag_q": (
        "B10-009",
        {"function": "covers_evidence", "covers": {"B10-009": [8, 12, 20]}},
        "B10-009 puts the redesign lag for optical modules at 8|12|20 quarters (co-packaged and linear-drive optics move assembly to TSMC, ASE and Fabrinet). The range, 4-20, covers it; the central, 8, is below its 12. It matters only once design_out is above 0",
    ),
    "west.hf.resp_lag_q": (
        "B10-126",
        {"function": "covers_evidence", "covers": {"B10-126": [2, 4, 8]}},
        "B10-126 puts the lag to replace Chinese HF at 2|4|8 quarters (anhydrous HF from Mexico, the US and India, then purification requalified at each fab). The range, 2-12, covers it; the central, 6, is above its 4",
    ),
    "west.hf.soften_full_q": (
        "B10-126;B10-125",
        {"function": "covers_evidence", "covers": {"B10-126": [2, 4, 8]}},
        "B10-126 puts the lag to replace Chinese HF at 2|4|8 quarters. The range, 2-12, covers it; the central, 6, is above its 4 and above B10-125's judgement that a cut would cost one to three quarters of output, not years",
    ),
    "west.nd_magnet.dc_share": (
        "B11-047;P4S-063",
        {"function": "covers_evidence", "covers": {"B11-047": [0.01, 0.03, 0.1], "P4S-063": [0.03]}},
        "B11-047 and P4S-063 (IEA): data centres are about 3% of magnet rare-earth demand by 2030 (0.01|0.03|0.1). The range, 0.003-0.1, covers it; the central, 0.02, is copied from the dysprosium row",
    ),
}
# param -> (evidence ids; the nearest evidence and why it does not give the values)
P7_INFORMED: dict[str, tuple[str, str]] = {
    "conv.rent_stock0": (
        "Q6-1-028",
        "Q6-1-028 (ChinaTalk) puts China's offshore remote-access compute at about 1.0M H100e (0.6-1.8M) in early 2026. That is only the numerator: the share also needs the all-in starting stock and the leased fraction, which no evidence row gives.",
    ),
    "etch.M0_rel": (
        "B20-004",
        "B20-004 puts etch inflow relative to scanner inflow at 0.8|2|5, in the same units, on SMIC's advanced lines in 2023-25. That is SMIC's lines before the cut, not China's from 2027; the row keeps 0.3|1|2.",
    ),
    "etch.sic_ring.lever": (
        "P1S-053;B12-070",
        "P1S-053: CoorsTek makes most of its semiconductor SiC parts in Japan. But B12-070 puts the main solid-SiC ring plant in Korea (Tokai Carbon) and only 0.15-0.5 of the rings on a Japanese rule, and calls the JP lever doubtful; that share is carried by etch.sic_ring.jp_share.",
    ),
    "etch.sic_ring.dom_share0": (
        "B12-071;P1S-060",
        "B12-071 proposes 0|0.05|0.18: domestic firms had 18.3% of CVD-SiC parts in China in 2022, but mostly coated graphite, and solid-SiC etch parts were at sample stage in 2023; P1S-060's domestic maker makes epitaxy and MOCVD parts, not etch rings. The row keeps a lower range for qualified 12-inch etch rings.",
    ),
    "etch.esc.r": (
        "P1A-049;P1S-008",
        "P1A-049: a refurbished ESC reaches 80-95% of a new one's life, turned round in 2-4 weeks; P1S-008: Naura developed ESCs to replace worn parts in Lam tools. They show that repair exists; the share of failed chucks that can be repaired is a judgement.",
    ),
    "etch.esc.dom_share_end": (
        "P1A-039;P1A-008",
        "P1A-039 (grade A): Kema had delivered about ten domestic ESCs by end-2024; P1A-008: qualifying an ESC takes 2-3 years. These are counts and lags, not the domestic share at the end year.",
    ),
    "etch.rf_gen.mean_yr": (
        "P1A-057",
        "P1A-057: no maker discloses an RF generator's mean time between failures; a patent calls it 'undesirably low'. With no number, 1|3|6 years is a wide judgement.",
    ),
    "service.etch.cover_max": (
        "B13b-002;B13b-005",
        "B13b-002 puts today's etch cover at 0.5|0.8|1.0, and B13b-005 says there is little room to grow. No evidence row gives a ceiling for etch (B13b-006 is for scanners); the ceiling, 1, is the cover row's own high.",
    ),
    "service.hbm.cover_growth_q": (
        "B13b-005",
        "B13b-005 puts the growth of domestic service cover at 0|0.03|0.1 a quarter, the same values, but for etch and deposition tools; B13b has no row for the HBM back end.",
    ),
    "service.hbm.cover_max": (
        "B13b-003",
        "B13b-003 puts today's cover of HBM back-end tools at 0.3|0.6|0.9 and found no evidence on who services them. No row gives a ceiling; 1 is above that row's high.",
    ),
    "service.local_cover": (
        "B18-017;W3-067",
        "B18-017 and W3-067: ASML China had over 800 service engineers in 2023 and solved 95% of problems locally, and local hires do most OEM field labour in China (0.75|0.9|0.98). That is the local staff pool working with OEM parts and software; how many would stay, and what they could do without them, is not in evidence.",
    ),
    "litho_cn.vintage.2026": (
        "B14-017",
        "B14-017 (CTS Table 25): 9|11|14 immersion tools in 2026Q1. The weight, 58, adds the 47 tools of 2026Q2-Q4 at litho.M0's central (a judgement), which no evidence row covers.",
    ),
    "svc.severity.scanner": (
        "B13c-025",
        "B13c-025 proposed 0|1|5 for the common severity. The high was lowered to 3.3 so that, with a row's own deviation at its high (1.5), every row still reaches about five times its central; the shape (split triangular) was set by the phase-5 debate.",
    ),
    "svc.severity.process": (
        "B13c-027",
        "B13c-027 proposed 0|1|4 for the common severity of the etch, TSV, bonder and other HBM rows. The high was lowered to 3.3, as for the scanner row.",
    ),
    "hbm_tsv.chamber_kit.mean_yr": (
        "P1A-049",
        "P1A-049: an ESC is typically replaced every 12-24 months (18 in a case study). This row borrows the ESC's cadence for the TSV etch chamber kit (an analogue), widened from 1-2 years.",
    ),
    "hbm_tsv.chamber_kit.r": (
        "P1A-049",
        "P1A-049: a refurbished ESC reaches 80-95% of a new one's life. The kit also holds parts that are not refurbished, so this analogue sets the central at 0.5, below the ESC row's 0.7.",
    ),
    **{
        f"hbm_{g}.service_loss": (
            "B13-003;B5-003",
            "B13-003 and B5-003 put etch.service_loss at 0.05|0.3|0.6 (B for a US-only cut, C for a cut by every vendor). This row moved with it by analogy (same tool families and vendors), with the high widened to 0.95; there is no HBM-specific evidence.",
        )
        for g in ("tsv", "depo")
    },
    **{
        f"hbm_{g}.service_tau_q": (
            "B13-004;B5-004;B13-002;B5-002",
            "B13-004 and B5-004 (etch) and B13-002 and B5-002 (scanners) put the service time constant at 1|11|20 quarters: the same values, by analogy, with no HBM-specific evidence. B13-004 finds the observed shape a hump, and B13-002's aircraft analogues imply 30-80 quarters.",
        )
        for g in ("tsv", "depo", "bond", "thin", "metro")
    },
    "hbm_depo.us_vendor_share": (
        "B12-006;B12-007;B21-006;B21-007",
        "B12-006 and B12-007 (customs, grade A) put Japan at 0.096|0.12|0.136 of China's CVD imports and 0.04|0.07|0.106 of its PVD imports; the US share of US plus Japan (0.81-0.95) is worked out in the row's note, not stored as an evidence row. B21's HBM-line mix (US 0.5, Japan 0.12; B21-006, B21-007) gives a lower central, about 0.81.",
    ),
    "mem.alt_share_max": (
        "B6-011;B6-010",
        "B6-011 puts the supply of capacity-tier DRAM at 5|30|100 times the need, and B6-010 has that tier in volume in 2026, so supply does not cap the share. The share of logic output that can switch is another quantity; the low, 0.3, for designs that cannot switch, is unsourced.",
    ),
    "litho.N_W0": (
        "B17-023;P2S-001;B14-017",
        "B17-023 and P2S-001 (CTS): about 343 ASML immersion tools (312|343|383) at Chinese-owned fabs in 2026Q1; B14-017: 9|11|14 imports in 2026Q1. The row adds three more quarters of 2026 imports at litho.M0's rates (a judgement), 343 + 0.75 x 62 = 390, then widens.",
    ),
    "litho.light_src.r": (
        "P2S-068;P2S-021",
        "P2S-068: ASML runs a reuse and repair centre in Beijing; P2S-021: domestic lasers exist, but no non-OEM chamber refurbishment was found. The evidence is qualitative; the central, 0.3, is not sourced.",
    ),
    "litho.light_src.dom_share_end": (
        "P2A-033",
        "P2A-033 (Cymer's specifications): a 60 W, 6 kHz domestic source is in range on power; chamber life and bandwidth stability are unknown. That such a source exists does not give its share at the end year, a placeholder.",
    ),
    "litho.stage_optics.lever": (
        "B17-049;B17-051",
        "B17-051 puts the wafer stage on the Dutch lever (ASML, VDL; 0|1|1, C). But B17-049 (grade B) puts the projection optics in Germany (Zeiss, the sole source), reachable by a Dutch licence only in its high case (0|0|0.5): the single NL lever fits the stages, not the optics.",
    ),
    "litho.gen_spares.lever": (
        "B17-055;B17-056;B17-057",
        "B17's rows by part put the generic scanner modules on the Dutch lever: wafer handler 0|1|1 and frames and electronics 0.5|1|1 (C), machine software 1|1|1 (B). The spares kit itself is not a B17 row.",
    ),
    "litho.alpha_tool": (
        "P2A-016;P2A-040",
        "P2A-016 and P2A-040: domestic immersion output is capped by imported Japanese components and local supplier delays, and the 2027 plan is already ambitious; the central was lowered from 0.3 to 0.05 on this. The response rate itself is not measured.",
    ),
    "litho.vintage.2026": (
        "TRADE-A3-008;B14-017",
        "The trade-derived import rows (TRADE-A3) stop at 2025, and B14-017 counts 9|11|14 tools in 2026Q1. The weight, 47, is 2026Q2-Q4 at litho.M0's 62 a year (a judgement); no evidence row covers those quarters.",
    ),
    "litho.dom_jp_part.fleet_share": (
        "P2A-016;P2A-040",
        "P2A-016 and P2A-040: 'many' or 'some' critical components of domestic immersion tools come from Japan, a disputed wording that names no part. That is not a share, so the range is the whole interval.",
    ),
    "litho.covered_share": (
        "P2S-001;B14-006",
        "P2S-001 (CTS): 343 immersion tools at Chinese-owned fabs, about 396 with foreign-owned ones, with no split by firm; B14-006 puts the foreign-owned share at 0.1|0.13|0.19. No count by covered facility exists, so 0.3|0.8|1 is a placeholder between the facility and countrywide readings of the bill.",
    ),
    "track.service_loss": (
        "B13-003;B5-003;B12-039;B12-082",
        "B13-003 and B5-003 put etch.service_loss at 0.05|0.3|0.6; this row copies it, with no evidence specific to tracks. B12-039 (grade A): service and parts are 17-36% of Japanese toolmakers' revenue; B12-082: Japan has no rule on servicing or spares.",
    ),
    "track.service_tau_q": (
        "B13-004;B5-004",
        "B13-004 and B5-004 put etch.service_tau_q at 1|11|20 quarters; this row copies it, with no evidence specific to tracks.",
    ),
    "litho.resist.lever": (
        "B12-084",
        "B12-084 (grade A): Japan's control list has no photoresist item (Wassenaar 3C002 stops below 193 nm), so a resist cut needs a lever of its own. JPX is that construct, set by no text of the bill.",
    ),
    "litho.resist.delta_q": (
        "B12-063",
        "B12-063 puts volume domestic ArF resist at 2028|2031|2036 (domestic supply under 1%; the leading supplier sells about RMB 20m a year against a RMB 2.6bn market). Read as the same lag from 2027, that is 4|16|36 quarters, slower than this row's 4|10|24.",
    ),
    "litho.resist.dom_end_yr": (
        "B12-063",
        "B12-063 puts volume domestic ArF resist at 2028|2031|2036. The central and high are that row's; the low, 2029, is the generic domestic end year's, a year later than the row's.",
    ),
    "scenario.cut_start_q": (
        "TEXT_DIFF-001.5;TEXT_DIFF-003.5",
        "The texts set the US regulations at 150 days after enactment, 240 in the House substitute (TEXT_DIFF-001.5, TEXT_DIFF-003.5). The quarter of enactment, central 2027Q3, is a judgement.",
    ),
    "scenario.service_denial": (
        "P2S-048;TEXT_DIFF-003.1",
        "P2S-048 (Reuters) and TEXT_DIFF-003.1: under the House substitute servicing needs a licence, with no stated licensing policy and no longer a policy of denial. No approval rates exist, so the range is the whole interval.",
    ),
    "scenario.service_denial.presumption": (
        "TEXT_DIFF-002.1",
        "TEXT_DIFF-002.1: SA 6691 sec. 6040 requires a licence for servicing, with a presumption of denial. The text fixes the form of the policy; the share denied is a placeholder (no approval rates found).",
    ),
    "scenario.impose_lag_q": (
        "TEXT_DIFF-001.5;TEXT_DIFF-004.5",
        "TEXT_DIFF-001.5 and TEXT_DIFF-004.5: no text gives allied controls a date of their own, and certification needs findings that diplomacy is exhausted. 0|1|6 is a wide placeholder whose low, 0, allows no delay.",
    ),
    "node.soften_full_q": (
        "B11-031;B11-032;B11-033",
        "B11-031, B11-032 and B11-033 put new non-Chinese supply at 0|0.1|0.3 of the lost Chinese supply after 2 years, 0.1|0.4|0.8 after 4 and 0.3|0.8|1.0 after 8. The row reads that path as a ramp of about seven years (central 28 quarters); that is a reading, not a stated value.",
    ),
    "west.battery.sub_cover": (
        "P3S-066;P3S-067;P3A-018;P3S-054;P3A-055",
        "P3S-066, P3A-018 and P3S-054: US cell capacity of about 20 GWh (March 2026) heading to about 50 GWh by end-2026, against 58-70 GWh a year of demand; P3S-067: demand outstrips North American production until 2028. The row's note derives 0.75 (0.25-1) from these; the central was reverted to 0.5.",
    ),
    "west.goes.sub_cover": (
        "P3S-028;P3S-026",
        "P3S-028: a DLA contract for about 10.6 kt a year of US electrical steel; P3S-026: Korea and Japan supply 86% of direct US imports. That shows allied supply and a small domestic programme, not the share replaced; 0|0.5|1 is a placeholder.",
    ),
    "west.dy_magnet.sub_cover": (
        "P4S-062;B11-034",
        "P4S-062 (Lynas, grade A): a heavy rare-earth nameplate of 250 t a year of Dy oxide and 50 t of Tb by about late 2027, 75% pledged to Japan. B11-034 puts the heavy rare-earth ceiling after eight years at 0|0.3|0.8, centred lower than this placeholder's 0.5.",
    ),
    "west.electronics.china_share": (
        "P4S-057;P4S-059;P4S-060;TD-019;TD-012;B10-068",
        "The component rows run from 0.2% to 78% by item and measure: boards 53-56% of world output made in China (P4S-057); China's shares of US imports in Jan-Jul 2026 of boards 30.2%, MLCCs 6.9% and servers 0.2% (TD-019) and of server power supplies 20.9% (TD-012); boards for servers sold to the US 0.3|0.6|0.78 (B10-068). One share for the mix is a judgement.",
    ),
    "west.src.gas.share": (
        "P3A-020",
        "P3A-020 (GE Vernova, grade A): a gas turbine backlog of 116 GW at 2026Q2, the gate on new gas power. The share of new data-centre power from on-site gas (on-site 25-36% of additions, 94% of it gas; Enverus, McKinsey) is not in an evidence row.",
    ),
    "west.pv.china_share": (
        "B10-109",
        "B10-109 (grade A): China's direct share of US solar module imports is 0|0.001|0.01. This row includes the sub-tier (cells and wafers, about 95% Chinese per the IEA, not an evidence row), so it sits far above the direct share, and its low, 0.02, excludes the direct-only reading.",
    ),
    "west.inp.supply_growth": (
        "P4A-018",
        "P4A-018: JX Advanced Metals is spending JPY 120bn to expand InP capacity 7-10 times. That is a multiple over several years, not growth a quarter; the other company plans the row cites (7-27% a quarter) are not evidence rows.",
    ),
    "west.gallium.sub_cover": (
        "P4A-009;P4A-048;B11-031;B11-030",
        "P4A-009: non-Chinese gallium additions of about 170 t (about 24% of world supply), mostly in 2027; B11-031: no new non-Chinese gallium two years after a cut; B11-030: none producing 12 quarters after the control. The placeholder central, 0.5, is about twice the announced additions.",
    ),
    "west.faraday.china_share": (
        "P4S-050;B11-016",
        "P4S-050 (USGS, grade A): US terbium imports were 100% Chinese in 2021-24; B11-016 (unsourced) puts China's share of Japanese Faraday rotators' inputs at 0.3|0.7|1.0. The isolator channel itself is not in an evidence row; 0|0.6|0.95 is a judgement.",
    ),
    "west.faraday.pre_cut": (
        "P4S-013;P4S-011",
        "P4S-013: no Chinese dysprosium went to the US in July 2026, and 8 t of controlled rare-earth compounds and metals in June; P4S-011: China's exports of yttrium, dysprosium and terbium ran about 50% below the prior twelve months. How much licensed terbium still flows is unknown.",
    ),
    "west.faraday.reroute": (
        "P4S-020;P4A-040;P4A-060;P4S-051",
        "P4S-020: US gallium imports doubled after China's 2024 ban, through third countries; P4A-040: China now rewards tip-offs on that route; P4A-060 and P4S-051: gallium, dysprosium and terbium exports to Japan fell to zero in 2026. The central was lowered from 0.4 to 0.2 on this; the size is a judgement.",
    ),
    "west.goes.supply_own": (
        "P3A-027;P3S-026;P3S-040",
        "P3A-027, P3S-026 and P3S-040 (NLR): about 90% of high-grade electrical steel is imported, and no US output is of the grade large transformers need. The evidence is qualitative, with no tonnage; 0.65|0.9|1.5 is a judgement, the low borrowed from transformers.",
    ),
    "west.battery.supply_own": (
        "P3S-067",
        "P3S-067 (Benchmark): US battery-storage cell demand outstrips North American production until 2028. That supports the low end only; world capacity of 2-2.5 times demand (IEA, read as snippets) is not an evidence row.",
    ),
    "west.electronics.supply_own": (
        "P4S-042",
        "P4S-042: lead times for high-capacitance MLCCs run 20 weeks and more, with constraints through 2027. The row turns laminate and MLCC lead times into supply over demand (0.68-0.81); only the MLCC lead time is an evidence row.",
    ),
    "west.electronics.spare_china": (
        "P4S-030;P4S-032;P4S-031",
        "P4S-030, P4S-032 and P4S-031: the tight sub-tiers of AI boards are not Chinese (T-glass about 90% Nittobo; HVLP4 foil from Japanese and Luxembourg makers; high-end laminate over 60% Taiwanese and Japanese). For ordinary boards China is the swing supplier (the row's note); one share for both is a judgement.",
    ),
    "west.electronics.reroute": (
        "TD-020",
        "TD-020 (customs, grade A): Chinese boards are 73% of Mexico's board imports, 64% of Thailand's and 49% of Malaysia's, about 13 times US direct imports. That shows the exposure runs through assembly hubs; no source gives the share of a cut that still arrives.",
    ),
    "west.idle_usable": (
        "B13-009",
        "B13-009 puts conv.idle_usable, China's idle pool, at 0|0.3|1: the same values. This row is its Western mirror, with no Western evidence.",
    ),
    "west.transformer.stock_own": (
        "P3S-010;P3A-013",
        "P3S-010 and P3A-013: large transformers are built to order, with lead times of 30-36 months (up to 60 for the largest). That supports the low end, 0; the central and high are judgements (no source counts months of inventory).",
    ),
    "west.gate_late_share": (
        "B9-003",
        "B9-003 puts conv.growth_late_share, the China row, at 0|0.33|1: the same values. This row is its Western mirror, with no source of its own.",
    ),
    "node.EU.dy_magnet.share": (
        "B10-041;P4A-061",
        "B10-041 puts Europe's share of the West's non-Chinese magnets at 0.03|0.08|0.15 (VAC, Neo Narva; own reasoning); P4A-061 (grade A): VAC's European plants make 1,000 t (Hanau) and 500 t (Ulvila) a year. The placeholder, 0.05|0.15|0.3, is about twice B10-041.",
    ),
    "node.JP.germanium.upstream": (
        "B11-018",
        "B11-018 puts China's share of Korea's germanium inputs at 0.1|0.3|0.75: the same values. No Japanese figure exists, so the Korean row stands in.",
    ),
    "west.optics_module.stock_months": (
        "B10-004",
        "B10-004 puts hyperscalers' optical module stocks at 0.5|1.5|3 months (a market 30% short holds little stock). This placeholder is higher on every point.",
    ),
    "west.optics_module.soften_full_q": (
        "B10-007",
        "B10-007 puts the quarters until non-Chinese makers replace a material share at 4|8|12: the same values, but for a material share rather than the full softening path.",
    ),
    "west.nd_magnet.china_share": (
        "B10-032",
        "B10-032 (grade A): China's share of US magnet supply, direct and embedded, is 0.67|0.85|0.95. That is only the second factor of this row; the share of sites whose cooling needs NdFeB magnets is unsourced.",
    ),
    "west.nd_magnet.soften_full_q": (
        "B3-002;B3-001",
        "B3-002 puts west.dy_magnet.soften_full_q at 16|28|60 quarters: the same values, for dysprosium magnets. NdFeB magnets beyond the Dy grades have no row of their own; the generic row, B3-001, has 4|20|60.",
    ),
    "ymtc.us_share": (
        "P1S-039;B12-028",
        "P1S-039: YMTC's first two fabs were built 'largely on Western equipment', with no vendor split; B12-028 has since put the US-brand share of China's etch and deposition imports at 0.56|0.66|0.76. The row keeps the older national range.",
    ),
}
# param -> (the review's relation, evidence ids, the `computed` formula, reason): values computed from numbers the evidence states,
# by a formula written in the parameter row's note, the evidence row's notes or the sourcing memo the row cites (the reason says
# where).
_DEV = (
    "B13c-026;B13c-025",
    {"function": "computed", "inputs": {"w": ["B13c-026", 0.5]}, "formula": {"low": "1 - w", "central": "1", "high": "1 + w"}},
    "B13c-025 builds each subsystem row's drift as the common severity times the row's own triangular, T_r ~ Tri(c_r(1 - w), c_r, "
    "c_r(1 + w)), so the row's own deviation is 1 - w | 1 | 1 + w, with w the half-width relative to the central: B13c-026's central, "
    "0.5 (its range, 0.25-0.75, is not carried). The formula is in B13c-025's notes and sourcing/B13c.md, section 5; the row's note "
    "makes the value the row's own deviation from the common severity",
)
_RECAL_LENS = "(d3 * r3 + d4 * r4 + d5 * r5 + d6 * r6) / (d3 + d4 + d5 + d6)"
P7_COMPUTED: dict[str, tuple[str, str, dict[str, Any], str]] = {
    "svc.scanner.lens.drift_q": (
        "adopted",
        "B13b_subsystems-003.1;B13b_subsystems-004.1;B13b_subsystems-005.1;B13b_subsystems-006.1",
        {
            "function": "computed",
            "inputs": {
                "l3": ["B13b_subsystems-003.1", 0],
                "c3": ["B13b_subsystems-003.1", 0.005],
                "h3": ["B13b_subsystems-003.1", 0.02],
                "l4": ["B13b_subsystems-004.1", 0],
                "c4": ["B13b_subsystems-004.1", 0.01],
                "h4": ["B13b_subsystems-004.1", 0.04],
                "l5": ["B13b_subsystems-005.1", 0],
                "c5": ["B13b_subsystems-005.1", 0.005],
                "h5": ["B13b_subsystems-005.1", 0.03],
                "l6": ["B13b_subsystems-006.1", 0],
                "c6": ["B13b_subsystems-006.1", 0.005],
                "h6": ["B13b_subsystems-006.1", 0.02],
            },
            "formula": {"low": "l3 + l4 + l5 + l6", "central": "c3 + c4 + c5 + c6", "high": "h3 + h4 + h5 + h6"},
        },
        "Sums of B13b's four lens rows (illuminator and beam delivery; lens ageing; lens and reticle heating; contamination and "
        "transmission): drift_q 0|0.005|0.02, 0|0.01|0.04, 0|0.005|0.03 and 0|0.005|0.02 add up to 0|0.025|0.11. The formula is in the "
        "row's note ('Sums of the rows') and sourcing/B13c.md, section 1 ('lens 0.025 = 0.005 + 0.01 + 0.005 + 0.005'). B13c-003's "
        "Q1-based 0|0.023|0.11 (grade D) was not adopted",
    ),
    "svc.scanner.stages.drift_q": (
        "adopted",
        "B13b_subsystems-007.1;B13b_subsystems-008.1;B13b_subsystems-009.1",
        {
            "function": "computed",
            "inputs": {
                "l7": ["B13b_subsystems-007.1", 0],
                "c7": ["B13b_subsystems-007.1", 0.01],
                "h7": ["B13b_subsystems-007.1", 0.04],
                "l8": ["B13b_subsystems-008.1", 0],
                "c8": ["B13b_subsystems-008.1", 0.01],
                "h8": ["B13b_subsystems-008.1", 0.04],
                "l9": ["B13b_subsystems-009.1", 0],
                "c9": ["B13b_subsystems-009.1", 0.005],
                "h9": ["B13b_subsystems-009.1", 0.02],
            },
            "formula": {"low": "l7 + l8 + l9", "central": "c7 + c8 + c9", "high": "h7 + h8 + h9"},
        },
        "Sums of B13b's three stage rows (position measurement; wafer table and clamp; reticle stage): drift_q 0|0.01|0.04, 0|0.01|0.04 "
        "and 0|0.005|0.02 add up to 0|0.025|0.1. The formula is in the row's note ('Sums of the rows') and sourcing/B13c.md, section 1. "
        "B13c-004's Q1-based high of 0.109 (grade D) was not adopted",
    ),
    "svc.scanner.calibration.drift_q": (
        "adopted",
        "B13b_subsystems-015.1;B13b_subsystems-016.1;B13b_subsystems-017.1",
        {
            "function": "computed",
            "inputs": {
                "l15": ["B13b_subsystems-015.1", 0],
                "c15": ["B13b_subsystems-015.1", 0.01],
                "h15": ["B13b_subsystems-015.1", 0.05],
                "l16": ["B13b_subsystems-016.1", 0],
                "c16": ["B13b_subsystems-016.1", 0.015],
                "h16": ["B13b_subsystems-016.1", 0.06],
                "l17": ["B13b_subsystems-017.1", 0],
                "c17": ["B13b_subsystems-017.1", 0],
                "h17": ["B13b_subsystems-017.1", 0.01],
            },
            "formula": {"low": "l15 + l16 + l17", "central": "c15 + c16 + c17", "high": "h15 + h16 + h17"},
        },
        "Sums of B13b's three calibration rows (calibration after a part swap; fleet matching; updates and options): drift_q "
        "0|0.01|0.05, 0|0.015|0.06 and 0|0|0.01 add up to 0|0.025|0.12. The formula is in the row's note ('Sums of the rows') and "
        "sourcing/B13c.md, section 1. B13c-008's event-driven 0|0.07|0.239 (grade D) went to debate and was not adopted",
    ),
    "svc.scanner.lens.recal": (
        "widened",
        "B13b_subsystems-003.2;B13b_subsystems-004.2;B13b_subsystems-005.2;B13b_subsystems-006.2;B13c-017",
        {
            "function": "computed",
            "inputs": {
                "d3": ["B13b_subsystems-003.2", 0.005],
                "r3": ["B13b_subsystems-003.2", 0.6],
                "d4": ["B13b_subsystems-004.2", 0.01],
                "r4": ["B13b_subsystems-004.2", 0.6],
                "d5": ["B13b_subsystems-005.2", 0.005],
                "r5": ["B13b_subsystems-005.2", 0.8],
                "d6": ["B13b_subsystems-006.2", 0.005],
                "r6": ["B13b_subsystems-006.2", 0.5],
            },
            "formula": {"low": f"0.5 * {_RECAL_LENS}", "central": _RECAL_LENS, "high": f"1.5 * {_RECAL_LENS}"},
        },
        "The mean of B13b's four lens rows' Chinese correction shares, 0.6, 0.6, 0.8 and 0.5, weighted by their drift centrals, 0.005, "
        "0.01, 0.005 and 0.005, is 0.62: phase 4 took drift-weighted means (sourcing/B13c.md, section 1: 'Recal and node_x are "
        "drift-weighted means', 'recal 0.62'; B13c-017 states the same arithmetic). The phase-5 width rule then widened it "
        "symmetrically to +-50% of the central, 0.31-0.93, as the row's note and docs/RUNLOG.md (phase 5, A2) record",
    ),
    "track.A_ramp_q": (
        "adopted",
        "B12-042",
        {
            "function": "computed",
            "inputs": {"y_low": ["B12-042", 2028], "y_central": ["B12-042", 2030], "y_high": ["B12-042", 2035]},
            "formula": {"low": "(y_low - 2027) * 4", "central": "(y_central - 2027) * 4", "high": "(y_high - 2027) * 4"},
        },
        "B12-042 puts Kingsemi's immersion track in volume at the 7 nm class in 2028|2030|2035 (grade C; the year is a guess). The "
        "row's note derives the ramp from that substitution year; counted in quarters from the model's start, 2027Q1, (year - 2027) "
        "x 4 is 4|12|32",
    ),
    "litho.resist.cover_scale": (
        "adopted",
        "B12-062;B12-079",
        {
            "function": "computed",
            "inputs": {"m_low": ["B12-062", 3], "m_central": ["B12-062", 6], "m_high": ["B12-062", 12], "cover": ["B12-079", 12]},
            "formula": {"low": "m_low / cover", "central": "m_central / cover", "high": "m_high / cover"},
        },
        "B12-062 puts China's stocks of ArF resist at 3|6|12 months, bounded by shelf life. The row's note sets the stock relative to "
        "the common cover, stock.cover_months, whose central is 12 months (B12-079, the CXMT prospectus, grade A): 3, 6 and 12 over "
        "12 are 0.25|0.5|1",
    ),
    "retal.R1.acute_relief": (
        "adopted",
        "B3-007;B3-008",
        {
            "function": "computed",
            "inputs": {
                "a_low": ["B3-007", 0.25],
                "a_central": ["B3-007", 0.5],
                "a_high": ["B3-007", 0.8],
                "p_low": ["B3-008", 0],
                "p_central": ["B3-008", 0.3],
                "p_high": ["B3-008", 0.55],
            },
            "formula": {"low": "max(0, 1 - p_high / a_low)", "central": "1 - p_central / a_central", "high": "1 - p_low / a_high"},
        },
        "The row's note defines the value as the share of the acute cut lifted when it passes into its plateau, with a plateau depth "
        "of 0|0.3|0.55 (B3-008, B) against an acute depth of 0.25|0.5|0.8 (B3-007, A): 1 - plateau / acute is 0.4 at the centrals, 1 "
        "with no plateau, and nothing lifted, 0, once the plateau is as deep as the acute cut",
    ),
    **{
        f"svc.{t}.{s}.dev": ("adopted", *_DEV)
        for t, s in (
            ("scanner", "light_source"),
            ("scanner", "bandwidth"),
            ("scanner", "lens"),
            ("scanner", "stages"),
            ("scanner", "sensors"),
            ("scanner", "immersion"),
            ("scanner", "handling"),
            ("scanner", "calibration"),
            ("scanner", "diagnostics"),
            ("etch", "chamber"),
            ("etch", "rf"),
            ("etch", "software"),
            ("tsv", "profile"),
            ("bond", "alignment"),
            ("hbm_other", "process"),
        )
    },
    **{
        f"svc.scanner_q1.{s}.dev": ("adopted", *_DEV)
        for s in (
            "light_source",
            "bandwidth",
            "dose",
            "lens_ageing",
            "lens_heating_up",
            "lens_heating",
            "welle_up",
            "welle",
            "grid",
            "table",
            "clamp",
            "reticle",
            "level",
            "alignment",
            "immersion_up",
            "immersion",
            "handling",
            "setup_up",
            "setup",
            "matching_up",
            "matching",
            "diagnostics",
        )
    },
}
_NODE_X = (
    "The low and high are 0.5 and 2.5 times the central, to one decimal and floored at 1, the proportions of B13b-016's overlay "
    "row (2|4|10): every node_x row follows that rule, but no document states it, so the values stay a judgement."
)
# param -> (the review's relation, its evidence ids, why, sentence): judgements kept, because the rule their values follow is not
# written down anywhere, or because the evidence gives only part of them; the reason names the evidence and the rule.
P7_KEPT: dict[str, tuple[str, str, str, str]] = {
    "svc.scanner.bandwidth.node_x": (
        "adopted",
        "B13b_subsystems-002.4;B13b-016;B13c-020",
        "the rule is not documented",
        "B13b's line-narrowing row gives a node sensitivity of 3.0, the central. " + _NODE_X,
    ),
    "svc.scanner.lens.node_x": (
        "adopted",
        "B13b_subsystems-003.4;B13b_subsystems-004.4;B13b_subsystems-005.4;B13b_subsystems-006.4;B13b_subsystems-003.1;B13b_subsystems-004.1;B13b_subsystems-005.1;B13b_subsystems-006.1;B13b-016;B13c-021",
        "the rule is not documented",
        "The central, 3.4, is the drift-weighted mean of the four lens rows' node sensitivities, 3, 4, 4 and 2 (sourcing/B13c.md, "
        "section 1: node_x is a drift-weighted mean). " + _NODE_X,
    ),
    "svc.scanner.stages.node_x": (
        "adopted",
        "B13b_subsystems-007.4;B13b_subsystems-008.4;B13b_subsystems-009.4;B13b_subsystems-007.1;B13b_subsystems-008.1;B13b_subsystems-009.1;B13b-016;B13c-022",
        "the rule is not documented",
        "The central, 3.4, is the drift-weighted mean of the three stage rows' node sensitivities, 4, 3 and 3 (sourcing/B13c.md, section 1). " + _NODE_X,
    ),
    "svc.scanner.sensors.node_x": (
        "adopted",
        "B13b_subsystems-010.4;B13b_subsystems-011.4;B13b_subsystems-010.1;B13b_subsystems-011.1;B13b-016;B13c-023",
        "the rule is not documented",
        "The central, 3.5, is the drift-weighted mean of the two sensor rows' node sensitivities, 2.5 and 4 (sourcing/B13c.md, section 1). " + _NODE_X,
    ),
    "svc.scanner.calibration.node_x": (
        "adopted",
        "B13b_subsystems-015.4;B13b_subsystems-016.4;B13b_subsystems-017.4;B13b_subsystems-015.1;B13b_subsystems-016.1;B13b_subsystems-017.1;B13b-016;B13c-024",
        "the rule is not documented",
        "The central, 4.6, is the drift-weighted mean of the three calibration rows' node sensitivities, 4, 5 and 1 (sourcing/B13c.md, section 1). " + _NODE_X,
    ),
    "svc.etch.chamber.node_x": (
        "adopted",
        "B13b_subsystems-019.4;B13b-016",
        "the rule is not documented",
        "B13b's etch chamber row gives a node sensitivity of 2.5, the central. " + _NODE_X,
    ),
    "svc.bond.alignment.node_x": (
        "adopted",
        "B13b_subsystems-023.4;B13b-016",
        "the rule is not documented",
        "B13b's bonder row gives a node sensitivity of 1.5, the central. " + _NODE_X,
    ),
    "smic.jp_eff": (
        "adopted",
        "B17-032",
        "the rule is not documented",
        "B17-032 puts the leakage of Japan's July 2023 controls at 0.2|0.9|1.0 (Japan-origin tools ran 1.5 times their pre-control "
        "level). The values are one minus it with the ends reversed, 0|0.1|0.8, the share that bit, but neither the row's note nor "
        "B17 writes that rule, so the values stay a judgement.",
    ),
    "etch.A_ramp_q": (
        "bounding",
        "Q7-C-084;Q7-C-082",
        "the evidence gives part of the values",
        "Q7-C-084 (Yole) and Q7-C-082 (Goldman) put the localisation forecasts' end level in 2028-2030; from the model's start "
        "that is 4 quarters to the start of 2028 and 16 to the end of 2030, the ends. The central, 10, is a judgement.",
    ),
    "etch.qual_lag_q": (
        "bounding",
        "Q3-I-052",
        "the evidence gives part of the values",
        "Q3-I-052 (Piotech's filings, grade A) puts shipment to acceptance at 3-24 months, 1-8 quarters: the ends. The central, 3, "
        "is a judgement between repeat tools (3-6 months) and first-of-kind ones (15-24), as the row's note gives them.",
    ),
    "etch.sic_ring.mean_yr": (
        "bounding",
        "P1A-017",
        "the evidence gives part of the values",
        "P1A-017: SiC focus rings are replaced every 15-20 days, 0.041-0.055 years, inside the range. The central, 0.06 years "
        "(about 22 days), and the ends, widened for the robustness phase (the row's note), are a judgement.",
    ),
    "surge.window_q": (
        "bounding",
        "TEXT_DIFF-001.5;P1S-026",
        "the evidence gives part of the values",
        "TEXT_DIFF-001.5 and P1S-026: the US regulations are due 150 days after enactment, plus one waiver of up to 90 days, "
        "240 days or about 2.6 quarters. The central, 2.5, and the high, 3, are rounded readings of that window, and the low, 0.5, "
        "was lowered by the phase-5 width rule, so the values stay a judgement.",
    ),
    "hbm_thin.wheel_blade.cover_scale": (
        "widened",
        "B12-076",
        "the evidence gives part of the values",
        "B12-076 puts stocks of blades and wheels at 3|12|24 months (own reasoning, no data); at the common cover's "
        "central of 12 months its 12 months give the central, 1. The ends, 1.2 and 36 months at that cover (the row's "
        "note), are wider than the row's 3 and 24 and unsourced.",
    ),
    "litho.A_start": (
        "widened",
        "P2A-015;P2S-017;P2S-020",
        "the evidence gives part of the values",
        "P2A-015 and P2S-017: about 5 domestic immersion tools in 2026, 1.25 a quarter, the central; P2S-020 (contested): 12 by "
        "end-2026, 3 a quarter, the high. The low, 0.5, is a judgement.",
    ),
    "litho.A_end": (
        "widened",
        "P2A-015;P2S-017",
        "the evidence gives part of the values",
        "P2A-015 and P2S-017: about 20 domestic immersion tools in 2027, 5 a quarter, the central (the row's note: '20 a year is 5 "
        "a quarter'). The ends, 2 and 12, are a judgement: the 2027 plan is called ambitious.",
    ),
    "west.outbid_lag_q": (
        "bounding",
        "P3A-013;P4S-042",
        "the evidence gives part of the values",
        "P3A-013 and P4S-042 give lead times of 20 weeks and more for MLCCs, about 128 weeks for power transformers and 30-36 "
        "months for large ones, about 1.5 to 12 quarters. One row covers every input; its central, 4, is a judgement.",
    ),
    "etch.A_rel_start": (
        "bounding",
        "P1A-038;Q7-C-082",
        "the evidence gives part of the values",
        "P1A-038 (13.6% of equipment domestic, 2024) and Q7-C-082 (etch about 31%, 2025) give domestic value shares; as "
        "deliveries relative to imports, s / (1 - s), they are 0.16 and 0.45, and the row's note turns 26% and over 40% into "
        "0.35 and 0.67. The range covers these; its values are a judgement.",
    ),
    "etch.A_rel_end": (
        "bounding",
        "Q7-C-084;Q7-C-082;P1S-049",
        "the evidence gives part of the values",
        "Q7-C-084 (Yole: 39% domestic by 2030) and Q7-C-082 (Goldman: 28% by 2028) are 0.64 and 0.39 as deliveries relative "
        "to imports, s / (1 - s); the row's note puts etch at 50-60% domestic, 1.0-1.5. The range covers these; its values are "
        "a judgement.",
    ),
    "etch.delta_tool_q": (
        "bounding",
        "Q3-I-080",
        "the evidence gives part of the values",
        "Q3-I-080 (Piotech's annual reports, grade A): tools produced were flat in the year after the October 2022 rules (175, "
        "then 165) and doubled in the next (342), a response of about 4-8 quarters. The range covers it; its values are a "
        "judgement.",
    ),
    "litho.tau_D_rel": (
        "bounding",
        "P2S-019;P2A-016;Q3-D-051",
        "the evidence gives part of the values",
        "Q3-D-051 (grade A): the NXT:1950i makes 175 wafers an hour (200 with extensions), and P2S-019 and P2A-016 put the "
        "domestic tool level with it; against about 275 for a current tool (the row's note, not an evidence row) that is about "
        "0.64, the high. The low and central are a judgement.",
    ),
    "litho.qual_lag_q": (
        "bounding",
        "P2A-017;P2S-019",
        "the evidence gives part of the values",
        "P2A-017 and P2S-019: SMIC has tested the domestic tool since September 2025, with line use targeted from 2027 after "
        "qualification, about 5-6 quarters. The range covers it; its values are a judgement.",
    ),
    "litho.delta_tool_q": (
        "bounding",
        "P2S-019;P2A-017",
        "the evidence gives part of the values",
        "P2S-019 and P2A-017: the first domestic tool went into test at SMIC in September 2025, and line use is targeted "
        "from 2027; from the maker's founding in 2022 (the row's note, not an evidence row) that is about 12 and 20 "
        "quarters, the central and high. The low is a judgement.",
    ),
    "track.A_rel_start": (
        "widened",
        "B12-041",
        "the evidence gives part of the values",
        "B12-041 (grade B): Kingsemi has 7.9% of Chinese track purchases (7.6% in 2024, 10.4% in 2023); as deliveries "
        "relative to imports, s / (1 - s), that is 0.086, the central rounded. The ends are a judgement.",
    ),
    "west.transformer.supply_growth": (
        "widened",
        "TD-010",
        "the evidence gives part of the values",
        "TD-010 (customs, grade A): US imports of transformers over 100 MVA rose from 2,317 units in 2025 to 2,914 in "
        "the twelve months to June 2026, about a quarter more. The row's note blends that with an assumed 2-4% a year "
        "of domestic growth into about 4.9% a quarter, the central rounded; the blend and the ends are a judgement.",
    ),
    "west.goes.china_share": (
        "bounding",
        "TD-014;TD-010;P3S-060;P3S-042;P3S-001",
        "the evidence gives part of the values",
        "The row's note multiplies Mexico's share of US large-transformer imports (632 of 2,317 units, TD-010; 630 of "
        "2,268, P3S-001) by China's share of Mexico's electrical steel (54.7-59.0% in 2023-25, TD-014; at least 28.8%, "
        "P3S-060; 58%, P3S-042): 0.06-0.13 for large units, 0.13-0.28 for medium ones. The range covers these; its "
        "values are a judgement.",
    ),
    "west.transformer.resp_lag_q": (
        "bounding",
        "P3A-060;P3A-010;P3S-031",
        "the evidence gives part of the values",
        "P3A-060: HD Hyundai's Alabama plant runs from groundbreaking in March 2026 to completion in April 2027, "
        "about 4 quarters, the low; P3A-010 and P3S-031: Hitachi's new plants produce from 2028 and 2029. The central, "
        "8, and the high, 20, are a judgement.",
    ),
    "west.transformer.supply_own": (
        "bounding",
        "P3S-011;P3A-012;P3A-013",
        "the evidence gives part of the values",
        "P3S-011 and P3A-012 (Wood Mackenzie): supply deficits of 30% in 2025 and 15% in 2026, so supply at 0.70-0.85 "
        "of demand; P3A-013: lead times of 30-36 months against 12-18 before, about 0.73 (the row's note). The range "
        "covers these; its values are a judgement.",
    ),
    "node.EU.gallium.share": (
        "bounding",
        "TD-018",
        "the evidence gives part of the values",
        "TD-018 (customs, grade A): of 23,849 kg of US gallium imports in 2025, Germany sent 4,660 kg and Slovakia 968, "
        "against 893 from China, so 0.25 of the non-Chinese supply; US imports only. The range, a placeholder, covers it.",
    ),
    "node.KR.battery.share": (
        "bounding",
        "P3A-016;P3A-055",
        "the evidence gives part of the values",
        "P3A-016: Korea 9.9% and Japan 7.1% of US Li-ion imports against China's 66.5%, so 0.51 of the non-Chinese "
        "tonnage; P3A-055: Korean makers have over 80% of compliant storage-cell capacity, at or above the high. The "
        "central, 0.6, is a placeholder between them.",
    ),
}
# param -> (the review's relation, its evidence ids, why it is not applied): links whose evidence measures another quantity.
P7_NOT_LINKED: dict[str, tuple[str, str, str]] = {
    "idle.hbm.share": (
        "bounding",
        "Q3-I-035",
        "scope differs: Q3-I-035 (A) says CXMT as a whole had no significant idle fixed assets; that does not bound the idle share of the HBM back end, and an A-grade bounding would overstate it",
    ),
    "west.tungsten.japan_share": (
        "widened",
        "B3-021;B10-140;B18-027",
        "denominator differs: B3-021 is Japan's share of world high-end WF6 (0.25), the row its share of supply to Western fabs, which B18-027 (0.5 of the non-Chinese supply) and Korea's 80% from Japan put higher; a fix candidate like node.JP.tungsten.share",
    ),
    "west.inp.japan_share": (
        "widened",
        "B3-022",
        "denominator differs: B3-022 is Japan's share of world InP substrates (AXT's China-made output included), the row its share of supply to the West; a fix candidate like node.JP.inp.share",
    ),
}
# param -> (the review's relation, its evidence ids, why it is held): parameters other steps are changing, and the fix candidates
# (judgements that contradict A/B evidence, denominator mismatches), to be logged first.
P7_HELD: dict[str, tuple[str, str, str]] = {
    "west.germanium.sub_cover": (
        "informed",
        "P4A-048;P4A-009",
        "FIX-010 (docs/reorg/FIX_LOG.md): its citations corrected to its own material, which supersedes the informed link",
    ),
    "smic.nl_eff": (
        "informed",
        "B17-029;B17-030",
        "FIX-011 (docs/reorg/FIX_LOG.md): widened to contain the A-grade evidence, which supersedes the informed link",
    ),
    "west.optics_module.design_out": (
        "informed",
        "B10-010;B10-009",
        "FIX-013 (docs/reorg/FIX_LOG.md): widened to cover B10-010 (bounding), which supersedes the informed link",
    ),
    "west.hf.china_share": (
        "informed",
        "B10-119;B10-118;B10-122;B10-120",
        "FIX-011 (docs/reorg/FIX_LOG.md): widened to contain Korea's measured 0.48 (bounding), which supersedes the informed link",
    ),
    "node.JP.hf.upstream": (
        "informed",
        "B10-118",
        "FIX-011 (docs/reorg/FIX_LOG.md): widened to contain B10-118's 0.75 (bounding), which supersedes the informed link",
    ),
    "conv.rho": ("bounding", "Q4-P14;Q4-P13", "proposed in evidence/tables/proposals.csv (Q4-P15), which B.1 acts on"),
    "conv.N_Z0_quarters": ("bounding", "Q4-P02;Q4-P03", "proposed in evidence/tables/proposals.csv (Q4-P02), which B.1 acts on"),
    "conv.keep_share": ("informed", "Q4-3-006;Q4-3-026;Q4-D-004", "proposed in evidence/tables/proposals.csv (Q4-P16), which B.1 acts on"),
    "conv.life_max_q": ("bounding", "Q4-3-006;Q4-3-026;Q4-3-035;Q4-3-020", "proposed in evidence/tables/proposals.csv (Q4-P17), which B.1 acts on"),
    "conv.stock_growth_q": ("bounding", "Q4-P12", "proposed in evidence/tables/proposals.csv (Q4-P12), which B.1 acts on"),
    "nonfab.rented.reach": ("bounding", "B9b-022;Q6-P05", "proposed in evidence/tables/proposals.csv (Q6-P05), which B.1 acts on"),
    "etch.headroom": (
        "bounding",
        "B14-024;B14-027",
        "fix candidate: the central 1.1 is kept above B14-024's 0.75 against the B-grade direction that etch binds at SMIC's advanced lines (headroom below 1); also proposed (Q3-P10)",
    ),
    "fleet.logic.ai_fab_share": ("widened", "B14-001;B14-003", "proposed in evidence/tables/proposals.csv (Q3-P01), which B.1 acts on"),
    "fleet.hbm.ai_fab_share": ("widened", "B14-021", "proposed in evidence/tables/proposals.csv (Q3-P03, Q7-P64), which B.1 acts on"),
    "realloc.mix.reach": ("informed", "B15-001", "proposed in evidence/tables/proposals.csv (Q3-P14), which B.1 acts on"),
    "realloc.mix.lag_q": ("bounding", "Q3-P12", "proposed in evidence/tables/proposals.csv (Q3-P12), which B.1 acts on"),
    "realloc.mix.ramp_q": ("widened", "Q3-P13", "proposed in evidence/tables/proposals.csv (Q3-P13), which B.1 acts on"),
    "realloc.parts.reach": ("widened", "B15-004", "proposed in evidence/tables/proposals.csv (Q3-P19), which B.1 acts on"),
    "realloc.tools.lag_q": ("adopted", "B15-019", "proposed in evidence/tables/proposals.csv (Q3-P30), which B.1 acts on"),
    "ally.leakage.NL": (
        "widened",
        "B17-027;B17-026",
        "fix candidate (a scenario construct): the central 0.45 is the ban-with-grandfather case; the A-grade licensing record (B17-029, 0.88) and servicing (B17-031, 1.0) sit at or above the high",
    ),
    "ally.cert_q": (
        "informed",
        "B17-036;B17-037;B17-038",
        "fix candidate: contradicts its A/B evidence; B17-036 and B17-037 (A) and B17-038 (B) put the allied lags at 1.3-4.9 quarters (central 3.6), above the central 1 and the high 4",
    ),
    "fold.relief_service": ("adopted", "B18-024;Q5-P16;Q5-P19", "proposed in evidence/tables/proposals.csv (Q5-P15), which B.1 acts on"),
    "fold.retal_relief": (
        "informed",
        "B3-026",
        "fix candidate: the low 0.3 excludes B3-026 (A, 0|0.6|1): a concession can return none of the flow; concession.retal_relief uses B3-026 as it stands; also proposed (Q5-P20)",
    ),
    "fold.cert_extra_q": ("adopted", "Q5-P22", "proposed in evidence/tables/proposals.csv (Q5-P21), which B.1 acts on"),
    "nonfab.licensed.fill_prob": ("informed", "Q6-P10", "proposed in evidence/tables/proposals.csv (Q6-P10), which B.1 acts on"),
    "nonfab.licensed.share_ration": ("informed", "Q6-P11;B9b-001;Q6-2-038", "proposed in evidence/tables/proposals.csv (Q6-P11), which B.1 acts on"),
    "nonfab.licensed.share_fill": ("informed", "Q6-P12;B9b-001", "proposed in evidence/tables/proposals.csv (Q6-P12), which B.1 acts on"),
    "concession.licensed_add_ration": ("informed", "Q6-P22;B9b-009", "proposed in evidence/tables/proposals.csv (Q5-P45, Q6-P22), which B.1 acts on"),
    "concession.licensed_add_fill": ("informed", "B9b-009", "proposed in evidence/tables/proposals.csv (Q5-P46, Q6-P24), which B.1 acts on"),
    "idle.logic.share": ("widened", "B18-007;B14-029", "proposed in evidence/tables/proposals.csv (Q3-P08), which B.1 acts on"),
    "allyfold.NL.solo_prob": ("informed", "B19-009", "proposed in evidence/tables/proposals.csv (Q5-P29), which B.1 acts on"),
    "fleet.logic.ai_inflow_share": ("bounding", "B20-011", "proposed in evidence/tables/proposals.csv (Q3-P06), which B.1 acts on"),
    "hbm.headroom": ("widened", "B14-028", "proposed in evidence/tables/proposals.csv (Q7-P26), which B.1 acts on"),
    "hbm_bond.N_W0": ("informed", "Q7-P03", "proposed in evidence/tables/proposals.csv (Q7-P03), which B.1 acts on"),
    "hbm_bond.A_rel_start": ("informed", "Q7-P28;B21-041", "proposed in evidence/tables/proposals.csv (Q7-P28), which B.1 acts on"),
    "hbm_bond.A_rel_end": ("informed", "Q7-P29", "proposed in evidence/tables/proposals.csv (Q7-P29), which B.1 acts on"),
    "hbm_bond.alpha_tool": ("bounding", "Q7-P30", "proposed in evidence/tables/proposals.csv (Q7-P30), which B.1 acts on"),
    "hbm_bond.delta_tool_q": ("bounding", "Q7-P31", "proposed in evidence/tables/proposals.csv (Q7-P31), which B.1 acts on"),
    "hbm_bond.qual_lag_q": ("bounding", "Q7-P32;B21-043", "proposed in evidence/tables/proposals.csv (Q7-P32), which B.1 acts on"),
    "hbm_depo.N_W0": ("informed", "Q7-P07", "proposed in evidence/tables/proposals.csv (Q7-P07), which B.1 acts on"),
    "hbm_depo.A_rel_start": ("informed", "Q7-P43", "proposed in evidence/tables/proposals.csv (Q7-P43), which B.1 acts on"),
    "hbm_depo.A_rel_end": ("informed", "Q7-P44", "proposed in evidence/tables/proposals.csv (Q7-P44), which B.1 acts on"),
    "hbm_depo.alpha_tool": ("bounding", "Q7-P45", "proposed in evidence/tables/proposals.csv (Q7-P45), which B.1 acts on"),
    "hbm_depo.delta_tool_q": ("informed", "Q7-P46", "proposed in evidence/tables/proposals.csv (Q7-P46), which B.1 acts on"),
    "hbm_depo.qual_lag_q": ("bounding", "Q3-I-052;B21-044", "proposed in evidence/tables/proposals.csv (Q7-P47), which B.1 acts on"),
    "hbm_metro.N_W0": ("informed", "Q7-P05", "proposed in evidence/tables/proposals.csv (Q7-P05), which B.1 acts on"),
    "hbm_metro.A_rel_start": ("adopted", "B21-042;Q7-P48", "proposed in evidence/tables/proposals.csv (Q7-P48), which B.1 acts on"),
    "hbm_metro.alpha_tool": ("bounding", "Q7-P50;Q7-C-082", "proposed in evidence/tables/proposals.csv (Q7-P50), which B.1 acts on"),
    "hbm_metro.delta_tool_q": ("bounding", "Q7-P51", "proposed in evidence/tables/proposals.csv (Q7-P51), which B.1 acts on"),
    "hbm_metro.qual_lag_q": ("bounding", "Q7-P52;B21-043", "proposed in evidence/tables/proposals.csv (Q7-P52), which B.1 acts on"),
    "hbm_thin.N_W0": ("informed", "Q7-P04", "proposed in evidence/tables/proposals.csv (Q7-P04), which B.1 acts on"),
    "hbm_thin.A_rel_start": ("informed", "Q7-P33;B21-040", "proposed in evidence/tables/proposals.csv (Q7-P33), which B.1 acts on"),
    "hbm_thin.A_rel_end": ("informed", "Q7-P34", "proposed in evidence/tables/proposals.csv (Q7-P34), which B.1 acts on"),
    "hbm_thin.alpha_tool": ("bounding", "Q7-P35", "proposed in evidence/tables/proposals.csv (Q7-P35), which B.1 acts on"),
    "hbm_thin.delta_tool_q": ("widened", "Q7-P36", "proposed in evidence/tables/proposals.csv (Q7-P36), which B.1 acts on"),
    "hbm_thin.qual_lag_q": ("bounding", "Q7-P37;B21-043", "proposed in evidence/tables/proposals.csv (Q7-P37), which B.1 acts on"),
    "hbm_tsv.N_W0": ("informed", "Q7-P06", "proposed in evidence/tables/proposals.csv (Q7-P06), which B.1 acts on"),
    "hbm_tsv.A_rel_start": ("informed", "Q7-P38;B21-039", "proposed in evidence/tables/proposals.csv (Q7-P38), which B.1 acts on"),
    "hbm_tsv.A_rel_end": ("informed", "Q7-P39", "proposed in evidence/tables/proposals.csv (Q7-P39), which B.1 acts on"),
    "hbm_tsv.alpha_tool": ("bounding", "Q7-P40", "proposed in evidence/tables/proposals.csv (Q7-P40), which B.1 acts on"),
    "hbm_tsv.delta_tool_q": ("informed", "Q7-P41", "proposed in evidence/tables/proposals.csv (Q7-P41), which B.1 acts on"),
    "hbm_tsv.qual_lag_q": ("bounding", "Q7-P42;B21-044;Q3-I-052", "proposed in evidence/tables/proposals.csv (Q7-P42), which B.1 acts on"),
    "hbm_tsv.us_vendor_share": (
        "informed",
        "B21-001;B21-002;B21-005",
        "fix candidate: fixed at 1, though the row asks for a range once a source gives the HBM lines' vendor mix; B21 is that source and puts the US share near 0.77",
    ),
    "hbm.pre_cut.US": ("bounding", "Q7-P58;B5-016", "proposed in evidence/tables/proposals.csv (Q7-P58), which B.1 acts on"),
    "fleet.logic.ai_hbm_share": ("bounding", "Q3-P04;B14-002;B14-003", "proposed in evidence/tables/proposals.csv (Q3-P04), which B.1 acts on"),
    "allyfold.NL.solo_prob_fold": ("informed", "B19-001;B19-009;B19_episodes-001.3", "proposed in evidence/tables/proposals.csv (Q5-P31), which B.1 acts on"),
    "allyfold.NL.solo_after_us_q": ("widened", "B19_episodes-001.2;B19-003", "proposed in evidence/tables/proposals.csv (Q5-P32), which B.1 acts on"),
    "scenario.service_denial.aligned": (
        "bounding",
        "B17-040;TEXT_DIFF-001.2",
        "fix candidate (a scenario construct): the central 0.5 sits at B17-040's high; B17-040 (B) records Dutch and Japanese servicing denial of about 0",
    ),
    "concession.q": (
        "informed",
        "Q5-P35;B3_episodes-001.6;B3_episodes-003.6;B3_episodes-005.6;B18-023",
        "fix candidate: departs from the record; B18-023 (B) dates three concessions within a quarter and Q5-P35 proposes 0.25|1|6, below the low of 1 quarter; also proposed (Q5-P35)",
    ),
    "concession.relief_goods": ("informed", "Q5-P37;Q5-P40", "proposed in evidence/tables/proposals.csv (Q5-P36), which B.1 acts on"),
    "concession.relief_service": ("informed", "Q5-P42;Q5-P43", "proposed in evidence/tables/proposals.csv (Q5-P41), which B.1 acts on"),
    "concession.licensed_ramp_q": ("adopted", "B9b-009", "proposed in evidence/tables/proposals.csv (Q5-P47), which B.1 acts on"),
    "west.battery.china_share": (
        "bounding",
        "B10-057;P3S-016;TD-013",
        "fix candidate: the central 0.65 is China's share of US import tonnage used as a share of supply; B10-057 (A) gives a direct share of 0.39|0.5|0.69 and the row's own arithmetic 0.45",
    ),
    "west.inp.sub_cover": (
        "informed",
        "P4A-018;P4A-009;P4A-048",
        "fix candidate: the row cites P4A-009 and P4A-048, gallium and germanium rows; the InP row is P4A-018",
    ),
    "node.JP.tungsten.share": (
        "informed",
        "B18-027;B3-021",
        "fix candidate: defined as Japan's share of the West's non-Chinese supply but copies a world share (B3-021, 0.25); the matching row B18-027 gives 0.5",
    ),
    "node.JP.inp.share": ("informed", "B3-022", "fix candidate: defined as Japan's share of non-Chinese InP substrates but copies the world share (B3-022)"),
    "west.nd_magnet.origin_share": (
        "informed",
        "B10-032;TD-017",
        "fix candidate: the central 0.75 and high 0.9 lie below B10-032 (A, 0.67|0.85|0.95) and TD-017 (A, 89% of US sintered-NdFeB imports), which the row cites",
    ),
    "node.JP.hf.share": ("widened", "B10-130", "fix candidate: B10-130 is a world share; the row is a share of non-Chinese high-purity HF"),
    "smic.litho.headroom": ("bounding", "B14-026;B14-025", "proposed in evidence/tables/proposals.csv (Q3-P11), which B.1 acts on"),
}


def _writes(ctx: Context, eid: str, x: float) -> bool:
    """Whether evidence row eid writes the number x as a number of its own (methods.writes_number, the check `computed` makes)."""
    return writes_number(ctx, eid, x)


def _number(s: str) -> float | None:
    """s as a float, or None if it is not a number."""
    try:
        return float(s)
    except ValueError:
        return None


def _live(D: pd.DataFrame, ctx: Context, pid: str) -> tuple[str, str, str] | None:
    """A parameter's values from its live derivation (None if it cannot be computed here, e.g. a copy of another row)."""
    d = D.loc[pid]
    try:
        return call(d.function, ctx, [i for i in d.evidence_ids.split(";") if i], d.args)
    except Exception:  # e.g. a copy reads parameters derived before it: the values are only recorded, never relied on
        return None


def _why_not(ctx: Context, fn: str, ids: str, spec: dict[str, Any], values: tuple[str, str, str]) -> str:
    """Why a computed link may not be applied, beyond its method's own check; empty if it may."""
    stated: dict[str, list] = spec.get("from") or spec.get("covers") or {}
    for eid, xs in stated.items():
        for x in xs:
            if not isinstance(x, str) and not _writes(ctx, eid, float(x)):
                return f"{eid} does not write the number {x}"
    if fn == "adopt_values":  # every value is stated: a number the row writes, a phrase naming a lever, or a coded phrase
        nums = [float(x) for xs in stated.values() for x in xs if not isinstance(x, str)]
        phrases = [x for xs in stated.values() for x in xs if isinstance(x, str)]
        coded: dict[str, str] = spec.get("coded", {})
        for v in values:
            n = _number(v)
            if v == "":
                continue
            if v in coded:
                if coded[v] not in phrases:
                    return f"{v} stands for {coded[v]!r}, which the link does not cite"
            elif n is not None:
                if not any(math.isclose(n, m, rel_tol=1e-9, abs_tol=1e-12) for m in nums):
                    return f"the value {v} is not stated by the evidence"
            elif not phrases:
                return f"the value {v} is not stated by the evidence"
    if fn == "widened_range":  # the precedent's check: the same central
        cols = spec.get("columns", ["low", "central", "high"])
        ev, c = _number(ctx.fields(ids.split(";")[0]).get(cols[1], "")), _number(values[1])
        if ev is None or c is None or not math.isclose(ev, c, abs_tol=1e-12):
            return f"the central {values[1]} is not the evidence row's"
    return ""


def _computed(
    D: pd.DataFrame, ctx: Context, pid: str, relation: str, ids: str, spec: dict[str, Any], reason: str, held: str, method: str = "", keep_ids: bool = True
) -> tuple[str, str]:
    """Apply an adopted, widened or bounding link to D (indexed by param_id); (the values it was checked against, the outcome). The
    derivation cites the link's evidence ids, then those it cited before (keep_ids); a `computed` link cites the rows its formula
    reads and the rows that write the formula, no others (CONVENTIONS.md: a computed derivation names the evidence it reads)."""
    if pid not in D.index:
        return "", "parameter not found"
    d, values = D.loc[pid], _live(D, ctx, pid)
    vals = "|".join(values) if values else ""
    if held:
        return vals, f"held: {held}"
    if values is None:
        return "", f"left as {d.method} (its values are not computed here)"
    fn = spec["function"]
    margs = {k: v for k, v in spec.items() if k != "function"}
    args = ({"value_low": values[0], "value_central": values[1], "value_high": values[2]} if fn in VALUED else {}) | margs
    method = method or ("transformation" if relation == "adopted" else "bounding")
    cited = ids.split(";") + ([i for i in d.evidence_ids.split(";") if i] if keep_ids else [])
    target = [method, F + fn, ";".join(dict.fromkeys(cited)), json.dumps(args), f"{reason} ({P7_TAG})."]
    if d.method != "judgement" and not d.reason.endswith(f"({P7_TAG})."):  # a derivation this review wrote may be rewritten
        return vals, f"left as {d.method} (not a judgement)"
    try:
        got = call(target[1], ctx, target[2].split(";"), target[3])
    except (KeyError, ValueError) as e:
        return vals, f"check failed ({e}); not applied"
    if tuple(got) != tuple(values):
        return vals, f"check failed (the link gives {'|'.join(got)}); not applied"
    why = _why_not(ctx, fn, ids, margs, values)
    if why:
        return vals, f"check failed ({why}); not applied"
    D.loc[pid, ["method", "function", "evidence_ids", "args", "reason"]] = target
    return vals, f"applied: {method} ({fn})"


def _informed_reason(reason: str, ids: str, sentence: str) -> str:
    """A judgement's reason with the evidence that informed it: the bootstrap's 'no evidence row' becomes the list of rows, a step-3
    note on the same link ('values differ') gives way to the second review's, and that review's sentence comes last (written once).
    A reason that already holds the link's sentence is kept as it is (what later steps appended after it, such as the census rule's
    record, stays)."""
    if P7_MARK + sentence in reason:
        return reason
    r = STEP3_INFORMED.sub("", reason.split(P7_MARK)[0])
    r = r.replace(NO_EVIDENCE, f"Informed by evidence rows {', '.join(ids.split(';'))}.")
    return r + P7_MARK + sentence


def _informed(
    D: pd.DataFrame, ctx: Context, pid: str, ids: str, sentence: str, held: str, outcome: str = "applied: informed (judgement kept)"
) -> tuple[str, str]:
    """Add an informed link to a judgement in D (its evidence ids and reason); (the parameter's values, the outcome)."""
    if pid not in D.index:
        return "", "parameter not found"
    d, values = D.loc[pid], _live(D, ctx, pid)
    vals = "|".join(values) if values else ""
    if held:
        return vals, f"held: {held}"
    if d.method != "judgement":
        return vals, f"left as {d.method} (not a judgement)"
    have = [i for i in d.evidence_ids.split(";") if i]
    # a link's row that a later row corrects, and the derivation reads the correction (the census-correction rule), stays replaced
    link = [i for i in ids.split(";") if i and not (_corrections(ctx, i) & set(have))]
    D.loc[pid, ["evidence_ids", "reason"]] = [";".join(dict.fromkeys(link + have)), _informed_reason(d.reason, ids, sentence)]
    return vals, outcome


def _supersedes(ctx: Context) -> dict[str, str]:
    """Correcting row -> the row it corrects (the `supersedes` ingest keeps in legacy_fields)."""
    return {k: str(v["fields"].get("supersedes", "")) for k, v in ctx.evidence.items() if isinstance(v.get("fields"), dict) and v["fields"].get("supersedes")}


def _corrections(ctx: Context, i: str) -> set[str]:
    """Every later row that corrects row i, directly or through a chain of corrections."""
    up = _supersedes(ctx)
    out: set[str] = set()
    frontier = {i}
    while frontier:
        frontier = {new for new, old in up.items() if old in frontier} - out
        out |= frontier
    return out


def _corrected_from(ctx: Context, i: str, rows: set[str]) -> str:
    """The row of `rows` that row i is, or corrects directly or through a chain of corrections ('' if none)."""
    up, seen = _supersedes(ctx), set()
    while i and i not in rows and i not in seen:
        seen.add(i)
        i = up.get(i, "")
    return i if i in rows else ""


def phase7(D: pd.DataFrame, ctx: Context) -> list[dict[str, str]]:
    """Apply the second review's links to D (indexed by param_id), in place; one outcome row per reviewed parameter."""
    proposals = set(pd.read_csv(TABLES / "proposals.csv", dtype=str, keep_default_na=False).param)
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False, usecols=["evidence_id", "collection"])
    census = set(E.evidence_id[E.collection == "CEN7"])  # the census's correcting rows
    qa_rows = set(E.evidence_id[E.collection.isin(["QA", "QAG"])])  # QA's correcting rows (D-HC-46)

    def held(pid: str) -> str:  # held by the review's decision, proposed since (proposals.csv names may hold wildcards), or corrected
        if pid in P7_HELD:
            return P7_HELD[pid][2]
        # the corpus re-derivation (D-HC-41/42; pipeline.derivations.apply_rederive) reviewed the derivation again, verified by an
        # independent check, and recorded what it found in the reason: the later review supersedes the link, as the census does
        block = REDERIVED.search(D.loc[pid, "reason"]) if pid in D.index else None
        if block:
            return (
                f"linked here first; the corpus re-derivation then reviewed the derivation (block {block.group(1)}, D-HC-41; "
                f"docs/hillclimb/rederive/{block.group(1)[1:]}/applied.csv), which supersedes the link"
            )
        # the census's correcting rows the derivation reads, or reads through a later correction of them (evkit's repairs)
        cites = ({_corrected_from(ctx, i, census) for i in D.loc[pid, "evidence_ids"].split(";") if i} - {""}) if pid in D.index else set()
        if cites:
            return (
                f"linked here first; the census then corrected its evidence and C.1 carried the correction into the derivation "
                f"({', '.join(sorted(cites))}; validation/census/parameter_effects.csv), which supersedes the link"
            )
        # QA's quote pass and its downgrades (collections QA, QAG; D-HC-46), which the census rule carries the same way
        qa = ({_corrected_from(ctx, i, qa_rows) for i in D.loc[pid, "evidence_ids"].split(";") if i} - {""}) if pid in D.index else set()
        if qa:
            return (
                f"linked here first; QA's quote pass then corrected its evidence (quotes, grades and notes, values unchanged) and the "
                f"census rule carried the correction into the derivation ({', '.join(sorted(qa))}; D-HC-46), which supersedes the link"
            )
        hits = sorted(p for p in proposals if fnmatch.fnmatchcase(pid.split("@")[0], p))
        return f"proposed in evidence/tables/proposals.csv ({', '.join(hits)}), which B.1 acts on" if hits else ""

    rows = []
    for relation, table in (("adopted", P7_ADOPTED), ("widened", P7_WIDENED), ("bounding", P7_BOUNDING)):
        for pid, (ids, spec, reason) in table.items():
            vals, outcome = _computed(D, ctx, pid, relation, ids, spec, reason, held(pid))
            rows.append(dict(param_id=pid, review=PHASE7, relation=relation, evidence_ids=ids, values=vals, outcome=outcome))
    for pid, (relation, ids, spec, reason) in P7_COMPUTED.items():
        vals, outcome = _computed(D, ctx, pid, relation, ids, spec, reason, held(pid), method="transformation", keep_ids=False)
        rows.append(dict(param_id=pid, review=PHASE7, relation=relation, evidence_ids=ids, values=vals, outcome=outcome))
    for pid, (ids, sentence) in P7_INFORMED.items():
        vals, outcome = _informed(D, ctx, pid, ids, sentence, held(pid))
        rows.append(dict(param_id=pid, review=PHASE7, relation="informed", evidence_ids=ids, values=vals, outcome=outcome))
    for pid, (relation, ids, why, sentence) in P7_KEPT.items():
        vals, outcome = _informed(D, ctx, pid, ids, sentence, held(pid), outcome=f"kept as judgement: {why}; the reason names the evidence and the rule")
        rows.append(dict(param_id=pid, review=PHASE7, relation=relation, evidence_ids=ids, values=vals, outcome=outcome))
    for kind, table2 in (("not applied", P7_NOT_LINKED), ("held", P7_HELD)):
        for pid, (relation, ids, why) in table2.items():
            values = _live(D, ctx, pid) if pid in D.index else None
            rows.append(
                dict(param_id=pid, review=PHASE7, relation=relation, evidence_ids=ids, values="|".join(values) if values else "", outcome=f"{kind}: {why}")
            )
    return rows


def _load() -> tuple[pd.DataFrame, Context]:
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    return D, Context(evidence={r.evidence_id: dict(fields=json.loads(r.legacy_fields), grade=r.grade) for r in E.itertuples()})


def check() -> list[str]:
    """Problems with the second review's links (empty when every check passes).

    Applied again to the committed derivations they change nothing, so derivations.csv holds each link, which gives the values of
    the judgement it replaced; and their outcomes are the ones derivation_links.csv records. The values recorded for a held or
    unapplied link are those of its parameter when the links were last applied; other steps (e.g. adopted proposals) may have
    changed that parameter since, so they are not compared."""
    D, ctx = _load()
    before = D.copy()
    rows = phase7(D, ctx)
    problems = [
        f"{p}: derivations.csv does not hold its phase-7 link (python -m pipeline.derivations.links)" for p in D.index if not D.loc[p].equals(before.loc[p])
    ]
    rec = pd.read_csv(LINKS, dtype=str, keep_default_na=False)
    rec = rec[rec.review == PHASE7].set_index("param_id")
    if len(rec) != len(rows):
        problems.append(f"derivation_links.csv lists {len(rec)} phase-7 links, the review {len(rows)}")
    for r in rows:
        if r["param_id"] not in rec.index:
            problems.append(f"{r['param_id']}: not in derivation_links.csv")
            continue
        ours = r["outcome"].startswith("applied")
        got = (r["outcome"], r["values"] if ours else "")
        recorded = (rec.loc[r["param_id"], "outcome"], rec.loc[r["param_id"], "values"] if ours else "")
        if got != recorded:
            problems.append(f"{r['param_id']}: derivation_links.csv records {recorded}, the check gives {got} (python -m pipeline.derivations.links)")
    return problems


def main() -> None:
    """Apply the step-3 links and the phase-7 review to the derivations and write the links table."""
    D, ctx = _load()
    old = pd.read_csv(LINKS, dtype=str, keep_default_na=False) if LINKS.exists() else pd.DataFrame(columns=COLUMNS)
    if "review" not in old.columns:  # the step-3 file had no review or values column
        old.insert(1, "review", STEP3)
        old.insert(4, "values", "")
    s3 = old[old.review == STEP3].to_dict("records")
    if not s3:  # step 3 runs once: afterwards its links are no longer judgements, and its record is kept
        s3 = [dict(r, review=STEP3, values="") for r in step3(D, {k: v["fields"] for k, v in ctx.evidence.items()})]
    p7 = phase7(D, ctx)
    D.reset_index().to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    L = pd.DataFrame(s3 + p7)[COLUMNS]
    L.to_csv(LINKS, index=False)
    P = L[L.review == PHASE7]
    print(P.outcome.str.replace(r" \(.*|:.*", "", regex=True).value_counts().to_string())
    print(P[P.outcome.str.startswith("check failed") | P.outcome.str.startswith("left as")][["param_id", "relation", "outcome"]].to_string())


if __name__ == "__main__":
    main()
