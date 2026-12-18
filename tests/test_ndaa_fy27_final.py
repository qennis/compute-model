"""Lane FINAL237 (D-RS-FINAL237-01): ndaa_fy27_final, every FY27 NDAA provision together at its central state, as one library policy.

Pins: its c_A and cfg_model are the union of its parts' (no key lost, no conflicting duplicate); no old RASA / CSA / OVERWATCH measure;
the only smuggled-stream keys are csa_ndaa10301's; one sunset key, false, so nothing lapses before (or after) 2031; the out_of_scope
parts are inert and add nothing; the old entries are byte-unchanged; the grid plans it alone and with retal_tc, and the export options
take it while HEADLINE and EXPORT_COMBOS stay as they are."""

from __future__ import annotations

import datetime as dt
import hashlib

import pytest
import yaml

from pipeline.restructure import policy_run as pr

CFG = yaml.safe_load((pr.ROOT / "configs/toy.yaml").read_text())
PKG = "ndaa_fy27_final"
PARTS = ("match_ndaa10323", "overwatch_ndaa10321", "remote_ndaa10321e", "csa_ndaa10301")  # central states, in scope
OUT = ("enf_ndaa10322", "blade_ndaa10311")  # out_of_scope: no channel
Q_DAYS = 91.3125
Q0 = dt.date(2027, 1, 1)
# sha256 of the old entries at integration 51089fc7 (history: never edited)
OLD_SHA = {
    "text_sa6691": "bcf3ea4cbcd0869d7867432440811f2576521fc439a1309f9d26e39788c3a503",
    "match_ndaa6040": "770b4a64b9119da00d6d75867cc28ed776765390b179284b2ccf5a06262b1107",
    "match_ndaa6040_text": "da9c0e43b794532469945a29801573f9c2f88ec1dac21308234424b98e75daa1",
    "match_ndaa6040_text_measures": "7a813867b033403bfce93469a95bb5ffdd95250bca8f860249d73133cd93f1f6",
    "match_ndaa6040_all_measures": "a286cf8aef4f2c20731c41d74888d36c7c0d99b71914b9d3c5771b919f91a17a",
    "match_measures_all": "73fd266f5261a0b49a7d4ce5b1f93e44159304f16841a724f3a660ce9f4d5acb",
    "match_rasa": "7d6e948ca69f955a0954fc0389771a1856117314a2ddf577ff1b0a411ad768f8",
    "match_s4281": "ec3d6261675ab33937f4b6234a9f3e6a139eca458ff4cb49e2dde98d0fd9dd11",
    "match_fold": "2c76aa6e3ce23c2a6ae6c545ccf2bf671a5203a840f8221f4c165c485d4f3e90",
    "text_s4281": "d23046baaa2478600d807276ace312958b28cdf488ff50c1c5a5a890f21f0bb2",
}


@pytest.fixture(scope="module")
def lib():
    return pr.library()


def mi(lib, i):
    return pr.inputs(lib.get(i))


def test_entry_is_an_example_policy_with_the_final_label(lib):
    e = lib.get(PKG)
    assert (e["kind"], e["status"], e["label"]) == ("policy", "example", "FY27 NDAA (final text)")
    assert e["base"] == "match_ndaa10323"
    assert "D-RS-FINAL237-01" in e["sources"]
    for bad in ("6040", "S.4281", "S. 4281", "SA 6691"):
        assert bad not in e["label"]


def test_c_A_is_the_union_of_the_parts(lib):
    """Every part's key is in the package with the part's value; two parts writing one key agree; the package adds no key."""
    union: dict = {}
    for p in PARTS:
        for k, v in mi(lib, p).c_A.items():
            assert k not in union or union[k] == v, f"{p}: {k} = {v!r} conflicts with {union[k]!r}"
            union[k] = v
    # the one documented exception (D-RS-FIX237-05): the package's smuggled reach is the package row (CSA + the Sec. 10322(a)
    # penalty), in place of csa_ndaa10301's own row, on the same key (one smuggling key, not a second)
    assert union["reach:CHIPS_smuggled"] == "nonfab.smuggled.reach.csa10301"
    union["reach:CHIPS_smuggled"] = "nonfab.smuggled.reach.ndaa_fy27_pkg"
    assert mi(lib, PKG).c_A == union


def test_cfg_model_is_the_union_of_the_parts(lib):
    union: dict = {}
    for p in PARTS:
        for k, v in mi(lib, p).cfg_model.items():
            assert k not in union or union[k] == v, f"{p}: {k} = {v!r} conflicts with {union[k]!r}"
            union[k] = v
    m = mi(lib, PKG)
    assert m.cfg_model == union
    assert m.cfg_model["licensed_cap_rise"] == "none"  # 1758A(b)(4)(D): the 50% cap is statute
    assert (m.timing, m.leakage, m.triggers) == ({}, {}, [])


