"""BUG-04 (audit 2026-12-08; D-RS-AUD-01): every named variant in configs/toy.yaml has the parameter rows its settings read, so none crashes on the tables as they are
(the five variants that did, west_fcc_draft, gallium_split, west_v4_optics_tc, west_v4_yttrium_tc and west_v4_all, were removed)."""

from pathlib import Path

import yaml

from model.core import SPLIT_SHARES, _tc_groups, apply_overrides, load_params, v4_channels, v4_inputs, v4_spec, v4_twin_set
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]


def test_every_named_variant_has_its_rows():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    rows = set(apply_overrides(load_params(str(ROOT / cfg["params_dir"])), cfg.get("overrides")).index)
    missing = {}
    for name in ["default", *cfg["variants"]]:
        c = variant_cfg(cfg, name)
        groups = [r for ch in v4_channels(c) for r in ((v4_spec(c)[ch] or {}).get("tc_depth_groups") or {}) if r not in _tc_groups(c)]
        need = [t for _, t in v4_twin_set(c)] + groups + [f"west.{j}.china_share" for j in v4_inputs(c)]
        need += [f"west.{j}.{r}" for j, key in SPLIT_SHARES.items() if c["model"].get(key, "joint") == "split" for r in ("exposure", "origin_share")]
        if lack := [r for r in need if r not in rows]:
            missing[name] = lack
    assert not missing, f"named variants that read rows the parameter tables lack: {missing}"
