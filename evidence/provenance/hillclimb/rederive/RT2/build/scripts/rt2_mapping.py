"""RT2 mapping: input -> I-O product row -> using industries (direct and embodied shares) and each industry's VA/GO ratio.

Run (from anywhere; -I because the inputs are downloaded files):
  nice -n 10 python -I rt2_mapping.py <RT2 scratch dir> [icio years, default 2020,2019]

Reads   scripts/inputs.csv                      the inputs of TCB and TAI with their HS 2017 lines (written by hand from the plan's text)
        dl/conc/CPC21-HS2017.csv, CPC21-ISIC4.txt   UN Statistics Division correspondences (HS 2017 -> CPC 2.1 -> ISIC Rev. 4)
        dl/conc/impconcord22.xlsx               US Census import concordance (HTS10 -> NAICS)
        dl/conc/NAICS_to_BEA_Crosswalk_2017.csv  NAICS 2017 -> BEA 2017 detail code (US EPA flowsa); USEEIO_Commodity_Meta.csv for BEA names
        dl/conc/USGS_enduse_NAICS.csv           USGS end-use applications -> NAICS (Nassar et al. 2020, as held by US EPA flowsa)
        dl/icio2023/<year>_SML.csv              OECD ICIO, 2023 edition, small format (45 industries, 76 economies + ROW)
        dl/bea/BEA_Detail_Use_SUT_2017_17sch.csv, BEA_Detail_Supply_2017_17sch.csv   BEA 2017 benchmark detail supply-use tables
Writes  out/input_rows.csv      input -> table -> product row(s) with weights, and the concordance path
        out/row_use.csv         table, year, country, origin, row, variant -> using industry: direct and embodied use and shares
        out/row_final_demand.csv  each row's split between intermediate use and final demand (by category)
        out/va_go.csv           every industry's value added, gross output and their ratio (ICIO: 5 countries; BEA: all)
        out/mapping.csv         input x country x industry (the join of input_rows and row_use, weights applied)
        out/checks.txt          accounting checks

No pricing, no ranking by cost, no threshold: every industry with a non-zero share is written.

Definitions (also in READING.md)
  direct use          the row's sales to the industry as an intermediate input (USD mn), from the table's own cells
  direct_share        direct use / the row's total intermediate use by that country's industries
  embodied_final      the row's product contained in the industry's deliveries to final demand, through every chain of
                      intermediate use (a partition: summed over all industries of all countries it equals the row's intermediate
                      sales); = t_j x F_j with t = d L, d the direct coefficients of the row, L the Leontief inverse
  embodied_gross      the row's product contained in the industry's gross output (t_j x X_j). Not a partition: a product counted
                      in a part is counted again in the machine. It answers "how much of this industry's output carries the input"
  ICIO origins        CHN (the Chinese row only, and only its sales outside China: an export cut does not cut China's own users;
                      Chinese goods that embody the input and are still exported are therefore left out) and ALL (the row summed
                      over all origins, all users)
  variant io_row      all industries the row sells to
  variant usgs_set    the same cells, kept only for the industries USGS names as end users of the material (Nassar et al. 2020
                      mapping), where the input has one; shares renormalised. For ICIO the NAICS industries are mapped to ISIC
                      divisions. The magnitudes stay the table's; USGS only says which industries use the material at all.
"""
import csv, sys, re
from collections import defaultdict
from pathlib import Path
import numpy as np
np.seterr(all='ignore')  # macOS Accelerate raises spurious matmul warnings; results are checked for finiteness below
import pandas as pd

BASE = Path(sys.argv[1])
YEARS = [int(y) for y in (sys.argv[2].split(",") if len(sys.argv) > 2 else ["2020", "2019"])]
sys.path.insert(0, str(BASE / "scripts"))
import xlsx_min  # noqa: E402

OUT = BASE / "out"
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
    """ISIC Rev. 4 class -> ICIO (2023 edition) industry, by division."""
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


def naics_to_icio(naics: str) -> str:
    """NAICS 2017 (US) -> ICIO industry, by NAICS prefix. Used only to carry the USGS end-use industry sets to ISIC divisions."""
    n = naics
    table = [("3254", "C21"), ("3361", "C29"), ("3362", "C29"), ("3363", "C29"), ("336", "C30"), ("311", "C10T12"), ("312", "C10T12"),
             ("313", "C13T15"), ("314", "C13T15"), ("315", "C13T15"), ("316", "C13T15"), ("321", "C16"), ("322", "C17_18"),
             ("323", "C17_18"), ("324", "C19"), ("325", "C20"), ("326", "C22"), ("327", "C23"), ("331", "C24"), ("332", "C25"),
             ("334", "C26"), ("335", "C27"), ("333", "C28"), ("337", "C31T33"), ("339", "C31T33"), ("211", "B05_06"), ("2121", "B05_06"),
             ("212", "B07_08"), ("213", "B09"), ("22", "D"), ("23", "F")]
    for p, c in table:
        if n.startswith(p):
            return c
    raise ValueError(f"no ICIO industry for NAICS {naics}")


