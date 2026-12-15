"""RT10b, fixed in RT10c (gr:pencils JP 391904; ree:optical_glass 335921 flagged BY_ANALOGY; gr:shapes code count; lu:pet_detectors): builds build/in/concordance.csv from RT10's concordance (read only, docs/hillclimb/rederive/RT10/build/in/concordance.csv)
with the fixes RT10's verification (VERIFY.md section 3) asked for, plus the categories RT10b's new splits need.
Writes build/in/concordance.csv and build/in/concordance_changes.csv (end_use, table, before, after, source, reason).
Run from the repo root: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/RT10b/build/scripts/rt10b_fix_concordance.py

Sources named in the `source` column (new in RT10b):
  MIC2020_DEF  MIC, 2020 Input-Output Tables, Explanatory Report (総合解説書), sector definitions, capture C-82cb31d22d5b21c8
               (https://www.soumu.go.jp/main_content/001026673.pdf); the PDF page is in the note. Used only where the definition
               names the product; the weight between two named rows is still the writer's (flag EQUAL_WEIGHT).
  USGS_PGM     the USGS end-use-to-NAICS mapping's own rows for catalyst metals (palladium, platinum, rhodium: 'Automotive' -> 336390,
               'Petroleum' -> 324110), applied to rare-earth catalysts by analogy (flag BY_ANALOGY).
  USGS         the USGS mapping's rows for the same commodity (as in RT10).
  EU_Tn        EU CRM 2020 factsheets, table n (capture C-950651ebf05bc369).
"""
import csv
from pathlib import Path

B = Path(__file__).resolve().parent.parent
SRC = B.parents[1] / "RT10" / "build" / "in" / "concordance.csv"
HDR = ["end_use", "table", "code_type", "code", "weight", "source", "flag", "note"]
BEA, JP, ICIO = "BEA2017_detail", "JP2020_basic", "ICIO2023"
rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig", newline="")))
changes = []

def show(rs):
    return "; ".join(f"{r['code']}x{float(r['weight']):.3g}[{r['source']}|{r['flag']}]" for r in rs) or "(none)"

def setrows(eu, table, new, reason, src):
    """replace the rows of (eu, table) by new = [(code_type, code, weight, source, flag, note)]"""
    global rows
    old = [r for r in rows if r["end_use"] == eu and r["table"] == table]
    keep = [r for r in rows if not (r["end_use"] == eu and r["table"] == table)]
    add = [dict(zip(HDR, [eu, table, ct, code, f"{w:.10g}", s, fl, note])) for ct, code, w, s, fl, note in new]
    # insert where the old rows were (or at the end)
    idx = next((i for i, r in enumerate(rows) if r["end_use"] == eu and r["table"] == table), None)
    if idx is None:
        rows = keep + add
    else:
        n_before = sum(1 for r in rows[:idx] if not (r["end_use"] == eu and r["table"] == table))
        rows = keep[:n_before] + add + keep[n_before:]
    changes.append([eu, table, show(old), show(add), src, reason])

def setflag(eu, table, flag, reason, src):
    old = [dict(r) for r in rows if r["end_use"] == eu and r["table"] == table]
    for r in rows:
        if r["end_use"] == eu and r["table"] == table:
            r["flag"] = ";".join(sorted(set(f for f in r["flag"].split(";") if f) | {flag}))
    changes.append([eu, table, show(old), show([r for r in rows if r["end_use"] == eu and r["table"] == table]), src, reason])

M = "MIC2020_DEF"
# ---- 1. the nine Japanese mappings VERIFY.md section 3 finds wrong against MIC's definitions ----
setrows("w:carbides", JP, [("JP", "289903", 1, M, "", "MIC p. 208, note to 3016-031: 超硬工具（粉末や金製品） belong to 2899-03; 2899-032 粉末や金製品 lists 超硬チップ")],
        "cemented-carbide tools and tips are powder-metallurgy products (2899-032), not 機械工具", "MIC 2020 definitions p. 208 (3016-031 note; 2899-032)")
