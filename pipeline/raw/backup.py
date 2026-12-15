"""Back up the raw layer's large payloads (raw/sources, raw/trade) as one verified tarball, copy it to a remote, restore it.

The payloads are gitignored (about 2.3 GB; their manifests are committed), so until they are copied elsewhere they exist only on the
machine that fetched them. REMOTE, where the copy goes, is any rclone destination (`remote:path` from `rclone config`,
or a local directory such as an external disk).

bundle   writes three files to --out (default build/backup), and none if any payload is missing or differs from its raw manifest:
         raw_payloads.tar.gz        every file under raw/sources/ and raw/trade/ (except .DS_Store): members sorted by path, mtime 0,
                                    uid/gid 0, mode 0644, POSIX pax format, gzip level 6 with no file name and no timestamp, so the
                                    same files give the same bytes (with the same zlib, whose version is recorded)
         raw_payloads.manifest.csv  kind,path,bytes,sha256,mtime,raw_manifest: a row for the tarball, then one per member with its
                                    original modification time (UTC) and the raw manifest that records its hash (none for the WARCs
                                    and fetch.json records: no raw manifest hashes them, so this file is their only hash)
         raw_payloads.json          the tarball's SHA-256 and size, the file count, the git commit, the date, the raw manifests' SHA-256
push     checks the tarball against its manifest, then `rclone copy`s the three files to REMOTE (--dry-run: prints, copies nothing).
pull     `rclone copy`s the three files from REMOTE into --out.
restore  checks the tarball's SHA-256 against its manifest, extracts it into the repository (or --into ROOT) without ever replacing an
         existing file whose content differs (it reports it), gives each file its original modification time (the trade manifest's
         retrieval times are file modification times), then checks every file against the bundle manifest and the repository's raw
         manifests. Exit status 1 on any mismatch.

Usage: python -m pipeline.raw.backup bundle [--out DIR]
       python -m pipeline.raw.backup push --remote REMOTE [--from DIR] [--dry-run]
       python -m pipeline.raw.backup pull --remote REMOTE --out DIR
       python -m pipeline.raw.backup restore --from DIR [--into ROOT]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
import zlib
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pipeline.raw.verify import MANIFESTS, sha256

ROOT = Path(__file__).resolve().parents[2]
PAYLOAD_DIRS = ("raw/sources", "raw/trade")                 # gitignored; the rest of raw/ is in git
PATH_ONLY = [("raw/manifests/sources.csv", "warc_path")]    # files a raw manifest lists without a hash
TARBALL, MANIFEST, INFO = "raw_payloads.tar.gz", "raw_payloads.manifest.csv", "raw_payloads.json"
COLUMNS = ["kind", "path", "bytes", "sha256", "mtime", "raw_manifest"]
SKIP = {".DS_Store"}
GZIP_LEVEL = 6
TIME = "%Y-%m-%dT%H:%M:%SZ"
FILTERS = [arg for name in (TARBALL, MANIFEST, INFO) for arg in ("--include", "/" + name)]   # only these, at the top of the remote
SHOWN = 50


class BackupError(Exception):
    """A refusal, with its problems (one line each)."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = problems


def _prefixes() -> tuple[str, ...]:
    return tuple(d + "/" for d in PAYLOAD_DIRS)


def _safe(rel: str) -> bool:
    """A relative path inside a payload folder, with no '..', '.' or empty part and no backslash."""
    return rel.startswith(_prefixes()) and "\\" not in rel and "\x00" not in rel and all(p not in ("", ".", "..") for p in rel.split("/"))


def _rows(manifest: str) -> list[dict[str, str]]:
    f = ROOT / manifest
    if not f.exists():
        return []
    with open(f, newline="") as fh:
        return list(csv.DictReader(fh))


def raw_manifest_hashes() -> tuple[dict[str, set[tuple[str, str]]], set[str]]:
    """What the raw manifests record for the payload folders: {path: {(manifest, sha256)}}, and the paths listed without a hash."""
    hashed: dict[str, set[tuple[str, str]]] = {}
    for manifest, path_col, sha_col in MANIFESTS:
        for r in _rows(manifest):
            rel, want = r.get(path_col) or "", r.get(sha_col) or ""
            if rel.startswith(_prefixes()) and want:
                hashed.setdefault(rel, set()).add((manifest, want))
    listed = {rel for manifest, col in PATH_ONLY for r in _rows(manifest) if (rel := r.get(col) or "").startswith(_prefixes())}
    return hashed, listed - set(hashed)


