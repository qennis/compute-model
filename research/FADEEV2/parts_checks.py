"""Lane FADEREACH: the report-only checks (lane brief item 8; notes 213 sections 2-3, 214 task 3, 215 R2, main's rulings 2-3 of 6 Dec;
D-RS-FADE-06e/06g). Every row value is read from the tables by code; the reading column is this lane's. Writes
validation/restructure/fadereach/PARTS_CHECKS.csv and STAGE_OPTICS_WIDEN.csv (the staged derivation row for the merge).
Run from the repository root:  <py> research/FADEEV2/parts_checks.py"""
import csv
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation/restructure/fadereach"
rows = {}
for f in sorted(glob.glob(str(ROOT / "params*/*.csv"))):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        rows.setdefault(r["param"], r)
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", encoding="utf-8"))}
der = {}
for r in csv.DictReader(open(ROOT / "evidence/tables/derivations.csv", encoding="utf-8")):
    der[r["param_id"]] = r
grades = {r["param_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/parameter_grades.csv", encoding="utf-8"))}


def rng(n):
    r = rows[n]
    return "|".join(x for x in (r["value_low"], r["value_central"], r["value_high"]))


def e(i):
    r = ev[i]
    return f"{i} ({r['grade']}): {r['quote'][:160]}"


out = []


def add(check, item, current, evidence, reading, action="report only"):
    out.append(dict(check=check, item=item, current=current, evidence=evidence, reading=reading, action=action))


# 1. stage_optics composition and the 3-5 yr lens end elements; FADE-215-79
add("stage_optics", "litho.stage_optics.mean_yr", rng("litho.stage_optics.mean_yr") + " years; method "
    + der.get("litho.stage_optics.mean_yr", {}).get("method", "") + "; grade " + grades.get("litho.stage_optics.mean_yr", {}).get("grade", "")
    + "; evidence: none", "configs/toy.yaml china.parts: one part 'stage_optics' (slot stage_optics; takeover class optics), no sub-items; "
    "by name the wafer and reticle stages and the projection / illumination optics. gen_spares (1|2|4 yr) is 'machined, electrical and "
    "fluid parts' (litho.gen_spares.alpha's derivation); light_src is the laser.",
    "A composite with no stated mix. The 3-5 yr applies to the projection lens's end (bottom) elements only (crystallisation and "
    "contamination of the last element), a sub-item of the optics; the lens as a whole and the stages are longer-lived. 3-5 yr sits inside "
    "3|6|10.8 (its low end at the row low), so consistent; a 50-day swap (FADE-203-02) is the downtime per end-element event, which the "
    "parts layer does not carry (it counts parts, not swap time).")
add("stage_optics", "FADE-203-01/02", "", e("FADE-203-01") + " || " + e("FADE-203-02"), "inside the range (above).")
add("stage_optics", "FADE-215-79 (lane parts215, unmerged)", rng("litho.stage_optics.mean_yr"),
    "芯智讯 via AET, 29 Mar 2024: wafer-stage alignment and positioning parts replaced about every two years (C; verified by lane parts215)",
    "Stage alignment parts are stage parts, so under stage_optics, not gen_spares: per main's ruling 2 the low widens 3 -> 2 "
    "(widen-only). Staged in STAGE_OPTICS_WIDEN.csv for the merge (the id is not in this branch). Effect in FADEREACH_EFFECT.csv "
    "(states *_stage_optics_low2).", "staged (D-RS-FADE-06g); needs main's OK")

# 2. lambda_q against the failure rate and the 140-step recovery
lam = rows["svc.scanner_q1.setup.lambda_q"]
add("lambda_q", "svc.scanner_q1.setup.lambda_q", rng("svc.scanner_q1.setup.lambda_q") + " per tool-quarter (0.4-1.2 a year)",
    e("FADE-204-06") + " || " + e("FADE-213-01-c1") + " || " + e("FADE-213-17-c1"),
    "1 per 113 days = 91/113 = 0.81 a quarter (Timmermans); 8.855e-3 a day x 91 = 0.81 (Jilderda's significant failures): the two "
    "agree. lambda's high 0.3 is 37% of that. Jilderda says the 140-step procedure is the IDEAL recovery after repairs or maintenance, "
    "i.e. every repair is followed by a recovery of tests and calibrations, but not that every one needs the full set-up calibration "
    "the row counts (one not restorable without ASML with probability p). If every significant failure triggers it, 0.3 is below the "
    "evidence and the range rule would widen the high toward 0.8. Not moved; the sensitivity at 0.8 is in FADEREACH_EFFECT.csv "
    "(lambda_0.8, cont_lambda_0.8).")
