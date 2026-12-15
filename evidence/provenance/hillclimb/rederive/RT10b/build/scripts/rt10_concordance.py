"""RT10 (deviation D292), as fixed in RT10b: published end-use splits per material -> industries of the I-O tables RT2b used.

Inputs (build/in/):
  splits.csv       every published end-use split, one row per category, with its evidence id (RT10-, RT10b- or an existing id);
                   written by rt10b_splits.py from RT10's
  assign.csv       which split serves each input x country x variant ('main' = the D292 rule; 'alt_*' = the other published split,
                   shown beside), the basis flag (COUNTRY, COUNTRY_DEMAND, JP_ONE_USE_READING, EU_FOR_NL, WORLD, EU_AS_WORLD,
                   US_AS_WORLD, MATERIAL_PROXY, NONE) and whether the input is a controlled element; written by make_assign.py
  concordance.csv  end-use category -> industry code per table, weight, source (USGS, USGS_PGM, EU_Tn, MIC2020_DEF, CENSUS_RT2-035,
                   WRITER; see rt10b_fix_concordance.py), flags (WRITER, EQUAL_WEIGHT, BY_ANALOGY, CHAIN_TO_MAGNETS)
  ranges.csv       low/high rules for borrowed shares (rt10b_ranges.py); cells without a rule take DEFAULT_RULE below
  usgs_enduse_naics_feb2021.csv, naics_to_bea_2017.csv, industries_*.csv (RT2b's industry lists)
Tables: US -> BEA2017_detail; JP -> JP2020_basic (MIC 2020); NL, KR, TW -> ICIO2023.
Outputs (build/out/): enduse_shares.csv (share, low, high per end use), industry_shares.csv (views first_user and chained, with
low/high), coverage.csv, checks.txt. No threshold, no pricing, no ranking: rows are written in a fixed order.
Coverage (RT10b): a contribution counts as 'cited' only when its row has neither WRITER nor EQUAL_WEIGHT (USGS lists industries
without amounts, so equal weights are the writer's); BY_ANALOGY rows count as cited and are reported separately.
Run from the repo root: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/RT10b/build/scripts/rt10_concordance.py
"""
import csv, sys
from collections import defaultdict
from pathlib import Path

B = Path(__file__).resolve().parent.parent
IN, OUT = B / "in", B / "out"
TABLE = {"US": "BEA2017_detail", "JP": "JP2020_basic", "NL": "ICIO2023", "KR": "ICIO2023", "TW": "ICIO2023"}
IND_FILE = {"BEA2017_detail": "industries_BEA2017_detail.csv", "JP2020_basic": "industries_JP2020_basic.csv", "ICIO2023": "industries_ICIO2023_row.csv"}
BORROWED = {"WORLD", "EU_FOR_NL", "EU_AS_WORLD", "US_AS_WORLD", "MATERIAL_PROXY", "COUNTRY_DEMAND"}
checks, errors = [], []