setrows("ge:catalyst", JP, [("JP", "205103", 0.5, M, "EQUAL_WEIGHT", "MIC p. 192: 2051-031 高機能性樹脂 includes PET other than for fibre"),
                            ("JP", "205109", 0.5, M, "EQUAL_WEIGHT", "MIC p. 192: 2051-099 その他の合成樹脂 includes PET for fibre; the 50/50 weight is the writer's")],
        "germanium is a PET polycondensation catalyst; 205102 is PE, PS, PP, PVC only", "MIC 2020 definitions p. 192 (2051-03, 2051-09)")
setrows("fs:fluoropolymers", JP, [("JP", "205109", 1, M, "", "MIC p. 192: ふっ素樹脂 is named in 2051-099 その他の合成樹脂")],
        "fluoropolymer resins are in 205109, not 205103", "MIC 2020 definitions p. 192 (2051-09)")
setrows("w:metal", JP, [("JP", "339909", 1, M, "", "MIC p. 215: 3399-099 names 電球・電子用タングステン、モリブデン製品")],
        "tungsten lamp and electronic products are named in 3399-099", "MIC 2020 definitions p. 215 (3399-09)")
setrows("mag:ev", JP, [("JP", "351101", 0.5, M, "EQUAL_WEIGHT", "乗用車（ハイブリッド車）"),
                       ("JP", "351102", 0.5, M, "EQUAL_WEIGHT", "MIC p. 218: plug-in hybrids (and so battery cars) are in 3511-02; the 50/50 weight is the writer's")],
        "plug-in hybrids and battery cars are in 351102 by MIC's note; hybrids in 351101", "MIC 2020 definitions p. 218 (3511-01 note)")
setrows("mag:other_sintered", JP, [("JP", "301603", 0.5, M, "EQUAL_WEIGHT", "MIC p. 208: 電動工具 named in 3016-031 機械工具 (power tools half)"),
                                   ("JP", "359901", 0.5, "WRITER", "WRITER;EQUAL_WEIGHT", "自転車 (e-bikes half)")],
        "power tools are named in 3016-031, not 331109", "MIC 2020 definitions p. 208 (3016-03)")
setrows("jp_re:y_mixed", JP, [("JP", "339901", 0.3333333333, "WRITER", "WRITER;EQUAL_WEIGHT", "JOGMEC lists: phosphor (red); optical glass; zirconia stabiliser"),
                              ("JP", "251109", 0.3333333333, "WRITER", "WRITER;EQUAL_WEIGHT", ""),
                              ("JP", "253101", 0.3333333334, M, "EQUAL_WEIGHT", "MIC p. 198: 2531-012 工業用陶磁器 names ファインセラミックス (the zirconia stabiliser third)")],
        "zirconia stabiliser is a fine ceramic (2531-012), not 259909", "MIC 2020 definitions p. 198 (2531-01)")
setrows("jp_re:la_mixed", JP, [("JP", "339909", 0.2, M, "EQUAL_WEIGHT", "MIC p. 215: 3399-099 names 永久磁石 (ferrite magnets fifth); not chained (not NdFeB)"),
                               ("JP", "311501", 0.2, "WRITER", "WRITER;EQUAL_WEIGHT", "optical lenses"),
                               ("JP", "211101", 0.2, "WRITER", "WRITER;EQUAL_WEIGHT", "FCC catalyst"),
                               ("JP", "329909", 0.2, "WRITER", "WRITER;EQUAL_WEIGHT", "ceramic capacitors (MIC p. 212 names コンデンサ in 3299-099)"),
                               ("JP", "339901", 0.2, "WRITER", "WRITER;EQUAL_WEIGHT", "phosphors")],
        "ferrite (permanent) magnets are named in 3399-099, not 259909", "MIC 2020 definitions p. 215 (3399-09)")
setrows("gr:lubricants", JP, [("JP", "211101", 1, M, "", "MIC p. 194: 2111-019 その他の石油製品 names グリース、潤滑油 (JSIC 172)")],
        "lubricants and grease sit in 石油製品, not 208909", "MIC 2020 definitions p. 194 (2111-01)")

