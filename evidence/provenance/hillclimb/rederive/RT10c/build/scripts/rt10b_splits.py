"""RT10b (RT10c adds S_LU_EU): builds build/in/splits.csv from RT10's (read only) with
  - the yttrium EU split re-labelled to yttrium's own categories (y:...), so that the US rows follow USGS's yttrium rows;
  - the world natural-graphite split as Figure 200 prints it (all but 'other' 7% allocated; RT10 left 19% unallocated);
  - new splits: per controlled element (EU CRM 2020 Table 151 and Figures 397-404, 454), yttrium world 2025 (S&P Global),
    the Roskill 2019 world NdFeB application split (EU CRM 2020 Figure 325), and the HF proxy with a semiconductor row at 0.
Run from the repo root: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/RT10b/build/scripts/rt10b_splits.py"""
import csv
from pathlib import Path

B = Path(__file__).resolve().parent.parent
SRC = B.parents[1] / "RT10" / "build" / "in" / "splits.csv"
rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig", newline="")))
HDR = list(rows[0].keys())
out = []
ymap = {"re:phosphors": "y:phosphors", "re:ceramics": "y:ceramics", "re:batteries": "y:batteries", "re:glass": "y:glass", "other": "other"}
for r in rows:
    if r["split_id"] == "S_Y_EU":
        r = dict(r); r["end_use"] = ymap[r["end_use"]]
    if r["split_id"] == "S_GR_WORLD2014":
        continue  # replaced below
    out.append(r)

def add(sid, scope, geo, eu, v, unit, basis, year, ev, note=""):
    out.append(dict(zip(HDR, [sid, scope, geo, eu, v, unit, basis, year, ev, note])))

# natural graphite, world 2014, Figure 200 (chart labels; the text gives 54, 15, 4, 8)
G = "share of global consumption (Figure 200 data labels)"
for eu, v, ev in (("gr:refractories", "0.52", "RT10b-047"), ("gr:foundries", "0.14", "RT10b-048"), ("gr:batteries", "0.08", "RT10b-049"),
                  ("gr:friction", "0.05", "RT10b-050"), ("gr:lubricants", "0.05", "RT10b-051"), ("gr:recarburising", "0.04", "RT10b-052"),
                  ("gr:pencils", "0.04", "RT10b-053"), ("gr:shapes", "0.01", "RT10b-054"), ("other", "0.07", "RT10b-055")):
    add("S_GR_WORLD2014", "natural graphite", "WORLD", eu, v, "share", G, "2014", ev,
        "Figure 200 labels; the text beside it says refractories 54%, foundries 15% (RT10-119, 120)" if eu == "gr:refractories" else "")
# lutetium (RT10c): the EU column for Ho+Tm+Lu+Yb (glass 100%) plus lutetium's own listed uses at central 0 (EU study p. 617:
# 'Lutetium: phosphors, PET detectors, glass'); the study says these uses are 'too small to be estimated with accuracy'
add("S_LU_EU", "lutetium", "EU", "ree:optical_glass", "1.00", "share", "EU column Ho+Tm+Lu+Yb (9 t together); not estimated by the study", "2016-2018", "RT10b-023", "grade-D judgement row (RT10c)")
add("S_LU_EU", "lutetium", "EU", "re:phosphors", "0", "share", "listed use, no share: central 0, range 0-0.5 (grade D)", "2016-2018", "RT10c-014", "")
add("S_LU_EU", "lutetium", "EU", "lu:pet_detectors", "0", "share", "listed use, no share: central 0, range 0-0.5 (grade D)", "2016-2018", "RT10c-014", "")
# controlled elements, EU 2016-2018 (Table 151 element columns; EU use in tonnes in brackets)
T = "element tonnes (EU CRM 2020 Table 151)"
add("S_SM_EU", "samarium", "EU", "re:magnets_smco", "0.97", "share", T + "; EU use 6 t", "2016-2018", "RT10b-015", "Figure 404 agrees (magnets 97%, medical and optical 3%)")
add("S_SM_EU", "samarium", "EU", "sm:med_optical", "0.03", "share", T, "2016-2018", "RT10b-016", "Table 151 'Others'; Figure 404 and Table 162 call it medical and optical")
add("S_GD_EU", "gadolinium", "EU", "re:magnets", "0.38", "share", "EU use of Gd (Figure 399 labels); EU use 12 t", "2016-2018", "RT10b-030", "Table 151 prints magnets 97%, others 3% for Gd (RT10b-017, 018): the same source gives two splits")
add("S_GD_EU", "gadolinium", "EU", "re:phosphors", "0.25", "share", "Figure 399", "2016-2018", "RT10b-031", "")
add("S_GD_EU", "gadolinium", "EU", "re:metallurgy", "0.30", "share", "Figure 399", "2016-2018", "RT10b-032", "")
add("S_GD_EU", "gadolinium", "EU", "gd:mri", "0.07", "share", "Figure 399", "2016-2018", "RT10b-033", "")
add("S_ER_EU", "erbium", "EU", "ree:optical_glass", "0.74", "share", T + "; EU use 9 t", "2016-2018", "RT10b-019", "glass for optical applications (fibre amplifiers, lasers)")
add("S_ER_EU", "erbium", "EU", "re:phosphors", "0.26", "share", T, "2016-2018", "RT10b-020", "")
add("S_EU_EU", "europium", "EU", "re:phosphors", "0.96", "share", T + "; EU use 23 t", "2016-2018", "RT10b-021", "Figure 398 prints lighting 100% (RT10b-034)")
add("S_EU_EU", "europium", "EU", "other", "0.04", "share", T, "2016-2018", "RT10b-022", "")
add("S_HOGRP_EU", "holmium, thulium, lutetium, ytterbium (one column)", "EU", "ree:optical_glass", "1.00", "share", T + "; EU use 9 t", "2016-2018", "RT10b-023",
    "the EU text: use 'too small to be estimated with accuracy'; uses named: Ho pigments, magnets, lasers, nuclear; Tm none; Yb fibre optics, lasers; Lu phosphors, PET detectors, glass")
