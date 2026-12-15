"""Researcher-side helpers: they enforce plan-before-query, log queries and hits in one step, lint a packet before capture,
and check that a brief's parameters can be researched at all.

  preflight()  BEFORE the plan, and the only search allowed before it: counts (not passages) of corpus hits per
               parameter keyword set, plus a definition check. Output says researchable / discovery-only / needs a
               definition card. Counts do not show content, so they inform the plan without letting results steer it.
  search()     the only way to search during a campaign: refuses without a registered plan, runs the search, and logs
               the query (planned if it equals, contains or is contained in a planned query) and every hit as a
               result 'seen' in one step. The researcher then only logs dispositions for what it opened (batch: disposition_batch()).
  lint()       schema + number-in-quote check on a packet with no capture (G3 alone), so problems surface while
               the source is still open.
  data         the project's data files (trade_data/out, the research tables: evkit.toml `data_corpus`; its own series are
               the right evidence for quantities such as leakage and decay) are a second corpus:
               `search ... data`, `show` and `preflight` read them. A file's id is "D-" + sha1(its path)[:10], its URL
               "match:<path>"; cite it through a manual capture of the file (`evkit capture match:<path> --manual <path>`).
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from .claims import ClaimPacket
from .ledger import Ledger

PLACEHOLDER_SIGNS = ("placeholder", "no source", "no evidence", "own row (was a shared default)", "copied from")
UNOBSERVABLE_SIGNS = ("design_out", "sub_end_yr", "r_keep", "dom_start_yr", "dom_end_yr", "tau_", "factor")


def definition_check(param: str, definition: str) -> list[str]:
    """Problems with a parameter's definition that should be fixed before researching it."""
    issues = []
    d = definition.lower()
    if any(s in d for s in PLACEHOLDER_SIGNS):
        issues.append(
            "definition says placeholder / no source: write a definition card (observable, unit, population, "
            "as-of, what record would measure it) before researching"
        )
    if any(s in param for s in UNOBSERVABLE_SIGNS):
        issues.append(
            "counterfactual or model-internal quantity: research its observable proxies (state them in the card) or elicit it; a direct record is unlikely"
        )
    if len(definition) < 60:
        issues.append("definition too short to research")
    return issues


def corpus_files(corpus: Path) -> list[Path]:
    """The text files of a corpus directory (or the one file named), hidden files and directories skipped."""
    corpus = Path(corpus)
    if corpus.is_file():
        return [corpus]
    return sorted(f for f in corpus.rglob("*") if f.is_file() and not any(x.startswith(".") for x in f.relative_to(corpus).parts))


def _text(f: Path) -> str | None:
    data = f.read_bytes()
    return None if b"\0" in data[:8192] else data.decode("utf-8", errors="replace")  # binary files are skipped


def grep_lines(corpus: Path, pattern: str) -> dict[str, int]:
    """{path: number of matching lines}, case-insensitive, for the files that match: what `rg -c -i` gave in the prototype,
    in Python so that it needs no ripgrep binary (the MATCH machine has none)."""
    rx = re.compile(pattern, re.I)
    out = {}
    for f in corpus_files(corpus):
        t = _text(f)
        if t is None or not rx.search(t):
            continue
        out[str(f)] = sum(1 for line in t.splitlines() if rx.search(line))
    return out


def snippets(path: str | Path, pattern: str, width: int = 120, n: int = 2) -> list[str]:
    """Up to `n` matches with `width` characters either side on their line (the prototype's `rg -o -m 2`)."""
    rx = re.compile(f".{{0,{width}}}(?:{pattern}).{{0,{width}}}", re.I)
    t = _text(Path(path)) or ""
    out: list[str] = []
    for line in t.splitlines():
        out += [m.group(0).strip() for m in rx.finditer(line)]
        if len(out) >= n:
            break
    return out[:n]


DATA_SUFFIXES = (".csv", ".tsv", ".json", ".txt")


def data_id(rel: str) -> str:
    """A stable id for a data file: D- and a hash of its relative path."""
    return "D-" + hashlib.sha1(rel.encode()).hexdigest()[:10]


def data_files(roots: list[Path], base: Path) -> dict[str, tuple[str, Path]]:
    """{data id: (path relative to base, file)} for the data files (csv, tsv, json, txt) under the roots."""
    out = {}
    for r in roots:
        for f in corpus_files(Path(r)):
            if f.suffix.lower() in DATA_SUFFIXES:
                try:
                    rel = f.resolve().relative_to(Path(base).resolve()).as_posix()
                except ValueError:  # a root outside the project (--corpus): its absolute path
                    rel = f.resolve().as_posix()
                out[data_id(rel)] = (rel, f)
    return out