def test_the_three_chip_streams_each_once(lib):
    a = mi(lib, PKG).c_A
    for stream, part in (("licensed", "overwatch_ndaa10321"), ("rented", "remote_ndaa10321e"), ("smuggled", "csa_ndaa10301")):
        keys = {k: v for k, v in a.items() if k.endswith(f"CHIPS_{stream}")}
        own = {k: v for k, v in mi(lib, part).c_A.items() if k.endswith(f"CHIPS_{stream}")}
        if stream == "smuggled":  # D-RS-FIX237-05: the package row on the CSA's key
            own["reach:CHIPS_smuggled"] = "nonfab.smuggled.reach.ndaa_fy27_pkg"
        assert keys == own and len(keys) == 3
    assert a["reach:CHIPS_smuggled"] == "nonfab.smuggled.reach.ndaa_fy27_pkg"
    assert mi(lib, "csa_ndaa10301").c_A["reach:CHIPS_smuggled"] == "nonfab.smuggled.reach.csa10301"  # standalone CSA unchanged
    assert a["reach:CHIPS_licensed"] == "nonfab.licensed.reach.NDAA10321"
    assert a["reach:CHIPS_rented"] == "nonfab.rented.reach.NDAA10321e"


def test_no_old_measures(lib):
    """No model.measures anywhere in the package or its bases (china.with_measures setdefaults a measure's keys: an inherited CSA would
    add keys beside csa_ndaa10301's), the config's default is [], and with_measures leaves the package's c_A as it is."""
    from model.china import with_measures

    chain, i = [], PKG
    while i:
        chain.append(i)
        assert "measures" not in (lib.raw[i].get("model_flags") or {}), i
        i = lib.raw[i].get("base")
    assert chain == [PKG, "match_ndaa10323", "match_s4281"]
    m = mi(lib, PKG)
    assert "measures" not in m.cfg_model and CFG["model"]["measures"] == []
    assert with_measures(dict(m.c_A), {**CFG, "model": {**CFG["model"], **m.cfg_model}}) == m.c_A
    old_rows = {v for n in ("RASA", "CSA", "OVERWATCH") for v in CFG["measures"][n].values() if isinstance(v, str)}
    assert old_rows and not old_rows & {v for v in m.c_A.values() if isinstance(v, str)}  # no old measure's reach / lag row


def test_no_sunset_lapse_before_2031(lib):
    """One sunset key governs every lever (core.cut_window, bchina, bwest): false, so no lever lapses. Sec. 10323(j) would end MATCH five
    years after enactment (after 2031 in every enactment state), (j)(2) keeps the regulations; 1758A and the CSA have no sunset."""
    import grid.build as gb
    from model.core import cut_window

    a = mi(lib, PKG).c_A
    assert a["sunset"] is False and gb.sunset_of(CFG, a) is False
    assert all(mi(lib, p).c_A["sunset"] is False for p in PARTS)

    class G:
        n = 999
        steps = staticmethod(lambda q: int(q))
        cut_step = staticmethod(lambda p: 2)  # 2027Q3

    cfg = {**CFG, "model": {**CFG["model"], "sunset": True}}  # even a config that lapses texts by default
    assert cut_window(G, {"scenario.sunset_q": 17}, cfg, a["sunset"])[1] == G.n
    assert cut_window(G, {"scenario.sunset_q": 17}, cfg, True)[1] == 2 + 17  # the key is what decides (not vacuous)
    mt = pr.module_table()
    for k in ("value_low", "value_central", "value_high"):
        q = float(mt.loc["ndaa10323.enact_q", k]) + float(mt.loc["ndaa10323.sunset_q", "value_central"])
        assert Q0 + dt.timedelta(days=round(q * Q_DAYS)) > dt.date(2031, 6, 30)


@pytest.mark.parametrize("entry", OUT)
def test_out_of_scope_parts_inert(lib, entry):
    e, m = lib.get(entry), mi(lib, entry)
    assert e["status"] == "out_of_scope"
    assert (m.c_A, m.c_Z, m.west_econ, m.cfg_model, m.triggers) == ({}, {}, {}, {}, [])
    assert entry in str(lib.raw[PKG].get("note")) and entry not in lib.raw[PKG].get("sources", [])


@pytest.mark.parametrize("entry", sorted(OLD_SHA))
def test_old_entries_unchanged(entry):
    p = pr.ROOT / "library/policies" / f"{entry}.yaml"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == OLD_SHA[entry]


