"""The named old states tests pin (pipeline.runs.pins; D-RS-INT-38): pre_0a0b is exactly the state before rulings 0a / 0b."""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

import pandas as pd
import pytest
import yaml

from model.core import load_params
from pipeline.runs import pins

ROOT = Path(__file__).resolve().parents[1]
V = ["value_low", "value_central", "value_high"]


def _git_csvs(commit, folder):
    r = subprocess.run(["git", "ls-tree", "--name-only", commit, folder + "/"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip(f"git object {commit} not here")
    files = [f for f in r.stdout.split() if f.endswith(".csv")]
    return pd.concat(
        [
            pd.read_csv(io.StringIO(subprocess.check_output(["git", "show", f"{commit}:{f}"], cwd=ROOT).decode()), dtype=str, keep_default_na=False)
            for f in files
        ],
        ignore_index=True,
    ).set_index("param")


def test_pre_0a0b_rows_are_the_rows_before_eundo():
    old = _git_csvs(pins.PRE_0A0B_COMMIT, "params")
    for row, vals in pins.PRE_0A0B_ROWS.items():
        assert list(old.loc[row, V]) == vals, row


def test_pre_0a0b_table_differs_from_the_old_one_only_by_fadeswitchs_moved_rows():
    """Every row of the pinned table equals 3659a55d^1's params/ in every column but the note; the only new rows are
    params/fade_reach.csv's, which were in params_resp/ then (fadeswitch, D-RS-FADE-07) and are read only under fade_form reach."""
    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    now = pins.apply_table(load_params(ROOT / cfg["params_dir"]), "pre_0a0b")
    old = _git_csvs(pins.PRE_0A0B_COMMIT, "params")
    cols = [c for c in now.columns if c != "note"]
    common = now.index.intersection(old.index)
    assert [r for r in common if tuple(now.loc[r, cols]) != tuple(old.loc[r, cols])] == []
    assert set(old.index) <= set(now.index)
    moved = pd.read_csv(ROOT / "params" / "fade_reach.csv", dtype=str, keep_default_na=False).param
    # D-PILZ-WAFER-02: the chip_gain_form factor rows (params/china_split.csv) and their copula rows, read only under factors
    split = pd.read_csv(ROOT / "params" / "china_split.csv", dtype=str, keep_default_na=False).param
    # D-PILZ-MERGE-ALLCOMPUTE-01: the penalised stock's scenario rows (params/pilz_merge_allcompute.csv), read only under fu_pen s1..s3
    scv = pd.read_csv(ROOT / "params" / "pilz_merge_allcompute.csv", dtype=str, keep_default_na=False).param
    # D-PILZ-MERGE-MIRROR-02: the US large-cluster share rows (params/pilz_mirror.csv), read only under us_stock_mirror on
    mirror = pd.read_csv(ROOT / "params" / "pilz_mirror.csv", dtype=str, keep_default_na=False).param
    # D-PILZ-MERGE-H200-05: the Hong Kong H200 rows, moved from params_resp/ (params/fill237.csv, params/pilz_h200.csv)
    h200 = set(pd.read_csv(ROOT / "params" / "fill237.csv", dtype=str, keep_default_na=False).param) | set(
        pd.read_csv(ROOT / "params" / "pilz_h200.csv", dtype=str, keep_default_na=False).param)
    # the Pilz lanes' flag rows (each read only under its lane's flag; D-PILZ-MERGE-INTEG-03): allcompute's and smuggling's own files,
    # chipgain's per-chip series and four-die rows (D-PILZ-CHIPGAIN-01/-02), bandwidth's non-HBM rows (D-PILZ-BANDWIDTH-02)
    pilz = set(pd.read_csv(ROOT / "params" / "pilz_allcompute.csv", dtype=str, keep_default_na=False).param) | set(
        pd.read_csv(ROOT / "params" / "pilz_smuggling.csv", dtype=str, keep_default_na=False).param) | {
        "conv.chipser.late_q", "conv.chipser.near_q", "conv.pkg4.huawei_share", "conv.pkg4.loss", "conv.pkg4.ramp_q", "conv.pkg4.start_yr",
        "nonhbm.demand_cap_mcards_yr", "nonhbm.h100e_per_card0",
        "nonfab.rented.us_migr.m_drawn"}  # remote's drawn migration share (D-PILZ-MERGE-REMOTE-01), read only under rented_us_migr_m drawn
    added = sorted(set(moved) | set(split) | set(scv) | set(mirror) | h200 | pilz | {"sample.chip_split.factor", "sample.chip_split.corr"})
    assert sorted(set(now.index) - set(old.index)) == added
    assert set(moved) <= set(_git_csvs(pins.PRE_0A0B_COMMIT, "params_resp").index)


def test_pre_0a0b_config_is_the_continuous_fade():
    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    assert cfg["model"]["fade_form"] == "reach"
    assert pins.apply_cfg(cfg, "pre_0a0b")["model"]["fade_form"] == "continuous"
    assert pins.apply_cfg(cfg, None) is cfg and pins.apply_table(cfg, None) is cfg
    with pytest.raises(ValueError):
        pins.apply_cfg(cfg, "pre_0b")
