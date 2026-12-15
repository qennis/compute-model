"""RT2b mapping: the input-output spread under deviation D290 (plan retaliation_cost.method.io_spread and capital_goods).

Extends RT2's rt2_mapping.py (copied, not edited there). One process, a few minutes:
  nice -n 10 python -I rt2b_mapping.py <RT2b scratch dir> <build dir> <RT3 claims_verified.csv> [icio years, default 2019,2020]

Reads   <build>/scripts/inputs.csv         RT2's 40 inputs with their HS lines (unchanged copy)
        <build>/scripts/jp_rows.csv        input -> row(s) of Japan's 2020 basic table (written by hand from the row names; flagged)
        <build>/scripts/origin_rule.csv    HS chapter -> stage -> which origin row feeds the stock-out step
        <build>/scripts/capital_goods.csv  the capital goods of the plan and their rows in each table
        <scratch>/dl/conc/...              UN and US concordances (RT2's captures)
        <scratch>/dl/icio2023/<year>_SML.csv   OECD ICIO 2023 edition
        <scratch>/dl/bea/...               BEA 2017 detail supply-use tables (US EPA flowsa copy)
        <scratch>/dl/jp/000954300.xlsx     Japan (MIC) 2020 input-output table, basic classification, producers' prices, JPY mn
        <scratch>/dl/jp/000990934.xlsx     Japan 2020 fixed capital matrix (public + private), JPY mn
        <scratch>/dl/aces/table7a.xlsx     US Census ACES 2017, equipment by industry sector and major equipment type, USD mn
Writes  <build>/out/input_rows.csv   input -> table -> row(s), weights, path
        <build>/out/us_pattern.csv   phi: the share of an ICIO row's use by an ICIO industry that is the input's BEA detail row(s) (US, 2017)
        <build>/out/mapping.csv      THE MAPPING: input x country x table x year x origin x industry: content of gross output, its share, VA/GO
        <build>/out/va_go.csv        value added / gross output per industry and table
        <build>/out/origin_rows.csv  per input: stage and the origin row that feeds the stock-out step
        <build>/out/capital_goods.csv  capital goods allocated to purchasing industries
        <build>/out/checks.txt

The one ranking measure (D290): CONTENT OF GROSS OUTPUT. For a product row with direct coefficients d (the row's sales to industry j per
unit of j's output) and the Leontief inverse L of the same table and year, t = d L is the row's product contained in one unit of each
industry's gross output, and content_j = t_j X_j. It contains direct use (it is never added to it). It is not a partition: a part is
counted in the part maker's output and again in the machine maker's. content_share = content_j / sum over the country's industries.

Tables (column `table`)
  BEA2017_detail          US only. BEA's 402-industry tables; all origins (no import matrix was reachable). Measured.
  JP2020_basic            Japan only. MIC's basic table (rows 7-digit, columns 6-digit); all origins (competitive-import table). Measured;
                          the input -> row assignment is by hand (jp_rows.csv).
  ICIO2023_split_US       all five countries. The ICIO row's use by each industry multiplied by phi (the US detailed pattern): AN ASSUMPTION
                          on every such row (column `assumption`). For the US it is a consistency check against BEA2017_detail.
  ICIO2023_row            the ICIO row unsplit (RT2's measure at 45 industries), kept beside so the effect of the split can be seen.
Origins (ICIO tables only)
  CHN   the Chinese row, its sales outside China (finished Chinese part)
  ALL   the row from every origin (the country's own row included) as bought by the industries of the country itself (raw material
        processed at home); the home rows carry it on to other industries through L. (RT2's ALL also counted users abroad.)
`d290_default` = 1 marks, per input and country, the one table and origin the D290 rule points to: US -> BEA2017_detail; JP -> JP2020_basic
where a row was assigned, else the ICIO split; NL, KR, TW -> ICIO2023_split_US; origin by origin_rule.csv. Year 2019 is the reference for
ICIO (2020 beside); BEA is 2017 and Japan's table 2020 (the only benchmark years).
No pricing, no ranking by cost, no threshold.
"""
import csv, sys, re
from collections import defaultdict
from pathlib import Path
import numpy as np
np.seterr(all='ignore')
import pandas as pd

BASE, BUILD, RT3 = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
YEARS = [int(y) for y in (sys.argv[4].split(",") if len(sys.argv) > 4 else ["2019", "2020"])]
sys.path.insert(0, str(BUILD / "scripts"))
import xlsx_min  # noqa: E402

OUT = BUILD / "out"
OUT.mkdir(exist_ok=True)
COUNTRIES = {"US": "USA", "JP": "JPN", "NL": "NLD", "KR": "KOR", "TW": "TWN"}
checks = []

ICIO_NAMES = {
    "A01_02": "Agriculture, hunting, forestry", "A03": "Fishing and aquaculture", "B05_06": "Mining and quarrying, energy producing products",
    "B07_08": "Mining and quarrying, non-energy producing products", "B09": "Mining support service activities",
    "C10T12": "Food products, beverages and tobacco", "C13T15": "Textiles, textile products, leather and footwear",
    "C16": "Wood and products of wood and cork", "C17_18": "Paper products and printing", "C19": "Coke and refined petroleum products",
    "C20": "Chemical and chemical products", "C21": "Pharmaceuticals, medicinal chemical and botanical products",
    "C22": "Rubber and plastics products", "C23": "Other non-metallic mineral products", "C24": "Basic metals",
    "C25": "Fabricated metal products", "C26": "Computer, electronic and optical equipment", "C27": "Electrical equipment",
    "C28": "Machinery and equipment, nec", "C29": "Motor vehicles, trailers and semi-trailers", "C30": "Other transport equipment",
    "C31T33": "Manufacturing nec; repair and installation of machinery and equipment",
    "D": "Electricity, gas, steam and air conditioning supply", "E": "Water supply; sewerage, waste management and remediation activities",
    "F": "Construction", "G": "Wholesale and retail trade; repair of motor vehicles", "H49": "Land transport and transport via pipelines",
    "H50": "Water transport", "H51": "Air transport", "H52": "Warehousing and support activities for transportation",
    "H53": "Postal and courier activities", "I": "Accommodation and food service activities", "J58T60": "Publishing, audiovisual and broadcasting activities",
    "J61": "Telecommunications", "J62_63": "IT and other information services", "K": "Financial and insurance activities",
    "L": "Real estate activities", "M": "Professional, scientific and technical activities", "N": "Administrative and support services",
    "O": "Public administration and defence; compulsory social security", "P": "Education", "Q": "Human health and social work activities",
    "R": "Arts, entertainment and recreation", "S": "Other service activities", "T": "Activities of households as employers",
}


