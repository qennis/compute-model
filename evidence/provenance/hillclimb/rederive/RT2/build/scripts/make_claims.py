"""Write docs/hillclimb/rederive/RT2/claims.csv from the captures and the mapping outputs. Usage: python -I make_claims.py <RT2 scratch dir> <claims.csv>

Two kinds of claim:
  - a number or code quoted from a captured source (USGS, OECD note, UN and US concordances, BEA tables as held by US EPA): capture_id set;
  - a number computed by rt2_mapping.py from the official tables: url 'local:<path of the output file>', the quote is that file's line,
    the derivation names the table's capture and the formula (as blocks MIRROR and TT cite computed customs numbers).
"""
import csv, sys
from pathlib import Path

BASE, DEST = Path(sys.argv[1]), Path(sys.argv[2])
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date", "page_or_figure",
        "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status", "verifier_notes", "supersedes",
        "notes", "corpus_sha256", "capture_id"]
rows = []


def add(**k):
    r = {c: "" for c in COLS}
    r.update(k)
    r["claim_id"] = f"RT2-{len(rows) + 1:03d}"
    r["verifier_status"] = "unverified"
    rows.append(r)


ICIO_URL = "https://stats.oecd.org/wbos/fileview2.aspx?IDFile=d1ab2315-298c-4e93-9a81-c6f2273139fe"
ICIO_SRC = ("OECD Inter-Country Input-Output tables, 2023 edition, small format, 2016-2020 file (zip, capture id C-35e3135d4832cf5c, " + ICIO_URL
            + "), member 2020_SML.csv, USD mn at current prices")
BEA_USE = "https://raw.githubusercontent.com/USEPA/flowsa/master/flowsa/data/external_data/BEA_Detail_Use_SUT_2017_17sch.csv"
BEA_SRC = ("BEA 2017 benchmark detail supply-use tables (402 industries), as redistributed by US EPA flowsa: use table capture id C-22d497e3957a9afa, "
           "supply table capture id C-63fad0b641701a8b (EPA's metadata names BEA's AllTablesSUP.zip, modified 2024-05-20); USD mn")
SCRIPT = "script rt2_mapping.py (RT2 scratchpad, scripts/)"

# ------------------------------------------------------------------ A. quoted from captured sources
ANNEX = "https://stats.oecd.org/wbos/fileview2.aspx?IDFile=a9868f6c-31ed-4943-95cd-6c42afa2c2a9"
add(quantity="Last reference year of the OECD ICIO tables, 2025 edition", item="OECD ICIO 2025 edition", value="2022", unit="year", uncertainty_type="point",
    as_of="2025", source_title="OECD, The OECD Inter-Country Input-Output Database 2025 edition (note on sources and methods)", url=ANNEX, date="2025",
    page_or_figure="p. 1, first paragraph", quote="The new database covers all years from 1995 to 2022.", source_type="official statistics (methodological note)",
    provenance="official", grade="A", capture_id="C-00893aab85211dce",
    notes="method.io_spread names 'the latest OECD ICIO release'. This note establishes that a 2025 edition (1995-2022) exists; its data files were not "
          "reachable (the OECD landing page that lists them answers 403), so the mapping uses the 2023 edition (last year 2020). See READING, needs unblock.")
add(quantity="Number of economic activities in the OECD ICIO tables, 2025 edition", item="OECD ICIO 2025 edition", value="50", unit="industries", uncertainty_type="point",
    as_of="2025", source_title="OECD, The OECD Inter-Country Input-Output Database 2025 edition (note on sources and methods)", url=ANNEX, date="2025",
    page_or_figure="Table 2, last row (N. 50)", quote="Activities of households as employers; undifferentiated goods- and services-producing activities",
    source_type="official statistics (methodological note)", provenance="official", grade="A", capture_id="C-00893aab85211dce",
    derivation="Table 2 numbers the activities 1 to 50; the quoted row is N. 50 (code T). The 2023 edition used here has 45.",
    notes="RC1 fixes its industries as 'the industries of the latest OECD ICIO release': 50 in the 2025 edition, 45 in the 2023 edition used for the mapping.")
