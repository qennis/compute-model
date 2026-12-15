"""Writes in/assign.csv (RT10b): which published end-use split (build/in/splits.csv) serves each input x country x variant, and on
what basis. Rule (plan io_spread as amended by D292): the country's own split where published; otherwise the world split; NL takes the
EU split (its own region) where one exists. Where only an EU split exists, the other countries get it flagged EU_AS_WORLD; where
nothing exists, NONE (the row becomes a grade-D judgement range).
RT10b changes: one input per controlled rare-earth element (RT1's instrument table: Ann. 18 of 2025 Sm, Gd, Tb, Dy, Lu, Sc, Y; Ann. 57
of 2025 Ho, Er, Tm, Eu, Yb), each with its own split; re_compounds, re_metals (all rare earths: mostly La and Ce, not controlled) and
re_nd, re_pr (not controlled as materials) are kept for reference with controlled = no. Variant 'main' is the D292 rule; 'alt_*'/'sens_*' rows
are the other published split for the same cell, shown beside (yttrium alt_eu: the EU split with USGS's yttrium rows; magnets sens_doe: DOE 2020,
the sensitivity of DECISIONS rule B; RT10c made Roskill 2019 the main magnet split).
Run from build/: python -I scripts/make_assign.py"""
import csv
C = ["US", "JP", "NL", "KR", "TW"]
A = []
def put(inp, cmap, note="", controlled="no", variant="main"):
    for c in C:
        s, b = cmap.get(c, cmap.get("*", ("", "NONE")))
        A.append((inp, c, variant, s, b, controlled, note))
NC = "NOT CONTROLLED as a material (RT1): kept for reference only. "
re_note = NC + "RT2b inputs re_compounds and re_metals: one all-rare-earth split serves both; the US and JP splits are mostly La and Ce"
for inp in ("re_compounds", "re_metals"):
    put(inp, {"US": ("S_RE_US2021", "COUNTRY"), "JP": ("S_RE_JP", "COUNTRY"), "NL": ("S_RE_EU2016_18", "EU_FOR_NL"), "*": ("S_RE_WORLD2019", "WORLD")}, re_note)
for inp, s in (("re_nd", "S_ND_EU"), ("re_pr", "S_PR_EU")):
    put(inp, {"JP": ("S_NDPR_JP", "JP_ONE_USE_READING"), "NL": (s, "EU_FOR_NL"), "*": (s, "EU_AS_WORLD")},
        NC + "no world element split found; the EU split reflects a region that makes few magnets; JP: JOGMEC's one named use (magnets), the writer's reading")
# controlled elements
A18, A57 = "yes (Ann. 18 of 2025)", "yes (Ann. 57 of 2025; suspended to 10 Jan 2027)"
put("re_sm", {"NL": ("S_SM_EU", "EU_FOR_NL"), "*": ("S_SM_EU", "EU_AS_WORLD")}, "EU 6 t; JOGMEC (JP 80 t) names SmCo magnets and other, no shares", A18)
put("re_gd", {"NL": ("S_GD_EU", "EU_FOR_NL"), "*": ("S_GD_EU", "EU_AS_WORLD")}, "EU 12 t; Figure 399 split; Table 151 of the same study says magnets 97%; JOGMEC gives no JP demand ('-')", A18)
put("re_tb", {"NL": ("S_TB_EU", "EU_FOR_NL"), "*": ("S_TB_EU", "EU_AS_WORLD")}, "EU 23 t; no optics (Faraday rotator) category anywhere; JOGMEC gives no JP demand ('-')", A18)
put("re_dy", {"NL": ("S_DY_EU", "EU_FOR_NL"), "*": ("S_DY_EU", "EU_AS_WORLD")}, "EU 14 t; JOGMEC gives no JP demand ('-')", A18)
put("re_lu", {"NL": ("S_LU_EU", "EU_FOR_NL"), "*": ("S_LU_EU", "EU_AS_WORLD")}, "grade-D judgement row: EU column Ho+Tm+Lu+Yb (9 t together), which the study says it could not estimate; lutetium's listed uses (phosphors, PET detectors, glass) carried at central 0 with a range", A18)
put("re_sc", {"*": ("S_SC_W", "WORLD")}, "global end uses 2012-2016 (Lipmann Walton via EU CRM 2020; an expert called the data outdated); USGS MCS 2026 names aerospace alloys and SOFCs, no shares", A18)
put("re_yttrium", {"NL": ("S_Y_EU", "EU_FOR_NL"), "*": ("S_Y_WORLD2025", "WORLD")}, "world 2025 (S&P Global draft report); USGS (US, world) and JOGMEC (JP) list uses without shares", A18)
put("re_yttrium", {"NL": ("", "NONE"), "*": ("S_Y_EU", "EU_AS_WORLD")}, "alternative: the EU 2016-2018 split, US rows by USGS's yttrium mapping (VERIFY.md section 5)", A18, "alt_eu")
for inp in ("re_ho", "re_tm", "re_yb"):
    put(inp, {"NL": ("S_HOGRP_EU", "EU_FOR_NL"), "*": ("S_HOGRP_EU", "EU_AS_WORLD")}, "grade-D judgement row: EU column Ho+Tm+Lu+Yb (9 t together), which the study says it could not estimate", A57)
