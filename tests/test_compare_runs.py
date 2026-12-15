"""pipeline/perf/compare_runs.py on small synthetic run folders (PERF_HILLCLIMB.md rule 4): equal, within tolerance, beyond tolerance,
a share or verdict that differs by one draw, a reordered ranking, a missing file, a CSV against a Parquet, a PNG that differs, and the
reading rules (text against numbers, rows, columns, NaN and inf, streaming in blocks)."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from pipeline.perf import compare_runs as cr


def make_run(base: Path) -> Path:
    """A small run folder shaped like a canonical one."""
    base.mkdir(parents=True)
    rng = np.random.default_rng(0)
    pd.DataFrame(
        dict(
            claim=["a > 1", "a > 1", "b > 3", "b > 3"],
            condition="all draws",
            bottleneck_mode=["min", "ces", "min", "ces"],
            spec="default",
            share=[0.426, 0.397, 0.1, 0.2],
            n_draws=1000,
            min_share=[0.005, 0.005, 0.1, 0.1],
            max_share=[0.787, 0.787, 0.2, 0.2],
            verdict=["fragile", "fragile", "robust", "robust"],
        )
    ).to_csv(base / "ROBUSTNESS.csv", index=False)
    pd.DataFrame(
        dict(
            draw=np.arange(50),
            bottleneck_mode="min",
            spec="default",
            china_power_bound=rng.random(50) > 0.5,
            regime=rng.choice(["hbm", "logic"], 50),
            **{f"M|TC|installed|{q}": rng.normal(size=50) * 10 for q in (4, 8, 12)},
        )
    ).to_csv(base / "p6_robustness_draws.csv", index=False)
    pd.DataFrame(
        dict(
            output=["o1"] * 3 + ["o2"] * 3,
            param=["x", "y", "z", "y", "x", "z"],
            mu_star=[3.0, 2.0, 1.0, 5.0, 4.0, 0.5],
            sigma=1.0,
            mu=[-3.0, 2.0, 1.0, 5.0, 4.0, 0.5],
        )
    ).to_csv(base / "p6_morris.csv", index=False)
    pd.DataFrame(dict(param=["x", "y", "z"], o1=[0.3, 0.2, 0.1], evidence_grade=["C", "none", "B"])).to_csv(base / "narrow_next.csv", index=False)
    s = base / "slice_p-low_op-defect"
    s.mkdir()
    pd.DataFrame(
        dict(
            regime="hold",
            policy="none",
            q_since_cut=np.arange(8),
            p50=np.linspace(0, 7, 8) / 3,
            mean=[np.nan] + [1.0] * 7,
            share_over_1=np.linspace(0, 0.7, 8),
            value=["1.5"] * 4 + ["fu"] * 4,
        )
    ).to_csv(s / "headline_table5.csv", index=False)
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(2, 2), dpi=50)
    ax.plot([0, 1], [0, 1])
    fig.savefig(s / "figure.png")
    plt.close(fig)
    (base / "outputs").mkdir()
    pd.DataFrame(dict(run_id=base.name, draw=np.arange(5), value=np.arange(5) / 7)).to_parquet(base / "outputs" / "draws.parquet", index=False)
    (base / "config.yaml").write_text(yaml.safe_dump(dict(runs_dir="runs", model=dict(seed=1, share_tie_tol=1e-9))))
    (base / ".complete").write_text("")
    return base


@pytest.fixture
def runs(tmp_path):
    ref = make_run(tmp_path / "ref")
    new = tmp_path / "new"
    shutil.copytree(ref, new)
    (new / "outputs" / "draws.parquet").unlink()
    pd.DataFrame(dict(run_id="new", draw=np.arange(5), value=np.arange(5) / 7)).to_parquet(new / "outputs" / "draws.parquet", index=False)
    return new, ref


def run(new: Path, ref: Path) -> pd.DataFrame:
    F, _, _ = cr.compare_runs(new, ref, jobs=1, threads=1)
    return F


def edit(path: Path, fn) -> None:
    d = pd.read_csv(path, keep_default_na=False, dtype=str) if path.suffix == ".csv" else pd.read_parquet(path)
    d = fn(d)
    d.to_csv(path, index=False) if path.suffix == ".csv" else d.to_parquet(path, index=False)


def test_equal(runs):
    new, ref = runs
    assert run(new, ref).empty  # the run_id column of the outputs Parquet is not compared
    assert run(ref, ref).empty


def test_main_exit_status_and_report(runs, tmp_path):
    new, ref = runs
    out = tmp_path / "report" / "cmp"
    assert cr.main([str(new), "--reference", str(ref), "--out", str(out), "--jobs", "1"]) == 0
    assert "PASS" in (out.with_suffix(".md")).read_text()
    f = new / "slice_p-low_op-defect" / "headline_table5.csv"
    edit(f, lambda d: d.assign(p50=pd.to_numeric(d.p50) + 1e-3))
    assert cr.main([str(new), "--reference", str(ref), "--out", str(out), "--jobs", "2"]) == 1  # the process pool too
    F = pd.read_csv(out.with_suffix(".csv"))
    assert list(F.column) == ["p50"] and F.cells.iloc[0] == 8
    assert "FAIL" in out.with_suffix(".md").read_text()


def test_within_tolerance(runs):
    new, ref = runs
    f = new / "p6_robustness_draws.csv"
    edit(f, lambda d: d.assign(**{"M|TC|installed|4": [repr(float(x) * (1 + 3e-10)) for x in d["M|TC|installed|4"]]}))
    f2 = new / "slice_p-low_op-defect" / "headline_table5.csv"
    edit(f2, lambda d: d.assign(p50=pd.to_numeric(d.p50) + 5e-10))  # absolute: below 1e-9 near zero
    assert run(new, ref).empty


def test_beyond_tolerance(runs):
    new, ref = runs
    f = new / "p6_robustness_draws.csv"
    edit(f, lambda d: d.assign(**{"M|TC|installed|8": [repr(float(x) * (1 + 1e-6)) for x in d["M|TC|installed|8"]]}))
    F = run(new, ref)
    assert list(F.column) == ["M|TC|installed|8"]
    assert F.rule.iloc[0].startswith("float tolerance") and F.cells.iloc[0] == 50
    assert 5e-7 < F.max_rel_diff.iloc[0] < 2e-6


def test_share_and_verdict_one_draw(runs):
    new, ref = runs
    f = new / "ROBUSTNESS.csv"
    edit(f, lambda d: d.assign(share=["0.427", "0.397", "0.1", "0.2"], verdict=["fragile", "fragile", "robust", "fragile"]))
    F = run(new, ref).set_index("column")
    assert set(F.index) == {"share", "verdict"}
    assert F.loc["share", "rule"] == "exact (share)" and F.loc["share", "cells"] == 1
    assert F.loc["verdict", "rule"] == "exact (verdict)" and np.isnan(F.loc["verdict", "max_abs_diff"])
    assert F.loc["share", "max_abs_diff"] == pytest.approx(0.001)
    # a share that moves by far less than the float tolerance still fails: shares are exact
    edit(f, lambda d: d.assign(share=["0.426", "0.397", "0.1", repr(0.2 + 1e-15)], verdict=["fragile", "fragile", "robust", "robust"]))
    F = run(new, ref)
    assert list(F.column) == ["share"] and F.cells.iloc[0] == 1


def test_reordered_ranking(runs):
    new, ref = runs
    edit(new / "narrow_next.csv", lambda d: d.iloc[[1, 0, 2]])
    F = run(new, ref)
    assert "ranking (row order)" in set(F.rule)


def test_morris_ranking_from_values(runs):
    new, ref = runs
    # mu_star of y raised just above x's within tolerance: every cell passes, but the ranking by mu_star changes
    edit(new / "p6_morris.csv", lambda d: d.assign(mu_star=["3.0", repr(3.0 + 1e-12), "1.0", "5.0", "4.0", "0.5"]))
    edit(ref / "p6_morris.csv", lambda d: d.assign(mu_star=[repr(3.0 + 5e-13), "3.0", "1.0", "5.0", "4.0", "0.5"]))
    F = run(new, ref)
    assert list(F.rule) == ["ranking (by mu_star within output)"]
    assert "'o1'" in F.detail.iloc[0]


def test_missing_and_new_files(runs):
    new, ref = runs
    (new / "slice_p-low_op-defect" / "figure.png").unlink()
    (new / "timing.csv").write_text("a\n1\n")
    F, _, summary = cr.compare_runs(new, ref, jobs=1, threads=1)
    assert list(F.rule) == ["missing"] and F.file.iloc[0] == "slice_p-low_op-defect/figure.png"
    assert summary["only_new"] == ["timing.csv"]


def test_csv_against_parquet(runs):
    new, ref = runs
    f = new / "p6_robustness_draws.csv"
    d = pd.read_csv(f)
    f.unlink()
    d.to_parquet(new / "p6_robustness_draws.parquet", index=False)
    F, _, summary = cr.compare_runs(new, ref, jobs=1, threads=1)
    assert F.empty and summary["only_new"] == []
    d.assign(regime="x").to_parquet(new / "p6_robustness_draws.parquet", index=False)
    F = run(new, ref)
    assert list(F.column) == ["regime"] and F.rule.iloc[0] == "exact (regime)"


def test_png_differs(runs):
    new, ref = runs
    from matplotlib import image

    p = new / "slice_p-low_op-defect" / "figure.png"
    a = image.imread(p).copy()
    a[:5, :5, 0] = 1 - a[:5, :5, 0]
    image.imsave(p, a)
    F = run(new, ref)
    assert list(F.rule) == ["pixels"] and "of pixels differ" in F.detail.iloc[0]
    assert F.cells.iloc[0] == 25


def test_config(runs):
    new, ref = runs
    (new / "config.yaml").write_text(yaml.safe_dump(dict(runs_dir="/tmp/elsewhere", model=dict(seed=1, share_tie_tol=1e-9))))
    assert run(new, ref).empty
    (new / "config.yaml").write_text(yaml.safe_dump(dict(runs_dir="runs", model=dict(seed=2, share_tie_tol=1e-9))))
    F = run(new, ref)
    assert list(F.rule) == ["config keys"] and "model.seed" in F.detail.iloc[0]


def test_text_numbers_and_types(runs):
    new, ref = runs
    f = new / "slice_p-low_op-defect" / "headline_table5.csv"
    # a mixed text column: numbers in it compared as numbers (1.5 written as 1.50 is the same value)
    edit(f, lambda d: d.assign(value=["1.50"] * 4 + ["fu"] * 4))
    assert run(new, ref).empty
    # a numeric column with text in the new run: a failure, named as such
    edit(f, lambda d: d.assign(value=["1.5"] * 4 + ["fu"] * 4, p50=["abc"] + list(d.p50[1:])))
    F = run(new, ref)
    assert list(F.column) == ["p50"] and "number on one side and text" in F.detail.iloc[0]


def test_integers_nan_inf(runs):
    new, ref = runs
    f = new / "ROBUSTNESS.csv"
    edit(f, lambda d: d.assign(n_draws=["1000", "1000", "1000", "1001"]))
    F = run(new, ref)
    assert list(F.column) == ["n_draws"] and F.cells.iloc[0] == 1
    shutil.copy(ref / "ROBUSTNESS.csv", f)
    g = new / "slice_p-low_op-defect" / "headline_table5.csv"
    edit(g, lambda d: d.assign(mean=["nan"] + list(d["mean"][1:])))  # NaN written differently: still NaN
    assert run(new, ref).empty
    edit(g, lambda d: d.assign(mean=["inf"] + list(d["mean"][1:])))
    F = run(new, ref)
    assert list(F.column) == ["mean"] and np.isinf(F.max_abs_diff.iloc[0])


def test_rows_and_columns(runs):
    new, ref = runs
    edit(new / "p6_robustness_draws.csv", lambda d: d.iloc[:-1])
    edit(new / "ROBUSTNESS.csv", lambda d: d[["condition", "claim"] + list(d.columns[2:])])
    F = run(new, ref)
    assert set(F.rule) == {"rows", "columns"}
    assert "49 in the new run, 50 in the reference" in F[F.rule == "rows"].detail.iloc[0]


def test_streaming_blocks_and_retype(runs, monkeypatch):
    """Small blocks: the two sides are aligned across blocks of different row counts, and a column that parses as integers in the
    reference's first block but holds a decimal later is read again as text and compared by value."""
    new, ref = runs
    monkeypatch.setattr(cr, "SMALL", 0)
    monkeypatch.setattr(cr, "BLOCK", 512)
    monkeypatch.setattr(cr, "MIN_BLOCK", 512)
    for base in (new, ref):
        n = 200
        pd.DataFrame(dict(draw=np.arange(n), x=np.arange(n) * 0.1, k=[str(i) for i in range(n - 1)] + ["2.5"])).to_csv(base / "big.csv", index=False)
    # the new run writes x with more digits (different text, block boundaries in other places), the same values within tolerance
    d = pd.read_csv(new / "big.csv")
    d["x"] = [f"{v * (1 + 1e-12):.17g}" for v in d.x]
    d.to_csv(new / "big.csv", index=False)
    assert run(new, ref).empty
    d.loc[150, "x"] = 99.0
    d.to_csv(new / "big.csv", index=False)
    F = run(new, ref)
    assert list(F.column) == ["x"] and F.cells.iloc[0] == 1 and "row 150" in F.detail.iloc[0]


