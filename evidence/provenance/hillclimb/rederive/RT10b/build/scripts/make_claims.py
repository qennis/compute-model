"""Writes docs/hillclimb/rederive/RT10b/claims.csv (RT10b-001 ...): the published shares RT10b adds (Roskill magnet split; the
controlled elements' EU splits; scandium; yttrium world 2025; the world natural-graphite figure), the concordance-source rows for
the fixes (MIC 2020 definitions; USGS's catalyst-metal and fluorspar rows), the HF semiconductor sentence, and one computed claim per
input x country x variant from build/out/coverage.csv (superseding RT10's computed claim for the same cell).
Run from the repo root after rt10_concordance.py: .venv-uv/bin/python -I docs/hillclimb/rederive/RT10b/build/scripts/make_claims.py"""
import csv
from pathlib import Path

R = Path(__file__).resolve().parents[2]  # docs/hillclimb/rederive/RT10b
RT10 = R.parent / "RT10"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]
SRC = {
    "EU20": ("European Commission, Study on the EU's list of Critical Raw Materials (2020), Factsheets (Final)", "https://ec.europa.eu/docsroom/documents/42883/attachments/2/translations/en/renditions/native", "2020-09", "C-950651ebf05bc369", "official study (EC contractor; SCRREEN data)", "official"),
    "SPG": ("S&P Global Energy, Yttrium Market Report (DRAFT), October 2026", "https://www.spglobal.com/content/dam/spglobal/global-assets/en/special-reports/critical-mineral-market-reports/Market%20Report%20-%20Y%20-%20Oct26.pdf", "2026-10", "C-a51d6441392d0231", "industry analyst report (draft)", "third-party commercial"),
    "MCS26SC": ("USGS Mineral Commodity Summaries 2026: Scandium", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-scandium.pdf", "2026-01", "C-d2a885e29397ecc6", "official statistics", "official"),
    "MCS26FS": ("USGS Mineral Commodity Summaries 2026: Fluorspar", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-fluorspar.pdf", "2026-01", "C-e4daafa290df355a", "official statistics", "official"),
    "MIC": ("総務省 (MIC) ほか, 令和２年(2020年)産業連関表 総合解説書 (2020 Input-Output Tables, Explanatory Report), August 2025", "https://www.soumu.go.jp/main_content/001026673.pdf", "2025-08", "C-82cb31d22d5b21c8", "official statistics (sector definitions)", "official"),
    "USGSMAP": ("USGS end-use to NAICS mapping (Nassar et al., Science Advances 2020, data of Feb 2021), as held by US EPA flowsa", "https://raw.githubusercontent.com/USEPA/flowsa/master/flowsa/data/external_data/USGS%20Science%20Advances%20Enduse%20NAICS%20mapping%20Feb2021.csv", "2021-02", "C-77584c7404bf8731", "official agency research data (redistributed by US EPA)", "official"),
}
FIT = ("method.io_spread (D292): 'the split of each input across using industries comes from published end-use data for that "
       "material ... by country where published and otherwise the world split, flagged'. ")
rows = []
def add(cid, src, quantity, item, value, unit, as_of, page, quote, grade, notes, quote_en="", derivation="", low="", high="", depends="", supersedes=""):
    t, url, date, cap, stype, prov = SRC[src]
    rows.append({"claim_id": f"RT10b-{cid:03d}", "quantity": quantity, "item": item, "value": value, "low": low, "high": high, "unit": unit,
                 "uncertainty_type": ("range" if low != "" else "point") if value != "" else "", "as_of": as_of, "source_title": t, "url": url,
                 "date": date, "page_or_figure": page, "quote": quote, "quote_en": quote_en, "source_type": stype, "provenance": prov, "grade": grade,
                 "derivation": derivation, "depends_on": depends, "verifier_status": "unverified", "verifier_notes": "", "supersedes": supersedes,
                 "notes": FIT + notes, "corpus_sha256": "", "capture_id": cap})
CHART = "read from the chart's data label (rendered page); the caption is quoted (the label is not in the text layer)"

# ---- 1. Roskill 2019 world NdFeB application split (EU CRM 2020, PDF p. 551, Figure 325) ----
cap325 = "Global applications for NdFeB permanent magnets in 2019"
MAGNOTE = ("A world NdFeB application split in kt of magnet (Roskill 2019 as charted by the EU study), beside DOE Table 9 (world 2020, RT10-059 to 065) "
           "and DOE Table 10 (US 2020, RT10-066 to 072; magnets embodied in US demand for products, imported goods included). Used as variant alt_roskill of the "
           "magnets input (build/in/assign.csv) and as an end of the WORLD magnet ranges (build/in/ranges.csv).")
add(1, "EU20", "Share of world NdFeB magnet demand in application 'drivetrain (xEV)', 2019 (Roskill)", "NdFeB magnets, world", 0.09, "share", "2019",
    "PDF p. 551, Figure 325 and text below it", "drivetrains account for 9% of NdFeB demand in", "B", MAGNOTE + " DOE's world EV share for 2020 is 6.1%.")
for k, (lab, v, n) in enumerate((("other automotive", 0.09, "inside 'Automotive & other vehicle 24%'; mapped as non-drivetrain vehicle motors"),
                                 ("electric power steering", 0.03, "inside 'Automotive & other vehicle'"), ("e-bikes", 0.03, "inside 'Automotive & other vehicle'"),
                                 ("trains", 0.003, "inside 'Automotive & other vehicle' (label 0.3%)"), ("other consumer electronics", 0.21, ""),
                                 ("wind turbines", 0.09, "DOE world 2020: 14.2% ('offshore wind', almost certainly all wind)"), ("air-conditioning", 0.08, "the HVAC row DOE's split lacks"),
                                 ("acoustic transducers", 0.05, ""), ("HDD", 0.04, ""), ("robotics", 0.01, ""), ("other NdFeB", 0.28, "left unallocated"),
                                 ("automotive & other vehicle (total)", 0.24, "the five sub-slices print 9 + 9 + 3 + 3 + 0.3 = 24.3"))):
    add(2 + k, "EU20", f"Share of world NdFeB magnet demand in application '{lab}', 2019 (Roskill)", "NdFeB magnets, world", v, "share", "2019",
        "PDF p. 551, Figure 325 (data labels)", cap325, "C", MAGNOTE + (" " + n if n else ""), derivation=CHART)
add(14, "EU20", "World NdFeB magnet consumption, 2019 (Roskill)", "NdFeB magnets, world", 118047, "metric_ton", "2019", "PDF p. 550, text before Figure 324",
    "17% from 98,413 tonnes in 2015 to 118,047 tonnes in 2019", "B", "The denominator of Figure 325's shares.")

# ---- 2. controlled elements, EU CRM 2020 Table 151 (element columns Eu Tb Gd Er Dy Y (Ho,Tm,Lu,Yb) Ce Nd La Pr Sm) ----
T151 = "PDF p. 600-601, Table 151 (Applications of the REE; average 2016-2018)"
q = {"Magnets": "Magnets - 32% 97% - 100% - - - 37% - 24% 97%", "Others": "Others 4% - 3% - - 8% - - 10% - 10% 3%",
     "Glass": "Glass - - - 74% - 4% 100% 31% 8%", "Phosphors": "Phosphors 96% 68% - 26% - 46% - 1% - 2% - -"}
EL = ("Columns in the order Eu Tb Gd Er Dy Y (Ho,Tm,Lu,Yb) Ce Nd La Pr Sm (RT10's verifier read them on the layout text of p. 601). "
      "Basis: element tonnes of EU use, 2016-2018. The EU uses tiny amounts of these elements, so the split is a borrowed split anywhere else (EU_AS_WORLD), "
      "and EU_FOR_NL for the Netherlands.")
for k, (el, lab, v, row, n) in enumerate((("samarium", "magnets", 0.97, "Magnets", "Controlled: Ann. 18 (1C902). Figure 404 agrees (magnets 97%, medical and optical 3%). Mapped to the magnet maker, not chained (no SmCo application split exists)."),
                                          ("samarium", "others", 0.03, "Others", "Figure 404 and Table 162 call it medical and optical (C26)."),
                                          ("gadolinium", "magnets", 0.97, "Magnets", "Controlled: Ann. 18 (1C903). The same study's Figure 399 gives magnets 38% (RT10b-030): the high end of the Gd magnet range."),
                                          ("gadolinium", "others", 0.03, "Others", "Figure 399 splits the non-magnet uses as lighting 25%, metal 30%, MRI 7%."),
                                          ("erbium", "glass (optical applications)", 0.74, "Glass", "Controlled: Ann. 57 (1C910). The text: optical glass, erbium-doped fibre amplifiers, lasers; Table 155 books it to C23 (C2310)."),
                                          ("erbium", "phosphors", 0.26, "Phosphors", "Table 155: lighting C27."),
                                          ("europium", "phosphors", 0.96, "Phosphors", "Controlled: Ann. 57 (1C912). Figure 398 prints lighting 100% (RT10b-034)."),
                                          ("europium", "others", 0.04, "Others", "Left unallocated."),
                                          ("holmium, thulium, lutetium, ytterbium (one column)", "glass", 1.00, "Glass", "Controlled: Ho, Tm, Yb Ann. 57 (1C909, 1C911, 1C913); Lu Ann. 18 (1C906). The EU text says their use 'is too small to be estimated with accuracy' and names niche optical uses (laser dopants, fibre optics, radiography, PET detectors). Used for re_ho, re_tm, re_lu, re_yb alike."))):
    add(15 + k, "EU20", f"Share of EU use of {el} in end use '{lab}'", f"{el}, EU", v, "share", "2016-2018", T151, q[row], "B", f"It measures the end-use share itself ({EL}) {n}")
tot = "Total use in 23 23 12 9 14 509 9 4026 101 644 41 6"
for k, (el, v) in enumerate((("samarium", 6), ("gadolinium", 12), ("erbium", 9), ("europium", 23), ("holmium, thulium, lutetium and ytterbium together", 9))):
    add(24 + k, "EU20", f"EU use of {el}, average 2016-2018 (tonnes)", f"{el}, EU", v, "metric_ton", "2016-2018", T151 + ", row 'Total use in EU (t)'", tot, "B",
        "The size of the region behind the element split: a few tonnes a year, so the EU split is weak evidence for a magnet- or fab-making country.")
add(29, "EU20", "Main application of erbium and of holmium, lutetium, ytterbium and thulium (no share)", "Er, Ho, Lu, Yb, Tm, world/EU", "", "", "2016-2018", "PDF p. 600, text before Table 151",
    "Glass is the main application of erbium and holmium/lutetium/ytterbium/thulium", "B", "Supports the glass (optical) category of Table 151 for these elements.")
cap399 = "Figure 399: EU end-uses of gadolinium. Average 2016-2018 (Eurostat, 2019;"
for k, (lab, v) in enumerate((("magnets", 0.38), ("lighting", 0.25), ("metal (excl. batteries)", 0.30), ("magnetic resonance imaging (MRI)", 0.07))):
    add(30 + k, "EU20", f"Share of EU use of gadolinium in end use '{lab}' (Figure 399)", "gadolinium, EU", v, "share", "2016-2018", "PDF p. 616, Figure 399 (data labels)", cap399, "C",
        "The Gd split used (S_GD_EU): it matches the text ('mainly used for NdFeB permanent magnets, for lighting applications and for metallurgy') and Table 157's four NACE rows; Table 151 of the same study says magnets 97% (RT10b-017), kept as the range's other end. EU use of Gd: 12 t.",
        derivation=CHART)
add(34, "EU20", "Share of EU use of europium in lighting (Figure 398)", "europium, EU", 1.00, "share", "2016-2018", "PDF p. 616, Figure 398 (data label)",
    "Figure 398: EU end-uses of europium. Average 2016-2018 (Eurostat, 2019;", "C", "High end of the Eu phosphor range (Table 151: 96%).", derivation=CHART)

# ---- 3. scandium ----
cap454 = "Figure 454: Global end uses of scandium. Average figures for 2012-2016 (Data from"
SCN = ("Controlled: Ann. 18 (1C907). Global split (WORLD for all five countries); the chart also prints 'EU consumption: 13.7 t/y'. Footnote 248: an expert called the data "
       "'outdated' at the validation workshop; no better data. USGS MCS 2026 (RT10b-039) names aerospace alloys first among 2025 uses, so the SOFC share carries a wide range.")
add(35, "EU20", "Share of global scandium use in solid oxide fuel cells (Figure 454)", "scandium, world", 0.91, "share", "2012-2016", "PDF p. 696, Figure 454 (data label)", cap454, "C", SCN, derivation=CHART)
add(36, "EU20", "Share of global scandium use in Al-Sc alloys (Figure 454)", "scandium, world", 0.09, "share", "2012-2016", "PDF p. 696, Figure 454 (data label)", cap454, "C", SCN, derivation=CHART)
add(37, "EU20", "Share of annual scandium production absorbed by solid oxide fuel cells (Lipmann Walton 2016)", "scandium, world", 0.90, "share", "about 2015", "PDF p. 696, section 22.3.2",
    "share (90%) of total annual production in", "B", SCN)
add(38, "EU20", "NACE industries the EU study assigns to scandium's applications (no value)", "scandium, EU concordance", "", "", "2020", "PDF p. 697, Table 185",
    "Solid Oxide C27 - Manufacture of 27.90 - Manufacture of 80,745", "B", "A cited concordance row: SOFCs C27 (27.90); Al-Sc alloys C25 (25.11), as printed. Used for NL, KR, TW.")
add(39, "MCS26SC", "Principal US uses of scandium, 2025 (no shares)", "scandium, US", "", "", "2025", "Domestic Production and Use",
    "The principal uses for scandium in 2025 were in aerospace alloys and solid oxide fuel cells", "A",
    "No US split; the world split (RT10b-035, 036) is used, flagged WORLD, with a wide range on SOFC vs alloys.")

# ---- 4. yttrium, world 2025 (S&P Global draft report, p. 4) ----
YN = ("A world yttrium split by end use, 2025, Y oxide tonnes (7,800 t): the first in the record with the turbine and aero-engine coatings TAI names. "
      "Used for re_yttrium in the US, JP, KR, TW (WORLD; USGS and JOGMEC give no shares). Draft commercial report; capture made earlier by the lead (unblock tier).")
add(40, "SPG", "Share of world yttrium oxide demand in O2 and NOx emission sensors (mobility), 2025", "yttrium, world", 0.48, "share", "2025", "p. 4, 'Yttrium demand' and chart 'Uses of Yttrium'",
    "account for ~48% of demand in 2025, but future", "B", YN)
add(41, "SPG", "Share of world yttrium oxide demand in power-generation gas turbine coatings, 2025", "yttrium, world", 0.07, "share", "2025", "p. 4, chart 'Uses of Yttrium' (data label)",
    "is projected to increase from ~1,000 t to ~1,400 t over", "C", YN + " The text gives aero and power coatings together (~1,000 t, RT10b-046); the 7%/5% split is the chart's.", derivation=CHART + " (quote: the text's total for both coatings)")
add(42, "SPG", "Share of world yttrium oxide demand in commercial aircraft engine coatings, 2025", "yttrium, world", 0.05, "share", "2025", "p. 4, chart 'Uses of Yttrium' (data label)",
    "is projected to increase from ~1,000 t to ~1,400 t over", "C", YN, derivation=CHART + " (quote: the text's total for both coatings)")
add(43, "SPG", "Share of world yttrium oxide demand in multilayer ceramic capacitors, 2025", "yttrium, world", 0.05, "share", "2025", "p. 4, chart and text",
    "demand increasing nearly fivefold from ~400 t in 2025", "B", YN, derivation="chart label 5%; text ~400 t of 7,800 t = 0.051")
add(44, "SPG", "Share of world yttrium oxide demand in other uses (glass additives, phosphors, agriculture, medical, defence), 2025", "yttrium, world", 0.35, "share", "2025", "p. 4",
    "phosphors, accounted for 35% of demand in 2025 and", "B", YN + " Left unallocated.")
add(45, "SPG", "World yttrium oxide demand, 2025", "yttrium, world", 7800, "metric_ton", "2025", "p. 4", "~7,800 t in 2025 to around ~9,000 t by 2035, driven by", "B", YN)
add(46, "SPG", "Share of world yttrium oxide demand in thermal barrier coatings (aero and power together), 2025", "yttrium, world", 0.128, "share", "2025", "p. 4",
    "is projected to increase from ~1,000 t to ~1,400 t over", "B", "Specialty use the TAI case names (yttrium to turbine hot sections). Beside the chart's 7% + 5% = 12% (RT10b-041, 042). Existing evidence PW-YTT-048 (grade C, search snippet) quoted the same sentence.",
    derivation="~1,000 t / ~7,800 t (RT10b-045) = 0.128; chart 7% + 5% = 0.12", low=0.12, high=0.13)

# ---- 5. natural graphite, world 2014, Figure 200 ----
cap200 = "Figure 200: Global end uses of natural graphite in 2014. (BRGM 2016)"
for k, (lab, v, lo, hi) in enumerate((("refractories for steelmaking", 0.52, 0.52, 0.54), ("foundries", 0.14, 0.14, 0.15), ("batteries", 0.08, "", ""), ("friction products", 0.05, "", ""),
                                      ("lubricants", 0.05, "", ""), ("steel recarburising", 0.04, "", ""), ("pencils", 0.04, "", ""), ("graphite shapes", 0.01, "", ""), ("other", 0.07, "", ""))):
    add(47 + k, "EU20", f"Share of world natural graphite use in end use '{lab}' (Figure 200)", "natural graphite, world", v, "share", "2014", "PDF p. 349, Figure 200 (data labels)", cap200, "C",
        "World split for US, JP, KR, TW, now allocated as Figure 200 prints it (all but 'other' 7%); RT10 left 19% unallocated. " + ("The text beside it says 54% and 15% (RT10-119, 120): low/high." if lo != "" else ""),
        derivation=CHART, low=lo, high=hi)

# ---- 6. concordance sources: MIC 2020 sector definitions (the nine Japanese fixes and the new JP rows) ----
MN = "A cited concordance row (Japan, MIC 2020 basic sectors): the sector definition names the product, so the mapping no longer rests on the writer's reading. "
for k, (page, frag, en, n) in enumerate((
        (208, "超硬工具（粉末や金製品）は、列部門", "cemented-carbide tools (powder-metallurgy products) go to column sector [2899-03]", "w:carbides -> 289903 (was 301603 機械工具)."),
        (192, "エチレンテレフタレート（繊維用を除く）", "(poly)ethylene terephthalate (other than for fibre) [in 2051-031 高機能性樹脂]", "ge:catalyst (PET catalyst) -> 205103, half (was 205102)."),
        (192, "ロース、ポリエチレンテレフタレート（繊", "...cellulose, polyethylene terephthalate (for fibre) [in 2051-099 その他の合成樹脂]", "ge:catalyst -> 205109, half."),
        (192, "ふっ素樹脂、ポリエチレンテレフタレート", "fluororesins, polyethylene terephthalate [items of 2051-099]", "fs:fluoropolymers -> 205109 (was 205103)."),
        (215, "電子用タングステン、モリブデン製品、永", "(lamp and) electronic tungsten and molybdenum products, perm[anent magnets] [items of 3399-099]", "w:metal -> 339909 (was 339901/329909)."),
        (218, "グインハイブリッド車は、「3511-02、-", "[plu]g-in hybrid cars are [included] in 3511-02", "mag:ev -> 351101 and 351102, half each (was 351101 only)."),
        (208, "電動工具、治具、金属加工用附属品", "power tools, jigs, metalworking accessories [items of 3016-031 機械工具]", "mag:other_sintered power-tools half -> 301603 (was 331109)."),
        (198, "い管、電気用特殊陶磁器、ファインセ", "...bushings, special electrical porcelain, fine ce[ramics] [items of 2531-012 工業用陶磁器]", "jp_re:y_mixed zirconia-stabiliser third and y:ceramics -> 253101 (was 259909)."),
        (215, "久磁石、電気接点、リードフレーム等）", "[perma]nent magnets, electrical contacts, lead frames etc. [items of 3399-099]", "jp_re:la_mixed ferrite-magnet fifth -> 339909 (was 259909); re:magnets, jp_re:ndfeb, jp_re:smco and re:magnets_smco -> 339909 now cited."),
        (194, "その他の石油製品：グリース、潤滑油、パ", "other petroleum products: grease, lubricating oil, pa[raffin] [items of 2111-01]", "gr:lubricants -> 211101 (was 208909)."),
        (205, "蒸気タービン、水力タービン、ガスター", "steam turbines, hydraulic turbines, gas tur[bines] [items of 2911-02 タービン]", "y:power_turbines -> 291102 (aircraft turbines excluded by the note)."),
        (220, "航空機用発", "aircraft engi[nes] [items of 3592-011 航空機]", "y:aero_engines -> 359201."),
        (212, "抵抗器、コンデンサ、変成器（トランス）", "resistors, capacitors, transformers [items of 3299-099 その他の電子部品]", "y:mlcc -> 329909."))):
    add(56 + k, "MIC", "MIC 2020 sector that the definition assigns the product to (no value)", "Japan concordance (MIC 2020 basic sectors)", "", "", "2020", f"PDF p. {page}, sector definitions",
        frag, "A", MN + n, quote_en=en)
# USGS mapping rows
UN = "A cited concordance row (US): USGS's own convention for catalyst metals, applied to rare-earth catalysts by analogy (flag BY_ANALOGY). "
add(69, "USGSMAP", "NAICS industry that USGS assigns to the end-use application (palladium: automotive)", "palladium: automotive (catalysts)", "336390", "", "2012 applications", "row of the mapping table",
    "Palladium,2012,Automotive,336390,Other Motor Vehicle Parts Manufacturing", "B", UN + "re:auto_catalysts and half of re:catalysts -> 336390 (was 3259A0).", depends="")
rows[-1]["unit"] = "NAICS code"
add(70, "USGSMAP", "NAICS industry that USGS assigns to the end-use application (palladium: petroleum)", "palladium: petroleum (catalysts)", "324110", "", "2012 applications", "row of the mapping table",
    "Palladium,2012,Petroleum,324110,Petroleum Refineries", "B", UN + "half of re:catalysts -> 324110 (was 325180).")
rows[-1]["unit"] = "NAICS code"
# ---- 7. specialty use: HF in semiconductors ----
add(71, "MCS26FS", "HF use in semiconductor manufacturing (named, no share)", "hydrogen fluoride, US", "", "", "2025", "Domestic Production and Use",
    "HF was also used as a catalyst in the petrochemical industry and essential in the cleaning and etching process during semiconductor manufacturing.", "A",
    "The specialty use the TAI case names. No share is given here or anywhere in the record; the HF split carries a semiconductor row at 0 with a grade-D range 0 to 0.25 (build/in/ranges.csv).")
add(72, "USGSMAP", "NAICS industry that USGS assigns to the end-use application (fluorspar: electronics)", "fluorspar: electronics", "334413", "", "2012 applications", "row of the mapping table",
    "Fluorspar,2012,Electronics,334413,Semiconductor and Related Device Manufacturing", "B", "A cited concordance row: hf:semis -> 334413 and 334412 (equal weights) in the US table.")
rows[-1]["unit"] = "NAICS code"

# ---- 8. computed claims: one per input x country x variant with a split ----
old = {}  # RT10 computed claim per (input, country)
for r in csv.DictReader(open(RT10 / "claims_verified.csv", encoding="utf-8")):
    if r["source_type"] == "computed":
        i, c = [x.strip() for x in r["item"].split(",")]
        old[(i, c)] = r["claim_id"]
spl = list(csv.DictReader(open(R / "build/in/splits.csv", encoding="utf-8")))
cov = list(csv.DictReader(open(R / "build/out/coverage.csv", encoding="utf-8")))
raw = (R / "build/out/coverage.csv").read_text(encoding="utf-8").splitlines()
n = 101
for line, c in zip(raw[1:], cov):
    if not c["split_id"]:
        continue
    ev = sorted({e for r in spl if r["split_id"] == c["split_id"] for e in r["evidence_id"].split(";") if e})
    rows.append({"claim_id": f"RT10b-{n:03d}", "quantity": f"Share of the {c['input_id']} end-use split for {c['country']} ({c['variant']}) that the concordance assigns to named {c['table']} industries",
                 "item": f"{c['input_id']}, {c['country']}, {c['variant']}", "value": c["allocated"], "low": "", "high": "", "unit": "share", "uncertainty_type": "point",
                 "as_of": "2026-11-16", "source_title": "RT10b end-use concordance (computed)", "url": "local:docs/hillclimb/rederive/RT10b/build/out/coverage.csv",
                 "date": "2026-11-16", "page_or_figure": f"coverage.csv: input {c['input_id']}, country {c['country']}, variant {c['variant']}; column allocated",
                 "quote": line, "quote_en": "", "source_type": "computed", "provenance": "independent", "grade": "C",
                 "derivation": (f"rt10_concordance.py (RT10b): split {c['split_id']} ({c['basis_flag']}) x build/in/concordance.csv weights for table {c['table']}; "
                                f"allocated = split total {c['split_total']} - unallocated {c['unallocated']}; of it {c['allocated_by_cited_concordance']} by a cited concordance "
                                f"(USGS, MIC 2020 definitions or EU NACE tables; {c['of_which_by_analogy']} of it by analogy) and {c['allocated_by_writer_reading_or_equal_weight']} by the writer's reading or equal weights. "
                                "Industry rows with low/high: build/out/industry_shares.csv; end-use low/high and their basis: build/out/enduse_shares.csv."),
                 # depends_on/supersedes name only RT10b ids: RT10's verified claims are not yet in the evidence table (named in notes)
                 "depends_on": ";".join(e for e in ev if e.startswith("RT10b-")),
                 "verifier_status": "unverified", "verifier_notes": "", "supersedes": "",
                 "notes": FIT + f"The industry split this computes is the plan's input-to-industry split for {c['input_id']} in {c['country']} (basis {c['basis_flag']}; controlled: {c['controlled']}). "
                          + (f"Supersedes {old[(c['input_id'], c['country'])]} (RT10's computed claim for the same cell; not yet ingested). " if c["variant"] == "main" and (c["input_id"], c["country"]) in old else "")
                          + (f"Rests also on {';'.join(e for e in ev if not e.startswith('RT10b-'))} (verified, not yet ingested). " if any(not e.startswith('RT10b-') for e in ev) else "")
                          + "C because the industry assignment is partly the writer's reading and equal weights are used where a source lists several industries without weights.",
                 "corpus_sha256": "", "capture_id": ""})
    n += 1
with open(R / "claims.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(len(rows), "claims")
