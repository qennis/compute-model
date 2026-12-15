"""RT10 (deviation D292), as fixed in RT10b and RT10c.
RT10c: the chained view spreads the magnet maker's share over the main magnet split, which is now Roskill 2019 (DECISIONS rule B);
view chained_doe does the same over DOE (sens_doe), the sensitivity; Roskill's 'other NdFeB' (28%) stays an UNALLOCATED row and its
chained amount is reported in coverage.csv (chained_unallocated). Default range: +/-0.25 on every borrowed category of 0.20 or more;
0 to 2x on minor ones (grade D); categories absent from a borrowed split but present in another split of the same input are added at
central 0, low 0, high = that split's share (flag ABSENT_FROM_SPLIT; out/absent_categories.csv). Explicit rules on 'other' rows apply.
Rows whose central sits at an end of its own range carry central_note.
Earlier header (RT10b): published end-use splits per material -> industries of the I-O tables RT2b used.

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

CENTRAL_END = {("re_tb", "re:magnets"), ("re_gd", "re:magnets"), ("re_sc", "sc:sofc")}  # VERIFY.md (RT10b) serious problem 2

def rng(inp, c, variant, basis, eu, sh, sid):
    """(low, high, low_grade, high_grade, range_grade, basis text) for one end-use share"""
    cands = [r for r in ranges if r["input_id"] == inp and r["variant"] == variant and (r["countries"] == "*" or c in r["countries"].split(";"))]
    for r in cands:
        lo, hi = float(r["low"]), float(r["high"])
        if r["end_use"] == eu:
            if r["mode"] == "add": lo, hi = sh + lo, sh + hi
            elif r["mode"] == "mul": lo, hi = sh * lo, sh * hi
            return max(0.0, min(lo, sh)), min(1.0, max(hi, sh)), r["low_grade"], r["high_grade"], r["range_grade"], f"{r['basis']}: {r['reason']}"
        if r["end_use"] == "*nonmagnet" and eu not in ("re:magnets", "other"):
            m = float(r["reason"].split("(1-")[2].split(")")[0])
            return sh * (1 - 0.95) / (1 - m), sh, r["low_grade"], r["high_grade"], r["range_grade"], f"{r['basis']}: {r['reason']}"
    if eu == "other":
        return sh, sh, "", "", "", "unallocated: no range"
    if basis not in BORROWED:
        return sh, sh, "", "", "", f"{basis}: the country's own split, not widened" if basis == "COUNTRY" else f"{basis}: no rule"
    if sh >= 0.20:
        return max(0.0, sh - 0.25), min(1.0, sh + 0.25), "C", "C", "C", "default rule (RT10c), category of 0.20 or more: +/-0.25 (covers 7 of 10 measured gaps of that size and 5 of 5 above 0.40; RT10b VERIFY.md section 5)"
    return 0.0, min(1.0, sh * 2), "D", "D", "D", "default rule (RT10c), minor category: 0 to 2x (judgement, grade D; a minor use may be absent in a country)"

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

# categories absent from a borrowed split: the same input's other splits (any country or variant) give the high end
SUBSUMES = {"re:catalysts": {"re:auto_catalysts", "re:fcc"}, "re:glass_ceramics": {"re:glass", "re:ceramics"},
            "re:phosphors_pigments": {"re:phosphors", "re:pigments"}, "ga:opto": {"ga:lighting"},
            "sb:us_metal_fr": {"sb:fr", "sb:lead_alloys"}, "sb:us_lead_ammo": {"sb:lead_acid"}, "sb:us_nonmetal": {"sb:glass_ceramics", "sb:plastics"}}
NO_ABSENT = {"magnets": "Roskill and DOE are two full application splits with different categories (ranges by explicit rule)",
             "re_compounds": "the JP split is by element, the others by use: categories not comparable",
             "re_metals": "as re_compounds",
             "re_yttrium": "S&P's 'others' names glass and phosphors; the EU 'ceramics' contains S&P's ceramic uses: categories not comparable"}
def related(a, b):
    return a == b or b in SUBSUMES.get(a, ()) or a in SUBSUMES.get(b, ())
absent_rows = []
enduse_rows, ind_rows, cov_rows = [], [], []
for a in assign:
    inp, c, var, sid, basis = a["input_id"], a["country"], a["variant"], a["split_id"], a["basis_flag"]
    t = TABLE[c]
    if not sid:
        cov_rows.append([inp, c, var, a["controlled"], "", basis, t, "", "", "", "", "", "", "", "", "", 0, a["note"]]); continue
    val = {}
    for r in splits[sid]:
        sh = norm[sid][r["end_use"]]
        lo, hi, lg, hg, g, why = rng(inp, c, var, basis, r["end_use"], sh, sid)
        val[r["end_use"]] = (sh, lo, hi)
        cn = ""
        if (inp, r["end_use"]) in CENTRAL_END and var == "main":
            cn = "central at a range end; older or weaker reading (RT10b VERIFY.md serious problem 2): the lead decides the central"
        elif lo < hi and (abs(sh - lo) < 1e-9 or abs(sh - hi) < 1e-9) and r["end_use"] != "other":
            cn = "central at a range end"
        enduse_rows.append([inp, c, var, a["controlled"], sid, basis, r["geo"], r["end_use"], f"{sh:.6f}", f"{lo:.6f}", f"{hi:.6f}", lg, hg, g, why, cn, r["basis"], r["year"], r["evidence_id"]])
    if basis in BORROWED and inp not in NO_ABSENT:
        others = {}
        for a2 in assign:
            if a2["input_id"] == inp and a2["split_id"] and a2["split_id"] != sid:
                for e2, v2 in norm[a2["split_id"]].items():
                    if e2 != "other" and v2 > others.get(e2, (0, ""))[0]:
                        others[e2] = (v2, a2["split_id"])
        for e2, (v2, s2) in sorted(others.items()):
            if any(related(e, e2) for e in val) or (e2, t) not in conc:
                continue
            why = f"absent from the borrowed split {sid}; high end from {s2} ({v2:g}); grade D for the low end 0"
            val[e2] = (0.0, 0.0, v2)
            enduse_rows.append([inp, c, var, a["controlled"], sid, basis, "", e2, "0.000000", "0.000000", f"{v2:.6f}", "D", "C", "D", why, "ABSENT_FROM_SPLIT", "", "", ""])
            absent_rows.append([inp, c, var, sid, e2, f"{v2:g}", s2])
    first = industry_shares(sid, t, val)
    def chain(mvar):
      chained = defaultdict(lambda: [0.0, 0.0, 0.0, set(), set(), set()])
      for code, (sh, lo, hi, eus, src, fl) in first.items():
        if "CHAIN_TO_MAGNETS" in fl and inp != "magnets":
            ma = amap[("magnets", c, mvar)]; ms = ma["split_id"]
            mval = {e: (v, v, v) for e, v in norm[ms].items()}  # magnet application shares at their central values
            mshares = industry_shares(ms, t, mval); mtot = sum(v[0] for v in mshares.values())
            for mcode, (msh, _, _, meus, msrc2, mfl) in mshares.items():
                o = chained[mcode]; k = msh / mtot
                o[0] += sh * k; o[1] += lo * k; o[2] += hi * k; o[3].update(eus | meus); o[4].update(src | msrc2); o[5].update(fl | mfl | {"CHAINED", "CHAINED_" + ms})
        else:
            o = chained[code]; o[0] += sh; o[1] += lo; o[2] += hi; o[3].update(eus); o[4].update(src); o[5].update(fl)
      return chained
    chained = chain("main")
    views = [("first_user", first), ("chained", chained)]
    has_chain = any("CHAIN_TO_MAGNETS" in v[5] for v in first.values()) and inp != "magnets"
    if has_chain:
        views.append(("chained_doe", chain("sens_doe")))
    for view, d in views:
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
    cun = chained.get("UNALLOCATED", [0.0])[0] if has_chain else un
    cov_rows.append([inp, c, var, a["controlled"], sid, basis, t, f"{tot:.6f}", f"{tot - un:.6f}", f"{un:.6f}", f"{cited:.6f}", f"{ana:.6f}", f"{wr:.6f}", f"{eqw:.6f}",
                     "chained (Roskill 2019; DOE in chained_doe)" if has_chain else "", f"{cun:.6f}", sum(1 for k in first if k != "UNALLOCATED"), a["note"]])

OUT.mkdir(exist_ok=True)
def wr_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)
wr_csv("enduse_shares.csv", ["input_id", "country", "variant", "controlled", "split_id", "basis_flag", "split_geo", "end_use", "share", "low", "high", "low_grade", "high_grade", "range_grade", "range_basis", "central_note", "basis", "year", "evidence_id"], enduse_rows)
wr_csv("absent_categories.csv", ["input_id", "country", "variant", "borrowed_split", "end_use", "high_from_record", "record_split"], absent_rows)
wr_csv("industry_shares.csv", ["input_id", "country", "variant", "controlled", "table", "view", "industry", "industry_name", "share", "low", "high", "end_uses", "concordance_sources", "flags", "split_id", "basis_flag"], ind_rows)
wr_csv("coverage.csv", ["input_id", "country", "variant", "controlled", "split_id", "basis_flag", "table", "split_total", "allocated", "unallocated", "allocated_by_cited_concordance",
                        "of_which_by_analogy", "allocated_by_writer_reading_or_equal_weight", "of_which_equal_weight_on_cited_codes", "magnet_chain", "chained_unallocated", "n_industries", "note"], cov_rows)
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
