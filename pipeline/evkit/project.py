"""Bridge between evkit's capture store and the MATCH project's raw layer (raw/sources/<source_id>/).

The project's raw layer holds ONE capture per source (fetch.json is never overwritten), so a page that has changed, or
a capture found to be truncated, cannot be re-captured under its source id. evkit keeps every capture (content-
addressed). The bridge adds further captures beside the first without touching it:

  raw/sources/<source_id>/                     the original capture, unchanged
  raw/sources/<source_id>/captures/<C-id>/     each later capture: payload.<ext>, capture.warc.gz, capture.json

and returns its row of raw/manifests/captures.csv (FIX-039). `python -m pipeline.evidence.ingest --capture-id` checks a claim
against the capture's bytes, calls this, and records the capture id on the evidence row, so a quote is always checked against
the bytes it was read from and nothing is re-fetched.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from .capture import Capture, Store, captures_from_warc, normalise_url


def project_source_id(url: str) -> str:
    """The project's id rule (pipeline.evidence.normalize.source_id_for_url): 'S-' + sha1(normalised URL)[:10].
    The project's own normaliser must stay the authority; this mirrors it for checking only."""
    return "S-" + hashlib.sha1(normalise_url(url).encode()).hexdigest()[:10]


def import_raw_source(store: Store, project_root: Path, source_id: str) -> list[Capture]:
    """Load the project's existing capture(s) of a source into the evkit store (byte-exact copies of its WARC records)."""
    import re

    if not re.fullmatch(r"[STL]-[0-9a-f]{10}", source_id):
        raise ValueError(f"not a project source id: {source_id!r}")
    d = Path(project_root) / "raw" / "sources" / source_id
    caps = []
    for name, tier in (("capture.warc.gz", "http"), ("wayback.warc.gz", "archive")):
        if (d / name).exists():
            caps += captures_from_warc(store, d / name, tier, "project raw layer (requests + warcio)")
    for sub in sorted((d / "captures").glob("C-*")) if (d / "captures").exists() else []:
        caps += captures_from_warc(store, sub / "capture.warc.gz", "import", "project raw layer (later capture)")
    return caps


CAPTURE_COLUMNS = [
    "source_id",
    "capture_id",
    "url",
    "retrieved_at",
    "http_status",
    "final_url",
    "content_type",
    "bytes",
    "sha256",
    "archive_path",
    "warc_path",
    "warc_sha256",
    "archive_url",
    "access_status",
    "tier",
    "tool",
]


def capture_dir(project_root: Path, source_id: str, capture_id: str) -> Path:
    """The project's folder for one capture of a source: raw/sources/<source_id>/captures/<capture_id>."""
    return Path(project_root) / "raw" / "sources" / source_id / "captures" / capture_id


def manifest_row(project_root: Path, source_id: str, capture_id: str) -> dict:
    """The raw/manifests/captures.csv row of a capture in the raw layer, from its files (capture.json, payload, WARC)."""
    root = Path(project_root)
    dest = capture_dir(root, source_id, capture_id)
    cap = json.loads((dest / "capture.json").read_text())
    payload = next(dest.glob("payload.*"))
    warc = dest / "capture.warc.gz"
    status = cap.get("http_status")
    return {
        "source_id": source_id,
        "capture_id": capture_id,
        "url": cap.get("url_as_given") or cap.get("url", ""),
        "retrieved_at": cap.get("fetched_at", ""),
        "http_status": "" if status is None else status,
        "final_url": cap.get("final_url", ""),
        "content_type": cap.get("content_type", ""),
        "bytes": payload.stat().st_size,
        "sha256": hashlib.sha256(payload.read_bytes()).hexdigest(),
        "archive_path": payload.relative_to(root).as_posix(),
        "warc_path": warc.relative_to(root).as_posix(),
        "warc_sha256": hashlib.sha256(warc.read_bytes()).hexdigest(),
        "archive_url": (cap.get("extra") or {}).get("wayback_url", ""),
        "access_status": "ok" if (status or 200) < 400 else f"HTTP error {status}",
        "tier": cap.get("tier", ""),
        "tool": cap.get("tool", ""),
    }


def export_to_raw_layer(store: Store, cap: Capture, project_root: Path, source_id: str) -> dict:
    """Place an evkit capture into the project's raw layer as an additional capture of `source_id` (the store's files, byte for
    byte, after checking them) and return its raw/manifests/captures.csv row. Never overwrites: a capture already in place is
    left as it is and its row returned."""
    problem = store.verify_problem(cap)
    if problem:
        raise ValueError(f"{cap.capture_id}: {problem}")
    dest = capture_dir(project_root, source_id, cap.capture_id)
    if not dest.exists():
        tmp = dest.with_name(dest.name + ".partial")
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        for f in store.dir_for(cap.capture_id).iterdir():
            shutil.copy2(f, tmp / f.name)
        tmp.rename(dest)  # whole or not at all
    return manifest_row(project_root, source_id, cap.capture_id)
