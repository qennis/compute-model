"""Write docs/hillclimb/rederive/RT2b/claims.csv from the captures and the outputs of rt2b_mapping.py.
Usage: python -I make_claims.py <build dir> <claims.csv>

Computed claims cite a file under build/out (url 'local:...'); the quote is that file's line; the derivation names the table's capture.
"""
import csv, sys
from pathlib import Path
import pandas as pd

BUILD, DEST = Path(sys.argv[1]), Path(sys.argv[2])
LOCAL = "local:docs/hillclimb/rederive/RT2b/build/out/"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date", "page_or_figure",
        "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status", "verifier_notes", "supersedes",
        "notes", "corpus_sha256", "capture_id"]
rows = []


def add(**k):
    r = {c: "" for c in COLS}
    r.update(k)
    r["claim_id"] = f"RT2b-{len(rows) + 1:03d}"
    r["verifier_status"] = "unverified"
    r.setdefault("uncertainty_type", "point")
    if not r["uncertainty_type"]:
        r["uncertainty_type"] = "point"
    rows.append(r)


def line(path, pred):
    """the first raw line of a csv file whose parsed row satisfies pred."""
    with open(path, newline="") as fh:
        raw = fh.read().splitlines()
    for ln in raw[1:]:
        rec = next(csv.reader([ln]))
        if pred(rec):
            return ln
    raise SystemExit(f"no line in {path}")


ICIO = ("OECD Inter-Country Input-Output tables, 2023 edition, small format, 2016-2020 file (zip capture C-35e3135d4832cf5c, "
        "https://stats.oecd.org/wbos/fileview2.aspx?IDFile=d1ab2315-298c-4e93-9a81-c6f2273139fe), USD mn at current prices")
BEA = ("BEA 2017 benchmark detail supply-use tables (402 industries) as redistributed by US EPA flowsa (use table capture C-22d497e3957a9afa, supply table "
       "capture C-63fad0b641701a8b); BEA's own files are on apps.bea.gov, whose robots.txt disallows the host")
JP = ("Japan, Ministry of Internal Affairs and Communications, 2020 Input-Output Tables, transactions table at producers' prices, basic classification "
      "(https://www.soumu.go.jp/main_content/000954300.xlsx, capture C-3a1a2e33b8d59f88), JPY mn; re-estimated release of 11 Jul 2025")
JPK = ("Japan, MIC, 2020 Input-Output Tables, attached table: fixed capital matrix, public + private, basic classification x integrated medium classification "
       "(https://www.soumu.go.jp/main_content/000990934.xlsx, capture C-682bae179184bd71), JPY mn")
ACES = ("US Census Bureau, 2017 Annual Capital Expenditures Survey, Table 7a (https://www2.census.gov/programs-surveys/aces/tables/2017/table7a.xlsx, "
        "capture C-db24f3e126fc1370), USD mn, companies with employees, new and used equipment")
SCRIPT = "Computed by rt2b_mapping.py (docs/hillclimb/rederive/RT2b/build/scripts/)."
CNAME = {"US": "United States", "JP": "Japan", "NL": "Netherlands", "KR": "Korea", "TW": "Chinese Taipei (Taiwan)"}

# ------------------------------------------------------------------ A. quoted from captured sources
add(quantity="Reference year of the latest capital-flow table (investment by using industry) that BEA publishes", item="BEA capital-flow table", value="1997", unit="year",
    as_of="2026-11", source_title="US Bureau of Economic Analysis, Capital Flow Data (web page)", url="https://www.bea.gov/industry/capital-flow-data", date="2026-11-16",
    page_or_figure="Data files, first item", quote="Contains data on the distribution of new structures, equipment, and software from the 1997 capital flow table",
    source_type="official statistics (agency web page)", provenance="official", grade="A", capture_id="C-4cdef3c00d8d40b8",
    notes="method.capital_goods names 'the BEA capital-flow table (US)'. The newest one is for 1997 (22 years before the reference year 2019), and its file "
          "(apps.bea.gov/industry/xls/flow1997.xls) is on a host whose robots.txt disallows fetching: not fetched. See READING, needs unblock.")
