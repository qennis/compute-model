"""RT10 (deviation D292): published end-use splits per material -> industries of the I-O tables RT2b used.

Inputs (build/in/):
  splits.csv       every published end-use split, one row per category, with its evidence id (RT10-xxx or an existing id)
  assign.csv       which split serves each input x country, and the basis flag (COUNTRY, EU_FOR_NL, WORLD, EU_AS_WORLD,
                   US_AS_WORLD, MATERIAL_PROXY, NONE); written by make_assign.py
  concordance.csv  end-use category -> industry code per table, weight, source (USGS = the USGS end-use to NAICS mapping,
                   Nassar et al. 2020, capture C-77584c7404bf8731, carried to BEA detail by the NAICS-BEA crosswalk, capture
                   C-d7033ae584ed6fe2; EU_Tn = EU CRM 2020 factsheets, table n, capture C-950651ebf05bc369; CENSUS_RT2-035; RT2B_JP_ROWS;
                   WRITER = the writer's reading), flags (WRITER, EQUAL_WEIGHT, CHAIN_TO_MAGNETS)
  usgs_enduse_naics_feb2021.csv, naics_to_bea_2017.csv, industries_*.csv (RT2b's industry lists)
Tables: US -> BEA2017_detail; JP -> JP2020_basic (MIC 2020); NL, KR, TW -> ICIO2023 (industry level, no US-pattern split needed).
Outputs (build/out/): enduse_shares.csv, industry_shares.csv (views first_user and chained), coverage.csv, checks.txt.
No threshold, no pricing, no ranking: rows are written in a fixed order (input, country, view, industry code).
Run from the repo root: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/RT10/build/scripts/rt10_concordance.py
"""
import csv, sys
from collections import defaultdict
from pathlib import Path

B = Path(__file__).resolve().parent.parent
IN, OUT = B / "in", B / "out"
TABLE = {"US": "BEA2017_detail", "JP": "JP2020_basic", "NL": "ICIO2023", "KR": "ICIO2023", "TW": "ICIO2023"}
IND_FILE = {"BEA2017_detail": "industries_BEA2017_detail.csv", "JP2020_basic": "industries_JP2020_basic.csv", "ICIO2023": "industries_ICIO2023_row.csv"}
checks, errors = [], []

