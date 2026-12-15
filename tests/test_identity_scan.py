"""D-RS-TX-05 C.6 (FB-EV-03), D-RS-TI-03b/03c (parked evfix223b/c), D-RS-TX-06 C, D-RS-TX-07: the identity check over every
tracked blob, not only the Parquet exports.

The real check reads the private identity list (by the sha256 in evidence/tables/internal_sources.csv) and the private baseline
$MATCH_PRIVATE_DIR/identity_baseline.csv (D-RS-TX-07: path and key per hit, the key an HMAC keyed with the list's bytes over the path,
term index, normalised words around the hit and the hit's occurrence ordinal; never text). Neither is in git. The repo pins only the
baseline's sha256 and total (pipeline.evidence.visibility IDENTITY_BASELINE_SHA256 / _TOTAL). Without the baseline the real check
skips; with the baseline and without the list it fails closed (IdentityListMissing). Failures report totals only. Synthetic identity
strings only in this file."""

import gzip
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from pipeline.evidence import visibility as V
from pipeline.evidence.visibility import IdentityListMissing, identity_scan, identity_scan_hits, read_identity

ROOT = Path(__file__).resolve().parents[1]


def test_head_has_exactly_the_private_baseline_identity_hits():  # D-RS-TX-07 item 3
    if not V.baseline_path().is_file():
        pytest.skip(f"private identity baseline absent ({V.BASELINE_ENV} or {V.DEFAULT_BASELINE}): run on the mini")
    assert V.identity_guard(ROOT, rev="HEAD") == []  # raises IdentityListMissing without the private list: fails, never skips


def test_no_tracked_file_holds_baseline_data():  # D-RS-TX-07 item 2
    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True).stdout.split()
    assert not [p for p in tracked if Path(p).name.lower() in ("identity_baseline.csv", "lithos_identity_list.txt")]
    assert len(V.IDENTITY_BASELINE_SHA256) == 64 and V.IDENTITY_BASELINE_TOTAL >= 0


FAKE = "literal\tZorbulax Quentworth\nnear\tFakecorp Systems\n"


def _list(tmp_path, text=FAKE):
    lst = tmp_path.parent / f"{tmp_path.name}_identity.txt"
    lst.write_text(text)
    return lst, hashlib.sha256(lst.read_bytes()).hexdigest()


def _repo(tmp_path, files: dict, identity_sha: str | None):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    cols = "source_id,evidence_prefix,claims_files,reason,decided_by,date,transcript_sha256" + (",identity_sha256" if identity_sha is not None else "")
    row = "T-synth0000003,,,synthetic,test,2026-12-06,abc" + (f",{identity_sha}" if identity_sha is not None else "")
    files = {"evidence/tables/internal_sources.csv": f"{cols}\n{row}\n", **files}
    for p, data in files.items():
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / p).write_bytes(data if isinstance(data, bytes) else data.encode())
    _commit(tmp_path, list(files))