# the JP magnet maker row: RT2b's reading is confirmed by MIC's own definition (VERIFY.md section 3: 'MIC (3399-099 names 永久磁石) ... hold')
for eu in ("re:magnets", "jp_re:ndfeb", "jp_re:smco"):
    setrows(eu, JP, [("JP", "339909", 1, M, "CHAIN_TO_MAGNETS", "MIC p. 215: 3399-099 names 永久磁石 (RT2b's row, now cited)")],
            "same row; now cited to MIC's definition instead of the writer's reading", "MIC 2020 definitions p. 215 (3399-09)")

# ---- 2. US rare-earth catalysts by USGS's own convention for catalyst metals ----
setrows("re:catalysts", BEA, [("NAICS", "324110", 0.5, "USGS_PGM", "BY_ANALOGY;EQUAL_WEIGHT", "USGS mapping: Palladium/Platinum 'Petroleum' -> 324110 (FCC catalysts at the refinery)"),
                              ("NAICS", "336390", 0.5, "USGS_PGM", "BY_ANALOGY;EQUAL_WEIGHT", "USGS mapping: Palladium/Rhodium 'Automotive' -> 336390; USGS's 'catalysts' 74% is not split between the two (50/50 the writer's)")],
        "USGS's convention for catalyst metals: petroleum catalysts to the refinery, automotive catalysts to 336390", "USGS end-use-to-NAICS mapping (C-77584c7404bf8731), PGM rows")
setrows("re:auto_catalysts", BEA, [("NAICS", "336390", 1, "USGS_PGM", "BY_ANALOGY", "USGS mapping: Palladium/Rhodium 'Automotive' -> 336390")],
        "as above", "USGS end-use-to-NAICS mapping, PGM rows")

# ---- 3. pooled antimony groups flagged ----
setflag("sb:us_lead_ammo", BEA, "WRITER", "pools two USGS categories (batteries two codes, ammunition one): the pooling is the writer's", "VERIFY.md section 3")
setflag("sb:us_nonmetal", BEA, "WRITER", "pools two USGS categories (ceramics and glass seven codes, rubber one): the pooling is the writer's", "VERIFY.md section 3")

# ---- 4. new categories for RT10b's splits ----
U = "USGS"
def usgs(commodity, app):
    return [r["naics_code"].strip() for r in csv.DictReader(open(B / "in" / "usgs_enduse_naics_feb2021.csv", encoding="utf-8-sig"))
            if r["Commodity"].strip() == commodity and r["Application"].strip() == app]
def eq(codes, src, flag, note):
    n = len(codes); return [("NAICS", c, 1 / n, src, ";".join(x for x in (flag, "EQUAL_WEIGHT" if n > 1 else "") if x), note if i == 0 else "") for i, c in enumerate(codes)]