def payload_files() -> tuple[list[str], list[str]]:
    """Every file under the payload folders (paths relative to ROOT, sorted), and what cannot go in a bundle."""
    files: list[str] = []
    problems: list[str] = []
    for d in PAYLOAD_DIRS:
        for dirpath, dirnames, filenames in os.walk(ROOT / d):
            here = Path(dirpath)
            problems += [f"a symbolic link: {(here / n).relative_to(ROOT).as_posix()}" for n in dirnames if (here / n).is_symlink()]
            for name in filenames:
                p = here / name
                rel = p.relative_to(ROOT).as_posix()
                if name in SKIP:
                    continue
                if p.is_symlink() or not p.is_file():
                    problems.append(f"not a regular file: {rel}")
                elif name.startswith("."):
                    problems.append(f"a hidden file (left by an interrupted restore?): {rel}")
                elif not _safe(rel):
                    problems.append(f"a path the restore would refuse: {rel!r}")
                else:
                    files.append(rel)
    return sorted(files), problems


def _tarinfo(rel: str, size: int) -> tarfile.TarInfo:
    """A member header that depends on nothing but the path and the size."""
    ti = tarfile.TarInfo(rel)
    ti.size, ti.mtime, ti.mode, ti.uid, ti.gid, ti.uname, ti.gname = size, 0, 0o644, 0, 0, "", ""
    return ti


def _git(*args: str) -> str:
    """Output of a read-only git command in ROOT ('' where git or the repository is unavailable)."""
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def _provenance() -> dict[str, Any]:
    """The git commit, and the raw manifests' SHA-256 and whether they are as committed there."""
    names = sorted({m for m, _, _ in MANIFESTS} | {m for m, _ in PATH_ONLY})
    present = [m for m in names if (ROOT / m).exists()]
    commit = _git("rev-parse", "HEAD")
    as_committed: bool | None = None
    if commit and present:
        committed: dict[str, str] = {}
        for line in _git("ls-tree", "HEAD", "--", *present).splitlines():   # "<mode> blob <id>\t<path>"
            meta, _, path = line.partition("\t")
            committed[path] = meta.split()[-1]
        working = _git("hash-object", "--", *present).splitlines()         # the blob ids of the files as they are now
        as_committed = len(working) == len(present) and all(committed.get(m) == w for m, w in zip(present, working))
    return dict(git_commit=commit, raw_manifests={m: sha256(ROOT / m) for m in present}, raw_manifests_as_committed=as_committed)


