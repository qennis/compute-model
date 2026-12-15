"""Licensed papers the owner supplied (IEEE / SPIE PDFs): copied into the gitignored raw layer, listed in raw/manifests/papers.csv,
their text extracted for the corpus index, so a claim can cite one by `corpus_sha256` (pipeline.evidence.ingest).

The PDFs arrive in MATCH_papers/ (gitignored), named by DOI with "/" as "_" (10.1117_12.2259792.pdf = 10.1117/12.2259792); a file
with no DOI in its name keeps its name and takes its DOI from the PDF text if one is printed there. Each is copied (never moved or
edited) to raw/filings/papers/<name>.pdf; the manifest row records the SHA-256 of the copy (identical to the original), the DOI,
and title, authors, venue and year from Crossref (one plain GET of api.crossref.org/works/<doi> per paper, the evkit.toml
User-Agent, cached as raw/filings/papers/crossref/<name>.json), with the affiliations read by hand from the first page (CURATED; Crossref seldom
has them for SPIE) and the companies among them. Text goes to build/corpus_text/papers/<sha256>.txt.gz, extracted with pypdf, the
extractor the evidence quote check uses, so a passage copied from the index matches the payload at ingest.

The corpus index (pipeline.corpus.index) lists them as doc_type "paper", firm_id the first company among the affiliations (a
corpus_firms.yaml id where there is one), else "papers".

Run:  PYTHONPATH=. nice -n 10 <py> -m pipeline.corpus.papers [--no-crossref]
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import re
import shutil
import sys
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path

from pipeline.corpus.lookup import ROOT, file_sha256

SRC = ROOT / "MATCH_papers"
DEST = ROOT / "raw" / "filings" / "papers"
CROSSREF = DEST / "crossref"
TEXT = ROOT / "build" / "corpus_text" / "papers"
MANIFEST = ROOT / "raw" / "manifests" / "papers.csv"
FIELDS = [
    "path",
    "sha256",
    "size",
    "origin_path",
    "doi",
    "url",
    "title",
    "authors",
    "affiliations",
    "companies",
    "firm_id",
    "venue",
    "year",
    "publisher",
    "pages",
    "metadata_source",
    "added_utc",
    "text_path",
    "text_chars",
    "note",
]

# company -> corpus_firms.yaml id (or a plain slug where the firm is not in the corpus list)
COMPANIES = [
    (r"\bSMIC\b|Semiconductor Manufacturing International", "SMIC", "smic"),
    (r"Hua ?Hong|Huahong|HLMC|Shanghai Huali|Huali Microelectronics", "Hua Hong / Huali", "huahong"),
    (r"\bASML\b", "ASML", "asml"),
    (r"\bNikon\b", "Nikon", "nikon"),
    (r"\bCanon\b", "Canon", "canon"),
    (r"Tokyo Electron|\bTEL\b", "Tokyo Electron", "tel"),
    (r"Lam Research", "Lam Research", "lam"),
    (r"Applied Materials", "Applied Materials", "amat"),
    (r"\bKLA\b|KLA-Tencor", "KLA", "kla"),
    (r"Cymer", "Cymer (ASML)", "asml"),
    (r"Gigaphoton", "Gigaphoton", "gigaphoton"),
    (r"Carl Zeiss|\bZeiss\b", "Carl Zeiss", "zeiss"),
    (r"\bTSMC\b|Taiwan Semiconductor Manufacturing", "TSMC", "tsmc"),
    (r"Samsung", "Samsung", "samsung"),
    (r"SK ?[Hh]ynix|Hynix", "SK hynix", "skhynix"),
    (r"Micron", "Micron", "micron"),
    (r"GLOBALFOUNDRIES|GlobalFoundries", "GlobalFoundries", "globalfoundries"),
    (r"\bIntel\b", "Intel", "intel"),
    (r"\bIBM\b", "IBM", "ibm"),
    (r"\bimec\b|IMEC", "imec", "imec"),
    (r"\bUMC\b|United Microelectronics", "UMC", "umc"),
    (r"PDF Solutions", "PDF Solutions", "pdf_solutions"),
    (r"Nova Measuring|\bNova\b", "Nova", "nova"),
    (r"Onto Innovation|Nanometrics|Rudolph", "Onto (Nanometrics/Rudolph)", "onto"),
    (r"Hitachi", "Hitachi High-Tech", "hitachi_ht"),
    (r"\bSMEE\b|Shanghai Micro Electronics Equipment", "SMEE", "smee"),
    (r"Naura|NAURA", "Naura", "naura"),
    (r"\bAMEC\b|Advanced Micro-Fabrication", "AMEC", "amec"),
    (r"\bYMTC\b|Yangtze Memory", "YMTC", "ymtc"),
    (r"\bCXMT\b|ChangXin", "CXMT", "cxmt"),
    (r"Infineon", "Infineon", "infineon"),
    (r"STMicroelectronics", "STMicroelectronics", "st"),
    (r"Texas Instruments", "Texas Instruments", "ti"),
    (r"Qoniac", "Qoniac", "qoniac"),
    (r"Mentor Graphics|Siemens EDA", "Mentor / Siemens EDA", "mentor"),
    (r"Brion", "Brion (ASML)", "asml"),
]


# A file whose name carries no DOI: the DOI found by a Crossref bibliographic query on the printed title, checked against the
# printed authors (Yang, Li, Ren, Sun, ...) and venue (EDTM 2022).
DOI_OVERRIDE = {"PDFSolutions_EDTM2022_BEOL_OVL_Metrology_HICC.pdf": "10.1109/edtm53872.2022.9798109"}

# Affiliations and companies read by hand from each paper's first page: the regex pass above misses glued
# superscripts ("2KLA Corp."), lower-case "imec", "Globalfoundries" and firms outside its list. (affiliations, companies, firm_id)
CURATED = {
    "10.1109/ASMC.2011.5898173": (
        "IBM Corporation, Hopewell Junction NY; ASML Veldhoven and ASML Fishkill NY (one author now GLOBALFOUNDRIES)",
        "IBM; ASML",
        "ibm",
    ),
    "10.1109/EDTM55494.2023.10102957": ("SK hynix Inc; Applied Materials", "SK hynix; Applied Materials", "skhynix"),
    "10.1109/IEDM.2015.7409774": (
        "Samsung Electronics Co. (DRAM Technology Development, Process Architecture, Process Development, Advanced Core Equipment Engineering, Semiconductor R&D Center), Hwasung, Korea",
        "Samsung",
        "samsung",
    ),
    "10.1109/IITC51362.2021.9537543": ("ASML, San Jose, USA", "ASML", "asml"),
    "10.1109/VLSIT.2007.4339688": ("Advanced Technology Development, Semiconductor R&D Center, Samsung Electronics Co., Hwaseong, Korea", "Samsung", "samsung"),
    "10.1109/cstic58779.2023.10219357": ("Semiconductor Manufacturing International Corp., Beijing, China", "SMIC", "smic"),
    "10.1109/iwaps57146.2022.9972273": ("ChangXin Memory Technologies, Inc., Hefei, Anhui, China", "CXMT", "cxmt"),
    "10.1117/12.2011379": ("Samsung Electronics Co., Ltd, Hwasung, Korea", "Samsung", "samsung"),
    "10.1117/12.2030186": ("Globalfoundries Fab1, Dresden, Germany", "GlobalFoundries", "globalfoundries"),
    "10.1117/12.2046914": ("ASML Netherlands B.V., Veldhoven", "ASML", "asml"),
    "10.1117/12.2048305": ("Cymer Inc., San Diego, CA", "Cymer (ASML)", "asml"),
    "10.1117/12.2069700": (
        "Institute of Optics and Electronics, Chinese Academy of Sciences, Chengdu; University of Electronic Science and Technology of China, Chengdu",
        "",
        "papers",
    ),
    "10.1117/12.2085761": ("ASML Netherlands B.V., Veldhoven", "ASML", "asml"),
    "10.1117/12.2087112": ("ASML Netherlands B.V., Veldhoven", "ASML", "asml"),
    "10.1117/12.2190852": ("GLOBALFOUNDRIES, Malta NY; KLA-Tencor Corp., Milpitas CA", "GlobalFoundries; KLA", "globalfoundries"),
    "10.1117/12.2218162": ("GLOBALFOUNDRIES, Malta NY", "GlobalFoundries", "globalfoundries"),
    "10.1117/12.2220587": ("Samsung Electronics Co., Ltd, Hwasung, Korea; ASML Netherlands B.V., Veldhoven", "Samsung; ASML", "samsung"),
    "10.1117/12.2220589": ("ASML Netherlands B.V., Veldhoven", "ASML", "asml"),
    "10.1117/12.2259792": ("Samsung Electronics, Hwasung, Korea; ASML Netherlands B.V., Veldhoven", "Samsung; ASML", "samsung"),
    "10.1117/12.2259794": ("ASML Netherlands B.V., Veldhoven; Samsung Electronics Co., Hwasung, Korea", "ASML; Samsung", "asml"),
    "10.1117/12.2260155": ("ASML Netherlands B.V., Veldhoven; ASML USA, Hillsboro OR; ASML Silicon Valley, San Jose CA", "ASML", "asml"),
    "10.1117/12.2551997": ("Samsung Electronics Co Ltd; ASML Netherlands BV", "Samsung; ASML", "samsung"),
    "10.1117/12.2584149": ("ASML; SK hynix", "ASML; SK hynix", "asml"),
    "10.1117/12.2617698": ("Yangtze Memory Technologies Co., Ltd. (YMTC), Wuhan; KLA Corp. (Shanghai, Wuhan, Milpitas)", "YMTC; KLA", "ymtc"),
    "10.1117/12.3051176": ("Nanya Technology, New Taipei City, Taiwan; KLA Corporation, Taiwan and Milpitas CA", "Nanya; KLA", "nanya"),
    "10.1117/12.485530": ("Cymer, Inc., San Diego CA; Carl Zeiss Semiconductor Manufacturing Technologies AG, Oberkochen", "Cymer (ASML); Carl Zeiss", "asml"),
    "10.1117/12.537132": ("Cymer, Inc., San Diego CA; Canon, Inc., Utsunomiya, Japan", "Cymer (ASML); Canon", "asml"),
    "10.1117/12.772024": (
        "Applied Materials, Santa Clara CA; College of Nanoscale Science and Engineering, University at Albany - SUNY",
        "Applied Materials",
        "amat",
    ),
    "10.1117/12.772260": ("Applied Materials Inc., Santa Clara CA", "Applied Materials", "amat"),
    "10.1117/12.777209": ("Cymer Inc., San Diego CA", "Cymer (ASML)", "asml"),
    "10.1117/12.813986": ("Nanya Technology Corporation, Taipei County, Taiwan", "Nanya", "nanya"),
    "10.1117/12.816049": ("Cymer Inc.", "Cymer (ASML)", "asml"),
    "10.1117/12.846552": ("Numonyx, Agrate Brianza, Italy; Cymer B.V., Veldhoven; Cymer, Inc., San Diego CA", "Numonyx; Cymer (ASML)", "numonyx"),
    "10.1117/12.847025": ("ASML Netherlands B.V., Veldhoven", "ASML", "asml"),
    "10.1117/12.852758": ("Cymer Inc.", "Cymer (ASML)", "asml"),
    "10.1117/12.879055": ("Taiwan Semiconductor Manufacturing Company Ltd; ASML Taiwan Ltd. (Center of Excellence D&E; CS Hsinchu)", "TSMC; ASML", "tsmc"),
    "10.1117/12.879291": ("Nikon Corporation, Kumagaya, Saitama, Japan", "Nikon", "nikon"),
    "10.1117/12.881606": ("imec, Leuven, Belgium; ASML, Veldhoven", "imec; ASML", "imec"),
    "10.1117/12.917594": ("Cymer Inc., San Diego CA", "Cymer (ASML)", "asml"),
    "10.1109/edtm53872.2022.9798109": (
        "Huali Integrated Circuit Corporation (HICC, Hua Hong group), Shanghai; PDF Solutions, Inc., Santa Clara",
        "Hua Hong (HICC); PDF Solutions",
        "huahong",
    ),
}


def user_agent() -> str:
    """The User-Agent string from evkit.toml."""
    with open(ROOT / "evkit.toml", "rb") as fh:
        return tomllib.load(fh)["user_agent"]


def doi_from_name(name: str) -> str:
    """The DOI encoded in a file name of the form 10.xxxx_suffix.pdf, or ""."""
    stem = Path(name).stem
    m = re.match(r"^(10\.\d{4,9})_(.+)$", stem)
    return f"{m.group(1)}/{m.group(2)}" if m else ""


def pdf_text(path: Path) -> tuple[str, int]:
    """pypdf's text, as pipeline.evidence.quote_check reads a PDF (pages joined by a line end; form feed here between pages)."""
    from pypdf import PdfReader

    r = PdfReader(io.BytesIO(path.read_bytes()))
    parts = []
    for pg in r.pages:
        try:
            parts.append(pg.extract_text() or "")
        except Exception as exc:  # one bad page must not lose the paper
            parts.append(f"[page extraction error {type(exc).__name__}]")
    return "\n\f".join(parts), len(r.pages)


