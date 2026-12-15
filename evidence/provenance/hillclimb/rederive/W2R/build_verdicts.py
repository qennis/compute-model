"""Main's amended verdicts for block W2R (D-HC-88; D359, D360), written from the mini's proposals.csv (proposed_final) and the
verifier's record (MATCH_notes/reference/rederive/W2R/W2R_VERIFY.md, not blind). Main amends every applied row:
- sub_cover rows and west.inp.sub_end_yr (D359): the proposals are graded C/D, so each row takes the widen-only union of its prior
  range and the proposal's, with the proposal's central as the PERT mode (CONVENTIONS.md section 2, the handoff rule);
- the verifier's corrections to the reasons (HF completion scheduled for 2026; germanium with October 2023 and China's licence freeze;
  InP by analogy, grade D; ai_board ids that do not bear on boards removed; Fabrinet dropped; the x2 for boards dropped);
- the pseudo-ids "optics.csv Fnn" (rows of the project's optics data file, not evidence rows) move from evidence_ids into the reason.
Run from the repo root: python -I evidence/provenance/hillclimb/rederive/W2R/build_verdicts.py
"""
import csv
import json
from pathlib import Path

BASE = Path("evidence/provenance/hillclimb/rederive/W2R")
P = list(csv.DictReader(open(BASE / "proposals.csv")))
D = {r["param_id"]: r for r in csv.DictReader(open("evidence/tables/derivations.csv"))}
VER = "W2R verifier (Fable 5.2, mini, 19 Nov 2026; W2R_VERIFY.md; not blind)"

METALS = (
    "Timing record (origin-traceable: Chinese goods arriving through third countries after a dated Chinese restriction; with the "
    "verifier's corrections): (1) Yttrium oxide, Japan, the one clean record (RT4-035 grade-A e-Stat and GACC data; RT4-036): China's "
    "cut bit from January 2026; the rerouted share was about 0 in months 1-3, 0.09 in months 4-5 and 0.22 in months 6-8, still rising: "
    "lag about 1 q, ramp at least 2 q (not levelled off at 2.7 q). (2) Germanium, US, partial: no direct Chinese export to the US from "
    "August 2023 (RT4-029's verifier; GACC). China-origin arrivals (HTS 8112.92.6000), kg: Sep 2023 2 (W2R10-022), Oct 290 "
    "(W2R10-029), Nov 0 (W2R10-023), Dec 1, Jan 2024 127 (W2R10-024), Feb 500 (W2R10-025), then 77-500 a month (0.34 of the 2022-23 "
    "rate in 2024, RT4-029). The first plateau-sized month is month 3, so the lag reads 0.7 to 1.7 q depending on the start, and the gap "
    "follows China's own licence freeze (no germanium export to any partner in Aug-Sep 2023, restart from October): it mixes the "
    "licence clock with transit, on a route that existed before the controls. Under the 3 Dec 2024 ban the flow ran on (501 kg in Mar "
    "2025, W2R10-026) and was 0 from Jul 2025 after China's campaign against transshipment (W2R10-027): enforcement, a separate effect. "
    "(3) Gallium, US: 0 in Aug-Nov 2023 and 500 kg in Dec 2023 (W2R10-028), then gaps of two and six months: within normal lumpiness, "
    "not a timing record. (4) Antimony, US: ban 3 Dec 2024 (licensing from Sep 2024); 3,834 t of oxides from Thailand and Mexico in "
    "Dec 2024-Apr 2025 (W2R10-008) and a Chinese-owned Thai subsidiary at 27x its year-earlier volume (W2R10-009, whose source notes "
    "the records 'don't indicate specific evidence of transshipment'): large volume within five months on a standing route; the "
    "onset month is not given. Licence approvals (the same supplier resuming) and substitution are not rerouting and are not used.")
FORM = ("Read by model.west_reroute clock (D360): R(w) = clip((w - reroute_lag_q) / max(reroute_q, 1e-6), 0, 1), w the quarters "
        "since the cut at the step's midpoint; the cut is c x (1 - reroute x R). ")

