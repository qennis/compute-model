"""Tests of the raw-payload backup (pipeline/raw/backup.py) on a small synthetic raw layer: bundle -> restore -> verify, and the
refusals (a payload that differs from its manifest, a corrupted tarball or member, a file that would be replaced, a path outside
the payload folders, no remote or no rclone). Push and pull run through rclone with a local directory as the remote where rclone
is installed."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import shutil
import tarfile
from pathlib import Path

import pytest

from pipeline.raw import backup

TRADE = "raw/trade/census/CTY_CODE+I_COMM_2022_HS10_280530*_121af501fdb1.json"
LONG = "raw/trade/comtrade_tl/" + "x" * 120 + ".json"  # longer than a ustar header's name field
FILES = {
    "raw/sources/S-1/payload.html": b"<p>one</p>",
    "raw/sources/S-1/capture.warc.gz": b"warc one",
    "raw/sources/S-1/fetch.json": b'{"source_id": "S-1"}',
    "raw/sources/S-2/wayback.html": b"<p>two, from the archive</p>",
    "raw/sources/S-2/wayback.warc.gz": b"warc two",
    "raw/sources/S-2/fetch.json": b'{"source_id": "S-2"}',
    TRADE: b'[["CTY_CODE", "I_COMM"], ["5700", "1"]]',
    LONG: b'{"data": []}',
}
RETRIEVED = 1_759_940_685  # a trade response's modification time (its retrieval time): the restore gives it back


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A raw layer in miniature: a live source and an archived one (payload, WARC, fetch record), two trade responses, a committed
    legacy file, and their manifests; the backup module pointed at it."""
    root = tmp_path / "repo"
    for rel, data in {**FILES, "raw/legacy/note.txt": b"in git", "raw/bills/b.xml": b"<bill/>"}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
    os.utime(root / TRADE, (RETRIEVED, RETRIEVED))
    h = {rel: _sha(data) for rel, data in FILES.items()}
    s1, s2 = "raw/sources/S-1/", "raw/sources/S-2/"
    _write_csv(
        root / "raw/manifests/sources.csv",
        [
            dict(
                source_id="S-1",
                archive_path=s1 + "payload.html",
                sha256=h[s1 + "payload.html"],
                warc_path=s1 + "capture.warc.gz",
                wayback_path="",
                wayback_sha256="",
            ),
            dict(
                source_id="S-2",
                archive_path=s2 + "wayback.html",
                sha256=h[s2 + "wayback.html"],
                warc_path=s2 + "wayback.warc.gz",
                wayback_path=s2 + "wayback.html",
                wayback_sha256=h[s2 + "wayback.html"],
            ),
        ],
    )
    _write_csv(root / "raw/manifests/trade.csv", [dict(path=p, sha256=h[p]) for p in (TRADE, LONG)])
    _write_csv(root / "raw/manifests/legacy.csv", [dict(path="raw/legacy/note.txt", sha256=_sha(b"in git"))])
    _write_csv(root / "raw/bills/MANIFEST.csv", [dict(file="raw/bills/b.xml", sha256=_sha(b"<bill/>"))])
    monkeypatch.setattr(backup, "ROOT", root)
    return root


def _rewrite(bundle: Path, change: dict[str, bytes], member_rows_too: bool = False) -> None:
    """Rewrite the bundle's tarball with these members' bytes (new names are added), and its manifest's tarball row and summary
    to match: the tarball then passes its own hash check. With member_rows_too, the member rows match the new bytes as well."""
    tar = bundle / backup.TARBALL
    with tarfile.open(tar) as tf:
        members = {m.name: tf.extractfile(m).read() for m in tf}
    with tarfile.open(tar, "w:gz") as tf:
        for name, data in {**members, **change}.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    rows = _read_csv(bundle / backup.MANIFEST)
    rows[0].update(bytes=str(tar.stat().st_size), sha256=_sha(tar.read_bytes()))
    for r in rows[1:]:
        if member_rows_too and r["path"] in change:
            r.update(bytes=str(len(change[r["path"]])), sha256=_sha(change[r["path"]]))
    _write_csv(bundle / backup.MANIFEST, rows)
    info = json.loads((bundle / backup.INFO).read_text())
    info.update(sha256=rows[0]["sha256"], bytes=int(rows[0]["bytes"]))
    (bundle / backup.INFO).write_text(json.dumps(info))


