"""D-RS-QX-01: grid.build --export-series DIR. On a tiny run of the builder's own jobs (west_job + core_job, seed 1, the headline
combo's group), the flag leaves the partial grid that GRID.csv is assembled from byte-identical, the npz arrays have the shapes and
column labels manifest.json states, and exported columns reproduce their GRID cells (China h100e installed baseline 2027Q4; China
months q4)."""

from __future__ import annotations

import json

import numpy as np
import pytest

from grid import build as b
from grid.writer import read_grid

N = 24
HEAD = "+".join(b.HEADLINE)


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    cfg, _table, grid, lib = b.setup()
    P = b.plan(lib, cfg)
    combos = [c for c in P["core"] if c["combo"] == HEAD]
    assert len(combos) == 1 and all(k in {c["combo"] for c in P["core"]} for k in b.EXPORT_COMBOS)
    texts = {k: v for k, v in b.west_texts(lib, cfg, P).items() if k == (combos[0]["retal"], b.sunset_of(cfg, combos[0]["c_A"]))}
    root = tmp_path_factory.mktemp("qx")
    plain, flagged, out = root / "plain", root / "flagged", root / "export"
    for d in (plain, flagged):
        d.mkdir()
    b.west_job((1, N, texts, [], str(plain)))
    b.west_job((1, N, texts, [], str(flagged), True))
    b.core_job((0, combos, (1,), N, str(plain), "qx-test"))
    b.core_job((0, combos, (1,), N, str(flagged), "qx-test", str(out)))
    m = b.export_manifest(out, "qx-test", (1,), N, b.tree_state(), combos=(HEAD,))
    labels = [grid.labels[s] for s in grid.quarter_steps]
    return plain, flagged, out, m, labels


def test_flag_leaves_the_grid_part_byte_identical(tiny):
    plain, flagged, *_ = tiny
    assert (plain / "core_0.csv").read_bytes() == (flagged / "core_0.csv").read_bytes()
    assert (plain / "core_0_notes.csv").read_bytes() == (flagged / "core_0_notes.csv").read_bytes()
    with np.load(plain / "west_s1.npz") as a, np.load(flagged / "west_s1.npz") as f:
        added = set(f.files) - set(a.files)  # only the US core's own lines are added
        assert added and all(k.rsplit("|", 1)[1] in {f"us_{ln}" for ln in b.US_LINES} for k in added)
        for k in a.files:
            assert np.array_equal(a[k], f[k]), k


def test_shapes_and_labels_as_the_manifest_says(tiny):
    _p, _f, out, m, labels = tiny
    assert json.loads((out / "manifest.json").read_text()) == m
    assert m["run_id"] == "qx-test" and m["n"] == N and m["seeds"] == [1]
    cols = m["columns"]
    assert cols["china_level"]["labels"][0] == "end-2026Q4" and cols["china_level"]["labels"][-1] == "end-2030Q4"
    assert cols["china_level"]["labels"][b.cn_level_step(labels.index("2027Q4"))] == "end-2027Q4"
    assert cols["west_level"]["labels"][0] == "end-2027Q1" and cols["west_level"]["labels"][-1] == "end-2030Q4"
    assert cols["china_flow"]["labels"][0] == "during-2027Q1" and cols["china_flow"]["labels"][-1] == "during-2030Q4"
    assert len(cols["china_level"]["labels"]) == 17 and len(cols["west_level"]["labels"]) == 16
    assert m["quarter_labels"] == labels[:16]
    for name in (b.EXPORT_BASELINE, HEAD):
        with np.load(out / name / "s1.npz") as z:
            assert set(z.files) == set(m["arrays"][name])
            for k in z.files:
                spec = m["arrays"][name][k]
                assert list(z[k].shape) == spec["shape_per_seed"], k
                assert z[k].shape[0] == N, k
                fam = spec["family"]
                if fam in cols and fam != "west_t0":
                    assert z[k].shape[1] == len(cols[fam]["labels"]), k
            assert np.array_equal(z["draw_ids"], np.column_stack([np.full(N, 1), np.arange(N)]))
    with np.load(out / b.EXPORT_BASELINE / "s1.npz") as z0, np.load(out / HEAD / "s1.npz") as z:
        assert not any(k.endswith("_shocked") or k in b.EXPORT_DELAYS for k in z0.files)
        assert {"china_installed_total_shocked", "china_installed_rented_abroad_shocked", "us_installed_shocked", "west_installed_shocked"} <= set(z.files)
        assert (z["us_installed_baseline"] < z["west_installed_baseline"]).all()  # the US alone is part of the West
        for k in z0.files:
            assert np.array_equal(z0[k], z[k], equal_nan=True), k  # the baseline file is the headline's baseline
        d = z["delay_china_installed"]
        before = np.arange(d.shape[1])[None, :] < z["cut"][:, None]
        assert np.isnan(d[before]).all() and np.isfinite(d[~before]).all()  # NaN before each draw's cut, values from it on
    assert m["baseline_max_rel_gap_vs_no_new_controls"] == {HEAD: 0.0}