add(quantity="ISIC Rev. 4 groups of the non-ferrous metals industry (C24B) split out in the OECD ICIO 2025 edition", item="OECD ICIO 2025 edition, industry C24B",
    value="242", unit="ISIC Rev. 4 group (with 2432)", uncertainty_type="point", as_of="2025",
    source_title="OECD, The OECD Inter-Country Input-Output Database 2025 edition (note on sources and methods)", url=ANNEX, date="2025",
    page_or_figure="p. 1, first paragraph; Table 2 rows 18-19 (C24A, C24B)", quote="Manufacture of basic metals is split into iron and steel and non-ferrous metals",
    source_type="official statistics (methodological note)", provenance="official", grade="A", capture_id="C-00893aab85211dce",
    derivation="Table 2: C24A Manufacture of basic iron and steel = ISIC 241, 2431; C24B Manufacture of basic precious and other non-ferrous metals = 242, 2432.",
    notes="Bears on io_spread for gallium, germanium, antimony, indium, tantalum, tungsten powder and copper-clad laminate: in the 2023 edition their row "
          "(C24) is mostly steel; the 2025 edition would give them a non-ferrous row.")

UN_HS = "https://unstats.un.org/unsd/classifications/Econ/tables/CPC/CPCv21_HS2017/CPC21-HS2017.csv"
UN_ISIC = "https://unstats.un.org/unsd/classifications/Econ/tables/CPC/CPCv21_ISIC4/CPC21-ISIC4.txt"
for hs, cpc, isic, what, icio in [("8505.11", "46931", "2599", "permanent magnets of metal (NdFeB, SmCo)", "C25 Fabricated metal products"),
                                  ("8112.92", "41601", "2420", "unwrought gallium, germanium, indium (HS 8112.92)", "C24 Basic metals"),
                                  ("2846.90", "34290", "2011", "rare-earth compounds (HS 2846.90)", "C20 Chemicals"),
                                  ("2805.30", "34231", "2011", "rare-earth metals, scandium and yttrium (HS 2805.30)", "C20 Chemicals"),
                                  ("3801.10", "37950", "2399", "artificial graphite (HS 3801.10)", "C23 Other non-metallic mineral products"),
                                  ("2504.10", "16390", "0899", "natural graphite in powder or flakes (HS 2504.10)", "B07_08 Mining and quarrying, non-energy")]:
    hs_line = next(l.strip() for l in open(BASE / "dl/conc/CPC21-HS2017.csv", encoding="utf-8-sig") if l.startswith(hs + ","))
    isic_line = next(l.strip() for l in open(BASE / "dl/conc/CPC21-ISIC4.txt", encoding="utf-8-sig") if l.startswith(f'"{cpc}",'))
    add(quantity=f"CPC Ver. 2.1 subclass of HS 2017 {hs}", item=what, value=cpc, unit="CPC Ver. 2.1 subclass", uncertainty_type="point", as_of="HS 2017 / CPC 2.1",
        source_title="UN Statistics Division, correspondence table CPC Ver. 2.1 - HS 2017", url=UN_HS, date="2017", page_or_figure=f"row HS {hs}", quote=hs_line,
        source_type="official classification correspondence", provenance="official", grade="A", capture_id="C-fd3ebdccb4493e49",
        notes=f"First step of the scripted path input > I-O product row (io_spread 'linked to each material's trade ... customs by HS line'): {what}.")
    add(quantity=f"ISIC Rev. 4 class of CPC Ver. 2.1 subclass {cpc}", item=what, value=str(int(isic)), unit="ISIC Rev. 4 class", uncertainty_type="point",
        as_of="CPC 2.1 / ISIC Rev. 4", source_title="UN Statistics Division, correspondence table CPC Ver. 2.1 - ISIC Rev. 4", url=UN_ISIC, date="2015",
        page_or_figure=f"row CPC {cpc}", quote=isic_line, source_type="official classification correspondence", provenance="official", grade="A",
        derivation=f"ISIC {isic} lies in the ICIO (2023 edition) industry {icio}. File capture id C-cce92ba9be91dda4 (the row holds codes only, which the "
                   "ingest text check refuses as too thin, so no capture_id column).",
        notes=f"Second step of the path: fixes the ICIO product row that holds {what} as {icio}. The row is far wider than the material.")