def test_plan_builds_the_package_alone_and_paired_and_exports_name_it(lib):
    import grid.build as gb

    cfg = pr.lead_cfg()
    assert gb.trigger_retal(lib, PKG) == "retal_tc"
    P = gb.plan(lib, cfg)
    combos = {c["combo"]: c for c in P["core"]}
    assert combos[PKG]["retal"] == "R0" and combos[PKG]["c_A"] == mi(lib, PKG).c_A
    assert combos[f"{PKG}+retal_tc"]["retal"] == "retal_tc" and combos[f"{PKG}+retal_tc"]["sunset"] is False
    assert gb.HEADLINE == ("match_s4281", "retal_tc")
    assert gb.EXPORT_COMBOS == ("match_s4281+retal_tc", "match_ndaa6040+retal_tc", "match_measures_all+retal_tc")
    assert gb.export_combo_list(f"{PKG}+retal_tc") == ("match_s4281+retal_tc", f"{PKG}+retal_tc")
    pairs = gb.export_realloc_pairs(f"{PKG}+retal_tc", lib)
    assert pairs == ((PKG, "retal_tc"),)
    extra = {c["combo"] for c in gb.plan(lib, cfg, extra_realloc=pairs)["core"]} - set(combos)
    assert extra and all(x.startswith(f"{PKG}+retal_tc+realloc_") for x in extra)


def test_retaliation_states_do_not_key_off_the_package(lib):
    """G9: no policy carries triggers and the v2 dollar states are standalone, so the package needs no retaliation row."""
    import grid.build as gb

    assert not any(lib.get(i).get("triggers") for i in lib.ids(kind="policy"))
    v2 = gb.plan(lib, pr.lead_cfg())["v2"]
    assert v2 and all("+" not in c["combo"] and lib.get(c["entry"])["kind"] == "retaliation" for c in v2)


def test_package_smuggled_row_is_the_old_split_and_never_below_the_csa():
    """D-RS-FIX237-05: 0 | 0.25 | 0.5 (CSA 0 | 0.2 | 0.5 plus the Sec. 10322(a) penalty, the old CSA row's split), drawn at the CSA
    row's quantile, so the package removes at least the standalone CSA's share in every draw."""
    import numpy as np
    import yaml as _y
    from pathlib import Path
    from model import core

    ROOT = Path(__file__).resolve().parents[1]
    t = core.load_params([ROOT / "params", ROOT / "params_resp"])
    r3 = lambda n: tuple(float(t.loc[n, k]) for k in ("value_low", "value_central", "value_high"))
    assert r3("nonfab.smuggled.reach.ndaa_fy27_pkg") == (0, 0.25, 0.5) == r3("nonfab.smuggled.reach.NDAA")
    assert r3("nonfab.smuggled.reach.csa10301") == (0, 0.2, 0.5)
    cfg = _y.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    assert core.tied_rows(cfg)["nonfab.smuggled.reach.ndaa_fy27_pkg"] == "nonfab.smuggled.reach.csa10301"
    names, X = core.sample(t, 400, 3, *core.sampling_args(cfg))
    a, b = X[:, names.index("nonfab.smuggled.reach.ndaa_fy27_pkg")], X[:, names.index("nonfab.smuggled.reach.csa10301")]
    assert (np.argsort(a) == np.argsort(b)).all() and a.mean() > b.mean()  # one quantile; more removed on average


# --- ADD237 (D-RS-ADD237-*) ---------------------------------------------------------------------------------------------------------


def test_overwatch_standalone_is_zero_at_central(lib):
    """1758A(a)-(d): the baseline already carries BIS's January 2026 rule, so OVERWATCH's licensed-stream reach is 0 at the central:
    at the central values the entry leaves China's capacity where the baseline has it."""
    import numpy as np

    import grid.build as gb
    from model import china, core

    cfg, table, grid, _ = gb.setup()
    m = mi(lib, "overwatch_ndaa10321")
    assert float(table.loc["nonfab.licensed.reach.NDAA10321", "value_central"]) == 0
    c = dict(cfg, model={**cfg["model"], **m.cfg_model})
    p = core.values(table)
    base = china.simulate(p, c, grid)
    s = china.simulate(p, c, grid, dict(m.c_A), base=base)
    assert np.array_equal(np.asarray(s["C"]), np.asarray(base["C"]))


