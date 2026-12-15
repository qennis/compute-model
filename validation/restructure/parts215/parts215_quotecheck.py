"""D-RS-P215-01b/01c (the capture-manifest rule): for every FADE-215 row and every existing row these checks cite,
(1) the manifest file and its sha256, recomputed by code; (2) a mechanical quote check against the manifest file's extracted text
(whitespace collapsed, quote marks unified; then whitespace removed, for CJK PDFs; then, for evkit JSON-path quotes '$.x.key: v', the
raw JSON form '"key":v'), over every manifest file held for the URL (recaptures included); misses listed, nothing regraded; (3) rows
whose URL has manifest rows but none with a file (a failed fetch; built from the manifest CSVs, D-RS-P215-01f). Every row here is
context only: none supports a value. Writes PARTS215_QUOTECHECK.csv and PARTS215_QUOTECHECK_INPUTS.csv (each manifest CSV and capture
file read, with sha256). Run from the repository root."""

import csv
import glob
import hashlib
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.evkit.extract import extract  # noqa: E402
from pipeline.paths import comms_dir  # noqa: E402

MDIR = Path(os.environ.get("P215_MANIFESTS", str(comms_dir() / "to_mini/captures_2026-12-06")))
norm = lambda u: unquote(u).replace("http://", "https://").replace("://www.", "://").rstrip("/")
MAN, ALL, INPUTS = {}, {}, {}
for f in sorted(glob.glob(str(MDIR / "manifest*.csv"))):
    INPUTS[Path(f).name] = ("manifest CSV", hashlib.sha256(Path(f).read_bytes()).hexdigest())
    for m in csv.DictReader(open(f, encoding="utf-8")):
        k = norm(m["url"])
        ALL.setdefault(k, []).append(m)
        if k not in MAN or (not MAN[k]["file"] and m["file"]):
            MAN[k] = m
FAILED_ONLY = {k for k, v in ALL.items() if not any(m["file"] for m in v)}
E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
D = ROOT / "validation/restructure/parts215"
cited = [r["evidence_id"] for r in csv.DictReader(open(D / "PARTS215_POINTERS.csv", encoding="utf-8")) if r["evidence_id"]]
ids = [i for i in E.evidence_id if i.startswith("FADE-215-")] + cited
Q = str.maketrans({"“": '"', "”": '"', "„": '"', "「": '"', "」": '"', "‘": "'", "’": "'", "＂": '"'})
ws = lambda s: re.sub(r"\s+", " ", s.translate(Q)).strip()
nows = lambda s: re.sub(r"\s+", "", s.translate(Q))
TXT = {}
out = []
for i in ids:
    r = E[E.evidence_id == i].iloc[0]
    u, q = r.url, r.quote
    row = dict(
        evidence_id=i,
        grade=r.grade,
        url=u,
        manifest_file="",
        sha256="",
        sha256_recomputed_ok="",
        quote_check="",
        manifest_failed_only="yes" if u and norm(u) in FAILED_ONLY else "no",
        supports_a_value="no (context only)",
    )
    m = MAN.get(norm(u)) if u else None
    if "Manifest content match:" in r.notes or "sha256 recomputed by code" in r.notes:
        f = re.search(r"sourcing/captures_2026-12-06/(\S+)|Manifest files \(sha256 recomputed by code\): (\S+)", r.notes)
        fn = f.group(1) or f.group(2)
        mm = next((v for vs in ALL.values() for v in vs if v["file"] == fn), None)
        sha = hashlib.sha256((MDIR / fn).read_bytes()).hexdigest()
        INPUTS[fn] = ("capture file", sha)
        ok = mm is not None and sha == mm["sha256"]
        row.update(
            manifest_file=f"sourcing/captures_2026-12-06/{fn}",
            sha256=mm["sha256"] if mm else "",
            sha256_recomputed_ok=str(ok).lower(),
            quote_check="value matched by code in a manifest file (content match; D-RS-P215-01d)",
        )
    elif not u:
        row["quote_check"] = "no URL (not a web source in a manifest)"
    elif m is None:
        row["quote_check"] = "URL not in a manifest"
    elif not m["file"]:
        row["quote_check"] = f"manifest row without a file ({m['method']}, http {m['http']})"
    else:
        res = None
        for mm in [x for x in ALL[norm(u)] if x["file"]]:
            data = (MDIR / mm["file"]).read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            INPUTS[mm["file"]] = ("capture file", sha)
            if mm["file"] not in TXT:
                try:
                    TXT[mm["file"]] = extract(data, mm["content_type"], mm["url"]).full_text()
                except Exception:  # noqa: BLE001
                    TXT[mm["file"]] = ""
            t = TXT[mm["file"]]
            st = "MISS"
            if not q:
                st = "no quote on the row"
            elif ws(q) in ws(t):
                st = "match (whitespace and quote marks normalised)"
            elif nows(q) in nows(t):
                st = "match after removing whitespace (PDF / CJK spacing)"
            else:
                j = re.match(r"^\$\.[\w\[\]\.]*?\.?(\w+): (.+)$", q)
                if j and f'"{j.group(1)}":{j.group(2)}' in data.decode("utf-8", "replace"):
                    st = "match in raw JSON form (evkit JSON-path quote)"
            cand = (mm, sha, st)
            if res is None or (st != "MISS" and res[2] == "MISS"):
                res = cand
            if st != "MISS":
                break
        mm, sha, st = res
        row.update(
            manifest_file=f"sourcing/captures_2026-12-06/{mm['file']}",
            sha256=mm["sha256"],
            sha256_recomputed_ok=str(sha == mm["sha256"]).lower(),
            quote_check=st,
        )
    out.append(row)
with open(D / "PARTS215_QUOTECHECK.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
df = pd.DataFrame(out)
df["set"] = df.evidence_id.str.startswith("FADE-215-").map({True: "FADE-215 (added)", False: "cited"})
print(df.groupby(["set", "quote_check"]).size().to_string())
with open(D / "PARTS215_QUOTECHECK_INPUTS.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["input", "kind", "sha256"])
    for k in sorted(INPUTS):
        w.writerow([k, *INPUTS[k]])
print(
    "sha256 mismatches:",
    (df.sha256_recomputed_ok == "false").sum(),
    "| failed-only URLs:",
    (df.manifest_failed_only == "yes").sum(),
    "| inputs recorded:",
    len(INPUTS),
)
print("MISS:", ";".join(df[df.quote_check == "MISS"].evidence_id))