def isic_to_icio(isic4: str) -> str:
    d = int(isic4[:2])
    for lo, hi, code in [(1, 2, "A01_02"), (3, 3, "A03"), (5, 6, "B05_06"), (7, 8, "B07_08"), (9, 9, "B09"), (10, 12, "C10T12"),
                         (13, 15, "C13T15"), (16, 16, "C16"), (17, 18, "C17_18"), (19, 19, "C19"), (20, 20, "C20"), (21, 21, "C21"),
                         (22, 22, "C22"), (23, 23, "C23"), (24, 24, "C24"), (25, 25, "C25"), (26, 26, "C26"), (27, 27, "C27"),
                         (28, 28, "C28"), (29, 29, "C29"), (30, 30, "C30"), (31, 33, "C31T33"), (35, 35, "D"), (36, 39, "E"),
                         (41, 43, "F"), (45, 47, "G"), (49, 49, "H49"), (50, 50, "H50"), (51, 51, "H51"), (52, 52, "H52"),
                         (53, 53, "H53"), (55, 56, "I"), (58, 60, "J58T60"), (61, 61, "J61"), (62, 63, "J62_63"), (64, 66, "K"),
                         (68, 68, "L"), (69, 75, "M"), (77, 82, "N"), (84, 84, "O"), (85, 85, "P"), (86, 88, "Q"), (90, 93, "R"),
                         (94, 96, "S"), (97, 98, "T")]:
        if lo <= d <= hi:
            return code
    raise ValueError(isic4)


BEA_ICIO_PREFIX = [  # BEA 2017 detail code (NAICS-based) -> ICIO 2023 industry, by code prefix; first match wins
    ("GSLGE", "P"), ("GSLGH", "Q"), ("GSLGO", "O"), ("S00101", "D"), ("S00201", "D"), ("S00102", "O"), ("S00202", "H49"), ("S00203", "O"),
    ("S00500", "O"), ("S00600", "O"), ("491", "H53"), ("111", "A01_02"), ("112", "A01_02"), ("113", "A01_02"), ("114", "A03"), ("115", "A01_02"),
    ("211", "B05_06"), ("2121", "B05_06"), ("212", "B07_08"), ("213", "B09"), ("2213", "E"), ("22", "D"), ("23", "F"),
    ("311", "C10T12"), ("312", "C10T12"), ("313", "C13T15"), ("314", "C13T15"), ("315", "C13T15"), ("316", "C13T15"), ("321", "C16"),
    ("322", "C17_18"), ("323", "C17_18"), ("324", "C19"), ("3254", "C21"), ("325", "C20"), ("326", "C22"), ("327", "C23"), ("331", "C24"),
    ("332", "C25"), ("334", "C26"), ("335", "C27"), ("333", "C28"), ("3361", "C29"), ("3362", "C29"), ("3363", "C29"), ("336", "C30"),
    ("337", "C31T33"), ("339", "C31T33"), ("42", "G"), ("44", "G"), ("45", "G"), ("4A", "G"), ("4B", "G"), ("481", "H51"), ("483", "H50"),
    ("492", "H53"), ("493", "H52"), ("48", "H49"), ("511", "J58T60"), ("512", "J58T60"), ("515", "J58T60"), ("517", "J61"), ("518", "J62_63"),
    ("519", "J62_63"), ("5415", "J62_63"), ("52", "K"), ("531", "L"), ("532", "N"), ("533", "N"), ("54", "M"), ("55", "M"), ("561", "N"),
    ("562", "E"), ("61", "P"), ("62", "Q"), ("71", "R"), ("72", "I"), ("811", "S"), ("812", "S"), ("813", "S"), ("814", "T")]


def bea_to_icio(code: str):
    for p, c in BEA_ICIO_PREFIX:
        if code.startswith(p):
            return c
    return None


# ---------------------------------------------------------------- inputs and concordances (as RT2)
inputs = list(csv.DictReader(open(BUILD / "scripts" / "inputs.csv")))
hs_cpc = defaultdict(list)
for r in csv.DictReader(open(BASE / "dl/conc/CPC21-HS2017.csv", encoding="utf-8-sig")):
    hs_cpc[r["HS 2017"].strip()].append(r["CPC Ver. 2.1"].strip())
cpc_isic = defaultdict(list)
for r in csv.DictReader(open(BASE / "dl/conc/CPC21-ISIC4.txt", encoding="utf-8-sig")):
    cpc_isic[r["CPC21code"].strip()].append(r["ISIC4code"].strip())
hs_naics = defaultdict(list)
for i, r in enumerate(xlsx_min.rows(str(BASE / "dl/conc/impconcord22.xlsx"))):
    if i == 0 or len(r) < 8 or not re.fullmatch(r"\d{10}", r[0]):
        continue
    hs_naics[r[0][:4] + "." + r[0][4:6]].append(r[7].strip())
naics_bea, bea_name = {}, {}
for r in csv.DictReader(open(BASE / "dl/conc/NAICS_to_BEA_Crosswalk_2017.csv", encoding="utf-8-sig")):
    if len(r["NAICS_2017_Code"].strip()) == 6:
        naics_bea[r["NAICS_2017_Code"].strip()] = r["BEA_2017_Detail_Code"].strip()
    if len(r["NAICS_2012_Code"].strip()) == 6:
        naics_bea.setdefault(r["NAICS_2012_Code"].strip(), r["BEA_2017_Detail_Code"].strip())
