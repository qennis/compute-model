"""RT10b: writes build/in/ranges.csv, the low/high of each borrowed end-use share (VERIFY.md section 4 of RT10, 'Width each borrowed
split should carry'). One row per explicit rule: input, countries ('*' = all with that input), variant, end_use, low, high, grade of
the range, basis, reason. Cells without an explicit rule take the default rule in rt10_concordance.py (DEFAULT_RULE below, copied
there): a country's own split is not widened; a borrowed split (WORLD, EU_FOR_NL, EU_AS_WORLD, US_AS_WORLD, MATERIAL_PROXY,
COUNTRY_DEMAND) carries +/-0.25 on a leading category (share >= 0.40), +/-0.16 on a main category (0.20-0.40) -- the upper quartile
and median of the 17 same-category gaps between geographies that the verifier measured -- and 0.5x to 2x on a minor category
(< 0.20; a judgement, grade D). 'other' (unallocated) rows carry no range.
Run from the repo root: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/RT10b/build/scripts/rt10b_ranges.py"""
import csv
from pathlib import Path

B = Path(__file__).resolve().parent.parent
R = []
def rule(inp, ctry, eu, lo, hi, grade, basis, reason, variant="main"):
    # mode: abs (low/high as written), add (share + low .. share + high), mul (share x low .. share x high),
    # complement (non-magnet uses: share x (1-0.95)/(1-m) .. share; m in the reason)
    mode = "complement" if eu == "*nonmagnet" else "add" if reason == "additive" else "mul" if reason.startswith("multiplicative") else "abs"
    R.append([inp, ctry, variant, eu, mode, f"{lo:g}", f"{hi:g}", grade, basis, reason])
REC, ONE = "record at both ends", "one end judgement (grade D)"
NON_EU_ND = "US;KR;TW;NL"
# Nd, Pr (reference inputs): magnets from the EU element share up to the value-basis share
rule("re_nd", NON_EU_ND, "re:magnets", 0.37, 0.95, "B", REC + " (different bases)", "low: EU Table 151 Nd 37% (a region with 101 t of use); high: IEA, magnets ~95% of rare-earth value (RT10-027); DOE: 'the majority' of Nd goes to magnets")
rule("re_pr", NON_EU_ND, "re:magnets", 0.24, 0.95, "B", REC + " (different bases)", "low: EU Table 151 Pr 24% (text 27%); high: as Nd")
for inp, m in (("re_nd", 0.37), ("re_pr", 0.24)):
    rule(inp, NON_EU_ND, "*nonmagnet", 0, 0, "B", "complement of the magnet range", f"each non-magnet use runs from its EU share x (1-0.95)/(1-{m}) up to its EU share")
    rule(inp, "JP", "re:magnets", 0.80, 1.00, "D", ONE, "JOGMEC names one use (NdFeB magnets etc.) for Japan's 4,200 t of didymium and Nd; the 0.80 floor is a judgement")
rule("re_tb", "*", "re:magnets", 0.32, 0.95, "B", REC + " (different bases)", "low: EU Table 151 Tb 32% (lamp-phosphor years, 2016-2018); high: magnets' share of rare-earth value (IEA)")
rule("re_tb", "*", "re:phosphors", 0.0, 0.68, "D", ONE, "high: EU 68% (fluorescent lamps, a shrinking use); low 0 a judgement. No optics (Faraday rotator) category in any record")
rule("re_dy", "*", "re:magnets", 0.90, 1.00, "D", ONE, "every source agrees that Dy goes to magnets (EU 100%); the 0.90 floor is a judgement")
rule("re_gd", "*", "re:magnets", 0.38, 0.97, "B", REC + " (same source, two readings)", "EU CRM 2020 Figure 399 38% vs Table 151 97%")
for eu in ("re:phosphors", "re:metallurgy", "gd:mri"):
    rule("re_gd", "*", eu, 0.0, {"re:phosphors": 0.25, "re:metallurgy": 0.30, "gd:mri": 0.07}[eu], "B", REC + " (same source, two readings)", "Table 151 leaves 3% outside magnets; Figure 399 gives the share as high end")