def crossref(doi: str, cache: Path, ua: str) -> dict:
    """The Crossref record of a DOI, from the cache or fetched (and cached)."""
    if cache.exists():
        return json.loads(cache.read_text())
    import httpx

    resp = httpx.get(f"https://api.crossref.org/works/{doi}", headers={"User-Agent": ua}, timeout=30, follow_redirects=True)
    time.sleep(1.0)
    if resp.status_code != 200:
        return {"_status": resp.status_code}
    msg = resp.json().get("message", {})
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(msg, indent=1, ensure_ascii=False))
    return msg


def front_matter(text: str) -> str:
    """The first page up to the abstract (where the affiliations are printed)."""
    first = text.split("\f", 1)[0]
    m = re.search(r"\bA\s?BSTRACT\b|\bAbstract\b", first)
    return first[: m.start()] if m and m.start() > 80 else first[:2500]


def companies(front: str, crossref_affs: str) -> list[tuple[str, str]]:
    """The (name, firm_id) of the curated companies named in a paper's front page or Crossref affiliations."""
    blob = front + "\n" + crossref_affs
    seen: set[str] = set()
    hits = []
    for pat, name, fid in COMPANIES:
        m = re.search(pat, blob)
        if m and name not in seen:
            hits.append((m.start(), name, fid))
            seen.add(name)
    return [(n, f) for _, n, f in sorted(hits)]


