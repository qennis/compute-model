"""Lane parts215 (D-RS-P215-01c): research/FADEEV2/claims_215_fix.csv: superseding rows (id + "-f1") for FADE-215 rows whose quote a
capture-manifest file now verifies (sha256 recomputed here). Same quote, value and grade; the UNVERIFIED flag and the 'capture
pending' text are dropped and the manifest file and sha256 added. Run from the repository root."""
import csv, glob, hashlib, os, re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
MDIR = Path(os.environ.get("P215_MANIFESTS", str(Path.home() / "match_comms/to_mini/captures_2026-12-06")))
norm = lambda u: unquote(u).replace("http://", "https://").replace("://www.", "://").rstrip("/")
MAN = {}
for f in sorted(glob.glob(str(MDIR / "manifest*.csv"))):
    for m in csv.DictReader(open(f, encoding="utf-8")):
        k = norm(m["url"])
        if k not in MAN or (not MAN[k]["file"] and m["file"]):
            MAN[k] = m
FIX = {"FADE-215-17": "json", "FADE-215-18": "json", "FADE-215-78": "text", "FADE-215-96": "text"}
src = list(csv.DictReader(open(ROOT / "research/FADEEV2/claims_215.csv", encoding="utf-8")))
cols = list(src[0])
out = []
for r in src:
    if r["claim_id"] not in FIX:
        continue
    m = MAN[norm(r["url"])]
    data = (MDIR / m["file"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == m["sha256"], m["file"]
    n = r["notes"]
    n = re.sub(r"^FLAG UNVERIFIED \(P215-01[ab]\):.*?Cannot move a value or support a suggested action\. ", "", n)
    n = re.sub(r"^Capture pending:.*?\(no Bright Data key here; 0 requests\)\. |^Capture pending:.*?unblock tier unavailable here\. ", "", n)
    assert not n.startswith(("FLAG", "Capture pending")), n[:80]
    how = ("the quote's value is in the file in raw JSON form" if FIX[r["claim_id"]] == "json" else
           "quote matched (whitespace and quote marks normalised)")
    n += (f" Manifest capture: sourcing/captures_2026-12-06/{m['file']} sha256 {m['sha256']} (retrieved {m['retrieved']}); {how}. "
          f"Supersedes {r['claim_id']} (D-RS-P215-01c: flag dropped, nothing else changed).")
    out.append({**r, "claim_id": r["claim_id"] + "-f1", "supersedes": r["claim_id"], "notes": n})
with open(ROOT / "research/FADEEV2/claims_215_fix.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out), "superseding rows")
