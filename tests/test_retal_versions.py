"""D323's dollar-side bars, before any S6 run: (2) the dollar step under --version v1 is byte-identical to the registered method's
outputs (every pre-existing column; the version, label and note columns are appended at the end of each table); (3) v2 applies
exactly the rows the frozen v2 spec's s6_mapping lists, each on its own random stream (common random numbers with v1). Also the
labels on every table, and the pipeline step's registration. The 40-draw runs are those the existing snapshot test already makes."""

import csv
import gzip
import io
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from pipeline.retal import dollar, params
from pipeline.retal.draws import central, draw
from tests.test_retal_invariants import HAND, _spec, _table

ROOT = Path(__file__).resolve().parents[1]
STAMP = dict(retal_id="rt-test", param_version="x")


@pytest.fixture(scope="module")
def pdir():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params")
    return d


def _rows(text):
    return list(csv.reader(io.StringIO(text)))


def test_bar2_v1_is_the_registered_method_byte_for_byte(pdir):
    cases = list(params.spec().cases["cases"])
    legacy, _, _ = dollar.compute(pdir, 40, 1, cases, chunk=40, methods=("registered", "kint"))
    v1, _, _ = dollar.compute(pdir, 40, 1, cases, chunk=40, methods=("registered", "kint"), version="v1", corrections=("old",))
    assert set(legacy) == {k.removesuffix(".gz") for k in v1}
    assert dollar.BY_INDUSTRY + ".gz" in v1 and dollar.BY_INDUSTRY not in v1  # gzipped
    for name in legacy:
        if name.endswith(".csv"):
            vb = v1[name] if name in v1 else gzip.decompress(v1[name + ".gz"]).decode()
            a, b = _rows(legacy[name]), _rows(vb)
            assert len(a) == len(b) and b[0][-5:] == ["version", "correction", "case_title", "label", "note"]
            # every pre-existing column but the stamp (it names the code); the old rule is labelled registered_old (D327)
            assert [r[3:] for r in a] == [r[3:-5] for r in b], name
            assert [dollar.METHOD_LABEL.get(r[2], r[2]) for r in a[1:]] == [r[2] for r in b[1:]], name
            assert all(r[-5:] == ["v1", "old", dollar.case_title(params.spec(), r[3]), params.LABEL, params.NOTE] for r in b[1:]), name
    pa = pd.read_parquet(io.BytesIO(legacy["dollar_draws.parquet"]))
    pb = pd.read_parquet(io.BytesIO(v1["dollar_draws.parquet"]))
    assert set(pb["version"]) == {"v1"} and set(pb["correction"]) == {"old"}
    pa["method"] = pa["method"].map(dollar.METHOD_LABEL)
    assert pa.equals(pb.drop(columns=["version", "correction"]))
    snap = ROOT / "tests" / "snapshots" / "retal_dollar_by_country_40.csv"
    if snap.exists():  # and the registered method is the stored snapshot
        reg, _, _ = dollar.compute(pdir, 40, 1, cases, chunk=40)
        assert [r[2:] for r in _rows(reg["dollar_by_country.csv"])] == [r[2:] for r in _rows(snap.read_text())]


def test_bar3_v2_applies_exactly_the_frozen_mapping(pdir):
    full = params.load(pdir)
    t = params.headline_table(full)
    spec_rows = yaml.safe_load(params.V2_SPEC.read_text())["s6_mapping"]["rows"]
    t1, a1 = params.apply_version(t, full, "v1")
    assert t1 is t and a1 == []
    t2, applied = params.apply_version(t, full, "v2")
    assert set(applied) == set(spec_rows) and len(applied) == len(spec_rows) == 469
    by = pd.Series(spec_rows).value_counts().to_dict()
    assert by == {"rc.v2.stock.default": 235, "rc.v2.reroute.level": 233, "rc.v2.stock.magnet.us": 1}
    cols = list(params.VALUE_COLS)
    for row, src in spec_rows.items():
        assert list(t2.loc[row, cols]) == list(full.loc[src, cols]), row
    other = [r for r in t.index if r not in spec_rows]
    assert t2.loc[other].equals(t.loc[other])  # nothing else moves
    assert set(t2.index) - set(t.index) <= {r for r in spec_rows if r not in t.index}