add("setup.hours", "svc.scanner_q1.setup.hours", rng("svc.scanner_q1.setup.hours") + " hours per event",
    e("FADE-216-R01") + " || " + e("FADE-213-21") + " || " + e("FADE-213-22") + " || " + e("FADE-213-24"),
    "US11774861's 'up to 160 hours for an average wafer table swap' is the central (160 h = 6.7 days) and an upper figure for the "
    "down itself. EP4279992: the ramp loss after a swap (C-time) is 'typically much greater than' the down, with layers ramped at "
    "intervals of days to weeks: 500 h (21 days, 3 weeks) is consistent with 'weeks' at the high; the central counts the down, not the "
    "ramp. The post-down layer-qualification loss (2-7 points, C) is a yield loss, carried by setup.yield_loss, not by hours. Report only.")

# 3. alpha: derivation and the alpha = 0 sensitivity
for part in ("stage_optics", "gen_spares", "light_src"):
    n = f"litho.{part}.alpha"
    d = der.get(n, {})
    add("alpha", n, rng(n) + f"; method {d.get('method', '')}; grade {grades.get(n, {}).get('grade', '')}; evidence {d.get("evidence_ids", "")}",
        "derivation reason: 'Kept 0|0.3|1 as a judgement spanning no response to full replacement; settle with Chinese supplier disclosures'",
        "No source gives 0.3 (or any number for the share of a lost import replaced): the cited rows show a domestic supplier exists "
        "(RSLaser, U-Precision, RLI-022/023) and that substitution took five years or more. The 0-1 range is the logical span; the 0.3 "
        "central is unsupported. A census-correction candidate (unsupported central) for main; not moved. Effect of alpha = 0 on all "
        "three: FADEREACH_EFFECT.csv (alpha0, cont_alpha0).", "report to main (census-correction candidate)")

# 4. note 214 task 3: the channels the cases say carry the weight
for n, cases in (("service.scanner.cover", "ex-OEM engineers and third-party servicers (FADE-214-21 D, 214-23 B, 214-24 D, 214-02/03 C); no scanner case"),
                 ("service.scanner.cover_growth_q", "the Dec 2025 third-party NXT:1980i retrofits (FADE-214-21, D): third parties install modules ~3 years in"),
                 ("service.scanner.cover_max", "no case bounds it for scanners; Russia's old dry steppers kept by grey channels (FADE-214-26, B)"),
                 ("service.local_cover", "ASML's ~800 China service engineers (FADE-214-23, B): the pool that could stay on as contractors"),
                 ("service.local_lag_q", "none"),
                 ("scenario.cut_effectiveness.part", "traders are YMTC's top spare-part suppliers (FADE-214-10, A); grey-channel ASML parts to Russia 170+ times (FADE-214-26, B): leakage is real, the low 0.1 is inside it"),
                 ("ally.leakage.NL", "as above (leak:NL); NL-reported parts exports to China rose in 2025-26 (FADE-216-*, A)"),
                 ("stock.cover_months", "3-12 month stockpiles (FADE-214-11 A qualitative, 214-15 C '3 months'); the 2025-26 parts surge (+0.5 to +8.0 months, STOCKPILE_ARITHMETIC.csv)"),
                 ("litho.stage_optics.r_keep", "third-party refurbishment (FADE-214-21/24, D); read only under repair_mode cut_dependent"),
                 ("litho.light_src.r_keep", "chamber refurbishment (P2S-068); read only under repair_mode cut_dependent"),
                 ("litho.gen_spares.r_keep", "no case; read only under repair_mode cut_dependent")):
    add("214 rows", n, rng(n) + f"; grade {grades.get(n, {}).get('grade', '')}", cases,
        "Report only; any range move goes to main under the range rule. The cases are a LOWER BOUND on fragility for NXT (no immersion-"
        "scanner servicing cut is on record): no scanner row moves on them.")