def test_bundle_then_restore_gives_back_every_file_verified(repo: Path, tmp_path: Path) -> None:
    info = backup.bundle(tmp_path / "bundle")
    assert (info["files"], info["files_hashed_in_raw_manifests"], info["files_without_a_raw_manifest_hash"]) == (8, 4, 4)
    rows = _read_csv(tmp_path / "bundle" / backup.MANIFEST)
    tar = tmp_path / "bundle" / backup.TARBALL
    assert rows[0] == dict(kind="tarball", path=backup.TARBALL, bytes=str(tar.stat().st_size), sha256=_sha(tar.read_bytes()), mtime="", raw_manifest="")
    assert info["sha256"] == rows[0]["sha256"]
    assert [(r["path"], r["sha256"]) for r in rows[1:]] == sorted((rel, _sha(data)) for rel, data in FILES.items())
    assert {r["path"]: r["raw_manifest"] for r in rows[1:]}[TRADE] == "raw/manifests/trade.csv"
    with tarfile.open(tar) as tf:
        assert tf.getnames() == sorted(FILES)
        assert {(m.mtime, m.uid, m.gid, m.mode, m.uname, m.gname) for m in tf} == {(0, 0, 0, 0o644, "", "")}
    # deterministic: the same files give the same bytes, whatever their modification times
    os.utime(repo / "raw/sources/S-1/payload.html", (RETRIEVED + 99, RETRIEVED + 99))
    assert backup.bundle(tmp_path / "again")["sha256"] == info["sha256"]

    assert backup.restore(tmp_path / "bundle", tmp_path / "restored") == 0
    for rel, data in FILES.items():
        assert (tmp_path / "restored" / rel).read_bytes() == data
    assert (tmp_path / "restored" / TRADE).stat().st_mtime == RETRIEVED
    assert backup.restore(tmp_path / "bundle", tmp_path / "restored") == 0  # again: every file already there and identical
    assert not [p for p in (tmp_path / "restored").rglob("*") if p.name.startswith(".")]  # no temporary file left


def test_bundle_refuses_a_payload_that_differs_from_its_manifest_or_is_missing(repo: Path, tmp_path: Path) -> None:
    (repo / TRADE).write_bytes(b"edited")
    with pytest.raises(backup.BackupError) as e:
        backup.bundle(tmp_path / "bundle")
    assert e.value.problems == [f"hash differs from raw/manifests/trade.csv: {TRADE}"]
    assert list((tmp_path / "bundle").iterdir()) == []  # no tarball, partial or whole
    (repo / TRADE).write_bytes(FILES[TRADE])
    (repo / "raw/sources/S-1/capture.warc.gz").unlink()  # listed in sources.csv (path only)
    with pytest.raises(backup.BackupError, match="missing"):
        backup.bundle(tmp_path / "bundle")