def rd(name):
    with open(IN / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

names = {t: {r["industry"]: r["industry_name"] for r in rd(f)} for t, f in IND_FILE.items()}
n2b = defaultdict(set)
for r in rd("naics_to_bea_2017.csv"):
    if r["BEA_2017_Detail_Code"] in names["BEA2017_detail"]:
        n2b[r["NAICS_2012_Code"].strip()].add(r["BEA_2017_Detail_Code"])
usgs_naics = {r["naics_code"].strip() for r in rd("usgs_enduse_naics_feb2021.csv")}

conc = defaultdict(lambda: defaultdict(float)); msrc = defaultdict(lambda: defaultdict(set)); mflag = defaultdict(lambda: defaultdict(set))
contrib = defaultdict(list)  # (eu, table) -> [(code, weight, flags)] per concordance row, for coverage
for r in rd("concordance.csv"):
    eu, t, ct, code, w = r["end_use"], r["table"], r["code_type"], r["code"].strip(), float(r["weight"])
    fl = {f for f in r["flag"].split(";") if f}
    if ct == "NAICS":
        if r["source"] in ("USGS", "USGS_PGM") and code not in usgs_naics:
            errors.append(f"concordance {eu}: NAICS {code} cited to {r['source']} but absent from the USGS mapping")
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
        msrc[(eu, t)][c].add(r["source"]); mflag[(eu, t)][c].update(fl)
        contrib[(eu, t)].append((c, x, fl))
for k, d in conc.items():
    s = sum(d.values())
    if abs(s - 1) > 1e-6: errors.append(f"concordance {k}: weights sum to {s}")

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
    else:
        norm[sid] = {r["end_use"]: float(r["value"]) / tot for r in rows}
        checks.append(f"split {sid}: {'/'.join(sorted(units))} normalised by their sum {tot:g}")

assign = rd("assign.csv")
amap = {(a["input_id"], a["country"], a["variant"]): a for a in assign}
ranges = rd("ranges.csv")

def rng(inp, c, variant, basis, eu, sh, sid):
    """(low, high, grade, basis text) for one end-use share"""
    if eu == "other":
        return sh, sh, "", "unallocated: no range"
    cands = [r for r in ranges if r["input_id"] == inp and r["variant"] == variant and (r["countries"] == "*" or c in r["countries"].split(";"))]
    for r in cands:
        lo, hi = float(r["low"]), float(r["high"])
        if r["end_use"] == eu:
            if r["mode"] == "add": lo, hi = sh + lo, sh + hi
            elif r["mode"] == "mul": lo, hi = sh * lo, sh * hi
            return max(0.0, min(lo, sh)), min(1.0, max(hi, sh)), r["range_grade"], f"{r['basis']}: {r['reason']}"
        if r["end_use"] == "*nonmagnet" and eu != "re:magnets":
            m = float(r["reason"].split("(1-")[2].split(")")[0])
            return sh * (1 - 0.95) / (1 - m), sh, r["range_grade"], f"{r['basis']}: {r['reason']}"
    if basis not in BORROWED:
        return sh, sh, "", f"{basis}: the country's own split, not widened" if basis == "COUNTRY" else f"{basis}: no rule"
    if sh >= 0.40:
        return max(0.0, sh - 0.25), min(1.0, sh + 0.25), "C", "default rule, leading category: +/-0.25 (upper quartile of 17 measured gaps, VERIFY.md section 4)"
    if sh >= 0.20:
        return max(0.0, sh - 0.16), min(1.0, sh + 0.16), "C", "default rule, main category: +/-0.16 (median of 17 measured gaps, VERIFY.md section 4)"
    return sh * 0.5, min(1.0, sh * 2), "D", "default rule, minor category: 0.5x to 2x (judgement, grade D)"

def industry_shares(sid, table, val):
    """first-user industry shares for one split in one table: {code: [share, low, high, end_uses, sources, flags]}; val: {eu: (sh, lo, hi)}"""
    out = defaultdict(lambda: [0.0, 0.0, 0.0, set(), set(), set()])
    for eu, (sh, lo, hi) in val.items():
        if eu == "other":
            o = out["UNALLOCATED"]; o[0] += sh; o[1] += lo; o[2] += hi; o[3].add(eu); continue
        if (eu, table) not in conc:
            errors.append(f"no concordance for {eu} in {table} (split {sid})"); continue
        for code, w in conc[(eu, table)].items():
            o = out[code]; o[0] += sh * w; o[1] += lo * w; o[2] += hi * w; o[3].add(eu); o[4].update(msrc[(eu, table)][code]); o[5].update(mflag[(eu, table)][code])
    return out

enduse_rows, ind_rows, cov_rows = [], [], []
for a in assign:
    inp, c, var, sid, basis = a["input_id"], a["country"], a["variant"], a["split_id"], a["basis_flag"]
    t = TABLE[c]
    if not sid:
        cov_rows.append([inp, c, var, a["controlled"], "", basis, t, "", "", "", "", "", "", "", "", 0, a["note"]]); continue
    val = {}
    for r in splits[sid]:
        sh = norm[sid][r["end_use"]]
        lo, hi, g, why = rng(inp, c, var, basis, r["end_use"], sh, sid)
        val[r["end_use"]] = (sh, lo, hi)
        enduse_rows.append([inp, c, var, a["controlled"], sid, basis, r["geo"], r["end_use"], f"{sh:.6f}", f"{lo:.6f}", f"{hi:.6f}", g, why, r["basis"], r["year"], r["evidence_id"]])
    first = industry_shares(sid, t, val)
    chained = defaultdict(lambda: [0.0, 0.0, 0.0, set(), set(), set()])
    for code, (sh, lo, hi, eus, src, fl) in first.items():
        if "CHAIN_TO_MAGNETS" in fl and inp != "magnets":
            ma = amap[("magnets", c, "main")]; ms = ma["split_id"]
            mval = {e: (v, v, v) for e, v in norm[ms].items()}  # magnet application shares at their central values
            mshares = industry_shares(ms, t, mval); mtot = sum(v[0] for v in mshares.values())
            for mcode, (msh, _, _, meus, msrc2, mfl) in mshares.items():
                o = chained[mcode]; k = msh / mtot
                o[0] += sh * k; o[1] += lo * k; o[2] += hi * k; o[3].update(eus | meus); o[4].update(src | msrc2); o[5].update(fl | mfl | {"CHAINED"})
        else:
            o = chained[code]; o[0] += sh; o[1] += lo; o[2] += hi; o[3].update(eus); o[4].update(src); o[5].update(fl)
    for view, d in (("first_user", first), ("chained", chained)):
        for code in sorted(d):
            sh, lo, hi, eus, src, fl = d[code]
            fl = set(fl) | ({basis} if basis != "COUNTRY" else set())
            ind_rows.append([inp, c, var, a["controlled"], t, view, code, names[t].get(code, "share of the split with no stated use"), f"{sh:.6f}", f"{lo:.6f}", f"{min(hi, 1.0):.6f}",
                             ";".join(sorted(eus)), ";".join(sorted(src)), ";".join(sorted(fl)), sid, basis])
    tot = sum(v[0] for v in first.values()); un = first.get("UNALLOCATED", [0.0])[0]
    wr = eqw = ana = 0.0
    for eu, (sh, _, _) in val.items():
        if eu == "other": continue
        for code, w, fl in contrib[(eu, t)]:
            x = sh * w
            if "WRITER" in fl or "EQUAL_WEIGHT" in fl:
                wr += x
                if "WRITER" not in fl: eqw += x
            elif "BY_ANALOGY" in fl:
                ana += x
    cited = max(0.0, tot - un - wr)
    cov_rows.append([inp, c, var, a["controlled"], sid, basis, t, f"{tot:.6f}", f"{tot - un:.6f}", f"{un:.6f}", f"{cited:.6f}", f"{ana:.6f}", f"{wr:.6f}", f"{eqw:.6f}",
                     "chained" if any("CHAIN_TO_MAGNETS" in v[5] for v in first.values()) and inp != "magnets" else "", sum(1 for k in first if k != "UNALLOCATED"), a["note"]])

OUT.mkdir(exist_ok=True)
def wr_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)
wr_csv("enduse_shares.csv", ["input_id", "country", "variant", "controlled", "split_id", "basis_flag", "split_geo", "end_use", "share", "low", "high", "range_grade", "range_basis", "basis", "year", "evidence_id"], enduse_rows)
wr_csv("industry_shares.csv", ["input_id", "country", "variant", "controlled", "table", "view", "industry", "industry_name", "share", "low", "high", "end_uses", "concordance_sources", "flags", "split_id", "basis_flag"], ind_rows)
wr_csv("coverage.csv", ["input_id", "country", "variant", "controlled", "split_id", "basis_flag", "table", "split_total", "allocated", "unallocated", "allocated_by_cited_concordance",
                        "of_which_by_analogy", "allocated_by_writer_reading_or_equal_weight", "of_which_equal_weight_on_cited_codes", "magnet_chain", "n_industries", "note"], cov_rows)
sums = defaultdict(float)
for r in ind_rows: sums[(r[0], r[1], r[2], r[5])] += float(r[8])
tots = {(r[0], r[1], r[2]): float(r[7]) for r in cov_rows if r[7] != ""}
for (i, c, v, vw), s in sums.items():
    if abs(s - tots[(i, c, v)]) > 1e-5:
        errors.append(f"{i} {c} {v} {vw}: industry shares sum {s} != split total {tots[(i, c, v)]}")
for r in enduse_rows:
    if not (float(r[9]) - 1e-9 <= float(r[8]) <= float(r[10]) + 1e-9): errors.append(f"range does not cover the share: {r[:8]}")
checks.append(f"input x country x variant cells: {len(cov_rows)}; with a split: {len(tots)}; without (NONE): {len(cov_rows) - len(tots)}")
checks.append(f"industry rows written: {len(ind_rows)}")
with open(OUT / "checks.txt", "w") as f:
    f.write("\n".join(checks + [f"ERRORS: {len(errors)}"] + errors) + "\n")
print("\n".join(checks[-2:]), f"errors {len(errors)}", *errors[:20], sep="\n")
sys.exit(1 if errors else 0)