add("214 states", "which states the cases fit", "",
    "YMTC utilisation 94.42/95.43/97.91/98.02% 2023-26Q1 (FADE-214-08, A); CXMT 85.45-94.63% (FADE-214-12, A); tool-level outages within "
    "a week (FADE-214-01/02, C); costs as part prices (FADE-214-09/13, A) and stalled expansion (FADE-214-07, C)",
    "Tool-level events with resilience at the fab level: the reach headline (F all incl. coupling, O none) with parts (stocked) and "
    "cover. They cannot discriminate between the reach states for scanners (no scanner was cut). They are inconsistent only with a "
    "fab-level collapse within a year or two, which no reach state at the headline cell produces (FADEREACH_EFFECT.csv).")

# 5. note 217: the event rows as a temporary yield loss; onset; the SMIC 2025Q1 unit
add("217 events", "svc.scanner_q1.setup.* (model.setup_mode event)", "lambda_q " + rng("svc.scanner_q1.setup.lambda_q") + "; p "
    + "|".join(rows[f"svc.scanner_q1.setup.p_{k}"]["value_central"] for k in ("low", "central", "high")),
    "SMIC 2025Q1: a facility-maintenance incident plus new-tool qualification hit yield, 'expected to last four to five months' "
    "(FADE-214-19-c1; captured verbatim in cls.cn eef2beea3f5cf6dc / 0ee158520ddfaff5 and 21jingji 711e1d004ce7cfae, the last also "
    "'产能利用率上升至89.6%，环比增长4.1个百分点'), with ASML service intact",
    "The event rows cannot make a temporary 1-2 quarter yield loss. Each quarter lambda events occur; a share p is not restored and its "
    "loss (setup.yield_loss, setup.hours) enters the cumulative exponent for good (china.py drift: ev[sub] is a constant rate, cumsum'd); "
    "the restored share 1-p costs nothing. So the model has permanent step losses or none, never a hump. A 'restored after a delay' path "
    "would need a third outcome per event: a share q restored after d quarters, i.e. a rate that adds yield_loss at the event and removes "
    "it d quarters later (a convolution of the event rate with a box of length d), in china.py and bchina.py, with rows q and d. Not built "
    "(note 217: not without main). The utilisation in the same piece rose 4.1 points to 89.6%: yield and utilisation move separately.")
add("217 onset", "months to first material loss on the AI subfleet", "see FADEREACH_ONSET.csv",
    "Brown (CTS, B, advocacy, no data): 'degradation in yield and throughput, starting maybe six to twelve months out'",
    "Measured on the AI subfleet's litho output multiplier (uptime x yield, bchina out['fade']['ai']), from the scanner lever's cut in each "
    "draw, threshold 0.95: headline 6 months (p05-p95 3-15), inside Brown's 6-12; F half, both none, ai_yield half, coupling on O, lambda 0.8: "
    "3 months; both all 9 months. Continuous: 0 (its first quarter already loses over 5%). A comparison line, not a target.")
add("214 backtest", "YMTC replay (configs/ymtc.yaml)", "see YMTC_BACKTEST.csv",
    "YMTC utilisation 94.42 / 95.43 / 97.91 / 98.02% (FADE-214-08, A)",
    "Reach inert in the replay (scanners not cut). A utilisation backtest cannot falsify a yield-channel loss (note 217); YMTC is NAND, "
    "the weakest case for the yield channel. The model's etch / deposition losses exceed the record by more than 3 points: a finding for main.")

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "PARTS_CHECKS.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(out[0]))
    w.writeheader()
    w.writerows(out)
st = [dict(param_id="litho.stage_optics.mean_yr", method="widened_range", evidence_ids="FADE-215-79",
           values=json.dumps({"value_low": "2", "value_central": rows["litho.stage_optics.mean_yr"]["value_central"],
                              "value_high": rows["litho.stage_optics.mean_yr"]["value_high"]}),
           reason="[D-RS-FADE-06g; main's ruling 2, 6 Dec] Low widened 3 -> 2: wafer-stage alignment and positioning parts (a stage item, "
                  "inside this composite) are replaced about every two years (FADE-215-79, C, lane parts215). Central and high kept. "
                  "Widen-only. Apply at the merge, after restructure/parts215 brings FADE-215-79.",
           status="STAGED: not applied in this branch")]
with open(OUT / "STAGE_OPTICS_WIDEN.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(st[0]))
    w.writeheader()
    w.writerows(st)
print(len(out), "check rows")