add("S_SC_W", "scandium", "WORLD", "sc:sofc", "0.91", "share", "global end uses (Figure 454 labels; the chart notes EU consumption 13.7 t/y)", "2012-2016", "RT10b-035", "the text gives 90% (RT10b-037)")
add("S_SC_W", "scandium", "WORLD", "sc:alsc", "0.09", "share", "Figure 454", "2012-2016", "RT10b-036", "")
# yttrium, world 2025 (S&P Global, draft market report, Oct 2026)
Y = "share of global Y oxide demand, tonnes (7,800 t)"
for eu, v, ev, n in (("y:sensors", "0.48", "RT10b-040", "O2 and NOx emission sensors (vehicles)"), ("y:power_turbines", "0.07", "RT10b-041", "power generation gas turbine coatings"),
                     ("y:aero_engines", "0.05", "RT10b-042", "commercial aircraft (engine) coatings"), ("y:mlcc", "0.05", "RT10b-043", "multilayer ceramic capacitors"),
                     ("other", "0.35", "RT10b-044", "glass additives, phosphors, agriculture, medical and defence")):
    add("S_Y_WORLD2025", "yttrium", "WORLD", eu, v, "share", Y, "2025", ev, n)
# NdFeB magnets, world 2019 (Roskill via EU CRM 2020 Figure 325)
R = "share of global NdFeB demand, tonnes (118,047 t in 2019)"
for eu, v, ev in (("mag:ev", "0.09", "RT10b-001"), ("mag:veh_nondrive", "0.09", "RT10b-002"), ("mag:eps", "0.03", "RT10b-003"), ("mag:ebikes", "0.03", "RT10b-004"),
                  ("mag:trains", "0.003", "RT10b-005"), ("mag:other_ce", "0.21", "RT10b-006"), ("mag:wind", "0.09", "RT10b-007"), ("mag:aircon", "0.08", "RT10b-008"),
                  ("mag:acoustic", "0.05", "RT10b-009"), ("mag:hdd", "0.04", "RT10b-010"), ("mag:robotics", "0.01", "RT10b-011"), ("other", "0.28", "RT10b-012")):
    add("S_MAG_WORLD2019R", "NdFeB magnets", "WORLD", eu, v, "share", R, "2019", ev, "'Other automotive' read as non-drivetrain vehicle motors" if eu == "mag:veh_nondrive" else "")
# HF proxy: add the semiconductor row the verifier asked for, at 0 (no share in the record; its range is a grade-D judgement)
add("S_HF_PROXY", "hydrogen fluoride (proxy)", "EU", "hf:semis", "0", "weight", "no share in the record: central 0, range 0 to 0.25 (grade D, build/in/ranges.csv)", "", "RT10b-071",
    "USGS MCS 2026: HF 'essential in the cleaning and etching process during semiconductor manufacturing' (RT10b-071), no share")
with open(B / "in" / "splits.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=HDR, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out), "split rows")
