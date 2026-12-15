"""Lane FADEREACH (D-RS-FADE-06d item 4, note 216's capture rule): superseding rows <id>-c1 that put the capture path and sha256 on
every FADEEV2 row that has one. Writes research/FADEEV2/claims_fadeev2_c1.csv and copies the cited, committable captures with the
manifests into sourcing/captures_2026-12-06/.

Per row, in order:
1. Quinn's capture manifests ($MATCH_COMMS_DIR/inbox/captures_2026-12-06/manifest*.csv): the row's URL is there with a file whose
   sha256 matches the manifest, and the file holds the quote by evkit's locator (exact or normalised, never fuzzy);
2. else this lane's own evkit capture (capture_id; the ingest re-checks the quote): raw/manifests/captures.csv's archive path and
   the payload sha256;
3. else the corpus payload (corpus_sha256; FADE-212-02).
A row with none of these gets no -c1 and stays FLAGGED UNVERIFIED (its notes say so): it cannot move a value or support a tier.
PDFs and private captures stay out of git (referenced by sha256 only; sourcing/captures_2026-12-06/.gitignore).
Run from the repository root:  <py> research/FADEEV2/make_claims_fadeev2_c1.py"""
import csv
import glob
import hashlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.evkit.extract import extract  # noqa: E402
from pipeline.evkit.locate import find_quote  # noqa: E402

SRC = Path(os.path.expanduser("$MATCH_COMMS_DIR/inbox/captures_2026-12-06"))
DST = ROOT / "sourcing/captures_2026-12-06"
UNV = (" UNVERIFIED (not captured by this lane through evkit, or the capture does not hold the quote by evkit's locator; quote as read "
       "by Quinn; awaits the sourcing/captures_2026-12-06 manifest): cannot move a value or support a tier.")


def norm(u):
    u = u.strip().strip('"')
    for p in ("https://", "http://"):
        if u.startswith(p):
            u = u[len(p):]
    return u.rstrip("/").replace("www.", "", 1)


man = {}
for f in sorted(SRC.glob("manifest*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r["file"] and r["sha256"] and not r["method"].startswith("FAILED") and r["http"] in ("200", "202", ""):
            man.setdefault(norm(r["url"]), []).append(dict(r, manifest=f.name))
caps = {r["capture_id"]: r for r in csv.DictReader(open(ROOT / "raw/manifests/captures.csv", encoding="utf-8"))}
corpus = {}
for f in glob.glob(str(ROOT / "raw/manifests/papers.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        corpus[r["sha256"]] = r

# quotes too short for evkit's locator ("too thin") or split by the PDF's line breaks, lengthened to the capture's own text; the
# -c1 row carries the longer quote (its numbers unchanged)
QOVR = {"FADE-213-01": "that corresponds with a failure rate of 8.8550",
        "FADE-213-07": "150 hours (13wk) NXT:2000i",
        "FADE-213-20": "one hour of machine downtime can cost up to",
        "FADE-214-08": "产能利用率 98.02% 97.91% 95.43% 94.42%",
        "FADE-214-09": "备品备件 71.88 77.12 115.98 100.00",
        "FADE-214-10": "供应商B 123,662.77 贸易商 备品备件 23.04%",
        "FADE-214-12": "各期产能利用率分别为85.45%、87.06%、92.46%和 94.63%",
        "FADE-214-13": "备件 97.29 156.53 148.26 100.00"}
rows = list(csv.DictReader(open(ROOT / "research/FADEEV2/claims_fadeev2.csv", encoding="utf-8")))
cols = list(rows[0].keys())
out, copy, stats = [], set(), {"manifest": 0, "evkit": 0, "corpus": 0, "unverified": 0}
private = {f for f in os.listdir(SRC) if not f.startswith("manifest") and (os.stat(SRC / f).st_mode & 0o044) == 0}
for r in rows:
    how = None
    if r["claim_id"] in QOVR:
        r = dict(r, quote=QOVR[r["claim_id"]], notes=r["notes"] + " Quote lengthened to the capture's own text (D-RS-FADE-06d).")
    for m in man.get(norm(r["url"]), []) if r["url"] and r["quote"] else []:
        data = (SRC / m["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != m["sha256"]:
            continue
        qm = find_quote(extract(data, m["content_type"], m["url"]), r["quote"])
        if qm.status in ("exact", "normalised"):
            committed = not m["file"].endswith(".pdf") and m["file"] not in private
            path = f"sourcing/captures_2026-12-06/{m['file']}" + ("" if committed else " (private, not in git)")
            how = f"Capture (note 216): {path}, sha256 {m['sha256']} ({m['manifest']}, {m['method']}, {m['retrieved']}; quote found {qm.status})."
            if committed:
                copy.add(m["file"])
            stats["manifest"] += 1
            break
    if how is None and r["capture_id"]:
        c = caps[r["capture_id"]]
        how = (f"Capture (note 216): {c['archive_path']}, sha256 {c['sha256']} (this lane's evkit capture {r['capture_id']}, http tier, "
               f"{c['retrieved_at']}; raw layer, payload not in git).")
        stats["evkit"] += 1
    if how is None and r["corpus_sha256"]:
        d = corpus[r["corpus_sha256"]]
        how = f"Capture (note 216): corpus payload {d.get('path', '')}, sha256 {r['corpus_sha256']} (private licensed copy, not in git)."
        stats["corpus"] += 1
    if how is None:
        stats["unverified"] += 1
        continue
    n = dict(r)
    n["claim_id"] = r["claim_id"] + "-c1"
    n["supersedes"] = r["claim_id"]
    n["notes"] = r["notes"].replace(UNV, "") + " " + how + f" Supersedes {r['claim_id']}: adds the capture path and sha256 only."
    out.append(n)

DST.mkdir(parents=True, exist_ok=True)
for f in sorted(SRC.glob("manifest*.csv")):
    shutil.copy2(f, DST / f.name)
for f in sorted(copy):
    shutil.copy2(SRC / f, DST / f)
(DST / ".gitignore").write_text("# PDFs and private (licensed or paywalled) captures stay out of git: referenced by sha256 only (D-RS-FADE-06d)\n*.pdf\n")
with open(ROOT / "research/FADEEV2/claims_fadeev2_c1.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols)
    w.writeheader()
    w.writerows(out)
print(len(out), "superseding rows;", stats, "; files copied:", len(copy))
