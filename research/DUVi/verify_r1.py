"""Verifier V's checks of R1's step 1, 2 and 5 files (DUVi-V, pass 1).

Run from the repository root:  PYTHONPATH=. python research/DUVi/verify_r1.py
Reads R1's files from git (branch duvi-r1, commit given below), the PDF (via pdftotext), params/ and the evidence tables.
Prints every check; research/DUVi/verification_R1.md reports them.
"""

import glob
import io
import re
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R1 = "9ba0635"  # duvi-r1 head checked in pass 1
PDF = ROOT / "sourcing/CTS_DUV_2026.pdf"
REPORT_SOURCES = {"L-47085e986e", "L-5a0123c546", "L-81b655d020", "S-5cdfb0ec5e"}  # the report itself (pdf, text, web)
NAMES_CTS = re.compile(r"\bCTS\b|Brown and Khan|Brown & Khan|CTS_DUV|Statecraft", re.I)


def r1_csv(name: str) -> pd.DataFrame:
    txt = subprocess.run(["git", "show", f"{R1}:research/DUVi/{name}"], cwd=ROOT, capture_output=True, text=True, check=True)
    return pd.read_csv(io.StringIO(txt.stdout), dtype=str).fillna("")


def norm(s: str) -> str:
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"), (" ", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def page_text(p: int) -> str:
    out = []
    for flag in ([], ["-layout"]):
        r = subprocess.run(["pdftotext", *flag, "-f", str(p), "-l", str(p), str(PDF), "-"], capture_output=True, text=True)
        out.append(norm(r.stdout))
    return " || ".join(out)


def check_quotes(a: pd.DataFrame) -> None:
    print("== 1. assumptions.csv: quote on the cited PDF page, and the numbers of their_value on that page")
    pages = {}
    for _, r in a.iterrows():
        p = int(r.page)
        pages.setdefault(p, page_text(p))
        ok = norm(r.quote) in pages[p]
        miss = [n for n in re.findall(r"\d[\d,.]*\d|\d", r.their_value) if n not in pages[p]]
        print(f"   {r.id:4s} p.{p:<4d} quote {'found' if ok else 'NOT FOUND'}; numbers not on the page: {miss}")


def check_params(a: pd.DataFrame, cts: pd.DataFrame) -> None:
    print("== 2. assumptions.csv: our_value against params/, our_derives_from_cts against cts_derivations.csv")
    vals = {}
    for f in sorted(glob.glob(str(ROOT / "params/*.csv"))):
        t = pd.read_csv(f, dtype=str).fillna("")
        for _, r in t.iterrows():
            vals[r.param] = "|".join(r[c] for c in ("value_low", "value_central", "value_high"))

    def same(x: str, y: str) -> bool:
        def f(v):
            try:
                return float(v)
            except ValueError:
                return v

        return [f(v) for v in x.split("|")] == [f(v) for v in y.split("|")]

    tier = dict(zip(cts.param_id, cts.tier, strict=True))
    bad = 0
    for _, r in a[a.our_param != ""].iterrows():
        v_ok = same(r.our_value_low_central_high, vals.get(r.our_param, "missing"))
        c_ok = (r.our_derives_from_cts == "yes") == (r.our_param in tier)
        bad += (not v_ok) + (not c_ok)
        if not (v_ok and c_ok):
            print(f"   {r.id} {r.our_param}: value {r.our_value_low_central_high} vs {vals.get(r.our_param)}; cts {r.our_derives_from_cts}")
    print(f"   rows with our_param: {(a.our_param != '').sum()}; mismatches: {bad}")