MCS = "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-{}.pdf"


def usgs(chapter, cap, quantity, item, value, quote, notes, unit="share", as_of="2025"):
    add(quantity=quantity, item=item, value=value, unit=unit, uncertainty_type="point", as_of=as_of,
        source_title=f"USGS Mineral Commodity Summaries 2026: {chapter}", url=MCS.format(chapter.lower().replace(" ", "-")), date="2026-01",
        page_or_figure="Domestic Production and Use", quote=quote, source_type="official statistics", provenance="official", grade="A", capture_id=cap, notes=notes)


G = "io_spread, 'USGS end-use shares' used to split an I-O product coarser than the material: US end use of gallium, by quantity consumed. "
usgs("Gallium", "C-be15896ec5abea55", "Share of US gallium consumption used in integrated circuits", "gallium, United States", "0.73",
     "ICs accounted for 73% of domestic gallium", G + "Not a share by industry code: the USGS mapping ({GA_MAP1}, {GA_MAP2}) places every gallium application in NAICS 334413.")
usgs("Gallium", "C-be15896ec5abea55", "Share of US gallium consumption used in optoelectronic devices", "gallium, United States", "0.26",
     "consumption, and optoelectronic devices accounted for 26%", G + "Laser diodes, LEDs, photodetectors, solar cells (the optics chain of TAI).")
A_ = "io_spread, USGS end-use shares: US end use of antimony. The three groups are USGS's own; each spans several industries. "
usgs("Antimony", "C-e55c7e347dcc9ac3", "Share of US antimony use in metal products, including flame retardants", "antimony, United States", "0.49",
     "leading uses of antimony were metal products, including flame retardants, 49%", A_)
usgs("Antimony", "C-e55c7e347dcc9ac3", "Share of US antimony use in antimonial lead and ammunition", "antimony, United States", "0.40",
     "antimonial lead and ammunition, 40%", A_)
usgs("Antimony", "C-e55c7e347dcc9ac3", "Share of US antimony use in nonmetal products (ceramics, glass, rubber)", "antimony, United States", "0.11",
     "and nonmetal products, including ceramics and glass and rubber products, 11%.", A_)
usgs("Tungsten", "C-ac0bcb6de9595c0e", "Share of US tungsten consumption used in cemented carbide parts", "tungsten, United States", "0.60",
     "An estimated 60% of the tungsten consumed in the United States was used in cemented carbide parts for cutting and",
     "io_spread, USGS end-use shares: US end use of tungsten. The chapter gives no share for chemicals (the WF6 route of TAI); it is inside the remaining 40%.")
N_ = ("io_spread, USGS end-use shares: use of neon by quantity (the rare-gases paragraph of the helium chapter; the text does not say whether US or world). "
      "Neon's I-O row is industrial gases (BEA 325120; ICIO C20), which cannot show this split.")
usgs("Helium", "C-3be5da179009f95b", "Share of neon used in semiconductors", "neon", "0.32",
     "Neon was used for, in decreasing quantity of use, lamps (53%), semiconductors (32%),", N_, unit="share")
usgs("Helium", "C-3be5da179009f95b", "Share of neon used in lamps", "neon", "0.53",
     "Neon was used for, in decreasing quantity of use, lamps (53%), semiconductors (32%),", N_, unit="share")