put("re_er", {"NL": ("S_ER_EU", "EU_FOR_NL"), "*": ("S_ER_EU", "EU_AS_WORLD")}, "EU 9 t", A57)
put("re_eu", {"NL": ("S_EU_EU", "EU_FOR_NL"), "*": ("S_EU_EU", "EU_AS_WORLD")}, "EU 23 t; JOGMEC (JP 9 t) names phosphors and optical glass, no shares", A57)
# other inputs (as RT10)
put("magnets", {"*": ("S_MAG_WORLD2019R", "WORLD")}, "DECISIONS rule B (main's reply 017): the magnet applications are the Roskill 2019 world split (EU CRM 2020 Figure 325); 'other NdFeB' 28% stays unallocated")
put("magnets", {"US": ("S_MAG_US2020", "COUNTRY_DEMAND"), "*": ("S_MAG_WORLD2020", "WORLD")}, "sensitivity (rule B): DOE 2020, NdFeB only; US Table 10 is magnets in products US buyers demand, imports included", "no", "sens_doe")
put("magnets_smco", {"*": ("", "NONE")}, "no SmCo application split found")
put("gallium", {"US": ("S_GA_US2025", "COUNTRY"), "NL": ("S_GA_EU", "EU_FOR_NL"), "*": ("S_GA_WORLD2019", "WORLD")})
put("germanium", {"NL": ("S_GE_EU", "EU_FOR_NL"), "*": ("S_GE_WORLD2016", "WORLD")}, "USGS MCS lists US uses without shares")
put("antimony", {"US": ("S_SB_US2025", "COUNTRY"), "NL": ("S_SB_EU", "EU_FOR_NL"), "*": ("S_SB_EU", "EU_AS_WORLD")}, "the EU study calls three of the five shares global")
put("superhard", {"*": ("", "NONE")}, "USGS lists the consuming sectors of industrial diamond without shares")
put("graphite_natural", {"NL": ("S_GR_EU2016", "EU_FOR_NL"), "*": ("S_GR_WORLD2014", "WORLD")}, "world split is 2014 (before the battery growth): stale; Figure 200 labels")
put("graphite_artificial", {"*": ("", "NONE")}, "no synthetic-graphite split found; the natural-graphite split is not a proxy (electrodes and anodes dominate synthetic)")
put("indium", {"NL": ("S_IN_EU", "EU_FOR_NL"), "*": ("S_IN_EU", "EU_AS_WORLD")}, "world: only ITO 56% (2013, RT10-106); USGS: no end-use data (RT10-093)")
put("fluorspar", {"NL": ("S_FS_EU", "EU_FOR_NL"), "*": ("S_FS_EU", "EU_AS_WORLD")}, "USGS lists uses without shares")
put("hf", {"*": ("S_HF_PROXY", "MATERIAL_PROXY")}, "no HF split found: EU fluorspar split without steel (the writer's reading) plus a semiconductor row at 0 with a grade-D range")
put("tungsten", {"US": ("S_W_US2025", "COUNTRY"), "NL": ("S_W_EU", "EU_FOR_NL"), "*": ("S_W_EU", "EU_AS_WORLD")})
put("wf6", {"*": ("", "NONE")}, "no WF6 split found (USGS maps tungsten chemicals to 334413 among others, without shares)")
put("neon", {"US": ("S_NE_US2025", "COUNTRY"), "*": ("S_NE_US2025", "US_AS_WORLD")}, "only USGS (US) states neon uses")
with open("in/assign.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["input_id", "country", "variant", "split_id", "basis_flag", "controlled", "note"])
    for row in A:
        if row[2] != "main" and not row[3]:
            continue  # an alternative that does not exist for this country
        w.writerow(row)
print(len(A), "rows")