def affiliation_lines(front: str) -> str:
    """The front-page lines that look like affiliations."""
    keys = re.compile(
        r"Inc\b|Corp|Co\.|Ltd|LLC|GmbH|B\.V\.|N\.V\.|K\.K\.|Universit|Institut|Laborator|Research|Semiconductor|"
        r"Technolog|Manufactur|Center|Centre|Road|Street|Avenue|China|Japan|Netherlands|USA|Korea|Taiwan|Germany|"
        r"Shanghai|Beijing|Veldhoven|Tokyo|Yokohama|Kanagawa|San Jose|Fremont|Milpitas|Santa Clara|Albany|Leuven"
    )
    lines = [ln.strip() for ln in front.splitlines() if ln.strip() and keys.search(ln)]
    return " | ".join(dict.fromkeys(lines))[:1500]


def build(use_crossref: bool = True) -> int:
    """Copy the supplied papers into the raw layer and write their manifest and text; returns 0."""
    ua = user_agent()
    DEST.mkdir(parents=True, exist_ok=True)
    TEXT.mkdir(parents=True, exist_ok=True)
    old = {}
    if MANIFEST.exists():
        with open(MANIFEST, newline="", encoding="utf-8") as fh:
            old = {r["origin_path"]: r for r in csv.DictReader(fh)}
    rows = []
    for src in sorted(SRC.glob("*.pdf")):
        origin = str(src.relative_to(ROOT))
        dst = DEST / src.name
        sha = file_sha256(src)
        if dst.exists() and file_sha256(dst) != sha:
            raise SystemExit(f"{dst} exists with different content; refusing to overwrite (raw layer is immutable)")
        if not dst.exists():
            shutil.copy2(src, dst)
        if file_sha256(dst) != sha:
            raise SystemExit(f"copy of {src} does not hash as the original")
        text, n_pages = pdf_text(dst)
        tpath = TEXT / f"{sha}.txt.gz"
        with gzip.open(tpath, "wt", encoding="utf-8", compresslevel=6) as fh:
            fh.write(text)
        doi = doi_from_name(src.name) or DOI_OVERRIDE.get(src.name, "")
        note = ["DOI by Crossref title query, checked against the printed title, authors and venue"] if src.name in DOI_OVERRIDE else []
        if not doi:
            m = re.search(r"\b(10\.\d{4,9}/[^\s\"<>]+[A-Za-z0-9])", text[:20000])
            doi = m.group(1) if m else ""
            note.append("DOI printed in the PDF" if doi else "no DOI in the file name or the PDF text")
        meta, msrc = {}, ""
        if doi and use_crossref:
            meta = crossref(doi, CROSSREF / f"{src.stem}.json", ua)
            msrc = "crossref" if "_status" not in meta else f"crossref HTTP {meta['_status']}"
            if "_status" in meta:
                meta = {}
        title = " ".join((meta.get("title") or [""])[0].split())
        authors = "; ".join(" ".join(x for x in (a.get("given", ""), a.get("family", "")) if x) for a in meta.get("author", []))
        cr_affs = "; ".join(sorted({af.get("name", "") for a in meta.get("author", []) for af in a.get("affiliation", [])} - {""}))
        venue = " ".join((meta.get("container-title") or [""])[0].split())
        year = ""
        for k in ("published-print", "published-online", "issued", "published"):
            dp = (meta.get(k) or {}).get("date-parts") or [[None]]
            if dp[0] and dp[0][0]:
                year = str(dp[0][0])
                break
        front = front_matter(text)
        affs = cr_affs or affiliation_lines(front)
        comps = companies(front, cr_affs)
        prev = {}
        if doi in CURATED:
            prev = dict(zip(("affiliations", "companies", "firm_id"), CURATED[doi]))
            prev["companies"] = prev["companies"] or "none (research institutes)"
        row = dict(
            path=str(dst.relative_to(ROOT)),
            sha256=sha,
            size=dst.stat().st_size,
            origin_path=origin,
            doi=doi,
            url=f"https://doi.org/{doi}" if doi else "",
            title=title or prev.get("title", ""),
            authors=authors or prev.get("authors", ""),
            affiliations=prev.get("affiliations") or affs,
            companies=prev.get("companies") or "; ".join(n for n, _ in comps),
            firm_id=prev.get("firm_id") or (comps[0][1] if comps else "papers"),
            venue=venue or prev.get("venue", ""),
            year=year or prev.get("year", ""),
            publisher=meta.get("publisher", "") or prev.get("publisher", ""),
            pages=n_pages,
            metadata_source=msrc or prev.get("metadata_source", "pdf"),
            added_utc=old.get(origin, {}).get("added_utc") or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            text_path=str(tpath.relative_to(ROOT)),
            text_chars=len(text),
            note=prev.get("note") or "; ".join(note),
        )
        rows.append(row)
        print(f"{src.name}: {n_pages} pp, {len(text)} chars, {row['firm_id']}, {str(row['title'])[:70]}", flush=True)
    with open(MANIFEST, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} paper(s) in {MANIFEST.relative_to(ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Command line for the papers build."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-crossref", action="store_true")
    a = ap.parse_args(argv)
    return build(not a.no_crossref)


if __name__ == "__main__":
    sys.exit(main())
