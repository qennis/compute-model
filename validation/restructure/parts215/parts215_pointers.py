"""D-RS-P215-01 / -01b: PARTS215_POINTERS.csv: items of the spare-parts briefing already in the evidence table (a
pointer, not a second row), and each cited existing row's manifest status (the capture-manifest rule). Report only. Run from the root."""

import csv
import glob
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
MAN, ALL = {}, {}
for f in sorted(glob.glob(str(MDIR / "manifest*.csv"))):
    for m in csv.DictReader(open(f, encoding="utf-8")):
        k = norm(m["url"])
        ALL.setdefault(k, []).append(m)
        if k not in MAN or (not MAN[k]["file"] and m["file"]):
            MAN[k] = m
E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
P = [  # (file item, existing id(s), kind)
    ("1.1 China imports 848690 from NL, USD 112m (2022) -> 275m (2025)", "B17-007", "pointer: dollar ends in its notes; the captured series is FADE-215 (new)"),
    ("1.2 Eurostat NL->CN 848690 annual 2022-2025 (EUR 143m, 228m, 318m, 367m)", "B17-012", "pointer: no second row for 2022-25"),
    (
        "1.4 SCMP Oct 2026 / CTS: 343 immersion DUV at Chinese-owned fabs",
        "B17-023",
        "loose pointer: 343 only in its value column (312|343|383), not the SCMP / CTS wording",
    ),
    (
        "Bottom line 4(a) chamber / LNM life 7-12 months (Cymer, Gigaphoton)",
        "FADE-204-10-f1;FADE-204-11-f1;FADE-204-12-f1;FADE-208-01-f1;FADE-208-02-f1;FADE-208-05-f1",
        "pointer",
    ),
    ("Bottom line 4(b) wafer tables replaced 'after months' (Sensors 26:3650)", "W1-171", "pointer"),
    ("Wafer tables, clamps, reticle chucks by ASML Berlin (Germany)", "B17-058", "pointer"),
    ("Bottom line 4(d) lens elements 3-5 years (TSMC China patent)", "FADE-203-01", "pointer"),
    ("Light sources Cymer (US) / Gigaphoton (JP): US and JP levers, not Dutch", "B17-050;B17-059", "pointer"),
    ("Immersion hood makers (ASML, TNO, Entegris)", "B17-054", "pointer"),
    ("ASML China warehouses 11 -> 15, repair centre", "FADE-203-15;B17-048", "pointer"),
    ("YMTC after 2022: ESC constraint", "FADE-203-12", "pointer"),
    ("3 Reuters 10 Sep 2024: ASML needs a licence for spare parts and software", "W4-046", "pointer"),
    ("3 Kamervragen 4 Oct 2024, Vraag 4: a licence requirement is not a ban", "AL-NL-10", "pointer"),
    ("3 Bloomberg 29 Aug 2024: licences likely not renewed", "W4-093", "pointer"),
    (
        "3 theinference: NL calls MATCH's extraterritorial reach unacceptable",
        "Q8-R3-037",
        "loose pointer: the cabinet's stance (own words, A); the '150 days to align' sentence is not covered and not ingested",
    ),
    ("3 ASML installed-base revenue EUR 8,193.0m (2025)", "W2-004", "pointer (annual report, A)"),
    ("4.4 FT Sep 2026: Zeiss lenses via China's secondary market", "W4-048", "pointer"),
    ("4.6 FT Dec 2025: secondary-market stage, lenses, sensors", "B15-022;B15-014", "pointer"),
    (
        "4.6 CITIC 10 Mar 2025: ASML China procurement team (local sourcing)",
        "",
        "NOT FOUND as an evidence row (file says 'in the repo'); not ingested (no source in the file)",
    ),
    ("Tajerian TU/e 2016: wafer-table cleaning ~2% availability", "", "NOT FOUND as an evidence row; not ingested (no URL in the file)"),
    ("FT Sep 2026: CXMT / YMTC hold three years of scanners", "", "NOT FOUND as an evidence row; not ingested (no URL in the file)"),
    ("Trouw on Russia (earlier briefing on fabs without OEM service)", "P2S-067;RMK-019", "pointer"),
    (
        "1.1 German-origin 848690 peaked at USD 160m in 2023",
        "FADE-215-116",
        "INGESTED (D-RS-P215-01d): 2021-25 series from main's tariff-line files; the peak holds within 2021-25",
    ),
    (
        "1.1 Korea 848690, 2019-2025",
        "",
        "NOT INGESTED (disclosed, PF-04): 2021-25 are in main's tariff-line files (manifest_main.csv); 2019-20 have no captured source",
    ),
    ("1.1 Germany 848690, 2019-2020", "", "NOT INGESTED: no captured source"),
    (
        "1.1 US / Japan / World 848690, 2019, 2020, 2022-2024",
        "",
        "NOT INGESTED (disclosed, PF-04): 2022-24 are in main's tariff-line files; 2019-20 have no captured source",
    ),
]
CITED = [
    "P2A-032",
    "P2A-045",
    "B5-009",
    "B5-010",
    "P2S-068",
    "RLI-001",
    "P1A-018",
    "RFL-004",
    "RCN2-014",
    "TD-001",
    "RLI-025",
    "B12-068",
    "B17-049",
    "B17-051",
    "B17-055",
    "B17-056",
    "B17-057",
    "B17-003",
]
out = []