def bundle(out: Path) -> dict[str, Any]:
    """Write the tarball, its manifest and its summary to `out`; BackupError (and nothing written) if a payload is missing or
    differs from its raw manifest."""
    t0 = time.time()
    out = out.resolve()
    if out.is_relative_to((ROOT / "raw").resolve()):
        raise BackupError([f"the bundle may not be written inside raw/ (the raw layer is immutable): {out}"])
    hashed, listed = raw_manifest_hashes()
    files, problems = payload_files()
    problems += [f"missing (listed in a raw manifest): {rel}" for rel in sorted((set(hashed) | listed) - set(files))]
    if problems:
        raise BackupError(problems)
    out.mkdir(parents=True, exist_ok=True)
    part = {name: out / f"{name}.partial" for name in (TARBALL, MANIFEST, INFO)}
    rows: list[dict[str, Any]] = []
    try:
        with open(part[TARBALL], "wb") as fh, \
                gzip.GzipFile(filename="", mode="wb", compresslevel=GZIP_LEVEL, fileobj=fh, mtime=0) as gz, \
                tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tf:
            for i, rel in enumerate(files, 1):
                p = ROOT / rel
                mtime = datetime.fromtimestamp(int(p.stat().st_mtime), UTC).strftime(TIME)
                data = p.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                recorded = hashed.get(rel, set())
                if wrong := sorted(m for m, sha in recorded if sha != digest):
                    problems.append(f"hash differs from {', '.join(wrong)}: {rel}")
                    continue
                tf.addfile(_tarinfo(rel, len(data)), io.BytesIO(data))
                rows.append(dict(kind="member", path=rel, bytes=len(data), sha256=digest, mtime=mtime,
                                 raw_manifest="; ".join(sorted({m for m, _ in recorded}))))
                if i % 1000 == 0:
                    print(f"  {i} of {len(files)} files", flush=True)
        if problems:
            raise BackupError(problems)
        tar_sha, tar_bytes = sha256(part[TARBALL]), part[TARBALL].stat().st_size
        with open(part[MANIFEST], "w", newline="") as mf:
            w = csv.DictWriter(mf, fieldnames=COLUMNS)
            w.writeheader()
            w.writerow(dict(kind="tarball", path=TARBALL, bytes=tar_bytes, sha256=tar_sha, mtime="", raw_manifest=""))
            w.writerows(rows)
        unhashed = Counter(Path(r["path"]).name for r in rows if not r["raw_manifest"])
        info: dict[str, Any] = dict(
            tarball=TARBALL, sha256=tar_sha, bytes=tar_bytes, files=len(rows), payload_bytes=sum(r["bytes"] for r in rows),
            files_hashed_in_raw_manifests=sum(1 for r in rows if r["raw_manifest"]),
            files_without_a_raw_manifest_hash=sum(unhashed.values()), without_a_hash_by_name=dict(unhashed.most_common(10)),
            created=datetime.now(UTC).strftime(TIME), **_provenance(),
            format=f"POSIX pax tar, members sorted by path, mtime 0, uid/gid 0, mode 0644; gzip level {GZIP_LEVEL}, no name, mtime 0",
            python=platform.python_version(), zlib=zlib.ZLIB_RUNTIME_VERSION)
        part[INFO].write_text(json.dumps(info, indent=1) + "\n")
        for name, f in part.items():
            f.replace(out / name)
    finally:
        for f in part.values():
            f.unlink(missing_ok=True)
    print(f"bundle: {info['files']} files, {info['payload_bytes']:,} bytes -> {out / TARBALL} ({tar_bytes:,} bytes, SHA-256 {tar_sha}) "
          f"in {time.time() - t0:.0f} s")
    print(f"  {info['files_hashed_in_raw_manifests']} checked against their raw manifest hash; {info['files_without_a_raw_manifest_hash']} "
          f"have none ({', '.join(f'{n} {k}' for k, n in unhashed.most_common(10))})")
    print(f"  git commit {info['git_commit'] or '(none)'}; raw manifests as committed: {info['raw_manifests_as_committed']}")
    return info


def _mtime(s: str) -> float | None:
    return datetime.strptime(s, TIME).replace(tzinfo=UTC).timestamp() if s else None


def load_bundle(src: Path) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """Read the bundle manifest in `src` and check the tarball's size and SHA-256 against it (and against the summary, if
    present): (the tarball's row, {member path: row}). BackupError on any problem."""
    f = src / MANIFEST
    if not f.exists():
        raise BackupError([f"no bundle manifest: {f}"])
    with open(f, newline="") as fh:
        rows = list(csv.DictReader(fh))
    problems: list[str] = []
    tarballs = [r for r in rows if r.get("kind") == "tarball"]
    members: dict[str, dict[str, str]] = {}
    for r in rows:
        rel, kind = r.get("path") or "", r.get("kind")
        valid = re.fullmatch(r"[0-9a-f]{64}", r.get("sha256") or "") and re.fullmatch(r"[0-9]+", r.get("bytes") or "")
        if kind not in ("tarball", "member") or not valid:
            problems.append(f"a malformed row in {MANIFEST}: {r}")
        elif kind == "member" and not _safe(rel):
            problems.append(f"a member path outside {' and '.join(PAYLOAD_DIRS)}: {rel!r}")
        elif kind == "member" and rel in members:
            problems.append(f"listed twice: {rel}")
        elif kind == "member":
            try:
                _mtime(r.get("mtime") or "")
                members[rel] = r
            except ValueError:
                problems.append(f"a malformed mtime: {r}")
    if len(tarballs) != 1 or tarballs[0].get("path") != TARBALL:
        problems.append(f"{MANIFEST} must have one tarball row, for {TARBALL}")
    if problems:
        raise BackupError(problems)
    tar = tarballs[0]
    tarball = src / TARBALL
    if (src / INFO).exists():
        try:
            info = json.loads((src / INFO).read_text())
            summary = (info.get("sha256"), info.get("bytes"), info.get("files"))
        except (ValueError, AttributeError):
            summary = None
        if summary != (tar["sha256"], int(tar["bytes"]), len(members)):
            problems.append(f"{INFO} and {MANIFEST} disagree (the tarball's hash or size, or the file count)")
    if not tarball.exists():
        problems.append(f"no tarball: {tarball}")
    elif tarball.stat().st_size != int(tar["bytes"]):
        problems.append(f"the tarball has {tarball.stat().st_size:,} bytes, its manifest says {int(tar['bytes']):,}: {tarball}")
    elif (got := sha256(tarball)) != tar["sha256"]:
        problems.append(f"the tarball's SHA-256 is {got}, its manifest says {tar['sha256']}: {tarball}")
    if problems:
        raise BackupError(problems)
    return tar, members


