"""D-RS-P215-01: PARTS215_CHECKS.csv, one row per question. Report only: no value, range or code
change; any move is made separately under the range rule. Flag status of the cited rows: FADE-215 rows from their notes (D-RS-P215-01b),
existing rows from PARTS215_POINTERS.csv (the capture-manifest rule). Run from the repository root after parts215_pointers.py."""

import csv
import os
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.paths import comms_dir  # noqa: E402

D = ROOT / "validation/restructure/parts215"
E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
PT = {r["evidence_id"]: r["manifest_status"] for r in csv.DictReader(open(D / "PARTS215_POINTERS.csv", encoding="utf-8")) if r["evidence_id"]}
GACC_FILES = "; ".join(
    f"sourcing/captures_2026-12-06/{r['file']} sha256 {r['sha256']}"
    for r in csv.DictReader(
        open(Path(os.environ.get("P215_MANIFESTS", str(comms_dir() / "to_mini/captures_2026-12-06"))) / "manifest_gacc.csv", encoding="utf-8")
    )
    if r["file"] in ("ac1c7c1b8553cd13.html", "023cb3e8b2ec2d91.html", "7d068c7ff67d47e0.html")
)
cov = {r["quantity"]: r["value"] for r in csv.DictReader(open(D / "PARTS215_COVER.csv", encoding="utf-8"))}


def flagged(ids):
    """The ids among ids that are flagged unverified or not in a manifest."""
    out = []
    for i in ids:
        if i.startswith("FADE-215-"):
            if "FLAG UNVERIFIED" in E.loc[i, "notes"]:
                out.append(i)
        elif PT.get(i, "") != "in manifest":
            out.append(i)
    return out


Q = []


def q(n, rows, values, ids, finding, verdict, action, size, action_ids=None):
    """Append one question's row to the checks table."""
    fl = flagged(ids)
    afl = flagged(action_ids) if action_ids is not None else fl
    Q.append(
        dict(
            question=n,
            rows=rows,
            row_values=values,
            evidence_ids=";".join(ids),
            evidence_flagged_unverified=";".join(fl),
            finding=finding,
            verdict=verdict,
            suggested_range_rule_action=action,
            action_rests_on_flagged=(
                "n/a (no action)"
                if action.startswith("none")
                else ("YES: cannot support the action until captured (D-RS-P215-01b)" if afl else "no: rests on " + ";".join(action_ids or ids))
            ),
            size=size,
        )
    )


