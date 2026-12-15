"""Lane FADEREACH (D-RS-FADE-06d item 4, main's capture rule of 6 Dec): the MECHANICAL quote check of every FADEEV2 row against its
capture. For each row (the latest version: <id>-c1 where one exists, else <id>):
- the capture: the row's URL in Quinn's manifests ($MATCH_COMMS_DIR/inbox/captures_2026-12-06/manifest*.csv; its sha256 recomputed
  from the file), else this lane's evkit capture (raw layer; payload sha256 recomputed), else the corpus PDF (sha256 recomputed);
- the text: HTML as text (evkit's extractor); PDF by pymupdf, and by pypdf if pymupdf misses;
- the check: the quote is in the text after normalising whitespace (runs to one space) and quote marks (curly to straight), or, for
  text a PDF extractor broke between characters (CJK), with all whitespace removed (reported as such).
Misses are reported, never regraded. A row whose URL is in UNVERIFIED.md (or has no capture at all) is unverified.
Writes validation/restructure/fadereach/FADEEV2_CAPTURES.csv (every row) and FADEEV2_QUOTE_MISSES.csv (misses only).
Run from the repository root:  <py> research/FADEEV2/quote_check_manifest.py"""
import csv
import hashlib
import io
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.evkit.extract import extract  # noqa: E402

SRC = Path(os.path.expanduser("$MATCH_COMMS_DIR/inbox/captures_2026-12-06"))
OUT = ROOT / "validation/restructure/fadereach"
QM = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", " ": " ", " ": " ", " ": " ", "　": " "})


def norm(u):
    u = u.strip().strip('"')
    for p in ("https://", "http://"):
        if u.startswith(p):
            u = u[len(p):]
    return u.rstrip("/").replace("www.", "", 1)


def ws(t):
    return re.sub(r"\s+", " ", t.translate(QM)).strip()


def pdf_texts(data):
    out = []
    try:
        import pymupdf
        with pymupdf.open(stream=data, filetype="pdf") as d:
            out.append(("pymupdf", "\n".join(pg.get_text() for pg in d)))
    except Exception as e:  # noqa: BLE001
        out.append(("pymupdf", f"<error {e}>"))
    try:
        import pypdf
        out.append(("pypdf", "\n".join((pg.extract_text() or "") for pg in pypdf.PdfReader(io.BytesIO(data)).pages)))
    except Exception as e:  # noqa: BLE001
        out.append(("pypdf", f"<error {e}>"))
    return out


def texts(data, ctype, url):
    if data[:5] == b"%PDF-" or "pdf" in ctype:
        return pdf_texts(data)
    d = extract(data, ctype.split(";")[0], url)
    return [("html", " ".join(s.text for s in d.segments) if hasattr(d, "segments") else str(d))]


def check(quote, tx):
    q = ws(quote)
    for how, t in tx:
        t1 = ws(t)
        if q in t1:
            return "found", how
    for how, t in tx:
        if re.sub(r"\s+", "", q) in re.sub(r"\s+", "", t.translate(QM)):
            return "found (whitespace removed)", how
    return "MISS", "+".join(h for h, _ in tx)


man = {}
for f in sorted(SRC.glob("manifest*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r["file"] and r["sha256"] and not r.get("method", "").startswith("FAILED") and (SRC / r["file"]).exists():
            man.setdefault(norm(r["url"]), []).append(dict(r, manifest=f.name))
unv = {norm(u) for u in re.findall(r"^- (\S+)", (SRC / "UNVERIFIED.md").read_text(), re.M)}
caps = {r["capture_id"]: r for r in csv.DictReader(open(ROOT / "raw/manifests/captures.csv", encoding="utf-8"))}
papers = {r["sha256"]: r for r in csv.DictReader(open(ROOT / "raw/manifests/papers.csv", encoding="utf-8"))}
private = {f for f in os.listdir(SRC) if not f.startswith(("manifest", "UNVERIFIED")) and (os.stat(SRC / f).st_mode & 0o044) == 0}

base = list(csv.DictReader(open(ROOT / "research/FADEEV2/claims_fadeev2.csv", encoding="utf-8")))
c1 = {r["supersedes"]: r for f in ("claims_fadeev2_c1.csv", "claims_fadeev2_c1b.csv") if (ROOT / "research/FADEEV2" / f).exists()
      for r in csv.DictReader(open(ROOT / "research/FADEEV2" / f, encoding="utf-8"))}
rows = []
for b in base:
    r = c1.get(b["claim_id"], b)
    rec = dict(row=r["claim_id"], base=b["claim_id"], grade=r["grade"], url=r["url"], quote=r["quote"], in_unverified_md=norm(r["url"]) in unv,
               capture="", sha256="", sha_ok="", in_git="", status="", extractor="")
    cands = []
    for m in man.get(norm(r["url"]), []):
        cands.append((f"sourcing/captures_2026-12-06/{m['file']}", m["sha256"], SRC / m["file"], m.get("content_type", ""),
                      not m["file"].endswith(".pdf") and m["file"] not in private))
    if r["capture_id"] and r["capture_id"] in caps:
        c = caps[r["capture_id"]]
        cands.append((c["archive_path"], c["sha256"], ROOT / c["archive_path"], c["content_type"], False))
    if r["corpus_sha256"]:
        d = papers[r["corpus_sha256"]]
        cands.append((d["path"], r["corpus_sha256"], ROOT / d["path"], "application/pdf", False))
    for path, sha, f, ctype, git in cands:
        if not f.exists():
            continue
        data = f.read_bytes()
        ok = hashlib.sha256(data).hexdigest() == sha
        st, how = check(r["quote"], texts(data, ctype, r["url"])) if r["quote"] else ("no quote", "")
        rec.update(capture=path, sha256=sha, sha_ok=ok, in_git=git, status=st, extractor=how)
        if ok and st.startswith("found"):
            break
    if not rec["capture"]:
        rec["status"] = "no capture"
    rows.append(rec)

OUT.mkdir(parents=True, exist_ok=True)
cols = list(rows[0].keys())
with open(OUT / "FADEEV2_CAPTURES.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols)
    w.writeheader()
    w.writerows(rows)
with open(OUT / "FADEEV2_QUOTE_MISSES.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols)
    w.writeheader()
    w.writerows([r for r in rows if r["capture"] and not str(r["status"]).startswith("found")])
att = sum(1 for r in rows if r["capture"] and r["sha_ok"] is True)
miss = sum(1 for r in rows if r["capture"] and not str(r["status"]).startswith("found"))
uo = sum(1 for r in rows if not r["capture"] or r["in_unverified_md"])
print(f"{len(rows)} rows; capture attached (sha verified) {att}; quote misses {miss}; unverified (no capture or UNVERIFIED.md) {uo}")