for r in csv.DictReader(open(BASE / "dl/conc/USEEIO_Commodity_Meta.csv", encoding="utf-8-sig")):
    m = re.search(r"BEA Code & Name is '([0-9A-Z]+):([^']+)'", r["Description"])
    if m:
        bea_name[m.group(1)] = m.group(2).strip()
jp_rows = {r["input_id"]: [x for x in r["jp_rows"].split(";") if x] for r in csv.DictReader(open(BUILD / "scripts" / "jp_rows.csv"))}
jp_note = {r["input_id"]: r["note"] for r in csv.DictReader(open(BUILD / "scripts" / "jp_rows.csv"))}
rule = {}
for r in csv.DictReader(open(BUILD / "scripts" / "origin_rule.csv")):
    for ch in r["hs_chapters"].split(";"):
        rule[ch] = (r["stage"], r["origin_row"], r["reason"])

# RT3's verified trade values: imports from all partners (UN Comtrade 'World' record, USD, 2024) per HS6 line and country
tv = {}
for r in csv.DictReader(open(RT3)):
    m = re.search(r"HS (\d{6})", r["quantity"])
    v = re.search(r"World record[^:]*: primaryValue ([\d,]+) USD", r["page_or_figure"]) or re.search(r"World record \$\.data\[\d+\] quoted", r["page_or_figure"])
    c = r["item"].split("|")[-1].strip()
    if m and v and c in COUNTRIES and "by value" in r["quantity"]:
        if v.lastindex:
            val = float(v.group(1).replace(",", ""))
        else:
            w = re.search(r"of World ([\d,]+) USD", r["derivation"])
            if not w:
                continue
            val = float(w.group(1).replace(",", ""))
        tv[(m.group(1), c)] = (val, r["claim_id"])
pd.DataFrame([dict(hs6=k[0], country=k[1], imports_all_partners_usd=v[0], rt3_claim=v[1]) for k, v in sorted(tv.items())]).to_csv(OUT / "trade_values.csv", index=False)


def line_weights(hs_list, country):
    """weights of an input's HS6 lines for one country: RT3 import values if every line has one, else equal (a count of lines)."""
    vals = [tv.get((h.replace(".", ""), country)) for h in hs_list]
    if all(v is not None for v in vals) and sum(v[0] for v in vals) > 0:
        t = sum(v[0] for v in vals)
        return [v[0] / t for v in vals], "RT3 import values 2024 (" + ";".join(v[1] for v in vals) + ")"
    return [1.0 / len(hs_list)] * len(hs_list), "count of HS lines (RT3 holds no import value for " + ";".join(h for h, v in zip(hs_list, vals) if v is None) + ")"


BEA_OVERRIDE = {"magnets": {"332999": 1.0}}    # RT2 verification: the ceramic-magnet HTS line (NAICS 327110 > BEA 327100) is not the input
input_rows = []
icio_w, bea_w, w_basis = {}, {}, {}
origin_rows = []
for inp in inputs:
    iid = inp["input_id"]
    hs = inp["hs6"].split(";")
    bw = defaultdict(float)
    icio_path, bea_path = [], []
    hs_us = (inp.get("hs6_us_2022") or inp["hs6"]).split(";")
    for c2 in COUNTRIES:
        lw, basis = line_weights(hs, c2)
        iw = defaultdict(float)
        for h, wh in zip(hs, lw):
            cpcs = hs_cpc.get(h)
            if not cpcs:
                raise SystemExit(f"{iid}: HS {h} not in the UN HS2017-CPC2.1 table")
            for c in cpcs:
                for isic in cpc_isic[c]:
                    iw[isic_to_icio(isic)] += wh / (len(cpcs) * len(cpc_isic[c]))
                    if c2 == "US":
                        icio_path.append(f"HS {h} > CPC {c} > ISIC {isic} > {isic_to_icio(isic)}")
        icio_w[(iid, c2)], w_basis[(iid, c2)] = dict(iw), basis
    lw_us, basis_us = line_weights(hs_us, "US")
    for h, wh in zip(hs_us, lw_us):
        ns = hs_naics.get(h)
        if not ns:
            bea_path.append(f"HS {h}: no HTS10 line in the 2022 Census import concordance")
            continue
        for n in ns:
            b = naics_bea.get(n)
            if b is None:
                bea_path.append(f"HS {h} > NAICS {n}: not in the BEA crosswalk")
                continue
            bw[b] += wh / len(ns)
        bea_path.append(f"HS {h} > NAICS {'/'.join(sorted(set(ns)))} ({len(ns)} HTS10 lines) > BEA {'/'.join(sorted({naics_bea.get(n) or '?' for n in ns}))}")
    tot = sum(bw.values())
    bw = {k: v / tot for k, v in bw.items()}
    if iid in BEA_OVERRIDE:
        bw = dict(BEA_OVERRIDE[iid])
        bea_path.append("OVERRIDE (RT2 verification): NdFeB and SmCo lines only, row 332999; the ceramic-magnet line to 327100 dropped. 332999 is still a mixed bag (other fabricated metal products), not a magnet row")
    bea_w[iid] = bw
    for c2 in COUNTRIES:
        for row, w in sorted(icio_w[(iid, c2)].items()):
            input_rows.append(dict(input_id=iid, country=c2, table="ICIO2023", row=row, weight=round(w, 6), basis="UN concordances HS 2017 > CPC 2.1 > ISIC Rev. 4; HS lines weighted by " + w_basis[(iid, c2)], path=" | ".join(icio_path)))
    for row, w in sorted(bw.items()):
        input_rows.append(dict(input_id=iid, country="US", table="BEA2017_detail", row=row, weight=round(w, 6), basis="US Census import concordance HTS10 > NAICS, EPA crosswalk NAICS > BEA; HS6 lines weighted by " + basis_us + "; HTS10 lines within an HS6 line by count", path=" | ".join(bea_path)))
    iw = icio_w[(iid, "US")]
    for row in jp_rows.get(iid, []):
        input_rows.append(dict(input_id=iid, country="JP", table="JP2020_basic", row=row, weight=round(1.0 / len(jp_rows[iid]), 6), basis="assigned by hand from the row names (no official HS concordance used); equal weights", path=jp_note[iid]))
    chapters = sorted({h[:2] for h in hs})
    stages = {rule[c][0] for c in chapters}
    if len(stages) != 1:
        raise SystemExit(f"{iid}: HS chapters {chapters} fall in two stages")
    st, orow, why = rule[chapters[0]]
    origin_rows.append(dict(input_id=iid, name=inp["name"], hs_chapters=";".join(chapters), stage=st, origin_row=orow,
                            icio_origin_rows=";".join((f"CHN_{r}" if orow == "CHN" else f"ALL_{r} (the row from every origin, as bought by the country's own industries)") for r in sorted(iw)),
                            reason=why))