new = "new category (RT10b)"
# yttrium, EU split categories, US by USGS's yttrium rows (VERIFY.md section 5)
setrows("y:ceramics", BEA, eq(usgs("Yttrium", "Ceramics"), U, "", "USGS yttrium 'Ceramics' (11 codes, incl. 333611 turbines, 336412 aircraft engines, 334413 semiconductors)"), new, "USGS mapping, Yttrium rows")
setrows("y:phosphors", BEA, eq(usgs("Yttrium", "Phosphors and pigments"), U, "", "USGS yttrium 'Phosphors and pigments' (8 codes)"), new, "USGS mapping, Yttrium rows")
setrows("y:glass", BEA, eq(usgs("Yttrium", "Glass"), U, "", "USGS yttrium 'Glass' -> 335921"), new, "USGS mapping, Yttrium rows")
setrows("y:batteries", BEA, [("BEA", "335911", 1, "WRITER", "WRITER", "NiMH batteries; USGS has no yttrium battery row")], new, "writer")
setrows("y:ceramics", JP, [("JP", "253101", 1, M, "", "MIC p. 198: 2531-012 names fine ceramics (YSZ); JOGMEC's zirconia stabiliser")], new, "MIC 2020 p. 198")
setrows("y:phosphors", JP, [("JP", "339901", 1, "WRITER", "WRITER", "電球類")], new, "writer")
setrows("y:glass", JP, [("JP", "251109", 1, "WRITER", "WRITER", "optical glass")], new, "writer")
setrows("y:batteries", JP, [("JP", "339903", 1, "WRITER", "WRITER", "電池")], new, "writer")
setrows("y:ceramics", ICIO, [("ICIO", "C23", 1, "EU_T164", "", "EU Table 164: ceramics C23 (as printed: C2331)")], new, "EU Table 164")
setrows("y:phosphors", ICIO, [("ICIO", "C27", 1, "EU_T164", "", "EU Table 164: lighting C27")], new, "EU Table 164")
setrows("y:glass", ICIO, [("ICIO", "C23", 1, "EU_T164", "", "EU Table 164: glass C23")], new, "EU Table 164")
setrows("y:batteries", ICIO, [("ICIO", "C27", 1, "EU_T160", "", "as re:batteries")], new, "EU Table 160")
# yttrium, S&P Global 2025 world split
setrows("y:sensors", BEA, [("BEA", "336320", 1, "WRITER", "WRITER", "O2 and NOx sensors: motor vehicle electrical and electronic equipment")], new, "writer")
setrows("y:sensors", JP, [("JP", "353102", 1, "WRITER", "WRITER", "自動車部品")], new, "writer")
setrows("y:sensors", ICIO, [("ICIO", "C29", 1, "WRITER", "WRITER", "")], new, "writer")
setrows("y:power_turbines", BEA, [("NAICS", "333611", 1, U, "", "USGS yttrium 'Ceramics' lists 333611")], new, "USGS mapping, Yttrium rows")
setrows("y:power_turbines", JP, [("JP", "291102", 1, M, "", "MIC p. 205: 2911-02 タービン names ガスタービン (aircraft turbines excluded)")], new, "MIC 2020 p. 205")
setrows("y:power_turbines", ICIO, [("ICIO", "C28", 1, "WRITER", "WRITER", "ISIC 2811 engines and turbines")], new, "writer")
setrows("y:aero_engines", BEA, [("NAICS", "336412", 1, U, "", "USGS yttrium 'Ceramics' lists 336412")], new, "USGS mapping, Yttrium rows")
setrows("y:aero_engines", JP, [("JP", "359201", 1, M, "", "MIC p. 220: 3592-011 航空機 names 航空機用発動機")], new, "MIC 2020 p. 220")
setrows("y:aero_engines", ICIO, [("ICIO", "C30", 1, "WRITER", "WRITER", "ISIC 3030 air and spacecraft")], new, "writer")
setrows("y:mlcc", BEA, [("NAICS", "334416", 1, "WRITER", "WRITER", "capacitors (NAICS 334416 -> BEA 33441A)")], new, "writer")
setrows("y:mlcc", JP, [("JP", "329909", 1, M, "", "MIC p. 212: 3299-099 その他の電子部品 names コンデンサ")], new, "MIC 2020 p. 212")
setrows("y:mlcc", ICIO, [("ICIO", "C26", 1, "WRITER", "WRITER", "")], new, "writer")
# samarium
setrows("re:magnets_smco", BEA, [("BEA", "332999", 1, "WRITER", "WRITER", "the magnet maker, as NdFeB (RT2-035 is for NdFeB); not chained: no SmCo application split exists")], new, "writer")
setrows("re:magnets_smco", JP, [("JP", "339909", 1, M, "", "MIC p. 215: 永久磁石 in 3399-099; not chained")], new, "MIC 2020 p. 215")
setrows("re:magnets_smco", ICIO, [("ICIO", "C25", 1, "EU_T162", "", "EU Table 162: magnets C25 (C2599); not chained")], new, "EU Table 162")
setrows("sm:med_optical", BEA, [("BEA", "333314", 1, "WRITER", "WRITER", "optical instruments")], new, "writer")
setrows("sm:med_optical", JP, [("JP", "311501", 1, "WRITER", "WRITER", "光学機械・レンズ")], new, "writer")
setrows("sm:med_optical", ICIO, [("ICIO", "C26", 1, "EU_T162", "", "EU Table 162: medical and optical C26 (C2670)")], new, "EU Table 162")
# gadolinium MRI
setrows("gd:mri", BEA, [("BEA", "325412", 1, "WRITER", "WRITER", "contrast agents: pharmaceutical preparations")], new, "writer")
setrows("gd:mri", JP, [("JP", "207101", 1, "WRITER", "WRITER", "医薬品")], new, "writer")
setrows("gd:mri", ICIO, [("ICIO", "C21", 1, "EU_T157", "", "EU Table 157: MRI C21 (C2100)")], new, "EU Table 157")
# erbium and Ho/Lu/Tm/Yb optical glass (fibre amplifiers, laser dopants)
setrows("ree:optical_glass", BEA, [("BEA", "327200", 0.5, "WRITER", "WRITER;EQUAL_WEIGHT", "glass"),
                                   ("NAICS", "335921", 0.5, U, "BY_ANALOGY;EQUAL_WEIGHT", "doped fibre: USGS yttrium 'Glass' -> 335921 (by analogy: a yttrium row used for Er, Ho, Tm, Lu, Yb)")], new, "writer; USGS Yttrium Glass row")