NAS = "https://raw.githubusercontent.com/USEPA/flowsa/master/flowsa/data/external_data/USGS%20Science%20Advances%20Enduse%20NAICS%20mapping%20Feb2021.csv"
for q, item, naics in [("Gallium,2012,Analog integrated circuits,334413,Semiconductor and Related Device Manufacturing", "gallium: analog integrated circuits", "334413"),
                       ("Gallium,2012,Laser diodes and light-emitting diodes,334413,Semiconductor and Related Device Manufacturing", "gallium: laser diodes and LEDs", "334413"),
                       ("Germanium,2012,Fiber optics,335921,Fiber Optic Cable Manufacturing", "germanium: fiber optics", "335921"),
                       ("Germanium,2012,Infrared optics,333314,Optical Instrument and Lens Manufacturing", "germanium: infrared optics", "333314"),
                       ("Graphite,2012,Batteries,335911,Storage Battery Manufacturing", "graphite: batteries", "335911"),
                       ("Graphite,2012,Graphite shapes,333242,Semiconductor Machinery Manufacturing", "graphite: graphite shapes", "333242"),
                       ("Yttrium,2012,Ceramics,333611,Turbine and Turbine Generator Set Units Manufacturing", "yttrium: ceramics", "333611"),
                       ("Yttrium,2012,Ceramics,334413,Semiconductor and Related Device Manufacturing", "yttrium: ceramics", "334413"),
                       ("Tungsten,2012,Chemicals and other,334413,Semiconductor and Related Device Manufacturing", "tungsten: chemicals and other", "334413"),
                       ("Fluorspar,2012,Electronics,334413,Semiconductor and Related Device Manufacturing", "fluorspar: electronics", "334413"),
                       ("Antimony,2012,Flame retardants,325998,All Other Miscellaneous Chemical Product and Preparation Manufacturing", "antimony: flame retardants", "325998")]:
    add(quantity=f"NAICS industry that USGS assigns to the end-use application ({item})", item=item, value=naics, unit="NAICS code", uncertainty_type="point",
        as_of="2012 applications", source_title="USGS end-use to NAICS mapping (Nassar et al., Science Advances 2020, data of Feb 2021), as held by US EPA flowsa",
        url=NAS, date="2021-02", page_or_figure="row of the mapping table", quote=q, source_type="official agency research data (redistributed by US EPA)",
        provenance="official", grade="B", capture_id="C-77584c7404bf8731",
        notes="io_spread: which industries use the material at all (the 'usgs_set' variant of the mapping keeps only the I-O cells of these industries). "
              "It names industries, not shares; one application often maps to several industries. Graded B: USGS authors' research mapping, read from EPA's copy, "
              "not from the journal's supplement. Rare earths and magnets are not in the mapping.")

add(quantity="NAICS industry of US imports of sintered NdFeB permanent magnets (HTS 8505.11.0070)", item="NdFeB magnets, United States", value="332999", unit="NAICS code",
    uncertainty_type="point", as_of="2022", source_title="US Census Bureau, import concordance 2022 (impconcord22.xlsx)",
    url="https://www.census.gov/foreign-trade/reference/codes/concordance/impconcord22.xlsx", date="2022", page_or_figure="row commodity 8505110070, column naics",
    quote="SINTERED NEODYMIUM-IRON-BORON PERMANENT MAGNETS AND ARTICLES INTENDED TO BECOME PERMANENT MAGNETS AFTER MAGNETIZATION",
    source_type="official classification correspondence", provenance="official", grade="A",
    derivation="Row 8505110070: naics = 332999 (All other miscellaneous fabricated metal product manufacturing; BEA 2017 detail commodity 332999). "
               "File capture id C-97b3cd02266feb22 (xlsx: the ingest text check cannot read it, so no capture_id column).",
    notes="Fixes the BEA detail row for magnets: a miscellaneous bag (BEA 332999), not a magnet row. io_spread's US table cannot isolate magnets.")

# ------------------------------------------------------------------ B. computed from the tables
MAP = BASE / "out/mapping.csv"
VAGO = BASE / "out/va_go.csv"
FD = BASE / "out/row_final_demand.csv"
map_lines = [l.rstrip("\n") for l in open(MAP)]
map_head = map_lines[0].split(",")
vago_lines = [l.rstrip("\n") for l in open(VAGO)]
fd_lines = [l.rstrip("\n") for l in open(FD)]
fd_head = fd_lines[0].split(",")
CN = {"US": "United States", "JP": "Japan", "NL": "Netherlands", "KR": "Korea", "TW": "Chinese Taipei (Taiwan)"}


def parse(line):
    return next(csv.reader([line]))