def status(i):
    """(file, sha256, status) of an evidence row's manifest capture."""
    if i not in E.index:
        return ("", "", "id not in evidence.csv")
    u = E.loc[i, "url"]
    if not u:
        if "sha256 recomputed by code" in E.loc[i, "notes"]:
            return ("", "", "no URL; value computed by code from manifest files named in its notes (verified)")
        return ("", "", "no URL on the row: not in a manifest (flagged for this report)")
    m = MAN.get(norm(u))
    if m is None:
        return ("", "", "URL not in a manifest (flagged for this report)")
    if not m["file"]:
        return ("", "", f"manifest row {m['method']} (http {m['http']}), no file (flagged)")
    q = E.loc[i, "quote"]
    if q:  # the same mechanical check as parts215_quotecheck.py, over every manifest file held for the URL (recaptures included)
        Q = str.maketrans({"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"})
        ws = lambda x: re.sub(r"\s+", " ", x.translate(Q)).strip()
        for mm in [x for x in ALL[norm(u)] if x["file"]]:
            t = extract((MDIR / mm["file"]).read_bytes(), mm["content_type"], mm["url"]).full_text()
            if ws(q) in ws(t) or re.sub(r"\s+", "", q.translate(Q)) in re.sub(r"\s+", "", t.translate(Q)):
                return (f"sourcing/captures_2026-12-06/{mm['file']}", mm["sha256"], "in manifest")
        return (f"sourcing/captures_2026-12-06/{m['file']}", m["sha256"], "in manifest, quote MISS (file does not hold the quote)")
    return (f"sourcing/captures_2026-12-06/{m['file']}", m["sha256"], "in manifest")


for item, ids, kind in P:
    for i in ids.split(";") if ids else [""]:
        f, sh, st = status(i) if i else ("", "", "")
        out.append(
            dict(
                kind="pointer",
                file_item=item,
                evidence_id=i,
                grade=E.loc[i, "grade"] if i in E.index else "",
                note=kind,
                manifest_file=f,
                sha256=sh,
                manifest_status=st,
            )
        )
for i in CITED:
    f, sh, st = status(i)
    out.append(
        dict(
            kind="cited in checks",
            file_item="",
            evidence_id=i,
            grade=E.loc[i, "grade"] if i in E.index else "",
            note="",
            manifest_file=f,
            sha256=sh,
            manifest_status=st,
        )
    )
with open(ROOT / "validation/restructure/parts215/PARTS215_POINTERS.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
for r in out:
    print(r["evidence_id"], r["grade"], r["manifest_status"][:60])