# ---------------------------------------------------------------- inputs and concordances
inputs = list(csv.DictReader(open(BASE / "scripts" / "inputs.csv")))
hs_cpc = defaultdict(list)
for r in csv.DictReader(open(BASE / "dl/conc/CPC21-HS2017.csv", encoding="utf-8-sig")):
    hs_cpc[r["HS 2017"].strip()].append(r["CPC Ver. 2.1"].strip())
cpc_isic = defaultdict(list)
for r in csv.DictReader(open(BASE / "dl/conc/CPC21-ISIC4.txt", encoding="utf-8-sig")):
    cpc_isic[r["CPC21code"].strip()].append(r["ISIC4code"].strip())
hs_naics = defaultdict(list)          # HS6 (dotted) -> NAICS of each HTS10 line under it
for i, r in enumerate(xlsx_min.rows(str(BASE / "dl/conc/impconcord22.xlsx"))):
    if i == 0 or len(r) < 8 or not re.fullmatch(r"\d{10}", r[0]):
        continue
    hs_naics[r[0][:4] + "." + r[0][4:6]].append(r[7].strip())
naics_bea = {}
bea_name = {}
for r in csv.DictReader(open(BASE / "dl/conc/NAICS_to_BEA_Crosswalk_2017.csv", encoding="utf-8-sig")):
    if len(r["NAICS_2017_Code"].strip()) == 6:
        naics_bea[r["NAICS_2017_Code"].strip()] = r["BEA_2017_Detail_Code"].strip()
    if len(r["NAICS_2012_Code"].strip()) == 6:
        naics_bea.setdefault(r["NAICS_2012_Code"].strip(), r["BEA_2017_Detail_Code"].strip())
for r in csv.DictReader(open(BASE / "dl/conc/USEEIO_Commodity_Meta.csv", encoding="utf-8-sig")):
    m = re.search(r"BEA Code & Name is '([0-9A-Z]+):([^']+)'", r["Description"])
    if m:
        bea_name[m.group(1)] = m.group(2).strip()


def bea_of_naics(n: str) -> str | None:
    """BEA 2017 detail code of a 6-digit NAICS code (2017, else 2012)."""
    return naics_bea.get(n)


usgs = defaultdict(lambda: defaultdict(set))   # commodity -> application -> NAICS codes
with open(BASE / "dl/conc/USGS_enduse_NAICS.csv", encoding="utf-8-sig", newline="") as fh:
    for r in csv.reader(fh):
        if r and r[0] != "Commodity" and len(r) > 3 and re.fullmatch(r"\d{6}", r[3].strip()):
            usgs[r[0].strip()][r[2].strip()].add(r[3].strip())

input_rows = []      # dicts: input_id, table, row, weight, path
for inp in inputs:
    hs = inp["hs6"].split(";")
    icio_w, bea_w = defaultdict(float), defaultdict(float)
    icio_path, bea_path = [], []
    hs_us = (inp.get("hs6_us_2022") or inp["hs6"]).split(";")     # HS 2022 lines where HS 2017's were renumbered (the Census table is 2022)
    for h in hs:
        cpcs = hs_cpc.get(h)
        if not cpcs:
            raise SystemExit(f"{inp['input_id']}: HS {h} not in the UN HS2017-CPC2.1 table")
        for c in cpcs:
            for isic in cpc_isic[c]:
                icio_w[isic_to_icio(isic)] += 1.0 / (len(hs) * len(cpcs) * len(cpc_isic[c]))
                icio_path.append(f"HS {h} > CPC {c} > ISIC {isic} > {isic_to_icio(isic)}")
    for h in hs_us:
        ns = hs_naics.get(h)
        if not ns:
            bea_path.append(f"HS {h}: no HTS10 line in the 2022 Census import concordance")
            continue
        for n in ns:
            b = bea_of_naics(n)
            if b is None:
                bea_path.append(f"HS {h} > NAICS {n}: not in the BEA crosswalk")
                continue
            bea_w[b] += 1.0 / (len(hs_us) * len(ns))
        bea_path.append(f"HS {h} > NAICS {'/'.join(sorted(set(ns)))} ({len(ns)} HTS10 lines) > BEA {'/'.join(sorted({bea_of_naics(n) or '?' for n in ns}))}")
    tot = sum(bea_w.values())
    for row, w in sorted(icio_w.items()):
        input_rows.append(dict(input_id=inp["input_id"], table="ICIO", row=row, weight=round(w, 6), path=" | ".join(icio_path)))
    for row, w in sorted(bea_w.items()):
        input_rows.append(dict(input_id=inp["input_id"], table="BEA2017", row=row, weight=round(w / tot, 6), path=" | ".join(bea_path)))
