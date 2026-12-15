"""A full-text index over the corpus's extracted text, for research: search by words, firm, document type and date.

Builds build/corpus_index.sqlite (gitignored, regenerable) from pipeline.corpus.lookup's documents: each document's extracted text
(build/corpus_text/..., gzip) is cut into passages of about 1,500 characters at line ends, and the passages go into an SQLite FTS5
table. Chinese and Japanese characters are indexed one character per token (a space is put between them in the indexed copy only),
so a query's CJK run is matched as a phrase of consecutive characters; the passage shown is the original text. Re-running indexes
only documents not yet in the index (a document whose text appears later, such as the Chinese periodic reports still being
extracted, is picked up then).

The index is a finding aid, not evidence: a claim quotes the stored payload (pipeline.evidence.ingest, `corpus_sha256`), whose
text may differ in layout from the extracted text here.

Build:  PYTHONPATH=. nice -n 10 <py> -m pipeline.corpus.index build
Search: PYTHONPATH=. <py> -m pipeline.corpus.index search "installed base" --firm asml,lam --type call --since 2023 [-n 20]
        (FTS5 syntax: words are ANDed; "quoted phrases"; OR; NEAR(a b, 10); prefix*. CJK text is a phrase by itself.)
Read:   PYTHONPATH=. <py> -m pipeline.corpus.index show <sha256 prefix> [--at PASSAGE] [--n 3]   (passages in order)
Docs:   PYTHONPATH=. <py> -m pipeline.corpus.index docs --firm naura --type annual   (list documents with their sha256 and path)

Web captures: `build` also indexes the evkit captures (evidence/evkit/store/<xx>/<C-id>/ and their copies in
raw/sources/<S-id>/captures/<C-id>/) as doc type `web`: the payload's text as pipeline.evidence.quote_check reads it for quote
matching (HTML stripped by BeautifulSoup, PDFs by pypdf/pdfminer; cached in .cache/source_text), firm = the capture's domain
(www. dropped; `manual` for a manual capture), date = the capture's fetch date. Their key is the capture id, so
`show C-df3fed2c` opens one and a claim cites it as `capture_id`. Error captures (HTTP 4xx/5xx), opaque payloads (.bin) and
payloads already indexed as a corpus document (same sha256) or as an earlier capture are skipped.
        PYTHONPATH=. <py> -m pipeline.corpus.index search "910C" --type web --firm reuters.com
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlparse

from pipeline.corpus.lookup import ROOT, docs

DB = ROOT / "build" / "corpus_index.sqlite"
CJK = re.compile(r"([぀-ヿ㐀-䶿一-鿿豈-﫿ｦ-ﾟ])")
PASSAGE = 1500
STORE = ROOT / "evidence" / "evkit" / "store"  # evkit's capture store: <xx>/<C-id>/capture.json + payload.*
SOURCES = ROOT / "raw" / "sources"  # captures copied into the raw layer: <S-id>/captures/<C-id>/
WEB_SKIP = (".bin",)


def spaced(text: str) -> str:
    """The indexed copy: every CJK character its own token."""
    return CJK.sub(r" \1 ", text)


def passages(text: str) -> list[str]:
    """Split a document's text into passages of at most PASSAGE characters, on line ends where possible."""
    out: list[str] = []
    cur: list[str] = []
    n = 0
    for line in text.splitlines(keepends=True):
        while len(line) > PASSAGE:  # a page with no line ends
            out.append("".join(cur) + line[:PASSAGE] if cur else line[:PASSAGE])
            cur, n, line = [], 0, line[PASSAGE:]
        if n + len(line) > PASSAGE and cur:
            out.append("".join(cur))
            cur, n = [], 0
        cur.append(line)
        n += len(line)
    if cur:
        out.append("".join(cur))
    return [p for p in out if p.strip()]


def connect() -> sqlite3.Connection:
    """Open the index database, creating its tables when missing."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript("""
        create table if not exists docs(sha256 text primary key, path text, url text, firm_id text, doc_type text, period text,
                                        date text, language text, title text, text_path text, manifest text, kind text,
                                        n_passages integer, chars integer);
        create table if not exists passages(rowid integer primary key, sha256 text, seq integer, body text);
        create index if not exists passages_doc on passages(sha256, seq);
        create virtual table if not exists fts using fts5(body, content='', tokenize='unicode61 remove_diacritics 2');
    """)
    return con


def capture_text(p: Path) -> str:
    """The payload's text as pipeline.evidence.quote_check reads it (cached there), runs of blank space folded: a hit is quotable."""
    from pipeline.evidence import quote_check

    try:
        text = quote_check.source_text("", str(p.relative_to(ROOT)))
    except ValueError:  # outside the repository (a test's fixture): no cache
        text = quote_check.extract(p)
    text = re.sub(r"[ \t\f\v\xa0]+", " ", text)
    return re.sub(r" ?\n[ \n]*", "\n", text).strip()


