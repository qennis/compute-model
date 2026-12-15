"""evkit's repair worklists, regenerated from the live tables.

Saved worklists are snapshots that go stale; this module makes them again from the raw layer and the evidence tables, so the
repairs act on the rows as they are now:

- `truncated`: every archived capture in the raw layer (raw/manifests/sources.csv: the copy the quote check reads, and
  raw/manifests/captures.csv: later evkit captures) that `pipeline.evkit.extract.completeness` flags (HTML that ends mid-markup,
  a payload at a capture cap, a stub under 1 KB), with the evidence rows that read its source, their grades, and the derivations
  that read those rows. A source with a later capture that is complete is listed with that capture (`complete_capture`).
- `sec_failures`: sources with a sec.gov URL whose fetch failed (access_status not ok) and that have neither an ok live copy nor
  an archived (Wayback) copy, nor a later complete capture.
- `title_mismatches`: each URL source's title in evidence/tables/sources.csv against its archived page's <title> (or first
  heading, or a PDF's metadata title): sources whose title shares too few words with the page's are listed for a person to read.

Usage: python -m pipeline.evkit.worklists {truncated,sec,titles,all} [--out DIR]   (default DIR: build/evkit_worklists)
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
import zlib
from pathlib import Path

import pandas as pd

from .extract import completeness

ROOT = Path(__file__).resolve().parents[2]


def _read(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False) if p.exists() else pd.DataFrame()


def decoded(data: bytes) -> tuple[bytes, list[str]]:
    """(the payload as the quote check reads it, warnings): a gzip-encoded payload (stored as served, FIX-005) is decompressed; a
    gzip stream that stops before its end is decompressed as far as it goes and flagged (a cut transfer or a capture cap)."""
    if data[:2] != b"\x1f\x8b":
        return data, []
    d = zlib.decompressobj(wbits=31)
    try:
        out = d.decompress(data)
    except zlib.error:
        return data, ["incomplete: gzip-encoded payload does not decompress"]
    return out, ([] if d.eof else ["incomplete: gzip-encoded payload ends before its stream does (truncated download or capture cap)"])


def payload_bytes(path: Path) -> bytes:
    """A payload's bytes as the quote check reads them (gzip decompressed)."""
    return decoded(path.read_bytes())[0]


def check(path: Path, content_type: str = "") -> tuple[bytes, list[str]]:
    """(decoded payload, completeness warnings) of one archived file."""
    data, warn = decoded(path.read_bytes())
    return data, warn + completeness(data, content_type)


def readers(E: pd.DataFrame, D: pd.DataFrame) -> tuple[dict[str, list[str]], dict[str, list[str]], set[str]]:
    """(source id -> evidence ids whose source or extra sources include it, evidence id -> derivations that read it,
    evidence ids superseded by a later row)."""
    by_source: dict[str, list[str]] = {}
    for r in E.itertuples():
        for s in [r.source_id, *re.split(r"[;\s]+", r.source_ids_extra)]:
            if s:
                by_source.setdefault(s, []).append(r.evidence_id)
    by_ev: dict[str, list[str]] = {}
    for pid, ids in zip(D.param_id, D.evidence_ids):
        for i in (x for x in ids.split(";") if x):
            by_ev.setdefault(i, []).append(pid)
    superseded = {x.strip() for v in E.legacy_fields for x in str(json.loads(v or "{}").get("supersedes", "")).split(";") if x.strip()}
    return by_source, by_ev, superseded


def _row_refs(sid: str, E: pd.DataFrame, by_source, by_ev, superseded) -> dict:
    ev = list(dict.fromkeys(by_source.get(sid, [])))
    g = E.set_index("evidence_id").grade.to_dict() if len(E) else {}
    ders = list(dict.fromkeys(d for e in ev for d in by_ev.get(e, [])))
    return dict(
        evidence_ids=";".join(ev), grades=";".join(g.get(e, "") for e in ev), superseded=";".join(e for e in ev if e in superseded), derivations=";".join(ders)
    )