pd.DataFrame(input_rows).to_csv(OUT / "input_rows.csv", index=False)
icio_rows_needed = sorted({r["row"] for r in input_rows if r["table"] == "ICIO"})
bea_rows_needed = sorted({r["row"] for r in input_rows if r["table"] == "BEA2017"})
# USGS industry sets, per input, at BEA detail and at ICIO level
usgs_bea, usgs_icio = {}, {}
for inp in inputs:
    com = inp["usgs_commodity"]
    if com:
        ns = set().union(*usgs[com].values())
        usgs_bea[inp["input_id"]] = sorted({bea_of_naics(n) for n in ns if bea_of_naics(n)})
        usgs_icio[inp["input_id"]] = sorted({naics_to_icio(n) for n in ns})

use_rows, fd_rows, va_rows = [], [], []


def emit(table, year, country, origin, row, variant, ind, name, direct, emb_f, emb_g, tots):
    use_rows.append(dict(table=table, year=year, country=country, origin=origin, row=row, variant=variant, industry=ind, industry_name=name,
                         direct_use=direct, direct_share=direct / tots[0] if tots[0] else 0.0,
                         embodied_final=emb_f, embodied_final_share=emb_f / tots[1] if tots[1] else 0.0,
                         embodied_gross=emb_g, embodied_gross_share=emb_g / tots[2] if tots[2] else 0.0))


# ---------------------------------------------------------------- OECD ICIO
for year in YEARS:
    f = BASE / f"dl/icio2023/{year}_SML.csv"
    df = pd.read_csv(f, index_col=0)
    cols = [c for c in df.columns if c != "OUT"]
    ind = [c for c in cols if c in df.index]                       # the 3,465 country-industry pairs
    fdc = [c for c in cols if c not in df.index]                   # final demand columns
    n = len(ind)
    Z = df.loc[ind, ind].to_numpy(dtype=np.float64)
    FD = df.loc[ind, fdc]
    F = FD.to_numpy(dtype=np.float64).sum(axis=1)
    X = df.loc["OUT", ind].to_numpy(dtype=np.float64)
    VA = df.loc["VA", ind].to_numpy(dtype=np.float64)
    checks.append(f"ICIO {year}: {n} country-industries, {len(fdc)} final-demand columns; max |Z.1 + F - OUT| / OUT = "
                  f"{np.nanmax(np.abs(Z.sum(axis=1) + F - X) / np.where(X > 0, X, np.nan)):.2e}; world output {X.sum():,.0f} USD mn")
    A = Z / np.where(X > 0, X, 1.0)
    L = np.linalg.inv(np.eye(n) - A)
    checks.append(f"ICIO {year}: max |L F - OUT| / OUT = {np.nanmax(np.abs(L @ F - X) / np.where(X > 1, X, np.nan)):.2e}")
    pos = {c: i for i, c in enumerate(ind)}
    cty = np.array([c.split("_", 1)[0] for c in ind])
    sec = np.array([c.split("_", 1)[1] for c in ind])
    for c2, c3 in COUNTRIES.items():
        m = cty == c3
        for s, x, v in zip(sec[m], X[m], VA[m]):
            va_rows.append(dict(table="ICIO2023", year=year, country=c2, industry=s, industry_name=ICIO_NAMES[s], value_added=v,
                                gross_output=x, va_go_ratio=v / x if x else float("nan")))
    for row in icio_rows_needed:
        same = np.where(sec == row)[0]
        for origin in ("CHN", "ALL"):
            if origin == "CHN":
                d = A[pos[f"CHN_{row}"]].copy()
                d[cty == "CHN"] = 0.0                               # China's own users are not cut by an export measure
                zrow = Z[pos[f"CHN_{row}"]]
                frow = FD.iloc[pos[f"CHN_{row}"]]
            else:
                d = A[same].sum(axis=0)
                zrow = Z[same].sum(axis=0)
                frow = FD.iloc[same].sum(axis=0)
            t = d @ L
            if origin == "CHN":
                sold = float(zrow[cty != "CHN"].sum())
                checks.append(f"ICIO {year} CHN_{row}: sum over the world of embodied_final / intermediate sales outside China = {float((t * F).sum()) / sold:.6f}")
            for c2, c3 in COUNTRIES.items():
                m = np.where(cty == c3)[0]
                direct, ef, eg = zrow[m], t[m] * F[m], t[m] * X[m]
                for variant, keep in [("io_row", None)] + [(f"usgs_set:{i}", set(s)) for i, s in usgs_icio.items()
                                                           if any(r["input_id"] == i and r["row"] == row and r["table"] == "ICIO" for r in input_rows)]:
                    k = np.array([keep is None or s in keep for s in sec[m]])
                    tots = (direct[k].sum(), ef[k].sum(), eg[k].sum())
                    for j in np.where(k)[0]:
                        if direct[j] > 0 or ef[j] > 0 or eg[j] > 0:
                            emit("ICIO2023", year, c2, origin, row, variant, sec[m][j], ICIO_NAMES[sec[m][j]], direct[j], ef[j], eg[j], tots)
                # the row's sales to the country: intermediate against final demand, by category
                fd_c = {c.split("_", 1)[1]: float(frow[c]) for c in fdc if c.startswith(c3 + "_")}
                fd_rows.append(dict(table="ICIO2023", year=year, country=c2, origin=origin, row=row, intermediate=float(direct.sum()),
                                    **{f"fd_{k}": v for k, v in fd_c.items()},
                                    final_share=sum(fd_c.values()) / (float(direct.sum()) + sum(fd_c.values()))))
    del df, Z, A, L