add(quantity="Reference year of Japan's input-output table that carries a fixed capital matrix (capital good by capital-forming sector)", item="Japan, MIC input-output tables",
    value="2020", unit="year", as_of="2025-02", source_title="総務省 令和2年（2020年）産業連関表 結果の概要 (web page)",
    url="https://www.soumu.go.jp/toukei_toukatsu/data/io/2020/io20_00001.html", date="2025-07-11", page_or_figure="list of tables, last block before the calculation sheets",
    quote="【付帯表】固定資本マトリックス", quote_en="[Attached table] Fixed capital matrix", source_type="official statistics (agency web page)", provenance="official", grade="A",
    capture_id="C-cae3d00c288cb515",
    notes="method.capital_goods: for Japan the allocation of capital goods to purchasing industries can be measured from a national table (the fixed capital matrix of the "
          "2020 tables, basic classification x integrated medium classification), not assumed.")
add(quantity="Number of intermediate-use columns in the CBS StatLine supply and use table by product (84092ENG)", item="Netherlands, CBS supply and use by products of activity",
    value="1", unit="column (total intermediate consumption; no using industry)", as_of="2015-2022",
    source_title="CBS StatLine open data, table 84092ENG, TableInfos", url="https://opendata.cbs.nl/ODataApi/odata/84092ENG/TableInfos", date="2024-06-24",
    page_or_figure="DefaultSelection (the table's topics)", quote="IntermediateConsumption_7", source_type="official statistics (table metadata)", provenance="official", grade="A",
    capture_id="C-d7337624522d705e",
    derivation="The table's topics per product are total supply, domestic output, imports, total use, intermediate consumption (one column), consumption, fixed capital formation, "
               "inventories and exports. There is no product-by-industry cell.",
    notes="method.io_spread 'the national tables ... where they split the product further': the CBS open-data supply-use table reached here cannot split a product across "
          "using industries at all. For the Netherlands the ICIO row split by the US pattern is used on every row, flagged.")
TWU = ("https://ws.dgbas.gov.tw/Download.ashx?u=LzAwMS9VcGxvYWQvNDYzL3JlbGZpbGUvMTEwNzgvMjM0NDQ2LzExMOeUoualremXnOiBr%2bihqOmDqOmWgOWIhumhni5wZGY%3d"
       "&n=MTEw55Si5qWt6Zec6IGv6KGo6YOo6ZaA5YiG6aGeLnBkZg%3d%3d&icon=.pdf")
for q, item, val, unit, quote, en, note in [
    ("Number of industry sectors in Taiwan's 2021 input-output tables", "Taiwan, DGBAS input-output tables 2021 (ROC year 110)", "163", "sectors", "活動性質分為163 個部門",
     "divided by nature of activity into 163 sectors",
     "io_spread: Taiwan's national table has 163 sectors against 45 in the ICIO edition used, so it would split the products further. Its data tables were NOT reached "
     "(data.gov.tw: robots.txt unreadable, evkit refused), so Taiwan's rows use the ICIO row split by the US pattern, flagged."),
    ("Sector of Taiwan's 2021 input-output classification that holds copper-clad laminate and printed circuit boards", "Taiwan, PCB and CCL", "07800", "sector code",
     "銅箔基板、印刷電路板、積體電路", "copper-clad laminate, printed circuit boards, IC [substrates]",
     "io_spread: Taiwan's table names PCB and CCL in a row of their own (07800), which no ICIO row and no BEA row does for CCL. Data not reached."),
    ("Sector of Taiwan's 2021 input-output classification that holds permanent magnets of metal", "Taiwan, magnets", "07590", "sector code",
     "金屬製永久性磁鐵", "permanent magnets of metal",
     "io_spread: in Taiwan's table, too, magnets sit in a residual row (07590, other metal products not elsewhere classified): no national table examined isolates magnets."),
    ("Sector of Taiwan's 2021 input-output classification that holds power transformers and circuit breakers", "Taiwan, transformers and switchgear", "08820", "sector code",
     "電力用變壓器、斷路器", "power transformers, circuit breakers",
     "io_spread and capital_goods: Taiwan's table has a row for power transmission and distribution equipment (08820). Data not reached.")]:
    add(quantity=q, item=item, value=val, unit=unit, as_of="2021", source_title="行政院主計總處, 產業關聯表部門分類 民國110年 (2025-01)", url=TWU, date="2025-01",
        page_or_figure="classification tables", quote=quote, quote_en=en, source_type="official statistics (classification manual)", provenance="official", grade="A",
        capture_id="C-7afcc3053b981878", notes=note)