def _title(p: Path, url: str) -> str:
    if p.suffix in (".html", ".htm"):
        m = re.search(rb"<title[^>]*>(.*?)</title>", p.read_bytes()[:200_000], re.I | re.S)
        if m:
            import html

            t = re.sub(r"\s+", " ", html.unescape(m.group(1).decode("utf-8", "replace"))).strip()
            if t:
                return t
    return url.rstrip("/").rsplit("/", 1)[-1] or url


def web_docs(skip_sha: set[str] | frozenset[str] = frozenset()) -> list[tuple[str, Path, dict]]:
    """(capture id, payload path, capture.json) for every indexable evkit capture, the earliest capture of each payload."""
    found: dict[str, tuple[Path, dict]] = {}
    for base, pattern in ((SOURCES, "*/captures/*/capture.json"), (STORE, "*/*/capture.json")):  # the raw-layer copy first
        if not base.exists():
            continue
        for cj in sorted(base.glob(pattern)):
            try:
                c = json.loads(cj.read_text())
            except (OSError, ValueError):
                continue
            cid = c.get("capture_id") or cj.parent.name
            pay = next((q for q in cj.parent.glob("payload.*")), None)
            if cid in found or pay is None or pay.suffix in WEB_SKIP:
                continue
            st = c.get("http_status")
            if isinstance(st, int) and st >= 400:
                continue
            found[cid] = (pay, c)
    out, seen = [], set(skip_sha)
    for cid, (pay, c) in sorted(found.items(), key=lambda kv: (kv[1][1].get("fetched_at") or "", kv[0])):
        sha = c.get("payload_sha256", "")
        if sha and sha in seen:
            continue
        seen.add(sha)
        out.append((cid, pay, c))
    return out