def va(table, year, country, ind, what):
    line = next(l for l in vago_lines if l.startswith(f"{table},{year},{country},{ind},"))
    p = parse(line)
    src = ICIO_SRC if table == "ICIO2023" else BEA_SRC
    add(quantity=f"Value added to gross output ratio, {what}", item=f"{CN[country]}, industry {ind} ({p[4]})", value=p[7], unit="share",
        uncertainty_type="point", as_of=str(year), source_title=src.split(" (")[0], url=f"local:{VAGO}", date="2026-11-16",
        page_or_figure=f"va_go.csv: table {table}, year {year}, country {country}, industry {ind}", quote=line, source_type="official statistics (computed)",
        provenance="official", grade="A",
        derivation=(f"va_go_ratio = value_added / gross_output = {p[5]} / {p[6]}. " + (f"Rows VA and OUT, column {dict(US='USA', JP='JPN', NL='NLD', KR='KOR', TW='TWN')[country]}_{ind} of {ICIO_SRC}."
                    if table == "ICIO2023" else f"Rows VABAS (value added at basic prices) and T018 (total industry output), column {ind} of the use table; {BEA_SRC}.") + f" Computed by {SCRIPT}."),
        notes="method.value_added: 'the industry's value-added-to-output ratio from the same table and year'. " +
              ("Reference year 2020 (a pandemic year); the 2019 ratio is in the same file." if table == "ICIO2023" else "Reference year 2017 (BEA's latest 402-industry benchmark)."))


for c in CN:
    for ind in ["C20", "C24", "C25", "C26", "C27", "C28", "C29"]:
        va("ICIO2023", 2020, c, ind, f"OECD ICIO industry {ind}, 2020")
for ind in ["334413", "333242", "336111", "336112", "336390", "335311", "335312", "335911", "332999", "331410", "325180", "334111", "518200"]:
    va("BEA2017", 2017, "US", ind, f"BEA detail industry {ind}, 2017")


def share(iid, table, year, country, origin, variant, ind, col, input_name, grade, note):
    key = f"{iid},{table},{year},{country},{origin},{variant},{ind},"
    line = next(l for l in map_lines if l.startswith(key))
    p = dict(zip(map_head, parse(line)))
    kind = {"direct_share": "direct use", "embodied_final_share": "use embodied in deliveries to final demand", "embodied_gross_share": "content of gross output"}[col]
    whose = ("China's sales of the row to users outside China" if origin == "CHN" else "the row's sales from all origins, imports and domestic")
    f = {"direct_share": "direct_share = the row's intermediate sales to the industry / the row's intermediate sales to all industries of the country",
         "embodied_final_share": "embodied_final_share = t_j F_j / sum over the country's industries, t = d L (d: the row's direct coefficients; L: Leontief inverse of the same table; F: final demand for the industry's output)",
         "embodied_gross_share": "embodied_gross_share = t_j X_j / sum over the country's industries (X: gross output)"}[col]
    add(quantity=f"Share of the {country} {kind} of {input_name} (I-O row {p['rows']}) taken by industry {ind}", item=f"{CN[country]}, {p['industry_name']}; input {iid}; row {p['rows']}; {origin}",
        value=p[col], unit="share", uncertainty_type="point", as_of=str(year),
        source_title=(ICIO_SRC if table == "ICIO2023" else BEA_SRC).split(" (")[0], url=f"local:{MAP}", date="2026-11-16",
        page_or_figure=f"mapping.csv: input {iid}, table {table}, year {year}, country {country}, origin {origin}, variant {variant}, industry {ind}; column {col}",
        quote=line, source_type="official statistics (computed)", provenance="official", grade=grade,
        derivation=f"{f}; whose supply: {whose}; by value (USD mn, current prices). Source: {ICIO_SRC if table == 'ICIO2023' else BEA_SRC}. Computed by {SCRIPT}.",
        notes=note)


