"""Lane A1: the migrated policies (library/policies/) against their configs/toy.yaml texts, and the new policies' wiring.

Structure (fast): every migrated entry resolves to its config text's keys (realloc: none aside, D-RS-A1-01), its variant's flags
go to cfg_model, every file validates. Numbers (a small ensemble): the library path through the core equals the config path,
bit for bit, on the shared draw index's draws (the full gate, 10,000 draws: pipeline.restructure.a1_repro, D-RS-A1-02)."""

from __future__ import annotations

import numpy as np
import pytest
import yaml

from library import validate_file
from pipeline.restructure import a1_repro
from pipeline.restructure import policy_run as pr

CFG = yaml.safe_load((pr.ROOT / "configs/toy.yaml").read_text())


@pytest.fixture(scope="module")
def lib():
    return pr.library()


def resolved(block, name):
    from model.phase2 import specs

    allied, _, _ = specs(dict(CFG, phase2=CFG[block]))
    return allied[name]


def test_every_policy_file_validates(lib):
    from library import default_context

    ctx = default_context(extra_rows=tuple(pr.module_table().index))
    for i in lib.ids(kind="policy"):
        assert validate_file(lib.paths[i], ctx) == [], i


@pytest.mark.parametrize("entry", sorted(a1_repro.OLD))
def test_entry_is_its_config_text(lib, entry):
    blk, name, var = a1_repro.OLD[entry]
    mi = pr.inputs(lib.get(entry))
    want = {k: v for k, v in resolved(blk, name).items() if not (k == "realloc" and v == "none")}
    assert mi.c_A == want
    assert mi.cfg_model == (dict(CFG["variants"][var]) if var else {})
    assert lib.get(entry)["status"] == "example"


def test_new_policies_wiring(lib):
    el, ban = (pr.inputs(lib.get(i)) for i in ("pol_el_cxmt_huahong", "pol_immersion_sales_ban_all"))
    # servicing is never denied: every service:<lever> key the entry writes is 0, and the tool: keys are the only cuts
    for mi in (el, ban):
        assert all(v == 0 for k, v in mi.c_A.items() if k.startswith("service:"))
        assert not any(k in mi.c_A for k in ("US", "NL", "JP", "KR", "SG"))
    assert ban.c_A["tool:litho"] == 1 and el.c_A["tool:litho"] == "el.cxmt_huahong.tool_share"
    # D-RS-INT-03 / D-RS-INT-TAKEOVER: no takeover trigger or drawn takeover in either entry (no mixture); the entity listing
    # triggers no takeover; A1's Aishengna stub is gone (A3's library hosts resp_aishengna)
    assert "takeover_ban" not in ban.c_A and not ban.triggers and not el.triggers
    hbm = pr.inputs(lib.get("pol_el_cxmt_huahong_hbm"))
    assert {k: v for k, v in el.c_A.items() if k not in ("tool:litho", "tool:track", "tool:etch")} == hbm.c_A
    assert lib.get("pol_roadmap_nodes")["status"] == "stub" and "match_lithowar_aishengna" not in lib.ids()


def test_bridge_refuses_unmapped_timing(lib):
    e = dict(lib.get("match_s4281"), timing={"start": "scenario.cut_start_q", "ramp_q": 2})
    with pytest.raises(ValueError, match="timing.ramp_q"):
        pr.inputs(e)


@pytest.mark.slow
def test_library_path_reproduces_config_path_bit_for_bit(tmp_path, lib):
    import draws
    from model.batch import values_batch
    from model.core import sample, sampling_args

    cfg, table, grid = a1_repro.setup()
    n = 20
    ids = ["match_s4281", "match_exec_partial", "match_ndaa6040", "text_hr8170_lapse"]
    old = {k: v for k, v in a1_repro.OLD.items() if k in ids}
    path = draws.build(tmp_path, draws.load_cfg(), draws.load_table(draws.load_cfg()), seeds=(1,), n=n, modules={pr.MODULE: pr.module_table()})
    _, P_new = draws.batch_values(path, table, module=pr.MODULE, seeds=[1])
    params, X = sample(table, n, 1, *sampling_args(cfg))
    P_old = values_batch(table, params, X)
    saved = a1_repro.OLD
    try:
        a1_repro.OLD = old
        o = a1_repro.run(a1_repro.old_jobs(cfg), P_old, grid, n)
    finally:
        a1_repro.OLD = saved
    nw = a1_repro.run(a1_repro.new_jobs(cfg, ids), P_new, grid, n)
    assert set(o) == set(nw) and len(o) == len(ids) * 2 * 9
    for k in o:
        assert np.array_equal(o[k], nw[k], equal_nan=True), k
