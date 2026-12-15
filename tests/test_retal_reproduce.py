"""Reproduce-from-params for the dollar step (S4 design A): --check reproduces the committed outputs byte for byte, a 40-draw
snapshot of the by-country table, and the same bytes on 1 or 8 threads (model.core.sample threads its columns at 1,000 draws)."""

import csv
import io
from pathlib import Path

import pytest

from pipeline.retal import dollar, params

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "validation" / "results" / "retal"
SNAPSHOT = ROOT / "tests" / "snapshots" / "retal_dollar_by_country_40.csv"


@pytest.fixture(scope="module")
def pdir():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params: neither params_retal/ nor $MATCH_RETAL_PARAMS")
    return d


def _numbers(text: str) -> list[list[str]]:
    """The table without its stamp columns (retal_id, param_version), which name the params file and the code, not the numbers."""
    rows = list(csv.reader(io.StringIO(text)))
    return [r[2:] for r in rows]


def test_check_reproduces_committed_outputs(pdir):
    man = RESULTS / "MANIFEST.csv"
    if not man.exists():
        pytest.skip("no committed outputs in validation/results/retal/ yet (registration and S5 first)")
    meta = list(csv.DictReader(io.StringIO(man.read_text().split("\n\n", 1)[1])))[0]
    argv = [
        "--check",
        "--out",
        str(RESULTS),
        "--params",
        str(pdir),
        "--draws",
        meta["draws"],
        "--seed",
        meta["seed"],
        "--route",
        meta["route"],
        "--cases",
        *meta["cases"].split(";"),
    ]
    assert dollar.main(argv) == 0


def test_snapshot_40_draws(pdir):
    files, _, _ = dollar.compute(pdir, 40, 1, list(params.spec().cases["cases"]), chunk=40)
    got = files["dollar_by_country.csv"]
    assert isinstance(got, str)
    if not SNAPSHOT.exists():
        pytest.skip(f"no snapshot at {SNAPSHOT.relative_to(ROOT)}")
    assert _numbers(got) == _numbers(SNAPSHOT.read_text())


def test_same_bytes_on_1_or_8_threads(pdir, monkeypatch):
    out = {}
    for k in ("1", "8"):
        monkeypatch.setenv("MATCH_WORKERS", k)
        files, _, _ = dollar.compute(pdir, 1000, 1, ["TCB-72", "TAI-own"])
        out[k] = files
    assert out["1"].keys() == out["8"].keys()
    for name in out["1"]:
        assert out["1"][name] == out["8"][name], name