REROUTE = {
    "tungsten": ("Metals class (tungsten). " + METALS,
                 "Lag 0|1|2 q: the records span 0 to about 1.7 q (yttria about 1). Grade C: A/B customs records mapped to this input by class.",
                 "Ramp 1|2|6 q (the verifier's ADJUST from 1|2|4): the one clean ramp (yttria) is a lower bound, still rising at 8 months, "
                 "so the high takes the toolmakers' parts clock's 6 (west.fabtool.reroute_q). Grade C: A/B customs records mapped by class."),
    "inp": ("InP by analogy, grade D (the verifier's ADJUST): the row's cut is mostly InP substrates (AXT's), doped wafers from a handful "
            "of named makers, qualified by the customer and moved under licence to named buyers; W2R09-008's source describes licence "
            "diplomacy, not rerouting. No record times InP rerouting and the metals record does not transfer (the HTS 8112.92 argument "
            "covers indium metal only). The analogy class's wider highs. " + METALS,
            "Lag 0|1|3 q (D).", "Ramp 1|2|6 q (D)."),
    "hf": ("Bulk chemicals and gases class (hf, wf6, neon): no dated rerouting record (HF 2019 is a licence clock and Korean substitution; "
           "neon 2022 is substitution; neither is used). Neon 2022 and Korea's HF re-sourcing were not searched on the web (the web "
           "queries did not run), so 'no record' here means not looked for on the web. Judgement by analogy with the metals class, with "
           "longer highs for hazmat logistics (HF, WF6 cylinders) and fabs' lot traceability. " + METALS,
           "Lag 0|1|3 q (D; metals 0|1|2, high +1).", "Ramp 1|2|6 q (D; as the toolmakers' parts clock)."),
}
REROUTE["wf6"] = REROUTE["neon"] = REROUTE["hf"]


def triple(s):
    return [x.strip() for x in s.split("|")]


def args_for(vals, grade, why):
    return json.dumps({"value_low": vals[0], "value_central": vals[1], "value_high": vals[2],
                       "grade_cap": {"grade": grade, "reason": why}})


def fnum(x):
    return float(x)