pd.DataFrame(input_rows).to_csv(OUT / "input_rows.csv", index=False)
pd.DataFrame(origin_rows).to_csv(OUT / "origin_rows.csv", index=False)
ORIGIN = {r["input_id"]: r["origin_row"] for r in origin_rows}

# ---------------------------------------------------------------- BEA 2017 detail
U = pd.read_csv(BASE / "dl/bea/BEA_Detail_Use_SUT_2017_17sch.csv", index_col=0)
V = pd.read_csv(BASE / "dl/bea/BEA_Detail_Supply_2017_17sch.csv", index_col=0)
U.index, U.columns, V.index, V.columns = U.index.astype(str), U.columns.astype(str), V.index.astype(str), V.columns.astype(str)
industries = [c for c in U.columns if c in V.columns and not c.startswith(("T0", "F0", "F1", "M", "TRADE", "TRANS", "Tax", "Sub"))]
industries = industries[:industries.index("T001")] if "T001" in industries else industries
commodities = [r for r in U.index if r in V.index and not r.startswith(("T0", "V0", "VA"))]
commodities = commodities[:commodities.index("T005")] if "T005" in commodities else commodities
Um = U.loc[commodities, industries].fillna(0).to_numpy(dtype=np.float64)
# RT2 verification, binding: the wholesale columns (42xxxx) are not users of semiconductors (column 424200 holds 37% of the row's direct use,
# most likely goods booked to a wholesale industry). They are zeroed in rows 334413 and 33441A before anything is computed, and the rows flagged.
WHOLESALE = [j for j, c in enumerate(industries) if c.startswith("42")]
NO_WHOLESALE_ROWS = ["334413", "33441A"]
for b in NO_WHOLESALE_ROWS:
    i = commodities.index(b)
    checks.append(f"BEA 2017 row {b}: wholesale columns held {Um[i, WHOLESALE].sum():,.0f} of {Um[i].sum():,.0f} USD mn intermediate use "
                  f"({Um[i, WHOLESALE].sum() / Um[i].sum():.4f}); zeroed (largest: {industries[WHOLESALE[int(np.argmax(Um[i, WHOLESALE]))]]} {Um[i, WHOLESALE].max():,.0f})")
    Um[i, WHOLESALE] = 0.0
Vm = V.loc[commodities, industries].fillna(0).to_numpy(dtype=np.float64)
g = U.loc["T018", industries].to_numpy(dtype=np.float64)
va = U.loc["VABAS", industries].to_numpy(dtype=np.float64)
q = Vm.sum(axis=1)
Bm = Um / np.where(g > 0, g, 1.0)
Dm = (Vm / np.where(q > 0, q, 1.0)[:, None]).T
Lc = np.linalg.inv(np.eye(len(commodities)) - Bm @ Dm)
cpos = {c: i for i, c in enumerate(commodities)}
checks.append(f"BEA 2017: {len(commodities)} commodities x {len(industries)} industries; industry output {g.sum():,.0f} USD mn; value added {va.sum():,.0f}")
unm = [c for c in industries if bea_to_icio(c) is None]
checks.append(f"BEA industries without an ICIO industry: {unm}")
va_rows, map_rows = [], []
for j, code in enumerate(industries):
    va_rows.append(dict(table="BEA2017_detail", year=2017, country="US", industry=code, industry_name=bea_name.get(code, ""), value_added=va[j],
                        gross_output=g[j], va_go_ratio=va[j] / g[j] if g[j] else float("nan"), currency="USD mn"))


def emit(iid, country, table, year, origin, codes, names, content, direct, rows, assumption, unit):
    """content, direct: arrays over the country's industries (already weighted over the input's rows)."""
    tc, td = content.sum(), direct.sum()
    for j in range(len(codes)):
        if content[j] > 1e-9 or direct[j] > 0:
            map_rows.append(dict(input_id=iid, country=country, table=table, year=year, origin=origin, industry=codes[j], industry_name=names[j],
                                 rows=rows, content_gross_output=content[j], content_share=content[j] / tc if tc > 0 else 0.0,
                                 direct_use=direct[j], direct_share=direct[j] / td if td > 0 else 0.0, unit=unit, assumption=assumption))


