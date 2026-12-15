"""Writes research/PX2/indep_px2b.csv (lane PX2b, D-RS-PX2-08..14): the round-2 rows of CTS_INDEPENDENCE_px2.csv, which
research/PX2/make_independence.py puts in place of its own. Old values and grades are read at 3ca1e868 (the lane's base), new ones from the
working tree. Run from the repository root."""
import csv
import subprocess
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "3ca1e868"
COLS = ["param_id", "who", "status", "our_low", "our_central", "our_high", "cts_ifp_value", "old_low", "old_central", "old_high",
        "primary_evidence_ids", "method", "diff_and_why", "grade_before", "grade_after", "basis", "cts_ifp_sets"]


def table(path, rev=None):
    txt = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True, cwd=ROOT, check=True).stdout if rev else (ROOT / path).read_text()
    return list(csv.DictReader(StringIO(txt)))


def vals(rev=None):
    out = {}
    for f in ("params/china_litho.csv", "params/china_fleet.csv", "params/hillclimb_nda.csv"):
        for r in table(f, rev):
            out[r["param"]] = (r["value_low"], r["value_central"], r["value_high"])
    import yaml
    y = yaml.safe_load(subprocess.run(["git", "show", f"{rev}:configs/smic.yaml"], capture_output=True, text=True, cwd=ROOT).stdout if rev else (ROOT / "configs/smic.yaml").read_text())
    for k in ("litho.N_W0", "litho.M0", "etch.M0_rel"):
        out[k + "@smic"] = tuple(str(x) for x in y["overrides"][k])
    return out


def grades(rev=None):
    return {r["param_id"]: r["grade"] for r in table("evidence/tables/parameter_grades.csv", rev)}


old, gold, gnew = vals(BASE), grades(BASE), grades()
cur = {r["param_id"]: r for r in table("validation/restructure/px/CTS_INDEPENDENCE_px2.csv", BASE)}
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
fd = {(r["period"], r["route"]): r for r in csv.DictReader(open(ROOT / "research/PX2/fleet_derivation.csv"))}
f2 = lambda x: f"{float(x):.1f}"
P = cur["litho_cn.vintage.2016"]["primary_evidence_ids"]
HX = ("Pre-2021 split (CTS's NXT:1980i vs older, its note 233): one unnamed insider's estimate, 'no more than 80' NXT:1980Di in Nov 2023 "
      "(PX2-HX-001, D); the same insider's 'no more than 5' 2000i-and-later is contradicted by the Select Committee's Table 7 (about 27 NXT:2050i / "
      "2100i to China in FY2021-23, PT-P-118; PX2-HX-002). Shen Bo's ~1,400 (PX2-HX-003, C) counts ALL ASML lithography tools in China at end-2023, "
      "every wavelength and fab: a ceiling, never a DUVi central; our to-China immersion count through 2023 is about 222, far inside. No grade "
      "change (note 198: section 2(b) only through the eligibility snapshot). ")
ONE = "One convention: the family is Chinese-owned in every year now (D-RS-PX2-09..12 moved 2021-24); the mixed-convention open item is closed. "
GACC = "Our own GACC province query (the primary behind CTS's province split) failed: Bright Data 502 (C-82aa15ca1db0f123), as PX3's attempts. "
rows = []


def row(p, status, lo, c, hi, cts, ids, meth, why, basis, sets):
    o = old.get(p, ("", "", ""))
    rows.append(dict(zip(COLS, [p, "CTS", status, lo, c, hi, cts, *o, ids, meth, why, gold.get(p, ""), gnew.get(p, ""), basis, sets])))


for y, (lo, c, hi) in {"2016": ("18", "35", "56"), "2019": ("8.5", "10.8", "13.9"), "2020": ("12.4", "15.8", "20.3")}.items():
    k = f"litho_cn.vintage.{y}"
    row(k, "cts_only_no_primary_found", lo, c, hi, cur[k]["cts_ifp_value"], P + "; PX2-HX-001..003 (Huxiu / Caijing 11, D / D / C, context)",
        cur[k]["method"], f"Kept {old[k][1]}: CTS's Chinese-owned count; the owner split is CTS's (province rule) or our judgement, and no primary "
        f"counts tools by owner. {ONE}{HX}{GACC}Status unchanged (AC-03: the derivation reads CTS alone).", "cts_ifp_relay", "central")
TOT = {"2021": "16.0 (Table 7 bar, measured, PT-P-118, B)", "2022": "81 x 0.26 = 21.1 (PT-P-109 x PT-P-110, A)",
       "2023": "125 x 0.45 = 56.3 (PT-P-112 x PT-P-111, A)", "2024": "129 x 0.70 = 90.3 (PT-P-112 x PT-P-102, A)"}
