"""D-RS-QX-01d: --export-realloc adds a pair's realloc combos to an export run's plan; without it the plan is unchanged."""

import pytest

from grid import build


@pytest.fixture(scope="module")
def setup():
    cfg, _t, _g, lib = build.setup()
    return cfg, lib


def test_plan_unchanged_without_option(setup):
    cfg, lib = setup
    a = [c["combo"] for c in build.plan(lib, cfg)["core"]]
    b = [c["combo"] for c in build.plan(lib, cfg, ())["core"]]
    assert a == b


def test_adds_only_the_pair_realloc_combos(setup):
    cfg, lib = setup
    base = build.plan(lib, cfg)["core"]
    ext = build.plan(lib, cfg, build.export_realloc_pairs("match_ndaa6040+retal_tc", lib))["core"]
    assert [c["combo"] for c in ext[: len(base)]] == [c["combo"] for c in base]
    assert [c["cfg_model"] for c in ext[: len(base)]] == [c["cfg_model"] for c in base]
    added = {c["combo"]: c for c in ext[len(base) :]}
    assert set(added) == {f"match_ndaa6040+retal_tc+realloc_{s}" for s in ("none", "floor", "mix", "full")}
    for s in ("floor", "mix", "full"):  # the response reaches c_A, where model/china.realloc_policy reads it
        assert added[f"match_ndaa6040+retal_tc+realloc_{s}"]["c_A"].get("realloc") == s


def test_headline_realloc_combo_matches_plan_construction(setup):
    cfg, lib = setup
    ext = {c["combo"]: c for c in build.plan(lib, cfg, (("match_ndaa6040", "retal_tc"),))["core"]}
    base = {c["combo"]: c for c in build.plan(lib, cfg)["core"]}
    k = "match_s4281+retal_tc+realloc_floor"
    assert ext[k]["c_A"] == base[k]["c_A"] and ext[k]["cfg_model"] == base[k]["cfg_model"]


def test_bad_pair_rejected(setup):
    _cfg, lib = setup
    with pytest.raises(SystemExit):
        build.export_realloc_pairs("match_ndaa6040", lib)
    with pytest.raises(SystemExit):
        build.export_realloc_pairs("no_such_policy+retal_tc", lib)