def test_line_break_in_a_quoted_value(runs):
    new, ref = runs
    for base, note in ((ref, "two\nlines"), (new, "two\nlines")):
        pd.DataFrame(dict(param=["a", "b"], note=[note, "x, y"], value=[1.0, 2.0])).to_csv(base / "params_used.csv", index=False)
    assert run(new, ref).empty
    pd.DataFrame(dict(param=["a", "b"], note=["two\nlines!", "x, y"], value=[1.0, 2.0])).to_csv(new / "params_used.csv", index=False)
    F = run(new, ref)
    assert list(F.column) == ["note"] and F.cells.iloc[0] == 1


def test_wide_parquet_in_column_groups(runs):
    """Two Parquet files with more columns than are read at a time: a difference in a later group is found, at its row."""
    new, ref = runs
    d = pd.DataFrame({f"c{i}": np.arange(10) * 0.5 + i for i in range(70)})
    for base in (new, ref):
        d.to_parquet(base / "outputs" / "wide.parquet", index=False)
    assert run(new, ref).empty
    d.loc[7, "c66"] += 1e-6
    d.to_parquet(new / "outputs" / "wide.parquet", index=False)
    F = run(new, ref)
    assert list(F.column) == ["c66"] and "row 7" in F.detail.iloc[0] and F.rows.iloc[0] == 10