CTSV = {"2021": "16", "2022": "21", "2023": "57", "2024": "90"}
IDS = {"2021": "PT-P-118 (B)", "2022": "PT-P-109, PT-P-110 (A)", "2023": "PT-P-112, PT-P-111 (A)", "2024": "PT-P-112, PT-P-102 (A)"}
DEC = {"2021": "D-RS-PX2-09", "2022": "D-RS-PX2-10", "2023": "D-RS-PX2-11", "2024": "D-RS-PX2-12"}
for y in TOT:
    k = f"litho_cn.vintage.{y}"
    e = ev[f"PX2-D-OWN-{y}"]
    s = fd[(y, "xcheck_cts_own_share")]
    xc = (f" Customs route cross-check: {f2(fd[(y, 'C')]['value']) if (y, 'C') in fd else '19.7'} to China x {float(s['value']):.3f} = "
          f"{float(fd[(y, 'C')]['value']) * float(s['value']):.1f}." if y == "2021" and (y, "C") in fd else "")
    row(k, "cts_as_one_of_several", f2(e["low"]), f2(e["value"]), f2(e["high"]),
        f"{CTSV[y]} (CTS Table 38 / 25: the committee's 'to the PRC' units taken as Chinese-owned, its note 144)",
        f"{IDS[y]} (totals); PX2-SC-SCOPE-1..3 (scope, A); "
        f"PX2-D-OWN-{y} (C); PX3-R-001..004 (CTS-relayed GACC province values, C)",
        f"Total {TOT[y]} x Chinese-owned share {float(s['value']):.4f} ({float(s['low']):.4f}-{float(s['high']):.4f}) = 1 - (Shaanxi + Liaoning + j Jiangsu) / total, "
        f"j 1.00 / 0.85 / 0.70 (CTS's province rule)",
        f"{old[k][1]} -> {'%g' % round(float(e['value']), 1)} ({DEC[y]}; census correction). The committee's "
        f"series is all of China: 'sales to PRC-based semiconductor facilities' (PX2-SC-SCOPE-1); its 36% of ASML's 2024 revenue is ASML's own China "
        f"region, 36.07% (PX2-SC-SCOPE-2 against W2-002: our reading); its numerator is ASML's 'sales specific to China' (PX2-SC-SCOPE-3). So the "
        f"old value was a to-China figure in a Chinese-owned row (the 'interpretation' tag of AC-04). The subtraction uses CTS's province rule on "
        f"CTS-relayed province values, so CTS is one of the inputs (was {cur[k]['status']}).{xc} {GACC}{ONE}", "mixed", "central")
for y, pr in (("2025", 0.972), ("2026", 0.968)):
    k = f"litho_cn.vintage.{y}"
    src = fd[("2025", "C")] if y == "2025" else None
    c0, l0, h0 = (94.6, 70.9, 118.2) if y == "2025" else (55.7, 37.5, 79.8)
    row(k, "cts_only_no_primary_found", f"{l0 * pr:.1f}", f"{c0 * pr:.1f}", f"{h0 * pr:.1f}", cur[k]["cts_ifp_value"],
        cur[k]["primary_evidence_ids"] + "; PX3-R-001..004 (province share, C)",
        f"Customs route to China {c0} ({l0}-{h0}) at ASML's own {'2025' if y == '2025' else '2026 quarterly'} prices, x CTS's province share {pr} (Chinese-owned)",
        (f"Kept {old[k][1]}. Reconciled (note 198): A3_litho_from_NL.csv's 116 (all fabs) prices the 2025 customs value at $75M / $12M, CTS's own "
         f"calibration ($6,853M / 90); at ASML's own 2025 ArFi price (USD 88.9m) the same value gives 94.6 (71-118) to China, x 0.972 = 92.0 "
         f"Chinese-owned; CTS's ASML route (85, 66-111) and customs route (101, 81-131) average to its 94. 94 lies inside our route's +/-25% single-year "
         f"error, so it is kept. " if y == "2025" else
         f"Kept 58 (CTS's 2026Q1 11 + the 47 judgement). Ours at ASML's 2026 quarterly prices 55.7 (37-80) to China, x 0.968 = 53.9, inside. ")
        + "Status stays cts_only (AC-03: the derivation reads CTS alone; our route is a cross-check, not an input; making it an input would be a "
          "new value derivation, which the single-year error does not support). " + ONE, "cts_ifp_relay" if y == "2025" else "mixed", "central")