def test_v2_draws_are_per_row_on_v1s_streams(pdir):
    full = params.load(pdir)
    t = params.headline_table(full)
    t2, _ = params.apply_version(t, full, "v2")
    A, B = draw(t, n=60, seed=1), draw(t2, n=60, seed=1)
    for r in ("rc.k.magnet", "rc.share.gallium.jp", "rc.price.fx2025.jp"):
        assert np.array_equal(A[r], B[r]), r  # unmapped rows: v1's draws exactly
    x, y = "rc.stock.antimony.us", "rc.stock.backend.us"  # two rows mapped to one v2 row
    assert not np.array_equal(B[x], B[y])  # independent, not one shared draw
    assert np.array_equal(np.argsort(A[x], kind="stable"), np.argsort(B[x], kind="stable"))  # its own stream (v1's ranks)


def test_every_table_carries_the_version_label_and_note():
    sp = _spec(params.spec(), ["gallium"])
    res = dollar.run("H", central(_table(HAND)), sp)
    res.correction = "new"
    for v in ("v1", "v2"):
        out = dollar.tables([res], sp, STAMP, version=v)
        for name, text in out.items():
            if name.endswith((".csv", ".csv.gz")):
                rows = _rows(gzip.decompress(text).decode() if name.endswith(".gz") else text)
                assert rows[0][-5:] == ["version", "correction", "case_title", "label", "note"], name
                # D336/D337 (post hoc): the corrected set's label says so, before the D323 label
                assert all(r[-5:] == [v, "new", "H", dollar.POST_HOC_LABEL + params.LABEL, params.NOTE] for r in rows[1:]), name
                assert all(r[2] == "registered_old" for r in rows[1:]), name  # D327: the old rule's label
        assert set(pd.read_parquet(io.BytesIO(out["dollar_draws.parquet"]))["version"]) == {v}
    assert dollar.post_hoc("new") and not dollar.post_hoc("old") and dollar.POST_HOC_LABEL.startswith("POST HOC")
    assert "scenario estimates, bounded but not validated by backtest" == params.LABEL
    assert "largest known bias toward overstating short-run losses" in params.NOTE
    legacy = dollar.tables([res], sp, STAMP)
    assert "version" not in _rows(legacy["dollar_by_country.csv"])[0]


def test_dollar_step_is_a_registered_pipeline_step():
    s = (ROOT / "workflow" / "Snakefile").read_text()
    rule = s[s.index("rule retal_dollar:") :]
    rule = rule[: rule.index("\n\n\n")]
    assert "pipeline.retal.dollar --version {wildcards.version} --method kint registered_old " in rule
    assert '"--correction new old --draws 1000 --seed 1' in rule
    assert 'version="v1|v2"' in rule
    for v in ("v1", "v2"):
        assert f'"validation/results/retal/{v}/MANIFEST.csv"' in s[s.index("rule all:") : s.index("rule secret_scan:")]
    mk = (ROOT / "Makefile").read_text()
    assert "retal:" in mk and "validation/results/retal/v1/MANIFEST.csv validation/results/retal/v2/MANIFEST.csv" in mk
    with pytest.raises(SystemExit):  # only v1 and v2 exist
        dollar.main(["--version", "v3", "--draws", "1"])


def test_by_industry_gzip_is_deterministic_and_readable(tmp_path):
    sp = _spec(params.spec(), ["gallium"])
    res = dollar.run("H", central(_table(HAND)), sp)
    a = dollar.tables([res], sp, STAMP, version="v1")
    b = dollar.tables([res], sp, STAMP, version="v1")
    assert a[dollar.BY_INDUSTRY + ".gz"] == b[dollar.BY_INDUSTRY + ".gz"]  # mtime 0: the same bytes every time
    dollar.write(
        tmp_path, a, dict(retal_id="rt-test", param_version="x", code_hash="c"), dict(params_dir="p", draws=1, seed=1, route="A", cases=["H"], version="v1")
    )
    text = dollar.read_table(tmp_path, dollar.BY_INDUSTRY)
    assert text == gzip.decompress(a[dollar.BY_INDUSTRY + ".gz"]).decode() and _rows(text)[0][-2:] == ["label", "note"]
    legacy = dollar.tables([res], sp, STAMP)
    assert dollar.BY_INDUSTRY in legacy  # the unversioned format is unchanged