def data_grep(roots: list[Path], base: Path, pattern: str) -> dict[str, tuple[str, Path, int]]:
    """{data id: (relative path, file, matching lines)} for the data files that match."""
    rx = re.compile(pattern, re.I)
    out = {}
    for i, (rel, f) in data_files(roots, base).items():
        t = _text(f)
        if t is not None and rx.search(t):
            out[i] = (rel, f, sum(1 for line in t.splitlines() if rx.search(line)))
    return out


def corpus_count(corpus: Path, pattern: str) -> int:
    """The number of matching lines for a pattern across the corpus."""
    return len(grep_lines(corpus, pattern))


def corpus_count_numeric(corpus: Path, pattern: str) -> int:
    """Documents where the keyword sits within 60 characters of a number (a bare keyword count overstates: 'drift' can hit
    often with no rate anywhere)."""
    return corpus_count(corpus, f"(?:{pattern}).{{0,60}}\\d|\\d.{{0,60}}(?:{pattern})")


def show(
    campaign: Path,
    source_id: str,
    pattern: str,
    corpus: Path | None,
    context: int = 300,
    max_hits: int = 5,
    data_roots: list[Path] | None = None,
    data_base: Path | None = None,
) -> list[str]:
    """Passages around a pattern in a document that has already appeared as a logged hit in this campaign (reading
    is allowed only after a logged search found the document). A data file (D- id) is shown as whole lines, each matching
    line under the file's first line (a table's header), so a number is never read without its column."""
    led = Ledger(campaign / "ledger.jsonl")
    if not any(r["type"] == "result" and r.get("capture_id") == f"SRC:{source_id}" for r in led.records()):
        raise PermissionError(f"{source_id} has not appeared as a hit of a logged search in this campaign")
    if source_id.startswith("D-"):
        hit = data_files(data_roots or [], data_base or Path.cwd()).get(source_id)
        if not hit:
            return []
        lines = (_text(hit[1]) or "").splitlines()
        rx = re.compile(pattern, re.I)
        return [f"{hit[0]}\n{lines[0]}\n{line}" for line in lines[1:] if rx.search(line)][:max_hits]
    if corpus is None:
        raise ValueError("showing a corpus document needs --corpus")
    files = sorted(Path(corpus).glob(f"{source_id}-*.txt"), key=lambda p: ("-v3" in p.name, "-v2" in p.name), reverse=True)
    if not files:
        return []
    t = files[0].read_text(errors="replace")
    return [t[max(0, m.start() - context) : m.end() + context] for m in list(re.finditer(pattern, t, re.I))[:max_hits]]


def preflight(params: dict[str, dict], corpus: Path | None, data_roots: list[Path] | None = None, data_base: Path | None = None) -> list[dict]:
    """params: {param_id: {"definition": str, "keywords": [regex, ...]}} -> one verdict per parameter. With data roots,
    each keyword's count of matching data files is given too ("data_files"), and counts as coverage."""
    out = []
    for p, info in params.items():
        issues = definition_check(p, info.get("definition", ""))
        counts: dict[str, dict[str, int]] = (
            {k: {"docs": corpus_count(corpus, k), "near_a_number": corpus_count_numeric(corpus, k)} for k in info.get("keywords", [])} if corpus else {}
        )
        if data_roots:
            for k in info.get("keywords", []):
                counts.setdefault(k, {})["data_files"] = len(data_grep(data_roots, data_base or Path.cwd(), k))
        covered = sum(c.get("near_a_number", 0) + c.get("data_files", 0) for c in counts.values())
        searched = bool(corpus or data_roots)
        verdict = (
            "needs a definition card"
            if issues and any("definition card" in i for i in issues)
            else "discovery-only (no corpus passage with a number near the keywords)"
            if searched and covered == 0
            else "researchable"
        )
        out.append({"param": p, "verdict": verdict, "issues": issues, "corpus_hits_by_keyword": counts})
    return out


def is_planned(led: Ledger, query: str) -> bool:
    """Whether a query is one of the plan's queries or a refinement of one."""
    plan = next((r for r in led.records() if r["type"] == "plan"), {})
    ql = query.strip().lower()
    for q in plan.get("queries", []):
        pq = q.split(":", 1)[-1].strip().lower()
        if pq and (ql == pq or pq in ql or ql in pq):
            return True
    return False


