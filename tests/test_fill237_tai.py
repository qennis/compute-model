"""retal_tai (D-RS-FILL237-02): the TAI months text as a library retaliation, key for key, and its grid cell with the package."""

import yaml

from grid import build as gb


def _lib():
    return gb.setup()


def test_retal_tai_is_the_config_tai_text():
    cfg, _, _, lib = _lib()
    text = dict(yaml.safe_load(open("configs/toy.yaml"))["phase6"]["retaliation"]["TAI"])
    text.pop("label")
    assert dict(gb._mi(lib, "retal_tai").c_Z) == text
    assert cfg["phase6"]["retaliation"]["TAI"]["case"] == "TAI"


def test_grid_plan_has_the_package_with_retal_tai_once():
    cfg, _, _, lib = _lib()
    P = gb.plan(lib, cfg)
    core = [c for c in P["core"] if c["policy"] == "ndaa_fy27_final" and c["retal"] == "retal_tai"]
    assert len(core) == 1 and core[0]["responses"] == []
    assert "retal_tai" in {r["retal"] for r in P["retal"]}


def test_the_rest_of_the_plan_is_unchanged_but_for_the_new_states():
    cfg, _, _, lib = _lib()
    P = gb.plan(lib, cfg)
    new = {c["combo"] for c in P["core"] if c["retal"] == "retal_tai" or c["policy"] == "match_ndaa10323_fold_h200"}
    assert new == {"ndaa_fy27_final+retal_tai", "match_ndaa10323_fold_h200", "match_ndaa10323_fold_h200+retal_tcf"}