def truncated(root: Path = ROOT) -> pd.DataFrame:
    """The worklist of incomplete archived captures and the evidence rows and derivations that read them."""
    A = _read(root / "raw" / "manifests" / "sources.csv")
    C = _read(root / "raw" / "manifests" / "captures.csv")
    E = _read(root / "evidence" / "tables" / "evidence.csv")
    D = _read(root / "evidence" / "tables" / "derivations.csv")
    by_source, by_ev, superseded = readers(E, D)
    complete_later: dict[str, str] = {}
    flagged_later = []
    for r in C.itertuples() if len(C) else []:
        p = root / r.archive_path
        if not p.exists() or str(r.access_status) != "ok":
            continue
        w = check(p, r.content_type)[1]
        if w:
            flagged_later.append((r, w))
        else:
            complete_later.setdefault(r.source_id, r.capture_id)
    out = []
    for r in A.itertuples():
        if not r.archive_path:
            continue
        p = root / r.archive_path
        if not p.exists():
            continue
        ct = r.content_type
        data, w = check(p, ct)
        if not w:
            continue
        kind = "pdf" if data[:5] == b"%PDF-" else "html" if ("html" in ct.lower() or b"<html" in data[:2000].lower()) else "other"
        out.append(
            dict(
                source_id=r.source_id,
                url=r.url,
                access_status=r.access_status,
                archive_path=r.archive_path,
                kind=kind,
                bytes=len(data),
                problem="; ".join(w),
                complete_capture=complete_later.get(r.source_id, ""),
                **_row_refs(r.source_id, E, by_source, by_ev, superseded),
            )
        )
    for r, w in flagged_later:
        out.append(
            dict(
                source_id=r.source_id,
                url=r.url,
                access_status=r.access_status,
                archive_path=r.archive_path,
                kind="capture",
                bytes=int(r.bytes),
                problem="; ".join(w),
                complete_capture=complete_later.get(r.source_id, ""),
                **_row_refs(r.source_id, E, by_source, by_ev, superseded),
            )
        )
    cols = [
        "source_id",
        "url",
        "access_status",
        "archive_path",
        "kind",
        "bytes",
        "problem",
        "complete_capture",
        "evidence_ids",
        "grades",
        "superseded",
        "derivations",
    ]
    return pd.DataFrame(out, columns=cols).sort_values("source_id").reset_index(drop=True)


def sec_failures(root: Path = ROOT) -> pd.DataFrame:
    """The worklist of sec.gov sources with no usable copy."""
    A = _read(root / "raw" / "manifests" / "sources.csv")
    C = _read(root / "raw" / "manifests" / "captures.csv")
    E = _read(root / "evidence" / "tables" / "evidence.csv")
    D = _read(root / "evidence" / "tables" / "derivations.csv")
    by_source, by_ev, superseded = readers(E, D)
    later = set(C[C.access_status == "ok"].source_id) if len(C) else set()
    sec = A[A.url.str.contains(r"^https?://(?:[\w-]+\.)*sec\.gov/", regex=True)]
    out = []
    for r in sec.itertuples():
        archived = r.access_status.startswith("archived copy") and bool(r.archive_path)
        if r.access_status == "ok" or archived:
            continue
        out.append(
            dict(
                source_id=r.source_id,
                url=r.url,
                access_status=r.access_status,
                later_capture=r.source_id in later,
                **_row_refs(r.source_id, E, by_source, by_ev, superseded),
            )
        )
    cols = ["source_id", "url", "access_status", "later_capture", "evidence_ids", "grades", "superseded", "derivations"]
    return pd.DataFrame(out, columns=cols).sort_values("source_id").reset_index(drop=True), len(sec)


# ---- titles
WORD = re.compile(r"[a-z0-9]+|[぀-ヿ㐀-鿿가-힯]", re.I)
STOP = set("the a an of and or in on for to with by from at is are as its via de la le des du und der die pdf html htm www com org gov http https p".split())


def words(s: str) -> set[str]:
    """The content words of a text (lower-cased, URLs, stop words and short numbers dropped)."""
    s = unicodedata.normalize("NFKC", s or "").casefold()
    s = re.sub(r"https?://\S+", " ", s)
    return {w for w in WORD.findall(s) if w not in STOP and not (w.isdigit() and len(w) < 3)}