def search(
    campaign: Path,
    engine: str,
    query: str,
    corpus: Path | None = None,
    index_csv: Path | None = None,
    max_hits: int = 50,
    params: list[str] | None = None,
    user_agent: str = "",
    data_roots: list[Path] | None = None,
    data_base: Path | None = None,
) -> list[dict]:
    """Run one logged search (corpus, data or an official connector) for a campaign; return its hits."""
    led = Ledger(campaign / "ledger.jsonl")
    if not led.plan_hash:
        raise RuntimeError("no plan registered: run `evkit plan` first (preflight counts are the only pre-plan search)")
    # planned if it is a planned query or a refinement of one (contains it, or is contained by it): exact matching would
    # mark every regex refinement unplanned, which makes the flag meaningless
    planned = is_planned(led, query)
    n_prior = sum(1 for r in led.records() if r["type"] == "query")
    qid = f"q{n_prior + 1:03d}"
    hits: list[dict] = []
    if engine == "corpus":
        if corpus is None:
            raise ValueError("a corpus search needs --corpus")
        idx = {}
        if index_csv:
            import pandas as pd

            idx = pd.read_csv(index_csv, dtype=str, keep_default_na=False).set_index("source_id").to_dict("index")
        # one hit per source (not one per text version), best text version kept
        by_src: dict[str, tuple[int, str, int]] = {}
        for path, n in grep_lines(corpus, query).items():
            sid = "-".join(Path(path).stem.split("-")[:2])
            rank = 3 if "-v3" in path else 2 if "-v2" in path else 1
            if sid not in by_src or rank > by_src[sid][2]:
                by_src[sid] = (n, path, rank)
        for sid, (n, path, _) in sorted(by_src.items(), key=lambda kv: -kv[1][0])[:max_hits]:
            meta = idx.get(sid, {})
            hits.append(
                {
                    "url": meta.get("url", f"corpus:{sid}"),
                    "title": meta.get("title", ""),
                    "source_id": sid,
                    "matches": n,
                    "path": path,
                    "snippets": snippets(path, query),
                }
            )
    elif engine == "data":
        if not data_roots:
            raise ValueError("a data search needs data roots (evkit.toml data_corpus, or --corpus)")
        found = data_grep(data_roots, data_base or Path.cwd(), query)
        for sid, (rel, f, n) in sorted(found.items(), key=lambda kv: (-kv[1][2], kv[1][0]))[:max_hits]:
            header = ((_text(f) or "").splitlines() or [""])[0][:300]
            hits.append(
                {"url": f"match:{rel}", "title": rel, "source_id": sid, "matches": n, "path": rel, "snippets": [f"[columns] {header}", *snippets(f, query)]}
            )
    else:
        # official connectors: the hits are document URLs to capture (tier api/http), logged as 'seen'
        from .connectors.official import REGISTRY

        if engine not in REGISTRY or not hasattr(REGISTRY[engine], "search"):
            raise ValueError(f"engine {engine!r} has no search; connectors with search: {[k for k, c in REGISTRY.items() if hasattr(c, 'search')]}")
        if not user_agent:
            raise ValueError("connector searches need the configured user agent")
        conn: Any = REGISTRY[engine](user_agent)
        kw = {"mailto": user_agent.split("contact:")[-1].strip(" )")} if engine == "openalex" else {}
        for hit in conn.search(query, **kw)[:max_hits]:
            hits.append(
                {
                    "url": hit.url,
                    "title": hit.title,
                    "source_id": "",
                    "matches": "",
                    "date": hit.date,
                    "ident": hit.ident,
                    "snippets": [hit.snippet] if hit.snippet else [],
                }
            )
    led.query(qid, engine, query, len(hits), planned, params)
    for h in hits:
        led.result(
            qid,
            h["url"],
            h["title"],
            "seen",
            capture_id=f"SRC:{h['source_id']}" if engine in ("corpus", "data") else "",
            note=f"auto-logged hit ({h.get('matches', '')} matches)",
        )
    return [{"query_id": qid, **h} for h in hits]


def disposition_batch(campaign: Path, items: list[dict]) -> None:
    """items: [{"query_id", "url", "disposition", "title"?, "capture_id"?, "note"?}] - one call for many results."""
    led = Ledger(campaign / "ledger.jsonl")
    for it in items:
        led.result(
            it["query_id"], it["url"], it.get("title", ""), it["disposition"], it.get("capture_id", ""), it.get("note", ""), it.get("direction_seen", "")
        )


def lint(packet: dict) -> list[str]:
    """The gate's number checks (G3) on a packet before any capture exists, plus a definitional-inversion hint."""
    from .claims import check_numbers

    problems = []
    try:
        p = ClaimPacket(**packet)
    except Exception as exc:  # noqa: BLE001
        return [f"schema: {exc}"]
    g3, _ = check_numbers(p)
    problems += g3
    if re.search(r"\b(import reliance|imported|import share)\b", p.quote, re.I) and "supply" in p.target_parameter:
        problems.append("possible definitional inversion: an import share filed against a supply parameter - say how it maps in `quantity`")
    if not p.query_id:
        problems.append("no query_id: every packet must come from a logged query")
    return problems
