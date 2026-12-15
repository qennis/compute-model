"""D-RS-RELCLEAN-02a: the internal-content check without the private files. Not configured (no environment variable, no local
config): the check skips with one line and exit 0, a Detector warns and is not release_ok (so an export is stamped NOT_FOR_RELEASE);
MATCH_RELEASE=1 fails instead. Configured but missing: fail-closed as before (tests/test_internal_content.py)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from pipeline.evidence import visibility as V

ROOT = Path(__file__).resolve().parents[1]
VARS = (V.TRANSCRIPTS_ENV, V.IDENTITY_ENV, V.BASELINE_ENV, V.OPT_OUT_ENV, V.RELEASE_ENV)


@pytest.fixture
def unconfigured(tmp_path, monkeypatch):
    if (ROOT / V.LOCAL_CONFIG).exists():
        pytest.skip(f"{V.LOCAL_CONFIG} in this checkout configures the private files")
    monkeypatch.setenv("HOME", str(tmp_path))  # no legacy private root, so no match_local.cfg
    monkeypatch.delenv("MATCH_PRIVATE_DIR", raising=False)
    for k in VARS:
        monkeypatch.delenv(k, raising=False)
    return tmp_path


def _check(env: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "pipeline.evidence.visibility", "check"], cwd=ROOT, env=env, capture_output=True, text=True)


def _env(home: Path, **extra) -> dict:
    import os

    env = {k: v for k, v in os.environ.items() if k not in VARS and k != "MATCH_PRIVATE_DIR"}
    return env | {"HOME": str(home), "PYTHONPATH": str(ROOT)} | extra


def test_no_private_path_in_the_code():
    src = (ROOT / "pipeline" / "evidence" / "visibility.py").read_text()
    assert V.DEFAULT_TRANSCRIPTS == () and V.DEFAULT_IDENTITY == ()
    assert "transcript tool" not in src and "identity_list.txt" not in src


def test_unconfigured_check_skips_with_one_line(unconfigured):
    assert not V.configured() and V.unconfigured_skip()
    r = _check(_env(unconfigured))
    assert r.returncode == 0 and r.stdout.startswith("SKIPPED internal-content check") and len(r.stdout.strip().splitlines()) == 1


def test_release_check_fails_when_unconfigured(unconfigured):
    r = _check(_env(unconfigured, MATCH_RELEASE="1"))
    assert r.returncode == 1 and "FAILED" in r.stdout


def test_unconfigured_detector_is_not_release_ok(unconfigured):
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    with pytest.warns(UserWarning, match="not configured on this machine"):
        d = V.Detector(E)
    assert d.release_ok is False  # build_db stamps the export NOT_FOR_RELEASE on this


def test_configured_but_missing_still_fails_closed(unconfigured, monkeypatch):
    monkeypatch.setenv(V.TRANSCRIPTS_ENV, str(unconfigured / "absent.txt"))
    assert V.configured() and not V.unconfigured_skip()
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    with pytest.raises(V.TranscriptMissing):
        V.Detector(E)


def test_local_config_file_is_read(unconfigured, monkeypatch):
    priv = unconfigured / "match_private"
    priv.mkdir()
    monkeypatch.setenv("MATCH_PRIVATE_DIR", str(priv))  # release 1.0.0: the private root is set, not found in the home folder
    (priv / "match_local.cfg").write_text(f"# comment\n{V.IDENTITY_ENV}={unconfigured / 'list.txt'}\n")
    assert V.setting(V.IDENTITY_ENV) == str(unconfigured / "list.txt") and V.configured()