def _insert(con: sqlite3.Connection, row: tuple, text: str) -> None:
    ps = passages(text)
    con.execute("delete from docs where sha256 = ?", (row[0],))
    con.execute("insert into docs values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (*row, len(ps), len(text)))
    for i, p in enumerate(ps):
        cur = con.execute("insert into passages(sha256, seq, body) values (?,?,?)", (row[0], i, p))
        con.execute("insert into fts(rowid, body) values (?,?)", (cur.lastrowid, spaced(p)))


def build_web(con: sqlite3.Connection, have: set[str], corpus_sha: set[str]) -> int:
    """Index the evkit web captures that are not corpus documents; returns how many were added."""
    added = 0
    for cid, pay, c in web_docs(corpus_sha):
        if cid in have:
            continue
        try:
            text = capture_text(pay)
        except Exception as e:  # malformed payloads raise many exception types; one bad capture never stops the build
            print(f"  {cid}: no text ({type(e).__name__})", flush=True)
            continue
        url = c.get("final_url") or c.get("url", "")
        host = (urlparse(url).hostname or "").removeprefix("www.") if "://" in url else ""
        path = str(pay.relative_to(ROOT)) if pay.is_relative_to(ROOT) else str(pay)
        date = (c.get("fetched_at") or "")[:10]
        _insert(
            con,
            (
                cid,
                path,
                url,
                host or "manual",
                "web",
                "",
                date,
                "",
                _title(pay, url),
                "",
                "evkit",
                f"capture ({c.get('payload_kind', '')}; {c.get('content_type', '')}; payload sha256 {c.get('payload_sha256', '')})",
            ),
            text,
        )
        added += 1
        if added % 100 == 0:
            con.commit()
            print(f"  {added} web captures indexed", flush=True)
    con.commit()
    return added


def build() -> int:
    """Index every corpus document (and web capture) not yet indexed; returns how many were added."""
    con = connect()
    have = {r[0] for r in con.execute("select sha256 from docs where n_passages > 0")}
    added = 0
    corpus = docs()
    for d in corpus.values():
        if d.sha256 in have or not d.text_path or not (ROOT / d.text_path).exists():
            continue
        try:
            text = gzip.open(ROOT / d.text_path, "rt", encoding="utf-8", errors="replace").read()
        except (OSError, EOFError):
            continue
        _insert(con, (d.sha256, d.path, d.url, d.firm_id, d.doc_type, d.period, d.date, d.language, d.title, d.text_path, d.manifest, d.kind), text)
        added += 1
        if added % 200 == 0:
            con.commit()
            print(f"  {added} documents indexed", flush=True)
    con.commit()
    web = build_web(con, have, set(corpus))
    n = con.execute("select count(*), sum(n_passages) from docs").fetchone()
    print(
        f"indexed {added} new document(s) and {web} new web capture(s); {n[0]} documents, {n[1]} passages in {DB.relative_to(ROOT) if DB.is_relative_to(ROOT) else DB}"
    )
    return 0


def fts_query(q: str) -> str:
    """CJK runs become phrases of single-character tokens; the rest is passed to FTS5 as written."""

    def phrase(m: re.Match) -> str:
        return '"' + " ".join(m.group(0)) + '"'

    return re.sub(r"[぀-ヿ㐀-䶿一-鿿豈-﫿ｦ-ﾟ]+", phrase, q)


def short(sha: str) -> str:
    """A document's printed key: a payload sha256's first 16 hex digits, or a capture id in full."""
    return sha if sha.startswith("C-") else sha[:16]


def filters(a: argparse.Namespace) -> tuple[str, list]:
    """The SQL WHERE fragment and its arguments for the firm, type and date options."""
    where, args = [], []
    if a.firm:
        fs = a.firm.split(",")
        where.append(f"d.firm_id in ({','.join('?' * len(fs))})")
        args += fs
    if a.type:
        ts = a.type.split(",")
        where.append("(" + " or ".join("d.doc_type like ?" for _ in ts) + ")")
        args += [f"%{t}%" for t in ts]
    if a.since:
        where.append("(d.date >= ? or d.period >= ?)")
        args += [a.since, a.since]
    if a.until:
        where.append("d.date <= ?")
        args.append(a.until)
    return (" and " + " and ".join(where)) if where else "", args


def search(a: argparse.Namespace) -> int:
    """Print the passages best matching a full-text query."""
    con = connect()
    w, args = filters(a)
    rows = con.execute(
        f"""select d.sha256, d.firm_id, d.doc_type, d.period, d.date, d.title, p.seq, p.body, d.path
                           from fts join passages p on p.rowid = fts.rowid join docs d on d.sha256 = p.sha256
                           where fts match ? {w} order by bm25(fts) limit ?""",
        [fts_query(a.query), *args, a.n],
    ).fetchall()
    terms = [t for t in re.findall(r"[\w一-鿿]{3,}", a.query) if t.upper() not in ("AND", "OR", "NOT", "NEAR")]
    for sha, firm, dt, per, date, title, seq, body, path in rows:
        flat = re.sub(r"\s+", " ", body)
        i = min([flat.lower().find(t.lower()) for t in terms if flat.lower().find(t.lower()) >= 0] or [0])
        snip = flat[max(0, i - a.width // 3) : max(0, i - a.width // 3) + a.width]
        print(f"[{short(sha)} #{seq}] {firm} | {dt} | {per} | {date} | {title[:70]}\n  {path}\n  ...{snip}...\n")
    print(f"{len(rows)} passage(s)")
    return 0


def show(a: argparse.Namespace) -> int:
    """Print one document (matched by SHA-256 prefix) and its metadata."""
    con = connect()
    d = con.execute("select sha256, firm_id, doc_type, period, date, title, path, url, n_passages from docs where sha256 like ?", (a.sha + "%",)).fetchall()
    if len(d) != 1:
        print(f"{len(d)} documents match {a.sha!r}")
        return 1
    sha, firm, dt, per, date, title, path, url, n = d[0]
    print(f"{sha}\n{firm} | {dt} | {per} | {date} | {title}\n{path}\n{url}\n{n} passages\n")
    for seq, body in con.execute("select seq, body from passages where sha256 = ? and seq >= ? order by seq limit ?", (sha, a.at, a.n)):
        print(f"--- #{seq} ---\n{body}")
    return 0


def list_docs(a: argparse.Namespace) -> int:
    """Print the indexed documents matching the filters."""
    con = connect()
    w, args = filters(a)
    rows = con.execute(
        f"select sha256, firm_id, doc_type, period, date, chars, title, path from docs d where 1=1 {w} order by firm_id, date limit ?", [*args, a.n]
    ).fetchall()
    for r in rows:
        print(f"{short(r[0])}  {r[1]:<14} {r[2]:<22} {r[3]:<14} {r[4]:<10} {r[5]:>9}  {r[6][:60]}  {r[7]}")
    print(f"{len(rows)} document(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Command line: build, search, docs, show."""
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    for name in ("search", "docs"):
        s = sub.add_parser(name)
        if name == "search":
            s.add_argument("query")
            s.add_argument("--width", type=int, default=600)
        s.add_argument("--firm", default="")
        s.add_argument("--type", default="", help="comma list; substring of doc_type (annual, call, transcript, ir_activity, web, ...)")
        s.add_argument("--since", default="")
        s.add_argument("--until", default="")
        s.add_argument("-n", type=int, default=20 if name == "search" else 200)
    s = sub.add_parser("show")
    s.add_argument("sha", help="sha256 prefix, or an evkit capture id (prefix) for a web capture")
    s.add_argument("--at", type=int, default=0)
    s.add_argument("--n", type=int, default=3)
    a = ap.parse_args(argv)
    return {"build": lambda: build(), "search": lambda: search(a), "show": lambda: show(a), "docs": lambda: list_docs(a)}[a.cmd]()


if __name__ == "__main__":
    sys.exit(main())
