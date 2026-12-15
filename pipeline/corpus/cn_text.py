"""CN corpus: text extraction (pdfplumber, serial, one document at a time) into build/corpus_text/cn/<firm_id>/<sha256>.txt.gz.

The text is regenerable from the payloads, so it lives under build/ (gitignored). Each document's outcome goes to
build/corpus_text/cn/_extract_log.csv. A Chinese document whose text layer has almost no CJK characters is flagged
`suspect_text_layer` (an Identity-H font without a ToUnicode map gives confident garbage); nothing is OCR'd
(CORPUS_COMMON.md forbids it). Pages are separated by a form feed.
"""

from __future__ import annotations

import csv
import gzip
import html
import json
import re
import sys
import time
import zipfile
from pathlib import Path

from pipeline.corpus.cn_net import MANIFEST, ROOT

OUT = ROOT / "build" / "corpus_text" / "cn"
LOG = OUT / "_extract_log.csv"
LOG_COLS = ["sha256", "firm_id", "path", "kind", "pages", "chars", "cjk_ratio", "status", "seconds"]
_CJK = re.compile(r"[一-鿿]")


def cjk_ratio(text: str) -> float:
    """Share of non-whitespace characters that are CJK."""
    s = re.sub(r"\s", "", text)
    return len(_CJK.findall(s)) / len(s) if s else 0.0


def pdf_text(path: Path) -> tuple[str, int]:
    """The text of a PDF page by page with pdfplumber, and its page count."""
    import pdfplumber

    parts, n = [], 0
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            try:
                parts.append(page.extract_text() or "")
            except Exception as exc:  # one bad page must not lose the document
                parts.append(f"[page {n + 1}: extraction error {type(exc).__name__}]")
            n += 1
            page.close()
    return "\f".join(parts), n


def docx_text(path: Path) -> str:
    """The plain text of a .docx file (paragraphs and tabs kept)."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab/>", "\t", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml))


def irm_text(raw: bytes) -> str:
    """互动易 page JSON -> 问/答 text, verbatim (structural markers only)."""
    from pipeline.corpus.cn import epoch_ms_date

    doc = json.loads(raw)
    out = []
    for r in doc.get("rows") or doc.get("results") or []:
        q = (r.get("mainContent") or "").strip()
        a = (r.get("attachedContent") or "").strip()
        d = epoch_ms_date(r.get("pubDate")) or ""
        block = f"[{d} id={r.get('indexId')}]\n问：{q}"
        if a:
            block += f"\n答（{(r.get('attachedAuthor') or '').strip()}，{epoch_ms_date(r.get('attachedPubDate')) or ''}）：{a}"
        out.append(block)
    return "\n\n".join(out)


def roadshow_text(raw: bytes) -> str:
    """上证路演中心 page (as stored: {activity, kind, response}) -> 问/答 text, verbatim (structural markers only)."""
    doc = json.loads(raw)
    act = doc.get("activity") or {}
    head = f"[{act.get('title') or ''} {(act.get('startDate') or '')[:10]} activity={act.get('id')}]"
    out = [head]
    for r in ((doc.get("response") or {}).get("datas") or [{}])[0].get("records") or []:
        q = (r.get("questionContent") or "").strip()
        a = (r.get("content") or "").strip()
        who = "，".join(x for x in ((r.get("guestName") or "").strip(), (r.get("guestTitle") or "").strip(), (r.get("updTime") or "")[:16]) if x)
        if doc.get("kind") == "questions":
            out.append(f"问（{(r.get('crtTime') or '')[:16]}）：{a}")
        elif q:
            out.append(f"问：{q}\n答（{who}）：{a}")
        else:
            out.append(f"答（{who}）：{a}")
    return "\n\n".join(out)


def sns_text(raw: bytes) -> str:
    """The questions and answers of an investor Q&A platform page as dated plain text."""
    from pipeline.corpus.cn import sns_page_items

    items = sns_page_items(raw.decode("utf-8", errors="replace"))
    return "\n\n".join(f"[{i['date']}]\n问：{i['question']}" + (f"\n答：{i['answer']}" if i["answer"] else "") for i in items)


def extract_one(path: Path) -> tuple[str, str, int]:
    """-> (text, kind, pages)."""
    suf = path.suffix.lower()
    if suf == ".pdf":
        t, n = pdf_text(path)
        return t, "pdf", n
    if suf == ".docx":
        return docx_text(path), "docx", 0
    if suf == ".doc":  # legacy Word: macOS's own textutil converts it (no other dependency)
        import subprocess

        out = subprocess.run(["textutil", "-convert", "txt", "-stdout", str(path)], capture_output=True, timeout=120)
        return out.stdout.decode("utf-8", errors="replace"), "doc", 0
    raw = path.read_bytes()
    if suf == ".json":
        if raw.lstrip().startswith(b'{"activity"'):
            return roadshow_text(raw), "roadshow_json", 0
        return irm_text(raw), "irm_json", 0
    if suf == ".html":
        return sns_text(raw), "sns_html", 0
    return "", suf.lstrip("."), 0


def main(argv: list[str] | None = None) -> int:
    """Extract text for the manifest's documents not yet in the log (optionally only some firms and document types)."""
    from pipeline.corpus.cn import wait_for_load

    want = set(argv[0].split(",")) if argv and argv[0] else None
    types = set(argv[1].split(",")) if argv and len(argv) > 1 and argv[1] else None
    with open(MANIFEST, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    done = set()
    if LOG.exists():
        with open(LOG, newline="", encoding="utf-8") as fh:
            done = {r["sha256"] for r in csv.DictReader(fh)}
    new_log = not LOG.exists()
    OUT.mkdir(parents=True, exist_ok=True)
    seen = set()
    with open(LOG, "a", newline="", encoding="utf-8") as lf:
        w = csv.DictWriter(lf, fieldnames=LOG_COLS)
        if new_log:
            w.writeheader()
        for r in rows:
            sha = r["sha256"]
            if sha in seen or sha in done or (want and r["firm_id"] not in want) or (types and r["doc_type"] not in types):
                continue
            seen.add(sha)
            out = OUT / r["firm_id"] / f"{sha}.txt.gz"
            if out.exists():
                continue
            wait_for_load()
            t0 = time.time()
            status, text, kind, pages = "ok", "", "", 0
            try:
                text, kind, pages = extract_one(ROOT / r["path"])
            except Exception as exc:
                status = f"error: {type(exc).__name__}: {exc}"[:200]
            ratio = cjk_ratio(text[:200000])
            if status == "ok":
                if len(text.strip()) < 200:
                    status = "no_text_layer"
                elif r.get("language") == "zh" and ratio < 0.15:
                    status = "suspect_text_layer"
                out.parent.mkdir(parents=True, exist_ok=True)
                with gzip.open(out, "wt", encoding="utf-8") as g:
                    g.write(text)
            w.writerow(
                {
                    "sha256": sha,
                    "firm_id": r["firm_id"],
                    "path": r["path"],
                    "kind": kind,
                    "pages": pages,
                    "chars": len(text),
                    "cjk_ratio": f"{ratio:.3f}",
                    "status": status,
                    "seconds": f"{time.time() - t0:.1f}",
                }
            )
            lf.flush()
            print(f"{r['firm_id']} {kind} {pages}p {len(text)}c {status} {time.time() - t0:.0f}s {r['path']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
