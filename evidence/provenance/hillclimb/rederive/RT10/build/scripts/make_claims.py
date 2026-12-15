"""Writes docs/hillclimb/rederive/RT10/claims.csv (RT10-001 ...): the published end-use shares (one claim per category), the
'no split published' findings, one concordance-source claim, and one computed claim per input x country from build/out/coverage.csv.
Run from the repo root after rt10_concordance.py: .venv-uv/bin/python -I docs/hillclimb/rederive/RT10/build/scripts/make_claims.py"""
import csv
from pathlib import Path

R = Path(__file__).resolve().parents[2]  # docs/hillclimb/rederive/RT10
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]
SRC = {
    "MCS22RE": ("USGS Mineral Commodity Summaries 2022: Rare Earths", "https://pubs.usgs.gov/periodicals/mcs2022/mcs2022-rare-earths.pdf", "2022-01", "C-8f5f92053595377b", "official statistics", "official"),
    "MCS26RE": ("USGS Mineral Commodity Summaries 2026: Rare Earths", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-rare-earths.pdf", "2026-01", "C-95431c9bfa536488", "official statistics", "official"),
    "EU20": ("European Commission, Study on the EU's list of Critical Raw Materials (2020), Factsheets (Final)", "https://ec.europa.eu/docsroom/documents/42883/attachments/2/translations/en/renditions/native", "2020-09", "C-950651ebf05bc369", "official study (EC contractor; SCRREEN data)", "official"),
    "IEAES": ("IEA, Rare earth elements: pathways to secure and diversified supply chains, executive summary (web page)", "https://www.iea.org/reports/rare-earth-elements/executive-summary", "2026", "C-f79d1217305c1d1a", "intergovernmental agency report", "official"),
    "IEA": ("IEA, Rare earth elements: pathways to secure and diversified supply chains (report PDF)", "https://iea.blob.core.windows.net/assets/88d2b060-4c5b-46cc-8727-c60576cb937d/RareearthelementsPathwaystosecureanddiversifiedsupplychains.pdf", "2026", "C-d457f5f6fa7de201", "intergovernmental agency report", "official"),
    "JOGMEC": ("JOGMEC (金属企画部調査課), 鉱物資源マテリアルフロー ーレアアース、グラファイトー (June 2023; JEITA seminar copy)", "https://home.jeita.or.jp/mineral/seminar/files/JOGMEC_%E9%89%B1%E7%89%A9%E8%B3%87%E6%BA%90%E3%83%9E%E3%83%86%E3%83%AA%E3%82%A2%E3%83%AB%E3%83%95%E3%83%AD%E3%83%BC.pdf", "2023-06", "C-657444c95c088991", "government agency presentation", "official"),
    "DOE": ("US Department of Energy, Rare Earth Permanent Magnets: Supply Chain Deep Dive Assessment (Feb 2022)", "https://www.energy.gov/sites/default/files/2022-02/Neodymium%20Magnets%20Supply%20Chain%20Report%20-%20Final.pdf", "2022-02-24", "C-30109d34bc8fbeb2", "government report (national-laboratory estimates)", "official"),
    "MCS25GA": ("USGS Mineral Commodity Summaries 2025: Gallium", "https://pubs.usgs.gov/periodicals/mcs2025/mcs2025-gallium.pdf", "2025-01", "C-4bb301842b81bef7", "official statistics", "official"),
    "MCS26IN": ("USGS Mineral Commodity Summaries 2026: Indium", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-indium.pdf", "2026-01", "C-6e73073650cf0da1", "official statistics", "official"),
    "MCS26HE": ("USGS Mineral Commodity Summaries 2026: Helium", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-helium.pdf", "2026-01", "C-3be5da179009f95b", "official statistics", "official"),
    "MCS26Y": ("USGS Mineral Commodity Summaries 2026: Yttrium", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-yttrium.pdf", "2026-01", "C-5e8609d26f47aaed", "official statistics", "official"),
    "MCS26DI": ("USGS Mineral Commodity Summaries 2026: Diamond (Industrial)", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-diamond.pdf", "2026-01", "C-a1a5d9295138a742", "official statistics", "official"),
    "MCS26GR": ("USGS Mineral Commodity Summaries 2026: Graphite (Natural)", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-graphite.pdf", "2026-01", "C-8ba6658dd2e3c93b", "official statistics", "official"),
    "MCS26FS": ("USGS Mineral Commodity Summaries 2026: Fluorspar", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-fluorspar.pdf", "2026-01", "C-e4daafa290df355a", "official statistics", "official"),
}
FIT = ("method.io_spread (D292): 'the split of each input across using industries comes from published end-use data for that "
       "material ... by country where published and otherwise the world split, flagged'. ")
rows = []
def add(cid, src, quantity, item, value, unit, as_of, page, quote, grade, notes, quote_en="", derivation="", low="", high="", depends=""):
    t, url, date, cap, stype, prov = SRC[src]
    rows.append({"claim_id": f"RT10-{cid:03d}", "quantity": quantity, "item": item, "value": value, "low": low, "high": high, "unit": unit,
                 "uncertainty_type": "point" if value != "" else "", "as_of": as_of, "source_title": t, "url": url, "date": date,
                 "page_or_figure": page, "quote": quote, "quote_en": quote_en, "source_type": stype, "provenance": prov, "grade": grade,
                 "derivation": derivation, "depends_on": depends, "verifier_status": "unverified", "verifier_notes": "", "supersedes": "",
                 "notes": FIT + notes, "corpus_sha256": "", "capture_id": cap})

def share_set(start, src, material, geo, as_of, page, cats, grade, basis, quote=None, extra=""):
    """cats: list of (label, share, quote) ; quote None -> use the common quote"""
    for k, (lab, v, q) in enumerate(cats):
        add(start + k, src, f"Share of {geo} use of {material} in end use '{lab}'", f"{material}, {geo}", v, "share", as_of, page,
            q if q else quote, grade, f"It measures the end-use share itself ({basis}). {extra}".strip(),
            derivation="read from the pie chart; the caption is quoted (the figure's values are not in the text layer)" if grade == "C" and not q else "")

# rare earths, US 2021 (MCS 2022)
q = "distribution of rare earths was as follows: catalysts, 74%; ceramics and glass, 10%; metallurgical applications and alloys, 6%; polishing, 4%; and other, 6%."
share_set(1, "MCS22RE", "rare earths", "US", "2021", "Domestic Production and Use", [("catalysts", 0.74, None), ("ceramics and glass", 0.10, None),
          ("metallurgical applications and alloys", 0.06, None), ("polishing", 0.04, None), ("other", 0.06, None)], "A",
          "US domestic consumption of rare-earth compounds and metals, basis not stated (REO content, by USGS practice); it excludes magnets imported inside finished goods", q,
          "Country split for the US (re_compounds, re_metals). The newest MCS (2026) no longer gives shares (RT10-006).")
add(6, "MCS26RE", "Leading US and global end uses of rare earths (no shares given in MCS 2026)", "rare earths, US and world", "", "", "2025",
    "Domestic Production and Use", "The estimated leading domestic end use of rare earths was catalysts, whereas the estimated leading global use was magnets.", "A",
    "Shows the 2025 record gives a ranking, not shares; the 2021 shares (RT10-001 to 005) are the newest US split. Also: 'A significant amount of imported rare earths was embedded in finished goods.'")
# rare earths, world 2019 and EU 2016-18 (EU factsheets figures)
cap386 = "Figure 386: Global end uses and consumption"
share_set(7, "EU20", "rare earths (REO)", "world", "2019", "p. 600, Figure 386 (right pie: 'Global consumption of REO in 2019: 139 551 t')",
          [("magnets", 0.29, None), ("catalysts", 0.21, None), ("polishing", 0.13, None), ("metallurgy", 0.08, None), ("glass", 0.08, None),
           ("batteries", 0.07, None), ("ceramics", 0.04, None), ("phosphors", 0.01, None), ("pigments", 0.004, None), ("others", 0.09, None)], "C",
          "share of world REO tonnes, 2019; sources named Eurostat 2019, EURARE, Roskill 2019", cap386,
          "World split (KR, TW). The left pie (2017, Kingsnorth) gives magnets 30%, metal alloy 19%, catalysts 18%, polishing 13%, glass 6%, ceramics 5%, phosphors 3%, others 6%: beside, not used.")
share_set(17, "EU20", "rare earths (REO)", "EU", "2016-2018", "p. 600, Figure 385 ('EU consumption of REO: 4,734 t')",
          [("automotive catalysts", 0.27, None), ("glass", 0.19, None), ("FCC catalysts", 0.16, None), ("other applications", 0.07, None),
           ("phosphors and pigments", 0.06, None), ("ceramics", 0.06, None), ("metallurgy", 0.06, None), ("batteries", 0.06, None),
           ("magnets", 0.04, None), ("polishing", 0.03, None)], "C", "share of EU REO tonnes, average 2016-2018",
          "Figure 385: EU end uses of REEs and EU consumption, average 2016-2018", "EU split used for NL (no Dutch split found).")
add(27, "IEAES", "Permanent magnets' share of total rare-earth consumption by value (world)", "rare earths, world", 0.95, "share", "2024-2025",
    "Executive summary, para. 2", "accounting for around 95% of total rare earth consumption by value", "B",
    "A value-basis world split (one category): beside the tonnage splits, which put magnets at 29% (RT10-007). Not used in the mapping (one category only); it shows that the basis (value or tonnes) decides the answer.")
add(28, "IEA", "EV motors' share of world demand for magnet rare earths (Nd, Pr, Dy, Tb)", "magnet rare earths, world", 0.09, "share", "2024",
    "Chapter 1, p. 29", "increasing their share of demand from under 1% in 2015 to 9% today", "B", "A single category of the IEA's chart 'Magnet rare earth demand by sector' (the other values are only in the chart). Beside the DOE magnet split (EV 6.1% of NdFeB in 2020, RT10-060).")
# EU Table 151 element columns
T151 = "p. 600-601, Table 151 (Applications of the REE; average 2016-2018)"
rowq = {"Magnets": "Magnets - 32% 97% - 100% - - - 37% - 24% 97%", "Metal": "Metal - - - - - - - 6% 12% 3% 11% -",
        "Batteries": "Batteries - - - - - 7% - 6% 13% 10% 12% -", "Car catalysts": "Car catalysts - - - - - - - 35% 6% - 10% -",
        "Polishing": "Polishing - - - - - - - 11% - 5% 10% -", "Glass": "Glass - - - 74% - 4% 100% 31% 8%",
        "Phosphors": "Phosphors 96% 68% - 26% - 46% - 1% - 2% - -", "Ceramics": "Ceramics - - - - - 35% - 2% 11% 2% 15% -",
        "Others": "Others 4% - 3% - - 8% - - 10% - 10% 3%"}
el = "Columns in the order Eu Tb Gd Er Dy Y (Ho,Tm,Lu,Yb) Ce Nd La Pr Sm; the glass row's La cell prints '10 %' on two lines."
share_set(29, "EU20", "yttrium", "EU", "2016-2018", T151, [("phosphors", 0.46, rowq["Phosphors"]), ("ceramics", 0.35, rowq["Ceramics"]),
          ("others", 0.08, rowq["Others"]), ("batteries", 0.07, rowq["Batteries"]), ("glass", 0.04, rowq["Glass"])], "B", f"share of EU yttrium use (509 t). {el}")
share_set(34, "EU20", "neodymium", "EU", "2016-2018", T151, [("magnets", 0.37, rowq["Magnets"]), ("metal", 0.12, rowq["Metal"]), ("batteries", 0.13, rowq["Batteries"]),
          ("car catalysts", 0.06, rowq["Car catalysts"]), ("glass", 0.08, rowq["Glass"]), ("ceramics", 0.11, rowq["Ceramics"]), ("others", 0.10, rowq["Others"])], "B",
          f"share of EU neodymium use (101 t; the column sums to 97%). {el}", extra="The EU makes few magnets, so this is not a world split.")
share_set(41, "EU20", "praseodymium", "EU", "2016-2018", T151, [("magnets", 0.24, rowq["Magnets"]), ("metal", 0.11, rowq["Metal"]), ("batteries", 0.12, rowq["Batteries"]),
          ("car catalysts", 0.10, rowq["Car catalysts"]), ("polishing", 0.10, rowq["Polishing"]), ("glass", 0.08, rowq["Glass"]), ("ceramics", 0.15, rowq["Ceramics"]),
          ("others", 0.10, rowq["Others"])], "B", f"share of EU praseodymium use (41 t). {el}")
share_set(49, "EU20", "dysprosium", "EU", "2016-2018", T151, [("magnets", 1.00, rowq["Magnets"])], "B", f"share of EU dysprosium use (14 t). {el}")
share_set(50, "EU20", "terbium", "EU", "2016-2018", T151, [("magnets", 0.32, rowq["Magnets"]), ("phosphors", 0.68, rowq["Phosphors"])], "B", f"share of EU terbium use (23 t). {el}")
# JOGMEC Japan element demand
jq = [("ジジム・ネオジム国内需要量 4,200t", "Domestic demand, didymium and neodymium: 4,200 t (use: NdFeB magnets etc.; home appliances, HEVs etc.)", 4200, "didymium and neodymium"),
      ("サマリウム国内需要量 80t", "Domestic demand, samarium: 80 t (SmCo magnets and other)", 80, "samarium"),
      ("ミッシュメタル国内需要量 3,550t", "Domestic demand, mischmetal: 3,550 t (NiMH batteries, HEVs etc.)", 3550, "mischmetal"),
      ("セリウム国内需要量 6,500t", "Domestic demand, cerium: 6,500 t (autocatalyst promoter, glass polishing, UV-cut glass, FCC catalyst, other)", 6500, "cerium"),
      ("ランタン国内需要量 1,370t", "Domestic demand, lanthanum: 1,370 t (ferrite magnets, optical lenses, FCC catalyst, ceramic capacitors, phosphors, other)", 1370, "lanthanum"),
      ("イットリウム国内需要量 1,160t", "Domestic demand, yttrium: 1,160 t (red phosphor, optical glass, zirconia stabiliser)", 1160, "yttrium"),
      ("ユウロピウム国内需要量 9t", "Domestic demand, europium: 9 t (phosphors, optical glass)", 9, "europium")]
for k, (q, qe, v, e) in enumerate(jq):
    add(52 + k, "JOGMEC", f"Japan's domestic demand for {e} (rare-earth material flow)", f"rare earths, Japan ({e})", v, "metric_ton", "not stated (deck of June 2023)",
        "slide 5, レアアースのマテリアルフロー", q, "B",
        "Japan's own split of rare-earth use, by element with the uses JOGMEC names; build/in/splits.csv (S_RE_JP) normalises the seven tonnages to shares. "
        "The slide gives no year; JOGMEC gives no demand for Tb, Dy, Pr, Gd ('-').", quote_en=qe)
# DOE NdFeB application split
dq = {"W": [("offshore wind turbines (DOE's label)", 16.9, 0.142, "Offshore wind turbines Yes 16.9 14.2% 139.2 36.0% 273.7 36.3%"),
            ("electric vehicles", 7.3, 0.061, "Electric vehicles Yes 7.3 6.1% 114.1 29.5% 266 35.3%"),
            ("consumer electronics (hard disk drives, cell phones, loudspeakers, other)", 35.1, 0.294, "No 35.1 29.4% 41 10.6% 65.4 8.7%"),
            ("industrial motors", 36.0, 0.302, "Industrial motors No 36.0 30.2% 53.7 13.9% 85.7 11.4%"),
            ("non-drivetrain motors in vehicles", 9.4, 0.079, "No 9.4 7.9% 18.3 4.7% 29.3 3.9%"),
            ("other sintered magnets (power tools, electric bikes)", 6.5, 0.055, "No 6.5 5.5% 9.6 2.5% 15.3 2.0%"),
            ("bonded magnets", 8.0, 0.067, "Bonded magnets No 8.0 6.7% 11.1 2.9% 17.7 2.3%")],
      "US": [("offshore wind turbines (DOE's label)", 0, 0.0, "Offshore wind turbines Yes 0 0.0% 10.1 27.3% 19 27.7%"),
             ("electric vehicles", 1.8, 0.112, "Electric vehicles Yes 1.8 11.2% 10.2 27.6% 23.1 33.7%"),
             ("consumer electronics (hard disk drives, cell phones, loudspeakers, other)", 7.2, 0.447, "No 7.2 44.7% 7.4 20.0% 11.8 17.2%"),
             ("industrial motors", 4.9, 0.304, "Industrial motors No 4.9 30.4% 5.9 15.9% 9.5 13.8%"),
             ("non-drivetrain motors in vehicles", 1.5, 0.093, "No 1.5 9.3% 2.4 6.5% 3.9 5.7%"),
             ("other sintered magnets (power tools, electric bikes)", 0.1, 0.006, "No 0.1 0.6% 0.1 0.3% 0.2 0.3%"),
             ("bonded magnets", 0.6, 0.037, "Bonded magnets No 0.6 3.7% 0.8 2.2% 1.3 1.9%")]}
for (geo, start, tab, tot) in (("W", 59, "Table 9 (global demand), p. 31", "119.2"), ("US", 66, "Table 10 (US demand), p. 32", "16.1")):
    for k, (lab, kt, sh, q) in enumerate(dq[geo]):
        g = "world" if geo == "W" else "US"
        add(start + k, "DOE", f"Share of {g} NdFeB magnet demand in application '{lab}', 2020", f"NdFeB magnets, {g}", sh, "share", "2020", tab, q, "B",
            f"The magnet application split itself (kt of magnet; {g} total {tot} kt). {'World split for JP, NL, KR, TW (no country split found).' if geo == 'W' else 'US country split. US demand is magnets in products made or used in the US as DOE models it; DOE does not say whether imported finished goods are inside.'} "
            "The DOE categories have no separate HVAC/appliance, medical or defence rows (appliances are inside industrial motors or bonded magnets).",
            derivation=f"share as printed in the 2020 column ({kt} kt)")
# gallium
add(73, "MCS25GA", "Share of US gallium consumption in integrated circuits, 2024", "gallium, US", 0.79, "share", "2024", "Domestic Production and Use",
    "ICs accounted for 79% of domestic gallium consumption", "A", "US split one year earlier than RT2-016/017 (2025: 73% and 26%): beside, for the range.")
add(74, "MCS25GA", "Share of US gallium consumption in optoelectronic devices, 2024", "gallium, US", 0.20, "share", "2024", "Domestic Production and Use",
    "devices accounted for 20%, and research and development accounted for 1%", "A", "Beside RT2-017 (26% in 2025).")
add(75, "MCS25GA", "Share of US gallium consumption in research and development, 2024", "gallium, US", 0.01, "share", "2024", "Domestic Production and Use",
    "devices accounted for 20%, and research and development accounted for 1%", "A", "Beside; the 2025 split leaves 1% unstated (S_GA_US2025 'other').")
q = "estimated that 70% of gallium consumption has been for Integrated Circuits (ICs), 25%"
share_set(76, "EU20", "gallium", "EU", "2012-2016", "p. 225, section 10.3.2", [("integrated circuits", 0.70, q),
          ("lighting (mostly LED)", 0.25, q), ("CIGS photovoltaics", 0.05, "around 5% in the Copper-Indium-")], "B", "share of EU gallium consumption")
share_set(79, "EU20", "gallium", "world", "about 2018 (USGS 2019 data)", "p. 225, Figure 136 (right pie)",
          [("integrated circuits, FETs", 0.50, None), ("lighting", 0.38, None), ("CIGS solar cells", 0.04, None), ("magnets", 0.03, None),
           ("other", 0.03, None), ("other SC/SI", 0.02, None)], "C", "share of global gallium use; the chart cites USGS 2019",
          "and global end uses of gallium (right) (data source: USGS, 2019)", "World split for JP, KR, TW.")
# germanium
share_set(85, "EU20", "germanium", "EU", "2012-2016", "p. 242, section 'Uses and end-uses of germanium in the EU'",
          [("fibre optics", 0.40, "Fibre-optics (40% of share)"), ("infrared optics", 0.47, "Infrared optics (47% of share)"),
           ("solar cells", 0.13, "Solar cells (13% of end use share)")], "B", "share of EU germanium use; the EU uses none in PET catalysts or electronics")
q = "fibre optics 24%, infrared optic 23 %, polymer catalysts 31 %, solar cells 12 %, others 10 %"
share_set(88, "EU20", "germanium", "world", "2016", "p. 242 (Asian Metal, via Buchholz 2019)", [("fibre optics", 0.24, q), ("infrared optics", 0.23, q),
          ("polymer catalysts", 0.31, q), ("solar cells", 0.12, q), ("others", 0.10, q)], "B", "share of global germanium use, 2016 (a commercial source relayed by the EC study)",
          extra="World split for US, JP, KR, TW (USGS gives no US shares).")
add(93, "MCS26IN", "US end-use data for indium (none published)", "indium, US", "", "", "2025", "Domestic Production and Use",
    "There were no readily available recycling or end-use data available for indium.", "A", "Records that no US indium split exists; the EU split (RT10-099 to 105) is used, flagged EU_AS_WORLD.")
# antimony EU
share_set(94, "EU20", "antimony", "EU", "2012-2016", "p. 12, Figure 11 and text", [("flame retardants", 0.43, "Approximately 43% of antimony (in the form of antimony trioxide, or ATO) is used in the"),
          ("lead-acid batteries", 0.32, "accounting for about 32% of global antimony"), ("lead alloys", 0.14, "The production of lead alloys accounts for about 14% of the global antimony use."),
          ("plastics (catalysts and stabilisers)", 0.06, "About 6% of antimony, in the form of antimony trioxide (ATO), is used as a catalyst in the"),
          ("glass and ceramics", 0.05, "This use accounts for about 5% of the global antinomy")], "B",
          "share of EU antimony use (649 t); Figure 11 labels the split 'EU end uses', while the text calls three of the shares global: the same numbers")
# indium EU (figure)
share_set(99, "EU20", "indium", "EU", "2012-2016", "p. 276, Figure 161 ('Estimated EU consumption: 64 tonnes')",
          [("flat panel displays", 0.60, None), ("solders", 0.11, None), ("PV cells", 0.09, None), ("thermal interface material", 0.07, None),
           ("batteries", 0.06, None), ("alloys/compounds", 0.04, None), ("semiconductors and LEDs", 0.03, None)], "C", "share of EU indium use",
          "Figure 161: EU end uses of indium (SCRREEN, 2019). Average figures for 2012-")
add(106, "EU20", "Share of world indium use in ITO (flat-panel displays), 2013", "indium, world", 0.56, "share", "2013", "p. 275",
    "accounted for 56% of the global indium use in 2013", "B", "A one-category world figure: not a full split, so the EU split is used abroad (flagged).")
share_set(107, "EU20", "fluorspar", "EU", "2012-2016", "p. 208, Figure 127 ('EU consumption: 755 kt')",
          [("steel and iron making", 0.36, None), ("refrigeration and air conditioning", 0.18, None), ("aluminium making and other metallurgy", 0.15, None),
           ("solid fluoropolymers", 0.11, None), ("fluorochemicals", 0.10, None), ("UF6 in nuclear fuel", 0.06, None), ("HF in alkylation", 0.03, None)], "C",
          "share of EU fluorspar use (CaF2); the chart's shares sum to 99%", "Figure 127: EU end uses of fluorspar (SCRREEN, 2019). Average figures for",
          "Used for fluorspar (all countries, flagged) and, without steel, as the writer's HF proxy.")
# graphite
share_set(114, "EU20", "natural graphite", "EU", "2016", "p. 348-349, text before Figure 201",
          [("refractories", 0.54, "in the total material use (54%). Other applications include batteries (6%), friction products"),
           ("batteries", 0.06, "in the total material use (54%). Other applications include batteries (6%), friction products"),
           ("friction products", 0.08, "(8%), lubricants (5%), and other miscellaneous."), ("lubricants", 0.05, "(8%), lubricants (5%), and other miscellaneous.")],
          "B", "share of EU natural-graphite use (86 kt)")
share_set(118, "EU20", "natural graphite", "EU", "2016", "p. 349, Figure 201", [("miscellaneous", 0.27, "Since it was not possible to assign sectors for the 27% of the EU applications")], "B", "share of EU natural-graphite use the EU could not assign")
q1 = "particular for the manufacture of refractories for steelmaking (54%), applications in"
share_set(119, "EU20", "natural graphite", "world", "2014", "p. 348 (BRGM 2016)", [("refractories for steelmaking", 0.54, q1), ("foundries", 0.15, "foundries (15%), and recarburising in the steel industry (4%). The battery market"),
          ("recarburising", 0.04, "foundries (15%), and recarburising in the steel industry (4%). The battery market"), ("batteries", 0.08, "accounted for 8% of global graphite consumption in 2014")],
          "B", "share of global natural-graphite consumption, 2014 (stale: before the battery growth; USGS MCS 2023 says battery use grew 250% since 2018)",
          extra="World split for US, JP, KR, TW; the rest (19%) is left unallocated (Figure 200 splits it, but the chart's values differ from the text by 1-2 points).")
# tungsten EU
share_set(123, "EU20", "tungsten", "EU", "2012-2016", "p. 781-782", [("tungsten carbides", 0.67, "67% of tungsten consumed in the EU is used for the manufacturing of tungsten carbides."),
          ("tungsten metal (lighting, electronics)", 0.11, "11% of tungsten consumed in the EU is used for the manufacturing of tungsten metal"),
          ("tungsten alloys", 0.03, "3% of tungsten consumed in the EU is used for the manufacturing of tungsten alloys"),
          ("tungsten-containing steels", 0.08, "8% of tungsten consumed in the EU is used for the manufacturing of tungsten containing"),
          ("chemical applications", 0.11, "11% of tungsten consumed in the EU is used for the manufacturing of chemical")], "B", "share of EU tungsten consumption",
          extra="WF6 is inside 'chemical applications' and not separated.")
# neon US (rest)
nq = "Neon was used for, in decreasing quantity of use, lamps (53%), semiconductors (32%),"
add(128, "MCS26HE", "Share of US neon use in plasma displays, 2025", "neon, US", 0.12, "share", "2025", "Domestic Production and Use (rare gases)", "plasma displays (12%), and other (3%).", "A",
    "Completes the US neon split with RT2-022 (semiconductors 32%) and RT2-023 (lamps 53%). Only a US split exists; used abroad flagged US_AS_WORLD.")
add(129, "MCS26HE", "Share of US neon use in other applications, 2025", "neon, US", 0.03, "share", "2025", "Domestic Production and Use (rare gases)", "plasma displays (12%), and other (3%).", "A",
    "Left unallocated.")
add(130, "MCS26Y", "Leading US and global end uses of yttrium (no shares given)", "yttrium, US and world", "", "", "2025", "Domestic Production and Use",
    "The leading domestic and global end uses of yttrium were in ceramics and phosphors.", "A", "No US or world split: the EU split (RT10-029 to 033) is used, flagged EU_AS_WORLD.")
add(131, "MCS26DI", "Major US consuming sectors of industrial diamond (no shares given)", "superhard materials, US", "", "", "2025", "Domestic Production and Use",
    "The major consuming sectors of industrial diamond are computer chip production;", "A",
    "No split: superhard materials take a grade-D judgement range. USGS lists computer chip production; construction; drilling for minerals, natural gas and oil; machinery manufacturing; stone cutting and polishing; transportation.")
add(132, "MCS26GR", "US uses of natural graphite (listed without shares)", "natural graphite, US", "", "", "2025", "Domestic Production and Use",
    "Natural graphite was widely used in batteries, brake linings, lubricants, powdered metals, refractory", "A", "No US split: the world 2014 split is used (flagged WORLD, stale).")
add(133, "MCS26FS", "US uses of fluorspar (listed without shares)", "fluorspar and HF, US", "", "", "2025", "Domestic Production and Use",
    "was by far the leading use for acid-grade fluorspar.", "A", "No US split for fluorspar or HF: the EU fluorspar split is used (flagged), and for HF without steel (writer's proxy).")
add(134, "EU20", "NACE industry the EU study assigns to the magnet application of neodymium", "neodymium magnets, EU concordance", "", "", "2020", "PDF p. 620, Table 160",
    "Magnets C25 - Manufacture of 148,351 C2599 - Manufacture of", "B",
    "A cited concordance row: the EU books magnets to the magnet maker (C25, other fabricated metal products), not to the users of magnets. The mapping follows it in the first_user view and spreads the magnet maker's share over the magnet application split in the chained view.")

# computed claims: one per input x country with a split, from build/out/coverage.csv
cov = list(csv.DictReader(open(R / "build/out/coverage.csv", encoding="utf-8")))
raw = (R / "build/out/coverage.csv").read_text(encoding="utf-8").splitlines()
n = 135
for line, c in zip(raw[1:], cov):
    if not c["split_id"]:
        continue
    rows.append({"claim_id": f"RT10-{n:03d}", "quantity": f"Share of the {c['input_id']} end-use split for {c['country']} that the concordance assigns to named {c['table']} industries",
                 "item": f"{c['input_id']}, {c['country']}", "value": c["allocated"], "low": "", "high": "", "unit": "share", "uncertainty_type": "point",
                 "as_of": "2026-11-16", "source_title": "RT10 end-use concordance (computed)", "url": "local:docs/hillclimb/rederive/RT10/build/out/coverage.csv",
                 "date": "2026-11-16", "page_or_figure": f"coverage.csv: input {c['input_id']}, country {c['country']}; column allocated",
                 "quote": line, "quote_en": "", "source_type": "computed", "provenance": "independent", "grade": "C",
                 "derivation": (f"rt10_concordance.py: split {c['split_id']} ({c['basis_flag']}) x build/in/concordance.csv weights for table {c['table']}; "
                                f"allocated = split total {c['split_total']} - unallocated {c['unallocated']}; of it {c['allocated_by_cited_concordance']} by a cited concordance "
                                f"(USGS NAICS mapping or EU NACE tables) and {c['allocated_by_writer_reading']} by the writer's reading. Industry rows: build/out/industry_shares.csv."),
                 # depends_on lists only RT10 ids; RT2's verified claims (RT2-016 to 023) are not yet in the evidence table, so they are named in notes
                 "depends_on": ";".join(sorted({e for r in csv.DictReader(open(R / "build/in/splits.csv", encoding="utf-8")) if r["split_id"] == c["split_id"] for e in r["evidence_id"].split(";") if e.startswith("RT10-")})),
                 "verifier_status": "unverified", "verifier_notes": "", "supersedes": "",
                 "notes": FIT + f"The industry split this computes is the plan's input-to-industry split for {c['input_id']} in {c['country']} (basis {c['basis_flag']}). "
                          + (("Rests on RT2's verified claims " + ";".join(sorted({e for r in csv.DictReader(open(R / "build/in/splits.csv", encoding="utf-8")) if r["split_id"] == c["split_id"] for e in r["evidence_id"].split(";") if e.startswith("RT2-")})) + " (not yet ingested). ") if c["split_id"] in ("S_GA_US2025", "S_SB_US2025", "S_W_US2025", "S_NE_US2025") else "") + "C because the industry assignment is partly the writer's reading and equal weights are used where a source lists several industries without weights.",
                 "corpus_sha256": "", "capture_id": ""})
    n += 1
with open(R / "claims.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(len(rows), "claims")