# ------------------------------------------------------------------ B. computed
vg = pd.read_csv(BUILD / "out/va_go.csv", dtype={"industry": str})
for c2 in CNAME:
    for ind in ["C20", "C24", "C25", "C26", "C27", "C28", "C29"]:
        r = vg[(vg.table == "ICIO2023") & (vg.year == 2019) & (vg.country == c2) & (vg.industry == ind)].iloc[0]
        ln = line(BUILD / "out/va_go.csv", lambda x: x[0] == "ICIO2023" and x[1] == "2019" and x[2] == c2 and x[3] == ind)
        add(quantity=f"Value added to gross output ratio, OECD ICIO industry {ind}, 2019", item=f"{CNAME[c2]}, industry {ind} ({r.industry_name})",
            value=f"{r.va_go_ratio:.6g}", unit="share", as_of="2019", source_title="OECD Inter-Country Input-Output tables, 2023 edition, small format, 2016-2020 file",
            url=LOCAL + "va_go.csv", date="2026-11-16", page_or_figure=f"va_go.csv: table ICIO2023, year 2019, country {c2}, industry {ind}; column va_go_ratio", quote=ln,
            source_type="official statistics (computed)", provenance="official", grade="A",
            derivation=f"va_go_ratio = row VA / row OUT of column {dict(US='USA', JP='JPN', NL='NLD', KR='KOR', TW='TWN')[c2]}_{ind}, member 2019_SML.csv. Source: {ICIO}. {SCRIPT}",
            notes="method.value_added: 'the industry's value-added-to-output ratio from the same table and year', at the D290 reference year 2019 (RT2's claims RT2-036 to RT2-070 "
                  "are the 2020 ratios, now the year beside).")

ck = (BUILD / "out/checks.txt").read_text().splitlines()
for b, nm in [("334413", "semiconductors and related devices"), ("33441A", "other electronic components (printed circuits, capacitors and the like)")]:
    ln = next(x for x in ck if x.startswith(f"BEA 2017 row {b}:"))
    share = ln.split("(")[1].split(")")[0]
    add(quantity=f"Share of the intermediate use of BEA commodity {b} that the table books to wholesale trade industries (42xxxx)", item=f"United States, BEA row {b} ({nm})",
        value=share, unit="share", as_of="2017", source_title="BEA 2017 benchmark detail use table (US EPA flowsa copy)", url=LOCAL + "checks.txt", date="2026-11-16",
        page_or_figure=f"checks.txt, line 'BEA 2017 row {b}'", quote=ln, source_type="official statistics (computed)", provenance="official", grade="A",
        derivation=f"sum of the row's cells in the eleven columns whose code starts with 42 / the row's intermediate use by all 402 industries. Source: {BEA}. {SCRIPT}",
        notes="io_spread, US detail: RT2's verifier ruled that wholesale columns are not users of chips (column 424200 alone 26,156 USD mn). This is the amount removed before "
              "the shares of every input mapped to this row are computed (flag NO_WHOLESALE in the mapping); the remaining use is renormalised.")

mp = pd.read_csv(BUILD / "out/mapping.csv", dtype={"industry": str})
MP = BUILD / "out/mapping.csv"
d = mp[mp.d290_default == 1]
INAME = {"magnets": "permanent magnets (NdFeB, SmCo)", "chips": "integrated circuits", "discretes": "diodes and transistors", "gallium": "gallium metal and oxide",
         "re_compounds": "rare-earth compounds and oxides", "hf": "hydrogen fluoride", "pcb": "printed circuits", "tool_parts": "parts of semiconductor manufacturing machines"}
JP_NAMED = {"chips", "discretes", "pcb", "tool_parts"}
TDESC = {"BEA2017_detail": ("BEA 2017 detail tables (402 industries), all origins", BEA, "2017"),
         "JP2020_basic": ("Japan's 2020 basic table (391 industries), all origins", JP, "2020"),
         "ICIO2023_split_US": ("the OECD ICIO row split by the US detailed pattern (an assumption, flagged)", ICIO + "; the split uses " + BEA, "2019")}


