"""pipeline.paths (D-RS-RELCLEAN-02; release 1.0.0): each external root is the environment variable if set, else a folder in the
checkout (data/ for the data root, which the release ships); the maintainer's legacy home folders are not consulted. grid.build's
preflight names every missing input with the command that makes it."""

from __future__ import annotations

from pathlib import Path

import pytest

from pipeline import paths


@pytest.mark.parametrize(
    "fn, env, legacy, local",
    [
        (paths.data_dir, "MATCH_DATA_DIR", "match_data", paths.REPO / "data"),
        (paths.comms_dir, "MATCH_COMMS_DIR", "match_comms", paths.REPO / "data_ext" / "comms"),
        (paths.private_dir, "MATCH_PRIVATE_DIR", "match_private", paths.REPO / "data_ext" / "private"),
        (paths.release_dir, "MATCH_RELEASE_DIR", "match_release", paths.REPO / "build" / "release"),
        (paths.worktrees_dir, "MATCH_WORKTREES_DIR", "match_wt", paths.REPO.parent),
        (paths.main_repo, "MATCH_REPO", "MATCH", paths.REPO),
    ],
)
def test_resolution_order(tmp_path, monkeypatch, fn, env, legacy, local):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv(env, raising=False)
    assert fn() == local  # nothing set: inside the checkout
    (home / legacy).mkdir()
    assert fn() == local  # release 1.0.0: a legacy home folder is not read
    monkeypatch.setenv(env, str(tmp_path / "elsewhere"))
    assert fn() == tmp_path / "elsewhere"


def test_require_names_the_command(tmp_path):
    with pytest.raises(SystemExit) as e:
        paths.require(tmp_path / "nope.parquet", "B1 cuts", "python -m pipeline.restructure.b1_cuts build")
    assert "B1 cuts" in str(e.value) and "python -m pipeline.restructure.b1_cuts build" in str(e.value)
    f = tmp_path / "yes"
    f.write_text("")
    assert paths.require(f, "x", "y") == f


def test_grid_preflight(monkeypatch, tmp_path):
    import grid.build as gb

    monkeypatch.setattr(gb, "B1_CUTS", tmp_path / "restructure_b1" / "cuts.parquet")
    monkeypatch.setattr(gb, "V2_RUNS", tmp_path / "retal_v2_runs" / "d438")
    item = [{"entry": "rv2_neither_strict_Tc3", "state": ""}]
    files = gb.b5_files(item, gb.SEEDS)
    assert len(files) == 10 and all(str(f).startswith(str(tmp_path)) and "python -m econ.west_econ" in c for f, _, c in files)
    assert any("runs_c_z10f_floor002" in str(f) and "C0_S4_policed_relabel_ev" in str(f) for f, _, _ in files)

    class A:
        allow_missing_v2 = False

    bad = gb.preflight(A(), item, ["S2_policed"], gb.SEEDS, gb.N_PER_SEED)
    assert len(bad) == 11 and "b1_cuts build" in bad[0]
    assert gb.preflight(A(), [], [], (1,), 100) == []  # no v2 state: nothing external, any n / seeds
    assert "v2 states need --n 2000" in gb.preflight(A(), item, [], (1,), 2000)[0]
    A.allow_missing_v2 = True
    assert gb.preflight(A(), item, [], gb.SEEDS, 2000) == []


def test_grid_inputs_are_the_shipped_data():
    """With nothing set, grid.build reads its external inputs from the shipped data/ folder (release 1.0.0)."""
    import os

    import grid.build as gb

    if os.environ.get("MATCH_DATA_DIR"):
        pytest.skip("MATCH_DATA_DIR is set")
    assert gb.B1_CUTS == paths.REPO / "data" / "restructure_b1" / "cuts.parquet"
    assert gb.V2_RUNS == paths.REPO / "data" / "retal_v2_runs" / "d438"
    assert gb.B1_CUTS.exists() and gb.V2_RUNS.is_dir()