def rd(name):
    with open(IN / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

# industry lists (from RT2b's mapping.csv)
names = {t: {r["industry"]: r["industry_name"] for r in rd(f)} for t, f in IND_FILE.items()}

# NAICS 2012 -> BEA 2017 detail (EPA flowsa crosswalk); keep only BEA codes present in RT2b's BEA list
n2b = defaultdict(set)
for r in rd("naics_to_bea_2017.csv"):
    if r["BEA_2017_Detail_Code"] in names["BEA2017_detail"]:
        n2b[r["NAICS_2012_Code"].strip()].add(r["BEA_2017_Detail_Code"])

# USGS mapping: check every NAICS cited as source USGS is in the USGS file (any commodity)
usgs_naics = {r["naics_code"].strip() for r in rd("usgs_enduse_naics_feb2021.csv")}

# concordance -> {(end_use, table): {code: weight}} plus per-code source/flags
conc = defaultdict(lambda: defaultdict(float)); msrc = defaultdict(lambda: defaultdict(set)); mflag = defaultdict(lambda: defaultdict(set))
for r in rd("concordance.csv"):
    eu, t, ct, code, w = r["end_use"], r["table"], r["code_type"], r["code"].strip(), float(r["weight"])
    if ct == "NAICS":
        if r["source"] == "USGS" and code not in usgs_naics:
            errors.append(f"concordance {eu}: NAICS {code} cited to USGS but absent from the USGS mapping")
        bea = sorted(n2b.get(code, []))
        if not bea:
            errors.append(f"concordance {eu}: NAICS {code} has no BEA detail code in RT2b's list"); continue
        if len(bea) > 1: checks.append(f"NAICS {code} -> {len(bea)} BEA codes {bea}: weight split equally")
        targets = [(b, w / len(bea)) for b in bea]
    else:
        if code not in names[t]:
            errors.append(f"concordance {eu}: {t} code {code} not in RT2b's industry list"); continue
        targets = [(code, w)]
    for c, x in targets:
        conc[(eu, t)][c] += x
        msrc[(eu, t)][c].add(r["source"]); mflag[(eu, t)][c].update(f for f in r["flag"].split(";") if f)
for k, d in conc.items():
    s = sum(d.values())
    if abs(s - 1) > 1e-6: errors.append(f"concordance {k}: weights sum to {s}")

# splits
splits = defaultdict(list)
for r in rd("splits.csv"):
    splits[r["split_id"]].append(r)
norm = {}
for sid, rows in splits.items():
    units = {r["unit"] for r in rows}
    tot = sum(float(r["value"]) for r in rows)
    if units <= {"share"}:
        norm[sid] = {r["end_use"]: float(r["value"]) for r in rows}
        checks.append(f"split {sid}: shares as published, sum {tot:.3f}")
    else:  # tonnes or weights: normalised to shares
        norm[sid] = {r["end_use"]: float(r["value"]) / tot for r in rows}
        checks.append(f"split {sid}: {'/'.join(sorted(units))} normalised by their sum {tot:g}")

assign = rd("assign.csv")
amap = {(a["input_id"], a["country"]): a for a in assign}

def industry_shares(split_id, table):
    """first-user industry shares for one split in one table: {code: (share, end_uses, sources, flags)}"""
    out = defaultdict(lambda: [0.0, set(), set(), set()])
    for eu, sh in norm[split_id].items():
        if eu == "other":
            o = out["UNALLOCATED"]; o[0] += sh; o[1].add(eu); continue
        if (eu, table) not in conc:
            errors.append(f"no concordance for {eu} in {table} (split {split_id})"); continue
        for code, w in conc[(eu, table)].items():
            o = out[code]; o[0] += sh * w; o[1].add(eu); o[2].update(msrc[(eu, table)][code]); o[3].update(mflag[(eu, table)][code])
    return out

enduse_rows, ind_rows, cov_rows = [], [], []
for a in assign:
    inp, c, sid, basis = a["input_id"], a["country"], a["split_id"], a["basis_flag"]
    t = TABLE[c]
    if not sid:
        cov_rows.append([inp, c, "", basis, t, "", "", "", "", "", "", 0, a["note"]]); continue
    for r in splits[sid]:
        enduse_rows.append([inp, c, sid, basis, r["geo"], r["end_use"], f"{norm[sid][r['end_use']]:.6f}", r["basis"], r["year"], r["evidence_id"]])
    first = industry_shares(sid, t)
    # chained view: the magnet-maker share is spread over the same country's magnet application split
    chained = defaultdict(lambda: [0.0, set(), set(), set()])
    for code, (sh, eus, src, fl) in first.items():
        if "CHAIN_TO_MAGNETS" in fl and inp != "magnets":
            ms = amap[("magnets", c)]["split_id"]
            mshares = industry_shares(ms, t); mtot = sum(v[0] for v in mshares.values())  # renormalised: published splits round to 0.999-1.001
            for mcode, (msh, meus, msrc2, mfl) in mshares.items():
                o = chained[mcode]; o[0] += sh * msh / mtot; o[1].update(eus | meus); o[2].update(src | msrc2); o[3].update(fl | mfl | {"CHAINED"})
        else:
            o = chained[code]; o[0] += sh; o[1].update(eus); o[2].update(src); o[3].update(fl)
    for view, d in (("first_user", first), ("chained", chained)):
        for code in sorted(d):
            sh, eus, src, fl = d[code]
            fl = set(fl) | ({basis} if basis != "COUNTRY" else set())
            ind_rows.append([inp, c, t, view, code, names[t].get(code, "share of the split with no stated use"), f"{sh:.6f}",
                             ";".join(sorted(eus)), ";".join(sorted(src)), ";".join(sorted(fl)), sid, basis])
    tot = sum(v[0] for v in first.values()); un = first.get("UNALLOCATED", [0.0])[0]
    # writer-read share, counted per (end use, code) contribution, not per industry
    wr = sum(sh * w for eu, sh in norm[sid].items() if eu != "other" for code, w in conc[(eu, t)].items() if "WRITER" in mflag[(eu, t)][code])
    cited = max(0.0, tot - un - wr)  # clip float noise below zero
    cov_rows.append([inp, c, sid, basis, t, f"{tot:.6f}", f"{tot - un:.6f}", f"{un:.6f}", f"{cited:.6f}", f"{wr:.6f}",
                     "chained" if any("CHAIN_TO_MAGNETS" in v[3] for v in first.values()) and inp != "magnets" else "", sum(1 for k in first if k != "UNALLOCATED"), a["note"]])

OUT.mkdir(exist_ok=True)
def wr_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)
wr_csv("enduse_shares.csv", ["input_id", "country", "split_id", "basis_flag", "split_geo", "end_use", "share", "basis", "year", "evidence_id"], enduse_rows)
wr_csv("industry_shares.csv", ["input_id", "country", "table", "view", "industry", "industry_name", "share", "end_uses", "concordance_sources", "flags", "split_id", "basis_flag"], ind_rows)
wr_csv("coverage.csv", ["input_id", "country", "split_id", "basis_flag", "table", "split_total", "allocated", "unallocated", "allocated_by_cited_concordance", "allocated_by_writer_reading", "magnet_chain", "n_industries", "note"], cov_rows)
# checks: each view's shares sum to the split total
sums = defaultdict(float)
for r in ind_rows: sums[(r[0], r[1], r[3])] += float(r[6])
tots = {(r[0], r[1]): float(r[5]) for r in cov_rows if r[5] != ""}
for (i, c, v), s in sums.items():
    if abs(s - tots[(i, c)]) > 1e-5:  # rows are written rounded to 6 decimals
        errors.append(f"{i} {c} {v}: industry shares sum {s} != split total {tots[(i, c)]}")
checks.append(f"input x country cells: {len(cov_rows)}; with a split: {len(tots)}; without (NONE): {len(cov_rows) - len(tots)}")
checks.append(f"industry rows written: {len(ind_rows)}")
with open(OUT / "checks.txt", "w") as f:
    f.write("\n".join(checks + [f"ERRORS: {len(errors)}"] + errors) + "\n")
print("\n".join(checks[-2:]), f"errors {len(errors)}", *errors[:20], sep="\n")
sys.exit(1 if errors else 0)