q(
    1,
    "litho.light_src.mean_yr; litho.light_src.r; litho.light_src.r_keep (read only: fade-protected rows)",
    "mean_yr 0.5|0.9|2.7 yr (k 1|3|4); r 0|0.3|0.95; r_keep 0.05|0.5|0.95; omega_q 1|2|6",
    [
        "FADE-204-10-f1",
        "FADE-208-01-f1",
        "FADE-208-02-f1",
        "FADE-208-05-f1",
        "FADE-215-95",
        "FADE-215-96-f1",
        "FADE-215-97",
        "FADE-215-98",
        "FADE-215-99",
        "FADE-215-100-f1",
        "FADE-215-101-f1",
        "FADE-215-115-f1",
        "P2S-068",
        "B5-010",
    ],
    "mean_yr is the Weibull mean life of a light-source module set per slot between OEM services (rate = dt/mean_yr, model/china.py:1220; "
    "derivations: 40-50 bn pulses / 45-50 bn pulses a year = 0.9), NOT a run-out time; run-out comes from the stock pool (cover x 1/mean_yr "
    "x slots, china.py:1250-1252), repair, leakage and cannibalising. Chamber evidence: oscillator ~30 bn pulses = 0.6-0.75 yr, amplifier "
    "~60 bn = 1.2-1.5 yr (FADE-208-05), module life targeted at 1 yr (FADE-208-02), Cymer 30 bn in ~1 yr (FADE-204-10). The 7-12 month "
    "run-out (0.58-1.0 yr) sits inside 0.5-0.9: central 0.9 (10.8 months) at its top, low 0.5 covers the oscillator, high 2.7 the low-use "
    "case. The helper's 6-12 months to first outages without stockpiles (FADE-215-115-f1, D, flagged: briefing only) is consistent with mean_yr 0.9, k 3 and cover "
    "near 0. r is the pre-cut OEM repair share by unit (derivation: 0.3 a judgement the record leans above). RSLaser (refurbishment as a "
    "stated business line, A self-description; chamber-rebuild patents, A; no named customer, no Cymer/Gigaphoton qualification; 193 nm "
    "product rated 250-45 nm, C) is non-OEM repair that would survive a cut: it bears on r_keep (r_path = r x (1 - cut x (1 - r_keep)), "
    "china.py:1227-1231), not on r. Capability claimed, not qualified: it supports only that r_keep's range is above 0, not its 0.5 "
    "central (the r_keep derivation already leans below 0.5: B5-010, no XLR-class rebuilder found); for r it supports neither.",
    "mean_yr: consistent. r: RSLaser off-definition (supports neither central nor range). r_keep: range only, not the central.",
    "none (fade-protected rows; main's fade lane may note RSLaser as range-only evidence on r_keep, leaning below 0.5)",
    "0",
)
q(
    2,
    "litho.light_src.lever_us / lever_jp; litho.light_src.us_share; scenario.cut_effectiveness.part / .service; cert.rule_q.slow; "
    "headline policy library/policies/match_s4281.yaml with retal_tc (grid/build.py:75)",
    "us_share 0.15|0.525|0.9; cut_effectiveness.part 0.1|0.7|1; cut_effectiveness.service 0.2|0.9|1; cert.rule_q.slow 2.4|4.35|6.3 q after "
    "day 150; t.apa_overlay 0|0|0.333; r_keep 0.05|0.5|0.95; surge.parts.multiple 1|1.02|1.8; service:US 1.0 (policy row, match_s4281.yaml:25)",
    ["B17-050", "B17-059", "FADE-215-19-f1", "FADE-215-20-f1", "FADE-215-21-f1", "FADE-215-22-f1", "FADE-215-23-f1", "FADE-215-24-f1", "FADE-215-81"],
    "Traced in config and code; no model run needed. configs/toy.yaml:1439-1442: two parts, light_src_us (lever litho.light_src.lever_us = "
    "US, fleet share us_share) and light_src_jp (lever JP, 1 - us_share). match_s4281.yaml sets US: 1 and JP: 1 (JP with leak:JP "
    "ally.leakage.JP and lag:JP ally.cert_q); retal_tc adds no China lever. So the headline cell cuts BOTH. Effectiveness on parts: the US "
    "part bites at scenario.cut_effectiveness.part (central 0.7) from the cut start (leak_scope class, toy.yaml:67); the JP part, under "
    "ally_leak_scope part (toy.yaml:75; china.py:504-529 ally_leak_class returns 'class' for parts), bites at the same class row 0.7, not "
    "ally.leakage.JP (which applies to tools), with no grandfather window, from JP's imposition under cert_scenario C-B-slow (toy.yaml:575; "
    "cert.rule_q.slow central 4.35 quarters after day 150, + apa overlay 0). Repair (CORRECTED, D-RS-P215-01d / Fable PF-01): the US "
    "lever's servicing bite is its own policy row, match_s4281.yaml:25 service:US 1.0 (bite() takes the own row for kind service, "
    "china.py:1726-1729), times the reach factor f['us'], so US repair lost = 1.0 x reach x (1 - r_keep) x the pre-cut rest "
    "(logic.pre_cut.US; china.py:1227); JP (and NL) servicing is how == 'none' = 1.0 (china.py:1705-1709), also times the 3(c)(3) / "
    "own-law reach factor. The class row scenario.cut_effectiveness.service (0.9) is read by none of the three litho parts in the headline. "
    "A pre-cut parts surge is on (surge.parts.multiple). Trade context: US-origin 848690 into China fell USD 2.94bn (2021) -> 0.81bn "
    "(2025), Japan rose to 1.61bn (FADE-215-19..24, -f1): the US route is already squeezed; the JP route carries the post-2022 flow, so "
    "the JP lever's 0.7 and its ~4.35-q lag matter more than the Dutch rule. For parts_dry: a parts-only zero-leak setting on the light-"
    "source levers cannot be set. Every levered part reads the one class row cut_effectiveness.part; eff:US in a policy replaces it for "
    "US goods (china.py:1566, 1727-1729) but moves US tools too, and the JP lever has no such key, so a per-part switch needs code and a "
    "D-number in lane fadereach (Fable PF-06).",
    "Confirmed: both cut at the headline; parts effectiveness 0.7 central on both (JP lagged ~4.35 q under C-B-slow); repair: US "
    "service:US 1.0 x reach, JP 1.0 x reach (the 0.9 class row is not read).",
    "none",
    "0",
)
q(
    3,
    "litho.stage_optics.mean_yr / k / r / lever",
    "mean_yr 3|6|10.8 yr; k 1|2|4; r 0|0.2|0.95; lever NL",
    ["FADE-215-79", "FADE-203-01", "B17-051", "B17-049"],
    "No row lists its parts; the derivations call it 'stage and projection-optics modules' (.r), the lever derivation reads B17-051 "
    "(wafer stage, NL) and B17-049 (Zeiss optics, NL only in its high case: 'the single NL lever fits the stages, not the optics'), and "
    "the takeover map files it under optics (toy.yaml:1424). mean_yr has no evidence (judgement, Overnight cycle 0). Lens elements 3-5 yr "
    "(FADE-203-01, A) fit its low-to-central. The 2-year stage alignment/positioning item (FADE-215-79, C, 芯智讯 via AET; in the "
    "manifest) falls BELOW the 3-year low end; it would sit at gen_spares' central (1|2|4).",
    "Stage-alignment parts (if carried here) do not fit under the 3-year low end.",
    "widen-only, low 3 -> 2 yr, IF main places stage alignment parts in stage_optics (C can widen under section 2(a)); alternative: "
    "state that they are carried in gen_spares (1|2|4), no change",
    "low end -1 yr (3 -> 2); central and high unchanged",
    action_ids=["FADE-215-79"],
)
q(
    4,
    "litho.gen_spares (lever, mean_yr 1|2|4, r 0|0.5|0.95); etch.esc / esc_d (read); svc.scanner_q1.table.drift_q (fade; read only)",
    "gen_spares mean_yr 1|2|4; cover_scale 0.1|1|3",
    ["W1-171", "B17-058", "FADE-215-83-f2", "FADE-215-84-f1", "FADE-215-82", "FADE-215-88", "FADE-203-12", "B12-068"],
    "No part names wafer tables. gen_spares' lever derivation cites wafer handler, frames/electronics and software (B17-055/056/057), "
    "not the table; the table appears only as a fade drift row (svc.scanner_q1.table.drift_q). B17-058 (ASML Berlin, Germany; nl_only "
    "0|0|0.5, C) and B17-054 (immersion hood) are cited by no derivation, so the Germany-origin of tables is unruled on (raised only "
    "for optics). Tables are replaced 'after months' (W1-171, A) and clamp by vacuum on burls (FADE-215-83-f2, A, verified on the recapture; reading FADE-215-84-f1, D, flagged). "
    "ESC evidence stays off the scanner rows: about 88 ESC evidence ids matched against every litho.*, svc.scanner*, stock.* derivation: "
    "no real hit (two 'escalation' false matches on svc.scanner(.q1).diagnostics); the only real hits are litho.dom_imp.US/JP "
    "(P1A-053, P1S-055: Japan does not control ESCs), variant-only rows about domestic SMEE tools. FADE-203-12 (YMTC ESC) and B12-068 are "
    "cited by no litho row; U-Precision's ESCs go to Naura / Leuven / AMEC etch and deposition tools (FADE-215-88).",
    "Wafer tables have no explicit carrier (implicitly gen_spares or nowhere); etch ESC evidence is kept off the scanner rows.",
    "none on values; a text item for main: say which part carries wafer tables (gen_spares fits their 'months' life at its low end) and "
    "whether B17-058's Germany origin means the NL lever misses them",
    "0 (structure note)",
)
q(
    5,
    "litho.stage_optics / gen_spares (and light_src) .dom_share_end / dom_start_yr / dom_end_yr; .alpha / .delta_q",
    "dom_share_end 0|0|1; dom_start_yr 2027|2028|2032; dom_end_yr 2029|2031|2036; alpha 0|0.3|1.0; delta_q 2|6|20 (gen_spares 2|6|16)",
    [
        "FADE-215-89",
        "FADE-215-90",
        "FADE-215-91",
        "FADE-215-92",
        "FADE-215-93",
        "FADE-215-94",
        "FADE-215-103",
        "FADE-215-104",
        "FADE-215-94-f1",
        "FADE-215-106",
        "FADE-215-107",
        "FADE-215-110",
    ],
    "dom_share = ramp(year; start, end, 0, share_end) (china.py:1223), in the baseline's domestic share of new-part need. At central 0 "
    "the start year has no effect (stage_optics' derivation: 'the years matter only in the high-share draws'; gen_spares has no evidence). "
    "Central 0 is consistent with the evidence: no domestic part shown qualified on an installed ASML scanner (U-Precision's stages go to "
    "Company K, probably SMEE, 35.67-month acceptance in 2024, DWSi immersion stage in development in 2020; its ESCs to etch; Qier hoods "
    "for domestic scanners; Maolai / Fujing decline any ASML link). The 2027 low end of dom_start_yr is aggressive but bites only in draws "
    "with share_end > 0. RISK beyond the table: the live domestic channel is alpha (0|0.3|1.0) with lag delta_q 2|6|20: at the central "
    "30% of the lost imports come back from domestic supply after ~6 quarters (china.py:1242-1245), for stage_optics, gen_spares and "
    "light_src alike; their derivations say no NXT-compatible module is on record. Under this evidence that central is a larger question "
    "than the start year.",
    "dom_share_end central 0: consistent; start year moot at the central. alpha central 0.3 is the live issue (outside the note's table).",
    "none on dom_* rows; for main: review litho.{stage_optics,gen_spares}.alpha central 0.3 against 'no domestic part qualified' "
    "(light_src.alpha is fade-protected; report only)",
    "0 (flag only)",
)
q(
    6,
    "stock.cover_months; litho.{light_src,stage_optics,gen_spares}.cover_scale; stock.dedicated_months; surge.parts.multiple",
    "cover_months 3|12|24 (months of gross failures); cover_scale 0.1|1|3 each; dedicated_months 0|0|6; surge.parts.multiple 1|1.02|1.8",
    [
        "FADE-215-01",
        "FADE-215-09-f1",
        "FADE-215-11-f1",
        "FADE-215-13-f1",
        "FADE-215-15-f1",
        "FADE-215-17-f1",
        "FADE-215-49-f1",
        "FADE-215-70-f1",
        "FADE-215-71",
        "FADE-215-72",
        "FADE-215-73",
        "FADE-215-74",
        "FADE-215-113-f1",
        "FADE-215-116",
        "B17-012",
        "B17-007",
        "P1A-018",
    ],
    "The model holds parts stock as months of each part's own gross failures (core.cover_months, model.consumable_cover own; no "
    "litho.<part>.cover_months row, so stock.cover_months x cover_scale: central 12, range 0.3-72) and has no money row for parts, so the "
    "trade excess is converted with the flow itself as the denominator (the litho share cancels while it is the same in excess and base). "
    f"A (note's method, 2021-24 Eurostat base): {float(cov['Implied extra cover, import months (Eurostat, naive 2021-24 base)']):.1f} import "
    f"months (Comtrade, 2025 only: {float(cov['Implied extra cover, import months (Comtrade, 2025 only)']):.1f}); it counts all growth since "
    "2021-24 as stock. B (the 2025-26 signal over the 2025 run-rate): Eurostat "
    f"{float(cov['Implied extra cover, import months (Eurostat signal over the 2025 run-rate)']):.1f}, GACC NL "
    f"{float(cov['Implied extra cover, import months (GACC NL, over 2025 NL run-rate)']):.1f}, GACC all partners "
    f"{float(cov['Implied extra cover, import months (GACC all partners, litho share s constant)']):.1f} import months. C (fleet-scaled: "
    "parts per cumulative NL tools at the 2021 ratio): expected 2025 USD 452m vs actual 275m: 0. In the model's unit (gross failures), "
    "multiply by (1 - r): stage_optics +3.7 (B) / +12.7 (A), gen_spares +2.3 / +7.9 months, against 12 at the central: the evidence "
    "supports a modest top-up inside the existing range, not a new range. GACC 84869099 has no evidence row yet; it is read by code from "
    "its capture files (" + GACC_FILES + "). GACC 84869099 is a CEILING for litho (all 8486 parts; the "
    "10-digit litho line returns 0 rows) and exists only from 2025. Part of a 2025-26 build-up may already sit in surge.parts.multiple.",
    "Implied extra cover about 4.6-4.8 import months central (5.8 on B's ex-excess base; 3.2-15.8 range; 0 fleet-scaled); "
    "within cover_months x cover_scale's range.",
    "none on values (central 12 x 1 already within; the extra is a named state, parts_stocked, for lane fadereach)",
    "parts_stocked cover_scale: stage_optics 1.31 (upper 2.06), gen_spares 1.19 (upper 1.66), light_src 1.0",
)

with open(D / "PARTS215_CHECKS.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(Q[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(Q)
for r in Q:
    print(r["question"], r["verdict"][:70], "| flagged:", r["evidence_flagged_unverified"][:120], "|", r["action_rests_on_flagged"])