IO = "method.io_spread, 'an industry's use of the input': "
# magnets (C25 from China) into motor vehicles, machinery, electronics, electrical equipment
for c in CN:
    for ind in ["C29", "C28"]:
        share("magnets", "ICIO2023", 2020, c, "CHN", "io_row", ind, "direct_share", "permanent magnets", "A",
              IO + "direct, by value, of the Chinese fabricated-metal row (C25), which holds magnets with all other fabricated metal products (structures, fasteners, tools). "
                   "It is the use pattern of the row, not of magnets: no USGS or national split for magnets was found.")
    share("magnets", "ICIO2023", 2020, c, "CHN", "io_row", "C29", "embodied_final_share", "permanent magnets", "B",
          IO + "embodied (through every chain, including parts made in third countries from Chinese C25 goods), of the Chinese fabricated-metal row; "
               "graded B because it rests on the Leontief assumptions (fixed coefficients, one technology per industry).")
# chips and electronic components (C26 from China)
for c in CN:
    for ind in ["C26", "C29"]:
        share("chips", "ICIO2023", 2020, c, "CHN", "io_row", ind, "direct_share", "integrated circuits and other electronics", "A",
              IO + "direct, by value, of the Chinese computer-electronic-optical row (C26): chips, discretes, PCB, optical modules, lasers and finished electronics together "
                   "(TAI's legacy chips, back-end, boards and optics all sit in this one row; TCB's Nexperia-type discretes too).")
# fab chemicals and rare earths (C20 from China) into C26
for c in CN:
    share("hf", "ICIO2023", 2020, c, "CHN", "io_row", "C26", "direct_share", "hydrogen fluoride and other fab chemicals", "A",
          IO + "direct, by value, of the Chinese chemicals row (C20), which holds HF, WF6, neon, photoresist, phosphoric acid, rare-earth compounds and metals, "
               "gallium and germanium oxides and doped wafers with all other chemicals. The share is the electronics industry's part of all Chinese chemicals bought, not of HF.")
# gallium / germanium metals: C24 row, and the USGS set
for c in CN:
    share("indium", "ICIO2023", 2020, c, "CHN", "io_row", "C26", "direct_share", "unwrought gallium, germanium, indium (basic metals row)", "A",
          IO + "direct, by value, of the Chinese basic-metals row (C24), which is mostly steel, aluminium and copper. Against it, USGS puts every gallium "
               "application in semiconductors ({GA_MAP1}, {GA_MAP2}; 73% ICs and 26% optoelectronics, {GA_IC}, {GA_OPTO}): the row's spread misstates the users of the minor metals.")
# toolmakers: machinery industry's use of Chinese C25, C26, C27
for c in CN:
    share("power_supplies", "ICIO2023", 2020, c, "CHN", "io_row", "C28", "direct_share", "electrical equipment", "A",
          IO + "direct, by value, of the Chinese electrical-equipment row (C27: power supplies, transformers, switchgear, cable, gensets, storage cells, motors) "
               "by the machinery industry (C28, which holds the semiconductor toolmakers with all other machinery).")
# BEA detail
for ind in ["336390", "336112", "333242", "334413"]:
    share("magnets", "BEA2017", 2017, "US", "ALL", "io_row", ind, "direct_share", "permanent magnets", "A",
          IO + "direct, by value at the BEA detail level, of commodities 332999 (weight 0.8) and 327100 (0.2), the rows the Census concordance gives for HS 8505.11 "
               "(weights by number of tariff lines, not trade value). Both rows are miscellaneous bags; all origins.")
ANOM = (" Caution: in this copy of the table 37% of the row's intermediate use (USD 26,156 mn of 69,809 mn) sits in the column labelled 424200 (drugs and "
        "druggists' sundries wholesalers), which also makes repair services and buys electronic components: it looks like the fabless chip firms and electronics "
        "wholesalers. Whether BEA's own file has it there could not be checked (apps.bea.gov disallows robots). Check before any US detail result for chips is used.")
for ind in ["424200", "334413", "336320", "336112"]:
    share("chips", "BEA2017", 2017, "US", "ALL", "io_row", ind, "direct_share", "semiconductors", "A",
          IO + "direct, by value, of BEA commodity 334413 (semiconductors and related devices), all origins: the one TAI/TCB input with an I-O row of its own." + ANOM)