basis_of = {r["input_id"]: r["basis"].split("weighted by ")[-1] for r in input_rows if r["table"] == "BEA2017_detail"}
BEA_NOTE = "ALL_ORIGINS"
FLAGS = {"ALL_ORIGINS": "the table does not separate origins: domestic and imported supply together; imported inputs treated as made with the home technology",
         "MULTI_ROW": "the input falls in several rows of the table; the rows' shares are weighted (see input_rows.csv for the weights and their basis)",
         "W_RT3": "HS lines weighted by RT3's verified import values (trade_values.csv)",
         "W_COUNT": "HS lines weighted by count: RT3 holds no import value for at least one of the input's lines for this country",
         "NO_WHOLESALE": "BEA rows 334413 and 33441A: the wholesale columns (42xxxx) are excluded and the shares renormalised (RT2 verification: column 424200 held 37% of the semiconductor row's direct use and is not a chip user)",
         "MAGNET_BAG": "magnets at BEA detail: row 332999 only (the ceramic-magnet line to 327100 dropped); 332999 is a mixed bag of other fabricated metal products, NOT a magnet split",
         "US_PATTERN": "ASSUMPTION (D290): the ICIO row's use by each industry is scaled by the US detailed pattern (BEA 2017: the share of the ICIO row's use by that industry that is the input's BEA detail row), applied to every country's users; the country has no own split of the product here",
         "ICIO_ROW": "the whole ICIO row, unsplit: wider than the input; beside only",
         "JP_HAND": "Japan: the input's row was assigned by hand from the row names (jp_rows.csv), not by an official HS concordance"}
pd.DataFrame([dict(flag=k, meaning=v) for k, v in FLAGS.items()]).to_csv(OUT / "flags.csv", index=False)
for inp in inputs:
    iid = inp["input_id"]
    content, direct = np.zeros(len(industries)), np.zeros(len(industries))
    used = []
    for b, w in bea_w[iid].items():
        if b not in cpos:
            checks.append(f"BEA: commodity {b} ({iid}) is not a row of the use table")
            continue
        i = cpos[b]
        eg = (Lc[i] @ Bm) * g
        if eg.sum() > 0:
            content += w * eg / eg.sum()
        if Um[i].sum() > 0:
            direct += w * Um[i] / Um[i].sum()
        used.append(b)
    flag = BEA_NOTE + ("" if len(used) == 1 else ";MULTI_ROW;" + ("W_RT3" if basis_of[iid].startswith("RT3") else "W_COUNT"))
    if set(used) & set(NO_WHOLESALE_ROWS):
        flag += ";NO_WHOLESALE"
    if iid in BEA_OVERRIDE:
        flag += ";MAGNET_BAG"
    emit(iid, "US", "BEA2017_detail", 2017, "ALL", industries, [bea_name.get(c, "") for c in industries], content, direct, ";".join(sorted(used)),
         flag, "")

# US pattern phi: per input and ICIO row r, per ICIO industry k
icio_secs = list(ICIO_NAMES)
J = defaultdict(list)
for j, c in enumerate(industries):
    if bea_to_icio(c):
        J[bea_to_icio(c)].append(j)
Uagg = np.zeros((len(commodities), len(icio_secs)))
for k, s in enumerate(icio_secs):
    if J[s]:
        Uagg[:, k] = Um[:, J[s]].sum(axis=1)
Rset = defaultdict(list)
for i, c in enumerate(commodities):
    if bea_to_icio(c):
        Rset[bea_to_icio(c)].append(i)
phi, phi_rows = {}, []
for inp in inputs:
    iid = inp["input_id"]
    for r in sorted({r for c2 in COUNTRIES for r in icio_w[(iid, c2)]}):
        inside = {b: w for b, w in bea_w[iid].items() if b in cpos and bea_to_icio(b) == r}
        note = "input's BEA rows inside the ICIO row"
        if not inside:
            inside = {b: w for b, w in bea_w[iid].items() if b in cpos}
            note = "none of the input's BEA rows lies in this ICIO row (the two concordances disagree): the BEA rows' use pattern is applied all the same, capped at 1"
        tw = sum(inside.values())
        num = sum((w / tw) * Uagg[cpos[b]] for b, w in inside.items())
        den = Uagg[Rset[r]].sum(axis=0)
        bar = min(1.0, num.sum() / den.sum()) if den.sum() > 0 else 0.0
        p = np.where(den > 0, np.minimum(1.0, num / np.where(den > 0, den, 1.0)), bar)
        phi[(iid, r)] = p
        for k, s in enumerate(icio_secs):
            phi_rows.append(dict(input_id=iid, icio_row=r, icio_industry=s, bea_rows=";".join(sorted(inside)), bea_use_of_input_rows=num[k],
                                 bea_use_of_icio_row=den[k], phi=p[k], fallback_mean=int(den[k] <= 0), note=note))
pd.DataFrame(phi_rows).to_csv(OUT / "us_pattern.csv", index=False, float_format="%.6g")

# ---------------------------------------------------------------- Japan 2020 basic table
jrows = list(xlsx_min.rows(str(BASE / "dl/jp/000954300.xlsx")))
jcodes, jnames = jrows[1][2:], jrows[2][2:]
ncol = jcodes.index("700000")                       # endogenous sectors end before the total column
jc = jcodes[:ncol]
jcn = dict(zip(jcodes, jnames))
body = {r[0]: r for r in jrows[3:] if r and r[0]}
rnames = {k: v[1] for k, v in body.items()}


def jvals(code, upto=None):
    r = body[code][2:]
    r = r + [""] * (len(jcodes) - len(r))
    return np.array([float(x) if x not in ("", None) else 0.0 for x in r[:upto or len(jcodes)]])


endo = [k for k in body if k < "7000000"]
Zj7 = np.array([jvals(k, ncol) for k in endo])       # 7-digit rows x 6-digit columns
Xj = jvals("9700000", ncol)
VAj = jvals("9600000", ncol)
colpos = {c: i for i, c in enumerate(jc)}
orphan = [k for k in endo if k[:6] not in colpos]
A6 = np.zeros((ncol, ncol))
for k, z in zip(endo, Zj7):
    if k[:6] in colpos:
        A6[colpos[k[:6]]] += z