def _grid_q16(combos):
    import csv

    f = pr.ROOT / "grid" / "GRID.csv"
    if not f.exists():
        pytest.skip("grid/GRID.csv not built on this machine")
    want = set(combos)
    got = {}
    with f.open() as fh:
        for r in csv.DictReader(fh):
            if (
                r["combo"] in want
                and r["side"] == "china"
                and r["axis"] == "compute_pct"
                and r["level"] == "diff"
                and r["line"] == "installed_pct"
                and r["horizon"] == "q16"
            ):
                got[r["combo"]] = r
    missing = sorted(want - {k for k, r in got.items() if r["status"] != "not_built" and r["p50"] not in ("", "nan")})
    if missing:
        pytest.skip(f"grid cells not built for {missing} (the lead rebuilds the package and its parts; D-RS-ADD237-07 moved them)")
    return {k: float(r["p50"]) for k, r in got.items()}


def test_package_q16_central_within_its_parts_band():
    """China's installed compute (q16, % difference from baseline, central): the package's cell lies between its largest part's and
    the sum of its parts' (standalone cells) plus the smuggled channel's excess, half the CSA part's cell (D-PILZ-MERGE-INTEG-09,
    validation/pilz/merge_integ/Q16_ADDITIVITY.csv). The excess has two terms, both on the smuggled stream: the package's own reach row
    (nonfab.smuggled.reach.ndaa_fy27_pkg 0.25 at the central against the CSA part's 0.2: Sec. 10322(a)'s penalty, not a part; about a
    quarter of the CSA cell) and the CSA x Sec. 10323 complementarity through the demand response (paired median 0.56 pp, a fifth of the
    CSA cell's 2.79). The 10% slack covers the interactions elsewhere and that a sum of medians is not the median of the sum (21.88
    against 22.81 on grid-20261218-4b99f683)."""
    v = _grid_q16((PKG, *PARTS))
    parts = [abs(v[p]) for p in PARTS]
    pkg = abs(v[PKG])
    assert max(parts) * 0.9 - 0.05 <= pkg <= sum(parts) * 1.1 + 0.05 + 0.5 * abs(v["csa_ndaa10301"]), (v, PKG)


def _q16_paired(combos, extra, seed=1, n=1000):
    """China's installed-compute cut at the draw's cut quarter + 16 (100 (1 - shocked / baseline), the grid's compute_pct cell on
    one seed), per draw, for each (name, cfg_model, c_A), on the same draws; model settings `extra` on top of the defaults."""
    import numpy as np

    import grid.build as gb
    from model import bseries

    cfg0, table, grid, _ = gb.setup()
    pr.set_cut_high(table)
    P = gb.batch_P(table, cfg0, seed, n)
    qs, out = grid.quarter_steps, {}
    for k, cm, cA in combos:
        cfg = dict(cfg0, model={**cfg0["model"], **cm, **extra})
        Pd = bseries.derived(P, cfg)
        cut = bseries.cut_steps(Pd, grid) // grid.spq
        base = bseries._china(Pd, cfg, grid, None, None)
        run = bseries._china(Pd, cfg, grid, dict(cA), base)
        zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
        out[k] = 100 * (1 - (zs / z0)[np.arange(n), cut + 16])
    return out


def _q16_combos(lib):
    """The parts, and the package with the CSA part's smuggled reach row (so it holds exactly its parts' channels)."""
    pkg, csa = mi(lib, PKG), mi(lib, "csa_ndaa10301")
    cA = {**pkg.c_A, "reach:CHIPS_smuggled": csa.c_A["reach:CHIPS_smuggled"]}
    return [("pkg", dict(pkg.cfg_model), cA)] + [(p, dict(mi(lib, p).cfg_model), dict(mi(lib, p).c_A)) for p in PARTS]


def test_package_q16_additive_without_the_demand_response(lib):
    """D-PILZ-MERGE-INTEG-09: the package (at the CSA part's reach row) against the sum of its parts, paired per draw. With the demand
    response off the parts are additive (median excess under 0.25 pp; 10,000 draws: 0.03 pp). With it on (the default) the package is
    super-additive, the CSA x Sec. 10323 complementarity (the smuggled chips the response would add back after Sec. 10323's domestic cut,
    which the CSA cuts; 10,000 draws: 0.56 pp, 5th-95th 0.06-2.56), and below the CSA part's own cut."""
    import numpy as np

    combos = _q16_combos(lib)
    off = _q16_paired(combos, {"demand_response": "off"})
    ex_off = off["pkg"] - sum(off[p] for p in PARTS)
    assert abs(float(np.median(ex_off))) < 0.25, float(np.median(ex_off))
    on = _q16_paired(combos, {})
    ex_on = on["pkg"] - sum(on[p] for p in PARTS)
    assert 0 < float(np.median(ex_on)) < float(np.median(on["csa_ndaa10301"])), (float(np.median(ex_on)), float(np.median(on["csa_ndaa10301"])))