def test_exported_columns_reproduce_grid_cells(tiny):
    plain, _f, out, _m, labels = tiny
    g = read_grid(plain / "core_0.csv")
    sel = (g.combo == HEAD) & (g.side == "china")
    with np.load(out / HEAD / "s1.npz") as z:
        cell = g[sel & (g.axis == "h100e") & (g.line == "installed") & (g.horizon == "2027Q4") & (g.level == "baseline")]
        x = z["china_installed_total_baseline"][:, b.cn_level_step(labels.index("2027Q4"))]
        assert len(cell) == 1 and cell.p50.iloc[0] == pytest.approx(float(np.quantile(x, 0.5)), rel=1e-12)
        cell = g[sel & (g.axis == "months") & (g.line == "delay_installed") & (g.horizon == "q4")]
        x = z["delay_china_installed"][np.arange(N), z["cut"] + 4]
        assert len(cell) == 1 and cell.p50.iloc[0] == pytest.approx(float(np.quantile(x, 0.5)), rel=1e-12)
        cell = g[(g.combo == HEAD) & (g.side == "west") & (g.axis == "h100e") & (g.line == "installed") & (g.horizon == "2028Q4") & (g.level == "shocked")]
        x = z["west_installed_shocked"][:, labels.index("2028Q4")]
        assert len(cell) == 1 and cell.p50.iloc[0] == pytest.approx(float(np.quantile(x, 0.5)), rel=1e-12)


def test_set_model_is_off_by_default_and_export_only(monkeypatch):
    from pipeline.restructure import policy_run as pr

    monkeypatch.delenv(b.MODEL_SET_ENV, raising=False)
    assert b.model_set() == {} and b.setup()[0]["model"] == pr.lead_cfg()["model"]  # no override: the config as it is
    monkeypatch.setenv(b.MODEL_SET_ENV, '{"rented_us_migration": "share", "rented_us_migr_m": "cts"}')
    m = b.setup()[0]["model"]
    assert m["rented_us_migration"] == "share" and m["rented_us_migr_m"] == "cts"
    monkeypatch.delenv(b.MODEL_SET_ENV)
    with pytest.raises(SystemExit, match="export runs only"):
        b.main(["--run-id", "x", "--set-model", "rented_us_migr_m=cts"])
    with pytest.raises(SystemExit, match="KEY=VALUE"):
        b.main(["--run-id", "x", "--export-series", "/nonexistent-qx", "--set-model", "novalue"])
    assert b.MODEL_SET_ENV not in __import__("os").environ


def test_added_q_by_source_sums_to_total(tiny):
    _p, _f, out, m, _l = tiny
    assert m["china_sources"]["domestic_production_keys"] == ["domestic"] and m["china_sources"]["stock_def"] == "all"  # D-PILZ-MERGE-ALLCOMPUTE-01
    with np.load(out / HEAD / "s1.npz") as z:
        for lev in ("baseline", "shocked"):
            parts = [z[f"china_added_q_{src}_{lev}"] for src in b.SRC]
            assert all(x.shape == z[f"china_added_q_total_{lev}"].shape for x in parts)
            np.testing.assert_allclose(sum(parts), z[f"china_added_q_total_{lev}"], rtol=1e-9, atol=1e-12)