tot_check = float(np.abs(Zj7.sum(axis=0) - jvals("7000000", ncol)).max())
A6 = A6 / np.where(Xj > 0, Xj, 1.0)
Lj = np.linalg.inv(np.eye(ncol) - A6)
checks.append(f"Japan 2020 basic table: {len(endo)} rows x {ncol} columns; domestic output {Xj.sum():,.0f} JPY mn; value added {VAj.sum():,.0f}; "
              f"max |sum of rows - endogenous total row| = {tot_check:.1f}; rows with no column of their own (kept as input rows, not propagated): "
              f"{[(k, rnames[k]) for k in orphan]}; all L finite: {bool(np.isfinite(Lj).all())}; min diag L {Lj.diagonal().min():.3f}")
for j, c in enumerate(jc):
    va_rows.append(dict(table="JP2020_basic", year=2020, country="JP", industry=c, industry_name=jcn[c], value_added=VAj[j], gross_output=Xj[j],
                        va_go_ratio=VAj[j] / Xj[j] if Xj[j] else float("nan"), currency="JPY mn"))
e7 = {k: i for i, k in enumerate(endo)}
for inp in inputs:
    iid = inp["input_id"]
    rs = jp_rows.get(iid, [])
    if not rs:
        continue
    content, direct = np.zeros(ncol), np.zeros(ncol)
    for r7 in rs:
        z = Zj7[e7[r7]]
        d = z / np.where(Xj > 0, Xj, 1.0)
        c = (d @ Lj) * Xj
        c = np.where(c > 0, c, 0.0)
        zz = np.where(z > 0, z, 0.0)
        content += (1.0 / len(rs)) * c / c.sum()
        direct += (1.0 / len(rs)) * zz / zz.sum()
    emit(iid, "JP", "JP2020_basic", 2020, "ALL", jc, [jcn[c] for c in jc], content, direct, ";".join(rs),
         "ALL_ORIGINS;JP_HAND" + (";MULTI_ROW" if len(rs) > 1 else ""), "")

# ---------------------------------------------------------------- OECD ICIO
cap = list(csv.DictReader(open(BUILD / "scripts" / "capital_goods.csv")))
cap_rows, gfcf = [], {}
for year in YEARS:
    df = pd.read_csv(BASE / f"dl/icio2023/{year}_SML.csv", index_col=0)
    cols = [c for c in df.columns if c != "OUT"]
    ind = [c for c in cols if c in df.index]
    fdc = [c for c in cols if c not in df.index]
    n = len(ind)
    Z = df.loc[ind, ind].to_numpy(dtype=np.float64)
    FD = df.loc[ind, fdc]
    X = df.loc["OUT", ind].to_numpy(dtype=np.float64)
    VA = df.loc["VA", ind].to_numpy(dtype=np.float64)
    A = Z / np.where(X > 0, X, 1.0)
    L = np.linalg.inv(np.eye(n) - A)
    checks.append(f"ICIO {year}: {n} country-industries; world output {X.sum():,.0f} USD mn; L finite: {bool(np.isfinite(L).all())}; "
                  f"max |L F - OUT| / OUT = {np.nanmax(np.abs(L @ FD.to_numpy(dtype=np.float64).sum(axis=1) - X) / np.where(X > 1, X, np.nan)):.2e}")
    pos = {c: i for i, c in enumerate(ind)}
    cty = np.array([c.split("_", 1)[0] for c in ind])
    sec = np.array([c.split("_", 1)[1] for c in ind])
    seck = np.array([icio_secs.index(s) for s in sec])
    for c2, c3 in COUNTRIES.items():
        m = cty == c3
        for s, x, v in zip(sec[m], X[m], VA[m]):
            va_rows.append(dict(table="ICIO2023", year=year, country=c2, industry=s, industry_name=ICIO_NAMES[s], value_added=v, gross_output=x,
                                va_go_ratio=v / x if x else float("nan"), currency="USD mn"))
    cache = {}

    def contents(row, origin, c3, p):
        """content of gross output and direct use over the industries of country c3, for ICIO row `row`, with the use cells scaled by p[user industry]."""
        key = (row, origin, c3, None if p is None else p.tobytes())
        if key not in cache:
            scale = np.ones(n) if p is None else p[seck]
            if origin == "CHN":
                zr = Z[pos[f"CHN_{row}"]] * scale
                zr = np.where(cty == "CHN", 0.0, zr)
            else:
                zr = Z[np.where(sec == row)[0]].sum(axis=0) * scale
                zr = np.where(cty == c3, zr, 0.0)
            d = zr / np.where(X > 0, X, 1.0)
            t = d @ L
            mm = np.where(cty == c3)[0]
            cache[key] = (t[mm] * X[mm], zr[mm], list(sec[mm]))
        return cache[key]

    for inp in inputs:
        iid = inp["input_id"]
        for c2, c3 in COUNTRIES.items():
            for origin in ("CHN", "ALL"):
                for table in ("ICIO2023_split_US", "ICIO2023_row"):
                    content, direct, secs = np.zeros(45), np.zeros(45), None
                    notes = set()
                    for r, w in icio_w[(iid, c2)].items():
                        p = phi[(iid, r)] if table == "ICIO2023_split_US" else None
                        c, z, secs = contents(r, origin, c3, p)
                        if c.sum() > 0:
                            content += w * c / c.sum()
                        if z.sum() > 0:
                            direct += w * z / z.sum()
                    a = "US_PATTERN" if table == "ICIO2023_split_US" else "ICIO_ROW"
                    if table == "ICIO2023_split_US" and set(bea_w[iid]) & set(NO_WHOLESALE_ROWS):
                        a += ";NO_WHOLESALE"
                    if len(icio_w[(iid, c2)]) > 1:
                        a += ";MULTI_ROW;" + ("W_RT3" if w_basis[(iid, c2)].startswith("RT3") else "W_COUNT")
                    emit(iid, c2, table, year, origin, secs, [ICIO_NAMES[s] for s in secs], content, direct, ";".join(sorted(icio_w[(iid, c2)])), a, "")
    # GFCF columns for the capital goods
    for cg in cap:
        r = cg["icio_row"]
        same = np.where(sec == r)[0]
        for c2, c3 in COUNTRIES.items():
            for origin in ("CHN", "ALL"):
                rows_ = [pos[f"CHN_{r}"]] if origin == "CHN" else list(same)
                fd = {c.split("_", 1)[1]: float(FD.iloc[rows_][c].sum()) for c in fdc if c.startswith(c3 + "_")}
                inter = float(Z[rows_][:, cty == c3].sum())
                gfcf[(cg["cap_id"], c2, origin, year)] = (fd.get("GFCF", 0.0), inter, sum(fd.values()))
    del df, Z, A, L, FD, cache

