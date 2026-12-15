"""Regression snapshots (reorganisation, step 5).

- The committed canonical run (runs/20261015-162419) is the reference every reproduction is compared with: its tracked files must
  not change (tests/snapshots/canonical_run_hashes.json).
- A small replication run (the phase-6 headline at the headline slice on the canonical run's first 40 draws, about 15 s) must equal its
  snapshot to 1e-12; the snapshot was checked against the canonical run's own per-draw outputs for draws 0-39 (max difference 7e-15,
  CSV float parsing). Update it only after a logged fix or deviation: python -m pipeline.runs.replicate --update.
- D-RS-INT-38: after rulings 0a / 0b the default's snapshot was re-taken as a new file (replicate_headline_40_830cb6901174.csv); the old
  one (replicate_headline_40.csv) is kept unchanged and the state before 0a / 0b (--pin pre_0a0b) must still reproduce it.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_canonical_run_is_unchanged():
    snap = json.loads((ROOT / "tests" / "snapshots" / "canonical_run_hashes.json").read_text())
    changed = [f for f, h in snap.items() if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h]
    assert not changed, changed


@pytest.mark.snapshot
def test_small_replication_matches_its_snapshot():
    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


@pytest.mark.snapshot
def test_pre_0a0b_state_reproduces_the_old_snapshot():
    """D-RS-INT-38: the state before rulings 0a / 0b (pipeline.runs.pins.pre_0a0b) equals the default's old snapshot, kept unchanged."""
    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--check", "--pin", "pre_0a0b"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


def test_old_snapshots_are_kept_and_never_rewritten():
    """D-RS-INT-38: the snapshots before 0a / 0b keep their bytes (sha256 at 62ce67a8), and --update refuses a pin."""
    import hashlib

    old = {
        "replicate_headline_40.csv": "c75837b96e8893bc02b6a0d0709f1f37a8cf562629f1d8e7cde2e74fb5cf8480",
        "replicate_headline_40_fleet_wear_anchored_v1.csv": "8ac62585d7013eeb5086e3b42219556489c1a57f0145ed493cc1aae0f41dbb13",
        "replicate_headline_40_fleet_wear_shared.csv": "4b9d06543a338f0d0c5152858255cea6891abd9b58f9052282d54200e23d62a7",
    }
    for f, h in old.items():
        assert hashlib.sha256((ROOT / "tests" / "snapshots" / f).read_bytes()).hexdigest() == h, f
    new = ROOT / "tests" / "snapshots" / "replicate_headline_40_830cb6901174.csv"
    assert hashlib.sha256(new.read_bytes()).hexdigest() == "e3d8c46f2992709b1b1a80cba6028fe83f52a6b361e89ca338e15f15f9ad78c7"
    r = subprocess.run([sys.executable, "-m", "pipeline.runs.replicate", "--update", "--pin", "pre_0a0b"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode != 0 and "never rewritten" in r.stderr


def _compare(tmp_path, new, ref):
    out = tmp_path / "cmp"
    r = subprocess.run(
        [sys.executable, "-m", "pipeline.runs.compare", str(new), "--reference", str(ref), "--out", str(out)], cwd=ROOT, capture_output=True, text=True
    )
    return r.returncode, out.with_suffix(".md").read_text()


def test_run_comparison_fails_on_missing_or_unexplained_files(tmp_path):
    ref, new = tmp_path / "ref", tmp_path / "new"
    for d in (ref, new):
        (d / "outputs").mkdir(parents=True)
        (d / "a.csv").write_text("draw,delta,west_stage|R4\n0,1.5,chips\n1,2.5,site\n")
    (ref / "outputs" / "draws.parquet").write_bytes(b"made by the pipeline")  # pipeline files are not compared
    (new / ".complete").write_text("")
    assert _compare(tmp_path, new, ref)[0] == 0
    (new / "a.csv").write_text("draw,delta,west_stage|R4\n0,1.5,optics\n1,2.5,site\n")
    code, md = _compare(tmp_path, new, ref)
    assert code == 0 and "FIX-001" in md  # a logged fix's effect
    (new / "a.csv").write_text("draw,delta,west_stage|R4\n0,1.6,chips\n1,2.5,site\n")
    assert _compare(tmp_path, new, ref)[0] == 1  # a number differs
    (new / "a.csv").unlink()
    code, md = _compare(tmp_path, new, ref)
    assert code == 1 and "missing" in md  # a file is missing