# ---------------------------------------------------------------- BEA 2017 detail (supply-use framework)
U = pd.read_csv(BASE / "dl/bea/BEA_Detail_Use_SUT_2017_17sch.csv", index_col=0)
V = pd.read_csv(BASE / "dl/bea/BEA_Detail_Supply_2017_17sch.csv", index_col=0)
U.index, U.columns, V.index, V.columns = U.index.astype(str), U.columns.astype(str), V.index.astype(str), V.columns.astype(str)
industries = [c for c in U.columns if c in V.columns and not c.startswith(("T0", "F0", "F1", "M", "TRADE", "TRANS", "Tax", "Sub"))]
industries = industries[:industries.index("T001")] if "T001" in industries else industries
commodities = [r for r in U.index if r in V.index and not r.startswith(("T0", "V0", "VA"))]
commodities = commodities[:commodities.index("T005")] if "T005" in commodities else commodities
Um = U.loc[commodities, industries].fillna(0).to_numpy(dtype=np.float64)       # commodity x industry, purchasers' prices in the SUT use table
Vm = V.loc[commodities, industries].fillna(0).to_numpy(dtype=np.float64)       # commodity x industry (domestic output, basic prices)
g = U.loc["T018", industries].to_numpy(dtype=np.float64)                        # industry output
va = U.loc["VABAS", industries].to_numpy(dtype=np.float64)
q = Vm.sum(axis=1)                                                              # domestic commodity output
fd_cols = [c for c in U.columns if re.fullmatch(r"F\d{2}[A-Z0-9]{3}", c)]
Fd = U.loc[commodities, fd_cols].fillna(0)
fdem = Fd.to_numpy(dtype=np.float64).sum(axis=1)
tot_use = Um.sum(axis=1) + fdem
checks.append(f"BEA 2017: {len(commodities)} commodities x {len(industries)} industries; total industry output {g.sum():,.0f} USD mn; "
              f"value added (basic prices) {va.sum():,.0f}; sum of V rows against T018: max rel. gap {np.nanmax(np.abs(Vm.sum(axis=0) - g) / np.where(g > 0, g, np.nan)):.2e}")
dom_share = np.where(tot_use > 0, np.minimum(1.0, q / np.where(tot_use > 0, tot_use, 1.0)), 0.0)   # domestic output / total use of the commodity
B = Um / np.where(g > 0, g, 1.0)                               # commodity input per unit of industry output
D = (Vm / np.where(q > 0, q, 1.0)[:, None]).T                  # industry x commodity: market shares
Lc = np.linalg.inv(np.eye(len(commodities)) - B @ D)           # commodity-by-commodity total requirements (total use basis, imports treated as domestic technology)
LB = Lc @ B                                                    # commodity content per unit of industry output
cpos = {c: i for i, c in enumerate(commodities)}
for j, code in enumerate(industries):
    va_rows.append(dict(table="BEA2017", year=2017, country="US", industry=code, industry_name=bea_name.get(code, ""), value_added=va[j],
                        gross_output=g[j], va_go_ratio=va[j] / g[j] if g[j] else float("nan")))