# ---------------------------------------------------------------- capital goods
# US: Census ACES 2017 table 7a (equipment by industry sector and major equipment type); new + used, companies with employees
arows = list(xlsx_min.rows(str(BASE / "dl/aces/table7a.xlsx")))
hdr = next(r for r in arows if r and r[0].strip() == "NAICS code")
types = [h.strip() for h in hdr[2:9]]
ACES_ICIO = {"113-115": ["A01_02", "A03"], "21": ["B05_06", "B07_08", "B09"], "22": ["D", "E"], "23": ["F"],
             "321, 327, 33": ["C16", "C23", "C24", "C25", "C26", "C27", "C28", "C29", "C30", "C31T33"],
             "31, 322-326": ["C10T12", "C13T15", "C17_18", "C19", "C20", "C21", "C22"], "42": ["G"], "44-45": ["G"],
             "48-49": ["H49", "H50", "H51", "H52", "H53"], "51": ["J58T60", "J61", "J62_63"], "52": ["K"], "53": ["L", "N"], "54": ["M"], "55": ["M"],
             "56": ["N", "E"], "61": ["P"], "62": ["Q"], "71": ["R"], "72": ["I"], "81": ["S"]}
aces = []
for r in arows:
    if r and r[0].strip() in ACES_ICIO:
        vals = [float(x) if re.fullmatch(r"-?\d+(\.\d+)?", x.strip()) else 0.0 for x in r[2:9]]
        aces.append((r[0].strip(), r[1].strip(), dict(zip(types, vals))))
checks.append(f"ACES 2017 table 7a: {len(aces)} industry sectors read (manufacturing as durable and nondurable); equipment types: {types}")
for t in types[1:]:
    tot = sum(a[2][t] for a in aces)
    all_row = next(r for r in arows if len(r) > 1 and r[1].strip().startswith("Total equipment by industry"))
    checks.append(f"ACES 2017 type '{t}': sum over sectors {tot:,.0f} USD mn; table total {all_row[2 + types.index(t)]}")
# Japan: fixed capital matrix 2020 (public + private): capital good (basic row) x capital-forming sector
krows = list(xlsx_min.rows(str(BASE / "dl/jp/000990934.xlsx")))
kcodes = [x.strip() for x in krows[2][2:]]
knames = [x.strip() for x in krows[3][2:]]            # as printed (a few names carry their reading in katakana, e.g. 電気デンキ)
kbody = {r[0].strip(): r for r in krows[4:] if r and r[0].strip()}
# leaf sectors: codes not ending in -0000 and not the 'of which' rows (4th digit of the suffix non-zero, e.g. 19-0051, 22-0011.., 28-0081..)
leaf = [i for i, c in enumerate(kcodes) if c and not c.endswith("-0000") and c not in ("19-0051", "22-0011", "22-0012", "22-0019", "28-0081", "28-0082")]
for cg in cap:
    cid = cg["cap_id"]
    # --- US, ACES
    t = cg["aces_type"]
    tot = sum(a[2][t] for a in aces)
    for code, name, v in aces:
        cap_rows.append(dict(cap_id=cid, name=cg["name"], country="US", basis="US Census ACES 2017 table 7a", measured_or_assumed="measured for the equipment TYPE, not the good: every good of the type gets the same split",
                             purchasing_sector=code, purchasing_sector_name=name, icio_industries=";".join(ACES_ICIO[code]), amount=v[t], unit="USD mn, 2017, all equipment of type: " + t,
                             share=v[t] / tot, year=2017))
    b = cg["bea_commodity"]
    bi = cpos[b]
    fdr = U.loc[b].fillna(0)
    exports = float(fdr.get("F04000", 0.0))
    dom_use = float(U.loc[b, industries].fillna(0).sum() + fdr[[c for c in U.columns if re.fullmatch(r"F\d{2}[A-Z0-9]{3}", c)]].sum() - exports)
    for col, nm in [("F02E00", "private fixed investment in equipment"), ("F06E00", "federal defence investment in equipment"), ("F07E00", "federal non-defence investment in equipment"),
                    ("F10E00", "state and local government investment in equipment")]:
        cap_rows.append(dict(cap_id=cid, name=cg["name"], country="US", basis=f"BEA 2017 detail use table (EPA copy), commodity {b}, column {col}",
                             measured_or_assumed="measured for the BEA commodity; all investors together: no purchasing industry (the capital-flow table was not reachable)",
                             purchasing_sector=col, purchasing_sector_name=nm, icio_industries="", amount=float(fdr.get(col, 0.0)), unit="USD mn, 2017, purchasers' prices",
                             share=float(fdr.get(col, 0.0)) / dom_use if dom_use else float("nan"), year=2017))
    # --- Japan, fixed capital matrix
    jr = cg["jp_capital_rows"]
    if jr:
        row = kbody[jr][2:]
        row = row + [""] * (len(kcodes) - len(row))
        vals = np.array([float(x) if x.strip() not in ("",) else 0.0 for x in row[:len(kcodes)]])
        tl = vals[leaf].sum()
        checks.append(f"Japan fixed capital matrix, {jr} {kbody[jr][1].strip()}: total column {vals[0]:,.0f} JPY mn; sum of leaf sectors {tl:,.0f}")
        for i in leaf:
            if vals[i] != 0:
                cap_rows.append(dict(cap_id=cid, name=cg["name"], country="JP", basis="Japan (MIC) 2020 fixed capital matrix, public + private", measured_or_assumed="measured (the capital good's own row)",
                                     purchasing_sector=kcodes[i], purchasing_sector_name=knames[i], icio_industries="", amount=vals[i],
                                     unit=f"JPY mn, 2020, capital good {jr} {kbody[jr][1].strip()}", share=vals[i] / tl, year=2020))
    # --- ICIO GFCF columns, all five countries, both years
    for c2 in COUNTRIES:
        for origin in ("CHN", "ALL"):
            for year in YEARS:
                gf, inter, fdt = gfcf[(cid, c2, origin, year)]
                cap_rows.append(dict(cap_id=cid, name=cg["name"], country=c2, basis=f"OECD ICIO 2023 edition, row {cg['icio_row']}, origin {origin}: the country's GFCF column",
                                     measured_or_assumed="measured for the whole ICIO row (wider than the good); no purchasing industry in ICIO",
                                     purchasing_sector="GFCF (all investors)", purchasing_sector_name="gross fixed capital formation of the country", icio_industries="",
                                     amount=gf, unit="USD mn; share = GFCF / all of the row's sales to the country (intermediate + final)", share=gf / (inter + fdt) if inter + fdt > 0 else float("nan"), year=year))
    # --- NL, KR, TW: no capital-flow table reached: the two measured patterns are offered, flagged
    for c2 in ("NL", "KR", "TW"):
        for code, name, v in aces:
            cap_rows.append(dict(cap_id=cid, name=cg["name"], country=c2, basis="pattern: US Census ACES 2017 table 7a", measured_or_assumed="ASSUMPTION: the US split by purchasing sector applied to this country's GFCF",
                                 purchasing_sector=code, purchasing_sector_name=name, icio_industries=";".join(ACES_ICIO[code]), amount=float("nan"), unit="share only",
                                 share=v[t] / tot, year=2017))
        if jr:
            for i in leaf:
                if vals[i] != 0:
                    cap_rows.append(dict(cap_id=cid, name=cg["name"], country=c2, basis="pattern: Japan 2020 fixed capital matrix", measured_or_assumed="ASSUMPTION: Japan's split by purchasing sector applied to this country's GFCF",
                                         purchasing_sector=kcodes[i], purchasing_sector_name=knames[i], icio_industries="", amount=float("nan"), unit="share only",
                                         share=vals[i] / tl, year=2020))
