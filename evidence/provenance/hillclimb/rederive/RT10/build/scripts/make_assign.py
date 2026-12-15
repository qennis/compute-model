"""Writes in/assign.csv: which published end-use split (build/in/splits.csv) serves each input x country, and on what basis.
Rule (plan io_spread as amended by D292): the country's own split where published; otherwise the world split; NL takes the EU split
(its own region) where one exists. Where only an EU split exists, the other countries get it flagged EU_AS_WORLD; where nothing exists,
NONE (the row becomes a grade-D judgement range). Run from build/: python -I scripts/make_assign.py"""
import csv
C = ["US", "JP", "NL", "KR", "TW"]
A = {}
def put(inp, cmap, note=""):
    for c in C:
        s, b = cmap.get(c, cmap.get("*", ("", "NONE")))
        A[(inp, c)] = (s, b, note)
re_note = "RT2b inputs re_compounds and re_metals: one rare-earth split serves both (no source splits compounds from metals)"
for inp in ("re_compounds", "re_metals"):
    put(inp, {"US": ("S_RE_US2021", "COUNTRY"), "JP": ("S_RE_JP", "COUNTRY"), "NL": ("S_RE_EU2016_18", "EU_FOR_NL"), "*": ("S_RE_WORLD2019", "WORLD")}, re_note)
put("re_yttrium", {"NL": ("S_Y_EU", "EU_FOR_NL"), "*": ("S_Y_EU", "EU_AS_WORLD")}, "USGS (US and world) and JOGMEC (JP) list yttrium uses without shares")
for inp, s in (("re_nd", "S_ND_EU"), ("re_pr", "S_PR_EU")):
    put(inp, {"JP": ("S_NDPR_JP", "COUNTRY"), "NL": (s, "EU_FOR_NL"), "*": (s, "EU_AS_WORLD")}, "no world element split found; the EU split reflects a region that makes few magnets")
for inp, s in (("re_dy", "S_DY_EU"), ("re_tb", "S_TB_EU")):
    put(inp, {"NL": (s, "EU_FOR_NL"), "*": (s, "EU_AS_WORLD")}, "JOGMEC gives no Japanese demand for Dy or Tb ('-')")
put("magnets", {"US": ("S_MAG_US2020", "COUNTRY"), "*": ("S_MAG_WORLD2020", "WORLD")}, "NdFeB only (DOE)")
put("magnets_smco", {"*": ("", "NONE")}, "no SmCo application split found")
put("gallium", {"US": ("S_GA_US2025", "COUNTRY"), "NL": ("S_GA_EU", "EU_FOR_NL"), "*": ("S_GA_WORLD2019", "WORLD")})
put("germanium", {"NL": ("S_GE_EU", "EU_FOR_NL"), "*": ("S_GE_WORLD2016", "WORLD")}, "USGS MCS lists US uses without shares")
put("antimony", {"US": ("S_SB_US2025", "COUNTRY"), "NL": ("S_SB_EU", "EU_FOR_NL"), "*": ("S_SB_EU", "EU_AS_WORLD")})
put("superhard", {"*": ("", "NONE")}, "USGS lists the consuming sectors of industrial diamond without shares")
put("graphite_natural", {"NL": ("S_GR_EU2016", "EU_FOR_NL"), "*": ("S_GR_WORLD2014", "WORLD")}, "world split is 2014 (before the battery growth): stale")
put("graphite_artificial", {"*": ("", "NONE")}, "no synthetic-graphite split found; the natural-graphite split is not a proxy (electrodes and anodes dominate synthetic)")
put("indium", {"NL": ("S_IN_EU", "EU_FOR_NL"), "*": ("S_IN_EU", "EU_AS_WORLD")}, "world: only ITO 56% (2013, RT10-106); USGS: no end-use data (RT10-093)")
put("fluorspar", {"NL": ("S_FS_EU", "EU_FOR_NL"), "*": ("S_FS_EU", "EU_AS_WORLD")}, "USGS lists uses without shares")
put("hf", {"*": ("S_HF_PROXY", "MATERIAL_PROXY")}, "no HF split found: EU fluorspar split without steel, the writer's reading")
put("tungsten", {"US": ("S_W_US2025", "COUNTRY"), "NL": ("S_W_EU", "EU_FOR_NL"), "*": ("S_W_EU", "EU_AS_WORLD")})
put("wf6", {"*": ("", "NONE")}, "no WF6 split found (USGS maps tungsten chemicals to 334413 among others, without shares)")
put("neon", {"US": ("S_NE_US2025", "COUNTRY"), "*": ("S_NE_US2025", "US_AS_WORLD")}, "only USGS (US) states neon uses")
with open("in/assign.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["input_id", "country", "split_id", "basis_flag", "note"])
    for (i, c), (s, b, n) in A.items(): w.writerow([i, c, s, b, n])
print(len(A), "rows")