def page_title(path: Path) -> str:
    """The archived page's <title>, else its og:title or first <h1>; for a PDF, its metadata title."""
    data = payload_bytes(path)
    if data[:5] == b"%PDF-":
        try:
            import io

            from pypdf import PdfReader

            meta = PdfReader(io.BytesIO(data)).metadata
            return str(meta.title or "") if meta else ""
        except Exception:
            return ""
    head = data[:400_000]
    if b"<" not in head[:2000]:
        return ""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(head, "lxml")
    og = soup.find("meta", property="og:title")
    for t in (soup.title.string if soup.title else None, og.get("content") if og else None, soup.h1.get_text(" ") if soup.h1 else None):
        t = str(t) if t else ""
        if t.strip():
            return re.sub(r"\s+", " ", t).strip()
    return ""


def overlap(title: str, page: str) -> float:
    """The share of the page title's words that the source's title carries (0 when either has none)."""
    a, b = words(title), words(page)
    return len(a & b) / len(b) if a and b else 0.0


def title_mismatches(root: Path = ROOT, threshold: float = 0.25) -> pd.DataFrame:
    """URL sources whose sources.csv title shares under `threshold` of its archived page title's words, or that name a local file
    (a title like 'sourcing/X.pdf' on a web source is a mislabelling). Rows with no page title are skipped."""
    A = _read(root / "raw" / "manifests" / "sources.csv")
    from pipeline.evidence.source_corrections import corrected

    S = corrected(_read(root / "evidence" / "tables" / "sources.csv"), root / "evidence" / "tables")  # titles as corrected
    path = dict(zip(A.source_id, A.archive_path))
    status = dict(zip(A.source_id, A.access_status))
    out = []
    for r in S[S.kind == "url"].itertuples():
        p = path.get(r.source_id, "")
        if not p or not (root / p).exists():
            continue
        pt = page_title(root / p)
        names_file = bool(re.match(r"\s*(?:sourcing|research|raw|docs|pair\d\w*|trade_data)/\S+\.(?:pdf|txt|md|csv|xlsx)\b", r.title))
        if not pt and not names_file:
            continue
        ov = overlap(r.title, pt)
        if ov < threshold or names_file:
            out.append(
                dict(
                    source_id=r.source_id,
                    url=r.url,
                    access_status=status.get(r.source_id, ""),
                    title=r.title,
                    page_title=pt,
                    overlap=round(ov, 2),
                    names_local_file=names_file,
                    first_cited_by=r.first_cited_by,
                    cited_by_count=r.cited_by_count,
                )
            )
    cols = ["source_id", "url", "access_status", "title", "page_title", "overlap", "names_local_file", "first_cited_by", "cited_by_count"]
    return pd.DataFrame(out, columns=cols).sort_values(["overlap", "source_id"]).reset_index(drop=True)


def main() -> None:
    """Command line: write the chosen worklists."""
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["truncated", "sec", "titles", "all"])
    ap.add_argument("--out", default=str(ROOT / "build" / "evkit_worklists"))
    a = ap.parse_args()
    import logging
    import warnings

    warnings.filterwarnings("ignore", module="bs4")
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.which in ("truncated", "all"):
        T = truncated()
        T.to_csv(out / "truncated_captures.csv", index=False)
        print(
            f"truncated: {len(T)} flagged ({T.kind.value_counts().to_dict()}); {(T.complete_capture != '').sum()} have a complete later "
            f"capture; {len(set(';'.join(T.evidence_ids).split(';')) - {''})} evidence rows read them"
        )
    if a.which in ("sec", "all"):
        F, n = sec_failures()
        F.to_csv(out / "sec_fetch_failures.csv", index=False)
        print(
            f"sec: {n} sources with a sec.gov URL; {len(F)} failed with no ok or archived copy ({int(F.later_capture.sum())} have a later "
            f"capture); {len(set(';'.join(F.evidence_ids).split(';')) - {''})} evidence rows read them"
        )
    if a.which in ("titles", "all"):
        M = title_mismatches()
        M.to_csv(out / "title_mismatches.csv", index=False)
        print(f"titles: {len(M)} sources whose title does not match their archived page's ({int(M.names_local_file.sum())} name a local file)")


if __name__ == "__main__":
    main()
