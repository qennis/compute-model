"""Paid-text check (D-RS-SEMIP-03): are the runs that tracked files share with the paid SemiAnalysis captures, and that are found only in
the 6 Dec 2026 plain-curl captures of 4 posts, present in an anonymous fetch of the same pages?

1. Re-fetches the 4 post URLs through evkit's HttpFetcher (tier http, no cookies, no sign-in, robots respected, evkit.toml's
   User-Agent) into this worktree's store; manifest validation/restructure/semip/captures_2026-12-07/manifest_refetch.csv.
2. Shingles (26 words, this module's tokeniser): S = shingles of tracked files at the base commit that are also in a paid capture's text
   (the private extracted texts, passed with --paid-text, never in the repo). Per curl capture c: S_c = S that occur in c's text;
   counts found / absent in the new fetch. Output: SEMIP_PRIVFLAG.csv (counts only, no text); SEMIP_PRIVATE_RUNS.csv only if absent.
Usage: python -m pipeline.restructure.semip_privflag --paid-text DIR [--no-fetch]
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import tomllib
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from pipeline.paths import worktrees_dir

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "semip"
MAN = OUT / "captures_2026-12-07" / "manifest_refetch.csv"
BASE = "8904cb49"
INTEGRATION_STORE = worktrees_dir() / "integration" / "evidence" / "evkit" / "store"  # read only
CURL = {
    "C-257ce85789899c16": "https://newsletter.semianalysis.com/p/huawei-ai-cloudmatrix-384-chinas-answer-to-nvidia-gb200-nvl72",
    "C-c009bb352ba2c191": "https://newsletter.semianalysis.com/p/fab-whack-a-mole-chinese-companies",
    "C-a76d797efc4ff832": "https://newsletter.semianalysis.com/p/no-red-flags-jensen-is-back-but-things",
    "C-ddff139c20738402": "https://newsletter.semianalysis.com/p/nvidia-and-the-world-without-jensen",
}
N = 26
W = re.compile(r"[a-z0-9]+(?:['.,][a-z0-9]+)*")


def words(s: str) -> list[str]:
    """The words of a text (NFKC, casefold, plain apostrophes)."""
    return W.findall(unicodedata.normalize("NFKC", s).casefold().replace("’", "'").replace("‘", "'"))


def shingles(ws: list[str]) -> set[str]:
    """Every run of N consecutive words."""
    return {" ".join(ws[i : i + N]) for i in range(len(ws) - N + 1)}


def text_of(path: Path) -> str:
    """A file's extracted text, in memory."""
    from pipeline.evidence.quote_check import _extract  # in memory, no cache

    return _extract(path)


def tracked_base_texts():
    """(path, text) of every tracked text file at the base commit."""
    files = subprocess.run(["git", "ls-tree", "-r", "--name-only", BASE], cwd=ROOT, capture_output=True, text=True).stdout.split()
    for f in files:
        if f.startswith(("raw/filings",)) or f.endswith((".parquet", ".npz", ".png", ".pdf", ".gz", ".xlsx", ".xls", ".zip")):
            continue
        b = subprocess.run(["git", "show", f"{BASE}:{f}"], cwd=ROOT, capture_output=True).stdout
        if b"\0" in b[:4096] or len(b) > 100_000_000:
            continue
        yield f, b.decode("utf-8", "replace")


