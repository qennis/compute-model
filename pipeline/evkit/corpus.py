"""The document corpus a campaign searches (`evkit search <campaign> corpus ... --corpus DIR --index CSV`): the text of every archived
source in the raw layer, one file per text version, and an index of each source's URL and title.

Versions, as research.search ranks them (the best one is kept per source): <S-id>-v1.txt from the source's first archived payload
(raw/sources/<S-id>/payload.*), -v2 from its Wayback copy (wayback.*), -v3 from its latest later capture (raw/manifests/captures.csv,
FIX-039). Text comes from evkit's own extractor, so a corpus passage reads as the gate will read the capture. Local sources (L-, a
project file) are left to `evkit search ... data`. The corpus is derived and rebuilt at will (build/evkit_corpus, gitignored);
the raw layer is only read.

Usage: python -m pipeline.evkit.corpus [--out build/evkit_corpus] [--workers N]
"""

from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "evkit_corpus"


def _write(task: tuple[str, str, str]) -> str:
    """Extract one payload's text into <out>/<name>; '' on success, else why it was skipped."""
    src, dst, ctype = task
    from .extract import extract

    p = Path(src)
    if not p.exists():
        return f"{src}: missing"
    try:
        text = extract(p.read_bytes(), ctype, "").full_text()
    except Exception as e:  # noqa: BLE001 - a payload the extractor cannot read is skipped and reported, not fatal
        return f"{src}: {type(e).__name__}: {e}"[:300]
    if not text.strip():
        return f"{src}: no text"
    Path(dst).write_text(text)
    return ""


def tasks(root: Path, out: Path) -> list[tuple[str, str, str]]:
    """(payload, output text file, content type) for every archived and Wayback payload in the sources manifest."""
    m = pd.read_csv(root / "raw" / "manifests" / "sources.csv", dtype=str, keep_default_na=False)
    t = []
    for r in m.itertuples():
        if r.archive_path:
            t.append((str(root / r.archive_path), str(out / f"{r.source_id}-v1.txt"), r.content_type))
        if r.wayback_path:
            t.append((str(root / r.wayback_path), str(out / f"{r.source_id}-v2.txt"), ""))
    cp = root / "raw" / "manifests" / "captures.csv"
    if cp.exists():
        c = pd.read_csv(cp, dtype=str, keep_default_na=False).sort_values("retrieved_at")
        for r in c.drop_duplicates("source_id", keep="last").itertuples():
            if r.archive_path and r.access_status == "ok":
                t.append((str(root / r.archive_path), str(out / f"{r.source_id}-v3.txt"), r.content_type))
    return t


def index(root: Path, out: Path) -> Path:
    """<out>_index.csv beside the corpus (inside it the index would be searched too): source_id, url, title, corrections applied."""
    from pipeline.evidence.source_corrections import corrected

    s = corrected(None, root / "evidence" / "tables")
    p = out / ".." / f"{out.name}_index.csv"
    s[["source_id", "url", "title"]].to_csv(p, index=False)
    return p.resolve()


def build(root: Path = ROOT, out: Path = OUT, workers: int | None = None) -> tuple[int, list[str]]:
    """Extract every payload's text in parallel and write the index; return (texts written, skipped)."""
    out.mkdir(parents=True, exist_ok=True)
    t = tasks(root, out)
    with ProcessPoolExecutor(workers or os.cpu_count() or 8) as ex:
        skipped = [s for s in ex.map(_write, t, chunksize=4) if s]
    index(root, out)
    return len(t) - len(skipped), skipped


def main() -> None:
    """Command line: build the text corpus."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--workers", type=int)
    a = ap.parse_args()
    n, skipped = build(ROOT, Path(a.out), a.workers)
    print(f"{n} texts -> {a.out}; index {Path(a.out).name}_index.csv beside it; {len(skipped)} skipped")
    for s in skipped[:20]:
        print("  ", s)


if __name__ == "__main__":
    main()