def check_counts(cts: pd.DataFrame) -> None:
    print("== 3. Derivations that cite CTS, under each reading")
    e = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str).fillna("").set_index("evidence_id")
    d = pd.read_csv(ROOT / "evidence/tables/derivations.csv", dtype=str).fillna("")

    def srcs(r):
        return {s.strip() for s in (r.source_id + ";" + r.source_ids_extra).split(";") if s.strip()}

    strict = {i for i, r in e.iterrows() if srcs(r) & REPORT_SOURCES}
    named = {i for i, r in e.iterrows() if srcs(r) & REPORT_SOURCES or NAMES_CTS.search(r.source_title + " " + r.url)}

    def ev(r):
        return {x for x in r.evidence_ids.split(";") if x}

    sets = {
        "reason text names CTS (regex \\bCTS\\b)": set(d[d.reason.str.contains(r"\bCTS\b")].param_id),
        "reads an evidence row whose source is the report itself": {r.param_id for _, r in d.iterrows() if ev(r) & strict},
        "reads a row whose source is or names CTS": {r.param_id for _, r in d.iterrows() if ev(r) & named},
    }
    sets["named rows, or reason text names CTS (R1's reading)"] = sets["reads a row whose source is or names CTS"] | set(
        d[d.reason.str.contains(r"\bCTS\b|Brown|CTS_DUV")].param_id
    )
    memo: dict = {}

    def leads_to_cts(i, seen=()):
        if i in memo:
            return memo[i]
        if i not in e.index or i in seen:
            return False
        hit = i in named or any(leads_to_cts(x.strip(), (*seen, i)) for x in re.split(r"[;,]", e.loc[i].depends_on) if x.strip())
        memo[i] = hit
        return hit

    trans = {r.param_id for _, r in d.iterrows() if any(leads_to_cts(x) for x in ev(r))}
    sets["R1's reading plus evidence that depends_on a CTS row (transitive)"] = sets["named rows, or reason text names CTS (R1's reading)"] | trans
    for k, s in sets.items():
        print(f"   {len(s):3d}  {k}")
    r1 = set(cts.param_id)
    t37 = sets["reason text names CTS (regex \\bCTS\\b)"]
    r1_reading = sets["named rows, or reason text names CTS (R1's reading)"]
    print(f"   R1's cts_derivations.csv: {len(r1)} rows {cts.tier.value_counts().to_dict()}; equal to R1's reading: {r1 == r1_reading}")
    print(
        f"   the 37 are a subset of R1's 63: {t37 <= r1}; in the 63 but not the 37: {len(r1 - t37)}, of them direct: "
        f"{sorted(set(cts[cts.tier == 'direct'].param_id) - t37)}"
    )
    print(f"   added by the transitive reading: {sorted(sets[list(sets)[-1]] - r1)}")


def check_headline() -> None:
    print("== 4. Headline 87 / 153 / 321 (p.108) against Table 45, 2035, Physical ceiling (p.115), and the indigenous column")
    stock, indig, banned = (66, 112, 224), (8, 20, 55), (13, 21, 42)
    print("   stockpile + indigenous + imports banned =", tuple(sum(t) for t in zip(stock, indig, banned, strict=True)), "(published 87 / 153 / 321)")
    # Indigenous tools in 2035 if equivalence came in 2030 and growth were 100% (the 'extreme assumptions' of p.108),
    # half weight in the delivery year (p.119); per-tool output at the mature 1980i level of R1's re-implementation
    # (37.4k 910C-eq a month, 0.613 H100-eq each, 3% a year for nine years).
    for g in (0.30, 0.50, 1.00):
        units = [5, 10, 20]
        while len(units) < 6:
            units.append(units[-1] * (1 + g))
        eff = sum(units[:-1]) + 0.5 * units[-1]
        per_tool = 37.4e3 * 12 * 0.613 * 1.03**9 / 1e6
        print(f"   start 2030, growth {g:.0%}: {eff:6.1f} tool-years in 2035 -> about {eff * per_tool:5.0f} million H100-eq (published column 8 / 20 / 55)")


def main() -> None:
    a = r1_csv("assumptions.csv")
    cts = r1_csv("cts_derivations.csv")
    check_quotes(a)
    check_params(a, cts)
    check_counts(cts)
    check_headline()


if __name__ == "__main__":
    main()