rule("re_eu", "*", "re:phosphors", 0.96, 1.00, "B", REC, "Table 151 96%; Figure 398 lighting 100%")
rule("re_sc", "*", "sc:sofc", 0.50, 0.91, "D", ONE, "high: Figure 454 91% (text 90%), 2012-2016 data an expert called outdated; low: judgement, since USGS MCS 2026 names aerospace alloys first among 2025 uses")
rule("re_sc", "*", "sc:alsc", 0.09, 0.50, "D", ONE, "low: Figure 454 9%; high: judgement (USGS MCS 2026: 'principal uses ... aerospace alloys and solid oxide fuel cells')")
# yttrium
for v, ctry in (("main", "NL"), ("alt_eu", "*")):
    rule("re_yttrium", ctry, "y:ceramics", 0.35, 0.70, "C", REC + " (different years and categories)", "low: EU 35% (2016-2018); high: the ceramic uses of the 2025 world split (sensors 48 + turbine coatings 12 + MLCC 5 = 65%), rounded up", v)
    rule("re_yttrium", ctry, "y:phosphors", 0.20, 0.46, "C", "verifier's range (VERIFY.md section 4)", "high: EU 46% in the fluorescent-lamp years; low: phosphors are inside S&P's 'others' 35% for 2025", v)
WY = "US;JP;KR;TW"
rule("re_yttrium", WY, "y:power_turbines", 0.03, 0.10, "D", ONE, "central S&P 2025 7%; low: the EU split with USGS's 11 equal-weight ceramics codes puts 0.35/11 = 0.032 on turbines (a placeholder); high: judgement")
rule("re_yttrium", WY, "y:aero_engines", 0.03, 0.08, "D", ONE, "central S&P 2025 5%; low as for turbines (0.032); high: judgement; S&P's text: thermal barrier coatings ~1,000 of 7,800 t (12.8%) for aero and power together")
rule("re_yttrium", WY, "other", 0.19, 0.58, "C", REC, "S&P 'others' (glass, phosphors, agriculture, medical, defence) 35%; high: EU phosphors 46 + glass 4 + others 8 = 58%; low: -0.16")
# indium, tungsten, antimony, fluorspar, neon, magnets
rule("indium", "US", "in:fpd", 0.0, 0.60, "D", ONE, "the US makes no flat panels (low 0, judgement); EU 60%")
rule("indium", "JP;KR;TW", "in:fpd", 0.56, 0.90, "D", ONE, "low: world ITO 56% (2013, RT10-106); high: judgement for panel-making countries")
rule("tungsten", "JP;KR;TW", "w:carbides", 0.57, 0.77, "C", "verifier's range around EU 67% (US 60%)", "US 60% vs EU 67% (7 points); +/-0.10")
for eu in ("sb:fr", "sb:lead_acid", "sb:lead_alloys", "sb:plastics", "sb:glass_ceramics"):
    rule("antimony", "JP;KR;TW", eu, -0.10, 0.10, "C", "+/-0.10 (US and EU agree within 6 points on comparable groups)", "additive", )
for eu in ("fs:steel", "fs:refrig", "fs:aluminium", "fs:fluoropolymers", "fs:fluorochem"):
    rule("fluorspar", "US;JP;KR;TW", eu, -0.25, 0.25, "D", "+/-0.25 on each main use (one split only; upper quartile of the measured gaps)", "additive")
for eu in ("fs:refrig", "fs:aluminium", "fs:fluoropolymers", "fs:fluorochem", "fs:uf6", "fs:alkylation"):
    rule("hf", "*", eu, 0.5, 1.5, "D", "judgement (grade D): the proxy is not a split of HF", "multiplicative on the proxy share")
rule("hf", "*", "hf:semis", 0.0, 0.25, "D", "judgement (grade D): no share in the record", "USGS MCS 2026 names semiconductor cleaning and etching as an HF use, with no share; 0.25 is a judgement ceiling for the fab countries")
rule("neon", "JP;NL;KR;TW", "ne:semis", 0.32, 0.90, "C", REC + " (different populations)", "low: US 32% (USGS); high: USITC 2022 'up to 90%' (P2S-062: semiconductors' share of neon laser demand)")
rule("neon", "JP;NL;KR;TW", "ne:lamps", 0.0, 0.53, "D", ONE, "high: US 53%; low 0: neon signs are a US-scale use not credible for Korea or Taiwan (judgement)")
rule("neon", "JP;NL;KR;TW", "ne:pdp", 0.0, 0.12, "D", ONE, "high: US 12%; low 0 judgement")
rule("magnets", "JP;NL;KR;TW", "mag:wind", 0.09, 0.142, "B", REC, "Roskill 2019 9% vs DOE 2020 14.2%")
rule("magnets", "JP;NL;KR;TW", "mag:ev", 0.061, 0.09, "B", REC, "DOE 2020 6.1% vs Roskill 2019 9%")
rule("magnets", "US", "mag:ce", 0.294, 0.447, "B", REC, "DOE US demand 44.7% counts imported goods; DOE world 29.4% as the floor for US makers")
with open(B / "in" / "ranges.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["input_id", "countries", "variant", "end_use", "mode", "low", "high", "range_grade", "basis", "reason"]); w.writerows(R)
print(len(R), "range rules")