pd.DataFrame(cap_rows).to_csv(OUT / "capital_goods.csv", index=False, float_format="%.6g")
# BEA: where each capital good's commodity goes (intermediate against investment), for the record
fd_cols = [c for c in U.columns if re.fullmatch(r"F\d{2}[A-Z0-9]{3}", c)]
for cg in cap:
    b = cg["bea_commodity"]
    i = cpos[b]
    fd = U.loc[b, fd_cols].fillna(0)
    inv = float(fd[[c for c in fd_cols if c[3] == "E"]].sum())
    checks.append(f"BEA 2017 commodity {b} ({cg['cap_id']}): intermediate use {Um[i].sum():,.0f}; equipment investment (F02E00 private + government E columns) {inv:,.0f}; "
                  f"all final uses {float(fd.sum()):,.0f} USD mn")

# ---------------------------------------------------------------- write
mp = pd.DataFrame(map_rows)
vago = pd.DataFrame(va_rows)
vago.to_csv(OUT / "va_go.csv", index=False, float_format="%.6g")
mp["va_table"] = mp["table"].map(lambda t: "ICIO2023" if t.startswith("ICIO") else t)
mp = mp.merge(vago.rename(columns={"table": "va_table"})[["va_table", "year", "country", "industry", "va_go_ratio"]], on=["va_table", "year", "country", "industry"], how="left").drop(columns="va_table")
has_jp = {i for i, r in jp_rows.items() if r}


def default(r):
    if r.country == "US":
        return int(r.table == "BEA2017_detail")
    if r.country == "JP" and r.input_id in has_jp:
        return int(r.table == "JP2020_basic")
    return int(r.table == "ICIO2023_split_US" and r.year == YEARS[0] and r.origin == ORIGIN[r.input_id])


mp["d290_default"] = [default(r) for r in mp.itertuples()]
mp["origin_rule"] = mp["input_id"].map(ORIGIN)
mp = mp.rename(columns={"assumption": "flags"})
mp = mp[["input_id", "country", "table", "year", "origin", "origin_rule", "d290_default", "industry", "industry_name", "rows", "content_share", "direct_share",
         "va_go_ratio", "flags"]]
mp.to_csv(OUT / "mapping.csv", index=False, float_format="%.6g")
s = mp.groupby(["input_id", "country", "table", "year", "origin"])["content_share"].sum()
checks.append(f"content_share sums per input x country x table x year x origin: min {s.min():.6f}, max {s.max():.6f}; groups {len(s)}; groups summing to 0: {int((s < 1e-9).sum())}")
dd = mp[mp.d290_default == 1].groupby(["input_id", "country"])["table"].agg(lambda x: sorted(set(x))[0]).unstack("country")
checks.append("d290_default table per input and country:\n" + dd.to_string())
checks.append(f"every input x country has exactly one default group: {bool((mp[mp.d290_default == 1].groupby(['input_id', 'country'])[['table', 'year', 'origin']].nunique() == 1).all().all())}; "
              f"cells {mp[mp.d290_default == 1].groupby(['input_id', 'country']).ngroups} of {len(inputs) * 5}")
checks.append(f"all shares finite: {bool(np.isfinite(mp[['content_share', 'direct_share']].to_numpy()).all())}; rows: mapping {len(mp)}, va_go {len(vago)}, capital_goods {len(cap_rows)}")
(OUT / "checks.txt").write_text("\n".join(checks) + "\n")
print("\n".join(c for c in checks if not c.startswith("d290_default table")))