def test_restore_refuses_a_corrupted_tarball_before_extracting_anything(repo: Path, tmp_path: Path) -> None:
    backup.bundle(tmp_path / "bundle")
    tar = tmp_path / "bundle" / backup.TARBALL
    data = bytearray(tar.read_bytes())
    data[len(data) // 2] ^= 0x01
    tar.write_bytes(bytes(data))
    with pytest.raises(backup.BackupError) as e:
        backup.restore(tmp_path / "bundle", tmp_path / "restored")
    assert "the tarball's SHA-256 is" in e.value.problems[0]
    assert not (tmp_path / "restored").exists()
    assert backup.main(["restore", "--from", str(tmp_path / "bundle"), "--into", str(tmp_path / "restored")]) == 1


def test_restore_refuses_a_corrupted_member_and_restores_the_rest(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    backup.bundle(tmp_path / "bundle")
    _rewrite(tmp_path / "bundle", {"raw/sources/S-1/capture.warc.gz": b"warc 0ne"})  # no raw manifest hashes the WARCs
    assert backup.restore(tmp_path / "bundle", tmp_path / "restored") == 1
    assert "not restored: the member differs from the bundle manifest: raw/sources/S-1/capture.warc.gz" in capsys.readouterr().out
    assert not (tmp_path / "restored/raw/sources/S-1/capture.warc.gz").exists()
    assert (tmp_path / "restored" / TRADE).read_bytes() == FILES[TRADE]


def test_restore_checks_the_raw_manifests_as_well_as_the_bundle(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A bundle consistent with its own manifest is still refused where a raw manifest records another hash."""
    backup.bundle(tmp_path / "bundle")
    _rewrite(tmp_path / "bundle", {TRADE: b"tampered"}, member_rows_too=True)
    assert backup.restore(tmp_path / "bundle", tmp_path / "restored") == 1
    assert f"not restored: the member differs from raw/manifests/trade.csv: {TRADE}" in capsys.readouterr().out
    assert not (tmp_path / "restored" / TRADE).exists()


def test_restore_never_replaces_a_file_whose_content_differs(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    backup.bundle(tmp_path / "bundle")
    mine = tmp_path / "restored/raw/sources/S-1/payload.html"
    mine.parent.mkdir(parents=True)
    mine.write_bytes(b"<p>edited here</p>")
    assert backup.restore(tmp_path / "bundle", tmp_path / "restored") == 1
    assert "not replaced" in capsys.readouterr().out
    assert mine.read_bytes() == b"<p>edited here</p>"
    assert (tmp_path / "restored" / LONG).read_bytes() == FILES[LONG]


def test_restore_writes_nothing_outside_the_payload_folders(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    backup.bundle(tmp_path / "bundle")
    _rewrite(tmp_path / "bundle", {"raw/trade/../../escaped": b"x"})  # a member its manifest does not list
    assert backup.restore(tmp_path / "bundle", tmp_path / "restored") == 1
    assert "not in its manifest" in capsys.readouterr().out
    manifest = tmp_path / "bundle" / backup.MANIFEST
    manifest.write_text(manifest.read_text().replace("raw/sources/S-1/fetch.json", "raw/trade/../../escaped"))
    with pytest.raises(backup.BackupError, match="outside"):
        backup.restore(tmp_path / "bundle", tmp_path / "restored")
    assert not (tmp_path / "escaped").exists()


def test_push_and_pull_refuse_without_a_remote_or_rclone(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    backup.bundle(tmp_path / "bundle")
    with pytest.raises(backup.BackupError, match="REMOTE is empty"):
        backup.push(" ", tmp_path / "bundle")
    monkeypatch.setattr(backup.shutil, "which", lambda name: None)
    with pytest.raises(backup.BackupError, match="rclone is not installed"):
        backup.push(str(tmp_path / "remote"), tmp_path / "bundle", dry_run=True)
    with pytest.raises(backup.BackupError, match="rclone is not installed"):
        backup.pull(str(tmp_path / "remote"), tmp_path / "pulled")
    assert not (tmp_path / "remote").exists()


@pytest.mark.skipif(shutil.which("rclone") is None, reason="rclone is not installed")
def test_push_pull_restore_through_a_local_directory_as_the_remote(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bundle, remote, pulled = tmp_path / "bundle", tmp_path / "remote", tmp_path / "pulled"
    assert backup.main(["bundle", "--out", str(bundle)]) == 0
    assert backup.main(["push", "--remote", str(remote), "--from", str(bundle), "--dry-run"]) == 0
    assert "dry run: nothing copied" in capsys.readouterr().out and not remote.exists()
    (bundle / "unrelated.txt").write_text("not part of the bundle")
    assert backup.main(["push", "--remote", str(remote), "--from", str(bundle)]) == 0
    assert sorted(p.name for p in remote.iterdir()) == sorted([backup.TARBALL, backup.MANIFEST, backup.INFO])
    assert backup.main(["pull", "--remote", str(remote), "--out", str(pulled)]) == 0
    assert backup.main(["restore", "--from", str(pulled), "--into", str(tmp_path / "restored")]) == 0
    for rel, data in FILES.items():
        assert (tmp_path / "restored" / rel).read_bytes() == data
    assert backup.main(["pull", "--remote", str(tmp_path / "nowhere"), "--out", str(tmp_path / "pulled2")]) == 1