def content_claim(iid, c2, rec, what):
    tbl, src, yr = TDESC[rec.table]
    ln = line(MP, lambda x: x[0] == iid and x[1] == c2 and x[2] == rec.table and x[3] == str(rec.year) and x[4] == rec.origin and x[7] == rec.industry)
    if rec.table == "BEA2017_detail":
        grade = "B"
    elif rec.table == "JP2020_basic":
        grade = "B" if iid in JP_NAMED else "C"
    else:
        grade = "C"
    why = {"B": "Graded B: official tables, but the measure rests on the Leontief assumptions (fixed coefficients; imported inputs as home technology).",
           "C": "Graded C: " + ("the input's row in Japan's table was assigned by hand and does not name the input." if rec.table == "JP2020_basic" else
                                "the split inside the ICIO row is the US pattern carried to this country (D290's flagged assumption), on top of the Leontief assumptions.")}[grade]
    add(quantity=f"Share of the content of {INAME[iid]} in gross output that lies in industry {rec.industry} ({what})",
        item=f"{CNAME[c2]}, {rec.industry_name}; input {iid}; table {rec.table}; rows {rec.rows}; origin {rec.origin}", value=f"{rec.content_share:.6g}", unit="share",
        as_of=yr, source_title=tbl, url=LOCAL + "mapping.csv", date="2026-11-16",
        page_or_figure=f"mapping.csv: input {iid}, country {c2}, table {rec.table}, year {rec.year}, origin {rec.origin}, industry {rec.industry}; column content_share (d290_default = 1)",
        quote=ln, quote_en=("industry name in the line: " + JP_EN.get(rec.industry, "")) if rec.table == "JP2020_basic" else "",
        source_type="official statistics (computed)", provenance="official", grade=grade,
        derivation=f"content_j = (d L)_j X_j, d the row's direct coefficients, L the Leontief inverse of the same table and year, X gross output; content_share = content_j / "
                   f"sum over the country's industries. By value. Flags of the row: {rec['flags']} (legend: build/out/flags.csv). Source: {src}. {SCRIPT} {why}",
        notes="method.io_spread as amended by D290: 'an industry's use of the input' on the one ranking measure, content of gross output (it contains direct use and is never "
              "added to it; it is not a partition, so shares show who carries the input, not a split of a total). Whose supply: " +
              ("the Chinese row's sales outside China" if rec.origin == "CHN" else "all origins as bought by the country's own industries") +
              ". The row is wider than the input unless the table names it; magnitudes are not dollar figures.")


JP_EN = {"321102": "integrated circuits", "321101": "semiconductor devices", "329909": "other electronic components", "329902": "electronic circuits",
         "301701": "semiconductor manufacturing equipment", "272909": "other non-ferrous metal products", "202909": "other inorganic chemical products",
         "271109": "other non-ferrous metal ingots", "339909": "other electrical machinery"}
for iid in INAME:
    for c2 in CNAME:
        g = d[(d.input_id == iid) & (d.country == c2)].sort_values("content_share", ascending=False)
        content_claim(iid, c2, g.iloc[0], "the industry with the largest content")
for c2 in ("NL", "KR", "TW"):
    g = d[(d.input_id == "magnets") & (d.country == c2) & (d.industry == "C29")]
    content_claim("magnets", c2, g.iloc[0], "motor vehicles")

ph = pd.read_csv(BUILD / "out/us_pattern.csv")
for iid, r, k, what in [("chips", "C26", "C26", "integrated circuits within the electronics row, as used by the electronics industry"),
                        ("chips", "C26", "C29", "integrated circuits within the electronics row, as used by the motor-vehicle industry"),
                        ("magnets", "C25", "C29", "BEA row 332999 within fabricated metal products, as used by the motor-vehicle industry"),
                        ("magnets", "C25", "F", "BEA row 332999 within fabricated metal products, as used by construction"),
                        ("gallium", "C24", "C26", "non-ferrous smelting rows within basic metals, as used by the electronics industry"),
                        ("transformers", "C27", "D", "transformers within electrical equipment, as used by electricity and gas supply")]:
    rec = ph[(ph.input_id == iid) & (ph.icio_row == r) & (ph.icio_industry == k)].iloc[0]
    ln = line(BUILD / "out/us_pattern.csv", lambda x: x[0] == iid and x[1] == r and x[2] == k)
    add(quantity=f"US detailed pattern: share of ICIO row {r} used by ICIO industry {k} that is the BEA detail row(s) of the input ({what})",
        item=f"United States; input {iid}; BEA rows {rec.bea_rows}; ICIO row {r}; using industry {k}", value=f"{rec.phi:.6g}", unit="share", as_of="2017",
        source_title="BEA 2017 benchmark detail use table (US EPA flowsa copy)", url=LOCAL + "us_pattern.csv", date="2026-11-16",
        page_or_figure=f"us_pattern.csv: input {iid}, icio_row {r}, icio_industry {k}; column phi", quote=ln, source_type="official statistics (computed)", provenance="official",
        grade="A", derivation=f"phi = use of the input's BEA row(s) by the BEA industries of ICIO industry {k} / use of all BEA commodities of ICIO row {r} by the same industries "
                              f"(BEA codes to ICIO by NAICS prefix, table BEA_ICIO_PREFIX in the script; wholesale columns excluded from rows 334413 and 33441A). Source: {BEA}. {SCRIPT}",
        notes="method.io_spread (D290): 'otherwise the ICIO row is split by the US detailed pattern, flagged as an assumption in the row'. This is the measured US factor; "
              "carried to JP (two inputs), NL, KR and TW it is the assumption (flag US_PATTERN). Graded A as a US number; the mapping rows that use it abroad are graded C.")

