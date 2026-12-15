"""Line endings of the evidence tables (D-RS-EOL-01).

A CR inside a double-quoted CSV field is content and is kept byte for byte (verify.row_digest hashes field values). A CRLF
outside every quoted field is a record end written by csv's default lineterminator; record_ends_to_lf rewrites it as LF.
is_append_only compares two versions of an append-only table after that rewrite only, so a pure CRLF -> LF rewrite passes and
any changed, removed or reordered row (or a changed content CR) still fails.
"""

from __future__ import annotations

_Q, _CR, _LF, _COMMA = 0x22, 0x0D, 0x0A, 0x2C


def _scan(data: bytes):
    """Yield (index, in_quoted_field) for every CR byte, reading quotes as RFC 4180 and csv.reader do (D-RS-EOL-01b): a quote
    opens a quoted field only at field start; inside one, "" is an escaped quote and a lone quote closes it; any other quote
    is a literal byte (a stray quote in an unquoted field does not flip the state)."""
    n = len(data)
    inq, start, i = False, True, 0
    while i < n:
        c = data[i]
        if inq:
            if c == _Q:
                if i + 1 < n and data[i + 1] == _Q:
                    i += 1
                else:
                    inq = False
            elif c == _CR:
                yield i, True
        elif c == _Q and start:
            inq, start = True, False
        elif c == _CR:
            yield i, False
            start = True
        elif c in (_COMMA, _LF):
            start = True
        else:
            start = False
        i += 1


def classify(data: bytes) -> dict[str, int]:
    """Counts of CR bytes by class: record_crlf (CRLF outside a field), record_lone_cr, field_crlf, field_lone_cr."""
    out = dict(record_crlf=0, record_lone_cr=0, field_crlf=0, field_lone_cr=0)
    for i, inq in _scan(data):
        crlf = i + 1 < len(data) and data[i + 1] == _LF
        out[("field_" if inq else "record_") + ("crlf" if crlf else "lone_cr")] += 1
    return out


def record_ends_to_lf(data: bytes) -> bytes:
    """`data` with every CRLF outside a quoted field rewritten as LF; every other byte (content CRs included) unchanged."""
    if b"\r" not in data:
        return data
    drop = {i for i, inq in _scan(data) if not inq and i + 1 < len(data) and data[i + 1] == _LF}
    if not drop:
        return data
    out = bytearray()
    prev = 0
    for i in sorted(drop):
        out += data[prev:i]
        prev = i + 1
    out += data[prev:]
    return bytes(out)


def is_append_only(old: bytes, now: bytes) -> bool:
    """True when `old` is a prefix of `now`, record line endings (CRLF vs LF) aside."""
    return record_ends_to_lf(now).startswith(record_ends_to_lf(old))


# ---- D-RS-VRM-01: merge-aware append-only check over the git history ----------------------------------------------------------
def _git(repo, *args, data: bytes | None = None) -> bytes:
    import subprocess

    return subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True, check=True).stdout


def _blobs(repo, commits: list[str], path: str) -> dict[str, str | None]:
    """{commit: blob id of `path` at it, or None when absent}, read in one git cat-file --batch-check."""
    out = _git(repo, "cat-file", "--batch-check", data="".join(f"{c}:{path}\n" for c in commits).encode()).decode()
    res = {}
    for c, line in zip(commits, out.splitlines()):
        parts = line.split()
        res[c] = parts[0] if len(parts) == 3 and parts[1] == "blob" else None
    return res


def _ends_inside_quotes(line: bytes, inq: bool) -> bool:
    """The quote state after `line` (no LF in it), started in state `inq`, reading quotes as _scan does (D-RS-EOL-01b)."""
    start, i, n = not inq, 0, len(line)
    while i < n:
        c = line[i]
        if inq:
            if c == _Q:
                if i + 1 < n and line[i + 1] == _Q:
                    i += 1
                else:
                    inq = False
        elif c == _Q and start:
            inq, start = True, False
        else:
            start = c in (_COMMA, _CR)
        i += 1
    return inq