def _commit(tmp_path, paths):
    subprocess.run(["git", "-C", str(tmp_path), "add", *paths], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"], check=True)


def test_the_scan_finds_synthetic_terms_and_fails_closed(tmp_path):
    lst, sha = _list(tmp_path)
    _repo(
        tmp_path,
        {
            "notes/a.md": "Written by zorbulax_quentworth.\n",  # literal, underscore
            "notes/b.csv": 'id,text\nX1,"Lithos joined Fakecorp-Systems"\n',  # near term by the pseudonym
            "notes/c.txt": "Fakecorp Systems ships a scanner.\n",  # near term, no reference: clean
            "notes/d.yaml": "text: XLG-004 says " + "word " * 60 + "Fakecorp Systems\n",  # beyond the 40-word window
            "notes/f.py": "s = 'Quentworth​ Zorbulax'\n",
        },
        sha,
    )  # reversed, zero-width
    (tmp_path / "notes" / "a.md").unlink()  # outside the checkout: read from git
    assert identity_scan(tmp_path, identity=[lst]) == {"notes/a.md": 1, "notes/b.csv": 1, "notes/f.py": 1}
    with pytest.raises(IdentityListMissing):  # list absent: fails closed
        identity_scan(tmp_path, identity=[tmp_path / "absent.txt"])
    (tmp_path / "o").mkdir()
    other, _ = _list(tmp_path / "o", "literal\tsomething else\n")
    with pytest.raises(IdentityListMissing):  # another list: fails closed
        identity_scan(tmp_path, identity=[other])


def test_a_register_without_an_identity_list_cannot_scan(tmp_path):
    _repo(tmp_path, {"notes/a.md": "text\n"}, None)
    with pytest.raises(IdentityListMissing):
        identity_scan(tmp_path, identity=[])


def test_a_list_with_no_term_or_an_unknown_kind_raises(tmp_path):
    for i, text in enumerate(["# only a comment\n\n", "literal\tZorbulax\nnaer\tFakecorp\n", "near\t--\n"]):
        p = tmp_path / f"l{i}.txt"
        p.write_text(text)
        with pytest.raises(IdentityListMissing):
            read_identity(p)


def test_plural_and_possessive_endings_match(tmp_path):  # D-RS-TI-03b item 1
    lst, sha = _list(tmp_path)
    _repo(
        tmp_path,
        {
            "a.txt": "Zorbulax Quentworths\n",
            "b.txt": "Zorbulax Quentworth's notes\n",
            "c.txt": "Lithos and the Fakecorp Systemses\n",
            "d.txt": "Zorbulax Quentworthian\n",
        },
        sha,
    )
    assert identity_scan(tmp_path, identity=[lst]) == {"a.txt": 1, "b.txt": 1, "c.txt": 1}


def test_every_tracked_text_blob_its_path_and_encodings_are_scanned(tmp_path):  # D-RS-TI-03b item 3
    lst, sha = _list(tmp_path)
    nb = {"cells": [{"source": ["note\\n", "Zorbulax Quentworth\n"]}]}
    files = {f"x/a.{e}": "Zorbulax Quentworth\n" for e in ("tex", "rst", "R", "qmd", "js", "bak", "bib", "cfg")}
    files |= {
        "x/noext": "Zorbulax Quentworth\n",
        "x/b.ipynb": json.dumps(nb),
        "x/c.csv.gz": gzip.compress(b"id,t\n1,Zorbulax Quentworth\n"),
        "x/d.txt": "Zorbulax Quentworth\n".encode("utf-16"),
        "x/d2.txt": "Zorbulax Quentworth\n".encode("utf-16-le"),
        "x/e.html": "<p>Zor<b>bulax</b> Quentworth</p>",
        "x/e2.svg": "<svg><text title='Zorbulax Quentworth'/></svg>",
        "x/f.json": json.dumps({"t": "a\nZorbulax\tQuentworth"}),
        "x/g.json": '{"t": "Zor\\u0062ulax Quentworth"}',
        "zorbulax-quentworth/h.txt": "clean\n",
        "x/i.png": b"\x89PNG\0\0Zorbulax Quentworth\0",
    }  # binary by content: skipped
    _repo(tmp_path, files, sha)
    got = identity_scan(tmp_path, identity=[lst])
    want = {p: 1 for p in files if p not in ("x/i.png", "zorbulax-quentworth/h.txt")} | {"zorbulax-quentworth/h.txt::name": 1}
    assert got == want, sorted(set(got) ^ set(want))


def test_the_scan_reads_head_and_keys_each_hit(tmp_path):  # D-RS-TI-03b item 2
    lst, sha = _list(tmp_path)
    _repo(tmp_path, {"a.txt": "one Zorbulax Quentworth here\nmore text\nother words\n"}, sha)
    head = Counter(identity_scan_hits(tmp_path, identity=[lst], rev="HEAD"))
    (tmp_path / "a.txt").write_text("clean now\n")  # edited away in the worktree only
    assert Counter(identity_scan_hits(tmp_path, identity=[lst], rev="HEAD")) == head and sum(head.values()) == 1
    (tmp_path / "a.txt").write_text("one clean here\nmore text\nother Zorbulax Quentworth words\n")
    _commit(tmp_path, ["a.txt"])  # one hit gone, another added
    moved = Counter(identity_scan_hits(tmp_path, identity=[lst], rev="HEAD"))
    assert sum(moved.values()) == 1 and moved != head  # same count, different key
    assert all("zorbulax" not in k.lower() and len(k) == 24 for _, k in moved)  # the key shows no text


def test_stray_nuls_raw_backslashes_and_tags_between_words(tmp_path):  # D-RS-TI-03c item 2
    lst, sha = _list(tmp_path, "literal\tZorbulax Quentworth\nliteral\tNemo Tarrant\n")
    _repo(
        tmp_path,
        {
            "a.txt": b"Zorbulax Quentworth\0\n",  # stray NUL: still text
            "b.txt": "path C:\\nemo tarrant\n",  # backslash-n taken raw
            "c.txt": "a\\nZorbulax Quentworth\n",  # and decoded, counted once
            "d.md": "Zorbulax<br/>Quentworth\n",  # a tag between words
            "e.html": "<p>Zor<b>bulax</b> Quentworth</p><p>Nemo<br>Tarrant</p>",
        },
        sha,
    )  # inline and between, once each
    assert identity_scan(tmp_path, identity=[lst]) == {"a.txt": 1, "b.txt": 1, "c.txt": 1, "d.md": 1, "e.html": 2}


def test_repeated_contexts_get_unique_keys(tmp_path):  # D-RS-TX-07 item 1 (FB-EV3C-01)
    lst, sha = _list(tmp_path)
    _repo(tmp_path, {"a.txt": ("w " * 10 + "Zorbulax Quentworth ") * 3 + "w " * 10}, sha)  # one term, one context, three times
    hits = identity_scan_hits(tmp_path, identity=[lst], rev="HEAD")
    assert len(hits) == 3 and len({k for _, k in hits}) == 3


def _guard_case(tmp_path):
    lst, sha = _list(tmp_path)
    _repo(tmp_path, {"a.txt": "one Zorbulax Quentworth\n", "b.txt": "Lithos joined Fakecorp Systems\n"}, sha)
    base = tmp_path.parent / f"{tmp_path.name}_baseline.csv"
    bsha, n = V.write_baseline(identity_scan_hits(tmp_path, identity=[lst], rev="HEAD"), base)
    return lst, base, bsha, n


def test_the_guard_passes_on_its_baseline_and_writes_it_private(tmp_path):  # D-RS-TX-07 items 2-3
    lst, base, bsha, n = _guard_case(tmp_path)
    assert n == 2 and base.stat().st_mode & 0o777 == 0o600
    assert V.identity_guard(tmp_path, baseline=base, pinned_sha=bsha, pinned_total=n, identity=[lst]) == []


def test_mutant_a_new_hit_fails_the_guard(tmp_path):  # D-RS-TX-07 item 4
    lst, base, bsha, n = _guard_case(tmp_path)
    (tmp_path / "c.txt").write_text("Quentworth Zorbulax again\n")
    _commit(tmp_path, ["c.txt"])
    bad = V.identity_guard(tmp_path, baseline=base, pinned_sha=bsha, pinned_total=n, identity=[lst])
    assert bad == ["identity hits differ from the private baseline: 1 added, 0 gone (scan 3, baseline 2)"]
    (tmp_path / "a.txt").write_text("one Zorbulax Quentworth\nZorbulax Quentworth\n")  # same file, one more hit
    (tmp_path / "c.txt").unlink()
    subprocess.run(["git", "-C", str(tmp_path), "rm", "-q", "--cached", "c.txt"], check=True)
    _commit(tmp_path, ["a.txt"])
    assert V.identity_guard(tmp_path, baseline=base, pinned_sha=bsha, pinned_total=n, identity=[lst])


def test_mutant_a_baseline_that_is_not_the_pinned_one_fails(tmp_path):  # D-RS-TX-07 item 4
    lst, base, bsha, n = _guard_case(tmp_path)
    assert V.identity_guard(tmp_path, baseline=base, pinned_sha="0" * 64, pinned_total=n, identity=[lst]) == [
        "private baseline sha256 differs from the pinned sha256"
    ]
    rows = base.read_text().splitlines()
    base.write_text("\n".join(rows[:-1]) + "\n")  # a hit dropped from the baseline
    bad = V.identity_guard(tmp_path, baseline=base, pinned_sha=bsha, pinned_total=n, identity=[lst])
    assert bad[0] == "private baseline sha256 differs from the pinned sha256" and len(bad) == 3
    base.write_text("\n".join(rows + rows[-1:]) + "\n")  # a repeated key
    assert "private baseline repeats 1 key(s)" in V.identity_guard(tmp_path, baseline=base, pinned_sha=bsha, pinned_total=n, identity=[lst])
    with pytest.raises(ValueError):
        V.write_baseline([("a.txt", "k" * 24), ("b.txt", "k" * 24)], tmp_path.parent / f"{tmp_path.name}_dup.csv")


def test_the_guard_needs_the_baseline_and_the_list(tmp_path):
    lst, base, bsha, n = _guard_case(tmp_path)
    with pytest.raises(FileNotFoundError):
        V.identity_guard(tmp_path, baseline=tmp_path / "absent.csv", pinned_sha=bsha, pinned_total=n, identity=[lst])
    with pytest.raises(IdentityListMissing):
        V.identity_guard(tmp_path, baseline=base, pinned_sha=bsha, pinned_total=n, identity=[tmp_path / "absent.txt"])