def test_stock_def_all_export_matches_the_builders_all_chips_series(tmp_path, monkeypatch):
    """D-RS-QX-01b: under --set-model stock_def=all, the no-new-controls installed (less rented_abroad and compliant, Q4's scope)
    is the builder's own tier-4 all-chips series (china_cts_points' scope), and the manifest records the override."""
    monkeypatch.setenv(b.MODEL_SET_ENV, '{"stock_def": "all"}')
    cfg, _table, _grid, lib = b.setup()
    assert cfg["model"]["stock_def"] == "all"
    P = b.plan(lib, cfg)
    combos = [c for c in P["core"] if c["combo"] == HEAD]
    texts = {k: v for k, v in b.west_texts(lib, cfg, P).items() if k == (combos[0]["retal"], b.sunset_of(cfg, combos[0]["c_A"]))}
    out = tmp_path / "export"
    b.west_job((1, N, texts, [], str(tmp_path), True))
    b.core_job((0, combos, (1,), N, str(tmp_path), "qx-all", str(out)))
    m = b.export_manifest(out, "qx-all", (1,), N, b.tree_state(), combos=(HEAD,))
    assert m["model_overrides"] == {"stock_def": "all"} and m["china_sources"]["stock_def"] == "all" and m["canonical"] is False
    with np.load(out / b.EXPORT_BASELINE / "s1.npz") as z:
        scope = z["china_installed_total_baseline"] - z["china_installed_rented_abroad_baseline"] - z["china_installed_compliant_baseline"]
        np.testing.assert_allclose(scope, z["cts_china_scope_all_baseline"], rtol=1e-12, atol=0)
    with np.load(tmp_path / "cts_china.npz") as c:  # the builder's own tier-4 points (cts_table's input)
        np.testing.assert_allclose(scope[:, 4], c["china|end2027"], rtol=1e-12, atol=0)
        np.testing.assert_allclose(scope[:, 0], c["china|end2026_equivalent"], rtol=1e-12, atol=0)


def test_export_combos_list(tmp_path):
    """D-RS-QX-01c: --export-combos overrides the list; the headline pair (the no-new-controls path's source) always comes along."""
    assert b.export_combo_list(None) == b.EXPORT_COMBOS
    assert b.export_combo_list("match_ndaa6040_all_measures+retal_tc, match_s4281+retal_tc") == (HEAD, "match_ndaa6040_all_measures+retal_tc")
    assert b.export_combo_list("match_s4281+retal_tc") == (HEAD,)
    with pytest.raises(SystemExit, match="export runs only"):
        b.main(["--run-id", "x", "--export-combos", HEAD])
    with pytest.raises(SystemExit, match="not in the plan"):
        b.main(["--run-id", "x", "--export-series", str(tmp_path / "e"), "--export-combos", "no_such_combo", "--out", str(tmp_path / "GRID.csv")])
    assert not (tmp_path / "e").exists() and not (tmp_path / "GRID.csv").exists()


def test_export_combos_reach_core_job(tmp_path):
    """A combo left out of the list is not written by core_job (the passed list, not the default, decides)."""
    cfg, _table, _grid, lib = b.setup()
    P = b.plan(lib, cfg)
    combos = [c for c in P["core"] if c["combo"] == HEAD]
    texts = {k: v for k, v in b.west_texts(lib, cfg, P).items() if k == (combos[0]["retal"], b.sunset_of(cfg, combos[0]["c_A"]))}
    b.west_job((1, N, texts, [], str(tmp_path), True))
    b.core_job((0, combos, (1,), N, str(tmp_path), "qx-c", str(tmp_path / "x"), ("match_ndaa6040+retal_tc",)))
    assert not (tmp_path / "x").exists()
