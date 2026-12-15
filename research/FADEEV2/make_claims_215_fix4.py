"""Lane parts215 (D-RS-P215-01f): research/FADEEV2/claims_215_fix4.csv: superseding rows for FADE-215-102 (-> -102-f1) and FADE-215-83-f1
(-> -83-f2) that drop the UNVERIFIED flag, written only if the row's quote is verbatim (whitespace and quote marks normalised) in a
manifest capture whose sha256, recomputed here, equals the manifest's. Same quote, value and grade. Run from the repository root."""
import csv, glob, hashlib, os, re, sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.evkit.extract import extract   # noqa: E402

MDIR = Path(os.environ.get("P215_MANIFESTS", str(Path.home() / "match_comms/to_mini/captures_2026-12-06")))
norm = lambda u: unquote(u).replace("http://", "https://").replace("://www.", "://").rstrip("/")
ALL = {}
for f in sorted(glob.glob(str(MDIR / "manifest*.csv"))):
    for m in csv.DictReader(open(f, encoding="utf-8")):
        if m["file"]:
            ALL.setdefault(norm(m["url"]), []).append((Path(f).name, m))
Q = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})
ws = lambda s: re.sub(r"\s+", " ", s.translate(Q)).strip()


def verified(url, quote):
    for man, m in ALL.get(norm(url), []):
        data = (MDIR / m["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != m["sha256"]:
            continue
        if ws(quote) in ws(extract(data, m["content_type"], m["url"]).full_text()):
            return man, m
    return None


def clean(n):
    n = re.sub(r"^FLAG UNVERIFIED \(P215-01[abd]\):.*?Cannot move a value or support a suggested action\. ", "", n)
    n = re.sub(r"^Capture pending:.*?unblock tier unavailable here\. ", "", n)
    n = re.sub(r" ?Re-keyed to the file's own URL;.*?Supersedes FADE-215-83 \(D-RS-P215-01d\)\.", "", n)
    assert "FLAG" not in n and "Capture pending" not in n, n[:120]
    return n


rows = {}
for fn in ("claims_215.csv", "claims_215_fix2.csv"):
    for r in csv.DictReader(open(ROOT / "research/FADEEV2" / fn, encoding="utf-8")):
        rows[r["claim_id"]] = r
cols = list(rows["FADE-215-102"])
out = []
r = dict(rows["FADE-215-102"])
v = verified(r["url"], r["quote"])
if v:
    man, m = v
    r.update(claim_id="FADE-215-102-f1", supersedes="FADE-215-102",
             notes=clean(r["notes"]) + f" Manifest capture: sourcing/captures_2026-12-06/{m['file']} ({man}) sha256 {m['sha256']} "
             f"(retrieved {m['retrieved']}; {m['method']}); quote verbatim (whitespace and quote marks normalised). Supersedes "
             "FADE-215-102 (D-RS-P215-01f: flag dropped, nothing else changed).")
    out.append(r)
r = dict(rows["FADE-215-83-f1"])
g = rows["FADE-215-83"]
v = verified(g["url"], r["quote"])
if v:
    man, m = v
    r.update(claim_id="FADE-215-83-f2", supersedes="FADE-215-83-f1", url=g["url"], capture_id=g["capture_id"],
             notes=clean(r["notes"]) + f" Manifest capture: sourcing/captures_2026-12-06/{m['file']} ({man}) sha256 {m['sha256']} "
             f"(retrieved {m['retrieved']}; {m['method']}); quote verbatim. Keyed back to the patents.google.com URL (the recapture's "
             "URL and this lane's evkit capture). Supersedes FADE-215-83-f1 (D-RS-P215-01f: flag dropped, nothing else changed).")
    out.append(r)
with open(ROOT / "research/FADEEV2/claims_215_fix4.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out), "rows:", [x["claim_id"] for x in out])