SCX = ("The Select Committee gives revenue shares, not tools: ASML's 2024 revenue from PRC entities restricted at the time of sale USD 2.98bn "
       "(PX2-SC-RE-1), about 27% of its China revenue (systems and service, our arithmetic); ASML and TEL in 2024, 19% of worldwide revenue from "
       "entities restricted as of Feb 2025 (PX2-SC-RE-3), roughly half of China revenue; four of the five toolmakers, 45% of 2022-24 China revenue "
       "(PX2-SC-RE-2). Restricted lists are not the bill's covered facilities and revenue is not scanners, so these are context on another basis "
       "(not entered: they would also move the grade). ")
for k, extra in (("litho.covered_share", "CTS gives 343 at Chinese-owned fabs and ~396 with foreign-owned, no split by firm (P2S-001). "),
                 ("litho.covered_share.SA6691", "CTS's fab table (B14_fabs: SMIC 31-48 ArFi from SemiAnalysis and a forum ledger; CXMT from a Scribd "
                  "contractor deck; YMTC as a residual) is its allocation of its own stock. "),
                 ("etch.covered_share.SA6691", "No vendor splits etch revenue or tools by customer or fab (Lam, AMAT, KLA, TEL report China in total). ")):
    row(k, "cts_only_no_primary_found", *old[k], cur[k]["cts_ifp_value"], cur[k]["primary_evidence_ids"] + "; PX2-SC-RE-1..3 (context, A)",
        cur[k]["method"], "Kept. " + extra + SCX + "No primary counts tools at covered facilities. Grade C.", cur[k]["basis"], cur[k]["cts_ifp_sets"])
SMIC = ("CTS's footnotes (Table 30, notes 236-242): SemiAnalysis 2023-09-12 ('well over 30' ArFi at SMIC; 15 ArFi in its first 7nm fab by 2Q24; "
        "paywalled, C), a Sino Defence Forum equipment ledger (6 NXT:1980i Beijing, 6 SMIC South, 4 NXT:2050i; D; captured C-50058825d017ae15), "
        "Zhihu (two 2050i at SMIC South in 2021; captured C-c02ea16def67b71e), Sigmaintell (three 2050i in 2024), and CTS's assumption of no new "
        "1980i at SMIC's listed fabs from 2024. None is a primary: SMIC does not disclose tool counts, and its filings stop at 15,000 wpm FinFET "
        "installed at end-2020 (PX2-S-001..003). The Select Committee says each toolmaker counted SMIC Beijing among its top 30 China customers and "
        "four counted other SMIC entities (qualitative). ")
for k in ("litho.N_W0@smic", "litho.M0@smic", "etch.M0_rel@smic"):
    row(k, "cts_only_no_primary_found", cur[k]["our_low"], cur[k]["our_central"], cur[k]["our_high"], cur[k]["cts_ifp_value"],
        cur[k]["primary_evidence_ids"], cur[k]["method"], "Kept. " + SMIC + cur[k]["diff_and_why"], cur[k]["basis"], cur[k]["cts_ifp_sets"])
c = ev["PX2-D-NW0-CTSFIX"]
row("litho.N_W0", "cts_as_one_of_several", "328", "377", "444", "343 (312-383) at 2026Q1, Chinese-owned (PT-CTS-101); 328 on its own convention for 2021-24",
    cur["litho.N_W0"]["primary_evidence_ids"] + "; PX2-D-OWN-2021..2024, PX2-D-NW0-CTSFIX (C); PX2-SC-SCOPE-1..3 (A)",
    cur["litho.N_W0"]["method"] + ". Central: CTS's 343 less the 2021-24 multinational imports it left in (15.2, 12.9-17.5) + 47",
    f"325|390|445 -> 325|375|445 (D-RS-PX2-13, census correction): CTS's 343 enters 2021-24 as Table 38's 184 'to the PRC'; on its own Chinese-owned "
    f"convention it is 327.8, + 47 = {c['value']} ({c['low']}-{c['high']}). Our bracket 328 | 377 | 444 (PX2-D-NW0-3) is inside; own-central pin "
    "375 vs 377. Ends kept. CTS still sets the central (343 and the 47 judgement).", "mixed", "central")
m = cur["litho.M0"]
row("litho.M0", m["status"], m["our_low"], m["our_central"], m["our_high"], m["cts_ifp_value"], m["primary_evidence_ids"], m["method"],
    m["diff_and_why"] + " [PX2b, D-RS-PX2-13: the 2021-24 correction reaches litho.M0 only through CTS's 0.84 (2024's 90 -> 85.3 makes it about 0.82, "
    "16 -> 15.6, rounds to 16): kept.]", m["basis"], m["cts_ifp_sets"])
with open(ROOT / "research/PX2/indep_px2b.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows))