rows = []
for p in P:
    pid, act = p["param_id"].strip(), p["action"].strip()
    final, grade = triple(p["proposed_final"]), p["grade"].strip()
    ids = [i.strip() for i in p["evidence_ids"].split(";") if i.strip()]
    pseudo = [i for i in ids if i.startswith("optics.csv")]
    ids = [i for i in ids if not i.startswith("optics.csv")]
    reason, note = p["reason"].strip(), f"{VER}: {p['verifier_verdict'].strip()} ({p['verifier_note'].strip()})"
    if act == "keep":
        cur = D[pid]
        extra = (" Completion of BGF's Ulsan AHF plant (EPC March 2025) is scheduled for 2026 in the contractor's release "
                 "(W2R09-022's capture), inside the range." if pid == "west.hf.sub_end_yr" else "")
        rows.append(dict(param_id=pid, verdict="amend", notes=note + " Kept; values unchanged.", proposed_method=cur["method"],
                         function=cur["function"], evidence_ids=cur["evidence_ids"], args=cur["args"],
                         reason=f"W2R (19 Nov 2026, D359): kept; the dated projects in the block's record lie inside the range.{extra} "
                                f"Before: {cur['reason'].strip()}"))
        continue
    j = pid.split(".")[1]
    gwhy = json.loads(p["args"])["grade_cap"]["reason"]
    if "sub_cover" in pid or "sub_end_yr" in pid:
        before = triple(p["current"].split(" ")[0])
        union = [min(before[0], final[0], key=fnum), final[1], max(before[2], final[2], key=fnum)]
        fix = {
            "west.tungsten.sub_cover": " Verifier: B11's four-year 0.3 counts from Phase 1's commissioning (March 2026); from a 2026 clock "
                "the three-year 0.175 gives 0.015 (a) and 0.15 (b), and the central 0.1 lies inside either. Denominator (b), the WF6 makers' "
                "feed, is the row's base (west.csv: the WF6 makers' feed and tooling); (a), all Western tungsten, backs Western supply out "
                "of the model's own 0.6 and is a floor on the wrong base. Northern Miner (20 Mar 2026) says 'resumed commercial "
                "production'; the Q3 2026 6-K says 'development'.",
            "west.inp.sub_cover": " Verifier: the row's china_share covers indium and InP, sub-tier included; JX's substrates replace the "
                "substrate stage only and the indium upstream is untouched, so the cover leans generous; the halving covers it roughly. "
                "AXT's own share is not in the source ('AXT and Sumitomo together almost 80%'). With sub_end_yr 2030 (applied).",
            "west.hf.sub_cover": " Verifier's ADJUST: the capture states 'Completion: Scheduled for 2026' and that BGFesp will use the AHF "
                "as its own raw material. The row is the HF that Korean AND Taiwanese leading-edge fabs depend on; the cover is built for "
                "Korea alone and Taiwan has no project, so a judged Korea weight of 0.5 gives a central 0.05 and a nameplate high of 0.31: "
                "proposed 0|0.05|0.3. The denominator (all-grade HF consumption x an import share) is a proxy.",
            "west.wf6.sub_cover": " Verifier: accept; a zero central where no project is recorded (corpus query q003 a true zero-hit "
                "negative; the captured record shows capacity leaving). W2R09-025 relays SunSirs, Futunn and The Elec (relay of relays), "
                "grade C at most, used for direction only.",
            "west.neon.sub_cover": " Verifier: 0.52 is of all rare gases by volume and 0.84 China's share of Korea's neon imports by value "
                "(different bases; labelled, D). The four-year ratio is applied to a plant completed in June 2026 (cautious); the imported "
                "crude feed (NFG-010) cuts the other way. The Chinese minority partner is unsourced and is not relied on. Korea's weight "
                "0.3 is judgement.",
            "west.optics_module.sub_cover": " Verifier's ADJUST: Fabrinet's +300,000 a month is dropped (its revenue capacity came from a "
                "search summary of a page whose capture was refused); on AOI alone 0.5 x 0.175 / 3.0 = 0.03. AOI's 700,000 is undated "
                "('could eventually support'). F06 is Innolight's capacity outside mainland China set equal to 34% of world revenue, "
                "which understates Chinese-HQ output and overstates the cover. Project data rows read: " + ", ".join(pseudo) + ".",
            "west.ai_board.sub_cover": " Verifier's ADJUST: the x2 for AI boards has no record and is dropped; the share arithmetic gives "
                "0.04, central 0.05. The cover is a location share of all PCBs by value, a different base from the row's (ownership plus "
                "location for US AI server boards), and the +1.1 points a year ignores world growth.",
            "west.electronics.sub_cover": " Verifier's ADJUST: the arithmetic gives 0.04; the 0.1 was not explained: central 0.05.",
        }
        fix["west.optics_module.sub_cover.v4"] = fix["west.optics_module.sub_cover"]
        r = reason.replace("completion date not in the capture", "completion scheduled for 2026 (the capture)")
        if pid == "west.optics_module.sub_cover.v4":
            r = r.replace("AOI +500,000 a month and Fabrinet's Building 10 (about +300,000, judgement)", "AOI +500,000 a month")
        rule = (f" Range rule (D359): the proposal {'|'.join(final)} is graded {grade}, so no end may narrow and the central may not "
                f"move on that evidence alone; the row takes the widen-only union with its prior range {'|'.join(before)} and the "
                f"proposal's central as the PERT mode (CONVENTIONS.md section 2, the handoff rule, as D358 (3)): {'|'.join(union)}. "
                f"A strict reading (no central moved on C or D) would keep {before[1]}.")
        rows.append(dict(param_id=pid, verdict="amend", notes=note, proposed_method="judgement",
                         function="pipeline.derivations.methods:judgement", evidence_ids=";".join(ids),
                         args=args_for(union, grade, gwhy), reason=f"W2R (19 Nov 2026, D-HC-88, D359). {r}{fix.get(pid, '')}{rule}"))
        continue
    # new clock rows (D360)
    lag = pid.endswith("reroute_lag_q")
    if j in REROUTE:
        cls, lagtxt, qtxt = REROUTE[j]
        text = f"{lagtxt if lag else qtxt} {cls}"
    elif j == "ai_board":
        text = reason + (" The verifier: no record; W2R10-024 and RT4-036 do not bear on boards and are removed from the ids.")
        ids = []
    elif j == "optics_module":
        text = reason + (" Base row only: the clock is not applied to the v4 twin (west.optics_module.reroute.v4 is 1 - reach, the "
                         "Chinese-HQ offshore output Beijing does not stop, never interrupted, so no lag and no ramp; D360).")
    else:   # electronics: accepted as filed (W2R10-021 is fit C; D either way)
        text = reason + " The verifier: accept; W2R10-021 is fit C (diversion after a tariff), D either way."
    rows.append(dict(param_id=pid, verdict="amend", notes=note, proposed_method="judgement",
                     function="pipeline.derivations.methods:judgement", evidence_ids=";".join(ids),
                     args=args_for(final, grade, gwhy), reason=f"New row (W2R, 19 Nov 2026, D-HC-88, D360). {FORM}{text}"))

with open(BASE / "verdicts.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["param_id", "verdict", "notes", "proposed_method", "function", "evidence_ids", "args", "reason"],
                       quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "verdict rows")
