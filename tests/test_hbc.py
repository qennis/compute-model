"""Block HBC (block PRT's mechanism finding 1): model.hbm_beta. none (default): the HBM groups' kappa does not read
the logic litho group's shortfall (beta x down = 0 for the groups of chain hbm), so their <group>.beta rows are unread. logic (variant
hbm_beta_logic, the rule before; also a config without the key): every group's capacity is raw / (kappa0 (1 + beta x down)). Checks:
the registration; identity under the variant and with no key (the five rows read, outputs equal bit for bit); under none the HBM
groups' capacity is independent of the logic shortfall and of their beta rows, the logic groups still read theirs; the batch paths
equal the per-draw code and the kernel the numpy path, under both rules. Also PRT's finding 4: core.ramp with the end at or before
the start is a step to the end value at the start (the line's limit), in the scalar and both per-draw twins."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, bseries, bwest, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, ramp, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg

HBM = ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")
ROWS = [f"{g}.beta" for g in HBM]


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(table, cfg, n, seed):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _none(*_):
    return 0.0


def test_flag_variant_sets_chain_and_unread():
    cfg, table, _ = _setup()
    assert cfg["model"]["hbm_beta"] == "none"
    assert cfg["variants"]["hbm_beta_logic"] == {"hbm_beta": "logic"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "hbm_beta_logic" in plan["robustness_rule"]["specs"] and "hbm_beta_logic" in cfg["phase6"]["specs"]
    assert "hbm_beta" in sides.CHINA_ONLY and "hbm_beta" in sides.verified()[1]  # read by the China block only
    from pipeline.reports import decision_brief as DB

    assert "the rule before block HBC" in DB.BESIDE_SPECS["hbm_beta_logic"]
    chain = cfg["phase8b"]["chain"]
    # v3 (D-HC-61, D-HC-62): two steps after block HBC's, on the rented run-off's rule before (chain8b_hbc) and then its own (chain8b_v3:
    # the default with D-HC-66's v4 West channels at their rule before); then D-HC-66's two steps on the default
    assert chain[-6] == {"step": "HBC hbm beta", "variant": "chain8b_hbc", "changes": ["HBC hbm beta"]}
    assert [st["step"] for st in chain[-5:-3]] == ["v3 allies values", "v3 rented runoff"] and chain[-1]["variant"] == "default"
    assert [st["step"] for st in chain[-3:-1]] == ["v4 west channels", "v4 power values"]  # D-HC-66 / D-HC-67's two steps after v3's
    assert chain[-7] == {"step": "FX16 response cap", "variant": "chain8b_fx16", "changes": ["FX16 response cap"]}
    assert cfg["variants"]["chain8b_fx16"] == {
        "dom_n0": "none",
        "dom_n0_tied": False,
        "dom_tool_parts": "none",
        "stock0_basis": "output",
        "nonfab_unit": "x_unit",
        "west_perf": "fleet",
        "west_reroute": "instant",
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
        "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
        "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    assert cfg["variants"]["chain8b_hbc"] == {
        "dom_n0": "none",
        "dom_n0_tied": False,
        "dom_tool_parts": "none",
        "stock0_basis": "output",
        "nonfab_unit": "x_unit",
        "west_perf": "fleet",
        "west_reroute": "instant",
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
        "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
        "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    for st in chain[:-6]:  # the rule before in every earlier step
        assert variant_cfg(cfg, st["variant"])["model"]["hbm_beta"] == "logic", st["step"]
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["HBC hbm beta"] == []
    devs = yaml.safe_load(open("analysis_plan/deviations.yaml"))["deviations"]
    d = next(x for x in devs if x["id"] == "D280")
    assert "hbm_beta_logic" in d["flag_or_variant"] and d["status_now"] == "default"
    assert "hbm_beta_logic,superseded on judgement,D280" in open("validation/robustness/spec_classes.csv").read()
    u, ul = unread_rows(cfg, table.index), unread_rows(variant_cfg(cfg, "hbm_beta_logic"), table.index)
    assert all(r in u for r in ROWS) and not any(r in ul for r in ROWS)
    assert not any(f"{g}.beta" in u for g in ("litho", "etch", "track"))  # the logic groups read theirs
    assert not any(r in unread_rows({"model": {}, "china": cfg["china"]}, table.index) for r in ROWS)  # no key: logic
    for name, gc in cfg["china"]["groups"].items():
        assert china.hbm_beta_read(cfg["model"], gc) == (gc["chain"] != "hbm"), name
        assert china.hbm_beta_read({}, gc) and china.hbm_beta_read(variant_cfg(cfg, "hbm_beta_logic")["model"], gc)
    for r in ROWS:  # the register no longer misnames the row
        assert "substitution exponent" not in table.loc[r, "note"] and "hbm_beta" in table.loc[r, "note"]


def test_the_variant_and_no_key_are_the_rule_before():
    """Identity: hbm_beta_logic and a config without the key give the same outputs bit for bit, and both read the HBM beta rows
    (moving them changes a cut's output); under none the rows are not read."""
    cfg, table, grid = _setup()
    p = values(table)
    q = dict(p, **{r: 1.3 for r in ROWS})
    nokey = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "hbm_beta"})
    S = phase2.specs(cfg)[0]["M-mix"]  # at the centrals the HBM chain binds under the mixed cut, not the full one
    run = lambda c, x: (lambda b: (b, china.simulate(x, c, grid, S, base=b)))(china.simulate(x, c, grid))  # noqa: E731
    (b0, s0), (b1, s1) = run(variant_cfg(cfg, "hbm_beta_logic"), p), run(nokey, p)
    for k in ("C", "N_Z", "made", "H"):
        assert np.array_equal(b0[k], b1[k]) and np.array_equal(s0[k], s1[k]), k
    _, s2 = run(nokey, q)
    assert not np.array_equal(s0["made"], s2["made"])  # the rule before reads the rows
    (n0, t0), (n1, t1) = run(cfg, p), run(cfg, q)
    for k in ("C", "N_Z", "made", "H"):
        assert np.array_equal(n0[k], n1[k]) and np.array_equal(t0[k], t1[k]), k  # under none it does not


