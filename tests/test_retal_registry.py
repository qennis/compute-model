"""The dollar step's registry (S4 design A): the spec files are the hashed copies, every id the spec names exists, every row of the
retaliation params is read by some case or listed in spec/unread.csv (and none is both), no SENSITIVITY ONLY row reaches the
headline, and the .loo twins (and the three US telecom rows) are drawn tied to their rows.

The params are params_retal/ once the rows are registered, else the development directory named by $MATCH_RETAL_PARAMS
(pipeline.retal.devparams); the tests skip when neither exists."""

import fnmatch
import hashlib
from pathlib import Path

import numpy as np
import pytest

from pipeline.retal import dollar, params
from pipeline.retal.draws import TELECOM, draw, ties

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "concordance.csv": "evidence/provenance/hillclimb/rederive/RT10c/build/in/concordance.csv",
    "naics_to_bea_2017.csv": "evidence/provenance/hillclimb/rederive/RT10c/build/in/naics_to_bea_2017.csv",
    "industries_BEA2017_detail.csv": "evidence/provenance/hillclimb/rederive/RT10c/build/in/industries_BEA2017_detail.csv",
    "case_named_industries.csv": "evidence/provenance/hillclimb/rederive/S3/case_named_industries.csv",
}


@pytest.fixture(scope="module")
def pdir():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params: neither params_retal/ nor $MATCH_RETAL_PARAMS")
    return d


@pytest.fixture(scope="module")
def table(pdir):
    return params.load(pdir)


@pytest.fixture(scope="module")
def reads(table):
    sp = params.spec()
    P = draw(params.headline_table(table), n=8, seed=1)
    out = set()
    for case in list(sp.cases["cases"]) + list(sp.cases.get("extra_cases", {})):  # D325: TAI-dc reads the rc.dc.share rows
        out |= dollar.run(case, P, sp, dollar.Opts(chunk=8)).read
    if any(k.startswith("rc.pline.") for k in P.centrals):  # D336, D337 (post hoc): the corrected set reads their rows
        for corr in ("new", "new-pline_rule"):
            for case in list(sp.cases["cases"]) + list(sp.cases.get("extra_cases", {})):
                out |= dollar.run(case, P, sp, dollar.Opts(chunk=8, **dollar.CORRECTIONS[corr])).read
    if "rc.kint.tau" in P:  # kint reads its threshold row
        out |= dollar.run("TCB", P, sp, dollar.Opts(chunk=8, method="kint")).read
    return out


def test_spec_hashes():
    h = params.check_spec()
    assert h["case_named_industries.csv"] == params.CASE_NAMED_SHA
    for name, src in SOURCES.items():
        p = ROOT / src
        if p.exists():
            assert hashlib.sha256(p.read_bytes()).hexdigest() == h[name], f"spec/{name} is not a byte copy of {src}"


def test_sens_view_is_never_the_headline():
    import csv

    rows = list(csv.DictReader(open(params.SPEC / "industry_shares_sens.csv", encoding="utf-8")))
    assert rows and all(r["view"] in ("chained_doe", "first_user") or r["variant"] == "alt_eu" for r in rows)
    src = Path(dollar.__file__).read_text()
    assert "industry_shares_sens" not in src


def test_ids_exist(table):
    sp = params.spec()
    names = set(table.index)
    for ins in sp.cases["instruments"].values():
        assert ins["depth_row"] in names, ins
    for cs in sp.cases["cases"].values():
        if isinstance(cs.get("cascade"), str):
            assert cs["cascade"] in names
    for f, t in sp.cases["toolmakers"].items():
        assert {t["vago"], f"rc.tool.{f}.revenue", f"rc.tool.{f}.stock_weeks"} <= names
    for i, row in sp.inputs.iterrows():
        if row["class"] in ("firm",) or i == "turbine":
            continue
        assert {f"rc.k.{i}", f"rc.clock.reroute_q.{i}", f"rc.clock.sub_full_q.{i}", f"rc.clock.sub_delay.{i}"} <= names, i
    for i in sp.cases["tai_inputs"]:
        assert i in sp.inputs.index, i


def test_every_row_read_or_unread(table, reads):
    pats = list(params.spec().unread.pattern)
    listed = lambda name: any(fnmatch.fnmatchcase(name, p) for p in pats)
    missing = sorted(n for n in table.index if n not in reads and not listed(n))
    assert not missing, f"{len(missing)} rows neither read nor in spec/unread.csv: {missing[:20]}"
    both = sorted(n for n in reads if listed(n))
    assert not both, f"rows read but listed as unread: {both[:20]}"
    dead = [p for p in pats if not any(fnmatch.fnmatchcase(n, p) for n in table.index)]
    assert not dead, f"unread.csv patterns that match no row: {dead}"


def test_no_sensitivity_only_row_in_the_headline(table, reads):
    head = params.headline_table(table)
    assert not head.note.str.startswith(params.SENS).any()
    sens = set(table.index[table.note.str.startswith(params.SENS)])
    assert sens, "the basket rows and Japan's yttria rerouting carry SENSITIVITY ONLY"
    assert not (sens & reads)


def test_loo_twins_and_telecom_rows_are_tied(table):
    t = params.headline_table(table)
    P = draw(t, n=200, seed=1)
    tied = ties(t)
    assert any(".loo_rb" in k for k in tied)
    for row, anchor in tied.items():
        if P.ranged(row) and P.ranged(anchor):
            assert np.array_equal(np.argsort(P[row], kind="stable"), np.argsort(P[anchor], kind="stable")), row
    if all(x in t.index for x in TELECOM):  # one judgement: the three rows move together (comonotone)
        ranks = [np.argsort(P[x], kind="stable") for x in TELECOM]
        assert np.array_equal(ranks[0], ranks[1]) and np.array_equal(ranks[0], ranks[2])