def records(data: bytes) -> list[bytes]:
    """D-RS-VRM-01a: the CSV records of `data` (record_ends_to_lf form), each with its LF; a record ends at an LF outside every
    quoted field. A last record without an LF (a truncated row) is kept as it is."""
    out: list[bytes] = []
    cur: list[bytes] = []
    inq = False
    lines = data.split(b"\n")
    for k, line in enumerate(lines):
        last = k == len(lines) - 1
        piece = line if last else line + b"\n"
        if not piece:
            continue
        cur.append(piece)
        if _Q in line or inq:
            inq = _ends_inside_quotes(line, inq)
        if not inq and not last:
            out.append(b"".join(cur))
            cur = []
    if cur:
        out.append(b"".join(cur))
    return out


def _common_prefix(a: list[bytes], b: list[bytes]) -> int:
    n = min(len(a), len(b))
    k = 0
    while k < n and a[k] == b[k]:
        k += 1
    return k


def merge_expected(parents: list[list[bytes]]) -> list[bytes]:
    """D-RS-VRM-01a 2: the records a merge must start with, folding its parents' records left to right. For each further parent:
    L = the longest common record prefix with what is folded so far; its records after L, less those the fold already holds
    after L (as a multiset), are appended in that parent's order."""
    from collections import Counter

    acc = list(parents[0])
    for pr in parents[1:]:
        L = _common_prefix(acc, pr)
        held = Counter(acc[L:])
        for r in pr[L:]:
            if held[r] > 0:
                held[r] -= 1
            else:
                acc.append(r)
    return acc


def history_violations(repo, path: str, rev: str = "HEAD", now: bytes | None = None) -> list[str]:
    """D-RS-VRM-01 / 01a: every violation of the merge-aware append-only rule for `path` over the commit graph reachable from
    `rev` (and, when `now` is given, of the working-tree file against `rev`'s version). Every comparison is on
    record_ends_to_lf form. One-parent edges: the parent's version is a prefix of the child's. Merges: merge_expected over the
    parents' records (folded left to right) is a record prefix of the merge's records; a merge holding the file whose parents share no
    ancestor is a violation."""
    import subprocess

    graph = {}
    for line in _git(repo, "rev-list", "--parents", rev).decode().splitlines():
        c, *ps = line.split()
        graph[c] = ps
    blob = _blobs(repo, list(graph), path)
    cache: dict[str, bytes] = {}
    rcache: dict[str, list[bytes]] = {}

    def N(b: str | None) -> bytes:
        if b is None:
            return b""
        if b not in cache:
            cache[b] = record_ends_to_lf(_git(repo, "cat-file", "blob", b))
        return cache[b]

    def R(b: str | None) -> list[bytes]:
        if b is None:
            return []
        if b not in rcache:
            rcache[b] = records(N(b))
        return rcache[b]

    def blob_of(c: str) -> str | None:
        if c not in blob:
            blob.update(_blobs(repo, [c], path))
        return blob[c]

    bad: list[str] = []
    for c, ps in graph.items():
        bc = blob_of(c)
        if not ps:
            continue
        if len(ps) > 1 and (bc is not None or any(blob_of(p) is not None for p in ps)):  # only merges that hold the file
            for p in ps[1:]:
                if subprocess.run(["git", "-C", str(repo), "merge-base", ps[0], p], capture_output=True).returncode:
                    bad.append(f"merge {c[:8]}: parents {ps[0][:8]} and {p[:8]} share no ancestor (unrelated histories)")
        if bc is None:
            if any(blob_of(p) is not None for p in ps):
                bad.append(f"{c[:8]} deletes {path}")
            continue
        b1 = blob_of(ps[0])
        if len(ps) == 1:
            if b1 != bc and not N(bc).startswith(N(b1)):
                bad.append(f"{path} at {ps[0][:8]} is not a prefix of its child {c[:8]}")
            continue
        bps = [blob_of(p) for p in ps]
        if all(b == bc for b in bps):
            continue
        want = merge_expected([R(b) for b in bps])
        if R(bc)[: len(want)] != want:
            bad.append(f"merge {c[:8]}: {path} is not its first parent's records followed by the other parents' new records")
    if now is not None:
        head = _git(repo, "rev-parse", rev).decode().strip()
        if not record_ends_to_lf(now).startswith(N(blob_of(head))):
            bad.append(f"{path} at {head[:8]} is not a prefix of the current file")
    return bad