setrows("ree:optical_glass", JP, [("JP", "251109", 0.5, "WRITER", "WRITER;EQUAL_WEIGHT", "その他のガラス製品"),
                                  ("JP", "272102", 0.5, "WRITER", "WRITER;EQUAL_WEIGHT", "光ファイバケーブル")], new, "writer")
setrows("ree:optical_glass", ICIO, [("ICIO", "C23", 1, "EU_T155", "", "EU Tables 155 (Er) and 158 (Ho, Lu, Tm, Yb): optical glass C23 (C2310)")], new, "EU Tables 155, 158")
# scandium
setrows("sc:sofc", BEA, [("NAICS", "335999", 1, "WRITER", "WRITER", "fuel cells are in NAICS 335999 (all other electrical equipment)")], new, "writer")
setrows("sc:sofc", JP, [("JP", "339909", 1, "WRITER", "WRITER", "その他の電気機械器具 (fuel cells not named)")], new, "writer")
setrows("sc:sofc", ICIO, [("ICIO", "C27", 1, "EU_T185", "", "EU Table 185: SOFCs C27 (C2790)")], new, "EU Table 185")
setrows("sc:alsc", BEA, [("NAICS", "331318", 1, "WRITER", "WRITER", "aluminium alloys (NAICS 331318 -> BEA 33131B)")], new, "writer")
setrows("sc:alsc", JP, [("JP", "272902", 1, "WRITER", "WRITER", "アルミ圧延製品")], new, "writer")
setrows("sc:alsc", ICIO, [("ICIO", "C25", 1, "EU_T185", "", "EU Table 185: Al-Sc alloys C25 (C2511), as printed")], new, "EU Table 185")
# lutetium's listed uses (EU study p. 617: 'phosphors, PET detectors, glass'): PET detectors as their own category (RT10c)
setrows("lu:pet_detectors", BEA, [("BEA", "334517", 1, "WRITER", "WRITER", "irradiation apparatus (PET scanners)")], new, "writer")
setrows("lu:pet_detectors", JP, [("JP", "311401", 1, "WRITER", "WRITER", "医療用機械器具")], new, "writer")
setrows("lu:pet_detectors", ICIO, [("ICIO", "C26", 1, "WRITER", "WRITER", "ISIC 2660 irradiation, electromedical equipment")], new, "writer")
# HF to semiconductors (central share 0: no record; a range only)
setrows("hf:semis", BEA, eq(usgs("Fluorspar", "Electronics"), U, "", "USGS fluorspar 'Electronics' -> 334412, 334413"), new, "USGS mapping, Fluorspar rows")
setrows("hf:semis", JP, [("JP", "321101", 0.5, "WRITER", "WRITER;EQUAL_WEIGHT", ""), ("JP", "321102", 0.5, "WRITER", "WRITER;EQUAL_WEIGHT", "")], new, "writer")
setrows("hf:semis", ICIO, [("ICIO", "C26", 1, "WRITER", "WRITER", "")], new, "writer")
# graphite, the rest of Figure 200
setrows("gr:pencils", BEA, [("NAICS", "339940", 1, U, "WRITER", "USGS has no pencils application: 339940 is one of five codes under graphite 'Other'; the pick is the writer's")], new, "USGS mapping, Graphite rows")
setrows("gr:pencils", JP, [("JP", "391904", 1, M, "", "MIC p. 223: 3919-041 筆記具・文具 names 鉛筆 (RT10c fix; RT10b had 391909)")], new, "MIC 2020 p. 223 (3919-04)")
setrows("gr:pencils", ICIO, [("ICIO", "C31T33", 1, "WRITER", "WRITER", "ISIC 3290 other manufacturing")], new, "writer")
setrows("gr:shapes", BEA, eq(usgs("Graphite", "Graphite shapes"), U, "", f"USGS graphite 'Graphite shapes' ({len(usgs('Graphite', 'Graphite shapes'))} codes)"), new, "USGS mapping, Graphite rows")
setrows("gr:shapes", JP, [("JP", "259901", 1, "WRITER", "WRITER", "炭素・黒鉛製品 (the shape maker)")], new, "writer")
setrows("gr:shapes", ICIO, [("ICIO", "C23", 1, "WRITER", "WRITER", "ISIC 2399 other non-metallic mineral products")], new, "writer")
# Roskill 2019 magnet application categories (EU CRM 2020 Figure 325)
for eu, b, j, i, note in (
        ("mag:eps", [("BEA", "3363A0", 1)], [("JP", "353102", 1)], [("ICIO", "C29", 1)], "electric power steering"),
        ("mag:ebikes", [("BEA", "336991", 1)], [("JP", "359901", 1)], [("ICIO", "C30", 1)], "e-bikes"),
        ("mag:trains", [("BEA", "336500", 1)], [("JP", "359101", 1)], [("ICIO", "C30", 1)], "trains"),
        ("mag:other_ce", [("BEA", "334111", 1 / 3), ("BEA", "334210", 1 / 3), ("BEA", "334220", 1 / 3)],
                          [("JP", "342101", 1 / 3), ("JP", "341102", 1 / 3), ("JP", "341201", 1 / 3)], [("ICIO", "C26", 1)], "other consumer electronics"),
        ("mag:aircon", [("BEA", "333415", 1)], [("JP", "332101", 0.5), ("JP", "291401", 0.5)], [("ICIO", "C27", 0.5), ("ICIO", "C28", 0.5)], "air conditioning"),
        ("mag:acoustic", [("BEA", "334300", 1)], [("JP", "341202", 1)], [("ICIO", "C26", 1)], "acoustic transducers"),
        ("mag:hdd", [("BEA", "334112", 1)], [("JP", "342103", 1)], [("ICIO", "C26", 1)], "hard disk drives"),
        ("mag:robotics", [("BEA", "33329A", 1)], [("JP", "301903", 1)], [("ICIO", "C28", 1)], "robotics")):
    for table, lst in ((BEA, b), (JP, j), (ICIO, i)):
        setrows(eu, table, [(ct, c, w, "WRITER", "WRITER" + (";EQUAL_WEIGHT" if len(lst) > 1 else ""), note if k == 0 else "") for k, (ct, c, w) in enumerate(lst)], new, "writer")

with open(B / "in" / "concordance.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=HDR, lineterminator="\n"); w.writeheader(); w.writerows(rows)
with open(B / "in" / "concordance_changes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["end_use", "table", "before", "after", "source", "reason"]); w.writerows(changes)
print(len(rows), "concordance rows;", len(changes), "changes")