cg = pd.read_csv(BUILD / "out/capital_goods.csv", dtype={"purchasing_sector": str})
CG = BUILD / "out/capital_goods.csv"
for typ_cap, sec, what in [("transformers", "22", "utilities"), ("transformers", "21", "mining"), ("transformers", "51", "information (telecommunications, data processing and hosting)"),
                           ("tools", "321, 327, 33", "durable-goods manufacturing"), ("tools", "31, 322-326", "nondurable-goods manufacturing")]:
    rec = cg[(cg.cap_id == typ_cap) & (cg.country == "US") & (cg.basis == "US Census ACES 2017 table 7a") & (cg.purchasing_sector == sec)].iloc[0]
    typ = rec.unit.split("type: ")[1]
    ln = line(CG, lambda x: x[0] == typ_cap and x[2] == "US" and x[3] == "US Census ACES 2017 table 7a" and x[5] == sec)
    add(quantity=f"Share of US capital expenditure on '{typ}' made by {what} (NAICS {sec})", item=f"United States, equipment type {typ}, purchasing sector {sec}",
        value=f"{rec.share:.6g}", unit="share", as_of="2017", source_title="US Census Bureau, 2017 Annual Capital Expenditures Survey, Table 7a", url=LOCAL + "capital_goods.csv",
        date="2026-11-16", page_or_figure=f"capital_goods.csv: cap_id {typ_cap}, country US, basis ACES, purchasing_sector {sec}; table 7a row NAICS {sec}, column '{typ}'",
        quote=ln, source_type="official statistics (computed)", provenance="official", grade="A",
        derivation=f"{rec.amount:,.0f} USD mn / sum over the 20 sectors read ({'90,554' if typ.startswith('Energy') else '188,947'} USD mn; the table's own total differs by "
                   f"the 'structure and equipment expenditures serving multiple industries' row, left out). Source: {ACES}. {SCRIPT}",
        notes="method.capital_goods: 'allocated to their purchasing industries with the BEA capital-flow table (US)'. That table was not reachable (and is for 1997); this is what "
              "could be done instead: the Census survey's split of an equipment TYPE by investing sector. The type is far wider than the good (it holds turbines, transformers, "
              "switchgear, mining and oil-field machinery together; or all industrial machinery), and every capital good of the type gets the same split. Not the good's own split.")