for ind in ["334413"]:
    share("hf", "BEA2017", 2017, "US", "ALL", "io_row", ind, "direct_share", "hydrogen fluoride (other basic inorganic chemicals)", "A",
          IO + "direct, by value, of BEA commodity 325180 (other basic inorganic chemicals: HF, WF6, rare-earth compounds and metals, gallium oxide), all origins.")
    share("neon", "BEA2017", 2017, "US", "ALL", "io_row", ind, "direct_share", "neon (industrial gases)", "A",
          IO + "direct, by value, of BEA commodity 325120 (industrial gases), all origins. USGS: 32% of neon goes to semiconductors ({NEON_SEMI}).")
    share("tool_parts", "BEA2017", 2017, "US", "ALL", "io_row", "333242", "direct_share", "parts of semiconductor machines", "A",
          IO + "direct, by value, of BEA commodity 333242 (semiconductor machinery) used by the semiconductor machinery industry itself (parts bought from other toolmakers and part makers).")


def final(table, year, country, origin, row, what, note):
    line = next(l for l in fd_lines if l.startswith(f"{table},{year},{country},{origin},{row},"))
    p = dict(zip(fd_head, parse(line)))
    add(quantity=f"Share of {country} purchases of {what} that goes to final demand (investment, consumption) and not to industries as an input",
        item=f"{CN[country]}; row {row}; origin {origin}", value=p["final_share"], unit="share", uncertainty_type="point", as_of=str(year),
        source_title=(ICIO_SRC if table == "ICIO2023" else BEA_SRC).split(" (")[0], url=f"local:{FD}", date="2026-11-16",
        page_or_figure=f"row_final_demand.csv: table {table}, year {year}, country {country}, origin {origin}, row {row}", quote=line,
        source_type="official statistics (computed)", provenance="official", grade="A",
        derivation=("final_share = final demand / (intermediate + final demand) for the row's sales to the country. " +
                    (f"ICIO: intermediate {p['intermediate']}, household consumption {p['fd_HFCE']}, fixed capital formation {p['fd_GFCF']} (USD mn); {ICIO_SRC}."
                     if table == "ICIO2023" else f"BEA: intermediate {p['intermediate']} USD mn; final uses include exports and inventories; {BEA_SRC}.") + f" Computed by {SCRIPT}."),
        notes=note)


FN = ("Finding for method.io_spread: an input-output row spreads only intermediate use across industries. The part bought as investment goods has no using "
      "industry in the table, so the spread cannot say which industries' build-outs it serves (TAI's power and grid gear, cooling, storage cells, tools).")
for c in CN:
    final("ICIO2023", 2020, c, "CHN", "C27", "Chinese electrical equipment (C27)", FN)
    final("ICIO2023", 2020, c, "CHN", "C28", "Chinese machinery (C28)", FN)
for row, what in [("335311", "power, distribution and specialty transformers (BEA 335311)"), ("335313", "switchgear and switchboard apparatus (BEA 335313)"),
                  ("335312", "motors and generators (BEA 335312; generating sets)"), ("333415", "air-conditioning, refrigeration and heating equipment (BEA 333415; chillers)"),
                  ("335911", "storage batteries (BEA 335911)"), ("333242", "semiconductor machinery (BEA 333242)")]:
    final("BEA2017", 2017, "US", "ALL", row, what, FN + " US, all origins, BEA detail.")

def cid(pred):
    return next(r["claim_id"] for r in rows if pred(r))


tokens = {"{GA_MAP1}": cid(lambda r: r["item"] == "gallium: analog integrated circuits"), "{GA_MAP2}": cid(lambda r: r["item"] == "gallium: laser diodes and LEDs"),
          "{GA_IC}": cid(lambda r: r["quantity"].startswith("Share of US gallium consumption used in integrated")),
          "{GA_OPTO}": cid(lambda r: r["quantity"].startswith("Share of US gallium consumption used in opto")),
          "{NEON_SEMI}": cid(lambda r: r["quantity"] == "Share of neon used in semiconductors")}
for r in rows:
    for k, v in tokens.items():
        r["notes"] = r["notes"].replace(k, v)
    assert "{" not in r["notes"], r["notes"]
DEST.parent.mkdir(parents=True, exist_ok=True)
with open(DEST, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims")
from collections import Counter
print(Counter(r["grade"] for r in rows))