def _rclone(remote: str) -> str:
    """The rclone executable, after refusing an empty REMOTE or a missing rclone."""
    if not remote.strip():
        raise BackupError(["REMOTE is empty: name an rclone destination (remote:path from `rclone config`, or a directory)"])
    if remote.startswith("-"):
        raise BackupError([f"REMOTE may not start with '-' (rclone would read it as an option): {remote}"])
    exe = shutil.which("rclone")
    if exe is None:
        raise BackupError(["rclone is not installed (https://rclone.org/install/; on macOS: brew install rclone)"])
    return exe


def push(remote: str, src: Path, dry_run: bool = False) -> None:
    """Copy the bundle in `src` (checked first) to REMOTE with rclone; with dry_run, print what would be done and copy nothing."""
    exe = _rclone(remote)
    tar, _ = load_bundle(src)
    if not (src / INFO).exists():
        raise BackupError([f"no {INFO} in {src}: run bundle again"])
    cmd = [exe, "copy", str(src), remote, *FILTERS, "-v"]
    print(f"push: the bundle in {src} (tarball SHA-256 {tar['sha256']}, checked) to {remote}:")
    for name in (TARBALL, MANIFEST, INFO):
        print(f"  {name}  {(src / name).stat().st_size:,} bytes")
    print(("dry run, would run: " if dry_run else "$ ") + shlex.join(cmd), flush=True)
    if dry_run:
        print("dry run: nothing copied")
        return
    if (r := subprocess.run(cmd)).returncode:
        raise BackupError([f"rclone copy to {remote} failed (exit status {r.returncode})"])


def pull(remote: str, out: Path) -> None:
    """Copy the bundle's three files from REMOTE into `out` with rclone."""
    exe = _rclone(remote)
    out.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "copy", remote, str(out), *FILTERS, "-v"]
    print("$ " + shlex.join(cmd), flush=True)
    if (r := subprocess.run(cmd)).returncode:
        raise BackupError([f"rclone copy from {remote} failed (exit status {r.returncode})"])
    if missing := [name for name in (TARBALL, MANIFEST) if not (out / name).exists()]:
        raise BackupError([f"not found at {remote}: {', '.join(missing)}"])
    print(f"pull: {', '.join(f'{n} ({(out / n).stat().st_size:,} bytes)' for n in (TARBALL, MANIFEST, INFO) if (out / n).exists())} "
          f"in {out}; next: restore --from {out}")


def _differs(rel: str, digest: str, size: int, row: dict[str, str], hashed: dict[str, set[tuple[str, str]]]) -> str:
    """Why content with this hash and size may not stand for `rel` ('' if it may): it must match the bundle manifest and every
    raw manifest that records the file."""
    if size != int(row["bytes"]) or digest != row["sha256"]:
        return f"differs from the bundle manifest: {rel}"
    if wrong := sorted(m for m, sha in hashed.get(rel, set()) if sha != digest):
        return f"differs from {', '.join(wrong)}: {rel}"
    return ""