def test_hbm_capacity_independent_of_the_logic_shortfall():
    """china._chain_output under none: the HBM groups' capacity is raw / kappa0 whatever the logic litho group's shortfall; the logic
    process groups' capacity still falls with it. Under logic the HBM groups' falls too."""
    cfg, table, grid = _setup()
    p = values(table)
    lg = cfg["china"]["litho_group"]
    t = 4
    for rule in ("none", "logic"):
        groups = china._groups(p, _with(cfg, hbm_beta=rule), grid, _none)
        N = {g: {"W": float(gs["n0"]), "D": 1.0} for g, gs in groups.items()}
        caps, downs = [], []
        for d in (0.0, 0.3, 0.7):
            U = {g: dict(n) for g, n in N.items()}
            U[lg] = {"W": N[lg]["W"] * (1 - d), "D": N[lg]["D"] * (1 - d)}
            cap, _, _, _, down = china._chain_output(p, groups, U, N, lg, t)
            caps.append(cap)
            downs.append(down)
        assert downs[0] == 0.0 and 0 < downs[1] < downs[2]
        for g in HBM:
            gs = groups[g]
            if rule == "none":
                assert gs["beta"] == 0.0
                assert caps[0][g] == caps[1][g] == caps[2][g] == china._raw(gs, N[g], t) / gs["kappa0"], g
            else:
                assert gs["beta"] == p[f"{g}.beta"] > 0
                assert caps[0][g] > caps[1][g] > caps[2][g], g
        for g in ("etch", "track"):
            assert groups[g]["beta"] == p[f"{g}.beta"] and caps[0][g] > caps[1][g] > caps[2][g], (rule, g)


@pytest.mark.parametrize("variant", [None, "hbm_beta_logic"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, variant) if variant else cfg
    P = _P(table, c, 4, 911)
    pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
    bo, _ = bseries.series(P, c, grid, pairs)
    for i in range(4):
        o, _ = phase2.series(batch.draw(P, i), c, grid, pairs)
        for key, row in o.items():
            for k, x in row.items():
                assert np.allclose(bo[key][k][i], x, rtol=1e-9, atol=1e-12, equal_nan=True), (variant, key, k, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("rule", ["none", "logic"])
def test_kernel_equals_numpy_path(rule):
    cfg, table, grid = _setup()
    c = _with(cfg, hbm_beta=rule)
    Pb = _P(table, c, 12, 913)
    S = phase2.specs(c)[0]["M-full"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(Pb, c, grid, full=True)
            out[on] = (b, bchina.simulate(Pb, c, grid, S, base=b, full=True))
    finally:
        bchina_jit.ON = True
    for k in ("C", "N_Z", "made", "bind"):
        for j in (0, 1):
            assert np.array_equal(np.asarray(out[True][j][k]), np.asarray(out[False][j][k])), (rule, k, j)


def test_ramp_of_zero_length_is_a_step_at_the_start():
    """PRT's finding 4: with the end at or before the start, core.ramp is v0 before the start and v1 from it on; the line with the end
    just after the start agrees everywhere but at the start itself; bchina._ramp and bwest._ramp give the same per draw."""
    year = np.arange(2027.0, 2036.0, 0.25)
    for x1 in (2030.0, 2029.0):
        y = ramp(year, 2030.0, x1, 0.1, 0.6)
        assert np.array_equal(y, np.where(year >= 2030.0, 0.6, 0.1))
    near = ramp(year, 2030.0, 2030.0 + 1e-9, 0.1, 0.6)
    off = year != 2030.0
    assert np.allclose(near[off], ramp(year, 2030.0, 2029.0, 0.1, 0.6)[off], rtol=0, atol=1e-12)
    x0, x1 = np.array([[2030.0], [2028.0]]), np.array([[2029.0], [2032.0]])  # one crossed draw, one ordinary
    yb = bchina._ramp(year, x0, x1, 0.1, 0.6)
    for i in range(2):
        assert np.array_equal(yb[i], ramp(year, x0[i, 0], x1[i, 0], 0.1, 0.6)), i
        assert np.array_equal(bwest._ramp(year, x0[i, 0], x1[i, 0], 0.1, 0.6), ramp(year, x0[i, 0], x1[i, 0], 0.1, 0.6)), i