for cap_id, jr in [("transformers", "3311-021"), ("switchgear", "3311-031"), ("gensets", "3311-011"), ("turbines", "2911-021"), ("cooling", "2914-011"), ("tools", "3017-011")]:
    g = cg[(cg.cap_id == cap_id) & (cg.country == "JP") & cg.basis.str.startswith("Japan (MIC)")].sort_values("share", ascending=False)
    rec = g.iloc[0]
    ln = line(CG, lambda x: x[0] == cap_id and x[2] == "JP" and x[3].startswith("Japan (MIC)") and x[5] == rec.purchasing_sector)
    add(quantity=f"Share of Japan's fixed capital formation in capital good {jr} taken by the sector with the largest purchases ({rec.purchasing_sector})",
        item=f"Japan, capital good {cap_id} ({jr}), capital-forming sector {rec.purchasing_sector} {rec.purchasing_sector_name}", value=f"{rec.share:.6g}", unit="share", as_of="2020",
        source_title="総務省 令和2年（2020年）産業連関表 固定資本マトリックス（公的＋民間）", url=LOCAL + "capital_goods.csv", date="2026-11-16",
        page_or_figure=f"capital_goods.csv: cap_id {cap_id}, country JP, purchasing_sector {rec.purchasing_sector}; matrix row {jr}", quote=ln,
        quote_en="the line's Japanese fields are the sector name and the capital good's name as printed in the matrix", source_type="official statistics (computed)",
        provenance="official", grade="A",
        derivation=f"{rec.amount:,.0f} JPY mn / the row's sum over the leaf capital-forming sectors (equal to the row's total column, see checks.txt). Source: {JPK}. {SCRIPT}",
        notes="method.capital_goods: the allocation of a capital good to its purchasing industries, measured for Japan from the national fixed capital matrix (the good's own "
              "row; 2020, a pandemic year, the only year published). For NL, KR and TW the same shares are offered as a pattern, flagged as an assumption.")
for cap_id, row in [("transformers", "C27"), ("tools", "C28")]:
    for c2 in CNAME:
        rec = cg[(cg.cap_id == cap_id) & (cg.country == c2) & cg.basis.str.contains("origin CHN") & (cg.year == 2019)].iloc[0]
        ln = line(CG, lambda x: x[0] == cap_id and x[2] == c2 and "origin CHN" in x[3] and x[11] == "2019")
        add(quantity=f"{CNAME[c2]}'s gross fixed capital formation in goods of the Chinese ICIO row {row}, 2019", item=f"{CNAME[c2]}; ICIO row {row} of China; GFCF column",
            value=f"{rec.amount:.6g}", unit="USD mn", as_of="2019", source_title="OECD Inter-Country Input-Output tables, 2023 edition, small format, 2016-2020 file",
            url=LOCAL + "capital_goods.csv", date="2026-11-16",
            page_or_figure=f"capital_goods.csv: cap_id {cap_id}, country {c2}, basis ICIO row {row} origin CHN, year 2019; column amount (share = GFCF / all the row's sales to the country)",
            quote=ln, source_type="official statistics (computed)", provenance="official", grade="A",
            derivation=f"cell (CHN_{row}, {dict(US='USA', JP='JPN', NL='NLD', KR='KOR', TW='TWN')[c2]}_GFCF) of member 2019_SML.csv. Source: {ICIO}. {SCRIPT}",
            notes="method.capital_goods: 'the ICIO gross fixed capital formation columns'. The column is one per country: it says how much of the row is investment, not which "
                  f"industry invests. The row ({'electrical equipment' if row == 'C27' else 'machinery'}) is the whole ICIO row, far wider than the capital good; the same number "
                  "therefore applies to every capital good mapped to the row.")
for cap_id in ["transformers", "switchgear", "hv_cable", "gensets", "turbines", "cooling", "storage_cells", "tools"]:
    rec = cg[(cg.cap_id == cap_id) & (cg.country == "US") & (cg.purchasing_sector == "F02E00")].iloc[0]
    ln = line(CG, lambda x: x[0] == cap_id and x[2] == "US" and x[5] == "F02E00")
    b = rec.basis.split("commodity ")[1].split(",")[0]
    add(quantity=f"US private fixed investment in equipment in BEA commodity {b} ({rec['name']})", item=f"United States, BEA commodity {b}, column F02E00",
        value=f"{rec.amount:.6g}", unit="USD mn", as_of="2017", source_title="BEA 2017 benchmark detail use table (US EPA flowsa copy)", url=LOCAL + "capital_goods.csv",
        date="2026-11-16", page_or_figure=f"capital_goods.csv: cap_id {cap_id}, country US, purchasing_sector F02E00; column amount (share = of domestic use: all uses less exports F04000)",
        quote=ln, source_type="official statistics (computed)", provenance="official", grade="A",
        derivation=f"cell (row {b}, column F02E00) of the use table, purchasers' prices; share column = that cell / (intermediate use + all final uses - exports). Source: {BEA}. {SCRIPT}",
        notes="method.capital_goods, US: the part of the commodity that is equipment investment (RT2's verifier: use F02E00, not the final share, which includes exports). "
              "It gives the amount to allocate, not the purchasing industries.")

with open(DEST, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims;", pd.Series([r["grade"] for r in rows]).value_counts().to_dict())