def main() -> None:
    """Re-fetch the posts anonymously and report which shared word runs the anonymous pages also hold."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--paid-text", required=True)
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    from pipeline.evkit.capture import HttpFetcher, Store

    store = Store(ROOT / "evidence" / "evkit" / "store")
    new = {}
    if not a.no_fetch:
        ua = tomllib.loads((ROOT / "evkit.toml").read_text())["user_agent"]
        f = HttpFetcher(store, ua)
        rows = []
        for cid, url in CURL.items():
            cap = f.fetch(url)
            new[cid] = cap
            rows.append(
                dict(
                    url=url,
                    file=cap.capture_id,
                    sha256=cap.payload_sha256,
                    http=cap.http_status,
                    bytes=cap.payload_bytes,
                    retrieved=cap.fetched_at,
                    method=f"evkit HttpFetcher tier http, anonymous (no cookies, no sign-in), UA {ua}",
                    replaces_flag_of=cid,
                )
            )
        with open(MAN, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    else:
        m = pd.read_csv(MAN, dtype=str)
        new = {r.replaces_flag_of: store.load(r.file) for r in m.itertuples()}
    paid = set()
    for p in Path(a.paid_text).glob("*.txt"):
        paid |= shingles(words(p.read_text(errors="replace")))
    S, where = set(), {}
    for f, t in tracked_base_texts():
        s = shingles(words(t)) & paid
        if s:
            S |= s
            for x in s:
                where.setdefault(x, set()).add(f)
    out, absent_rows = [], []
    for cid, url in CURL.items():
        old = INTEGRATION_STORE / cid[2:4] / cid / "payload.html"
        cur = shingles(words(text_of(old)))
        Sc = S & cur
        cap = new[cid]
        today = shingles(words(text_of(store.dir_for(cap.capture_id) / Path(cap.payload_path).name))) if cap.payload_path else set()
        found = Sc & today
        out.append(
            dict(
                curl_capture=cid,
                url=url,
                new_capture=cap.capture_id,
                new_http=cap.http_status,
                new_bytes=cap.payload_bytes,
                shared_shingles_in_curl_capture=len(Sc),
                found_in_anonymous_fetch=len(found),
                absent=len(Sc - found),
                tracked_files_holding_them=len({f for x in Sc for f in where[x]}),
            )
        )
        for x in Sc - found:
            for f in where[x]:
                absent_rows.append(dict(curl_capture=cid, path=f))
    pd.DataFrame(out).to_csv(OUT / "SEMIP_PRIVFLAG.csv", index=False)
    if absent_rows:
        pd.DataFrame(absent_rows).value_counts().rename("shingles").reset_index().to_csv(OUT / "SEMIP_PRIVATE_RUNS.csv", index=False)
    print(f"shared shingles (tracked at base x paid) {len(S)}; per curl capture:")
    for r in out:
        print(
            f"  {r['curl_capture']}: in curl {r['shared_shingles_in_curl_capture']}, found today {r['found_in_anonymous_fetch']}, "
            f"absent {r['absent']}; http {r['new_http']}, bytes {r['new_bytes']}"
        )
    print(f"retrieved {datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}")


def whole_page() -> None:
    """Every 26-word shingle of each curl capture's whole page: found / absent in the anonymous re-fetch (SEMIP_PRIVFLAG.csv columns)."""
    from pipeline.evkit.capture import Store

    store = Store(ROOT / "evidence" / "evkit" / "store")
    m = pd.read_csv(MAN, dtype=str)
    out = pd.read_csv(OUT / "SEMIP_PRIVFLAG.csv")
    for r in m.itertuples():
        old = shingles(words(text_of(INTEGRATION_STORE / r.replaces_flag_of[2:4] / r.replaces_flag_of / "payload.html")))
        c = store.load(r.file)
        new = shingles(words(text_of(store.dir_for(r.file) / Path(c.payload_path).name)))
        i = out.index[out.curl_capture == r.replaces_flag_of]
        out.loc[i, "whole_page_shingles"] = len(old)
        out.loc[i, "whole_page_found_today"] = len(old & new)
        out.loc[i, "whole_page_absent_today"] = len(old - new)
    out.to_csv(OUT / "SEMIP_PRIVFLAG.csv", index=False)


AFFECTED = [
    "QS-SEMI-023",
    "QS-SEMI-024",
    "QS-SEMI-025",
    "QS-SEMI-029",
    "QS-SEMI-030",
    "QS-SEMI-037",
    "QS-USS-008",
    "QS-USS-008-l1",
    "QS-USS-009",
    "QS-USS-009-l1",
]
R4 = ["raw/legacy/research_excerpts/Q4/R4-025.txt", "research/Q4/work/sources/R4-025.txt"]


def record() -> None:
    """D-RS-SEMIP-03 3 (every tested shingle found): the tracked flag correction and the affected rows' status."""
    m = pd.read_csv(MAN, dtype=str)
    pf = pd.read_csv(OUT / "SEMIP_PRIVFLAG.csv")
    assert (pf.absent == 0).all(), "a shingle is absent: D-RS-SEMIP-03 4 applies, not 3"
    corr = ROOT / "evidence" / "evkit" / "PRIVATE_FLAG_CORRECTIONS.csv"
    with open(corr, "a" if corr.exists() else "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if fh.tell() == 0:
            w.writerow(["capture_id", "private_was", "private_now", "evidence", "decision"])
        for r in m.itertuples():
            w.writerow(
                [
                    r.replaces_flag_of,
                    "True",
                    "False",
                    f"anonymous http capture {r.file} of the same URL ({r.retrieved}): every tested shingle present (SEMIP_PRIVFLAG.csv)",
                    "D-RS-SEMIP-03",
                ]
            )
    E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    by_url = {r.url: r for r in m.itertuples()}
    rows = []
    for i in AFFECTED:
        u = E.loc[i, "url"].split("?")[0].split("#")[0].rstrip("/")
        r = by_url.get(u)
        rows.append(
            dict(
                item=i,
                kind="evidence row",
                url=u,
                curl_capture=r.replaces_flag_of if r else "",
                public_capture=r.file if r else "",
                status="verified: runs present in the anonymous capture" if r else "url not among the 4 posts: see FB-SP-03",
            )
        )
    for f in R4:
        rows.append(
            dict(
                item=f,
                kind="excerpt file (not a row)",
                url="",
                curl_capture="",
                public_capture="",
                status="its runs are among the shingles tested (SEMIP_PRIVFLAG.csv), all present in the anonymous captures",
            )
        )
    pd.DataFrame(rows).to_csv(OUT / "SEMIP_PRIVFLAG_ROWS.csv", index=False)


if __name__ == "__main__":
    import sys

    whole_page() if "--whole-page" in sys.argv else (record() if "--record" in sys.argv else main())