for row in bea_rows_needed:
    if row not in cpos:
        checks.append(f"BEA 2017: commodity {row} is not a row of the use table")
        continue
    i = cpos[row]
    direct = Um[i]
    eg = (Lc[i] @ B) * g - 0.0                                 # content of commodity i in each industry's gross output
    # content in final deliveries: commodity i in the final demand for commodity k (domestically produced part), carried to the industry that makes k
    ef = D @ (Lc[i] * fdem * dom_share)
    for variant, keep in [("io_row", None)] + [(f"usgs_set:{k}", set(s)) for k, s in usgs_bea.items()
                                               if any(r["input_id"] == k and r["row"] == row and r["table"] == "BEA2017" for r in input_rows)]:
        k = np.array([keep is None or c in keep for c in industries])
        tots = (direct[k].sum(), ef[k].sum(), eg[k].sum())
        for j in np.where(k)[0]:
            if direct[j] > 0 or ef[j] > 1e-9 or eg[j] > 1e-9:
                emit("BEA2017", 2017, "US", "ALL", row, variant, industries[j], bea_name.get(industries[j], ""), direct[j], ef[j], eg[j], tots)
    fd_rows.append(dict(table="BEA2017", year=2017, country="US", origin="ALL", row=row, intermediate=float(direct.sum()),
                        **{f"fd_{c}": float(Fd.iloc[i][c]) for c in fd_cols}, final_share=float(fdem[i] / tot_use[i]) if tot_use[i] else float("nan")))

use = pd.DataFrame(use_rows)
use.to_csv(OUT / "row_use.csv", index=False, float_format="%.6g")
pd.DataFrame(fd_rows).to_csv(OUT / "row_final_demand.csv", index=False, float_format="%.6g")
vago = pd.DataFrame(va_rows)
vago.to_csv(OUT / "va_go.csv", index=False, float_format="%.6g")

# ---------------------------------------------------------------- the join: input x country x industry
ir = pd.DataFrame(input_rows)
ir["table_key"] = ir["table"].map({"ICIO": "ICIO2023", "BEA2017": "BEA2017"})
parts = []
for inp in inputs:
    iid = inp["input_id"]
    rows = ir[ir.input_id == iid]
    for _, r in rows.iterrows():
        u = use[(use.table == r.table_key) & (use.row == r.row) & (use.variant.isin(["io_row", f"usgs_set:{iid}"]))].copy()
        u["variant"] = u["variant"].str.replace(f":{iid}", "", regex=False)
        u.insert(0, "input_id", iid)
        u["row_weight"] = r.weight
        parts.append(u)
mp = pd.concat(parts, ignore_index=True)
# an input in several rows: weight each row's shares by the row's weight (number of HS lines; not trade values, which RT3 holds)
for c in ("direct_share", "embodied_final_share", "embodied_gross_share"):
    mp[c + "_w"] = mp[c] * mp["row_weight"]
agg = (mp.groupby(["input_id", "table", "year", "country", "origin", "variant", "industry", "industry_name"], as_index=False)
         .agg(rows=("row", lambda s: ";".join(sorted(set(s)))), direct_share=("direct_share_w", "sum"),
              embodied_final_share=("embodied_final_share_w", "sum"), embodied_gross_share=("embodied_gross_share_w", "sum")))
agg = agg.merge(vago[["table", "year", "country", "industry", "va_go_ratio"]], on=["table", "year", "country", "industry"], how="left")
agg.to_csv(OUT / "mapping.csv", index=False, float_format="%.6g")
cov = agg.groupby(["input_id", "table", "year", "country"]).size().unstack("country").fillna(0).astype(int)
checks.append("coverage (industries with a non-zero share, per input, table and country):\n" + cov.to_string())
s = agg.groupby(["input_id", "table", "year", "country", "origin", "variant"])[["direct_share", "embodied_final_share", "embodied_gross_share"]].sum()
checks.append(f"share sums per input x table x country x origin x variant: min {s.min().min():.6f}, max {s.max().max():.6f} "
              f"(0 where a row sells nothing to the country)")
checks.append(f"all shares finite: {bool(np.isfinite(agg[['direct_share', 'embodied_final_share', 'embodied_gross_share']].to_numpy()).all())}")
(OUT / "checks.txt").write_text("\n".join(checks) + "\n")
print("\n".join(checks[:12]))
print(f"rows: input_rows {len(ir)}, row_use {len(use)}, mapping {len(agg)}, va_go {len(vago)}")