def _place(data: bytes, target: Path, mtime: float | None) -> bool:
    """Write `target` (mode 0644, the given modification time) unless it exists; False if it does. Never replaces a file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.restore-tmp")
    try:
        tmp.write_bytes(data)
        os.chmod(tmp, 0o644)
        if mtime is not None:
            os.utime(tmp, (mtime, mtime))
        try:
            os.link(tmp, target)                 # atomic, and fails if the target exists
        except FileExistsError:
            return False
        except OSError:                          # a file system without hard links
            if os.path.lexists(target):
                return False
            os.replace(tmp, target)
        return True
    finally:
        tmp.unlink(missing_ok=True)


def restore(src: Path, into: Path) -> int:
    """Extract the bundle in `src` into `into` and verify every file; 0 if all is well, 1 if anything differs (all reported)."""
    t0 = time.time()
    tar, members = load_bundle(src)
    print(f"bundle {src / TARBALL}: {int(tar['bytes']):,} bytes, SHA-256 matches its manifest ({len(members)} files)", flush=True)
    hashed, listed = raw_manifest_hashes()
    problems: list[str] = []
    seen: set[str] = set()
    flagged: set[str] = set()
    restored = present = 0
    try:
        with tarfile.open(src / TARBALL, mode="r:gz") as tf:
            for i, m in enumerate(tf, 1):
                row = members.get(m.name)
                if row is None or m.name in seen or not m.isreg():
                    problems.append(f"in the tarball but not in its manifest (or twice, or not a file): {m.name!r}")
                    continue
                seen.add(m.name)
                fh = tf.extractfile(m)
                data = fh.read() if fh is not None else b""
                if why := _differs(m.name, hashlib.sha256(data).hexdigest(), len(data), row, hashed):
                    problems.append(f"not restored: the member {why}")
                    flagged.add(m.name)
                    continue
                target = into / m.name
                if not os.path.lexists(target) and _place(data, target, _mtime(row["mtime"])):
                    restored += 1
                elif target.is_file() and not target.is_symlink() and sha256(target) == row["sha256"]:
                    present += 1
                else:
                    problems.append(f"not replaced: {target} exists with different content")
                    flagged.add(m.name)
                if i % 1000 == 0:
                    print(f"  {i} of {len(members)} members: {restored} restored, {present} already there", flush=True)
    except (tarfile.TarError, EOFError, zlib.error, gzip.BadGzipFile) as e:
        problems.append(f"the tarball cannot be read to the end: {e}")
    absent = sorted(set(members) - seen)
    problems += [f"in the manifest but not in the tarball: {rel}" for rel in absent]
    flagged |= set(absent)
    verified = with_raw = 0
    for rel, row in members.items():                  # read back from disk: every file against both manifests
        if rel in flagged:
            continue
        p = into / rel
        if not p.is_file():
            problems.append(f"missing after the restore: {p}")
        elif why := _differs(rel, sha256(p), p.stat().st_size, row, hashed):
            problems.append(f"after the restore, the file {why}")
        else:
            verified += 1
            with_raw += rel in hashed
    print(f"restore into {into}: {restored} files restored, {present} already there and identical, in {time.time() - t0:.0f} s")
    print(f"verified on disk: {verified} of {len(members)} files against the bundle manifest, {with_raw} of them also against the "
          f"raw manifests' hashes; {len(problems)} problem(s)")
    for line in problems[:SHOWN]:
        print("  " + line)
    if len(problems) > SHOWN:
        print(f"  ... and {len(problems) - SHOWN} more")
    if newer := sorted((set(hashed) | listed) - set(members)):
        print(f"note: {len(newer)} payload(s) listed in the raw manifests are not in this bundle (made before them?), e.g. {newer[0]}; "
              "`python -m pipeline.raw.verify --require-payloads` lists what is missing")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    """Command line for bundling, pushing, pulling and restoring the raw layer's large payloads."""
    ap = argparse.ArgumentParser(description="Back up and restore the raw layer's large payloads (raw/sources, raw/trade).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bundle", help="write the tarball, its manifest and its summary (default build/backup)")
    b.add_argument("--out", type=Path, help="directory for the bundle (default build/backup)")
    p = sub.add_parser("push", help="rclone copy of the bundle to REMOTE")
    p.add_argument("--remote", required=True, help="an rclone destination (remote:path) or a local directory")
    p.add_argument("--from", dest="src", type=Path, help="the bundle's directory (default build/backup)")
    p.add_argument("--dry-run", action="store_true", help="print what would be copied, copy nothing")
    q = sub.add_parser("pull", help="rclone copy of the bundle from REMOTE")
    q.add_argument("--remote", required=True, help="an rclone source (remote:path) or a local directory")
    q.add_argument("--out", type=Path, required=True, help="directory to copy the bundle into")
    r = sub.add_parser("restore", help="extract the bundle and verify every file")
    r.add_argument("--from", dest="src", type=Path, required=True, help="the bundle's directory")
    r.add_argument("--into", type=Path, help="the root to restore into (default the repository)")
    a = ap.parse_args(argv)
    default = ROOT / "build" / "backup"
    try:
        if a.cmd == "bundle":
            bundle(a.out or default)
        elif a.cmd == "push":
            push(a.remote, a.src or default, a.dry_run)
        elif a.cmd == "pull":
            pull(a.remote, a.out)
        else:
            return restore(a.src, a.into or ROOT)
    except BackupError as e:
        print(f"refused ({a.cmd}): {len(e.problems)} problem(s)", file=sys.stderr)
        for line in e.problems[:SHOWN]:
            print("  " + line, file=sys.stderr)
        if len(e.problems) > SHOWN:
            print(f"  ... and {len(e.problems) - SHOWN} more", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
