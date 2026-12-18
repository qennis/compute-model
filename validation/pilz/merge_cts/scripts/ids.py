"""IDS.csv: every id in comparison.csv / comparison.txt and its kind (evidence / derivation / parameter / grid key), checked
against the release-tree tables. usage: ids.py TREE GRID_DIR PACK OUT NAMED_STATES_CSV"""
import csv, re, sys, glob
from pathlib import Path
if len(sys.argv) != 6 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if sys.argv[1:2] in (["-h"], ["--help"]) else 2)
TREE, GRID, PACK, OUT, CHECKS = (Path(a).expanduser() for a in sys.argv[1:6])
ev = {r["evidence_id"] for r in csv.DictReader(open(TREE / "evidence/tables/evidence.csv"))}
der = {r["param_id"] for r in csv.DictReader(open(TREE / "evidence/tables/derivations.csv"))}
params = set()
for f in glob.glob(str(TREE / "params*/*.csv")) + glob.glob(str(TREE / "library/params/*.csv")):
    for r in csv.DictReader(open(f)):
        if "param" in r:
            params.add(r["param"])
points = {r["point"] for r in csv.DictReader(open(GRID / "CTS_COMPARISON.csv"))}
lines = {"rented_abroad", "smuggled"}
text = (PACK / "comparison.csv").read_text() + (PACK / "comparison.txt").read_text()
text = re.sub(r"-\s*\n\s*\|", "", text)            # nothing joined across wrapped cells: ids are read from the CSV below
found = {}
for r in csv.DictReader(open(PACK / "comparison.csv")):
    for col, t in r.items():
        if col == "row_id":
            continue
        for m in re.finditer(r"\b[A-Z][A-Z0-9]*(?:-[A-Za-z0-9]+)+\b", t):
            if re.search(r"\d", m.group(0)):
                found.setdefault(m.group(0), set()).add(r["row_id"])
        for m in re.finditer(r"\b([A-Z][A-Z0-9]*-)(\d{3})((?:/\d{3})+)", t):
            for suf in m.group(3).split("/")[1:]:
                found.setdefault(m.group(1) + suf, set()).add(r["row_id"])
        for name in ("GRID line rented_abroad", "GRID line smuggled"):
            if name in t:
                found.setdefault(name.split()[-1], set()).add(r["row_id"])
        for name, key in (("'both all'", "both all"), ("parts_dry", "parts_dry"), ("m = 0.64", "m = 0.64 (CTS-implied)"),
                          ("headline (m = 0)", "(headline) realloc_none"), ("fade_form reach", "fade_form reach")):
            if name in t:
                found.setdefault("NS:" + key, set()).add(r["row_id"])
        for m in re.finditer(r"\b[a-z][a-z0-9_]*(?:\.[A-Za-z0-9_]+)+\b", t):
            found.setdefault(m.group(0), set()).add(r["row_id"])
        for m in re.finditer(r"\bgrid-\d{8}r?-[0-9a-f]{8}\b", t):
            found.setdefault("RUN:" + m.group(0), set()).add(r["row_id"])
        for m in re.finditer(r"\b(?:china|us|west)\|[a-z0-9_]+", t):
            found.setdefault(m.group(0), set()).add(r["row_id"])
# expand shorthand: "-015" style suffixes after a full id, and ranges written as x.2021-2024
def expand(i):
    m = re.match(r"(litho_cn\.vintage\.)(\d{4})-(\d{4})$", i)
    if m:
        return [f"{m.group(1)}{y}" for y in range(int(m.group(2)), int(m.group(3)) + 1)]
    return [i]
rows = []
for i, rids in sorted(found.items()):
    for j in expand(i):
        if j.startswith("RUN:"):
            run = j[4:]
            hit = [str(q.relative_to(TREE)) for q in list(TREE.glob("results/*.csv")) + [TREE / "grid/GRID_MANIFEST.json"]
                   if run in q.read_text(errors="ignore")]
            rows.append(dict(id=run, kind=("grid run id (named in " + ", ".join(hit) + ")") if hit else "UNRESOLVED",
                             rows=";".join(sorted(rids)), as_written=run)); continue
        if j.startswith("NS:"):
            st = {x["state"] for x in csv.DictReader(open(CHECKS))}
            kind = ("named state (re-freeze checks NAMED_STATES.csv)" if j[3:] in st else
                    "model setting (grid combo flag)" if j[3:] == "fade_form reach" else "UNRESOLVED")
            rows.append(dict(id=j[3:], kind=kind, rows=";".join(sorted(rids)), as_written=i)); continue
        if j.endswith(".csv"):
            hits = [q for q in TREE.rglob(Path(j).name) if ".git" not in q.parts]
            rows.append(dict(id=j, kind="release file (" + ", ".join(str(q.relative_to(TREE)) for q in hits) + ")" if hits else "UNRESOLVED",
                             rows=";".join(sorted(rids)), as_written=i)); continue
        kind = ("evidence" if j in ev else "parameter+derivation" if j in params and j in der else "parameter" if j in params
                else "derivation" if j in der else "grid key (CTS_COMPARISON point)" if j in points else "grid key (GRID line)"
                if j in lines else "UNRESOLVED")
        rows.append(dict(id=j, kind=kind, rows=";".join(sorted(rids)), as_written=i))
# shorthand suffix ids written as ", -015" after a full id
for r in csv.DictReader(open(PACK / "comparison.csv")):
    for col, t in r.items():
        for m in re.finditer(r"\b([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*?)-(\d{3})((?:, -\d{3})+)", t):
            for suf in re.findall(r"-(\d{3})", m.group(3)):
                j = f"{m.group(1)}-{suf}"
                rows.append(dict(id=j, kind="evidence" if j in ev else "UNRESOLVED", rows=r["row_id"], as_written=m.group(0)))
merged = {}
for r in rows:
    m = merged.setdefault(r["id"], dict(r, rows=set()))
    m["rows"] |= set(r["rows"].split(";"))
out = [dict(r, rows=";".join(sorted(r["rows"]))) for r in merged.values()]
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "kind", "rows", "as_written"]); w.writeheader(); w.writerows(out)
for r in out:
    print(r["kind"][:12].ljust(12), r["id"], "|", r["rows"])
